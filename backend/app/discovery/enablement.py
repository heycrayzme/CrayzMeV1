"""Experience Enablement, CRAYZ Mobility ranking, and Total Cost & Readiness calculation."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalogue import Experience
from app.models.enablement import MobilityPartnerService


def infer_group_size(companion_mode: str | None) -> int:
    if companion_mode == "SOLO":
        return 1
    if companion_mode == "PARTNER":
        return 2
    if companion_mode == "FAMILY":
        return 4
    if companion_mode == "FRIENDS":
        return 4
    return 1


def rank_mobility_options(
    db: Session,
    exp: Experience,
    *,
    origin_locality: str | None = None,
    distance_km: float | None = None,
    target_date: date | None = None,
    group_size: int = 1,
    budget_max_minor: int | None = None,
    weather_ctx: dict[str, Any] | None = None,
    accessibility_required: bool = False,
    live_advisories: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Rank CRAYZ Mobility options; returns [] for AT_HOME experiences."""
    if getattr(exp, "execution_mode", "IN_PERSON") == "AT_HOME":
        return []

    dist = distance_km if distance_km is not None else 8.0
    is_rainy = bool(weather_ctx and weather_ctx.get("is_rainy"))
    has_traffic_or_crowd = any(
        a.get("advisory_type") in {"TRAFFIC", "CROWD", "FESTIVAL"} for a in (live_advisories or [])
    )
    low_budget = budget_max_minor is not None and budget_max_minor <= 50000
    is_group = group_size >= 3

    options: list[tuple[float, dict[str, Any]]] = []

    # 1. Approved Mobility Partner Services
    partner_svcs = list(
        db.scalars(
            select(MobilityPartnerService).where(MobilityPartnerService.status == "APPROVED")
        ).all()
    )
    loc_l = (exp.locality or "").lower()
    for svc in partner_svcs:
        if svc.passenger_capacity_max < group_size:
            continue
        if accessibility_required and not svc.accessibility_supported:
            continue
        areas = [a.lower() for a in (svc.service_areas or [])]
        if areas and loc_l and not any(a in loc_l or loc_l in a or a == "bengaluru" for a in areas):
            continue
        est_fare = None
        fare_label = "Fare unavailable (check partner)"
        is_estimated = True
        if svc.pricing_model == "FIXED" and svc.base_fare_minor is not None:
            est_fare = int(svc.base_fare_minor)
            fare_label = f"₹{round(est_fare / 100)} partner quote"
            is_estimated = False
        elif svc.base_fare_minor is not None and svc.per_km_minor is not None:
            est_fare = int(svc.base_fare_minor + svc.per_km_minor * max(1.0, dist))
            fare_label = f"Est. ₹{round(est_fare / 100)}"

        score = 60.0
        if is_group and svc.mode in {"GROUP_TRANSPORT", "CAB", "SELF_DRIVE_CAR"}:
            score += 25.0
        if is_rainy and svc.mode in {"BICYCLE_RENTAL", "MOTORCYCLE_RENTAL"}:
            score -= 30.0
        if has_traffic_or_crowd and svc.mode in {"CAB", "GROUP_TRANSPORT"}:
            score -= 10.0

        options.append(
            (
                -score,
                {
                    "mode": svc.mode,
                    "provider_name": svc.provider_name,
                    "vehicle_type": svc.vehicle_type,
                    "is_partner_service": True,
                    "estimated_fare_minor": est_fare,
                    "fare_label": fare_label,
                    "is_estimated": is_estimated,
                    "booking_confirmed": False,
                    "booking_url": svc.booking_url,
                    "rental_conditions": svc.rental_conditions,
                    "return_journey_note": (
                        f"Schedule return pickup from {exp.locality or exp.location_name}."
                    ),
                    "last_mile_note": "Door-to-venue drop subject to local road restrictions.",
                    "parking_note": exp.parking_info,
                },
            )
        )

    # 2. Public & standard Bengaluru mobility modes
    metro_fare = 3000 if dist <= 12 else 5000
    bus_fare = 2000 if dist <= 15 else 3500
    auto_fare = int(3000 + dist * 1500)
    cab_fare = int(6000 + dist * 2200)

    candidates = [
        (
            "METRO",
            "Namma Metro + Last-Mile Walk/Auto",
            metro_fare * group_size,
            f"Est. ₹{round((metro_fare * group_size) / 100)} ({group_size}x)",
            75.0
            + (30.0 if has_traffic_or_crowd else 0.0)
            + (25.0 if low_budget else 0.0)
            + (10.0 if is_group else 0.0),
            "Last train typically ~23:00 IST; plan return before peak close.",
            "Walk or short feeder auto from nearest Metro station.",
        ),
        (
            "BUS",
            "BMTC Bus Transit",
            bus_fare * group_size,
            f"Est. ₹{round((bus_fare * group_size) / 100)} ({group_size}x)",
            65.0 + (28.0 if low_budget else 0.0) + (10.0 if has_traffic_or_crowd else 0.0),
            "Check evening BMTC frequency for return leg.",
            "Short walk from nearest BMTC stop.",
        ),
        (
            "WALKING",
            "Walking",
            0,
            "Free",
            (85.0 if dist <= 2.5 else 20.0)
            + (35.0 if low_budget and dist <= 3.0 else 0.0)
            - (40.0 if is_rainy else 0.0),
            "Walk back via well-lit main roads.",
            "Direct pedestrian access.",
        ),
        (
            "AUTO_RICKSHAW",
            "Auto-Rickshaw",
            auto_fare if group_size <= 3 else auto_fare * 2,
            f"Est. ₹{round((auto_fare if group_size <= 3 else auto_fare * 2) / 100)}",
            62.0 - (15.0 if has_traffic_or_crowd else 0.0) - (10.0 if low_budget else 0.0),
            "Hailing return auto may take longer after event hours.",
            "Drop at nearest non-restricted junction.",
        ),
        (
            "CAB",
            "App Cab / Taxi",
            cab_fare if group_size <= 4 else cab_fare * 2,
            f"Est. ₹{round((cab_fare if group_size <= 4 else cab_fare * 2) / 100)}",
            60.0
            + (20.0 if is_group else 0.0)
            + (15.0 if is_rainy else 0.0)
            - (20.0 if has_traffic_or_crowd else 0.0)
            - (25.0 if low_budget else 0.0),
            "Return surge pricing possible during peak hours.",
            "Drop at designated pickup/drop zone.",
        ),
        (
            "GROUP_TRANSPORT",
            "Group Cab / Tempo / Shuttle",
            int(cab_fare * 1.4),
            f"Est. ₹{round((cab_fare * 1.4) / 100)} (group)",
            (82.0 if is_group else 25.0)
            - (15.0 if has_traffic_or_crowd else 0.0)
            - (20.0 if low_budget else 0.0),
            "Confirm round-trip waiting & pickup point with driver.",
            "Shared group drop-off.",
        ),
    ]

    for mode, label, fare_minor, fare_lbl, sc, ret_note, lm_note in candidates:
        if mode == "GROUP_TRANSPORT" and not is_group:
            continue
        if mode == "WALKING" and dist > 4.0 and not has_traffic_or_crowd:
            continue
        options.append(
            (
                -sc,
                {
                    "mode": mode,
                    "provider_name": label,
                    "vehicle_type": label,
                    "is_partner_service": False,
                    "estimated_fare_minor": fare_minor,
                    "fare_label": fare_lbl,
                    "is_estimated": True,
                    "booking_confirmed": False,
                    "booking_url": None,
                    "rental_conditions": None,
                    "return_journey_note": ret_note,
                    "last_mile_note": lm_note,
                    "parking_note": exp.parking_info,
                },
            )
        )

    options.sort(key=lambda x: x[0])
    return [x[1] for x in options[:4]]


def build_cost_and_readiness(
    exp: Experience,
    *,
    materials: list[dict[str, Any]],
    products: list[dict[str, Any]],
    mobility_options: list[dict[str, Any]],
    group_size: int = 1,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compute mandatory vs optional, per-person vs group cost, and readiness checklist."""
    entry_pp = (
        int(exp.entry_fee_minor or 0)
        if exp.entry_fee_minor is not None
        else int(exp.estimated_cost_min_minor or 0)
    )
    mandatory_min = entry_pp * group_size
    max_pp = (
        int(exp.estimated_cost_max_minor) if exp.estimated_cost_max_minor is not None else entry_pp
    )
    optional_exp_max = max(0, (max_pp - entry_pp) * group_size)

    # Best-fit transport cost (group total)
    transport_min = 0
    if mobility_options and mobility_options[0].get("estimated_fare_minor") is not None:
        transport_min = int(mobility_options[0]["estimated_fare_minor"])

    # Optional product/kit cost
    prod_opt = sum(int(p["price_minor"]) for p in products[:1] if p.get("price_minor") is not None)

    has_unconfirmed = (
        exp.cost_type == "UNKNOWN"
        or any(not p.get("price_verified") for p in products)
        or any(m.get("is_estimated") for m in mobility_options[:1])
    )
    total_min = mandatory_min + transport_min
    total_max = mandatory_min + optional_exp_max + transport_min + prod_opt

    no_purchase_necessary = mandatory_min == 0 and (
        not materials or all(bool(m.get("household_alternative")) for m in materials)
    )
    cost_breakdown = {
        "group_size": group_size,
        "currency": exp.currency or "INR",
        "mandatory_cost_minor": mandatory_min,
        "optional_cost_minor": optional_exp_max + prod_opt,
        "transport_estimated_minor": transport_min,
        "total_estimated_min_minor": total_min,
        "total_estimated_max_minor": total_max,
        "per_person_min_minor": round(total_min / max(1, group_size)),
        "has_unconfirmed_prices": has_unconfirmed,
        "no_purchase_necessary": no_purchase_necessary,
        "purchase_note": (
            "No purchase necessary — you can enjoy this experience free or with household items."
            if no_purchase_necessary
            else None
        ),
        "cost_basis": "GROUP_AND_PER_PERSON",
    }

    items: list[str] = []
    if exp.booking_instructions:
        items.append(f"Booking / Entry: {exp.booking_instructions}")
    if getattr(exp, "execution_mode", "IN_PERSON") == "AT_HOME":
        if materials:
            items.append(
                f"Prepare materials ({len(materials)} items listed; "
                "household alternatives available)"
            )
        if getattr(exp, "supervision_required", False):
            items.append("Ensure adult supervision for this activity")
    else:
        if mobility_options:
            lead = mobility_options[0]
            items.append(
                f"Transport & Return: {lead['provider_name']} — {lead['return_journey_note']}"
            )
        if exp.what_to_carry:
            items.append(f"Carry: {', '.join(exp.what_to_carry[:4])}")
    if exp.safety_information:
        items.append(f"Safety check: {exp.safety_information[:140]}")

    readiness = {
        "items": items[:5],
        "disclaimer": (
            "Readiness checklist is for planning only and does not guarantee safety, "
            "weather, or venue availability."
        ),
    }
    return cost_breakdown, readiness


def build_enablement_summary(
    exp: Experience,
    *,
    materials: list[dict[str, Any]],
    products: list[dict[str, Any]],
    mobility_options: list[dict[str, Any]],
    distance_km: float | None = None,
) -> dict[str, Any]:
    """Identify only relevant supporting services (skip irrelevant ones for AT_HOME)."""
    is_at_home = getattr(exp, "execution_mode", "IN_PERSON") == "AT_HOME"
    services: list[str] = []
    if exp.external_booking_links:
        services.append("TICKETS_PERMITS")
    if materials:
        services.append("REQUIRED_MATERIALS")
    if products:
        if any(p.get("is_rental") for p in products):
            services.append("EQUIPMENT_RENTAL")
        else:
            services.append("PRODUCTS_KITS")
    if not is_at_home and mobility_options:
        services.append("TRANSPORTATION")
    if not is_at_home and distance_km is not None and distance_km > 120:
        services.append("ACCOMMODATION_PLANNING")
    if exp.safety_information or exp.preparation_instructions:
        services.append("PREPARATION_SAFETY")

    return {
        "execution_mode": getattr(exp, "execution_mode", "IN_PERSON"),
        "applicable_services": services,
        "has_commercial_links": bool(
            exp.external_booking_links
            or any(p.get("purchase_url") or p.get("rental_url") for p in products)
        ),
    }

"""Experience-led commerce: material matching, product filtering, and delivery/budget checks."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.discovery.temporal import IST
from app.models.catalogue import Experience
from app.models.commerce import (
    ExperienceMaterial,
    ExperienceProductMapping,
    PartnerProduct,
)


def _user_already_has_material(material_name: str, raw_query: str | None) -> bool:
    if not raw_query:
        return False
    low = raw_query.lower()
    if not any(k in low for k in ("already have", "i have", "got ", "at home", "available")):
        return False
    tokens = [t for t in material_name.lower().replace("&", " ").split() if len(t) >= 4]
    return any(t in low for t in tokens)


def match_materials_and_products(
    db: Session,
    exp: Experience,
    *,
    target_date: date,
    budget_max_minor: int | None = None,
    age_of_youngest: int | None = None,
    raw_query: str | None = None,
    now_utc: datetime | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Match structured materials and approved partner products after eligibility checks."""
    now = now_utc or datetime.now(UTC)
    today_ist = now.astimezone(IST).date()
    days_until_visit = max(0, (target_date - today_ist).days)

    mat_rows = list(
        db.scalars(
            select(ExperienceMaterial)
            .where(ExperienceMaterial.experience_id == exp.id)
            .order_by(ExperienceMaterial.sort_order.asc())
        ).all()
    )
    materials_out: list[dict[str, Any]] = []
    owned_material_ids = set()
    for m in mat_rows:
        has_it = _user_already_has_material(m.material_name, raw_query)
        if has_it:
            owned_material_ids.add(m.id)
        materials_out.append(
            {
                "material_id": str(m.id),
                "material_name": m.material_name,
                "requirement_type": m.requirement_type,
                "household_alternative": m.household_alternative,
                "estimated_cost_minor": m.estimated_cost_minor,
                "user_already_has": has_it,
            }
        )

    mapping_rows = db.execute(
        select(ExperienceProductMapping, PartnerProduct)
        .join(PartnerProduct, PartnerProduct.id == ExperienceProductMapping.product_id)
        .where(
            ExperienceProductMapping.experience_id == exp.id,
            PartnerProduct.status == "APPROVED",
        )
    ).all()

    eligible_products: list[tuple[float, int, dict[str, Any]]] = []
    for mapping, prod in mapping_rows:
        # Skip if user already has the mapped essential material
        if mapping.material_id and mapping.material_id in owned_material_ids:
            continue
        # Exclude out-of-stock or expired offers (never fail the valid experience)
        if prod.stock_status == "OUT_OF_STOCK":
            continue
        if prod.offer_expires_at and prod.offer_expires_at < now:
            continue
        # Age suitability check
        if age_of_youngest is not None:
            if prod.age_min is not None and age_of_youngest < prod.age_min:
                continue
            if prod.age_max is not None and age_of_youngest > prod.age_max:
                continue
        # Budget check: zero-budget user does not get paid products pushed
        if (
            budget_max_minor is not None
            and prod.price_minor is not None
            and prod.price_minor > budget_max_minor
        ):
            continue
        # Delivery feasibility for intended date
        if prod.delivery_days_max is not None and days_until_visit < prod.delivery_days_max:
            continue

        disclosure = prod.disclosure_label
        if (prod.is_affiliate or prod.is_sponsored) and not disclosure:
            disclosure = (
                "Sponsored & Affiliate Partner Link"
                if (prod.is_sponsored and prod.is_affiliate)
                else ("Sponsored Partner" if prod.is_sponsored else "Affiliate Partner Link")
            )

        stock_priority = 0 if prod.stock_status in {"IN_STOCK", "LOW_STOCK"} else 1
        item = {
            "product_id": str(prod.id),
            "title": prod.title,
            "slug": prod.slug,
            "description": prod.description,
            "image_url": prod.image_url,
            "mapping_role": mapping.mapping_role,
            "price_minor": prod.price_minor,
            "currency": prod.currency,
            "price_verified": prod.price_minor is not None,
            "stock_status": prod.stock_status,
            "delivery_days_min": prod.delivery_days_min,
            "delivery_days_max": prod.delivery_days_max,
            "purchase_url": prod.purchase_url,
            "rental_url": prod.rental_url,
            "is_rental": prod.is_rental,
            "is_sponsored": prod.is_sponsored,
            "is_affiliate": prod.is_affiliate,
            "disclosure_label": disclosure,
            "safety_notes": prod.safety_notes,
            "last_verified_at": prod.last_verified_at.isoformat()
            if prod.last_verified_at
            else None,
        }
        # Commission-neutral ranking: strictly suitability_score + stock availability
        eligible_products.append((-float(mapping.suitability_score), stock_priority, item))

    eligible_products.sort(key=lambda x: (x[0], x[1]))
    return materials_out, [x[2] for x in eligible_products[:4]]

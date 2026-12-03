"""Idempotent seeder for Kadalekai Parishe 2026 and Basavanagudi traffic/crowd advisories."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import Category, Experience, ExperienceCategory, ExperienceSource
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    PublicationStatus,
    RiskLevel,
    SourceType,
    VerificationStatus,
)
from app.models.temporal import ExperienceOccurrence, LiveContextAdvisory

IST = ZoneInfo("Asia/Kolkata")

SOURCES = [
    {
        "label": "Karnataka Tourism (Primary)",
        "url": "https://karnatakatourism.org/en/events/kadalekai-parishe-event/",
    },
    {
        "label": "Bengaluru Jatre",
        "url": "https://www.bengalurujatre.in/events",
    },
    {
        "label": "Incredible India",
        "url": "https://www.incredibleindia.gov.in/en/festivals-and-events/kadalekai-parishe",
    },
    {
        "label": "Bengaluru Traffic Police",
        "url": "https://btp.gov.in/",
    },
    {
        "label": "Asianet Newsable Traffic Advisory",
        "url": "https://newsable.asianetnews.com/karnataka-news/heading-to-kadalekai-parishe-bengaluru-basavanagudi-festival-comes-with-a-traffic-catch-check-roads-to-avoid-articleshow-fobpu9e",
    },
]


def seed_kadalekai_parishe_2026(db: Session) -> dict[str, str]:
    """Idempotently seed Kadalekai Parishe 2026, its confirmed occurrence, and Basavanagudi traffic/crowd advisories."""
    now_utc = datetime.now(UTC)
    fair_start = datetime(2026, 12, 5, 6, 0, tzinfo=IST).astimezone(UTC)
    fair_end = datetime(2026, 12, 8, 22, 0, tzinfo=IST).astimezone(UTC)
    ritual_start = datetime(2026, 12, 7, 6, 0, tzinfo=IST).astimezone(UTC)
    ritual_end = datetime(2026, 12, 8, 22, 0, tzinfo=IST).astimezone(UTC)
    traffic_start = datetime(2026, 12, 5, 0, 0, tzinfo=IST).astimezone(UTC)
    traffic_end = datetime(2026, 12, 9, 23, 59, 59, tzinfo=IST).astimezone(UTC)

    slug = "kadalekai-parishe-basavanagudi-2026"
    exp = db.scalar(select(Experience).where(Experience.slug == slug))
    if exp is None:
        exp = Experience(
            slug=slug,
            title="Kadalekai Parishe 2026",
            short_description="Basavanagudi's iconic annual groundnut fair around Bull Temple Road featuring traditional rituals, street food, and crafts (Dec 5–8, 2026).",
            detailed_description=(
                "Kadalekai Parishe 2026 takes place along Bull Temple Road in Basavanagudi from December 5–8, 2026 (06:00–22:00 IST), "
                "with main rituals on December 7–8. Entry is free; optional street food and groundnut shopping is typically ₹100–500 per person. "
                "Expect very high crowds; Namma Metro (National College / Lalbagh) plus walking is strongly recommended."
            ),
            city="Bengaluru",
            state="Karnataka",
            country="India",
            locality="Basavanagudi",
            location_name="Bull Temple Road, Basavanagudi",
            address_or_meeting_point="Bull Temple Road, Basavanagudi, Bengaluru, Karnataka 560004",
            latitude=Decimal("12.942200"),
            longitude=Decimal("77.568100"),
            interest_tags=["culture", "heritage", "traditional festivals", "street food", "shopping", "spirituality", "festival", "kadalekai parishe"],
            themes=["culture", "heritage", "festival", "spirituality", "street-food"],
            search_document_text="Kadalekai Parishe 2026 Basavanagudi Bull Temple Road groundnut fair festival street food culture heritage spirituality",
            experience_type=ExperienceType.DIY.value,
            offering_type=OfferingType.ONE_TIME.value,
            schedule_summary="Dec 5–8, 2026 · 06:00–22:00 IST (Main rituals Dec 7–8)",
            event_start_at=fair_start,
            event_end_at=fair_end,
            estimated_cost_min_minor=10000,
            estimated_cost_max_minor=50000,
            entry_fee_minor=0,
            currency="INR",
            cost_basis=CostBasis.PER_PERSON.value,
            cost_type=CostType.FREE.value,
            estimated_duration_minutes=90,
            duration_max_minutes=180,
            suitable_companions=["SOLO", "PARTNER", "FRIENDS", "FAMILY"],
            indoor_outdoor=IndoorOutdoor.OUTDOOR.value,
            weather_sensitive=True,
            transport_options=["METRO", "WALKING", "AUTO_CAB"],
            public_transport_guidance="Take Namma Metro Green Line to National College or Lalbagh Station and walk to Bull Temple Road (traffic diversions on Bull Temple Rd, Bugle Rock Rd, Mount Joy Rd).",
            booking_instructions="Free public entry; no booking required.",
            risk_level=RiskLevel.LOW.value,
            verification_status=VerificationStatus.VERIFIED.value,
            publication_status=PublicationStatus.PUBLISHED.value,
            last_verified_at=now_utc,
        )
        db.add(exp)
        db.flush()
        exp_status = "created"
    else:
        exp.event_start_at = fair_start
        exp.event_end_at = fair_end
        exp.last_verified_at = now_utc
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp_status = "updated"

    # Link categories idempotently
    for idx, cat_slug in enumerate(("culture", "heritage", "food", "local-exploration")):
        cat = db.scalar(select(Category).where(Category.slug == cat_slug))
        if cat is not None:
            existing_link = db.scalar(
                select(ExperienceCategory).where(
                    ExperienceCategory.experience_id == exp.id,
                    ExperienceCategory.category_id == cat.id,
                )
            )
            if existing_link is None:
                db.add(
                    ExperienceCategory(
                        experience_id=exp.id,
                        category_id=cat.id,
                        is_primary=(idx == 0),
                    )
                )

    # Link primary source idempotently
    existing_src = db.scalar(
        select(ExperienceSource).where(
            ExperienceSource.experience_id == exp.id,
            ExperienceSource.source_url == SOURCES[0]["url"],
        )
    )
    if existing_src is None:
        db.add(
            ExperienceSource(
                experience_id=exp.id,
                source_type=SourceType.GOVERNMENT_NOTICE.value,
                source_title="Karnataka Tourism",
                source_url=SOURCES[0]["url"],
                verified_at=now_utc,
            )
        )

    # Confirmed 2026 occurrence (idempotent, auto_recurrence_enabled=False)
    occ = db.scalar(
        select(ExperienceOccurrence).where(
            ExperienceOccurrence.experience_id == exp.id,
            ExperienceOccurrence.title == "Kadalekai Parishe 2026 (Basavanagudi)",
        )
    )
    ver_meta = {
        "primary_schedule_source": SOURCES[0]["url"],
        "main_rituals_dates": "2026-12-07 to 2026-12-08",
        "traffic_advisory_window": "2026-12-05 to 2026-12-09 (traffic end date differs from Dec 8 fair end date)",
        "conflicting_published_dates_note": (
            "Karnataka Tourism confirms Dec 5–8, 2026 for the fair; Bengaluru Traffic Police advisory runs Dec 5–9, 2026. "
            "Using Karnataka Tourism Dec 5–8 schedule for event eligibility while keeping Dec 5–9 for traffic advisories."
        ),
        "crowd_expectation": "VERY_HIGH",
        "booking_required": False,
    }
    if occ is None:
        occ = ExperienceOccurrence(
            experience_id=exp.id,
            title="Kadalekai Parishe 2026 (Basavanagudi)",
            occurrence_status="CONFIRMED",
            start_at=fair_start,
            end_at=fair_end,
            ritual_highlight_start=ritual_start,
            ritual_highlight_end=ritual_end,
            operating_hours_ist="06:00–22:00 IST",
            auto_recurrence_enabled=False,
            source_urls=SOURCES,
            verification_metadata=ver_meta,
            last_verified_at=now_utc,
        )
        db.add(occ)
        occ_status = "created"
    else:
        occ.occurrence_status = "CONFIRMED"
        occ.start_at = fair_start
        occ.end_at = fair_end
        occ.auto_recurrence_enabled = False
        occ.source_urls = SOURCES
        occ.verification_metadata = ver_meta
        occ.last_verified_at = now_utc
        occ_status = "updated"

    # Geographic Traffic Advisory (Dec 5–9, 2026) covering Basavanagudi roads
    traffic_headline = "Basavanagudi Traffic Diversion: Kadalekai Parishe (Dec 5–9, 2026)"
    t_adv = db.scalar(
        select(LiveContextAdvisory).where(
            LiveContextAdvisory.scope_type == "LOCALITY",
            LiveContextAdvisory.locality == "Basavanagudi",
            LiveContextAdvisory.advisory_type == "TRAFFIC",
            LiveContextAdvisory.headline == traffic_headline,
        )
    )
    if t_adv is None:
        t_adv = LiveContextAdvisory(
            scope_type="LOCALITY",
            experience_id=None,
            locality="Basavanagudi",
            latitude=Decimal("12.942200"),
            longitude=Decimal("77.568100"),
            radius_km=1.5,
            advisory_type="TRAFFIC",
            severity="HIGH",
            outcome_hint="MODIFY",
            headline=traffic_headline,
            details=(
                "Traffic restrictions and diversions are in effect Dec 5–9, 2026 along Bull Temple Road, "
                "Bugle Rock Road, and Mount Joy Road. Use Namma Metro (National College / Lalbagh) and walk."
            ),
            recommended_transport="Namma Metro (National College / Lalbagh) + Walking",
            affected_roads=["Bull Temple Road", "Bugle Rock Road", "Mount Joy Road"],
            effective_start_at=traffic_start,
            effective_end_at=traffic_end,
            source_url=SOURCES[3]["url"],
            source_title="Bengaluru Traffic Police / Newsable",
            confidence=0.95,
            fetched_at=now_utc,
            expires_at=traffic_end,
            is_active=True,
        )
        db.add(t_adv)
        t_adv_status = "created"
    else:
        t_adv.effective_start_at = traffic_start
        t_adv.effective_end_at = traffic_end
        t_adv.is_active = True
        t_adv_status = "updated"

    # Geographic Very High Crowd Advisory (Dec 5–8, 2026) in Basavanagudi
    crowd_headline = "Very High Crowd Expected in Basavanagudi (Kadalekai Parishe Dec 5–8)"
    c_adv = db.scalar(
        select(LiveContextAdvisory).where(
            LiveContextAdvisory.scope_type == "LOCALITY",
            LiveContextAdvisory.locality == "Basavanagudi",
            LiveContextAdvisory.advisory_type == "CROWD",
            LiveContextAdvisory.headline == crowd_headline,
        )
    )
    if c_adv is None:
        c_adv = LiveContextAdvisory(
            scope_type="LOCALITY",
            experience_id=None,
            locality="Basavanagudi",
            latitude=Decimal("12.942200"),
            longitude=Decimal("77.568100"),
            radius_km=1.5,
            advisory_type="CROWD",
            severity="HIGH",
            outcome_hint="ACCEPT_WITH_ADVISORY",
            headline=crowd_headline,
            details=(
                "Very high pedestrian and festival crowds expected around Bull Temple Road, Bugle Rock Park, "
                "and Basavanagudi during Kadalekai Parishe (Dec 5–8, 2026)."
            ),
            recommended_transport="Namma Metro + Walking",
            affected_roads=["Bull Temple Road", "Bugle Rock Road"],
            effective_start_at=fair_start,
            effective_end_at=fair_end,
            source_url=SOURCES[0]["url"],
            source_title="Karnataka Tourism",
            confidence=0.95,
            fetched_at=now_utc,
            expires_at=fair_end,
            is_active=True,
        )
        db.add(c_adv)
        c_adv_status = "created"
    else:
        c_adv.effective_start_at = fair_start
        c_adv.effective_end_at = fair_end
        c_adv.is_active = True
        c_adv_status = "updated"

    db.commit()
    return {
        "experience": exp_status,
        "occurrence": occ_status,
        "traffic_advisory": t_adv_status,
        "crowd_advisory": c_adv_status,
    }


def main() -> None:
    s = get_settings()
    engine = build_engine(s)
    sf = build_session_factory(engine)
    with sf() as db:
        bind_rls_context(db)
        res = seed_kadalekai_parishe_2026(db)
        print("Kadalekai Parishe 2026 seed result:", res)


if __name__ == "__main__":
    main()

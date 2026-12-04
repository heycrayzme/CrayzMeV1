"""Idempotent seeder for Fourth Sunday Bird Walk (Valley School, KFI) and Dec 2026–Jan 2027 BookMyShow Bengaluru comedy shows."""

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
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceSource,
    Provider,
)
from app.models.commerce import ExperienceMaterial
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    SourceType,
    VerificationStatus,
)
from app.models.temporal import ExperienceOccurrence

IST = ZoneInfo("Asia/Kolkata")


def _get_or_create_provider(
    db: Session,
    *,
    name: str,
    website_url: str,
    description: str,
) -> Provider:
    provider = db.scalar(select(Provider).where(Provider.name == name))
    if provider is None:
        provider = Provider(
            name=name,
            website=website_url,
            verification_notes=description,
            eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
        )
        db.add(provider)
        db.flush()
    return provider


def _ensure_category_link(db: Session, *, experience_id, category_slug: str, is_primary: bool) -> None:
    cat = db.scalar(select(Category).where(Category.slug == category_slug))
    if cat is None:
        return
    existing = db.scalar(
        select(ExperienceCategory).where(
            ExperienceCategory.experience_id == experience_id,
            ExperienceCategory.category_id == cat.id,
        )
    )
    if existing is None:
        db.add(
            ExperienceCategory(
                experience_id=experience_id,
                category_id=cat.id,
                is_primary=is_primary,
            )
        )


def _ensure_source(db: Session, *, experience_id, label: str, url: str) -> None:
    existing = db.scalar(
        select(ExperienceSource).where(
            ExperienceSource.experience_id == experience_id,
            ExperienceSource.source_url == url,
        )
    )
    if existing is None:
        db.add(
            ExperienceSource(
                experience_id=experience_id,
                source_type=SourceType.OFFICIAL_SITE.value,
                source_title=label,
                source_url=url,
            )
        )


def _ensure_occurrence(
    db: Session,
    *,
    experience_id,
    title: str,
    starts_at: datetime,
    ends_at: datetime,
    is_primary: bool,
    notes: str,
) -> None:
    existing = db.scalar(
        select(ExperienceOccurrence).where(
            ExperienceOccurrence.experience_id == experience_id,
            ExperienceOccurrence.start_at == starts_at,
        )
    )
    if existing is None:
        db.add(
            ExperienceOccurrence(
                experience_id=experience_id,
                title=title,
                occurrence_status="CONFIRMED",
                start_at=starts_at,
                end_at=ends_at,
                verification_metadata={"notes": notes},
                last_verified_at=datetime.now(UTC),
            )
        )


def _seed_bird_walk(db: Session) -> str:
    now_utc = datetime.now(UTC)
    provider = _get_or_create_provider(
        db,
        name="BlrBirders",
        website_url="https://blrbirders.com/",
        description="Bengaluru birding community organizing guided monthly bird walks (Fourth Sunday Bird Walk organized by Chandra Sekhar Bandi).",
    )

    walk_start = datetime(2026, 12, 27, 6, 30, tzinfo=IST).astimezone(UTC)
    walk_end = datetime(2026, 12, 27, 10, 0, tzinfo=IST).astimezone(UTC)
    slug = "fourth-sunday-bird-walk-valley-school-kfi"
    exp = db.scalar(select(Experience).where(Experience.slug == slug))
    if exp is None:
        exp = Experience(
            slug=slug,
            title="Fourth Sunday Bird Walk at The Valley School, KFI",
            short_description=(
                "Monthly guided birding walk hosted by BlrBirders at The Valley School, KFI (Dec 27, 2026 · 6:30–9:30 AM). "
                "Free, capped at 30 spots; registration opens Dec 24 at 8:00 PM."
            ),
            detailed_description=(
                "The Fourth Sunday Bird Walk at The Valley School, KFI is a monthly guided birding walk hosted by BlrBirders "
                "(organized by Chandra Sekhar Bandi). Next session: Sunday, December 27, 2026, from 6:30 AM to 9:30 AM (listed up to 10:00 AM). "
                "Attendance is free, capped at 30 participants, and requires mandatory advance registration (one adult per registration with email/phone) "
                "opening at 8:00 PM IST on the fourth Thursday of the month (December 24, 2026) via blrbirders.com."
            ),
            city="Bengaluru",
            state="Karnataka",
            country="India",
            locality="Kanakapura Road",
            location_name="The Valley School, KFI",
            address_or_meeting_point="The Valley School, KFI, Thatguni Post, Kanakapura Main Rd, Bengaluru, Karnataka 560109",
            latitude=Decimal("12.839600"),
            longitude=Decimal("77.523600"),
            interest_tags=["nature", "birdwatching", "wildlife", "walking", "photography", "morning walk", "outdoors", "blrbirders"],
            themes=["nature", "wildlife", "outdoor-learning", "morning-activity"],
            search_document_text=(
                "Fourth Sunday Bird Walk The Valley School KFI BlrBirders Chandra Sekhar Bandi Thatguni Kanakapura Main Road "
                "birdwatching birding nature walk December 27 2026 free Silk Institute metro"
            ),
            experience_type=ExperienceType.HOSTED.value,
            offering_type=OfferingType.RECURRING.value,
            provider_id=provider.id,
            schedule_summary="4th Sunday monthly · 6:30–9:30 AM IST (Next: Sun, Dec 27, 2026; reg opens Thu, Dec 24 at 8:00 PM)",
            event_start_at=walk_start,
            event_end_at=walk_end,
            cost_type=CostType.FREE.value,
            entry_fee_minor=0,
            estimated_cost_min_minor=0,
            estimated_cost_max_minor=0,
            currency="INR",
            cost_basis=CostBasis.PER_PERSON.value,
            estimated_duration_minutes=180,
            duration_max_minutes=210,
            indoor_outdoor=IndoorOutdoor.OUTDOOR.value,
            difficulty=ExperienceDifficulty.EASY.value,
            risk_level=RiskLevel.LOW.value,
            best_time_to_visit="6:30 AM – 9:30 AM IST (Fourth Sunday of every month)",
            safety_information=(
                "Wear dull/muted-colored clothes, comfortable walking shoes, a hat or cap, and rain gear if rain is forecast. "
                "Bring water, a notebook, and a pen or pencil. Optional: binoculars, camera, bird books/apps, snacks."
            ),
            how_to_reach=(
                "Located off Kanakapura Main Road at Thatguni Post (~1h 16m by car or ~2h 43m by transit from Hennur Gardens)."
            ),
            public_transport_guidance=(
                "Nearest metro: Silk Institute (Green Line), followed by an auto-rickshaw to The Valley School, KFI; "
                "or alight at Valley School Cross bus stop and walk ~2 km."
            ),
            booking_instructions=(
                "Free entry, mandatory advance registration (max 30 participants, one adult per registration with email/phone). "
                "Registration opens at 8:00 PM IST on Thursday, Dec 24, 2026 at https://blrbirders.com/events/fourth-sunday-bird-walk/."
            ),
            verification_status=VerificationStatus.VERIFIED.value,
            publication_status=PublicationStatus.PUBLISHED.value,
            last_verified_at=now_utc,
        )
        db.add(exp)
        db.flush()

    _ensure_category_link(db, experience_id=exp.id, category_slug="nature", is_primary=True)
    for sec in ("wildlife", "local-exploration", "photography"):
        _ensure_category_link(db, experience_id=exp.id, category_slug=sec, is_primary=False)

    _ensure_occurrence(
        db,
        experience_id=exp.id,
        title="Fourth Sunday Bird Walk — Dec 2026",
        starts_at=walk_start,
        ends_at=walk_end,
        is_primary=True,
        notes=(
            "Organized by BlrBirders (Chandra Sekhar Bandi). Cap: 30 spots. "
            "Registration opens Thu, Dec 24, 2026 at 8:00 PM IST on blrbirders.com."
        ),
    )

    materials = (
        ("Dull or muted-colored clothes", "ESSENTIAL", "Any muted earth-tone shirt/trousers at home"),
        ("Comfortable walking shoes", "ESSENTIAL", "Sneakers or trail walking shoes"),
        ("Hat or cap", "ESSENTIAL", "Sun cap or wide-brim hat"),
        ("Water bottle", "ESSENTIAL", "1L reusable water bottle"),
        ("Notebook and pen or pencil", "ESSENTIAL", "Pocket notebook & pen"),
        ("Rain gear (if rain is forecast)", "OPTIONAL", "Compact umbrella or rain jacket"),
        ("Binoculars", "OPTIONAL", "8x42 or similar birding binoculars"),
        ("Camera", "OPTIONAL", "Phone or DSLR/mirrorless camera"),
        ("Bird books or birding apps", "OPTIONAL", "Merlin Bird ID / eBird app"),
        ("Light snacks", "OPTIONAL", "Dry fruits or energy bar"),
    )
    existing_mats = {
        m.material_name
        for m in db.scalars(select(ExperienceMaterial).where(ExperienceMaterial.experience_id == exp.id)).all()
    }
    for idx, (mat_name, req_type, alt) in enumerate(materials, start=1):
        if mat_name not in existing_mats:
            db.add(
                ExperienceMaterial(
                    experience_id=exp.id,
                    material_name=mat_name,
                    requirement_type=req_type,
                    household_alternative=alt,
                    sort_order=idx,
                )
            )

    for label, url in (
        ("BlrBirders — Fourth Sunday Bird Walk", "https://blrbirders.com/events/fourth-sunday-bird-walk/"),
        ("BlrBirders", "https://blrbirders.com/"),
        ("Seshion — Fourth Sunday Bird Walk (Valley School)", "https://seshion.org/bengaluru/e/fourth-sunday-bird-walk-valley-school-26e024ccb5"),
        ("Weekend Explorer — Valley School Habitat Notes", "https://weekendexplorer.in/bangalore-birding/valley-school"),
    ):
        _ensure_source(db, experience_id=exp.id, label=label, url=url)

    return slug


def _seed_comedy_events(db: Session) -> list[str]:
    now_utc = datetime.now(UTC)
    provider = _get_or_create_provider(
        db,
        name="BookMyShow Bengaluru",
        website_url="https://in.bookmyshow.com/explore/comedy-shows-bengaluru",
        description="Ticketing partner for live stand-up comedy specials and touring shows across Bengaluru.",
    )
    bms_url = "https://in.bookmyshow.com/explore/comedy-shows-bengaluru"

    shows = (
        {
            "slug": "anubhav-singh-bassi-kisi-ko-batana-mat-bengaluru-2026",
            "title": "Anubhav Singh Bassi – Kisi Ko Batana Mat",
            "schedule_summary": "Dec 25–27, 2026 · Live Stand-Up Comedy (BookMyShow)",
            "dates": [(2026, 12, 25), (2026, 12, 26), (2026, 12, 27)],
            "short_description": "Catch Anubhav Singh Bassi live with 'Kisi Ko Batana Mat' in Bengaluru from Dec 25–27, 2026 via BookMyShow.",
            "tags": ["comedy", "stand-up comedy", "live show", "anubhav singh bassi", "bookmyshow", "entertainment"],
        },
        {
            "slug": "kunal-kamra-standing-up-bengaluru-2026",
            "title": "Kunal Kamra – Standing Up (Last Few Shows)",
            "schedule_summary": "Dec 25 & Dec 27, 2026 · Live Stand-Up Comedy (BookMyShow)",
            "dates": [(2026, 12, 25), (2026, 12, 27)],
            "short_description": "Kunal Kamra – Standing Up (Last Few Shows) live in Bengaluru on Dec 25 & Dec 27, 2026 via BookMyShow.",
            "tags": ["comedy", "stand-up comedy", "live show", "kunal kamra", "bookmyshow", "entertainment"],
        },
        {
            "slug": "ravi-gupta-kal-ki-chinta-nahi-karta-bengaluru-2027",
            "title": "Ravi Gupta – Kal Ki Chinta Nahi Karta",
            "schedule_summary": "Jan 2, 2027 · Live Stand-Up Comedy (BookMyShow)",
            "dates": [(2027, 1, 2)],
            "short_description": "Ravi Gupta brings 'Kal Ki Chinta Nahi Karta' live to Bengaluru on Jan 2, 2027; tickets on BookMyShow.",
            "tags": ["comedy", "stand-up comedy", "live show", "ravi gupta", "bookmyshow", "entertainment"],
        },
        {
            "slug": "harsh-gujral-harsh-o-ullas-bengaluru-2026",
            "title": "Harsh Gujral – Harsh'O'Ullas",
            "schedule_summary": "Dec 26, 2026 · Live Stand-Up Comedy (BookMyShow)",
            "dates": [(2026, 12, 26)],
            "short_description": "Harsh Gujral – Harsh'O'Ullas live stand-up comedy show in Bengaluru on Dec 26, 2026 via BookMyShow.",
            "tags": ["comedy", "stand-up comedy", "live show", "harsh gujral", "bookmyshow", "entertainment"],
        },
        {
            "slug": "rajat-chauhan-live-bengaluru-2026",
            "title": "Rajat Chauhan Live",
            "schedule_summary": "Saturday, Dec 5, 2026 · Live Stand-Up Comedy (BookMyShow)",
            "dates": [(2026, 12, 5)],
            "short_description": "Rajat Chauhan Live stand-up comedy special in Bengaluru on Saturday, Dec 5, 2026 via BookMyShow.",
            "tags": ["comedy", "stand-up comedy", "live show", "rajat chauhan", "bookmyshow", "entertainment"],
        },
    )

    seeded_slugs: list[str] = []
    for show in shows:
        first_y, first_m, first_d = show["dates"][0]
        last_y, last_m, last_d = show["dates"][-1]
        ev_start = datetime(first_y, first_m, first_d, 19, 0, tzinfo=IST).astimezone(UTC)
        ev_end = datetime(last_y, last_m, last_d, 21, 30, tzinfo=IST).astimezone(UTC)

        exp = db.scalar(select(Experience).where(Experience.slug == show["slug"]))
        if exp is None:
            exp = Experience(
                slug=show["slug"],
                title=show["title"],
                short_description=show["short_description"],
                detailed_description=(
                    f"{show['title']} — live stand-up comedy event in Bengaluru ({show['schedule_summary']}). "
                    f"Tickets available for booking on BookMyShow ({bms_url}). Plan early as shows sell out quickly."
                ),
                city="Bengaluru",
                state="Karnataka",
                country="India",
                locality="Bengaluru (Citywide Venues)",
                location_name="Bengaluru Live Comedy Venue (see BookMyShow listing)",
                address_or_meeting_point="Bengaluru, Karnataka (exact auditorium/club printed on BookMyShow e-ticket)",
                latitude=Decimal("12.971600"),
                longitude=Decimal("77.594600"),
                interest_tags=show["tags"],
                themes=["comedy", "stand-up", "live-entertainment", "nightlife"],
                search_document_text=f"{show['title']} {show['schedule_summary']} Bengaluru stand-up comedy BookMyShow",
                experience_type=ExperienceType.HOSTED.value,
                offering_type=OfferingType.ONE_TIME.value,
                provider_id=provider.id,
                schedule_summary=show["schedule_summary"],
                event_start_at=ev_start,
                event_end_at=ev_end,
                cost_type=CostType.ESTIMATED_PAID.value,
                estimated_cost_min_minor=49900,
                estimated_cost_max_minor=199900,
                currency="INR",
                cost_basis=CostBasis.PER_PERSON.value,
                estimated_duration_minutes=90,
                duration_max_minutes=120,
                indoor_outdoor=IndoorOutdoor.INDOOR.value,
                difficulty=ExperienceDifficulty.EASY.value,
                risk_level=RiskLevel.LOW.value,
                best_time_to_visit=show["schedule_summary"],
                booking_instructions=f"Book tickets in advance on BookMyShow: {bms_url}",
                verification_status=VerificationStatus.VERIFIED.value,
                publication_status=PublicationStatus.PUBLISHED.value,
                last_verified_at=now_utc,
            )
            db.add(exp)
            db.flush()

        _ensure_category_link(db, experience_id=exp.id, category_slug="music-entertainment", is_primary=True)
        _ensure_category_link(db, experience_id=exp.id, category_slug="social-experiences", is_primary=False)

        for idx, (yy, mm, dd) in enumerate(show["dates"]):
            occ_start = datetime(yy, mm, dd, 19, 0, tzinfo=IST).astimezone(UTC)
            occ_end = datetime(yy, mm, dd, 21, 0, tzinfo=IST).astimezone(UTC)
            _ensure_occurrence(
                db,
                experience_id=exp.id,
                title=f"{show['title']} ({yy}-{mm:02d}-{dd:02d})",
                starts_at=occ_start,
                ends_at=occ_end,
                is_primary=(idx == 0),
                notes=f"Bookable on BookMyShow: {bms_url}",
            )

        _ensure_source(db, experience_id=exp.id, label="BookMyShow Bengaluru Comedy", url=bms_url)
        seeded_slugs.append(show["slug"])

    return seeded_slugs


def seed_dec2026_birdwalk_and_comedy(db: Session) -> dict[str, object]:
    bird_slug = _seed_bird_walk(db)
    comedy_slugs = _seed_comedy_events(db)
    db.commit()
    return {"bird_walk": bird_slug, "comedy_shows": comedy_slugs}


def main() -> None:
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as db:
        bind_rls_context(db)
        result = seed_dec2026_birdwalk_and_comedy(db)
        print("Seeded:", result)
    engine.dispose()


if __name__ == "__main__":
    main()

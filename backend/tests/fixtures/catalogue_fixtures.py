"""Synthetic ORM factory helpers strictly for automated tests."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.models.catalogue import Category, Experience, ExperienceCategory, ExperienceMedia
from app.models.enums import (
    ExperienceDifficulty,
    ExperienceType,
    MediaType,
    PublicationStatus,
    UserStatus,
    VerificationStatus,
)
from app.models.users import User
from sqlalchemy.orm import Session


def create_synthetic_category(
    db: Session,
    *,
    slug: str = "synthetic-nature",
    name: str = "Synthetic Nature",
    display_order: int = 1,
    is_active: bool = True,
) -> Category:
    category = Category(
        slug=slug,
        name=name,
        description="Synthetic category for automated test verification.",
        icon_name="trees",
        display_order=display_order,
        is_active=is_active,
    )
    db.add(category)
    db.flush()
    return category


def create_synthetic_experience(
    db: Session,
    *,
    slug: str | None = None,
    title: str = "Synthetic Morning Botanical Walk",
    city: str = "Bengaluru",
    experience_type: str = ExperienceType.DIY.value,
    publication_status: str = PublicationStatus.PUBLISHED.value,
    verification_status: str = VerificationStatus.VERIFIED.value,
    last_verified_at: datetime | None = None,
    estimated_duration_minutes: int | None = 90,
    estimated_cost_min_minor: int | None = 0,
    estimated_cost_max_minor: int | None = 25000,
    categories: list[Category] | None = None,
) -> Experience:
    unique_suffix = uuid.uuid4().hex[:8]
    effective_verified_at = last_verified_at
    if (
        effective_verified_at is None
        and publication_status == PublicationStatus.PUBLISHED.value
        and verification_status == VerificationStatus.VERIFIED.value
    ):
        effective_verified_at = datetime.now(UTC)

    experience = Experience(
        slug=slug or f"synthetic-exp-{unique_suffix}",
        title=title,
        short_description="Synthetic test experience summary for automated checks.",
        detailed_description="Synthetic detailed guide used solely in isolated test runs.",
        city=city,
        state="Karnataka",
        country="India",
        location_name="Synthetic Test Park, Bengaluru",
        latitude=Decimal("12.971600"),
        longitude=Decimal("77.594600"),
        experience_type=experience_type,
        estimated_cost_min_minor=estimated_cost_min_minor,
        estimated_cost_max_minor=estimated_cost_max_minor,
        currency="INR",
        estimated_duration_minutes=estimated_duration_minutes,
        estimated_travel_duration_minutes=25,
        travel_duration_assumptions="Synthetic metro + short walk baseline.",
        difficulty=ExperienceDifficulty.EASY.value,
        suitable_companions=["SOLO", "FRIENDS"],
        transport_options=["METRO", "WALKING"],
        best_time_to_visit="06:30 - 09:00",
        seasonality="Year-round",
        opening_hours={"daily": "06:00-18:00"},
        access_restrictions="None in synthetic test fixture.",
        safety_information="Stay on marked paths.",
        accessibility_information="Paved paths available.",
        diy_instructions="Begin at the main gate and follow the outer loop.",
        external_booking_links=[],
        verification_status=verification_status,
        last_verified_at=effective_verified_at,
        publication_status=publication_status,
        media_attribution=[{"source": "synthetic-fixture", "license": "CC0-1.0"}],
    )
    db.add(experience)
    db.flush()

    db.add(
        ExperienceMedia(
            experience_id=experience.id,
            media_type=MediaType.ILLUSTRATION.value,
            url="/illustrations/synthetic-trail.svg",
            alt_text="Synthetic trail illustration",
            attribution_text="CRAYZME Test Fixture",
            license_name="CC0-1.0",
            display_order=0,
            is_primary=True,
        )
    )

    if categories:
        for idx, category in enumerate(categories):
            db.add(
                ExperienceCategory(
                    experience_id=experience.id,
                    category_id=category.id,
                    is_primary=(idx == 0),
                )
            )
    db.flush()
    return experience


def create_synthetic_user(db: Session, *, display_name: str = "Test Explorer") -> User:
    user = User(
        display_name=display_name,
        email=f"explorer-{uuid.uuid4().hex[:8]}@example.test",
        status=UserStatus.ACTIVE.value,
    )
    db.add(user)
    db.flush()
    return user

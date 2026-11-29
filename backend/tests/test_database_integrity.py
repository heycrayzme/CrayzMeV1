"""Real PostgreSQL database integrity constraint verification tests."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from app.models.catalogue import Experience
from app.models.enums import (
    CompletionVerificationStatus,
    JourneyStatus,
    PublicationStatus,
    VerificationStatus,
    XPSourceType,
)
from app.models.gamification import Achievement, PassportStamp, UserAchievement, XPLedger
from app.models.journeys import ExperienceVisit, Feedback, Journey
from app.models.users import UserIdentity, UserPreference
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.fixtures.catalogue_fixtures import create_synthetic_experience, create_synthetic_user


def test_unique_user_identity_per_provider_project_subject(db_session: Session) -> None:
    user_1 = create_synthetic_user(db_session)
    user_2 = create_synthetic_user(db_session)

    db_session.add(
        UserIdentity(
            user_id=user_1.id,
            provider="firebase_google",
            provider_project_id="crayzme-prod",
            external_subject="google-sub-123",
            email_verified=True,
        )
    )
    db_session.flush()

    db_session.add(
        UserIdentity(
            user_id=user_2.id,
            provider="firebase_google",
            provider_project_id="crayzme-prod",
            external_subject="google-sub-123",
            email_verified=True,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_one_preference_profile_per_user(db_session: Session) -> None:
    user = create_synthetic_user(db_session)
    db_session.add(UserPreference(user_id=user.id, preferred_city="Bengaluru"))
    db_session.flush()

    db_session.add(UserPreference(user_id=user.id, preferred_city="Mysuru"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_experience_constraints_reject_invalid_cost_duration_coords_and_publication(
    db_session: Session,
) -> None:
    with pytest.raises(IntegrityError):
        db_session.add(
            Experience(
                slug="neg-cost",
                title="Negative Cost",
                short_description="Invalid negative cost.",
                detailed_description="Invalid.",
                city="Bengaluru",
                state="Karnataka",
                location_name="Bengaluru",
                estimated_cost_min_minor=-100,
            )
        )
        db_session.flush()
    db_session.rollback()

    with pytest.raises(IntegrityError):
        db_session.add(
            Experience(
                slug="zero-duration",
                title="Zero Duration",
                short_description="Invalid duration.",
                detailed_description="Invalid.",
                city="Bengaluru",
                state="Karnataka",
                location_name="Bengaluru",
                estimated_duration_minutes=0,
            )
        )
        db_session.flush()
    db_session.rollback()

    with pytest.raises(IntegrityError):
        db_session.add(
            Experience(
                slug="bad-coords",
                title="Bad Coords",
                short_description="Invalid latitude.",
                detailed_description="Invalid.",
                city="Bengaluru",
                state="Karnataka",
                location_name="Bengaluru",
                latitude=Decimal("95.000000"),
                longitude=Decimal("77.500000"),
            )
        )
        db_session.flush()
    db_session.rollback()

    with pytest.raises(IntegrityError):
        db_session.add(
            Experience(
                slug="unverified-published",
                title="Unverified Published",
                short_description="Cannot publish unverified record.",
                detailed_description="Blocked by check constraint.",
                city="Bengaluru",
                state="Karnataka",
                location_name="Bengaluru",
                estimated_duration_minutes=60,
                verification_status=VerificationStatus.PENDING.value,
                publication_status=PublicationStatus.PUBLISHED.value,
            )
        )
        db_session.flush()
    db_session.rollback()


def test_duplicate_passport_stamp_prevented_while_repeat_visits_allowed(
    db_session: Session,
) -> None:
    user = create_synthetic_user(db_session)
    exp = create_synthetic_experience(db_session)

    journey = Journey(user_id=user.id, experience_id=exp.id, status=JourneyStatus.COMPLETED.value)
    db_session.add(journey)
    db_session.flush()

    visit_1 = ExperienceVisit(
        user_id=user.id,
        experience_id=exp.id,
        journey_id=journey.id,
        visit_number=1,
        visited_at=datetime.now(UTC),
        completion_verification_status=CompletionVerificationStatus.VERIFIED.value,
        verified_at=datetime.now(UTC),
    )
    visit_2 = ExperienceVisit(
        user_id=user.id,
        experience_id=exp.id,
        journey_id=journey.id,
        visit_number=2,
        visited_at=datetime.now(UTC),
        completion_verification_status=CompletionVerificationStatus.VERIFIED.value,
        verified_at=datetime.now(UTC),
    )
    db_session.add_all([visit_1, visit_2])
    db_session.flush()

    db_session.add(
        PassportStamp(
            user_id=user.id,
            experience_id=exp.id,
            first_verified_visit_id=visit_1.id,
            stamp_code="BLR-STAMP-001",
        )
    )
    db_session.flush()

    db_session.add(
        PassportStamp(
            user_id=user.id,
            experience_id=exp.id,
            first_verified_visit_id=visit_2.id,
            stamp_code="BLR-STAMP-002",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_xp_idempotency_achievements_and_feedback_constraints(db_session: Session) -> None:
    user_1 = create_synthetic_user(db_session)
    user_2 = create_synthetic_user(db_session)
    exp = create_synthetic_experience(db_session)
    db_session.commit()

    db_session.add(
        XPLedger(
            user_id=user_1.id,
            source_type=XPSourceType.PASSPORT_STAMP.value,
            idempotency_key="stamp:1",
            xp_delta=100,
            description="First stamp",
        )
    )
    db_session.add(
        XPLedger(
            user_id=user_2.id,
            source_type=XPSourceType.PASSPORT_STAMP.value,
            idempotency_key="stamp:1",
            xp_delta=100,
            description="Different user same idempotency key is allowed",
        )
    )
    db_session.flush()

    db_session.add(
        XPLedger(
            user_id=user_1.id,
            source_type=XPSourceType.PASSPORT_STAMP.value,
            idempotency_key="stamp:1",
            xp_delta=100,
            description="Duplicate transaction for same user",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    achievement = Achievement(
        code="FIRST_STAMP",
        title="First Stamp",
        description="Earned your first verified Passport stamp.",
        xp_reward=50,
        criteria_summary="1 verified Passport stamp",
    )
    db_session.add(achievement)
    db_session.flush()

    db_session.add(UserAchievement(user_id=user_1.id, achievement_id=achievement.id))
    db_session.flush()

    db_session.add(UserAchievement(user_id=user_1.id, achievement_id=achievement.id))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    db_session.add(Feedback(user_id=user_1.id, experience_id=exp.id, rating=6))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

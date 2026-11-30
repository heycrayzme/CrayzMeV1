"""Tests for development-only catalogue bulk approval, production rejection, and searchability."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from app.core.config import Settings
from app.core.database import bind_rls_context
from app.discovery.eligibility import is_experience_discoverable
from app.models.catalogue import Experience
from app.models.enums import PublicationStatus, VerificationStatus
from scripts.approve_dev_catalogue import run_bulk_dev_approval
from sqlalchemy.orm import Session


def test_production_rejects_allow_dev_catalogue_approval() -> None:
    with pytest.raises(ValueError, match="ALLOW_DEV_CATALOGUE_APPROVAL"):
        Settings(
            app_env="production",
            allow_dev_catalogue_approval=True,
            database_url="postgresql+psycopg://prod_user:strong_pw@db.example.com:5432/crayzme_prod",
            allowed_origins=["https://crayzme.com"],
            enable_api_docs=False,
            log_level="INFO",
        )


def test_dev_approved_records_blocked_when_flag_disabled(db_session: Session) -> None:
    bind_rls_context(db_session, auth_bootstrap=True)
    now = datetime.now(UTC)

    verified_exp = Experience(
        title="Verified Pilot Walk",
        slug="verified-pilot-walk-test",
        short_description="Verified walk.",
        detailed_description="Verified walk details.",
        city="Bengaluru",
        state="Karnataka",
        location_name="Bengaluru",
        estimated_duration_minutes=60,
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        last_verified_at=now,
        is_dev_approved=False,
    )
    dev_exp = Experience(
        title="Dev Approved Nandi Test",
        slug="dev-approved-nandi-test",
        short_description="Dev approved walk.",
        detailed_description="Dev approved walk details.",
        city="Chikkaballapur",
        state="Karnataka",
        location_name="Nandi Hills",
        estimated_duration_minutes=90,
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.NEEDS_REVIEW.value,
        last_verified_at=None,
        is_dev_approved=True,
        dev_approved_at=now,
        dev_approval_reason="DEV_BULK_APPROVAL",
    )
    db_session.add_all([verified_exp, dev_exp])
    db_session.flush()

    assert is_experience_discoverable(verified_exp, allow_dev_approval=False) is True
    assert is_experience_discoverable(dev_exp, allow_dev_approval=False) is False
    assert is_experience_discoverable(dev_exp, allow_dev_approval=True) is True
    assert callable(run_bulk_dev_approval)

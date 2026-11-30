"""Day 5 Batch B.1 sharing remediation tests: all 5 types, dev policy, PNGs, idempotency."""

from __future__ import annotations

import struct
from datetime import UTC, datetime

from app.core.database import bind_rls_context
from app.models.catalogue import Experience
from app.models.enums import (
    PassportStampStatus,
    PublicationStatus,
    VerificationStatus,
)
from app.models.gamification import Achievement, PassportStamp, UserAchievement
from app.models.growth import CampaignEntitlement, GrowthCampaign
from app.models.journeys import ExperienceVisit
from app.sharing.card_renderer import FORMAT_DIMENSIONS, render_share_card_png
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.test_day5_batch_b_sharing_and_growth import _setup_batch_b_actors


def test_b1_all_five_share_types_optional_fields_png_formats_and_idempotency(
    test_settings, db_session: Session
):
    client, user_a, user_b, admin = _setup_batch_b_actors(test_settings, db_session)
    user_a.display_name = "Aarav — Bengaluru Café Explorer With A Very Long Name"
    db_session.flush()

    verified_exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.is_suspended.is_(False),
        )
    )
    assert verified_exp is not None

    visit = ExperienceVisit(
        user_id=user_a.id,
        experience_id=verified_exp.id,
        visit_number=1,
        visited_at=datetime.now(UTC),
        completion_source="USER_CONFIRMED",
        completion_verification_status="VERIFIED",
    )
    db_session.add(visit)
    db_session.flush()

    stamp = PassportStamp(
        user_id=user_a.id,
        experience_id=verified_exp.id,
        canonical_experience_id=verified_exp.id,
        first_verified_visit_id=visit.id,
        stamp_code="B1-STAMP-1",
        experience_title_snapshot=verified_exp.title,
        category_snapshot="nature-outdoors",
        status=PassportStampStatus.ACTIVE.value,
        first_verified_at=datetime.now(UTC),
        verified_visit_count=1,
    )
    ach = Achievement(
        code="B1_ACH_1",
        title="Bengaluru Trailblazer",
        description="Completed your first verified experience.",
        achievement_category="EXPLORATION",
        criteria_summary="Complete 1 verified experience.",
        xp_reward=50,
    )
    db_session.add_all([stamp, ach])
    db_session.flush()
    db_session.add(
        UserAchievement(
            user_id=user_a.id,
            achievement_id=ach.id,
            status="ACTIVE",
            earned_at=datetime.now(UTC),
        )
    )
    camp = db_session.scalar(select(GrowthCampaign))
    assert camp is not None
    db_session.add(
        CampaignEntitlement(
            user_id=user_a.id,
            campaign_id=camp.id,
            entitlement_code="FOUNDING_EXPLORER",
            status="ACTIVE",
        )
    )
    db_session.commit()

    elig = client.get("/api/v1/me/shares/eligibility", headers={"Authorization": "Bearer tok-a"})
    assert elig.status_code == 200
    assert elig.json() == {"has_personality": True, "has_founding_explorer": True}

    share_cases = [
        ("PERSONALITY_CARD", None),
        ("PASSPORT_STAMP", str(stamp.id)),
        ("ACHIEVEMENT_CARD", "B1_ACH_1"),
        ("EXPERIENCE_RECOMMENDATION", str(verified_exp.id)),
        ("FOUNDING_EXPLORER", None),
    ]

    for stype, sid in share_cases:
        # 1. Defaults: optional fields off
        prev_default = client.post(
            "/api/v1/me/shares/preview",
            json={"share_type": stype, "source_id": sid},
            headers={"Authorization": "Bearer tok-a"},
        )
        assert prev_default.status_code == 200, prev_default.text
        p_def = prev_default.json()["public_payload"]
        assert "display_name" not in p_def
        assert "month_year" not in p_def
        assert "participated_month_year" not in p_def
        assert user_a.email not in str(p_def)

        # 2. Both optional fields enabled
        prev_opt = client.post(
            "/api/v1/me/shares/preview",
            json={
                "share_type": stype,
                "source_id": sid,
                "optional_fields": {"include_display_name": True, "include_month_year": True},
            },
            headers={"Authorization": "Bearer tok-a"},
        )
        assert prev_opt.status_code == 200, prev_opt.text
        p_opt = prev_opt.json()["public_payload"]
        assert "display_name" in p_opt
        assert "month_year" in p_opt

        # 3. PNG download across all 4 formats
        for fmt, (exp_w, exp_h) in FORMAT_DIMENSIONS.items():
            img = client.post(
                f"/api/v1/me/shares/preview/image?card_format={fmt}",
                json={
                    "share_type": stype,
                    "source_id": sid,
                    "optional_fields": {"include_display_name": True, "include_month_year": True},
                },
                headers={"Authorization": "Bearer tok-a"},
            )
            assert img.status_code == 200
            assert img.headers["content-type"] == "image/png"
            data = img.content
            assert data[:8] == b"\x89PNG\r\n\x1a\n"
            w, h = struct.unpack(">II", data[16:24])
            assert (w, h) == (exp_w, exp_h)
            assert len(data) > 2000

    # 4. Idempotent public link creation
    idem_key = "b1-idem-key-001"
    created1 = client.post(
        "/api/v1/me/shares",
        json={
            "share_type": "PERSONALITY_CARD",
            "consent_confirmed": True,
            "expires_in_days": 30,
            "idempotency_key": idem_key,
        },
        headers={"Authorization": "Bearer tok-a"},
    )
    assert created1.status_code == 201
    created2 = client.post(
        "/api/v1/me/shares",
        json={
            "share_type": "PERSONALITY_CARD",
            "consent_confirmed": True,
            "expires_in_days": 30,
            "idempotency_key": idem_key,
        },
        headers={"Authorization": "Bearer tok-a"},
    )
    assert created2.status_code == 201
    assert created1.json()["id"] == created2.json()["id"]
    assert created1.json()["opaque_token"] == created2.json()["opaque_token"]

    # 5. Account B cannot revoke Account A's share
    rev_b = client.post(
        f"/api/v1/me/shares/{created1.json()['id']}/revoke",
        headers={"Authorization": "Bearer tok-b"},
    )
    assert rev_b.status_code == 404


def test_b1_dev_catalogue_experience_preview_download_and_public_link_restriction(
    test_settings, db_session: Session, monkeypatch
):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("ALLOW_DEV_CATALOGUE_APPROVAL", "true")
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        client, user_a, _, _ = _setup_batch_b_actors(test_settings, db_session)
        bind_rls_context(db_session, auth_bootstrap=True)

        dev_exp = Experience(
            slug="b1-dev-only-experience",
            title="Hogenakkal Waterfall & Coracle Ride",
            short_description="Scenic waterfall viewpoints and seasonal coracle ride.",
            detailed_description="Detailed dev experience description.",
            city="Bengaluru",
            state="Tamil Nadu",
            locality="Dharmapuri",
            location_name="Hogenakkal Falls",
            experience_type="DIY",
            publication_status=PublicationStatus.REVIEW_REQUIRED.value,
            verification_status=VerificationStatus.NEEDS_REVIEW.value,
            is_dev_approved=True,
            dev_approved_at=datetime.now(UTC),
            is_suspended=False,
        )
        suspended_exp = Experience(
            slug="b1-suspended-experience",
            title="Suspended Experience",
            short_description="Suspended.",
            detailed_description="Suspended.",
            city="Bengaluru",
            state="Karnataka",
            location_name="Bengaluru",
            experience_type="DIY",
            publication_status=PublicationStatus.REVIEW_REQUIRED.value,
            verification_status=VerificationStatus.NEEDS_REVIEW.value,
            is_suspended=True,
        )
        db_session.add_all([dev_exp, suspended_exp])
        db_session.commit()

        # Dev-approved experience: preview + PNG allowed in dev, public link blocked (409)
        prev = client.post(
            "/api/v1/me/shares/preview",
            json={"share_type": "EXPERIENCE_RECOMMENDATION", "source_id": str(dev_exp.id)},
            headers={"Authorization": "Bearer tok-a"},
        )
        assert prev.status_code == 200, prev.text
        body = prev.json()
        assert body["is_development_content"] is True
        assert body["public_link_allowed"] is False
        assert "independently verified" in body["public_link_restriction_reason"]

        png = client.post(
            "/api/v1/me/shares/preview/image?card_format=og",
            json={"share_type": "EXPERIENCE_RECOMMENDATION", "source_id": str(dev_exp.id)},
            headers={"Authorization": "Bearer tok-a"},
        )
        assert png.status_code == 200
        assert png.content[:8] == b"\x89PNG\r\n\x1a\n"

        pub = client.post(
            "/api/v1/me/shares",
            json={
                "share_type": "EXPERIENCE_RECOMMENDATION",
                "source_id": str(dev_exp.id),
                "consent_confirmed": True,
            },
            headers={"Authorization": "Bearer tok-a"},
        )
        assert pub.status_code == 409
        assert "independently verified" in pub.json()["error"]["message"]

        # Suspended experience: clearly rejected with 409
        susp = client.post(
            "/api/v1/me/shares/preview",
            json={"share_type": "EXPERIENCE_RECOMMENDATION", "source_id": str(suspended_exp.id)},
            headers={"Authorization": "Bearer tok-a"},
        )
        assert susp.status_code == 409
        assert "suspended" in susp.json()["error"]["message"].lower()
    finally:
        get_settings.cache_clear()


def test_b1_png_unicode_and_all_dimensions():
    for fmt, (ew, eh) in FORMAT_DIMENSIONS.items():
        png = render_share_card_png(
            share_type="PERSONALITY_CARD",
            public_payload={
                "personality_name": "Adrenaline Seeker — Bengaluru",
                "tagline": "Mountains, trails & bold movement • Café stops",
                "display_name": "Vivek Mj — Explorer with an extra long display name",
                "month_year": "November 2026",
                "general_location": "Indiranagar, Bengaluru",
                "is_development_content": True,
            },
            card_format=fmt,
        )
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        w, h = struct.unpack(">II", png[16:24])
        assert (w, h) == (ew, eh)
        assert len(png) > 2000

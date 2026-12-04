"""Day 5 Batch B acceptance tests: Sharing, Branding, Referrals, Campaigns, and Growth."""

from __future__ import annotations

import struct
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.growth.campaign_service import seed_default_growth_campaigns
from app.main import create_app
from app.models.catalogue import Experience
from app.models.enums import (
    CampaignStatus,
    CompletionVerificationStatus,
    PassportStampStatus,
    PublicationStatus,
    ShareStatus,
    UserRole,
    VerificationStatus,
)
from app.models.gamification import (
    Achievement,
    CompletionVerificationRequest,
    PassportStamp,
    UserAchievement,
)
from app.models.growth import (
    CampaignEntitlement,
    GrowthCampaign,
    PublicShare,
)
from app.models.journeys import ExperienceVisit
from app.models.users import User, UserIdentity, UserPreference
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from app.sharing.card_renderer import render_share_card_svg
from app.sharing.retention import cleanup_expired_and_revoked_shares
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


_CREATED_ENGINES: list = []


@pytest.fixture(autouse=True)
def _dispose_created_engines():
    yield
    while _CREATED_ENGINES:
        _CREATED_ENGINES.pop().dispose()


def _setup_batch_b_actors(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(
        email="share-a@crayzme.test",
        display_name="Aarav",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
        crayz_personality_type="CURIOUS_NOMAD",
        secondary_personality_type="NATURE_EXPLORER",
        onboarding_status="COMPLETED",
        onboarding_completed_at=datetime.now(UTC),
    )
    user_b = User(
        email="share-b@crayzme.test",
        display_name="Diya",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
        crayz_personality_type="HERITAGE_EXPLORER",
        onboarding_status="COMPLETED",
        onboarding_completed_at=datetime.now(UTC),
    )
    admin = User(
        email="share-admin@crayzme.test",
        display_name="Campaign Admin",
        home_city="Bengaluru",
        role=UserRole.ADMIN.value,
    )
    db_session.add_all([user_a, user_b, admin])
    db_session.flush()

    for idx, usr in enumerate((user_a, user_b, admin), start=1):
        db_session.add(
            UserIdentity(
                user_id=usr.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject=f"uid-batchb-{idx}",
            )
        )
        db_session.add(UserPreference(user_id=usr.id))

    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    seed_default_growth_campaigns(db_session)
    db_session.commit()

    fake_auth = FakeAuthProvider(
        {
            "tok-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-batchb-1",
                email=user_a.email,
                email_verified=True,
                auth_time=datetime.now(UTC),
            ),
            "tok-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-batchb-2",
                email=user_b.email,
                email_verified=True,
                auth_time=datetime.now(UTC),
            ),
            "tok-admin": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-batchb-3",
                email=admin.email,
                email_verified=True,
                auth_time=datetime.now(UTC),
            ),
        }
    )
    fake_auth.delete_identity = lambda _subj: True
    settings = test_settings.model_copy(update={"enable_auth": True})
    app = create_app(settings_override=settings)
    _CREATED_ENGINES.append(app.state.engine)
    app.state.auth_provider = fake_auth
    client = TestClient(app)
    return client, user_a, user_b, admin


def _png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert png_bytes[12:16] == b"IHDR"
    return struct.unpack(">II", png_bytes[16:24])


def _seed_verified_stamp_and_achievement(
    db_session: Session, user: User
) -> tuple[PassportStamp, Experience]:
    bind_rls_context(db_session, auth_bootstrap=True)
    exp = db_session.scalar(
        select(Experience).where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
    )
    assert exp is not None
    visit = ExperienceVisit(
        user_id=user.id,
        experience_id=exp.id,
        visit_number=1,
        visited_at=datetime.now(UTC) - timedelta(days=2),
        completion_source="USER_CONFIRMED",
        completion_verification_status=CompletionVerificationStatus.VERIFIED.value,
    )
    db_session.add(visit)
    db_session.flush()

    verif = CompletionVerificationRequest(
        user_id=user.id,
        visit_id=visit.id,
        experience_id=exp.id,
        verification_method="PHOTO_EVIDENCE",
        status=CompletionVerificationStatus.VERIFIED.value,
        claimed_visit_date=datetime.now(UTC).date(),
        evidence_consent_at=datetime.now(UTC),
    )
    db_session.add(verif)
    db_session.flush()

    stamp = PassportStamp(
        user_id=user.id,
        experience_id=exp.id,
        canonical_experience_id=exp.id,
        stamp_code=f"STAMP-{str(exp.id)[:8].upper()}",
        first_verified_visit_id=visit.id,
        first_verified_at=visit.visited_at,
        verified_visit_count=1,
        status=PassportStampStatus.ACTIVE.value,
    )
    db_session.add(stamp)

    ach = db_session.scalar(select(Achievement).where(Achievement.code == "CRAYZ_JOURNEY_BEGINS"))
    if ach is None:
        ach = Achievement(
            code="CRAYZ_JOURNEY_BEGINS",
            title="CRAYZ Journey Begins",
            description="Completed onboarding and unlocked your first explorer milestone.",
            criteria_summary="Complete onboarding",
            icon_key="sparkles",
            achievement_category="MILESTONE",
        )
        db_session.add(ach)
        db_session.flush()

    existing_ua = db_session.scalar(
        select(UserAchievement).where(
            UserAchievement.user_id == user.id, UserAchievement.achievement_id == ach.id
        )
    )
    if existing_ua is None:
        db_session.add(
            UserAchievement(
                user_id=user.id,
                achievement_id=ach.id,
                status="ACTIVE",
                qualification_source="ONBOARDING",
                earned_at=datetime.now(UTC),
            )
        )
    db_session.commit()
    return stamp, exp


def test_sharing_privacy_consent_all_types_png_and_revocation(test_settings, db_session: Session):
    client, user_a, user_b, _ = _setup_batch_b_actors(test_settings, db_session)
    stamp, exp = _seed_verified_stamp_and_achievement(db_session, user_a)
    headers_a = {"Authorization": "Bearer tok-a"}
    headers_b = {"Authorization": "Bearer tok-b"}

    # 1. Private by default: zero shares initially
    assert client.get("/api/v1/me/shares", headers=headers_a).json() == []

    # 2. Preview without creating public share; optional fields off by default
    prev = client.post(
        "/api/v1/me/shares/preview",
        headers=headers_a,
        json={"share_type": "PASSPORT_STAMP", "source_id": str(stamp.id)},
    )
    assert prev.status_code == 200
    prev_body = prev.json()
    assert len(prev_body["consent_notices"]) == 4
    assert "display_name" not in prev_body["public_payload"]
    assert "month_year" not in prev_body["public_payload"]
    assert "email" not in prev_body["public_payload"]
    assert client.get("/api/v1/me/shares", headers=headers_a).json() == []

    # 3. Explicit consent required (consent_confirmed=False -> 422)
    no_consent = client.post(
        "/api/v1/me/shares",
        headers=headers_a,
        json={
            "share_type": "PASSPORT_STAMP",
            "source_id": str(stamp.id),
            "consent_confirmed": False,
        },
    )
    assert no_consent.status_code == 422

    # 4. Download preview PNG in all 4 formats without creating public link
    expected_dims = {
        "square": (1080, 1080),
        "portrait": (1080, 1350),
        "story": (1080, 1920),
        "og": (1200, 630),
    }
    artifact_dir = Path(
        r"C:\Users\DELL\.gemini\antigravity\brain\a276ecf9-fdce-41e6-8db4-b30c259e9ac0"
    )
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for fmt, dims in expected_dims.items():
        t0 = time.perf_counter()
        img_res = client.post(
            f"/api/v1/me/shares/preview/image?card_format={fmt}",
            headers=headers_a,
            json={"share_type": "PERSONALITY_CARD"},
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        assert img_res.status_code == 200, img_res.text
        assert img_res.headers["content-type"] == "image/png"
        assert _png_dimensions(img_res.content) == dims
        assert elapsed_ms < 3000
        if fmt in ("square", "story"):
            (artifact_dir / f"day5_batch_b_personality_{fmt}.png").write_bytes(img_res.content)

    # SVG XSS escaping check
    svg = render_share_card_svg(
        share_type="PERSONALITY_CARD",
        public_payload={"title": "<script>alert(1)</script>", "tagline": "Safe & Sound"},
        card_format="square",
    )
    assert "<script>" not in svg
    assert "&lt;script&gt;" in svg

    # 5. Create active shares for PERSONALITY_CARD, PASSPORT_STAMP, ACHIEVEMENT_CARD, EXPERIENCE
    created_tokens: list[tuple[str, str]] = []
    for stype, sid in [
        ("PERSONALITY_CARD", None),
        ("PASSPORT_STAMP", str(stamp.id)),
        ("ACHIEVEMENT_CARD", "CRAYZ_JOURNEY_BEGINS"),
        ("EXPERIENCE_RECOMMENDATION", str(exp.id)),
    ]:
        res = client.post(
            "/api/v1/me/shares",
            headers=headers_a,
            json={
                "share_type": stype,
                "source_id": sid,
                "consent_confirmed": True,
                "expires_in_days": 30,
                "optional_fields": {"include_display_name": True, "include_month_year": True},
            },
        )
        assert res.status_code == 201
        data = res.json()
        assert data["status"] == ShareStatus.ACTIVE.value
        created_tokens.append((data["id"], data["opaque_token"]))

        pub = client.get(f"/api/v1/public/shares/{data['opaque_token']}")
        assert pub.status_code == 200
        assert pub.headers["cache-control"] == "no-store"
        assert pub.headers["x-robots-tag"] == "noindex, nofollow"
        pub_json = pub.json()
        assert pub_json["available"] is True
        assert "email" not in pub_json["public_payload"]

    # 6. Cross-user RLS isolation: user_b cannot read or revoke user_a's share
    share_id, share_tok = created_tokens[0]
    assert client.get(f"/api/v1/me/shares/{share_id}", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/me/shares/{share_id}/revoke", headers=headers_b).status_code == 404

    # 7. Owner revokes share -> immediate UNAVAILABLE publicly
    rev = client.post(f"/api/v1/me/shares/{share_id}/revoke", headers=headers_a)
    assert rev.status_code == 200
    assert rev.json()["status"] == ShareStatus.REVOKED.value
    pub_after = client.get(f"/api/v1/public/shares/{share_tok}")
    assert pub_after.status_code == 200
    assert pub_after.json()["available"] is False
    assert pub_after.json()["status"] == "UNAVAILABLE"

    # 8. Cascade revocation when stamp is revoked
    stamp_share_id, stamp_tok = created_tokens[1]
    bind_rls_context(db_session, auth_bootstrap=True)
    db_stamp = db_session.scalar(select(PassportStamp).where(PassportStamp.id == stamp.id))
    assert db_stamp is not None
    db_stamp.status = PassportStampStatus.REVOKED.value
    db_session.commit()

    pub_stamp_after = client.get(f"/api/v1/public/shares/{stamp_tok}")
    assert pub_stamp_after.json()["available"] is False

    # 9. Expired share resolution & cleanup job
    ach_share_id, ach_tok = created_tokens[2]
    bind_rls_context(db_session, auth_bootstrap=True)
    db_ach_share = db_session.scalar(select(PublicShare).where(PublicShare.id == ach_share_id))
    assert db_ach_share is not None
    db_ach_share.expires_at = datetime.now(UTC) - timedelta(days=1)
    db_session.commit()
    cleaned = cleanup_expired_and_revoked_shares(db_session)
    assert cleaned.expired_count >= 1
    assert client.get(f"/api/v1/public/shares/{ach_tok}").json()["available"] is False

    # 10. Account deletion revokes and removes all user shares
    res_del = client.request(
        "DELETE",
        "/api/v1/me",
        headers=headers_a,
        json={"confirmation_text": "DELETE MY ACCOUNT", "reason": "test_cleanup"},
    )
    assert res_del.status_code == 200
    exp_share_tok = created_tokens[3][1]
    assert client.get(f"/api/v1/public/shares/{exp_share_tok}").json()["available"] is False


def test_campaigns_founding_explorer_concurrency_and_referrals(test_settings, db_session: Session):
    client, user_a, user_b, admin = _setup_batch_b_actors(test_settings, db_session)
    headers_a = {"Authorization": "Bearer tok-a"}
    headers_b = {"Authorization": "Bearer tok-b"}
    headers_admin = {"Authorization": "Bearer tok-admin"}

    # 1. Seeded campaign templates are INACTIVE by default
    campaigns = client.get("/api/v1/admin/campaigns", headers=headers_admin).json()
    assert len(campaigns) >= 7
    assert all(c["status"] == CampaignStatus.INACTIVE.value for c in campaigns)

    # Inactive campaign resolves as active=False publicly
    pub_camp = client.get("/api/v1/public/campaigns/founding-explorer-1000")
    assert pub_camp.status_code == 200
    assert pub_camp.json()["active"] is False

    # 2. Activate a test Founding Explorer campaign with capacity=2
    fe = next(c for c in campaigns if c["campaign_code"] == "FOUNDING_EXPLORER_1000")
    upd = client.patch(
        f"/api/v1/admin/campaigns/{fe['id']}",
        headers=headers_admin,
        json={"status": "ACTIVE", "capacity": 2},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "ACTIVE"

    # Create 10 extra users and test 20-thread concurrency for Founding Explorer capacity=2
    bind_rls_context(db_session, auth_bootstrap=True)
    extra_users: list[User] = []
    for i in range(10):
        u = User(
            email=f"race-{i}@crayzme.test",
            display_name=f"Race {i}",
            home_city="Bengaluru",
            role=UserRole.EXPLORER.value,
            onboarding_status="COMPLETED",
        )
        db_session.add(u)
        extra_users.append(u)
    db_session.commit()

    engine = build_engine(test_settings)
    factory = build_session_factory(engine)
    try:

        def _award_worker(uid):
            from app.growth.campaign_service import try_award_founding_explorer

            with factory() as s:
                bind_rls_context(s, auth_bootstrap=True)
                usr = s.scalar(select(User).where(User.id == uid))
                assert usr is not None
                ent = try_award_founding_explorer(s, user=usr)
                s.commit()
                return ent is not None

        with ThreadPoolExecutor(max_workers=20) as pool:
            # Submit each user twice to also test duplicate entitlement race
            futures = [pool.submit(_award_worker, u.id) for u in extra_users for _ in range(2)]
            results = [f.result() for f in futures]
    finally:
        engine.dispose()

    assert 2 <= sum(1 for r in results if r) <= 4

    bind_rls_context(db_session, auth_bootstrap=True)
    fe_row = db_session.scalar(
        select(GrowthCampaign).where(GrowthCampaign.campaign_code == "FOUNDING_EXPLORER_1000")
    )
    assert fe_row is not None
    assert fe_row.issued_count == 2
    ent_count = len(
        db_session.scalars(
            select(CampaignEntitlement).where(CampaignEntitlement.campaign_id == fe_row.id)
        ).all()
    )
    assert ent_count == 2

    # 3. Referral link creation, resolution, self-referral block, and guest attribution claim
    ref_res = client.post("/api/v1/me/referrals", headers=headers_a, json={})
    assert ref_res.status_code == 201
    ref_data = ref_res.json()
    ref_code = ref_data["opaque_code"]

    pub_ref = client.get(f"/api/v1/public/referrals/{ref_code}")
    assert pub_ref.status_code == 200
    assert pub_ref.json()["valid"] is True

    # Self-referral blocked
    self_claim = client.post(
        "/api/v1/public/attribution/claim",
        headers=headers_a,
        json={"referral_code": ref_code},
    )
    assert self_claim.status_code == 200
    assert self_claim.json()["attributed"] is False

    # User B claims referral attribution (first touch wins)
    claim_b = client.post(
        "/api/v1/public/attribution/claim",
        headers=headers_b,
        json={"referral_code": ref_code},
    )
    assert claim_b.status_code == 200
    assert claim_b.json()["attributed"] is True
    assert claim_b.json()["attribution_type"] == "REFERRAL"

    # Ask CRAYZ deterministic Batch B responses (AI_ENABLED=false)
    for prompt_text, expected_substr in [
        ("How do I share my CRAYZ personality?", "Share Personality"),
        ("Can anyone see my whole Passport?", "private by default"),
        ("What is Founding Explorer?", "1,000"),
        ("How do I invite a friend with a referral link?", "never awards XP"),
        ("How do I revoke a shared link?", "Revoke"),
    ]:
        turn = client.post(
            "/api/v1/discovery/ask",
            headers=headers_a,
            json={"message": prompt_text, "session_key": "batchb-chat"},
        )
        assert turn.status_code == 200
        assert expected_substr.lower() in turn.json()["assistant_message"].lower()

    # Admin growth summary returns aggregate counts with zero user PII
    summary = client.get("/api/v1/admin/growth/summary", headers=headers_admin)
    assert summary.status_code == 200
    s_json = summary.json()
    assert s_json["referral_link_opens"] >= 1
    assert s_json["attributed_registrations"] >= 1
    assert s_json["founding_explorer"]["issued_count"] == 2
    assert "email" not in str(s_json).lower()

    # Reset campaign back to INACTIVE so clean state is preserved
    client.patch(
        f"/api/v1/admin/campaigns/{fe['id']}",
        headers=headers_admin,
        json={"status": "INACTIVE"},
    )


def test_batch_b_security_edge_cases_attribution_and_regression(test_settings, db_session: Session):
    from app.gamification.achievement_rules import ACHIEVEMENT_SPECS
    from app.growth.attribution import mark_attribution_stage
    from app.growth.campaign_service import try_award_founding_explorer
    from app.models.catalogue import Category

    client, user_a, user_b, admin = _setup_batch_b_actors(test_settings, db_session)
    stamp, exp = _seed_verified_stamp_and_achievement(db_session, user_a)
    headers_a = {"Authorization": "Bearer tok-a"}
    headers_b = {"Authorization": "Bearer tok-b"}
    headers_admin = {"Authorization": "Bearer tok-admin"}

    # 1. Non-admin forbidden on admin campaign endpoints
    assert client.get("/api/v1/admin/campaigns", headers=headers_a).status_code == 403
    assert client.get("/api/v1/admin/growth/summary", headers=headers_a).status_code == 403

    # 2. Admin campaign create & public campaign active resolution
    created_camp = client.post(
        "/api/v1/admin/campaigns",
        headers=headers_admin,
        json={
            "campaign_code": "BLR_TEST_QR",
            "campaign_slug": "blr-test-qr",
            "name": "Bengaluru Test QR",
            "campaign_type": "ORGANIC_SOCIAL",
            "channel": "QR_POSTER",
            "public_description": "Isolated test QR campaign.",
            "cta_label": "Discover my CRAYZ",
            "status": "ACTIVE",
        },
    )
    assert created_camp.status_code == 201
    pub_camp = client.get("/api/v1/public/campaigns/blr-test-qr")
    assert pub_camp.status_code == 200
    assert pub_camp.json()["active"] is True

    # 3. Claim campaign attribution for user_a + mark stages + duplicate claim idempotency
    claim_a = client.post(
        "/api/v1/public/attribution/claim",
        headers=headers_a,
        json={"campaign_slug": "blr-test-qr"},
    )
    assert claim_a.status_code == 200
    assert claim_a.json()["attributed"] is True
    dup_claim = client.post(
        "/api/v1/public/attribution/claim",
        headers=headers_a,
        json={"campaign_slug": "blr-test-qr"},
    )
    assert dup_claim.status_code == 200
    assert dup_claim.json()["attributed"] is True
    assert dup_claim.json()["attribution_type"] == "CAMPAIGN"

    mark_attribution_stage(db_session, user_id=user_a.id, stage="ONBOARDING_COMPLETED")
    mark_attribution_stage(db_session, user_id=user_a.id, stage="FIRST_DISCOVERY")
    mark_attribution_stage(db_session, user_id=user_a.id, stage="FIRST_EXPERIENCE_COMPLETED")
    db_session.commit()

    # 4. Synthetic account cannot qualify for Founding Explorer
    campaigns = client.get("/api/v1/admin/campaigns", headers=headers_admin).json()
    fe = next(c for c in campaigns if c["campaign_code"] == "FOUNDING_EXPLORER_1000")
    client.patch(
        f"/api/v1/admin/campaigns/{fe['id']}",
        headers=headers_admin,
        json={"status": "ACTIVE", "capacity": 5},
    )
    bind_rls_context(db_session, auth_bootstrap=True)
    synth_user = User(
        email="synth@example.invalid",
        display_name="Synth",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
        onboarding_status="COMPLETED",
    )
    db_session.add(synth_user)
    db_session.flush()
    assert try_award_founding_explorer(db_session, user=synth_user) is None
    assert try_award_founding_explorer(db_session, user=user_a, is_synthetic=True) is None

    # Award Founding Explorer to user_a, then verify FOUNDING_EXPLORER share & PNG rendering
    ent = try_award_founding_explorer(db_session, user=user_a)
    assert ent is not None
    db_session.commit()

    fe_share = client.post(
        "/api/v1/me/shares",
        headers=headers_a,
        json={
            "share_type": "FOUNDING_EXPLORER",
            "consent_confirmed": True,
            "idempotency_key": "fe-share-idem-1",
        },
    )
    assert fe_share.status_code == 201
    fe_share_dup = client.post(
        "/api/v1/me/shares",
        headers=headers_a,
        json={
            "share_type": "FOUNDING_EXPLORER",
            "consent_confirmed": True,
            "idempotency_key": "fe-share-idem-1",
        },
    )
    assert fe_share_dup.status_code == 201
    assert fe_share_dup.json()["share_type"] == "FOUNDING_EXPLORER"

    # Fetch authenticated share detail + image + public share image & verify metadata-free PNG
    fe_id = fe_share.json()["id"]
    fe_tok = fe_share.json()["opaque_token"]
    assert client.get(f"/api/v1/me/shares/{fe_id}", headers=headers_a).status_code == 200
    my_img = client.get(f"/api/v1/me/shares/{fe_id}/image?card_format=square", headers=headers_a)
    assert my_img.status_code == 200
    pub_img = client.get(f"/api/v1/public/shares/{fe_tok}/image?card_format=og")
    assert pub_img.status_code == 200
    assert pub_img.headers["x-robots-tag"] == "noindex, nofollow"
    for forbidden_chunk in (b"tEXt", b"iTXt", b"zTXt", b"eXIf"):
        assert forbidden_chunk not in pub_img.content
    assert str(user_a.id).encode() not in pub_img.content

    # Save representative generated cards for documentation & visual inspection
    cards_dir = Path(r"D:\crayzme_v1\backend\docs\generated_cards")
    cards_dir.mkdir(parents=True, exist_ok=True)
    for stype, sid, fmt, fname in [
        ("PERSONALITY_CARD", None, "square", "personality_square.png"),
        ("PERSONALITY_CARD", None, "portrait", "personality_portrait.png"),
        ("PERSONALITY_CARD", None, "story", "personality_story.png"),
        ("PERSONALITY_CARD", None, "og", "personality_og.png"),
        ("PASSPORT_STAMP", str(stamp.id), "square", "stamp_square.png"),
        ("ACHIEVEMENT_CARD", "CRAYZ_JOURNEY_BEGINS", "square", "achievement_square.png"),
        ("FOUNDING_EXPLORER", None, "square", "founding_explorer_square.png"),
    ]:
        r_png = client.post(
            f"/api/v1/me/shares/preview/image?card_format={fmt}",
            headers=headers_a,
            json={"share_type": stype, "source_id": sid},
        )
        assert r_png.status_code == 200
        (cards_dir / fname).write_bytes(r_png.content)

    # 5. Suspended catalogue experience invalidates public share; nonexistent token -> UNAVAILABLE
    exp_share = client.post(
        "/api/v1/me/shares",
        headers=headers_a,
        json={
            "share_type": "EXPERIENCE_RECOMMENDATION",
            "source_id": str(exp.id),
            "consent_confirmed": True,
        },
    )
    assert exp_share.status_code == 201
    exp_tok = exp_share.json()["opaque_token"]
    bind_rls_context(db_session, auth_bootstrap=True)
    exp_row = db_session.scalar(select(Experience).where(Experience.id == exp.id))
    assert exp_row is not None
    exp_row.publication_status = PublicationStatus.ARCHIVED.value
    exp_row.is_suspended = True
    db_session.commit()
    assert client.get(f"/api/v1/public/shares/{exp_tok}").json()["available"] is False
    assert client.get("/api/v1/public/shares/nonexistent-tok-xyz").json()["available"] is False

    # Reinstating the experience does NOT auto-republish the revoked share
    exp_row.publication_status = PublicationStatus.PUBLISHED.value
    exp_row.is_suspended = False
    db_session.commit()
    assert client.get(f"/api/v1/public/shares/{exp_tok}").json()["available"] is False

    # 6. Referral list, revoke, and revoked/nonexistent public referral resolution
    ref = client.post("/api/v1/me/referrals", headers=headers_a, json={}).json()
    assert len(client.get("/api/v1/me/referrals", headers=headers_a).json()) >= 1
    assert (
        client.post(f"/api/v1/me/referrals/{ref['id']}/revoke", headers=headers_b).status_code
        == 404
    )
    rev_ref = client.post(f"/api/v1/me/referrals/{ref['id']}/revoke", headers=headers_a)
    assert rev_ref.status_code == 200
    assert rev_ref.json()["status"] == "REVOKED"
    assert client.get(f"/api/v1/public/referrals/{ref['opaque_code']}").json()["valid"] is False
    assert client.get("/api/v1/public/referrals/nonexistent-code").json()["valid"] is False

    # 7. Ordinary account deletion does NOT reopen Founding Explorer capacity
    fe_before = db_session.scalar(
        select(GrowthCampaign).where(GrowthCampaign.campaign_code == "FOUNDING_EXPLORER_1000")
    )
    assert fe_before is not None
    issued_before = fe_before.issued_count
    client.request(
        "DELETE",
        "/api/v1/me",
        headers=headers_a,
        json={"confirmation_text": "DELETE MY ACCOUNT", "reason": "capacity_check"},
    )
    db_session.expire_all()
    fe_after = db_session.scalar(
        select(GrowthCampaign).where(GrowthCampaign.campaign_code == "FOUNDING_EXPLORER_1000")
    )
    assert fe_after is not None
    assert fe_after.issued_count == issued_before

    # 8. Achievement regression: 13 active categories, PHOTOGRAPHY_EXPLORER, diversity 5/10/13
    active_cats = db_session.scalars(
        select(Category.slug).where(Category.is_active.is_(True))
    ).all()
    assert len(active_cats) == 13
    assert "photography" in active_cats
    spec_map = {s.code: s for s in ACHIEVEMENT_SPECS}
    assert spec_map["PHOTOGRAPHY_EXPLORER"].category_slug == "photography"
    assert spec_map["BEYOND_ROUTINE"].threshold == 5
    assert spec_map["CURIOUS_NOMAD"].threshold == 10
    assert spec_map["EVERY_KIND_OF_CRAYZ"].threshold == 13
    assert "FOUNDING_EXPLORER" in spec_map

    # Reset campaign back to INACTIVE
    client.patch(
        f"/api/v1/admin/campaigns/{fe['id']}",
        headers=headers_admin,
        json={"status": "INACTIVE"},
    )

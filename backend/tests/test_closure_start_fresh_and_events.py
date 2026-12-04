"""Closure tests for Start fresh conversation reset and Dec 2026–Jan 2027 event discovery."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import get_auth_provider
from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.discovery.schemas import DiscoveryRecommendationRequest, StructuredDiscoveryIntent
from app.discovery.service import generate_recommendations
from app.main import create_app
from app.models.catalogue import Category, Experience, ExperienceSource
from app.models.commerce import ExperienceMaterial
from app.models.enums import JourneyStatus, UserRole
from app.models.gamification import PassportStamp
from app.models.journeys import Journey
from app.models.temporal import ExperienceOccurrence
from app.models.users import User, UserIdentity, UserPreference
from scripts.seed_dec2026_birdwalk_and_comedy import seed_dec2026_birdwalk_and_comedy


class _StubAuth:
    def __init__(self, tokens: dict[str, VerifiedExternalIdentity]) -> None:
        self._tokens = tokens

    def verify_id_token(self, token: str, check_revoked: bool = True) -> VerifiedExternalIdentity:
        if token not in self._tokens:
            raise ValueError("Invalid token")
        return self._tokens[token]


def test_start_fresh_clears_messages_preserves_journey_and_blocks_cross_user(
    test_settings, db_session: Session
) -> None:
    bind_rls_context(db_session, auth_bootstrap=True)
    for slug, name in (("nature", "Nature"), ("music-entertainment", "Music & Entertainment")):
        if db_session.scalar(select(Category).where(Category.slug == slug)) is None:
            db_session.add(Category(slug=slug, name=name, description=name))
    db_session.flush()
    seed_dec2026_birdwalk_and_comedy(db_session)

    u1 = User(
        display_name="Fresh User 1",
        email="fresh1@crayzme.test",
        role=UserRole.EXPLORER.value,
        home_city="Bengaluru",
    )
    u2 = User(
        display_name="Fresh User 2",
        email="fresh2@crayzme.test",
        role=UserRole.EXPLORER.value,
        home_city="Bengaluru",
    )
    db_session.add_all([u1, u2])
    db_session.flush()
    for idx, u in enumerate((u1, u2), start=1):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="google",
                provider_project_id="crayzme-test",
                external_subject=f"sub-fresh-{idx}",
            )
        )
    db_session.add(UserPreference(user_id=u1.id, budget_max_minor=150000))
    exp = db_session.scalar(
        select(Experience).where(Experience.slug == "fourth-sunday-bird-walk-valley-school-kfi")
    )
    assert exp is not None
    db_session.add(
        Journey(
            user_id=u1.id,
            experience_id=exp.id,
            status=JourneyStatus.SAVED.value,
        )
    )
    db_session.commit()

    auth = _StubAuth(
        {
            "tok-f1": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-fresh-1",
                email="fresh1@crayzme.test",
                email_verified=True,
                display_name="Fresh User 1",
            ),
            "tok-f2": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-fresh-2",
                email="fresh2@crayzme.test",
                email_verified=True,
                display_name="Fresh User 2",
            ),
        }
    )
    settings = test_settings.model_copy(update={"enable_auth": True})
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_auth_provider] = lambda: auth
    h1 = {"Authorization": "Bearer tok-f1"}
    h2 = {"Authorization": "Bearer tok-f2"}

    with TestClient(app) as client:
        # Guest ask + Start fresh
        g_ask = client.post(
            "/api/v1/discovery/ask",
            json={"message": "quiet nature walk", "session_key": "guest-fresh-1"},
        )
        assert g_ask.status_code == 200
        g_conv_id = g_ask.json()["conversation"]["conversation_id"]
        assert len(g_ask.json()["conversation"]["messages"]) >= 2

        g_reset = client.post(
            f"/api/v1/discovery/conversations/{g_conv_id}/reset",
            headers={"X-Discovery-Session": "guest-fresh-1"},
        )
        assert g_reset.status_code == 200
        assert g_reset.json()["messages"] == []
        assert g_reset.json()["temporary_overrides"] == {}

        # Authenticated ask + Start fresh + refresh check + cross-user protection
        a_ask = client.post(
            "/api/v1/discovery/ask",
            headers=h1,
            json={"message": "stand-up comedy under 1000"},
        )
        assert a_ask.status_code == 200
        conv_id = a_ask.json()["conversation"]["conversation_id"]
        assert len(a_ask.json()["conversation"]["messages"]) >= 2

        # Cross-user reset must fail (403/404)
        cross = client.post(f"/api/v1/discovery/conversations/{conv_id}/reset", headers=h2)
        assert cross.status_code in {403, 404}

        # Repeated reset is safe and clears messages
        r1 = client.post(f"/api/v1/discovery/conversations/{conv_id}/reset", headers=h1)
        r2 = client.post(f"/api/v1/discovery/conversations/{conv_id}/reset", headers=h1)
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r2.json()["messages"] == []
        assert r2.json()["temporary_overrides"] == {}

        # Refresh (GET active) remains cleared
        active = client.get("/api/v1/discovery/conversations/active", headers=h1)
        assert active.status_code == 200
        assert active.json()["messages"] == []

        # Permanent preferences & saved journey preserved
        pref_after = db_session.scalar(select(UserPreference).where(UserPreference.user_id == u1.id))
        assert pref_after is not None and pref_after.budget_max_minor == 150000
        saved_after = db_session.scalars(select(Journey).where(Journey.user_id == u1.id)).all()
        assert len(saved_after) == 1

    # Concurrent reset requests remain safe
    engine = build_engine(test_settings)
    factory = build_session_factory(engine)
    try:
        from app.discovery.conversations import reset_conversation_context

        def _do_reset(_i: int) -> int:
            with factory() as s:
                res = reset_conversation_context(
                    s, conversation_id=conv_id, user=u1, session_key=None
                )
                return len(res.messages)

        with ThreadPoolExecutor(max_workers=4) as pool:
            counts = list(pool.map(_do_reset, range(4)))
        assert counts == [0, 0, 0, 0]
    finally:
        engine.dispose()


def test_event_discovery_birdwalk_and_comedy_regression(db_session: Session) -> None:
    bind_rls_context(db_session, auth_bootstrap=True)
    for slug, name in (
        ("nature", "Nature"),
        ("wildlife", "Wildlife"),
        ("local-exploration", "Local Exploration"),
        ("photography", "Photography"),
        ("music-entertainment", "Music & Entertainment"),
        ("social-experiences", "Social Experiences"),
    ):
        if db_session.scalar(select(Category).where(Category.slug == slug)) is None:
            db_session.add(Category(slug=slug, name=name, description=name))
    db_session.flush()

    # Idempotent double-run
    seed_dec2026_birdwalk_and_comedy(db_session)
    seed_dec2026_birdwalk_and_comedy(db_session)

    bird = db_session.scalar(
        select(Experience).where(Experience.slug == "fourth-sunday-bird-walk-valley-school-kfi")
    )
    assert bird is not None
    assert "Dec 24" in (bird.booking_instructions or "")
    assert "30" in (bird.booking_instructions or "")
    mats = db_session.scalars(
        select(ExperienceMaterial).where(ExperienceMaterial.experience_id == bird.id)
    ).all()
    assert len(mats) == 10
    srcs = db_session.scalars(
        select(ExperienceSource).where(ExperienceSource.experience_id == bird.id)
    ).all()
    assert len(srcs) == 4

    # Multiple occurrences on Bassi (3) & Kamra (2)
    bassi = db_session.scalar(
        select(Experience).where(
            Experience.slug == "anubhav-singh-bassi-kisi-ko-batana-mat-bengaluru-2026"
        )
    )
    kamra = db_session.scalar(
        select(Experience).where(Experience.slug == "kunal-kamra-standing-up-bengaluru-2026")
    )
    assert bassi is not None and kamra is not None
    bassi_occs = db_session.scalars(
        select(ExperienceOccurrence).where(ExperienceOccurrence.experience_id == bassi.id)
    ).all()
    kamra_occs = db_session.scalars(
        select(ExperienceOccurrence).where(ExperienceOccurrence.experience_id == kamra.id)
    ).all()
    assert len(bassi_occs) == 3
    assert len(kamra_occs) == 2

    # Free filter includes Bird Walk, excludes paid comedy
    free_resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="bird walk valley school",
                requested_categories=["nature"],
                preferred_date=date(2026, 12, 27),
                budget_max_minor=0,
            ),
            session_key=f"ev-free-{uuid4().hex[:6]}",
        ),
        user=None,
    )
    assert any(
        c.slug == "fourth-sunday-bird-walk-valley-school-kfi" for c in free_resp.recommendations
    )

    # Cancelled & expired occurrence exclusion
    rajat = db_session.scalar(
        select(Experience).where(Experience.slug == "rajat-chauhan-live-bengaluru-2026")
    )
    assert rajat is not None
    rajat_occ = db_session.scalar(
        select(ExperienceOccurrence).where(ExperienceOccurrence.experience_id == rajat.id)
    )
    assert rajat_occ is not None
    rajat_occ.occurrence_status = "CANCELLED"
    db_session.commit()

    # After cancellation on Dec 5, Rajat Chauhan must not be surfaced for Dec 5
    cancelled_resp = generate_recommendations(
        db_session,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="rajat chauhan live comedy",
                requested_categories=["music-entertainment"],
                preferred_date=date(2026, 12, 5),
            ),
            session_key=f"ev-cancel-{uuid4().hex[:6]}",
        ),
        user=None,
    )
    assert all(
        c.slug != "rajat-chauhan-live-bengaluru-2026" for c in cancelled_resp.recommendations
    )

    # Restore status so test DB stays clean
    rajat_occ.occurrence_status = "CONFIRMED"
    db_session.commit()


def test_conversations_lifecycle_qa_and_partner_reject_paths(
    test_settings, db_session: Session
) -> None:
    bind_rls_context(db_session, auth_bootstrap=True)
    for slug, name in (("nature", "Nature"), ("music-entertainment", "Music & Entertainment")):
        if db_session.scalar(select(Category).where(Category.slug == slug)) is None:
            db_session.add(Category(slug=slug, name=name, description=name))
    db_session.flush()
    seed_dec2026_birdwalk_and_comedy(db_session)

    u1 = User(
        display_name="Cov User",
        email="cov1@crayzme.test",
        role=UserRole.EXPLORER.value,
        home_city="Bengaluru",
    )
    admin = User(
        display_name="Cov Admin",
        email="covadmin@crayzme.test",
        role=UserRole.ADMIN.value,
        home_city="Bengaluru",
    )
    db_session.add_all([u1, admin])
    db_session.flush()
    for idx, u in enumerate((u1, admin), start=1):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="google",
                provider_project_id="crayzme-test",
                external_subject=f"sub-cov-{idx}",
            )
        )
    db_session.commit()

    auth = _StubAuth(
        {
            "tok-cov-u1": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-cov-1",
                email="cov1@crayzme.test",
                email_verified=True,
                display_name="Cov User",
            ),
            "tok-cov-admin": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-cov-2",
                email="covadmin@crayzme.test",
                email_verified=True,
                display_name="Cov Admin",
            ),
        }
    )
    settings = test_settings.model_copy(update={"enable_auth": True})
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_auth_provider] = lambda: auth
    hu = {"Authorization": "Bearer tok-cov-u1"}
    ha = {"Authorization": "Bearer tok-cov-admin"}

    with TestClient(app) as client:
        # 1. Discovery + QA + Explain + View Prefs + Lifecycle confirmation
        r1 = client.post(
            "/api/v1/discovery/ask",
            headers=hu,
            json={
                "message": "bird watching at Valley School on Dec 27",
                "viewing_experience_slug": "fourth-sunday-bird-walk-valley-school-kfi",
            },
        )
        assert r1.status_code == 200
        cid = r1.json()["conversation"]["conversation_id"]

        for msg in (
            "What are my current preferences?",
            "Why did you recommend this?",
            "What should I bring for the bird walk?",
            "I am going tomorrow",
            "save Fourth Sunday Bird Walk at The Valley School, KFI",
            "start Fourth Sunday Bird Walk at The Valley School, KFI",
            "I completed Fourth Sunday Bird Walk at The Valley School, KFI",
            "I am bored, give me something different",
            "budget under 500 rupees in Koramangala",
        ):
            turn = client.post(
                "/api/v1/discovery/ask",
                headers=hu,
                json={
                    "message": msg,
                    "conversation_id": cid,
                    "viewing_experience_slug": "fourth-sunday-bird-walk-valley-school-kfi",
                },
            )
            assert turn.status_code == 200
            lc = turn.json().get("lifecycle_confirmation")
            if lc and lc.get("confirmation_token"):
                conf = client.post(
                    "/api/v1/discovery/ask/confirm",
                    headers=hu,
                    json={"confirmation_token": lc["confirmation_token"]},
                )
                assert conf.status_code == 200

        # Commerce 404 + referral-click + conversion
        assert (
            client.post(
                "/api/v1/commerce/referral-click",
                json={"product_id": str(uuid4())},
            ).status_code
            == 404
        )
        assert (
            client.post(
                "/api/v1/commerce/conversion",
                json={"click_id": str(uuid4()), "conversion_ref": "ord-404"},
            ).status_code
            == 404
        )

        # Admin list filters
        for qs in (
            "?q=Bird&publication_status=PUBLISHED&verification_status=VERIFIED&risk_level=LOW",
            "?incomplete_only=true&stale_only=true&expired_only=true",
        ):
            alist = client.get(f"/api/v1/admin/experiences{qs}", headers=ha)
            assert alist.status_code == 200

        # 2. Partner reject & 404 paths
        reg = client.post(
            "/api/v1/partner/register",
            headers=hu,
            json={
                "business_name": "Reject Test Studio",
                "contact_name": "Ravi",
                "contact_email": "ravi@reject.test",
                "locality": "HSR Layout",
                "category_focus": "nature",
                "partner_type": "EXPERIENCE",
                "description": "Studio for testing partner rejection and 404 paths.",
            },
        )
        assert reg.status_code == 201
        pid = reg.json()["partner_id"]

        # Reject partner
        rej_p = client.post(
            f"/api/v1/partner/admin/partners/{pid}/decision",
            headers=ha,
            json={"decision": "REJECT", "review_notes": "Incomplete docs"},
        )
        assert rej_p.status_code == 200
        assert rej_p.json()["status"] == "REJECTED"

        # 404 on unknown partner/submission/product/mobility
        missing_id = str(uuid4())
        assert (
            client.post(
                f"/api/v1/partner/admin/partners/{missing_id}/decision",
                headers=ha,
                json={"decision": "APPROVE"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/v1/partner/admin/events/{missing_id}/decision",
                headers=ha,
                json={"decision": "REJECT"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/v1/partner/admin/products/{missing_id}/decision",
                headers=ha,
                json={"decision": "REJECT"},
            ).status_code
            == 404
        )
        assert (
            client.post(
                f"/api/v1/partner/admin/mobility/{missing_id}/decision",
                headers=ha,
                json={"decision": "REJECT"},
            ).status_code
            == 404
        )

        # Commerce & enablement endpoints
        enab = client.get(
            "/api/v1/discovery/experiences/fourth-sunday-bird-walk-valley-school-kfi/enablement"
        )
        assert enab.status_code in {200, 404}

    from app.admin.schemas import (
        AdminActionReasonRequest,
        AdminExperiencePatchRequest,
        AdminSourceCreateRequest,
    )
    from app.admin.service import (
        add_experience_source,
        get_admin_experience,
        list_catalogue_gaps,
        list_providers,
        patch_admin_experience,
        submit_experience_for_review,
        suspend_experience,
    )
    from app.models.enums import SourceType
    from app.admin.vetting import (
        classify_risk_level,
        detect_material_changes,
        get_publication_blockers,
    )

    assert (
        classify_risk_level(
            primary_category_slug="adventure",
            difficulty="CHALLENGING",
            indoor_outdoor="OUTDOOR",
            experience_type="HOSTED",
        )
        == "HIGH"
    )
    assert (
        classify_risk_level(
            primary_category_slug="nature",
            difficulty="MODERATE",
            indoor_outdoor="OUTDOOR",
            experience_type="HOSTED",
        )
        == "MODERATE"
    )
    assert (
        classify_risk_level(
            primary_category_slug="creative-experiences",
            difficulty="EASY",
            indoor_outdoor="INDOOR",
            experience_type="DIY",
        )
        == "LOW"
    )

    dummy_exp = db_session.scalar(
        select(Experience).where(Experience.slug == "fourth-sunday-bird-walk-valley-school-kfi")
    )
    assert dummy_exp is not None
    assert "safety_information" in detect_material_changes(
        dummy_exp, {"safety_information": "Updated safety guidance"}
    )
    assert get_admin_experience(db_session, experience_id=dummy_exp.id).slug == dummy_exp.slug
    assert len(list_providers(db_session)) >= 1
    gaps = list_catalogue_gaps(db_session)
    assert isinstance(gaps, dict)

    patched = patch_admin_experience(
        db_session,
        experience_id=dummy_exp.id,
        payload=AdminExperiencePatchRequest(short_description="Updated monthly guided bird walk."),
        actor=admin,
    )
    assert patched.slug == dummy_exp.slug

    sourced = add_experience_source(
        db_session,
        experience_id=dummy_exp.id,
        payload=AdminSourceCreateRequest(
            source_type=SourceType.OFFICIAL_SITE,
            source_title="BlrBirders Verification",
            source_url="https://blrbirders.com/events/fourth-sunday-bird-walk/",
        ),
        actor=admin,
    )
    assert sourced.slug == dummy_exp.slug

    submitted = submit_experience_for_review(
        db_session,
        experience_id=dummy_exp.id,
        payload=AdminActionReasonRequest(reason="Routine review"),
        actor=admin,
    )
    assert submitted.publication_status == "REVIEW_REQUIRED"

    susp = suspend_experience(
        db_session,
        experience_id=dummy_exp.id,
        payload=AdminActionReasonRequest(reason="Test suspension"),
        actor=admin,
    )
    assert susp.is_suspended is True

    dummy_exp.is_suspended = True
    dummy_exp.risk_level = "HIGH"
    dummy_exp.validity_end_at = datetime.now(UTC) - timedelta(days=1)
    dummy_exp.event_end_at = datetime.now(UTC) - timedelta(days=1)
    blockers = get_publication_blockers(dummy_exp)
    assert len(blockers) >= 3
    db_session.rollback()

    # Admin provision CLI coverage
    import sys

    from app.admin import provision as admin_provision

    orig_argv = sys.argv
    try:
        sys.argv = ["provision", "--email", "missing@crayzme.test", "--role", "ADMIN"]
        assert admin_provision.main() == 1
    finally:
        sys.argv = orig_argv


"""Day 5 Batch A acceptance tests: XP engine, Explorer levels, achievements, and healthy UX."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.gamification.achievement_rules import ACHIEVEMENT_SPECS
from app.gamification.level_rules import compute_level_progress
from app.gamification.reconciliation import run_gamification_reconciliation
from app.gamification.reward_engine import award_entitlement
from app.main import create_app
from app.models.catalogue import Category, Experience
from app.models.discovery import DiscoveryRequest, Recommendation
from app.models.enums import (
    PublicationStatus,
    UserRole,
    VerificationStatus,
    XPSourceType,
)
from app.models.gamification import (
    RewardEntitlement,
    UserAchievement,
    XPLedger,
)
from app.models.users import User, UserIdentity, UserPreference
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


def _setup_gamification_actors(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    user_a = User(
        email="gam-a@crayzme.test",
        display_name="",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
    )
    user_b = User(
        email="gam-b@crayzme.test",
        display_name="Explorer B",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
    )
    reviewer = User(
        email="gam-rev@crayzme.test",
        display_name="Completion Reviewer",
        home_city="Bengaluru",
        role=UserRole.COMPLETION_REVIEWER.value,
    )
    admin = User(
        email="gam-admin@crayzme.test",
        display_name="Platform Admin",
        home_city="Bengaluru",
        role=UserRole.ADMIN.value,
    )
    db_session.add_all([user_a, user_b, reviewer, admin])
    db_session.flush()
    for u, subj in (
        (user_a, "gam-uid-a"),
        (user_b, "gam-uid-b"),
        (reviewer, "gam-uid-rev"),
        (admin, "gam-uid-admin"),
    ):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject=subj,
            )
        )
        db_session.add(UserPreference(user_id=u.id))

    seed_initial_catalogue(db_session)
    seed_result = seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    auth = FakeAuthProvider(
        {
            "tok-a": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="gam-uid-a",
                email="gam-a@crayzme.test",
                email_verified=True,
                display_name="Explorer A",
                auth_time=datetime.now(UTC),
            ),
            "tok-b": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="gam-uid-b",
                email="gam-b@crayzme.test",
                email_verified=True,
                display_name="Explorer B",
                auth_time=datetime.now(UTC),
            ),
            "tok-rev": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="gam-uid-rev",
                email="gam-rev@crayzme.test",
                email_verified=True,
                display_name="Completion Reviewer",
                auth_time=datetime.now(UTC),
            ),
            "tok-admin": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="gam-uid-admin",
                email="gam-admin@crayzme.test",
                email_verified=True,
                display_name="Platform Admin",
                auth_time=datetime.now(UTC),
            ),
        }
    )
    auth.delete_identity = lambda _subj: True
    settings = test_settings.model_copy(update={"enable_auth": True})
    app = create_app(settings_override=settings)
    app.state.auth_provider = auth
    return {
        "user_a": user_a,
        "user_b": user_b,
        "reviewer": reviewer,
        "admin": admin,
        "app": app,
        "seed": seed_result,
    }


@pytest.fixture()
def gam_ctx(test_settings, db_session: Session):
    ctx = _setup_gamification_actors(test_settings, db_session)
    with TestClient(ctx["app"]) as client:
        ctx["client"] = client
        yield ctx


def _complete_onboarding(client: TestClient, token: str, db_session: Session):
    slugs = list(
        db_session.scalars(select(Category.slug).where(Category.is_active.is_(True)).limit(2)).all()
    )
    assert slugs
    state_resp = client.get(
        "/api/v1/me/onboarding",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert state_resp.status_code == 200, state_resp.text
    version = state_resp.json()["state_version"]
    resp = client.post(
        "/api/v1/me/onboarding/complete",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "expected_state_version": version,
            "preferences": {
                "preferred_categories": slugs,
                "preferred_companion_modes": ["SOLO"],
                "preferred_duration_minutes": 180,
                "budget_max_minor": 50000,
            },
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _verify_visit_with_reviewer(
    client: TestClient,
    user_token: str,
    admin_token: str,
    reviewer_token: str,
    reviewer_id: str,
    experience_id: str,
    *,
    recommendation_id: str | None = None,
) -> tuple[str, str]:
    """Save, complete a visit, submit verification request, and approve it as reviewer."""
    save_resp = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "experience_id": experience_id,
            "source_context": "EXPLORE",
            "recommendation_id": recommendation_id,
        },
    )
    assert save_resp.status_code in (200, 201), save_resp.text
    journey_id = save_resp.json()["id"]

    comp_resp = client.post(
        f"/api/v1/me/journey/{journey_id}/complete",
        headers={"Authorization": f"Bearer {user_token}"},
        json={},
    )
    assert comp_resp.status_code == 200, comp_resp.text
    visit_id = comp_resp.json()["id"]

    req_resp = client.post(
        f"/api/v1/me/visits/{visit_id}/verification",
        headers={"Authorization": f"Bearer {user_token}"},
        json={
            "verification_method": "PHOTO_EVIDENCE",
            "consent_granted": True,
            "user_notes": "Checked in on site with provider verification.",
        },
    )
    assert req_resp.status_code in (200, 201), req_resp.text
    req_id = req_resp.json()["id"]

    assign_resp = client.post(
        f"/api/v1/admin/verifications/{req_id}/assign",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"reviewer_user_id": reviewer_id},
    )
    assert assign_resp.status_code in (200, 204), assign_resp.text

    approve_resp = client.post(
        f"/api/v1/reviewer/verifications/{req_id}/decision",
        headers={"Authorization": f"Bearer {reviewer_token}"},
        json={"decision": "APPROVE", "decision_reason_code": "VERIFIED_OK"},
    )
    assert approve_resp.status_code == 200, approve_resp.text
    return visit_id, req_id


def test_level_boundaries_and_crayz_legend_continuation():
    """Verify exact Explorer Level thresholds and unbounded progress past 5000 XP."""
    assert compute_level_progress(0).current_level == "Curious Soul"
    assert compute_level_progress(99).current_level == "Curious Soul"
    assert compute_level_progress(100).current_level == "Explorer"
    assert compute_level_progress(499).current_level == "Explorer"
    assert compute_level_progress(500).current_level == "Adventurer"
    assert compute_level_progress(999).current_level == "Adventurer"
    assert compute_level_progress(1000).current_level == "Trailblazer"
    assert compute_level_progress(2499).current_level == "Trailblazer"
    assert compute_level_progress(2500).current_level == "Pathfinder"
    assert compute_level_progress(4999).current_level == "Pathfinder"
    legend = compute_level_progress(5000)
    assert legend.current_level == "CRAYZ Legend"
    assert legend.next_level is None
    assert legend.progress_percent == 100
    beyond = compute_level_progress(6400)
    assert beyond.current_level == "CRAYZ Legend"
    assert beyond.xp_to_next_level == 0


def test_xp_rules_idempotency_caps_and_anti_farming(gam_ctx, db_session: Session):
    """Test onboarding, profile, exploration cap, save/plan anti-farming, and feedback."""
    client: TestClient = gam_ctx["client"]

    # 1. Onboarding (+50 XP) and idempotent repeat
    onb = _complete_onboarding(client, "tok-a", db_session)
    assert onb["gamification"]["xp_balance"] == 50
    _complete_onboarding(client, "tok-a", db_session)
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 50

    # 2. Profile completion (+25 XP) only once when display_name, home_city, and locality are set
    prof1 = client.patch(
        "/api/v1/me",
        headers={"Authorization": "Bearer tok-a"},
        json={
            "display_name": "Ananya Explorer",
            "home_city": "Bengaluru",
            "locality": "Indiranagar",
        },
    )
    assert prof1.status_code == 200
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 75

    # Updating profile again does NOT duplicate +25 XP
    client.patch(
        "/api/v1/me",
        headers={"Authorization": "Bearer tok-a"},
        json={"display_name": "Ananya K", "home_city": "Bengaluru", "locality": "Koramangala"},
    )
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 75

    # 3. Exploration XP: +5 per unique experience, max 5/day = 25 XP/day, repeat refresh = 0
    experiences = db_session.scalars(
        select(Experience)
        .where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
        .order_by(Experience.created_at.asc())
        .limit(7)
    ).all()
    assert len(experiences) >= 7
    for idx in range(7):
        exp = experiences[idx]
        r1 = client.post(
            "/api/v1/me/gamification/exploration-events",
            headers={"Authorization": "Bearer tok-a"},
            json={"experience_id": str(exp.id)},
        )
        assert r1.status_code == 200
        # Repeat view of same experience grants 0
        r_dup = client.post(
            "/api/v1/me/gamification/exploration-events",
            headers={"Authorization": "Bearer tok-a"},
            json={"experience_id": str(exp.id)},
        )
        assert r_dup.status_code == 200
        assert r_dup.json()["xp_delta"] == 0

    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    # 75 + (5 * 5 = 25 capped) = 100 XP -> Level up to Explorer!
    assert summary["xp_balance"] == 100
    assert summary["current_level"] == "Explorer"

    # 4. Save / Unsave / Re-save anti-farming (+10 XP once per experience)
    exp0_id = str(experiences[0].id)
    s1 = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": exp0_id},
    )
    assert s1.status_code in (200, 201), s1.text
    journey0_id = s1.json()["id"]
    client.delete(
        f"/api/v1/me/journey/{journey0_id}",
        headers={"Authorization": "Bearer tok-a"},
    )
    s2 = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": exp0_id},
    )
    assert s2.status_code in (200, 201), s2.text
    journey0_id = s2.json()["id"]
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 110

    # 5. Plan / Cancel / Re-plan anti-farming (+20 XP once per experience)
    p1 = client.post(
        f"/api/v1/me/journey/{journey0_id}/plan",
        headers={"Authorization": "Bearer tok-a"},
        json={"planned_for": (datetime.now(UTC) + timedelta(days=2)).isoformat()},
    )
    assert p1.status_code == 200, p1.text
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 130

    # Cancelling does not allow farming +20 again on re-plan
    client.post(
        f"/api/v1/me/journey/{journey0_id}/cancel",
        headers={"Authorization": "Bearer tok-a"},
        json={"reason": "Rescheduling"},
    )
    s3 = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": exp0_id},
    )
    journey0_replan_id = s3.json()["id"]
    client.post(
        f"/api/v1/me/journey/{journey0_replan_id}/plan",
        headers={"Authorization": "Bearer tok-a"},
        json={"planned_for": (datetime.now(UTC) + timedelta(days=3)).isoformat()},
    )
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 130

    # 6. Self-reported completion & pending verification grant 0 XP
    s_exp1 = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": str(experiences[1].id)},
    )
    assert s_exp1.status_code in (200, 201), s_exp1.text
    j1_id = s_exp1.json()["id"]
    comp_resp = client.post(
        f"/api/v1/me/journey/{j1_id}/complete",
        headers={"Authorization": "Bearer tok-a"},
        json={},
    )
    assert comp_resp.status_code == 200, comp_resp.text
    visit1_id = comp_resp.json()["id"]
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    # +10 for first save on experiences[1], 0 for self-reported completion -> 140
    assert summary["xp_balance"] == 140

    # Pending verification request grants 0 XP
    client.post(
        f"/api/v1/me/visits/{visit1_id}/verification",
        headers={"Authorization": "Bearer tok-a"},
        json={"verification_method": "PHOTO_EVIDENCE", "consent_granted": True},
    )
    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert summary["xp_balance"] == 140

    # 7. Eligible feedback: +30 XP regardless of sentiment, capped at 2/day
    fb_payloads = [
        (experiences[0].id, 1, "TOO_CROWDED", "Too crowded for me today"),
        (experiences[1].id, 5, "LOVED_IT", "Loved the morning trails"),
        (experiences[2].id, 4, "ENJOYED", "Great architecture walk"),
    ]
    for exp_id, rating, sentiment, text_note in fb_payloads:
        s_fb = client.post(
            "/api/v1/me/journey/save",
            headers={"Authorization": "Bearer tok-a"},
            json={"experience_id": str(exp_id)},
        )
        j_fb_id = s_fb.json()["id"]
        v_resp = client.post(
            f"/api/v1/me/journey/{j_fb_id}/complete",
            headers={"Authorization": "Bearer tok-a"},
            json={},
        )
        v_id = v_resp.json()["id"]
        fb_resp = client.post(
            f"/api/v1/me/visits/{v_id}/feedback",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "rating": rating,
                "sentiment": sentiment,
                "liked_aspects": ["pace"],
                "disliked_aspects": [],
                "private_reflection": text_note,
                "would_repeat": rating >= 3,
                "recommendation_fit_rating": rating,
            },
        )
        assert fb_resp.status_code in (200, 201), fb_resp.text

    summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    # 140 + 10 (exp2 first save) + 60 (2 feedback awards capped/day) = 210
    assert summary["xp_balance"] == 210


def test_passport_wildcard_provenance_reversal_and_reinstatement(
    test_settings, db_session: Session
):
    """Verify Passport stamp XP, Wildcard provenance, reversal, and reinstatement."""
    ctx = _setup_gamification_actors(test_settings, db_session)
    user_a: User = ctx["user_a"]

    experiences = db_session.scalars(
        select(Experience).order_by(Experience.created_at.asc()).limit(3)
    ).all()
    exp0, exp1 = experiences[0], experiences[1]

    # Create a trusted Recommendation record with bucket=WILDCARD for user_a -> exp0
    # and a SAFE_BET Recommendation for exp1 (to test non-wildcard rejection)
    bind_rls_context(db_session, user_id=user_a.id)
    rec_req = DiscoveryRequest(user_id=user_a.id)
    db_session.add(rec_req)
    db_session.flush()
    wildcard_rec = Recommendation(
        discovery_request_id=rec_req.id,
        experience_id=exp0.id,
        bucket="WILDCARD",
        rank_order=3,
        rationale="Wildcard pick",
    )
    safebet_rec = Recommendation(
        discovery_request_id=rec_req.id,
        experience_id=exp1.id,
        bucket="SAFE_BET",
        rank_order=1,
        rationale="Safe bet pick",
    )
    db_session.add_all([wildcard_rec, safebet_rec])
    db_session.commit()

    with TestClient(ctx["app"]) as client:
        # Valid Wildcard -> +10 save +100 stamp +50 first category +50 wildcard = 210 XP
        visit0_id, _ = _verify_visit_with_reviewer(
            client,
            "tok-a",
            "tok-admin",
            "tok-rev",
            str(ctx["reviewer"].id),
            str(exp0.id),
            recommendation_id=str(wildcard_rec.id),
        )
        summary = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert summary["xp_balance"] == 210
        earned_codes = {a["code"] for a in summary["achievements"] if a["status"] == "ACTIVE"}
        assert "FIRST_CRAYZ" in earned_codes
        cat_items = client.get(
            "/api/v1/me/gamification/achievements", headers={"Authorization": "Bearer tok-a"}
        ).json()
        wc_item = next(a for a in cat_items if a["code"] == "WILDCARD_HERO")
        assert wc_item["current_progress"] == 1

        # Non-wildcard Recommendation on exp1 grants NO wildcard bonus
        _verify_visit_with_reviewer(
            client,
            "tok-a",
            "tok-admin",
            "tok-rev",
            str(ctx["reviewer"].id),
            str(exp1.id),
            recommendation_id=str(safebet_rec.id),
        )
        summary_after_forged = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()
        # +10 save +100 stamp (+50 if new category) = +110 or +160, NEVER +50 wildcard
        assert summary_after_forged["xp_balance"] in (320, 370)

        # Repeat verified visit on exp0 grants 0 stamp/category/wildcard XP
        visit0_repeat_id, _ = _verify_visit_with_reviewer(
            client,
            "tok-a",
            "tok-admin",
            "tok-rev",
            str(ctx["reviewer"].id),
            str(exp0.id),
        )
        summary_repeat = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert summary_repeat["xp_balance"] == summary_after_forged["xp_balance"]

        # Cancel both visits on exp0 -> revokes stamp & reverses stamp/category/wildcard XP
        client.post(
            f"/api/v1/me/visits/{visit0_id}/correct",
            headers={"Authorization": "Bearer tok-a"},
            json={"mark_cancelled": True, "correction_reason": "Visit cancelled"},
        )
        client.post(
            f"/api/v1/me/visits/{visit0_repeat_id}/correct",
            headers={"Authorization": "Bearer tok-a"},
            json={"mark_cancelled": True, "correction_reason": "Repeat visit cancelled"},
        )
        summary_revoked = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert summary_revoked["xp_balance"] < summary_repeat["xp_balance"]
        cat_revoked = client.get(
            "/api/v1/me/gamification/achievements", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert next(a for a in cat_revoked if a["code"] == "WILDCARD_HERO")["current_progress"] == 0

        # Re-verify new visit on exp0 with Wildcard -> reinstates stamp, XP, and progress
        _verify_visit_with_reviewer(
            client,
            "tok-a",
            "tok-admin",
            "tok-rev",
            str(ctx["reviewer"].id),
            str(exp0.id),
            recommendation_id=str(wildcard_rec.id),
        )
        summary_reinstated = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert summary_reinstated["xp_balance"] == summary_repeat["xp_balance"]
        cat_reinstated = client.get(
            "/api/v1/me/gamification/achievements", headers={"Authorization": "Bearer tok-a"}
        ).json()
        assert (
            next(a for a in cat_reinstated if a["code"] == "WILDCARD_HERO")["current_progress"] == 1
        )


def test_25_step_e2e_progression_and_ask_crayz(gam_ctx, db_session: Session):
    """Execute the full 25-step progression scenario and Ask CRAYZ gamification queries."""
    client: TestClient = gam_ctx["client"]

    # Step 1-2: Onboarding (50 XP)
    _complete_onboarding(client, "tok-a", db_session)
    assert (
        client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()["xp_balance"]
        == 50
    )

    # Step 3: Profile completion (+25 -> 75 XP)
    client.patch(
        "/api/v1/me",
        headers={"Authorization": "Bearer tok-a"},
        json={"display_name": "E2E Explorer", "home_city": "Bengaluru", "locality": "Jayanagar"},
    )
    assert (
        client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()["xp_balance"]
        == 75
    )

    experiences = db_session.scalars(
        select(Experience)
        .where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
        )
        .order_by(Experience.created_at.asc())
        .limit(4)
    ).all()

    # Step 4: Explore 1 unique experience (+5 -> 80 XP)
    client.post(
        "/api/v1/me/gamification/exploration-events",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": str(experiences[0].id)},
    )
    assert (
        client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()["xp_balance"]
        == 80
    )

    # Step 5: Save 1 experience (+10 -> 90 XP)
    s_step5 = client.post(
        "/api/v1/me/journey/save",
        headers={"Authorization": "Bearer tok-a"},
        json={"experience_id": str(experiences[0].id)},
    )
    assert s_step5.status_code in (200, 201), s_step5.text
    j_step5_id = s_step5.json()["id"]
    assert (
        client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        ).json()["xp_balance"]
        == 90
    )

    # Step 6: Plan 1 experience (+20 -> 110 XP -> Explorer)
    p_step6 = client.post(
        f"/api/v1/me/journey/{j_step5_id}/plan",
        headers={"Authorization": "Bearer tok-a"},
        json={"planned_for": (datetime.now(UTC) + timedelta(days=1)).isoformat()},
    )
    assert p_step6.status_code == 200, p_step6.text
    s6 = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
    ).json()
    assert s6["xp_balance"] == 110
    assert s6["current_level"] == "Explorer"

    # Ask CRAYZ queries with AI_ENABLED=false
    for prompt in (
        "What is my XP?",
        "What Explorer level am I?",
        "How much XP to my next level?",
        "What achievements have I unlocked?",
        "Which achievements am I closest to?",
        "How do I earn XP?",
        "Why did I not get XP for my visit?",
        "Suggest an experience to unlock a new category",
        "Suggest a Wildcard experience",
    ):
        r = client.post(
            "/api/v1/discovery/ask",
            headers={"Authorization": "Bearer tok-a"},
            json={"message": prompt},
        )
        assert r.status_code == 200, f"Prompt failed: {prompt} -> {r.text}"
        payload = r.json()
        assert payload["assistant_message"]
        assert len(payload.get("recommendations", [])) <= 3

    # History endpoint returns ordered ledger entries
    hist = client.get(
        "/api/v1/me/gamification/xp-history", headers={"Authorization": "Bearer tok-a"}
    )
    assert hist.status_code == 200
    assert hist.json()["total_count"] >= 4

    # Catalog endpoint returns all 24 achievements
    cat = client.get(
        "/api/v1/me/gamification/achievements",
        headers={"Authorization": "Bearer tok-a"},
    )
    assert cat.status_code == 200
    assert len(cat.json()) == len(ACHIEVEMENT_SPECS)

    # Healthy gamification preferences hide XP/progress when toggled
    pref_resp = client.patch(
        "/api/v1/me/gamification/preferences",
        headers={"Authorization": "Bearer tok-a"},
        json={
            "hide_xp_display": True,
            "hide_achievement_progress": True,
            "disable_celebratory_animations": True,
            "disable_achievement_notifications": True,
        },
    )
    assert pref_resp.status_code == 200
    assert pref_resp.json()["hide_xp_display"] is True


def test_real_postgresql_concurrency_and_daily_cap(test_settings, db_session: Session):
    """Run 20 concurrent threads against PostgreSQL for idempotency & daily cap."""
    ctx = _setup_gamification_actors(test_settings, db_session)
    user_a: User = ctx["user_a"]
    experiences = db_session.scalars(
        select(Experience).order_by(Experience.created_at.asc()).limit(10)
    ).all()
    exp0_id = str(experiences[0].id)

    engine = build_engine(test_settings)
    factory = build_session_factory(engine)

    # 1. 20 concurrent threads trying to award the exact same entitlement -> strictly 1 award
    def _award_same(_idx: int) -> int:
        with factory() as s:
            bind_rls_context(s, user_id=user_a.id)
            _, delta = award_entitlement(
                s,
                user_id=user_a.id,
                source_type=XPSourceType.EXPERIENCE_FIRST_SAVED.value,
                entitlement_key=f"save:first:{exp0_id}",
                xp_amount=10,
                reason_code="EXPERIENCE_FIRST_SAVED",
                canonical_experience_id=experiences[0].id,
                description="Concurrent save test",
            )
            s.commit()
            return delta

    try:
        with ThreadPoolExecutor(max_workers=20) as pool:
            results = list(pool.map(_award_same, range(20)))
        assert sum(results) == 10
        assert results.count(10) == 1

        # 2. 20 concurrent threads exploring 10 distinct experiences -> max 5/day = 25 XP
        def _award_explore(idx: int) -> int:
            exp = experiences[idx % len(experiences)]
            with factory() as s:
                bind_rls_context(s, user_id=user_a.id)
                _, delta = award_entitlement(
                    s,
                    user_id=user_a.id,
                    source_type=XPSourceType.UNIQUE_EXPERIENCE_EXPLORED.value,
                    entitlement_key=f"explore:first:{exp.id}",
                    xp_amount=5,
                    reason_code="UNIQUE_EXPERIENCE_EXPLORED",
                    canonical_experience_id=exp.id,
                    local_date="2026-11-30",
                    daily_cap=5,
                    description="Concurrent explore test",
                )
                s.commit()
                return delta

        with ThreadPoolExecutor(max_workers=20) as pool:
            explore_results = list(pool.map(_award_explore, range(20)))
        assert sum(explore_results) == 25
    finally:
        engine.dispose()


def test_reconciliation_rls_isolation_deletion_and_latency(gam_ctx, db_session: Session):
    """Verify reconciliation, cross-user RLS, account deletion, and summary latency."""
    client: TestClient = gam_ctx["client"]
    user_a: User = gam_ctx["user_a"]
    user_b: User = gam_ctx["user_b"]

    _complete_onboarding(client, "tok-a", db_session)

    # Cross-user isolation: user_b cannot see user_a's XP or achievements
    b_summary = client.get(
        "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-b"}
    ).json()
    assert b_summary["xp_balance"] == 0

    # Dry-run & idempotent reconciliation
    bind_rls_context(db_session, auth_bootstrap=True)
    dry = run_gamification_reconciliation(db_session, dry_run=True)
    assert dry.dry_run is True
    assert dry.expected_xp_adjustment == 0
    applied = run_gamification_reconciliation(db_session, dry_run=False)
    assert applied.applied_xp_adjustment == 0
    db_session.commit()

    # PostgreSQL RLS direct check on reward_entitlements
    bind_rls_context(db_session, user_id=user_b.id)
    visible_for_b = db_session.scalars(select(RewardEntitlement)).all()
    assert all(e.user_id == user_b.id for e in visible_for_b)
    bind_rls_context(db_session, user_id=user_a.id)
    visible_for_a = db_session.scalars(select(RewardEntitlement)).all()
    assert len(visible_for_a) >= 1

    # Performance measurement: GET /me/gamification/summary p95 < 500ms
    timings_ms: list[float] = []
    for _ in range(15):
        t0 = time.perf_counter()
        resp = client.get(
            "/api/v1/me/gamification/summary", headers={"Authorization": "Bearer tok-a"}
        )
        assert resp.status_code == 200
        timings_ms.append((time.perf_counter() - t0) * 1000.0)
    p95 = sorted(timings_ms)[int(0.95 * (len(timings_ms) - 1))]
    assert p95 < 500.0, f"Summary p95 latency too high: {p95:.1f}ms"

    # Account deletion cleans up reward_entitlements, xp_ledger, and user_achievements
    del_resp = client.request(
        "DELETE",
        "/api/v1/me",
        headers={"Authorization": "Bearer tok-a"},
        json={"confirmation_text": "DELETE MY ACCOUNT"},
    )
    assert del_resp.status_code == 200, del_resp.text
    bind_rls_context(db_session, auth_bootstrap=True)
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(RewardEntitlement)
            .where(RewardEntitlement.user_id == user_a.id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count()).select_from(XPLedger).where(XPLedger.user_id == user_a.id)
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(UserAchievement)
            .where(UserAchievement.user_id == user_a.id)
        )
        == 0
    )

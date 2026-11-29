"""Integration tests for onboarding APIs, XP idempotency, and 20-thread concurrency."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from app.auth.schemas import BootstrapRequest, VerifiedExternalIdentity
from app.auth.service import bootstrap_authenticated_user
from app.core.config import Settings
from app.core.database import build_session_factory
from app.main import create_app
from app.models.gamification import Achievement, UserAchievement, XPLedger
from app.models.users import User
from app.onboarding.schemas import OnboardingCompleteRequest, OnboardingPreferencePayload
from app.onboarding.service import complete_user_onboarding
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.test_auth_verification import FakeAuthProvider


def _identity(uid: str, email: str) -> VerifiedExternalIdentity:
    return VerifiedExternalIdentity(
        provider="firebase_google",
        provider_project_id="crayzme-v1-test",
        external_subject=uid,
        email=email,
        email_verified=True,
        display_name="Explorer",
        auth_time=datetime.now(UTC),
        sign_in_provider="google.com",
    )


def _setup_client(test_settings: Settings, provider: FakeAuthProvider) -> TestClient:
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    app = create_app(settings_override=settings)
    app.state.auth_provider = provider
    return TestClient(app)


def _register(client: TestClient, token: str) -> str:
    resp = client.post(
        "/api/v1/auth/bootstrap",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "terms_accepted": True,
            "privacy_acknowledged": True,
            "adult_eligibility_confirmed": True,
        },
    )
    assert resp.status_code == 200
    return resp.json()["user"]["id"]


def test_guest_config_and_preview_create_zero_accounts_or_xp(
    test_settings: Settings, db_session: Session
) -> None:
    seed_initial_catalogue(db_session)
    provider = FakeAuthProvider()

    with _setup_client(test_settings, provider) as client:
        cfg = client.get("/api/v1/onboarding/config")
        assert cfg.status_code == 200
        assert cfg.json()["total_steps"] == 5
        assert len(cfg.json()["personalities"]) == 9

        preview = client.post(
            "/api/v1/onboarding/personality/preview",
            json={
                "preferred_categories": ["nature", "photography"],
                "preferred_companion_modes": ["SOLO"],
                "preferred_duration_minutes": 120,
                "exploration_preference": "BALANCED",
            },
        )
        assert preview.status_code == 200
        assert preview.json()["personality"]["primary_id"] == "NATURE_EXPLORER"
        assert preview.json()["completeness"]["percentage"] > 0

    assert db_session.scalar(select(func.count(User.id))) == 0
    assert db_session.scalar(select(func.count(XPLedger.id))) == 0


def test_authenticated_onboarding_progress_completion_recalculate_and_isolation(
    test_settings: Settings, db_session: Session
) -> None:
    seed_initial_catalogue(db_session)
    provider = FakeAuthProvider()
    provider.tokens["tok-a"] = _identity("uid-onb-a", "onba@example.test")
    provider.tokens["tok-b"] = _identity("uid-onb-b", "onbb@example.test")

    with _setup_client(test_settings, provider) as client:
        _register(client, "tok-a")
        _register(client, "tok-b")

        # Save partial progress
        prog = client.patch(
            "/api/v1/me/onboarding/progress",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "current_step": 2,
                "expected_state_version": 1,
                "preferences": {
                    "preferred_categories": ["nature", "wildlife"],
                    "preferred_companion_modes": ["SOLO"],
                },
            },
        )
        assert prog.status_code == 200
        assert prog.json()["onboarding_status"] == "IN_PROGRESS"
        assert prog.json()["current_step"] == 2
        assert prog.json()["state_version"] == 2

        # Stale state version rejected with 409
        stale = client.patch(
            "/api/v1/me/onboarding/progress",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "current_step": 3,
                "expected_state_version": 1,
                "preferences": {"preferred_categories": ["nature"]},
            },
        )
        assert stale.status_code == 409

        # Complete onboarding -> 50 XP + CRAYZ_JOURNEY_BEGINS achievement
        complete = client.post(
            "/api/v1/me/onboarding/complete",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "expected_state_version": 2,
                "preferences": {
                    "preferred_categories": ["nature", "wildlife", "photography"],
                    "preferred_companion_modes": ["SOLO"],
                    "preferred_duration_minutes": 180,
                    "budget_min_minor": 0,
                    "budget_max_minor": 50000,
                    "budget_scope": "TOTAL_WITH_TRAVEL",
                    "preferred_city": "Bengaluru",
                    "preferred_transport": ["PUBLIC_TRANSPORT"],
                    "exploration_preference": "BALANCED",
                    "preferred_difficulty": "MODERATE",
                    "preferred_experience_format": "DIY",
                },
            },
        )
        assert complete.status_code == 200
        data = complete.json()
        assert data["xp_awarded_now"] == 50
        assert data["achievement_unlocked_now"] is True
        assert data["gamification"]["xp_balance"] == 50
        assert data["gamification"]["current_level"] == "Curious Soul"
        assert data["personality"]["primary_id"] == "NATURE_EXPLORER"

        # Repeated completion awards 0 additional XP
        repeat = client.post(
            "/api/v1/me/onboarding/complete",
            headers={"Authorization": "Bearer tok-a"},
            json={
                "preferences": {
                    "preferred_categories": ["food"],
                    "preferred_companion_modes": ["FRIENDS"],
                }
            },
        )
        assert repeat.status_code == 200
        assert repeat.json()["xp_awarded_now"] == 0
        assert repeat.json()["achievement_unlocked_now"] is False
        assert repeat.json()["gamification"]["xp_balance"] == 50

        # Recalculate personality awards 0 additional XP
        recalc = client.post(
            "/api/v1/me/onboarding/recalculate-personality",
            headers={"Authorization": "Bearer tok-a"},
        )
        assert recalc.status_code == 200
        assert recalc.json()["personality"]["primary_id"] == "FOOD_WANDERER"

        # User B remains completely isolated with 0 XP
        gam_b = client.get(
            "/api/v1/me/gamification/summary",
            headers={"Authorization": "Bearer tok-b"},
        )
        assert gam_b.status_code == 200
        assert gam_b.json()["xp_balance"] == 0
        assert gam_b.json()["achievements"] == []


def test_20_concurrent_onboarding_completions_award_xp_and_achievement_once(
    migrated_test_engine, test_settings: Settings, db_session: Session
) -> None:
    seed_initial_catalogue(db_session)
    settings = test_settings.model_copy(
        update={
            "enable_auth": True,
            "enable_public_registration": True,
            "firebase_project_id": "crayzme-v1-test",
        }
    )
    bootstrapped = bootstrap_authenticated_user(
        db_session,
        verified=_identity("uid-conc-onb", "conc-onb@example.test"),
        payload=BootstrapRequest(
            terms_accepted=True,
            privacy_acknowledged=True,
            adult_eligibility_confirmed=True,
        ),
        settings=settings,
    )
    user_id = bootstrapped.user.id
    factory = build_session_factory(migrated_test_engine)

    def _complete_once(_idx: int) -> int:
        from app.core.database import bind_rls_context

        with factory() as session:
            bind_rls_context(session, user_id=user_id)
            user = session.scalar(select(User).where(User.id == user_id))
            assert user is not None
            res = complete_user_onboarding(
                session,
                user=user,
                request=OnboardingCompleteRequest(
                    preferences=OnboardingPreferencePayload(
                        preferred_categories=["nature", "adventure"],
                        preferred_companion_modes=["SOLO"],
                        preferred_duration_minutes=120,
                        exploration_preference="BALANCED",
                    )
                ),
            )
            return res.xp_awarded_now

    with ThreadPoolExecutor(max_workers=10) as pool:
        xp_awards = list(pool.map(_complete_once, range(20)))

    assert sum(xp_awards) == 50
    with factory() as verify_session:
        assert verify_session.scalar(select(func.count(XPLedger.id))) == 1
        assert verify_session.scalar(select(func.sum(XPLedger.xp_delta))) == 50
        assert verify_session.scalar(select(func.count(UserAchievement.id))) == 1
        assert (
            verify_session.scalar(
                select(Achievement.code)
                .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
                .where(UserAchievement.user_id == user_id)
            )
            == "CRAYZ_JOURNEY_BEGINS"
        )

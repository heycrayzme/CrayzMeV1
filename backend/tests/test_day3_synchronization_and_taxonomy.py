"""Day 3 Synchronization, Activity Taxonomy & Catalogue Gap acceptance tests."""

from datetime import UTC, datetime, timedelta

from app.ai.gateway import CrayzAIGateway
from app.ai.providers import LLMProviderError
from app.auth.dependencies import get_auth_provider
from app.auth.schemas import VerifiedExternalIdentity
from app.core.config import Settings
from app.core.database import bind_rls_context
from app.discovery.conversations import AskCrayzTurnRequest, process_ask_crayz_turn
from app.discovery.taxonomy import extract_activity_intent
from app.main import create_app
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    PublicationStatus,
    RiskLevel,
    UserRole,
    VerificationStatus,
)
from app.models.users import User, UserIdentity
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import select

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider
from tests.test_day3_batch_b_acceptance import MockLLMProvider


def test_activity_taxonomy_and_real_pilot_pub_flow(test_settings: Settings) -> None:
    # Activity extraction checks (synonyms, plurals, capitalization, phrasing)
    assert extract_activity_intent("some pub activity").activities == ["pub-activity"]
    assert extract_activity_intent("A place with LIVE MUSIC").activities == ["live-music"]
    assert extract_activity_intent("I want to do pottery").activities == ["pottery"]
    assert extract_activity_intent("Some kayaking").activities == ["kayaking"]
    assert extract_activity_intent("A stand-up comedy show").activities == ["stand-up-comedy"]
    assert extract_activity_intent("A quiet café").activities == ["cafe-exploration"]

    app = create_app(test_settings)
    client = TestClient(app)

    with client:
        session = app.state.session_factory()
        try:
            seed_initial_catalogue(session)
            seed_pilot_bengaluru_catalogue(session)
            session.commit()
        finally:
            session.close()

        # 1. Initial onboarding-style picks
        r_init = client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {"starting_city": "Bengaluru"},
                "session_preferences": {"preferred_categories": ["nature", "heritage", "food"]},
                "session_key": "sync-pilot-1",
            },
        )
        assert r_init.status_code == 200
        assert r_init.json()["recommendation_count"] == 3

        # 2-5. User enters "some pub activity" against real 12-item pilot
        r_pub = client.post(
            "/api/v1/discovery/ask",
            json={"message": "some pub activity", "session_key": "sync-pilot-1"},
        )
        assert r_pub.status_code == 200
        d_pub = r_pub.json()
        assert d_pub["used_llm"] is False
        assert "here are 3 tailored" not in d_pub["assistant_message"].lower()
        assert "pub activity" in d_pub["assistant_message"].lower()
        disc_pub = d_pub["discovery_response"]
        # Parks & heritage walks must NEVER be returned as pub activities
        assert disc_pub["recommendation_count"] == 0
        assert disc_pub["normalized_intent"]["requested_activities"] == ["pub-activity"]

        # 8-9. Family context conflicts with pub activity -> switch to friends
        r_fam = client.post(
            "/api/v1/discovery/ask",
            json={
                "message": "some pub activity with family",
                "session_key": "sync-fam-conflict",
            },
        )
        assert r_fam.status_code == 200
        d_fam = r_fam.json()
        assert d_fam["discovery_response"]["conflict_detected"] == (
            "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY"
        )
        assert d_fam["discovery_response"]["recommendation_count"] == 0
        assert d_fam["discovery_response"]["requires_user_confirmation"] is True

        r_friends = client.post(
            "/api/v1/discovery/ask",
            json={"message": "with friends", "session_key": "sync-fam-conflict"},
        )
        assert r_friends.status_code == 200
        assert r_friends.json()["discovery_response"]["conflict_detected"] is None
        assert r_friends.json()["discovery_response"]["normalized_intent"]["companion_mode"] == (
            "FRIENDS"
        )

        # 10-14. Pottery, kayaking, live music, peaceful, something different
        for msg in (
            "I want to do pottery",
            "some kayaking",
            "a place with live music",
            "a peaceful activity",
            "something different",
        ):
            r = client.post(
                "/api/v1/discovery/ask",
                json={"message": msg, "session_key": "sync-activities"},
            )
            assert r.status_code == 200
            assert r.json()["discovery_response"]["recommendation_count"] <= 3


def test_synthetic_nightlife_alternatives_and_admin_gap_report(test_settings: Settings) -> None:
    fake_auth = FakeAuthProvider(
        {
            "admin-tok": VerifiedExternalIdentity(
                provider="firebase",
                provider_project_id="crayzme-test",
                external_subject="uid-gap-admin",
                email="gap.admin@example.com",
                email_verified=True,
                display_name="Gap Admin",
            ),
        }
    )
    app = create_app(test_settings)
    app.dependency_overrides[get_auth_provider] = lambda: fake_auth
    client = TestClient(app)

    with client:
        session = app.state.session_factory()
        try:
            bind_rls_context(session, auth_bootstrap=True)
            seed_initial_catalogue(session)
            seed_pilot_bengaluru_catalogue(session)

            admin = User(
                display_name="Gap Admin",
                email="gap.admin@example.com",
                home_city="Bengaluru",
                role=UserRole.ADMIN.value,
                adult_eligibility_confirmed=True,
            )
            session.add(admin)
            session.flush()
            session.add(
                UserIdentity(
                    user_id=admin.id,
                    provider="firebase",
                    provider_project_id="crayzme-test",
                    external_subject="uid-gap-admin",
                )
            )

            # Synthetic verified live-music venue (not pub-activity, but genuine nightlife alt)
            music_cat = session.scalar(
                select(Category).where(Category.slug == "music-entertainment")
            )
            assert music_cat is not None
            now = datetime.now(UTC)
            live_music_exp = Experience(
                slug="indiranagar-acoustic-live-music-lounge",
                title="Indiranagar Acoustic Live Music Night",
                short_description="Evening acoustic live music showcase in Indiranagar.",
                detailed_description="Verified evening acoustic live music session.",
                city="Bengaluru",
                state="Karnataka",
                country="India",
                locality="Indiranagar",
                location_name="Indiranagar 100ft Road",
                experience_type=ExperienceType.DIY.value,
                cost_basis=CostBasis.PER_PERSON.value,
                cost_type=CostType.ESTIMATED_PAID.value,
                estimated_cost_min_minor=40000,
                estimated_cost_max_minor=60000,
                estimated_duration_minutes=120,
                difficulty=ExperienceDifficulty.EASY.value,
                indoor_outdoor=IndoorOutdoor.INDOOR.value,
                suitable_companions=["FRIENDS", "PARTNER", "SOLO"],
                interest_tags=["live-music", "acoustic", "evening-social"],
                risk_level=RiskLevel.LOW.value,
                verification_status=VerificationStatus.VERIFIED.value,
                publication_status=PublicationStatus.PUBLISHED.value,
                last_verified_at=now,
                validity_start_at=now - timedelta(days=1),
                validity_end_at=now + timedelta(days=90),
            )
            session.add(live_music_exp)
            session.flush()
            session.add(
                ExperienceCategory(
                    experience_id=live_music_exp.id, category_id=music_cat.id, is_primary=True
                )
            )
            session.commit()
        finally:
            session.close()

        # 6. "some pub activity" finds genuine live-music/nightlife closest alternative
        r_pub = client.post(
            "/api/v1/discovery/ask",
            json={"message": "some pub activity", "session_key": "sync-synth-pub"},
        )
        assert r_pub.status_code == 200
        d_pub = r_pub.json()
        assert "closest social and entertainment experiences" in d_pub["assistant_message"].lower()
        cards = d_pub["discovery_response"]["recommendations"]
        assert len(cards) == 1
        assert cards[0]["slug"] == "indiranagar-acoustic-live-music-lounge"
        assert cards[0]["match_type"] == "CLOSEST"

        # 22. Mocked LLM failure falls back cleanly
        ai_settings = test_settings.model_copy(
            update={"ai_enabled": True, "openai_api_key": "sk-mocked"}
        )
        gw = CrayzAIGateway(
            ai_settings, provider_override=MockLLMProvider(LLMProviderError("timeout"))
        )
        session = app.state.session_factory()
        try:
            r_llm_fail = process_ask_crayz_turn(
                session,
                payload=AskCrayzTurnRequest(
                    message="some pub activity", session_key="sync-synth-llm"
                ),
                user=None,
                settings=ai_settings,
                ai_gateway=gw,
            )
            assert r_llm_fail.used_llm is False
            assert r_llm_fail.discovery_response is not None
            assert len(r_llm_fail.discovery_response.recommendations) == 1
        finally:
            session.close()

        # Admin catalogue-gap report
        r_gaps = client.get(
            "/api/v1/admin/catalogue-gaps",
            headers={"Authorization": "Bearer admin-tok"},
        )
        assert r_gaps.status_code == 200
        gaps_data = r_gaps.json()
        assert gaps_data["total_published"] == 13
        assert any(a["activity"] == "pub-activity" for a in gaps_data["unmet_activity_demand"])

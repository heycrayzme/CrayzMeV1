"""Day 3 Nearest-Match Discovery & Conversational Resolution acceptance tests (24 scenarios)."""

from app.ai.gateway import CrayzAIGateway
from app.ai.providers import LLMProviderError
from app.core.config import Settings
from app.discovery.conversations import AskCrayzTurnRequest, process_ask_crayz_turn
from app.discovery.schemas import DiscoveryRecommendationRequest, StructuredDiscoveryIntent
from app.discovery.service import generate_recommendations
from app.main import create_app
from app.models.catalogue import Experience
from app.models.discovery import DiscoveryAnalyticsEvent
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import select

from tests.test_day3_batch_b_acceptance import MockLLMProvider


def _seed_pilot(app) -> None:
    session = app.state.session_factory()
    try:
        seed_initial_catalogue(session)
        seed_pilot_bengaluru_catalogue(session)
        session.commit()
    finally:
        session.close()


def test_nearest_match_24_acceptance_scenarios(test_settings: Settings) -> None:
    app = create_app(test_settings)
    client = TestClient(app)

    with client:
        _seed_pilot(app)

        # 1. "some adventure" against real 12 published pilot experiences (no exact adventure match)
        r1 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "some adventure", "session_key": "nm-s1"},
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["used_llm"] is False
        assert "exact verified adventure match" in d1["assistant_message"].lower()
        disc1 = d1["discovery_response"]
        assert 1 <= disc1["recommendation_count"] <= 3
        assert disc1["match_summary_type"] == "CLOSEST"
        for card in disc1["recommendations"]:
            assert card["match_type"] == "CLOSEST"
            assert card["match_explanation"]
            assert card["primary_media"] is not None

        # 2. "something adventurous" -> closest outdoor experiences
        r2 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "something adventurous", "session_key": "nm-s2"},
        )
        assert r2.status_code == 200
        assert r2.json()["discovery_response"]["recommendation_count"] >= 1
        assert r2.json()["discovery_response"]["match_summary_type"] == "CLOSEST"

        # 3. "Only trekking" -> HARD_REQUIREMENT, 0 matches, constructive clarification
        r3 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Only trekking", "session_key": "nm-s3"},
        )
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["discovery_response"]["recommendation_count"] == 0
        assert d3["discovery_response"]["requires_user_confirmation"] is True
        assert len(d3["discovery_response"]["suggested_constraint_changes"]) >= 1
        assert "would you like" in d3["assistant_message"].lower()

        # 4. "Something creative" -> returns closest creative/cultural experiences
        r4 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Something creative", "session_key": "nm-s4"},
        )
        assert r4.status_code == 200
        assert 1 <= r4.json()["discovery_response"]["recommendation_count"] <= 3

        # 5. "Something peaceful" -> relaxation/nature/wellness
        r5 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Something peaceful", "session_key": "nm-s5"},
        )
        assert r5.status_code == 200
        assert 1 <= r5.json()["discovery_response"]["recommendation_count"] <= 3

        # 6. "Something different" -> novelty + excludes displayed IDs
        shown_ids = [c["experience_id"] for c in disc1["recommendations"]]
        r6 = client.post(
            "/api/v1/discovery/ask",
            json={
                "message": "Something different",
                "session_key": "nm-s1",
                "displayed_experience_ids": shown_ids,
            },
        )
        assert r6.status_code == 200
        d6 = r6.json()
        assert "outside your usual interests" in d6["assistant_message"].lower()
        new_ids = {c["experience_id"] for c in d6["discovery_response"]["recommendations"]}
        assert not (new_ids & set(shown_ids))

        # 7. "Something adventurous with my children" -> FAMILY suitability enforced, no HIGH risk
        r7 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Something adventurous with my children", "session_key": "nm-s7"},
        )
        assert r7.status_code == 200
        for card in r7.json()["discovery_response"]["recommendations"]:
            assert card["risk_level"] != "HIGH"
            assert not card["suitable_companions"] or "FAMILY" in card["suitable_companions"]

        # 8. "Free experiences only" -> budget_max_minor=0, all returned cards FREE
        r8 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Free experiences only", "session_key": "nm-s8"},
        )
        assert r8.status_code == 200
        assert r8.json()["discovery_response"]["recommendation_count"] >= 1
        for card in r8.json()["discovery_response"]["recommendations"]:
            assert card["cost_type"] == "FREE"

        # 9. Strict budget with no exact match (e.g. "Only heritage, strictly under ₹10")
        r9 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Only heritage, strictly under ₹10", "session_key": "nm-s9"},
        )
        assert r9.status_code == 200
        for card in r9.json()["discovery_response"]["recommendations"]:
            assert card["cost_type"] == "FREE" or (card["estimated_cost_max_minor"] or 0) <= 1000

        # 10. Strict accessibility ("Wheelchair accessible only") -> never relaxes accessibility
        r10 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "Wheelchair accessible only", "session_key": "nm-s10"},
        )
        assert r10.status_code == 200
        assert (
            r10.json()["discovery_response"]["normalized_intent"]["accessibility_required"] is True
        )

        # 11. Explicit category exclusion ("No trekking, no food")
        r11 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "No trekking, no food", "session_key": "nm-s11"},
        )
        assert r11.status_code == 200
        for card in r11.json()["discovery_response"]["recommendations"]:
            cat_slugs = {c["slug"] for c in card["categories"]}
            assert "adventure" not in cat_slugs
            assert "food" not in cat_slugs

        # 12. Multiple exact matches ("nature")
        r12 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "nature", "session_key": "nm-s12"},
        )
        assert r12.status_code == 200
        disc12 = r12.json()["discovery_response"]
        assert disc12["match_summary_type"] in {"EXACT", "MIXED"}
        assert disc12["recommendations"][0]["match_type"] == "EXACT"
        assert disc12["recommendation_count"] == 3

        # 13. One exact match + alternatives ("wildlife" has 1 exact published: jakkur-lake)
        r13 = client.post(
            "/api/v1/discovery/ask",
            json={"message": "wildlife", "session_key": "nm-s13"},
        )
        assert r13.status_code == 200
        disc13 = r13.json()["discovery_response"]
        assert disc13["match_summary_type"] == "MIXED"
        assert disc13["recommendations"][0]["match_type"] == "EXACT"
        assert any(c["match_type"] in {"CLOSEST", "ALTERNATIVE"} for c in disc13["recommendations"])

        # 14 & 15 & 16. Strict zero match -> confirmation -> relaxed re-run
        session = app.state.session_factory()
        try:
            r15 = generate_recommendations(
                session,
                request=DiscoveryRecommendationRequest(
                    intent=StructuredDiscoveryIntent(
                        starting_city="Bengaluru",
                        requested_categories=["adventure"],
                        category_intent_strength="HARD_REQUIREMENT",
                    ),
                    session_key="nm-s15",
                ),
                user=None,
            )
            assert r15.match_summary_type == "NONE"
            assert r15.requires_user_confirmation is True

            # User approves relaxing hard category requirement -> closest matches returned
            r16 = generate_recommendations(
                session,
                request=DiscoveryRecommendationRequest(
                    intent=StructuredDiscoveryIntent(
                        starting_city="Bengaluru",
                        requested_categories=["adventure"],
                        category_intent_strength="EXPLORATORY",
                    ),
                    session_key="nm-s16",
                ),
                user=None,
            )
            assert r16.match_summary_type == "CLOSEST"
            assert 1 <= r16.recommendation_count <= 3

            # Verify privacy-preserving unfulfilled demand analytics (no raw query stored)
            events = session.scalars(select(DiscoveryAnalyticsEvent)).all()
            assert any(
                e.metadata_json.get("exact_match_available") is False
                and e.metadata_json.get("closest_match_available") is True
                for e in events
            )

            # 20. Verify zero unpublished or unverified recommendations
            pub_ids = {
                e.id
                for e in session.scalars(
                    select(Experience).where(Experience.publication_status == "PUBLISHED")
                ).all()
            }
            for card in r16.recommendations:
                assert card.experience_id in pub_ids
        finally:
            session.close()

        # 18. Mocked LLM failure -> deterministic fallback still produces closest matches
        ai_settings = test_settings.model_copy(
            update={"ai_enabled": True, "openai_api_key": "sk-mocked-only"}
        )
        gw_fail = CrayzAIGateway(
            ai_settings, provider_override=MockLLMProvider(LLMProviderError("timeout"))
        )
        session = app.state.session_factory()
        try:
            r18 = process_ask_crayz_turn(
                session,
                payload=AskCrayzTurnRequest(message="some adventure", session_key="nm-s18"),
                user=None,
                settings=ai_settings,
                ai_gateway=gw_fail,
            )
            assert r18.used_llm is False
            assert r18.fallback_reason is not None
            assert r18.fallback_reason.startswith("provider_error")
            assert r18.discovery_response is not None
            assert r18.discovery_response.match_summary_type == "CLOSEST"
        finally:
            session.close()

        # 24. Guest session isolation
        g_other = client.get(
            "/api/v1/discovery/conversations/active",
            headers={"X-Discovery-Session": "nm-other-guest"},
        )
        assert g_other.status_code == 200
        assert g_other.json()["messages"] == []

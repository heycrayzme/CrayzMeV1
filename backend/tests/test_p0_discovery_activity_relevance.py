"""P0 tests for Ask CRAYZ intent classification, activity search, precedence, and relevance."""

from __future__ import annotations

from app.core.database import bind_rls_context
from app.discovery.conversations import _extract_locality_from_text, extract_deterministic_proposal
from app.discovery.geo import resolve_locality_coords
from app.discovery.taxonomy import (
    detect_explicit_activity_phrase,
    extract_activity_intent,
    normalize_activity_text,
)
from app.main import create_app
from app.models.enums import UserRole
from app.models.users import User, UserPreference
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_activity_normalization_aliases_and_distinctions():
    for variant in ("go karting", "go-karting", "gokarting", "karting", "Go-Karting!"):
        res = extract_activity_intent(variant)
        assert "go-karting" in res.activities
        assert res.understood_label == "go-karting"

    for variant in ("tufting", "rug tufting", "rug making"):
        res = extract_activity_intent(variant)
        assert "tufting" in res.activities
        assert "pottery" not in res.activities

    assert "birdwatching" in extract_activity_intent("bird watching").activities
    assert "planetarium" in extract_activity_intent("star gazing").activities
    assert "pottery" in extract_activity_intent("ceramic workshop").activities
    assert normalize_activity_text("Go-Karting!!") == "go karting"

    # Unrecognized activity phrase is never silently dropped
    assert detect_explicit_activity_phrase("archery") == "archery"
    assert detect_explicit_activity_phrase("Something different") is None
    assert detect_explicit_activity_phrase("under 500 rupees") is None
    assert detect_explicit_activity_phrase("somehting in basaveswara nagar") is None
    assert detect_explicit_activity_phrase("something in indiranagar") is None
    assert detect_explicit_activity_phrase("in basaveswara nagar") is None
    assert detect_explicit_activity_phrase("tufting in basaveswara nagar") == "tufting"

    assert _extract_locality_from_text("somehting in basaveswara nagar") == "Basaveshwara Nagar"
    assert _extract_locality_from_text("anything near kengeri") == "Kengeri"
    assert resolve_locality_coords("Basaveshwara Nagar", "Bengaluru") == (12.9915, 77.5385)

    loc_prop = extract_deterministic_proposal("somehting in basaveswara nagar", [])
    assert loc_prop.constraints.starting_locality == "Basaveshwara Nagar"
    assert loc_prop.constraints.understood_activity_label is None
    assert loc_prop.constraints.requested_activities == []

    prop = extract_deterministic_proposal("archery", [])
    assert prop.constraints.understood_activity_label == "archery"
    assert prop.constraints.requested_activities == ["archery"]


def test_p0_multi_turn_precedence_and_no_default_fallback(test_settings, db_session: Session):
    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    bind_rls_context(db_session, auth_bootstrap=True)
    user = User(
        email="p0-disc@crayzme.test",
        display_name="Nature Fan",
        home_city="Bengaluru",
        role=UserRole.EXPLORER.value,
        onboarding_status="COMPLETED",
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(
        UserPreference(
            user_id=user.id,
            preferred_categories=["nature", "adventure", "heritage"],
        )
    )
    db_session.commit()

    app = create_app(settings_override=test_settings)
    with TestClient(app) as client:
        sk = "p0-repro-session"

        # Turn 1: Something different -> novelty discovery
        t1 = client.post(
            "/api/v1/discovery/ask", json={"message": "Something different", "session_key": sk}
        )
        assert t1.status_code == 200
        assert t1.json()["action"] == "REQUEST_DIFFERENT_RECOMMENDATIONS"

        # Turn 2: tufting -> must NOT return Cubbon Park / Basavanagudi / Malleswaram
        t2 = client.post("/api/v1/discovery/ask", json={"message": "tufting", "session_key": sk})
        assert t2.status_code == 200
        d2 = t2.json()["discovery_response"]
        assert d2["normalized_intent"]["requested_activities"] == ["tufting"]
        assert d2["normalized_intent"]["understood_activity_label"] == "tufting"
        slugs2 = {r["slug"] for r in d2["recommendations"]}
        assert "cubbon-park" not in slugs2
        assert "basavanagudi-heritage-walk" not in slugs2
        assert "malleswaram-heritage-and-coffee-walk" not in slugs2

        # Turn 3: go karting -> must NOT fall back to parks/heritage walks; honest no-match
        t3 = client.post("/api/v1/discovery/ask", json={"message": "go karting", "session_key": sk})
        assert t3.status_code == 200
        j3 = t3.json()
        d3 = j3["discovery_response"]
        assert d3["normalized_intent"]["requested_activities"] == ["go-karting"]
        assert d3["recommendation_count"] == 0
        assert "go-karting" in j3["assistant_message"].lower()

        # Turn 4: unrecognized activity ("archery") -> honest no-match, never default profile
        t4 = client.post("/api/v1/discovery/ask", json={"message": "archery", "session_key": sk})
        assert t4.status_code == 200
        j4 = t4.json()
        d4 = j4["discovery_response"]
        assert d4["normalized_intent"]["requested_activities"] == ["archery"]
        assert d4["recommendation_count"] == 0
        assert "archery" in j4["assistant_message"].lower()


def test_temple_swimming_water_theme_and_flexible_diagnostics(test_settings, db_session: Session):
    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    app = create_app(settings_override=test_settings)
    with TestClient(app) as client:
        # Temple must never map to palaces-monuments
        for q in ("temple", "temples", "temple visit"):
            r = client.post("/api/v1/discovery/ask", json={"message": q, "session_key": f"t-{q}"})
            assert r.status_code == 200
            d = r.json()["discovery_response"]
            assert d["normalized_intent"]["requested_activities"] == ["temple-visits"]
            assert d["normalized_intent"]["understood_activity_label"] == "temple visits"

        # Swimming must never suggest social dining or parks; flexible filters not blamed
        sw = client.post(
            "/api/v1/discovery/ask",
            json={"message": "swimming", "session_key": "t-swim"},
        )
        assert sw.status_code == 200
        sw_j = sw.json()
        sw_d = sw_j["discovery_response"]
        assert sw_d["normalized_intent"]["requested_activities"] == ["swimming"]
        assert sw_d["recommendation_count"] == 0
        assert "social dining" not in sw_j["assistant_message"].lower()
        assert "water-related" in sw_j["assistant_message"].lower()
        for chg in sw_d["suggested_constraint_changes"]:
            assert "budget" not in chg.lower()
            assert "more time" not in chg.lower()

        # Water is a broad theme, not an unknown activity
        wt = client.post(
            "/api/v1/discovery/ask",
            json={"message": "water", "session_key": "t-water"},
        )
        assert wt.status_code == 200
        wt_j = wt.json()
        wt_d = wt_j["discovery_response"]
        assert "couldn't find a verified water" not in wt_j["assistant_message"].lower()
        assert "what kind of water-related experience" in wt_j["assistant_message"].lower()
        assert wt_d["recommendation_count"] >= 1
        assert {r["slug"] for r in wt_d["recommendations"]}.issubset(
            {"jakkur-lake", "lalbagh-botanical-garden", "sankey-tank"}
        )

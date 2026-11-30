"""Tests for hybrid search, pg_trgm/FTS, Indian place-name phonetics, aliases, and ranking."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.core.database import bind_rls_context
from app.discovery.hybrid_search import run_hybrid_retrieval
from app.discovery.normalization import (
    indian_phonetic_key,
    normalize_query,
    phonetic_prefix_similarity,
)
from app.main import create_app
from app.models.catalogue import Experience
from app.models.enums import PublicationStatus, VerificationStatus
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_query_normalization_and_indian_phonetics() -> None:
    assert indian_phonetic_key("Nandi") == indian_phonetic_key("Nandhi")
    assert indian_phonetic_key("Nandeeshwara") == indian_phonetic_key("Nandishwara")
    assert indian_phonetic_key("Nandeeshwara") == indian_phonetic_key("Nandeswara")
    assert indian_phonetic_key("Shivagange") == indian_phonetic_key("Sivagange")
    sim_sav = phonetic_prefix_similarity(
        indian_phonetic_key("Savandurga"),
        indian_phonetic_key("Savanadurga"),
    )
    assert sim_sav >= 0.80

    nq = normalize_query("  Go-Karting!! ")
    assert nq.cleaned == "go karting"
    assert "bengaluru" in normalize_query("Bangalore").expanded_terms


def test_hybrid_search_nandi_bhoga_cubbon_and_multi_turn(
    test_settings,
    db_session: Session,
) -> None:
    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    bind_rls_context(db_session, auth_bootstrap=True)

    now = datetime.now(UTC)
    nandi = Experience(
        title="Nandi Hills",
        slug="nandi-hills-test-pub",
        short_description="Sunrise hill viewpoint and fort walk north of Bengaluru.",
        detailed_description="Popular hilltop viewpoints and morning trek at Nandi Hills.",
        city="Chikkaballapur",
        state="Karnataka",
        locality="Nandi",
        location_name="Nandi Hills",
        latitude=Decimal("13.370200"),
        longitude=Decimal("77.683500"),
        interest_tags=["sunrise", "viewpoint", "trekking"],
        search_aliases=["Nandi Betta", "Nandhi Hills"],
        attraction_type="hill",
        themes=["mountains", "nature", "sunrise"],
        estimated_duration_minutes=180,
        estimated_cost_min_minor=0,
        estimated_cost_max_minor=20000,
        cost_type="ESTIMATED_PAID",
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        last_verified_at=now,
    )
    bhoga = Experience(
        title="Bhoga Nandeeshwara Temple",
        slug="bhoga-nandeeshwara-test-pub",
        short_description="Ancient Dravidian temple complex with stepped kalyani at Nandi.",
        detailed_description="Historic temple architecture at the base of Nandi Hills.",
        city="Chikkaballapur",
        state="Karnataka",
        locality="Nandi",
        location_name="Nandi Village",
        latitude=Decimal("13.394100"),
        longitude=Decimal("77.694200"),
        interest_tags=["temple", "architecture", "stepwell"],
        search_aliases=["Bhoga Nandeswara", "Nandishwara Temple"],
        attraction_type="temple",
        themes=["spirituality", "history"],
        estimated_duration_minutes=90,
        estimated_cost_min_minor=0,
        estimated_cost_max_minor=0,
        cost_type="FREE",
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        last_verified_at=now,
    )
    savandurga = Experience(
        title="Savandurga",
        slug="savandurga-test-pub",
        short_description="Monolithic granite hill trek near Bengaluru.",
        detailed_description="Challenging rocky hill trek and fort ruins.",
        city="Ramanagara",
        state="Karnataka",
        locality="Magadi",
        location_name="Savandurga",
        interest_tags=["trekking", "monolith"],
        search_aliases=["Savanadurga"],
        attraction_type="hill",
        themes=["mountains", "adventure"],
        estimated_duration_minutes=240,
        estimated_cost_min_minor=0,
        estimated_cost_max_minor=0,
        cost_type="FREE",
        publication_status=PublicationStatus.PUBLISHED.value,
        verification_status=VerificationStatus.VERIFIED.value,
        last_verified_at=now,
    )
    db_session.add_all([nandi, bhoga, savandurga])
    db_session.commit()

    res_nandi = run_hybrid_retrieval(db_session, "nandi", [nandi, bhoga, savandurga])
    assert res_nandi.candidates[0].experience.slug == "nandi-hills-test-pub"
    assert any(c.experience.slug == "bhoga-nandeeshwara-test-pub" for c in res_nandi.candidates)

    for q, expected_slug in [
        ("nandhi", "nandi-hills-test-pub"),
        ("nandi betta", "nandi-hills-test-pub"),
        ("bhoga", "bhoga-nandeeshwara-test-pub"),
        ("nandeeshwara", "bhoga-nandeeshwara-test-pub"),
        ("nandishwara", "bhoga-nandeeshwara-test-pub"),
        ("nandeswara", "bhoga-nandeeshwara-test-pub"),
        ("savanadurga", "savandurga-test-pub"),
    ]:
        r = run_hybrid_retrieval(db_session, q, [nandi, bhoga, savandurga])
        assert r.candidates and r.candidates[0].experience.slug == expected_slug, f"Failed for {q}"

    app = create_app(settings_override=test_settings)
    with TestClient(app) as client:
        api_nandi = client.post(
            "/api/v1/discovery/ask",
            json={"message": "nandi", "session_key": "hyb-s1"},
        )
        assert api_nandi.status_code == 200
        d = api_nandi.json()["discovery_response"]
        slugs = [c["slug"] for c in d["recommendations"]]
        assert slugs and slugs[0] == "nandi-hills-test-pub", api_nandi.json()
        assert "bhoga-nandeeshwara-test-pub" in slugs

        api_cubbon = client.post(
            "/api/v1/discovery/ask",
            json={"message": "cubbon", "session_key": "hyb-s2"},
        )
        assert api_cubbon.status_code == 200
        assert (
            api_cubbon.json()["discovery_response"]["recommendations"][0]["slug"] == "cubbon-park"
        )

        api_lalbagh = client.post(
            "/api/v1/discovery/ask",
            json={"message": "lalbagh", "session_key": "hyb-s3"},
        )
        assert api_lalbagh.status_code == 200
        assert (
            api_lalbagh.json()["discovery_response"]["recommendations"][0]["slug"]
            == "lalbagh-botanical-garden"
        )

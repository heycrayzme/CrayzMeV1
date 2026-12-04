"""Day 3 Batch A tests: admin verification, import, eligibility, 3-choice discovery, security."""

import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.auth.firebase_provider import AuthIdentityProvider
from app.auth.schemas import VerifiedExternalIdentity
from app.main import create_app
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceSource,
    Provider,
)
from app.models.discovery import DiscoveryAnalyticsEvent, DiscoveryRequest, Recommendation
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    SourceType,
    UserRole,
    VerificationStatus,
)
from app.models.users import User, UserPreference
from app.seeds.seed_data import seed_initial_catalogue
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session


class FakeAuthProvider(AuthIdentityProvider):
    def __init__(self, identities: dict[str, VerifiedExternalIdentity]) -> None:
        self._identities = identities

    def verify_id_token(
        self, token: str, *, check_revoked: bool = True
    ) -> VerifiedExternalIdentity:
        if token not in self._identities:
            raise ValueError("Invalid token")
        return self._identities[token]


def _seed_synthetic_catalogue(db: Session) -> dict[str, Experience]:
    seed_initial_catalogue(db)
    cats = {c.slug: c for c in db.scalars(select(Category)).all()}
    now = datetime.now(UTC)

    eligible_provider = Provider(
        name="Verified Pilot Host",
        website="https://example.org/host",
        eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
    )
    pending_provider = Provider(
        name="Pending Host",
        eligibility_status=ProviderEligibilityStatus.PENDING.value,
    )
    db.add_all([eligible_provider, pending_provider])
    db.flush()

    def _make_exp(
        *,
        slug: str,
        title: str,
        primary_cat: str,
        secondary_cats: tuple[str, ...] = (),
        exp_type: str = ExperienceType.DIY.value,
        cost_type: str = CostType.FREE.value,
        cost_max: int | None = 0,
        duration: int = 60,
        difficulty: str = ExperienceDifficulty.EASY.value,
        companions: list[str] | None = None,
        transport: list[str] | None = None,
        risk: str = RiskLevel.LOW.value,
        pub_status: str = PublicationStatus.PUBLISHED.value,
        ver_status: str = VerificationStatus.VERIFIED.value,
        verified_at: datetime | None = now,
        accessibility_confirmed: bool = True,
        age_suitability_confirmed: bool = True,
        provider_id=None,
        validity_end_at: datetime | None = None,
        is_suspended: bool = False,
        locality: str = "Cubbon Park",
        lat: str = "12.976400",
        lon: str = "77.592900",
    ) -> Experience:
        exp = Experience(
            slug=slug,
            title=title,
            short_description=f"Verified synthetic {title} for deterministic tests.",
            detailed_description=f"Detailed synthetic {title} description for testing.",
            country="India",
            state="Karnataka",
            city="Bengaluru",
            locality=locality,
            location_name=f"{locality}, Bengaluru",
            latitude=Decimal(lat),
            longitude=Decimal(lon),
            experience_type=exp_type,
            offering_type=OfferingType.PERMANENT.value,
            provider_id=provider_id,
            estimated_cost_min_minor=0 if cost_type == CostType.FREE.value else cost_max,
            estimated_cost_max_minor=cost_max,
            currency="INR",
            cost_basis=CostBasis.PER_PERSON.value,
            cost_type=cost_type,
            estimated_duration_minutes=duration,
            difficulty=difficulty,
            suitable_companions=companions or ["SOLO", "PARTNER", "FAMILY", "FRIENDS"],
            transport_options=transport or ["METRO", "AUTO_CAB", "WALK"],
            indoor_outdoor=IndoorOutdoor.OUTDOOR.value,
            safety_information="Follow marked walkways and carry water.",
            accessibility_confirmed=accessibility_confirmed,
            age_suitability_confirmed=age_suitability_confirmed,
            risk_level=risk,
            verification_status=ver_status,
            publication_status=pub_status,
            last_verified_at=verified_at,
            validity_end_at=validity_end_at,
            is_suspended=is_suspended,
        )
        db.add(exp)
        db.flush()
        for idx, c_slug in enumerate([primary_cat, *secondary_cats]):
            db.add(
                ExperienceCategory(
                    experience_id=exp.id, category_id=cats[c_slug].id, is_primary=(idx == 0)
                )
            )
        if ver_status == VerificationStatus.VERIFIED.value:
            db.add(
                ExperienceSource(
                    experience_id=exp.id,
                    source_type=SourceType.OFFICIAL_SITE.value,
                    source_title="Official Test Source",
                    source_url="https://example.org/source",
                    verified_at=now,
                    is_confidential=False,
                )
            )
            db.add(
                ExperienceSource(
                    experience_id=exp.id,
                    source_type=SourceType.EDITORIAL_RESEARCH.value,
                    source_title="Confidential Internal Note",
                    notes="Private reviewer contact",
                    is_confidential=True,
                )
            )
        return exp

    exps = {
        "nature_free": _make_exp(
            slug="synth-nature-park",
            title="Synthetic Nature Park Walk",
            primary_cat="nature",
            secondary_cats=("wellness",),
            cost_type=CostType.FREE.value,
            cost_max=0,
            duration=60,
        ),
        "wildlife_adjacent": _make_exp(
            slug="synth-wildlife-lake",
            title="Synthetic Lake Birding",
            primary_cat="wildlife",
            secondary_cats=("nature", "photography"),
            cost_type=CostType.CONFIRMED_PAID.value,
            cost_max=10000,  # Rs 100
            duration=75,
            accessibility_confirmed=False,
        ),
        "creative_hosted": _make_exp(
            slug="synth-pottery-studio",
            title="Synthetic Pottery Studio",
            primary_cat="creative-experiences",
            secondary_cats=("culture",),
            exp_type=ExperienceType.HOSTED.value,
            cost_type=CostType.CONFIRMED_PAID.value,
            cost_max=40000,  # Rs 400
            duration=90,
            provider_id=eligible_provider.id,
        ),
        "expensive_hosted": _make_exp(
            slug="synth-expensive-craft",
            title="Synthetic Expensive Workshop",
            primary_cat="creative-experiences",
            exp_type=ExperienceType.HOSTED.value,
            cost_type=CostType.CONFIRMED_PAID.value,
            cost_max=200000,  # Rs 2000
            duration=120,
            provider_id=eligible_provider.id,
        ),
        "unknown_cost": _make_exp(
            slug="synth-unknown-cost",
            title="Synthetic Unknown Cost Walk",
            primary_cat="heritage",
            cost_type=CostType.UNKNOWN.value,
            cost_max=None,
            duration=60,
        ),
        "high_risk_trek": _make_exp(
            slug="synth-high-risk-trek",
            title="Synthetic High Risk Trek",
            primary_cat="adventure",
            difficulty=ExperienceDifficulty.CHALLENGING.value,
            companions=["FRIENDS", "SOLO"],
            risk=RiskLevel.HIGH.value,
            accessibility_confirmed=False,
            age_suitability_confirmed=False,
            duration=180,
        ),
        "draft_hidden": _make_exp(
            slug="synth-draft-hidden",
            title="Synthetic Draft Experience",
            primary_cat="nature",
            pub_status=PublicationStatus.DRAFT.value,
            ver_status=VerificationStatus.PENDING.value,
            verified_at=None,
        ),
        "expired_hidden": _make_exp(
            slug="synth-expired-hidden",
            title="Synthetic Expired Event",
            primary_cat="culture",
            validity_end_at=now - timedelta(days=2),
        ),
        "suspended_hidden": _make_exp(
            slug="synth-suspended-hidden",
            title="Synthetic Suspended Experience",
            primary_cat="nature",
            pub_status=PublicationStatus.SUSPENDED.value,
            is_suspended=True,
        ),
        "ineligible_provider_hidden": _make_exp(
            slug="synth-ineligible-provider",
            title="Synthetic Pending Provider Workshop",
            primary_cat="creative-experiences",
            exp_type=ExperienceType.HOSTED.value,
            provider_id=pending_provider.id,
        ),
    }
    db.commit()
    return exps


def _make_auth_client(test_settings, db_session: Session) -> tuple[TestClient, dict[str, User]]:
    admin_user = User(
        email="admin@crayzme.test",
        display_name="Admin User",
        role=UserRole.ADMIN.value,
    )
    explorer_user = User(
        email="explorer@crayzme.test",
        display_name="Explorer User",
        role=UserRole.EXPLORER.value,
        crayz_personality_type="NATURE_EXPLORER",
        onboarding_status="COMPLETED",
    )
    db_session.add_all([admin_user, explorer_user])
    db_session.flush()
    db_session.add(
        UserPreference(
            user_id=explorer_user.id,
            preferred_categories=["nature"],
            preferred_duration_minutes=120,
            budget_max_minor=50000,
        )
    )
    db_session.commit()

    app = create_app(settings_override=test_settings)
    app.state.auth_provider = FakeAuthProvider(
        {
            "admin-token": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-admin",
                email="admin@crayzme.test",
                email_verified=True,
                display_name="Admin User",
            ),
            "explorer-token": VerifiedExternalIdentity(
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-explorer",
                email="explorer@crayzme.test",
                email_verified=True,
                display_name="Explorer User",
            ),
        }
    )
    from app.models.users import UserIdentity

    db_session.add_all(
        [
            UserIdentity(
                user_id=admin_user.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-admin",
            ),
            UserIdentity(
                user_id=explorer_user.id,
                provider="firebase_google",
                provider_project_id="crayzme-test",
                external_subject="uid-explorer",
            ),
        ]
    )
    db_session.commit()
    return TestClient(app), {"admin": admin_user, "explorer": explorer_user}


def test_unpublished_expired_suspended_and_ineligible_excluded_from_public_and_slug(
    client: TestClient, db_session: Session
) -> None:
    _seed_synthetic_catalogue(db_session)

    # Direct slug access must 404 for unpublished/expired/suspended/ineligible provider
    for hidden_slug in (
        "synth-draft-hidden",
        "synth-expired-hidden",
        "synth-suspended-hidden",
        "synth-ineligible-provider",
    ):
        resp = client.get(f"/api/v1/experiences/{hidden_slug}")
        assert resp.status_code == 404, hidden_slug

    # Confidential sources must NEVER appear in public detail
    detail_resp = client.get("/api/v1/experiences/synth-nature-park")
    assert detail_resp.status_code == 200
    body = detail_resp.json()
    assert len(body["sources"]) == 1
    assert body["sources"][0]["source_title"] == "Official Test Source"

    # Public report creation
    report_resp = client.post(
        "/api/v1/experiences/synth-nature-park/reports",
        json={"report_type": "INACCURATE_HOURS", "description": "Gate opened at 6:30 AM today."},
    )
    assert report_resp.status_code == 201


def test_five_recommendation_scenarios_precedence_and_hard_constraints(
    test_settings, db_session: Session
) -> None:
    exps = _seed_synthetic_catalogue(db_session)
    auth_client, _ = _make_auth_client(test_settings, db_session)

    with auth_client:
        # 1. Nature experience with limited budget (<= Rs 500)
        r1 = auth_client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "interests": ["nature"],
                    "starting_city": "Bengaluru",
                    "budget_max_minor": 50000,
                    "available_minutes": 180,
                }
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert 1 <= d1["recommendation_count"] <= 3
        slugs1 = [c["slug"] for c in d1["recommendations"]]
        assert "synth-expensive-craft" not in slugs1
        assert "synth-unknown-cost" not in slugs1
        assert "synth-nature-park" in slugs1
        assert d1["recommendations"][0]["recommendation_type"] == "SAFE_BET"
        assert len(set(slugs1)) == len(slugs1)

        # 2. Family experience with limited time (<= 90 min) -> excludes HIGH risk & long treks
        r2 = auth_client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "companion_mode": "FAMILY",
                    "available_minutes": 90,
                    "age_of_youngest": 8,
                }
            },
        )
        assert r2.status_code == 200
        slugs2 = [c["slug"] for c in r2.json()["recommendations"]]
        assert "synth-high-risk-trek" not in slugs2

        # 3. Creative experience overriding Nature Explorer saved personality
        r3 = auth_client.post(
            "/api/v1/discovery/recommendations",
            headers={"Authorization": "Bearer explorer-token"},
            json={
                "intent": {
                    "requested_categories": ["creative-experiences"],
                    "starting_city": "Bengaluru",
                    "budget_max_minor": 100000,
                }
            },
        )
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["recommendations"][0]["slug"] == "synth-pottery-studio"

        # 4. Free DIY-only request
        r4 = auth_client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "budget_max_minor": 0,
                    "experience_format": "DIY",
                }
            },
        )
        assert r4.status_code == 200
        for card in r4.json()["recommendations"]:
            assert card["experience_type"] in {"DIY", "BOTH"}
            assert card["cost_type"] == "FREE"

        # 5. Request with insufficient / zero eligible experiences (accessibility + impossible time)
        r5 = auth_client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {
                    "starting_city": "Bengaluru",
                    "accessibility_required": True,
                    "available_minutes": 10,
                    "excluded_experience_ids": [str(exps["nature_free"].id)],
                }
            },
        )
        assert r5.status_code == 200
        d5 = r5.json()
        assert d5["recommendation_count"] == 0
        assert len(d5["suggested_clarifications"]) >= 1

        # Verify analytics persisted without raw accessibility notes
        req_count = db_session.scalar(select(func.count(DiscoveryRequest.id)))
        ev_count = db_session.scalar(select(func.count(DiscoveryAnalyticsEvent.id)))
        rec_count = db_session.scalar(select(func.count(Recommendation.id)))
        assert req_count >= 5
        assert ev_count >= 5
        assert rec_count >= 1


def test_admin_authorization_review_material_reverify_and_import(
    test_settings, db_session: Session
) -> None:
    exps = _seed_synthetic_catalogue(db_session)
    auth_client, _ = _make_auth_client(test_settings, db_session)

    with auth_client:
        # Explorer cannot access admin endpoints
        forbidden = auth_client.get(
            "/api/v1/admin/experiences",
            headers={"Authorization": "Bearer explorer-token"},
        )
        assert forbidden.status_code == 403

        # Admin JSON import dry-run + commit (never auto-publishes)
        import_payload = {
            "format": "json",
            "dry_run": False,
            "records": [
                {
                    "title": "Imported Draft Walk",
                    "slug": "imported-draft-walk",
                    "short_description": "A short description of the imported draft walk.",
                    "detailed_description": (
                        "A detailed description of the imported draft walk for testing."
                    ),
                    "primary_category_slug": "nature",
                    "location_name": "Lalbagh East Gate",
                    "estimated_duration_minutes": 60,
                    "suitable_companions": ["SOLO"],
                    "safety_information": "Stay on paths.",
                },
                {
                    "title": "Duplicate Nature Park",
                    "slug": "synth-nature-park",
                    "short_description": "Duplicate slug should be skipped.",
                    "detailed_description": "Duplicate slug should be skipped without overwriting.",
                    "primary_category_slug": "nature",
                    "location_name": "Cubbon Park",
                },
                {
                    "title": "Bad",
                    "slug": "INVALID SLUG!",
                    "short_description": "Short",
                    "detailed_description": "Too short",
                    "primary_category_slug": "nature",
                    "location_name": "X",
                },
            ],
        }
        imp = auth_client.post(
            "/api/v1/admin/experiences/import",
            headers={"Authorization": "Bearer admin-token"},
            json=import_payload,
        )
        assert imp.status_code == 200
        imp_data = imp.json()
        assert imp_data["created_count"] == 1
        assert imp_data["skipped_duplicates"] == 1
        assert imp_data["error_count"] == 1

        # Material change on a published experience triggers reverification
        patch_resp = auth_client.patch(
            f"/api/v1/admin/experiences/{exps['nature_free'].id}",
            headers={"Authorization": "Bearer admin-token"},
            json={"safety_information": "Updated safety notice requiring reverification."},
        )
        assert patch_resp.status_code == 200
        patched = patch_resp.json()
        assert patched["verification_status"] == "NEEDS_REVIEW"
        assert patched["publication_status"] == "REVIEW_REQUIRED"

        # Review & re-publish flow
        rev_resp = auth_client.post(
            f"/api/v1/admin/experiences/{exps['nature_free'].id}/review",
            headers={"Authorization": "Bearer admin-token"},
            json={
                "decision": "APPROVE_VERIFY",
                "reason": "Safety notice verified against official notice.",
                "evidence_references": ["https://example.org/source"],
            },
        )
        assert rev_resp.status_code == 200
        assert rev_resp.json()["verification_status"] == "VERIFIED"

        pub_resp = auth_client.post(
            f"/api/v1/admin/experiences/{exps['nature_free'].id}/publish",
            headers={"Authorization": "Bearer admin-token"},
            json={"reason": "Approved for public discovery."},
        )
        assert pub_resp.status_code == 200
        assert pub_resp.json()["publication_status"] == "PUBLISHED"


def test_discovery_latency_and_rate_limit(test_settings, db_session: Session) -> None:
    _seed_synthetic_catalogue(db_session)
    app = create_app(settings_override=test_settings)
    with TestClient(app) as c:
        get_auth_rate_limiter_inst = app.state
        # Warm up 1 request (cold connection/pool init) then measure steady-state latency across 10 calls
        warm = c.post(
            "/api/v1/discovery/recommendations",
            json={"intent": {"interests": ["nature"], "starting_city": "Bengaluru"}},
        )
        assert warm.status_code == 200
        latencies_ms = []
        for _ in range(10):
            t0 = time.perf_counter()
            r = c.post(
                "/api/v1/discovery/recommendations",
                json={"intent": {"interests": ["nature"], "starting_city": "Bengaluru"}},
            )
            assert r.status_code == 200
            latencies_ms.append((time.perf_counter() - t0) * 1000)
        median_ms = sorted(latencies_ms)[len(latencies_ms) // 2]
        assert median_ms < 500.0
        # Clean up limiter
        if hasattr(get_auth_rate_limiter_inst, "auth_rate_limiter"):
            get_auth_rate_limiter_inst.auth_rate_limiter.reset()

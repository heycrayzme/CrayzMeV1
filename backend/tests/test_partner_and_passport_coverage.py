"""Partner portal, passport innovations, and authorization coverage suite."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from app.auth.dependencies import get_auth_provider
from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context
from app.main import create_app
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    PublicationStatus,
    RiskLevel,
    UserRole,
    VerificationStatus,
)
from app.models.users import User, UserIdentity
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


class _StubAuthProvider:
    def __init__(self, tokens: dict[str, VerifiedExternalIdentity]) -> None:
        self._tokens = tokens

    def verify_id_token(self, token: str, check_revoked: bool = True) -> VerifiedExternalIdentity:
        if token not in self._tokens:
            raise ValueError("Invalid token")
        return self._tokens[token]


def _setup_partner_and_passport_actors(test_settings, db_session: Session):
    bind_rls_context(db_session, auth_bootstrap=True)
    p1 = User(
        display_name="Partner One",
        email="p1@crayzme.test",
        role=UserRole.EXPLORER.value,
        home_city="Bengaluru",
    )
    p2 = User(
        display_name="Partner Two",
        email="p2@crayzme.test",
        role=UserRole.EXPLORER.value,
        home_city="Bengaluru",
    )
    admin = User(
        display_name="Admin User",
        email="admin@crayzme.test",
        role=UserRole.ADMIN.value,
        home_city="Bengaluru",
    )
    db_session.add_all([p1, p2, admin])
    db_session.flush()
    for idx, u in enumerate((p1, p2, admin), start=1):
        db_session.add(
            UserIdentity(
                user_id=u.id,
                provider="google",
                provider_project_id="crayzme-test",
                external_subject=f"sub-pp-{idx}",
            )
        )

    cat = Category(slug="nature", name="Nature", description="Nature walks")
    db_session.add(cat)
    db_session.flush()

    exp = Experience(
        slug="lalbagh-seal-test",
        title="Lalbagh Seal Walk",
        short_description="Morning walk in Lalbagh",
        detailed_description="Guided morning walk in Lalbagh Botanical Garden.",
        city="Bengaluru",
        state="Karnataka",
        country="India",
        locality="Lalbagh",
        location_name="Lalbagh West Gate",
        latitude=Decimal("12.950700"),
        longitude=Decimal("77.584800"),
        interest_tags=["nature", "walking"],
        themes=["nature"],
        search_document_text="Lalbagh Seal Walk nature",
        experience_type=ExperienceType.HOSTED.value,
        offering_type=OfferingType.RECURRING.value,
        cost_type=CostType.FREE.value,
        entry_fee_minor=0,
        currency="INR",
        cost_basis=CostBasis.PER_PERSON.value,
        estimated_duration_minutes=90,
        indoor_outdoor=IndoorOutdoor.OUTDOOR.value,
        risk_level=RiskLevel.LOW.value,
        verification_status=VerificationStatus.VERIFIED.value,
        publication_status=PublicationStatus.PUBLISHED.value,
        last_verified_at=datetime.now(UTC),
    )
    db_session.add(exp)
    db_session.flush()
    db_session.add(ExperienceCategory(experience_id=exp.id, category_id=cat.id, is_primary=True))
    db_session.commit()

    auth = _StubAuthProvider(
        {
            "tok-p1": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-pp-1",
                email="p1@crayzme.test",
                email_verified=True,
                display_name="Partner One",
            ),
            "tok-p2": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-pp-2",
                email="p2@crayzme.test",
                email_verified=True,
                display_name="Partner Two",
            ),
            "tok-admin": VerifiedExternalIdentity(
                provider="google",
                provider_project_id="crayzme-test",
                external_subject="sub-pp-3",
                email="admin@crayzme.test",
                email_verified=True,
                display_name="Admin User",
            ),
        }
    )
    settings = test_settings.model_copy(update={"enable_auth": True})
    app = create_app(settings_override=settings)
    app.dependency_overrides[get_auth_provider] = lambda: auth
    return app, p1, p2, admin, exp


def test_partner_portal_full_lifecycle_and_authorization(
    test_settings, db_session: Session
) -> None:
    app, _p1, _p2, _admin, _exp = _setup_partner_and_passport_actors(test_settings, db_session)
    h1 = {"Authorization": "Bearer tok-p1"}
    h2 = {"Authorization": "Bearer tok-p2"}
    ha = {"Authorization": "Bearer tok-admin"}

    with TestClient(app) as client:
        # 1. Guest blocked
        assert client.get("/api/v1/partner/me").status_code == 401
        assert client.post("/api/v1/partner/register", json={}).status_code == 401

        # 2. Invalid payload -> 422
        bad = client.post(
            "/api/v1/partner/register",
            headers=h1,
            json={"business_name": "A"},
        )
        assert bad.status_code == 422

        # 3. Self-register partner -> PENDING_REVIEW
        reg = client.post(
            "/api/v1/partner/register",
            headers=h1,
            json={
                "business_name": "Indiranagar Clay Studio",
                "contact_name": "Asha",
                "contact_email": "asha@clay.test",
                "locality": "Indiranagar",
                "category_focus": "creative-experiences",
                "partner_type": "EXPERIENCE",
                "description": "Hands-on pottery and ceramic workshops in Indiranagar.",
            },
        )
        assert reg.status_code == 201
        pid = reg.json()["partner_id"]

        me = client.get("/api/v1/partner/me", headers=h1)
        assert me.status_code == 200
        assert me.json()["partner"]["status"] == "PENDING_REVIEW"

        # 4. Non-admin cannot access admin endpoints or publish
        assert client.get("/api/v1/partner/admin/partners", headers=h1).status_code == 403
        assert (
            client.post(
                f"/api/v1/partner/admin/partners/{pid}/decision",
                headers=h1,
                json={"decision": "APPROVE"},
            ).status_code
            == 403
        )

        # 5. Unapproved partner cannot submit events
        unapproved_ev = client.post(
            "/api/v1/partner/events",
            headers=h1,
            json={
                "title": "Pottery Wheel Sunday",
                "short_description": "Beginner pottery wheel session in Indiranagar.",
                "detailed_description": (
                    "Two-hour beginner pottery wheel session with clay included."
                ),
                "category_slug": "nature",
                "locality": "Indiranagar",
                "location_name": "Indiranagar Clay Studio",
            },
        )
        assert unapproved_ev.status_code == 403

        # 6. Admin lists & approves partner
        plist = client.get("/api/v1/partner/admin/partners", headers=ha)
        assert plist.status_code == 200
        assert any(p["partner_id"] == pid for p in plist.json())

        dec = client.post(
            f"/api/v1/partner/admin/partners/{pid}/decision",
            headers=ha,
            json={"decision": "APPROVE", "review_notes": "Verified venue"},
        )
        assert dec.status_code == 200
        assert dec.json()["status"] == "APPROVED"

        # Admin direct add partner
        direct_p = client.post(
            "/api/v1/partner/admin/partners",
            headers=ha,
            json={
                "business_name": "Koramangala Gear Rentals",
                "contact_name": "Vikram",
                "contact_email": "vikram@gear.test",
                "locality": "Koramangala",
                "category_focus": "nature",
                "partner_type": "PRODUCT_SUPPLIER",
                "description": "Rentals and outdoor kits for Bengaluru trails and walks.",
            },
        )
        assert direct_p.status_code == 201

        # 7. Approved partner submits event
        ev_start = (datetime.now(UTC) + timedelta(days=5)).isoformat()
        ev_end = (datetime.now(UTC) + timedelta(days=5, hours=2)).isoformat()
        sub = client.post(
            "/api/v1/partner/events",
            headers=h1,
            json={
                "title": "Lalbagh Seal Walk",
                "short_description": "Guided morning bird and nature walk at Lalbagh.",
                "detailed_description": (
                    "Two-hour guided walk exploring trees and birds in Lalbagh."
                ),
                "category_slug": "nature",
                "locality": "Lalbagh",
                "location_name": "Lalbagh West Gate",
                "event_start_at": ev_start,
                "event_end_at": ev_end,
                "estimated_cost_min_minor": 25000,
                "ticketing_url": "https://clay.test/tickets",
            },
        )
        assert sub.status_code == 201
        sub_id = sub.json()["submission_id"]
        assert sub.json()["dedup_risk"] in {"LOW", "MEDIUM", "HIGH"}

        # Admin lists & approves event -> publishes to experiences
        ev_list = client.get("/api/v1/partner/admin/events", headers=ha)
        assert ev_list.status_code == 200
        assert any(e["submission_id"] == sub_id for e in ev_list.json())

        ev_dec = client.post(
            f"/api/v1/partner/admin/events/{sub_id}/decision",
            headers=ha,
            json={"decision": "APPROVE", "review_notes": "Approved"},
        )
        assert ev_dec.status_code == 200
        assert ev_dec.json()["status"] == "PUBLISHED"

        # 8. Partner submits & updates product; cross-provider blocked
        prod = client.post(
            "/api/v1/partner/products",
            headers=h1,
            json={
                "title": "Beginner Ceramic Kit",
                "description": "Air-dry clay and sculpting tools for home pottery practice.",
                "price_minor": 79900,
                "stock_status": "IN_STOCK",
                "purchase_url": "https://clay.test/kit",
                "category_slugs": ["nature"],
            },
        )
        assert prod.status_code == 201
        prod_id = prod.json()["product_id"]

        # Cross-provider update blocked
        cross_prod = client.put(
            f"/api/v1/partner/products/{prod_id}",
            headers=h2,
            json={
                "title": "Hijacked Kit",
                "description": "Attempt to overwrite another partner product.",
                "stock_status": "OUT_OF_STOCK",
            },
        )
        assert cross_prod.status_code in {403, 404}

        upd_prod = client.put(
            f"/api/v1/partner/products/{prod_id}",
            headers=h1,
            json={
                "title": "Beginner Ceramic Kit v2",
                "description": "Air-dry clay and sculpting tools for home pottery practice.",
                "stock_status": "LOW_STOCK",
                "price_minor": 74900,
            },
        )
        assert upd_prod.status_code == 200

        assert client.get("/api/v1/partner/admin/products", headers=ha).status_code == 200
        prod_dec = client.post(
            f"/api/v1/partner/admin/products/{prod_id}/decision",
            headers=ha,
            json={"decision": "APPROVE"},
        )
        assert prod_dec.status_code == 200

        # 9. Partner submits & updates mobility service; admin approves; analytics
        mob = client.post(
            "/api/v1/partner/mobility",
            headers=h1,
            json={
                "provider_name": "South Bengaluru Cabs",
                "mode": "CAB",
                "service_areas": ["Indiranagar", "Lalbagh"],
                "passenger_capacity_min": 1,
                "passenger_capacity_max": 6,
                "pricing_model": "ESTIMATED",
                "base_fare_minor": 15000,
                "per_km_minor": 2000,
            },
        )
        assert mob.status_code == 201
        mob_id = mob.json()["service_id"]

        assert client.put(
            f"/api/v1/partner/mobility/{mob_id}",
            headers=h2,
            json={
                "provider_name": "Hijacked Cab",
                "mode": "CAB",
                "base_fare_minor": 99900,
            },
        ).status_code in {403, 404}
        assert (
            client.put(
                f"/api/v1/partner/mobility/{mob_id}",
                headers=h1,
                json={
                    "provider_name": "South Bengaluru Cabs",
                    "mode": "CAB",
                    "base_fare_minor": 18000,
                },
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/partner/admin/mobility/{mob_id}/decision",
                headers=ha,
                json={"decision": "APPROVE"},
            ).status_code
            == 200
        )
        assert client.get("/api/v1/partner/analytics", headers=h1).status_code == 200


def test_passport_innovations_seals_quests_squads_and_home_completions(
    test_settings, db_session: Session
) -> None:
    app, _p1, _p2, _admin, exp = _setup_partner_and_passport_actors(test_settings, db_session)
    h1 = {"Authorization": "Bearer tok-p1"}
    h2 = {"Authorization": "Bearer tok-p2"}

    with TestClient(app) as client:
        # 1. Challenge issuance & 404 on unknown exp
        missing = client.post(
            "/api/v1/me/passport/seals/challenge",
            headers=h1,
            json={"experience_id": str(uuid4())},
        )
        assert missing.status_code == 404

        chal = client.post(
            "/api/v1/me/passport/seals/challenge",
            headers=h1,
            json={"experience_id": str(exp.id)},
        )
        assert chal.status_code == 200
        qr_token = chal.json()["qr_token"]

        # 2. Tampered QR token rejected
        bad_mint = client.post(
            "/api/v1/me/passport/seals/mint",
            headers=h1,
            json={
                "experience_id": str(exp.id),
                "verification_method": "QR_NFC",
                "qr_token": qr_token[:-4] + "0000",
            },
        )
        assert bad_mint.status_code in {400, 403}

        # 3. Valid QR mint succeeds
        mint = client.post(
            "/api/v1/me/passport/seals/mint",
            headers=h1,
            json={
                "experience_id": str(exp.id),
                "verification_method": "QR_NFC",
                "qr_token": qr_token,
            },
        )
        assert mint.status_code == 201

        # 4. Geofence far away rejected; nearby succeeds for p2
        far_geo = client.post(
            "/api/v1/me/passport/seals/mint",
            headers=h2,
            json={
                "experience_id": str(exp.id),
                "verification_method": "GEOFENCE_PHOTO",
                "latitude": 13.1000,
                "longitude": 77.7000,
                "live_photo_ref": "local://photo-far.jpg",
            },
        )
        assert far_geo.status_code == 400

        near_geo = client.post(
            "/api/v1/me/passport/seals/mint",
            headers=h2,
            json={
                "experience_id": str(exp.id),
                "verification_method": "GEOFENCE_PHOTO",
                "latitude": 12.9508,
                "longitude": 77.5849,
                "live_photo_ref": "local://photo-near.jpg",
            },
        )
        assert near_geo.status_code == 201

        # 5. Quests & Squads
        quests = client.get("/api/v1/me/passport/quests", headers=h1)
        assert quests.status_code == 200

        squads = client.get("/api/v1/me/passport/squads", headers=h1)
        assert squads.status_code == 200
        rooms = squads.json()
        if isinstance(rooms, dict):
            rooms = rooms.get("rooms", [])
        if rooms:
            rid = rooms[0]["room_id"]
            msg = client.post(
                f"/api/v1/me/passport/squads/{rid}/messages",
                headers=h1,
                json={"message_text": "Heading to Lalbagh West Gate!"},
            )
            assert msg.status_code == 201

        # 6. Home completions private & isolated per user
        hc = client.post(
            "/api/v1/me/passport/home-completions",
            headers=h1,
            json={
                "experience_id": str(exp.id),
                "checklist_completed": ["step-1", "step-2"],
                "parental_attestation": True,
                "is_private": True,
            },
        )
        assert hc.status_code == 201
        assert hc.json()["is_location_verified_seal"] is False

        h1_list = client.get("/api/v1/me/passport/home-completions", headers=h1)
        h2_list = client.get("/api/v1/me/passport/home-completions", headers=h2)
        assert len(h1_list.json()) == 1
        assert len(h2_list.json()) == 0

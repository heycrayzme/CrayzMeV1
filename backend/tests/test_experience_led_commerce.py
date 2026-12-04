"""Acceptance test suite for Experience-Led Commerce & Product Partner Integration."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.discovery.commerce import match_materials_and_products
from app.discovery.commerce_router import ReferralClickRequest, record_referral_click
from app.discovery.schemas import DiscoveryRecommendationRequest, StructuredDiscoveryIntent
from app.discovery.service import generate_recommendations
from app.models.catalogue import Experience
from app.models.commerce import (
    CommerceReferralClick,
    ExperienceProductMapping,
    PartnerProduct,
)
from app.partner.router import PartnerProductCreateRequest, update_partner_product
from app.passport.innovations import HomeProjectCompletionRequest, record_home_project_completion
from fastapi import HTTPException
from sqlalchemy import select, text


@pytest.fixture(scope="module")
def _engine():
    s = get_settings()
    eng = build_engine(s)
    yield eng
    eng.dispose()


@pytest.fixture()
def db(_engine):
    sf = build_session_factory(_engine)
    with sf() as session:
        bind_rls_context(session)
        yield session


def _get_volcano(db) -> Experience:
    exp = db.scalar(select(Experience).where(Experience.slug == "diy-baking-soda-volcano"))
    assert exp is not None
    return exp


def test_01_catalog_targets_met(db):
    athome_cnt = db.execute(
        text("SELECT COUNT(*) FROM experiences WHERE execution_mode = 'AT_HOME'")
    ).scalar()
    mat_cnt = db.execute(text("SELECT COUNT(*) FROM experience_materials")).scalar()
    map_cnt = db.execute(
        text("SELECT COUNT(DISTINCT experience_id) FROM experience_product_mappings")
    ).scalar()
    assert athome_cnt >= 50
    assert mat_cnt >= 100
    assert map_cnt >= 30


def test_02_zero_budget_user_receives_free_diy_no_paid_products(db):
    resp = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query="science experiment at home",
                requested_categories=["science-learning"],
                budget_max_minor=0,
                budget_is_hard=True,
            ),
            session_key="comm-zero-budget",
        ),
        user=None,
    )
    assert len(resp.recommendations) >= 1
    for card in resp.recommendations:
        for prod in card.recommended_products:
            assert prod["price_minor"] is None or prod["price_minor"] == 0


def test_03_user_with_existing_materials_not_pushed_replacements(db):
    exp = _get_volcano(db)
    mats, prods = match_materials_and_products(
        db,
        exp,
        target_date=date(2026, 12, 10),
        raw_query="I already have baking soda and vinegar at home",
    )
    baking = next((m for m in mats if "Baking soda" in m["material_name"]), None)
    assert baking is not None and baking["user_already_has"] is True
    # Product mapped to Baking soda is suppressed
    assert len(prods) == 0


def test_04_age_appropriateness_filtering(db):
    exp = _get_volcano(db)
    prod = PartnerProduct(
        partner_id=uuid4(),
        title="Teen Advanced Titration Set",
        slug=f"teen-titration-{uuid4().hex[:6]}",
        description="For older teens only",
        price_minor=49900,
        stock_status="IN_STOCK",
        age_min=14,
        age_max=18,
        status="APPROVED",
    )
    db.add(prod)
    db.flush()
    db.add(
        ExperienceProductMapping(
            experience_id=exp.id, product_id=prod.id, mapping_role="OPTIONAL_ACCESSORY"
        )
    )
    db.flush()

    _, prods_young = match_materials_and_products(
        db, exp, target_date=date(2026, 12, 10), age_of_youngest=7
    )
    assert prod.slug not in [p["slug"] for p in prods_young]

    _, prods_teen = match_materials_and_products(
        db, exp, target_date=date(2026, 12, 10), age_of_youngest=15
    )
    assert prod.slug in [p["slug"] for p in prods_teen]
    db.rollback()


def test_05_delivery_after_intended_date_excluded(db):
    exp = _get_volcano(db)
    prod = PartnerProduct(
        partner_id=uuid4(),
        title="Slow Delivery Kit",
        slug=f"slow-kit-{uuid4().hex[:6]}",
        description="Takes 7 days",
        price_minor=29900,
        stock_status="IN_STOCK",
        delivery_days_min=5,
        delivery_days_max=7,
        status="APPROVED",
    )
    db.add(prod)
    db.flush()
    db.add(
        ExperienceProductMapping(experience_id=exp.id, product_id=prod.id, mapping_role="READY_KIT")
    )
    db.flush()

    today_d = datetime.now(UTC).date()
    _, prods_tomorrow = match_materials_and_products(
        db, exp, target_date=today_d + timedelta(days=1)
    )
    assert prod.slug not in [p["slug"] for p in prods_tomorrow]

    _, prods_later = match_materials_and_products(db, exp, target_date=today_d + timedelta(days=10))
    assert prod.slug in [p["slug"] for p in prods_later]
    db.rollback()


def test_06_uncertainty_and_unavailable_product_replaced_without_dropping_experience(db):
    exp = _get_volcano(db)
    out_prod = PartnerProduct(
        partner_id=uuid4(),
        title="Out of Stock Kit",
        slug=f"oos-kit-{uuid4().hex[:6]}",
        description="Currently unavailable",
        price_minor=39900,
        stock_status="OUT_OF_STOCK",
        status="APPROVED",
    )
    db.add(out_prod)
    db.flush()
    db.add(
        ExperienceProductMapping(
            experience_id=exp.id, product_id=out_prod.id, mapping_role="READY_KIT"
        )
    )
    db.flush()

    mats, prods = match_materials_and_products(db, exp, target_date=date(2026, 12, 10))
    assert len(mats) >= 2
    assert out_prod.slug not in [p["slug"] for p in prods]
    # Reference kit with UNKNOWN stock/price reports uncertainty accurately
    ref = next((p for p in prods if p["slug"] == "ref-kit-chemistry-basics"), None)
    assert ref is not None
    assert ref["stock_status"] == "UNKNOWN"
    assert ref["price_verified"] is False
    db.rollback()


def test_07_unapproved_product_not_published_and_commission_neutral(db):
    exp = _get_volcano(db)
    pending_prod = PartnerProduct(
        partner_id=uuid4(),
        title="Pending Approval Kit",
        slug=f"pending-kit-{uuid4().hex[:6]}",
        description="Not yet approved by staff",
        price_minor=19900,
        stock_status="IN_STOCK",
        status="PENDING_REVIEW",
    )
    high_comm = PartnerProduct(
        partner_id=uuid4(),
        title="High Commission Lower Suitability",
        slug=f"high-comm-{uuid4().hex[:6]}",
        description="Approved",
        price_minor=99900,
        stock_status="IN_STOCK",
        commission_rate_bps=2500,
        is_affiliate=True,
        status="APPROVED",
    )
    low_comm = PartnerProduct(
        partner_id=uuid4(),
        title="Best Suitability Low Commission",
        slug=f"low-comm-{uuid4().hex[:6]}",
        description="Approved",
        price_minor=19900,
        stock_status="IN_STOCK",
        commission_rate_bps=100,
        is_affiliate=True,
        status="APPROVED",
    )
    db.add_all([pending_prod, high_comm, low_comm])
    db.flush()
    db.add_all(
        [
            ExperienceProductMapping(
                experience_id=exp.id, product_id=pending_prod.id, suitability_score=1.0
            ),
            ExperienceProductMapping(
                experience_id=exp.id, product_id=high_comm.id, suitability_score=0.5
            ),
            ExperienceProductMapping(
                experience_id=exp.id, product_id=low_comm.id, suitability_score=0.99
            ),
        ]
    )
    db.flush()

    _, prods = match_materials_and_products(db, exp, target_date=date(2026, 12, 10))
    slugs = [p["slug"] for p in prods]
    assert pending_prod.slug not in slugs
    assert slugs.index(low_comm.slug) < slugs.index(high_comm.slug)
    # Affiliate disclosure is populated
    lc_item = next(p for p in prods if p["slug"] == low_comm.slug)
    assert lc_item["is_affiliate"] is True
    assert lc_item["disclosure_label"]
    db.rollback()


def test_08_partner_cannot_modify_another_partners_catalog(db):
    owner1 = uuid4()
    owner2 = uuid4()
    p1_id = uuid4()
    db.execute(
        text(
            """
            INSERT INTO partner_accounts (
                id, owner_user_id, business_name, contact_name, contact_email,
                locality, category_focus, description, status, partner_type
            )
            VALUES (
                :pid, :uid, 'Partner One', 'Owner One', 'one@example.com',
                'Indiranagar', 'science-learning', 'Test partner one',
                'APPROVED', 'PRODUCT_SUPPLIER'
            )
            """
        ),
        {"pid": p1_id, "uid": owner1},
    )
    prod = PartnerProduct(
        partner_id=p1_id,
        title="Partner One Product",
        slug=f"p1-prod-{uuid4().hex[:6]}",
        description="Owned by partner one",
        status="APPROVED",
    )
    db.add(prod)
    db.flush()

    from types import SimpleNamespace

    fake_other = SimpleNamespace(id=owner2, email="other@example.com")
    with pytest.raises(HTTPException) as exc:
        update_partner_product(
            prod.id,
            PartnerProductCreateRequest(
                title="Hacked Title", description="Unauthorized catalog edit attempt"
            ),
            db,
            fake_other,
        )
    assert exc.value.status_code == 403
    db.rollback()


def test_09_referral_click_no_pii_and_no_passport_seal(db):
    exp = _get_volcano(db)
    prod = db.scalar(
        select(PartnerProduct).where(PartnerProduct.slug == "ref-kit-chemistry-basics")
    )
    assert prod is not None
    res = record_referral_click(
        ReferralClickRequest(
            product_id=prod.id,
            experience_id=exp.id,
            session_key="guest-abc-123",
            link_type="AFFILIATE",
        ),
        db,
        user=None,
    )
    assert res["awarded_passport_seal"] is False
    click = db.scalar(
        select(CommerceReferralClick).where(CommerceReferralClick.id == res["click_id"])
    )
    assert click is not None
    assert click.actor_hash != "guest-abc-123"
    db.delete(click)
    db.commit()


def test_10_home_completion_private_badge_distinct_from_location_seal(db):
    exp = _get_volcano(db)
    from types import SimpleNamespace

    user = SimpleNamespace(id=uuid4(), email="diy-parent@example.com")
    res = record_home_project_completion(
        HomeProjectCompletionRequest(
            experience_id=exp.id,
            checklist_completed=["Gathered materials", "Observed CO2 reaction"],
            parental_attestation=True,
            photo_ref="private/kid-volcano.jpg",
            is_private=True,
        ),
        db,
        user,
    )
    assert res["badge_type"] == "HOME_PROJECT_BADGE"
    assert res["is_location_verified_seal"] is False
    assert res["is_private"] is True
    assert res["parental_attestation"] is True
    db.execute(
        text("DELETE FROM home_project_completions WHERE id = :cid"), {"cid": res["completion_id"]}
    )
    db.commit()

"""Partner portal APIs: registration, clearance, AI/DB deduplication, and live publishing."""

from __future__ import annotations

import json
import logging
import re
import ssl
from datetime import UTC, datetime
from difflib import SequenceMatcher
from typing import Annotated, Any
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import CurrentUserDep, require_role
from app.models.catalogue import Category, Experience, ExperienceCategory, Provider
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    UserRole,
    VerificationStatus,
)
from app.models.users import User

partner_router = APIRouter(prefix="/partner", tags=["partner-portal"])
ReviewerOrAdminDep = Annotated[
    User, Depends(require_role(UserRole.ADMIN.value, UserRole.REVIEWER.value))
]

_PARTNER_DDL = """
CREATE TABLE IF NOT EXISTS partner_accounts (
    id UUID PRIMARY KEY,
    owner_user_id UUID,
    business_name TEXT NOT NULL,
    contact_name TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    contact_phone TEXT,
    locality TEXT NOT NULL,
    category_focus TEXT NOT NULL,
    partner_type TEXT NOT NULL DEFAULT 'EXPERIENCE',
    website_url TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING_REVIEW',
    reviewed_by UUID,
    review_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS partner_event_submissions (
    id UUID PRIMARY KEY,
    partner_id UUID NOT NULL REFERENCES partner_accounts(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    short_description TEXT NOT NULL,
    detailed_description TEXT NOT NULL,
    category_slug TEXT NOT NULL,
    locality TEXT NOT NULL,
    location_name TEXT NOT NULL,
    address_or_meeting_point TEXT,
    event_start_at TIMESTAMPTZ,
    event_end_at TIMESTAMPTZ,
    estimated_cost_min_minor INTEGER,
    estimated_duration_minutes INTEGER DEFAULT 120,
    ticketing_url TEXT,
    suitable_companions TEXT[] NOT NULL DEFAULT '{SOLO,FRIENDS}',
    tags TEXT[] NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'PENDING_VERIFICATION',
    dedup_risk TEXT NOT NULL DEFAULT 'LOW',
    dedup_matches JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_verification_summary TEXT,
    published_experience_id UUID,
    published_slug TEXT,
    reviewed_by UUID,
    review_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def _ensure_partner_tables(db: Session) -> None:
    if (
        db.execute(text("SELECT to_regclass('public.partner_event_submissions')")).scalar()
        is not None
    ):
        return
    db.execute(text(_PARTNER_DDL))
    db.execute(
        text(
            "ALTER TABLE partner_accounts "
            "ADD COLUMN IF NOT EXISTS partner_type TEXT NOT NULL DEFAULT 'EXPERIENCE'"
        )
    )


def _slugify(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return s[:130] or "partner-experience"


def _run_dedup_and_ai_check(
    db: Session,
    *,
    title: str,
    locality: str,
    short_description: str,
    settings: Any,
) -> tuple[str, list[dict[str, Any]], str]:
    """Check existing experiences for duplicates using similarity + optional OpenAI review."""
    existing = db.execute(
        text("SELECT id, slug, title, locality, verification_status FROM experiences LIMIT 1500")
    ).all()
    title_l = title.lower().strip()
    loc_l = locality.lower().strip()
    matches: list[dict[str, Any]] = []

    for eid, slug, etitle, eloc, vstatus in existing:
        et_l = (etitle or "").lower().strip()
        el_l = (eloc or "").lower().strip()
        sim = SequenceMatcher(None, title_l, et_l).ratio()
        if title_l in et_l or et_l in title_l:
            sim = max(sim, 0.85)
        if el_l and loc_l and (loc_l in el_l or el_l in loc_l):
            sim += 0.08
        if sim >= 0.62:
            matches.append(
                {
                    "experience_id": str(eid),
                    "slug": slug,
                    "title": etitle,
                    "locality": eloc,
                    "verification_status": vstatus,
                    "similarity": round(min(sim, 1.0), 2),
                }
            )
    matches.sort(key=lambda x: x["similarity"], reverse=True)
    top_matches = matches[:5]
    dedup_risk = (
        "HIGH"
        if (top_matches and top_matches[0]["similarity"] >= 0.82)
        else ("MEDIUM" if top_matches else "LOW")
    )

    ai_summary = (
        f"DB deduplication found {len(top_matches)} potential match(es) (risk={dedup_risk})."
    )
    if getattr(settings, "ai_enabled", False) and getattr(settings, "llm_api_key", None):
        try:
            prompt = (
                "Review this CRAYZME partner event submission for Bengaluru quality "
                "and duplicate risk.\n"
                f"Title: {title}\nLocality: {locality}\nDescription: {short_description}\n"
                f"Top DB matches: {json.dumps(top_matches)}\n"
                "Reply in 2 concise sentences: (1) whether it looks authentic & safe "
                "for CRAYZME, (2) whether it duplicates any top DB match."
            )
            ctx = ssl.create_default_context()
            with httpx.Client(timeout=8.0, verify=ctx) as client:
                r = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                    json={
                        "model": getattr(settings, "llm_model", "gpt-4o-mini") or "gpt-4o-mini",
                        "messages": [{"role": "user", "content": prompt}],
                        "max_tokens": 120,
                        "temperature": 0.2,
                    },
                )
                if r.status_code == 200:
                    ai_text = r.json()["choices"][0]["message"]["content"].strip()
                    ai_summary = f"{ai_summary} AI Review: {ai_text}"
        except Exception:
            logging.getLogger(__name__).debug("AI deduplication summary failed", exc_info=True)

    return dedup_risk, top_matches, ai_summary


class PartnerRegisterRequest(BaseModel):
    business_name: str = Field(min_length=2, max_length=160)
    contact_name: str = Field(min_length=2, max_length=120)
    contact_email: str = Field(min_length=4, max_length=160)
    contact_phone: str | None = Field(default=None, max_length=40)
    locality: str = Field(min_length=2, max_length=120)
    category_focus: str = Field(min_length=2, max_length=80)
    partner_type: str = Field(
        default="EXPERIENCE",
        pattern="^(EXPERIENCE|PRODUCT_SUPPLIER|RENTAL_PROVIDER|MOBILITY_PROVIDER|FOOD_HOSPITALITY|LEARNING_PROVIDER|GUIDE_INSTRUCTOR|EDUCATIONAL_PARTNER|SERVICE_PROVIDER)$",
    )
    website_url: str | None = Field(default=None, max_length=300)
    description: str = Field(min_length=10, max_length=1000)


class PartnerProductCreateRequest(BaseModel):
    partner_id: UUID | None = None
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=1500)
    image_url: str | None = Field(default=None, max_length=500)
    price_minor: int | None = Field(default=None, ge=0)
    stock_status: str = Field(
        default="UNKNOWN", pattern="^(IN_STOCK|LOW_STOCK|OUT_OF_STOCK|UNKNOWN)$"
    )
    delivery_days_min: int | None = Field(default=None, ge=0, le=60)
    delivery_days_max: int | None = Field(default=None, ge=0, le=60)
    purchase_url: str | None = Field(default=None, max_length=500)
    rental_url: str | None = Field(default=None, max_length=500)
    is_rental: bool = False
    is_sponsored: bool = False
    is_affiliate: bool = False
    disclosure_label: str | None = Field(default=None, max_length=240)
    category_slugs: list[str] = Field(default_factory=list)
    age_min: int | None = Field(default=None, ge=0, le=99)
    age_max: int | None = Field(default=None, ge=0, le=99)
    safety_notes: str | None = Field(default=None, max_length=500)
    offer_expires_at: datetime | None = None


class PartnerDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    review_notes: str | None = Field(default=None, max_length=500)


class PartnerEventCreateRequest(BaseModel):
    partner_id: UUID | None = None
    title: str = Field(min_length=3, max_length=200)
    short_description: str = Field(min_length=10, max_length=400)
    detailed_description: str = Field(min_length=15, max_length=2000)
    category_slug: str = Field(min_length=2, max_length=64)
    locality: str = Field(min_length=2, max_length=120)
    location_name: str = Field(min_length=2, max_length=200)
    address_or_meeting_point: str | None = Field(default=None, max_length=400)
    event_start_at: datetime | None = None
    event_end_at: datetime | None = None
    estimated_cost_min_minor: int | None = Field(default=None, ge=0)
    estimated_duration_minutes: int = Field(default=120, ge=15, le=1440)
    ticketing_url: str | None = Field(default=None, max_length=400)
    suitable_companions: list[str] = Field(default_factory=lambda: ["SOLO", "FRIENDS"])
    tags: list[str] = Field(default_factory=list)


@partner_router.post("/register", status_code=status.HTTP_201_CREATED)
def partner_self_register(
    payload: PartnerRegisterRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Partner self-registration on partner.crayzme.com (pending CRAYZME staff clearance)."""
    _ensure_partner_tables(db)
    pid = uuid4()
    db.execute(
        text(
            """
            INSERT INTO partner_accounts (
                id, owner_user_id, business_name, contact_name, contact_email,
                contact_phone, locality, category_focus, partner_type,
                website_url, description, status
            )
            VALUES (
                :id, :uid, :bname, :cname, :cemail, :cphone, :loc, :cat,
                :ptype, :web, :desc, 'PENDING_REVIEW'
            )
            """
        ),
        {
            "id": pid,
            "uid": user.id,
            "bname": payload.business_name.strip(),
            "cname": payload.contact_name.strip(),
            "cemail": payload.contact_email.strip(),
            "cphone": payload.contact_phone,
            "loc": payload.locality.strip(),
            "cat": payload.category_focus.strip(),
            "ptype": payload.partner_type,
            "web": payload.website_url,
            "desc": payload.description.strip(),
        },
    )
    db.commit()
    return {
        "partner_id": str(pid),
        "business_name": payload.business_name,
        "status": "PENDING_REVIEW",
    }


@partner_router.get("/me")
def get_my_partner_profile(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Return the signed-in user's partner account and their submitted events."""
    _ensure_partner_tables(db)
    db.commit()
    acct = db.execute(
        text(
            """
            SELECT id, business_name, contact_name, contact_email, locality,
                   category_focus, website_url, description, status, review_notes, created_at
            FROM partner_accounts
            WHERE owner_user_id = :uid
            ORDER BY created_at DESC
            LIMIT 1
            """
        ),
        {"uid": user.id},
    ).first()
    if acct is None:
        return {"partner": None, "events": []}
    events = db.execute(
        text(
            """
            SELECT id, title, category_slug, locality, status, dedup_risk,
                   ai_verification_summary, ticketing_url, published_slug, review_notes, created_at
            FROM partner_event_submissions
            WHERE partner_id = :pid
            ORDER BY created_at DESC
            """
        ),
        {"pid": acct[0]},
    ).all()
    return {
        "partner": {
            "partner_id": str(acct[0]),
            "business_name": acct[1],
            "contact_name": acct[2],
            "contact_email": acct[3],
            "locality": acct[4],
            "category_focus": acct[5],
            "website_url": acct[6],
            "description": acct[7],
            "status": acct[8],
            "review_notes": acct[9],
        },
        "events": [
            {
                "submission_id": str(e[0]),
                "title": e[1],
                "category_slug": e[2],
                "locality": e[3],
                "status": e[4],
                "dedup_risk": e[5],
                "ai_verification_summary": e[6],
                "ticketing_url": e[7],
                "published_slug": e[8],
                "review_notes": e[9],
                "created_at": e[10].isoformat() if e[10] else None,
            }
            for e in events
        ],
    }


@partner_router.post("/events", status_code=status.HTTP_201_CREATED)
def submit_partner_event(
    payload: PartnerEventCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Cleared partner submits an event; runs DB + AI deduplication before staff approval."""
    _ensure_partner_tables(db)
    if payload.partner_id is not None:
        acct = db.execute(
            text("SELECT id, status FROM partner_accounts WHERE id = :pid"),
            {"pid": payload.partner_id},
        ).first()
    else:
        acct = db.execute(
            text(
                "SELECT id, status FROM partner_accounts "
                "WHERE owner_user_id = :uid ORDER BY created_at DESC LIMIT 1"
            ),
            {"uid": user.id},
        ).first()
    if acct is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Partner account not found."
        )
    if acct[1] != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partner account must be cleared by CRAYZME staff before submitting events.",
        )

    dedup_risk, matches, ai_summary = _run_dedup_and_ai_check(
        db,
        title=payload.title,
        locality=payload.locality,
        short_description=payload.short_description,
        settings=settings,
    )
    sub_id = uuid4()
    db.execute(
        text(
            """
            INSERT INTO partner_event_submissions (
                id, partner_id, title, short_description, detailed_description,
                category_slug, locality, location_name, address_or_meeting_point,
                event_start_at, event_end_at, estimated_cost_min_minor,
                estimated_duration_minutes, ticketing_url, suitable_companions,
                tags, status, dedup_risk, dedup_matches, ai_verification_summary
            )
            VALUES (
                :id, :pid, :title, :sdesc, :ddesc,
                :cat, :loc, :lname, :addr,
                :estart, :eend, :cost,
                :dur, :ticket, :comps,
                :tags, 'PENDING_VERIFICATION', :drisk, CAST(:dmatches AS jsonb), :aisum
            )
            """
        ),
        {
            "id": sub_id,
            "pid": acct[0],
            "title": payload.title.strip(),
            "sdesc": payload.short_description.strip(),
            "ddesc": payload.detailed_description.strip(),
            "cat": payload.category_slug.strip(),
            "loc": payload.locality.strip(),
            "lname": payload.location_name.strip(),
            "addr": payload.address_or_meeting_point,
            "estart": payload.event_start_at,
            "eend": payload.event_end_at,
            "cost": payload.estimated_cost_min_minor,
            "dur": payload.estimated_duration_minutes,
            "ticket": payload.ticketing_url,
            "comps": payload.suitable_companions,
            "tags": payload.tags,
            "drisk": dedup_risk,
            "dmatches": json.dumps(matches),
            "aisum": ai_summary,
        },
    )
    db.commit()
    return {
        "submission_id": str(sub_id),
        "status": "PENDING_VERIFICATION",
        "dedup_risk": dedup_risk,
        "dedup_matches": matches,
        "ai_verification_summary": ai_summary,
    }


@partner_router.post("/admin/partners", status_code=status.HTTP_201_CREATED)
def admin_add_partner(
    payload: PartnerRegisterRequest,
    db: DbSessionDep,
    actor: ReviewerOrAdminDep,
) -> dict[str, Any]:
    """Admin directly adds a partner (ready for staff review or immediate clearance)."""
    _ensure_partner_tables(db)
    pid = uuid4()
    db.execute(
        text(
            """
            INSERT INTO partner_accounts (
                id, owner_user_id, business_name, contact_name, contact_email,
                contact_phone, locality, category_focus, website_url, description, status
            )
            VALUES (
                :id, NULL, :bname, :cname, :cemail, :cphone, :loc, :cat,
                :web, :desc, 'PENDING_REVIEW'
            )
            """
        ),
        {
            "id": pid,
            "bname": payload.business_name.strip(),
            "cname": payload.contact_name.strip(),
            "cemail": payload.contact_email.strip(),
            "cphone": payload.contact_phone,
            "loc": payload.locality.strip(),
            "cat": payload.category_focus.strip(),
            "web": payload.website_url,
            "desc": payload.description.strip(),
        },
    )
    db.commit()
    return {
        "partner_id": str(pid),
        "business_name": payload.business_name,
        "status": "PENDING_REVIEW",
    }


@partner_router.get("/admin/partners")
def admin_list_partners(
    db: DbSessionDep,
    _actor: ReviewerOrAdminDep,
) -> list[dict[str, Any]]:
    _ensure_partner_tables(db)
    db.commit()
    rows = db.execute(
        text(
            """
            SELECT id, business_name, contact_name, contact_email, locality,
                   category_focus, website_url, status, review_notes, created_at
            FROM partner_accounts
            ORDER BY created_at DESC
            """
        )
    ).all()
    return [
        {
            "partner_id": str(r[0]),
            "business_name": r[1],
            "contact_name": r[2],
            "contact_email": r[3],
            "locality": r[4],
            "category_focus": r[5],
            "website_url": r[6],
            "status": r[7],
            "review_notes": r[8],
            "created_at": r[9].isoformat() if r[9] else None,
        }
        for r in rows
    ]


@partner_router.post("/admin/partners/{partner_id}/decision")
def admin_decide_partner(
    partner_id: UUID,
    payload: PartnerDecisionRequest,
    db: DbSessionDep,
    actor: ReviewerOrAdminDep,
) -> dict[str, Any]:
    _ensure_partner_tables(db)
    new_status = "APPROVED" if payload.decision == "APPROVE" else "REJECTED"
    res = db.execute(
        text(
            """
            UPDATE partner_accounts
            SET status = :st, reviewed_by = :aid, review_notes = :notes, updated_at = NOW()
            WHERE id = :pid
            RETURNING id, business_name, status
            """
        ),
        {"st": new_status, "aid": actor.id, "notes": payload.review_notes, "pid": partner_id},
    ).first()
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Partner not found.")
    db.commit()
    return {"partner_id": str(res[0]), "business_name": res[1], "status": res[2]}


@partner_router.get("/admin/events")
def admin_list_partner_events(
    db: DbSessionDep,
    _actor: ReviewerOrAdminDep,
) -> list[dict[str, Any]]:
    _ensure_partner_tables(db)
    db.commit()
    rows = db.execute(
        text(
            """
            SELECT s.id, p.business_name, s.title, s.category_slug, s.locality,
                   s.status, s.dedup_risk, s.dedup_matches, s.ai_verification_summary,
                   s.ticketing_url, s.published_slug, s.created_at
            FROM partner_event_submissions s
            JOIN partner_accounts p ON p.id = s.partner_id
            ORDER BY s.created_at DESC
            """
        )
    ).all()
    return [
        {
            "submission_id": str(r[0]),
            "partner_name": r[1],
            "title": r[2],
            "category_slug": r[3],
            "locality": r[4],
            "status": r[5],
            "dedup_risk": r[6],
            "dedup_matches": r[7],
            "ai_verification_summary": r[8],
            "ticketing_url": r[9],
            "published_slug": r[10],
            "created_at": r[11].isoformat() if r[11] else None,
        }
        for r in rows
    ]


@partner_router.post("/admin/events/{submission_id}/decision")
def admin_decide_partner_event(
    submission_id: UUID,
    payload: PartnerDecisionRequest,
    db: DbSessionDep,
    actor: ReviewerOrAdminDep,
) -> dict[str, Any]:
    """Staff approves and publishes a partner event into live `experiences`."""
    _ensure_partner_tables(db)
    row = db.execute(
        text(
            """
            SELECT s.id, s.partner_id, p.business_name, p.contact_email, p.website_url,
                   s.title, s.short_description, s.detailed_description, s.category_slug,
                   s.locality, s.location_name, s.address_or_meeting_point,
                   s.event_start_at, s.event_end_at, s.estimated_cost_min_minor,
                   s.estimated_duration_minutes, s.ticketing_url, s.suitable_companions, s.tags
            FROM partner_event_submissions s
            JOIN partner_accounts p ON p.id = s.partner_id
            WHERE s.id = :sid
            """
        ),
        {"sid": submission_id},
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found.")

    if payload.decision == "REJECT":
        db.execute(
            text(
                """
                UPDATE partner_event_submissions
                SET status = 'REJECTED', reviewed_by = :aid,
                    review_notes = :notes, updated_at = NOW()
                WHERE id = :sid
                """
            ),
            {"aid": actor.id, "notes": payload.review_notes, "sid": submission_id},
        )
        db.commit()
        return {"submission_id": str(submission_id), "status": "REJECTED"}

    # Ensure Provider exists
    prov_slug = _slugify(f"partner-{row[2]}")
    provider = db.scalar(select(Provider).where(Provider.external_reference == prov_slug))
    if provider is None:
        provider = Provider(
            name=row[2],
            external_reference=prov_slug,
            eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
            website=row[4],
            public_contact=row[3],
        )
        db.add(provider)
        db.flush()

    exp_slug = _slugify(f"{row[5]}-{row[9]}")
    if db.scalar(select(Experience).where(Experience.slug == exp_slug)) is not None:
        exp_slug = f"{exp_slug}-{str(submission_id)[:6]}"

    booking_links = [{"label": "Book Tickets", "url": row[16]}] if row[16] else []
    cost_min = row[14]
    cost_type = (
        CostType.FREE.value
        if cost_min == 0
        else (CostType.CONFIRMED_PAID.value if cost_min is not None else CostType.UNKNOWN.value)
    )
    now = datetime.now(UTC)
    exp = Experience(
        title=row[5],
        slug=exp_slug,
        short_description=row[6],
        detailed_description=row[7],
        city="Bengaluru",
        state="Karnataka",
        country="India",
        locality=row[9],
        location_name=row[10],
        address_or_meeting_point=row[11] or row[10],
        interest_tags=list(row[18] or []),
        themes=list(row[18] or []),
        search_document_text=f"{row[5]} {row[6]} {row[9]} {row[8]} {' '.join(row[18] or [])}",
        experience_type=ExperienceType.HOSTED.value,
        offering_type=OfferingType.ONE_TIME.value if row[12] else OfferingType.PERMANENT.value,
        event_start_at=row[12],
        event_end_at=row[13],
        provider_id=provider.id,
        estimated_cost_min_minor=cost_min,
        estimated_cost_max_minor=cost_min,
        currency="INR",
        cost_basis=CostBasis.PER_PERSON.value,
        cost_type=cost_type,
        estimated_duration_minutes=row[15] or 120,
        suitable_companions=list(row[17] or ["SOLO", "FRIENDS"]),
        indoor_outdoor=IndoorOutdoor.MIXED.value,
        external_booking_links=booking_links,
        risk_level=RiskLevel.LOW.value,
        verification_status=VerificationStatus.VERIFIED.value,
        publication_status=PublicationStatus.PUBLISHED.value,
        last_verified_at=now,
        verified_by_user_id=actor.id,
    )
    db.add(exp)
    db.flush()

    cat = db.scalar(select(Category).where(Category.slug == row[8]))
    if cat is None:
        cat = db.scalar(select(Category).where(Category.is_active.is_(True)).limit(1))
    if cat is not None:
        db.add(
            ExperienceCategory(
                experience_id=exp.id,
                category_id=cat.id,
                is_primary=True,
            )
        )

    db.execute(
        text(
            """
            UPDATE partner_event_submissions
            SET status = 'PUBLISHED', published_experience_id = :eid, published_slug = :eslug,
                reviewed_by = :aid, review_notes = :notes, updated_at = NOW()
            WHERE id = :sid
            """
        ),
        {
            "eid": exp.id,
            "eslug": exp.slug,
            "aid": actor.id,
            "notes": payload.review_notes,
            "sid": submission_id,
        },
    )
    db.commit()
    return {
        "submission_id": str(submission_id),
        "status": "PUBLISHED",
        "published_experience_id": str(exp.id),
        "published_slug": exp.slug,
    }


@partner_router.post("/products", status_code=status.HTTP_201_CREATED)
def submit_partner_product(
    payload: PartnerProductCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Approved partner submits a product, kit, or rental (pending staff & safety approval)."""
    from app.models.commerce import PartnerProduct

    _ensure_partner_tables(db)
    if payload.partner_id is not None:
        acct = db.execute(
            text("SELECT id, owner_user_id, status FROM partner_accounts WHERE id = :pid"),
            {"pid": payload.partner_id},
        ).first()
    else:
        acct = db.execute(
            text(
                "SELECT id, owner_user_id, status FROM partner_accounts "
                "WHERE owner_user_id = :uid ORDER BY created_at DESC LIMIT 1"
            ),
            {"uid": user.id},
        ).first()
    if acct is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Partner account not found."
        )
    if acct[1] is not None and acct[1] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot submit products to another partner's catalog.",
        )
    if acct[2] != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partner must be APPROVED before submitting products.",
        )

    existing = db.scalars(select(PartnerProduct)).all()
    title_l = payload.title.lower().strip()
    matches = []
    for p in existing:
        sim = SequenceMatcher(None, title_l, p.title.lower().strip()).ratio()
        if sim >= 0.72:
            matches.append({"product_id": str(p.id), "title": p.title, "similarity": round(sim, 2)})
    dedup_risk = (
        "HIGH"
        if (matches and matches[0]["similarity"] >= 0.85)
        else ("MEDIUM" if matches else "LOW")
    )

    pslug = _slugify(f"{payload.title}-{uuid4().hex[:6]}")
    prod = PartnerProduct(
        partner_id=acct[0],
        title=payload.title.strip(),
        slug=pslug,
        description=payload.description.strip(),
        image_url=payload.image_url,
        price_minor=payload.price_minor,
        stock_status=payload.stock_status,
        delivery_days_min=payload.delivery_days_min,
        delivery_days_max=payload.delivery_days_max,
        purchase_url=payload.purchase_url,
        rental_url=payload.rental_url,
        is_rental=payload.is_rental,
        is_sponsored=payload.is_sponsored,
        is_affiliate=payload.is_affiliate,
        disclosure_label=payload.disclosure_label,
        category_slugs=payload.category_slugs,
        age_min=payload.age_min,
        age_max=payload.age_max,
        safety_notes=payload.safety_notes,
        offer_expires_at=payload.offer_expires_at,
        status="PENDING_REVIEW",
        dedup_risk=dedup_risk,
        dedup_matches=matches[:5],
    )
    db.add(prod)
    db.commit()
    db.refresh(prod)
    return {
        "product_id": str(prod.id),
        "slug": prod.slug,
        "status": prod.status,
        "dedup_risk": prod.dedup_risk,
        "dedup_matches": prod.dedup_matches,
    }


@partner_router.put("/products/{product_id}")
def update_partner_product(
    product_id: UUID,
    payload: PartnerProductCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Partner updates their own product; strictly rejects modifying another partner's catalog."""
    from app.models.commerce import PartnerProduct

    prod = db.scalar(select(PartnerProduct).where(PartnerProduct.id == product_id))
    if prod is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    owner_row = db.execute(
        text("SELECT owner_user_id FROM partner_accounts WHERE id = :pid"),
        {"pid": prod.partner_id},
    ).first()
    if owner_row is None or owner_row[0] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Product partners cannot modify another partner's catalog.",
        )
    prod.title = payload.title.strip()
    prod.description = payload.description.strip()
    prod.price_minor = payload.price_minor
    prod.stock_status = payload.stock_status
    prod.delivery_days_min = payload.delivery_days_min
    prod.delivery_days_max = payload.delivery_days_max
    prod.purchase_url = payload.purchase_url
    prod.rental_url = payload.rental_url
    prod.status = "PENDING_REVIEW"
    db.commit()
    return {"product_id": str(prod.id), "status": prod.status}


@partner_router.get("/admin/products")
def admin_list_partner_products(
    db: DbSessionDep,
    _actor: ReviewerOrAdminDep,
) -> list[dict[str, Any]]:
    from app.models.commerce import PartnerProduct

    rows = db.scalars(select(PartnerProduct).order_by(PartnerProduct.created_at.desc())).all()
    return [
        {
            "product_id": str(p.id),
            "partner_id": str(p.partner_id),
            "title": p.title,
            "slug": p.slug,
            "price_minor": p.price_minor,
            "stock_status": p.stock_status,
            "status": p.status,
            "dedup_risk": p.dedup_risk,
            "safety_notes": p.safety_notes,
            "is_affiliate": p.is_affiliate,
            "is_sponsored": p.is_sponsored,
        }
        for p in rows
    ]


@partner_router.post("/admin/products/{product_id}/decision")
def admin_decide_partner_product(
    product_id: UUID,
    payload: PartnerDecisionRequest,
    db: DbSessionDep,
    actor: ReviewerOrAdminDep,
) -> dict[str, Any]:
    from app.models.commerce import PartnerProduct

    prod = db.scalar(select(PartnerProduct).where(PartnerProduct.id == product_id))
    if prod is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    prod.status = "APPROVED" if payload.decision == "APPROVE" else "REJECTED"
    prod.safety_review_notes = payload.review_notes
    prod.last_verified_at = datetime.now(UTC)
    db.commit()
    return {
        "product_id": str(prod.id),
        "status": prod.status,
        "safety_review_notes": prod.safety_review_notes,
    }


class MobilityServiceCreateRequest(BaseModel):
    partner_id: UUID | None = None
    provider_name: str = Field(min_length=2, max_length=180)
    mode: str = Field(
        pattern="^(CAB|AUTO_RICKSHAW|BICYCLE_RENTAL|MOTORCYCLE_RENTAL|SELF_DRIVE_CAR|BUS|TRAIN|METRO|WALKING|PRIVATE_VEHICLE|GROUP_TRANSPORT)$"
    )
    vehicle_type: str | None = Field(default=None, max_length=120)
    service_areas: list[str] = Field(default_factory=lambda: ["Bengaluru"])
    passenger_capacity_min: int = Field(default=1, ge=1, le=60)
    passenger_capacity_max: int = Field(default=4, ge=1, le=60)
    pricing_model: str = Field(
        default="ESTIMATED", pattern="^(FIXED|PER_KM|HOURLY|ESTIMATED|FREE)$"
    )
    base_fare_minor: int | None = Field(default=None, ge=0)
    per_km_minor: int | None = Field(default=None, ge=0)
    operating_hours: str | None = Field(default=None, max_length=160)
    booking_url: str | None = Field(default=None, max_length=500)
    rental_conditions: str | None = Field(default=None, max_length=1000)
    accessibility_supported: bool = False


@partner_router.post("/mobility", status_code=status.HTTP_201_CREATED)
def submit_mobility_service(
    payload: MobilityServiceCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Approved mobility partner configures a transportation or rental service."""
    from app.models.enablement import MobilityPartnerService

    _ensure_partner_tables(db)
    if payload.partner_id is not None:
        acct = db.execute(
            text("SELECT id, owner_user_id, status FROM partner_accounts WHERE id = :pid"),
            {"pid": payload.partner_id},
        ).first()
    else:
        acct = db.execute(
            text(
                "SELECT id, owner_user_id, status FROM partner_accounts "
                "WHERE owner_user_id = :uid ORDER BY created_at DESC LIMIT 1"
            ),
            {"uid": user.id},
        ).first()
    if acct is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Partner account not found."
        )
    if acct[1] is not None and acct[1] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot add services to another partner's catalog.",
        )
    if acct[2] != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Partner must be APPROVED."
        )

    svc = MobilityPartnerService(
        partner_id=acct[0],
        provider_name=payload.provider_name.strip(),
        mode=payload.mode,
        vehicle_type=payload.vehicle_type,
        service_areas=payload.service_areas,
        passenger_capacity_min=payload.passenger_capacity_min,
        passenger_capacity_max=payload.passenger_capacity_max,
        pricing_model=payload.pricing_model,
        base_fare_minor=payload.base_fare_minor,
        per_km_minor=payload.per_km_minor,
        operating_hours=payload.operating_hours,
        booking_url=payload.booking_url,
        rental_conditions=payload.rental_conditions,
        accessibility_supported=payload.accessibility_supported,
        status="PENDING_REVIEW",
    )
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return {"service_id": str(svc.id), "mode": svc.mode, "status": svc.status}


@partner_router.put("/mobility/{service_id}")
def update_mobility_service(
    service_id: UUID,
    payload: MobilityServiceCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Partner updates their own mobility service; rejects cross-partner modifications."""
    from app.models.enablement import MobilityPartnerService

    svc = db.scalar(select(MobilityPartnerService).where(MobilityPartnerService.id == service_id))
    if svc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mobility service not found."
        )
    owner_row = db.execute(
        text("SELECT owner_user_id FROM partner_accounts WHERE id = :pid"),
        {"pid": svc.partner_id},
    ).first()
    if owner_row is None or owner_row[0] != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Partners cannot modify another partner's catalog.",
        )
    svc.provider_name = payload.provider_name.strip()
    svc.mode = payload.mode
    svc.base_fare_minor = payload.base_fare_minor
    svc.status = "PENDING_REVIEW"
    db.commit()
    return {"service_id": str(svc.id), "status": svc.status}


@partner_router.post("/admin/mobility/{service_id}/decision")
def admin_decide_mobility_service(
    service_id: UUID,
    payload: PartnerDecisionRequest,
    db: DbSessionDep,
    actor: ReviewerOrAdminDep,
) -> dict[str, Any]:
    from app.models.enablement import MobilityPartnerService

    svc = db.scalar(select(MobilityPartnerService).where(MobilityPartnerService.id == service_id))
    if svc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mobility service not found."
        )
    svc.status = "APPROVED" if payload.decision == "APPROVE" else "REJECTED"
    svc.last_verified_at = datetime.now(UTC)
    db.commit()
    return {"service_id": str(svc.id), "status": svc.status}


@partner_router.get("/analytics")
def get_partner_referral_analytics(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Tenant-isolated referral click & conversion analytics for the signed-in partner."""
    _ensure_partner_tables(db)
    acct = db.execute(
        text(
            "SELECT id, business_name FROM partner_accounts "
            "WHERE owner_user_id = :uid ORDER BY created_at DESC LIMIT 1"
        ),
        {"uid": user.id},
    ).first()
    if acct is None:
        return {"partner_id": None, "total_clicks": 0, "confirmed_conversions": 0}
    row = db.execute(
        text(
            """
            SELECT COUNT(c.id), COALESCE(SUM(CASE WHEN c.conversion_confirmed THEN 1 ELSE 0 END), 0)
            FROM commerce_referral_clicks c
            JOIN partner_products p ON p.id = c.product_id
            WHERE p.partner_id = :pid
            """
        ),
        {"pid": acct[0]},
    ).first()
    return {
        "partner_id": str(acct[0]),
        "business_name": acct[1],
        "total_clicks": int(row[0] or 0) if row else 0,
        "confirmed_conversions": int(row[1] or 0) if row else 0,
    }

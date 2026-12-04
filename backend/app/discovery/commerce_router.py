"""Commerce referral click & conversion tracking router (no unnecessary PII)."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSessionDep
from app.auth.dependencies import OptionalUserDep
from app.models.commerce import CommerceReferralClick, PartnerProduct

commerce_router = APIRouter(prefix="/commerce", tags=["commerce"])


class ReferralClickRequest(BaseModel):
    product_id: UUID
    experience_id: UUID | None = None
    session_key: str | None = Field(default=None, max_length=128)
    link_type: str = Field(default="PURCHASE", pattern="^(PURCHASE|RENTAL|AFFILIATE)$")


class ConversionReportRequest(BaseModel):
    click_id: UUID
    conversion_ref: str = Field(min_length=2, max_length=120)


@commerce_router.post("/referral-click", status_code=status.HTTP_201_CREATED)
def record_referral_click(
    payload: ReferralClickRequest,
    db: DbSessionDep,
    user: OptionalUserDep,
) -> dict[str, Any]:
    """Record a pseudonymous product referral click (never awards a Passport seal)."""
    prod = db.scalar(select(PartnerProduct).where(PartnerProduct.id == payload.product_id))
    if prod is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    raw_actor = str(user.id) if user else (payload.session_key or "guest")
    actor_hash = hashlib.sha256(raw_actor.encode("utf-8")).hexdigest()[:32]

    click = CommerceReferralClick(
        product_id=prod.id,
        experience_id=payload.experience_id,
        actor_hash=actor_hash,
        link_type=payload.link_type,
        clicked_at=datetime.now(UTC),
    )
    db.add(click)
    db.commit()
    db.refresh(click)
    return {
        "click_id": str(click.id),
        "product_id": str(prod.id),
        "link_type": click.link_type,
        "awarded_passport_seal": False,
    }


@commerce_router.post("/conversion")
def confirm_conversion(
    payload: ConversionReportRequest,
    db: DbSessionDep,
) -> dict[str, Any]:
    """Record a partner-confirmed conversion for an existing referral click."""
    click = db.scalar(
        select(CommerceReferralClick).where(CommerceReferralClick.id == payload.click_id)
    )
    if click is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Referral click not found."
        )
    click.conversion_confirmed = True
    click.conversion_ref = payload.conversion_ref.strip()
    db.commit()
    return {
        "click_id": str(click.id),
        "conversion_confirmed": True,
        "conversion_ref": click.conversion_ref,
    }

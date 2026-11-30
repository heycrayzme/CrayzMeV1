"""Authenticated /me/shares and public /public/shares endpoints."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep
from app.discovery.router import enforce_discovery_rate_limit
from app.sharing.card_renderer import CardFormat
from app.sharing.public_resolver import render_public_share_image, resolve_public_share
from app.sharing.schemas import (
    PublicShareResolutionResponse,
    ShareCreatedResponse,
    ShareCreateRequest,
    ShareEligibilityResponse,
    SharePreviewRequest,
    SharePreviewResponse,
    ShareSummaryRead,
)
from app.sharing.service import (
    create_public_share,
    get_my_share,
    get_share_eligibility,
    list_my_shares,
    preview_share,
    render_my_share_image,
    render_preview_image,
    revoke_my_share,
)

me_shares_router = APIRouter(prefix="/me/shares", tags=["sharing"])
public_shares_router = APIRouter(prefix="/public/shares", tags=["public-sharing"])


@me_shares_router.post("/preview", response_model=SharePreviewResponse)
def post_share_preview(
    payload: SharePreviewRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> SharePreviewResponse:
    return preview_share(db, user=user, payload=payload)


@me_shares_router.post("/preview/image")
def post_share_preview_image(
    payload: SharePreviewRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    card_format: Annotated[CardFormat, Query()] = "square",
) -> Response:
    png, fname = render_preview_image(db, user=user, payload=payload, card_format=card_format)
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{fname}"',
        },
    )


@me_shares_router.post("", response_model=ShareCreatedResponse, status_code=201)
def post_create_share(
    payload: ShareCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> ShareCreatedResponse:
    return create_public_share(db, user=user, payload=payload)


@me_shares_router.get("", response_model=list[ShareSummaryRead])
def get_my_shares_list(db: DbSessionDep, user: CurrentUserDep) -> list[ShareSummaryRead]:
    return list_my_shares(db, user=user)


@me_shares_router.get("/eligibility", response_model=ShareEligibilityResponse)
def get_my_share_eligibility(db: DbSessionDep, user: CurrentUserDep) -> ShareEligibilityResponse:
    return get_share_eligibility(db, user=user)


@me_shares_router.get("/{share_id}", response_model=ShareSummaryRead)
def get_my_share_detail(share_id: UUID, db: DbSessionDep, user: CurrentUserDep) -> ShareSummaryRead:
    return get_my_share(db, user=user, share_id=share_id)


@me_shares_router.post("/{share_id}/revoke", response_model=ShareSummaryRead)
def post_revoke_my_share(
    share_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> ShareSummaryRead:
    return revoke_my_share(db, user=user, share_id=share_id)


@me_shares_router.get("/{share_id}/image")
def get_my_share_image(
    share_id: UUID,
    db: DbSessionDep,
    user: CurrentUserDep,
    card_format: Annotated[CardFormat, Query()] = "square",
) -> Response:
    png, fname = render_my_share_image(db, user=user, share_id=share_id, card_format=card_format)
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{fname}"',
        },
    )


@public_shares_router.get(
    "/{token}",
    response_model=PublicShareResolutionResponse,
    dependencies=[Depends(enforce_discovery_rate_limit)],
)
def get_public_share(
    token: str, db: DbSessionDep, response: Response
) -> PublicShareResolutionResponse:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resolve_public_share(db, token=token)


@public_shares_router.get(
    "/{token}/image",
    dependencies=[Depends(enforce_discovery_rate_limit)],
)
def get_public_share_image(
    token: str,
    db: DbSessionDep,
    card_format: Annotated[CardFormat, Query()] = "square",
) -> Response:
    png = render_public_share_image(db, token=token, card_format=card_format)
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store",
            "X-Robots-Tag": "noindex, nofollow",
        },
    )

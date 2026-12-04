"""Passport innovations: QR/NFC + geofenced seal minting, micro-passports, and 48h squad rooms."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.deps import DbSessionDep, SettingsDep
from app.auth.dependencies import CurrentUserDep
from app.models.catalogue import Experience

passport_innovations_router = APIRouter(prefix="/me/passport", tags=["passport-innovations"])

_INNOVATIONS_DDL = """
CREATE TABLE IF NOT EXISTS passport_micro_quests (
    quest_slug TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    neighborhood_or_theme TEXT NOT NULL,
    required_count INTEGER NOT NULL DEFAULT 3,
    window_days INTEGER NOT NULL DEFAULT 30,
    matching_localities TEXT[] NOT NULL DEFAULT '{}',
    matching_categories TEXT[] NOT NULL DEFAULT '{}',
    secret_reward_title TEXT NOT NULL,
    secret_reward_description TEXT NOT NULL,
    expires_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS passport_verified_seals (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    experience_id UUID NOT NULL,
    experience_title TEXT NOT NULL,
    locality TEXT,
    category_slug TEXT,
    session_date DATE NOT NULL,
    verification_method TEXT NOT NULL,
    geofence_distance_km DOUBLE PRECISION,
    live_photo_ref TEXT,
    cryptographic_signature TEXT NOT NULL,
    minted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, experience_id, session_date)
);

CREATE TABLE IF NOT EXISTS passport_squad_rooms (
    id UUID PRIMARY KEY,
    experience_id UUID NOT NULL,
    experience_title TEXT NOT NULL,
    session_date DATE NOT NULL,
    member_user_ids UUID[] NOT NULL DEFAULT '{}',
    cosign_count INTEGER NOT NULL DEFAULT 1,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (experience_id, session_date)
);

CREATE TABLE IF NOT EXISTS passport_squad_messages (
    id UUID PRIMARY KEY,
    room_id UUID NOT NULL REFERENCES passport_squad_rooms(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    author_name TEXT NOT NULL,
    message_text TEXT NOT NULL,
    photo_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

_DEFAULT_QUESTS = (
    (
        "indiranagar-craft-trail",
        "The Indiranagar Craft Trail",
        "Complete 3 hands-on creative or craft workshops in Indiranagar within 30 days.",
        "Indiranagar · Craft",
        3,
        30,
        ["Indiranagar"],
        ["creative-experiences", "culture", "food"],
        "Secret Pottery & Pour-Over Supper Club",
        "Invite-only late-evening ceramic wheel + specialty coffee tasting in Indiranagar.",
    ),
    (
        "sunrise-bangalore",
        "Sunrise Bangalore",
        "Complete 3 early-morning outdoor or hill-trek sessions within 45 days.",
        "City & Hills · Dawn",
        3,
        45,
        ["Nandi Hills", "Skandagiri", "Savandurga", "Makalidurga", "Cubbon Park", "Lalbagh"],
        ["adventure", "nature", "wellness"],
        "Private Nandi Ridge Dawn Astronomy Walk",
        "Guided sunrise ridge walk with telescope viewing and hot filter coffee.",
    ),
    (
        "old-bengaluru-interfaith-heritage",
        "Old Bengaluru Interfaith Heritage",
        "Visit 3 historic sacred architecture or heritage landmarks in Old Bengaluru / Cantonment.",
        "Old Bengaluru · Heritage",
        3,
        60,
        ["Basavanagudi", "Shivajinagar", "Ulsoor", "Chickpete", "MG Road", "KR Market"],
        ["heritage", "culture"],
        "Curated Karaga & Tawakkal Mastan Night Walk",
        "Private historian-led walk connecting Dharmaraya Temple and Tawakkal Mastan Dargah.",
    ),
)


def _ensure_tables_and_quests(db: Session) -> None:
    if db.execute(text("SELECT to_regclass('public.passport_squad_messages')")).scalar() is None:
        db.execute(text(_INNOVATIONS_DDL))
    for q in _DEFAULT_QUESTS:
        db.execute(
            text(
                """
                INSERT INTO passport_micro_quests (
                    quest_slug, title, description, neighborhood_or_theme,
                    required_count, window_days, matching_localities, matching_categories,
                    secret_reward_title, secret_reward_description, expires_at
                )
                VALUES (
                    :slug, :title, :desc, :theme, :req, :win, :locs, :cats,
                    :rew_title, :rew_desc, NOW() + INTERVAL '90 days'
                )
                ON CONFLICT (quest_slug) DO NOTHING
                """
            ),
            {
                "slug": q[0],
                "title": q[1],
                "desc": q[2],
                "theme": q[3],
                "req": q[4],
                "win": q[5],
                "locs": q[6],
                "cats": q[7],
                "rew_title": q[8],
                "rew_desc": q[9],
            },
        )


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _seal_signing_secret(settings: SettingsDep | Any) -> str:
    return str(
        getattr(settings, "secret_key", None)
        or getattr(settings, "jwt_secret", None)
        or "crayzme-dev-seal-secret"
    )


def _sign_payload(secret: str, payload_str: str) -> str:
    return hmac.new(secret.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256).hexdigest()


class SealChallengeRequest(BaseModel):
    experience_id: UUID


class SealChallengeResponse(BaseModel):
    experience_id: UUID
    experience_title: str
    qr_token: str
    expires_at: datetime
    geofence_radius_km: float = 0.5


class SealMintRequest(BaseModel):
    experience_id: UUID
    verification_method: str = Field(pattern="^(QR_NFC|GEOFENCE_PHOTO)$")
    qr_token: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    live_photo_ref: str | None = Field(default=None, max_length=300)


class SquadMessageCreateRequest(BaseModel):
    message_text: str = Field(min_length=1, max_length=500)
    photo_url: str | None = Field(default=None, max_length=400)


@passport_innovations_router.post("/seals/challenge", response_model=SealChallengeResponse)
def create_seal_challenge(
    payload: SealChallengeRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> SealChallengeResponse:
    """Issue a time-bounded (15-min) HMAC-signed dynamic QR/NFC challenge for a venue."""
    exp = db.scalar(select(Experience).where(Experience.id == payload.experience_id))
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience not found.")
    exp_ts = int(time.time()) + 900
    raw = json.dumps(
        {"exp_id": str(exp.id), "exp_ts": exp_ts, "nonce": uuid4().hex[:10]},
        separators=(",", ":"),
        sort_keys=True,
    )
    sig = _sign_payload(_seal_signing_secret(settings), raw)
    token = f"{raw}|{sig}"
    return SealChallengeResponse(
        experience_id=exp.id,
        experience_title=exp.title,
        qr_token=token,
        expires_at=datetime.fromtimestamp(exp_ts, tz=UTC),
    )


@passport_innovations_router.post("/seals/mint", status_code=status.HTTP_201_CREATED)
def mint_verified_seal(
    payload: SealMintRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    settings: SettingsDep,
) -> dict[str, Any]:
    """Mint a cryptographic Passport seal via host QR/NFC token OR geofence + live photo."""
    _ensure_tables_and_quests(db)
    exp = db.scalar(select(Experience).where(Experience.id == payload.experience_id))
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience not found.")

    dist_km: float | None = None
    sig_digest: str

    if payload.verification_method == "QR_NFC":
        if not payload.qr_token or "|" not in payload.qr_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Valid host-scanned QR/NFC token is required.",
            )
        raw, provided_sig = payload.qr_token.rsplit("|", 1)
        expected_sig = _sign_payload(_seal_signing_secret(settings), raw)
        if not hmac.compare_digest(provided_sig, expected_sig):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cryptographic QR/NFC signature verification failed.",
            )
        parsed = json.loads(raw)
        if parsed.get("exp_id") != str(exp.id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="QR/NFC token does not match this experience.",
            )
        if int(parsed.get("exp_ts", 0)) < int(time.time()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Dynamic QR/NFC challenge has expired. Request a fresh scan.",
            )
        sig_digest = provided_sig
    else:
        if payload.latitude is None or payload.longitude is None or not payload.live_photo_ref:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Geofence check-in requires latitude, longitude, and live_photo_ref.",
            )
        if exp.latitude is not None and exp.longitude is not None:
            dist_km = round(
                _haversine_km(
                    payload.latitude,
                    payload.longitude,
                    float(exp.latitude),
                    float(exp.longitude),
                ),
                3,
            )
            if dist_km > 0.75:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Outside venue geofence ({dist_km:.2f} km away; must be within 0.75 km)."
                    ),
                )
        sig_digest = _sign_payload(
            _seal_signing_secret(settings),
            f"{user.id}:{exp.id}:{payload.latitude}:{payload.longitude}:{payload.live_photo_ref}",
        )

    primary_cat = None
    for lk in exp.category_links:
        if lk.is_primary and lk.category:
            primary_cat = lk.category.slug
            break

    seal_id = uuid4()
    session_day = datetime.now(UTC).date()
    db.execute(
        text(
            """
            INSERT INTO passport_verified_seals (
                id, user_id, experience_id, experience_title, locality, category_slug,
                session_date, verification_method, geofence_distance_km,
                live_photo_ref, cryptographic_signature
            )
            VALUES (
                :id, :uid, :eid, :title, :loc, :cat,
                :sdate, :method, :dist, :photo, :sig
            )
            ON CONFLICT (user_id, experience_id, session_date) DO UPDATE SET
                verification_method = EXCLUDED.verification_method,
                geofence_distance_km = EXCLUDED.geofence_distance_km,
                live_photo_ref = COALESCE(
                    EXCLUDED.live_photo_ref, passport_verified_seals.live_photo_ref
                ),
                cryptographic_signature = EXCLUDED.cryptographic_signature
            """
        ),
        {
            "id": seal_id,
            "uid": user.id,
            "eid": exp.id,
            "title": exp.title,
            "loc": exp.locality,
            "cat": primary_cat,
            "sdate": session_day,
            "method": payload.verification_method,
            "dist": dist_km,
            "photo": payload.live_photo_ref,
            "sig": sig_digest,
        },
    )

    # Check if other users earned this seal on the same date -> create/update 48h squad room
    co_seals = db.execute(
        text(
            """
            SELECT DISTINCT user_id FROM passport_verified_seals
            WHERE experience_id = :eid AND session_date = :sdate
            """
        ),
        {"eid": exp.id, "sdate": session_day},
    ).all()
    member_ids = [r[0] for r in co_seals]
    squad_unlocked = False
    squad_room_id = None
    if len(member_ids) >= 2:
        squad_unlocked = True
        room_row = db.execute(
            text(
                """
                INSERT INTO passport_squad_rooms (
                    id, experience_id, experience_title, session_date,
                    member_user_ids, cosign_count, expires_at
                )
                VALUES (:rid, :eid, :title, :sdate, :members, :cnt, NOW() + INTERVAL '48 hours')
                ON CONFLICT (experience_id, session_date) DO UPDATE SET
                    member_user_ids = EXCLUDED.member_user_ids,
                    cosign_count = EXCLUDED.cosign_count
                RETURNING id
                """
            ),
            {
                "rid": uuid4(),
                "eid": exp.id,
                "title": exp.title,
                "sdate": session_day,
                "members": member_ids,
                "cnt": len(member_ids),
            },
        ).first()
        squad_room_id = str(room_row[0]) if room_row else None

    db.commit()
    return {
        "seal_id": str(seal_id),
        "experience_id": str(exp.id),
        "experience_title": exp.title,
        "verification_method": payload.verification_method,
        "geofence_distance_km": dist_km,
        "cryptographic_signature": sig_digest[:16] + "...",
        "session_date": session_day.isoformat(),
        "squad_unlocked": squad_unlocked,
        "squad_room_id": squad_room_id,
    }


@passport_innovations_router.get("/quests")
def list_micro_passport_quests(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> list[dict[str, Any]]:
    """List seasonal neighborhood & theme micro-passports with the user's progress."""
    _ensure_tables_and_quests(db)
    db.commit()
    quests = db.execute(
        text(
            """
            SELECT quest_slug, title, description, neighborhood_or_theme, required_count,
                   window_days, matching_localities, matching_categories,
                   secret_reward_title, secret_reward_description, expires_at
            FROM passport_micro_quests
            WHERE is_active = TRUE
            ORDER BY quest_slug
            """
        )
    ).all()
    seals = db.execute(
        text(
            """
            SELECT locality, category_slug, minted_at
            FROM passport_verified_seals
            WHERE user_id = :uid
            """
        ),
        {"uid": user.id},
    ).all()

    out = []
    now = datetime.now(UTC)
    for q in quests:
        (
            slug,
            title,
            desc,
            theme,
            req_count,
            win_days,
            locs,
            cats,
            rew_title,
            rew_desc,
            exp_at,
        ) = q
        cutoff = now - timedelta(days=int(win_days))
        matched = 0
        for s_loc, s_cat, minted_at in seals:
            if minted_at and minted_at >= cutoff:
                loc_ok = not locs or (s_loc and any(loc.lower() in s_loc.lower() for loc in locs))
                cat_ok = not cats or (s_cat and s_cat in cats)
                if loc_ok and cat_ok:
                    matched += 1
        completed = matched >= req_count
        out.append(
            {
                "quest_slug": slug,
                "title": title,
                "description": desc,
                "neighborhood_or_theme": theme,
                "progress_count": min(matched, req_count),
                "required_count": req_count,
                "window_days": win_days,
                "is_completed": completed,
                "secret_reward_title": rew_title,
                "secret_reward_description": rew_desc
                if completed
                else "Complete this trail to unlock the secret invite-only experience.",
                "expires_at": exp_at.isoformat() if exp_at else None,
            }
        )
    return out


@passport_innovations_router.get("/squads")
def list_active_squad_rooms(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> list[dict[str, Any]]:
    """List active 48-hour post-event co-sign squad chat/photo-drop rooms."""
    _ensure_tables_and_quests(db)
    db.commit()
    rooms = db.execute(
        text(
            """
            SELECT id, experience_id, experience_title, session_date, cosign_count, expires_at
            FROM passport_squad_rooms
            WHERE :uid = ANY(member_user_ids) AND expires_at > NOW()
            ORDER BY expires_at DESC
            """
        ),
        {"uid": user.id},
    ).all()
    result = []
    for r in rooms:
        msgs = db.execute(
            text(
                """
                SELECT id, author_name, message_text, photo_url, created_at
                FROM passport_squad_messages
                WHERE room_id = :rid
                ORDER BY created_at ASC
                """
            ),
            {"rid": r[0]},
        ).all()
        result.append(
            {
                "room_id": str(r[0]),
                "experience_id": str(r[1]),
                "experience_title": r[2],
                "session_date": r[3].isoformat(),
                "cosign_count": r[4],
                "expires_at": r[5].isoformat(),
                "messages": [
                    {
                        "id": str(m[0]),
                        "author_name": m[1],
                        "message_text": m[2],
                        "photo_url": m[3],
                        "created_at": m[4].isoformat(),
                    }
                    for m in msgs
                ],
            }
        )
    return result


@passport_innovations_router.post("/squads/{room_id}/messages", status_code=status.HTTP_201_CREATED)
def post_squad_message(
    room_id: UUID,
    payload: SquadMessageCreateRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Post a message or photo drop in an active 48h squad room."""
    _ensure_tables_and_quests(db)
    room = db.execute(
        text(
            """
            SELECT id FROM passport_squad_rooms
            WHERE id = :rid AND :uid = ANY(member_user_ids) AND expires_at > NOW()
            """
        ),
        {"rid": room_id, "uid": user.id},
    ).first()
    if room is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active 48h squad room not found or expired.",
        )
    msg_id = uuid4()
    author = user.display_name or user.email.split("@")[0]
    db.execute(
        text(
            """
            INSERT INTO passport_squad_messages (
                id, room_id, user_id, author_name, message_text, photo_url
            )
            VALUES (:id, :rid, :uid, :author, :msg, :photo)
            """
        ),
        {
            "id": msg_id,
            "rid": room_id,
            "uid": user.id,
            "author": author,
            "msg": payload.message_text.strip(),
            "photo": payload.photo_url,
        },
    )
    db.commit()
    return {
        "id": str(msg_id),
        "room_id": str(room_id),
        "author_name": author,
        "message_text": payload.message_text.strip(),
        "photo_url": payload.photo_url,
    }


class HomeProjectCompletionRequest(BaseModel):
    experience_id: UUID
    checklist_completed: list[str] = Field(default_factory=list)
    parental_attestation: bool = False
    photo_ref: str | None = Field(default=None, max_length=400)
    is_private: bool = True


@passport_innovations_router.post("/home-completions", status_code=status.HTTP_201_CREATED)
def record_home_project_completion(
    payload: HomeProjectCompletionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> dict[str, Any]:
    """Record a home-based DIY/STEM completion (private by default, distinct from seals)."""
    from app.models.commerce import HomeProjectCompletion

    exp = db.scalar(select(Experience).where(Experience.id == payload.experience_id))
    if exp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experience not found.")

    comp = HomeProjectCompletion(
        user_id=user.id,
        experience_id=exp.id,
        checklist_completed=payload.checklist_completed,
        parental_attestation=payload.parental_attestation,
        photo_ref=payload.photo_ref,
        is_private=payload.is_private,
        badge_type="HOME_PROJECT_BADGE",
        completed_at=datetime.now(UTC),
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return {
        "completion_id": str(comp.id),
        "experience_id": str(exp.id),
        "experience_title": exp.title,
        "badge_type": comp.badge_type,
        "is_location_verified_seal": False,
        "is_private": comp.is_private,
        "parental_attestation": comp.parental_attestation,
        "completed_at": comp.completed_at.isoformat(),
    }


@passport_innovations_router.get("/home-completions")
def list_home_project_completions(
    db: DbSessionDep,
    user: CurrentUserDep,
) -> list[dict[str, Any]]:
    """List the user's private home-based DIY/STEM project badges."""
    from app.models.commerce import HomeProjectCompletion

    rows = db.execute(
        select(HomeProjectCompletion, Experience.title, Experience.slug)
        .join(Experience, Experience.id == HomeProjectCompletion.experience_id)
        .where(HomeProjectCompletion.user_id == user.id)
        .order_by(HomeProjectCompletion.completed_at.desc())
    ).all()
    return [
        {
            "completion_id": str(c.id),
            "experience_id": str(c.experience_id),
            "experience_title": title,
            "experience_slug": slug,
            "checklist_completed": list(c.checklist_completed or []),
            "parental_attestation": c.parental_attestation,
            "is_private": c.is_private,
            "badge_type": c.badge_type,
            "is_location_verified_seal": False,
            "completed_at": c.completed_at.isoformat(),
        }
        for c, title, slug in rows
    ]

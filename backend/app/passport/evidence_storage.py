"""Private completion verification evidence storage with strict sanitization and retention."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AppError
from app.models.gamification import VerificationEvidence
from app.services.media_storage import (
    _parse_png_dimensions,
    _parse_webp_dimensions,
    _strip_jpeg_metadata_and_get_dimensions,
)


def resolve_evidence_root(settings: Settings) -> Path:
    """Resolve private evidence directory outside any public static directory."""
    raw = Path(settings.private_evidence_dir)
    if not raw.is_absolute():
        backend_root = Path(__file__).resolve().parents[2]
        raw = (backend_root / raw).resolve()
    else:
        raw = raw.resolve()
    raw.mkdir(parents=True, exist_ok=True)
    return raw


def _safe_evidence_path(root: Path, storage_key: str) -> Path:
    if (
        not storage_key
        or "/" in storage_key
        or "\\" in storage_key
        or ".." in storage_key
        or storage_key.startswith(".")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid evidence storage key.",
        )
    candidate = (root / storage_key).resolve()
    if not candidate.is_relative_to(root):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid evidence storage path.",
        )
    return candidate


def validate_and_store_private_evidence(
    *,
    raw_bytes: bytes,
    settings: Settings,
) -> tuple[str, str, int, int, int, str]:
    """Validate real image bytes, strip EXIF/GPS metadata, and store privately.

    Returns (storage_key, mime_type, file_size_bytes, width, height, sha256_checksum).
    """
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Evidence file cannot be empty.",
        )
    if len(raw_bytes) > settings.evidence_max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Evidence image exceeds maximum size of {settings.evidence_max_bytes} bytes.",
        )

    head_lower = raw_bytes[:512].lstrip().lower()
    if head_lower.startswith((b"<svg", b"<?xml", b"<html", b"<!doctype", b"<script", b"#!/")):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unsupported or unsafe evidence file format.",
        )

    try:
        if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            mime_type, ext = "image/png", "png"
            clean_bytes = raw_bytes
            out_w, out_h = _parse_png_dimensions(raw_bytes)
        elif raw_bytes.startswith(b"\xff\xd8\xff"):
            mime_type, ext = "image/jpeg", "jpg"
            clean_bytes, out_w, out_h = _strip_jpeg_metadata_and_get_dimensions(raw_bytes)
        elif raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
            mime_type, ext = "image/webp", "webp"
            clean_bytes = raw_bytes
            out_w, out_h = _parse_webp_dimensions(raw_bytes)
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Only JPEG, PNG, and WebP images are accepted.",
            )
    except AppError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.message,
        ) from exc

    if (
        out_w <= 0
        or out_h <= 0
        or out_w > settings.evidence_max_dimension
        or out_h > settings.evidence_max_dimension
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Image dimensions exceed permitted bounds.",
        )

    checksum = hashlib.sha256(clean_bytes).hexdigest()
    storage_key = f"ev_{uuid4().hex}.{ext}"

    root = resolve_evidence_root(settings)
    dest = _safe_evidence_path(root, storage_key)
    dest.write_bytes(clean_bytes)

    return storage_key, mime_type, len(clean_bytes), out_w, out_h, checksum


def read_private_evidence_bytes(*, storage_key: str, settings: Settings) -> bytes:
    """Read private evidence bytes safely by opaque storage key."""
    root = resolve_evidence_root(settings)
    path = _safe_evidence_path(root, storage_key)
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence file is no longer available.",
        )
    return path.read_bytes()


def delete_private_evidence_file(*, storage_key: str, settings: Settings) -> bool:
    """Idempotently delete a private evidence file from disk."""
    root = resolve_evidence_root(settings)
    try:
        path = _safe_evidence_path(root, storage_key)
    except HTTPException:
        return False
    if path.is_file():
        path.unlink(missing_ok=True)
        return True
    return False


def cleanup_expired_evidence(
    db: Session, *, settings: Settings, now: datetime | None = None
) -> int:
    """Idempotently remove expired private evidence files and mark metadata deleted."""
    ref = now or datetime.now(UTC)
    expired = db.scalars(
        select(VerificationEvidence).where(
            VerificationEvidence.is_deleted.is_(False),
            VerificationEvidence.retained_until.is_not(None),
            VerificationEvidence.retained_until <= ref,
        )
    ).all()
    cleaned = 0
    for item in expired:
        delete_private_evidence_file(storage_key=item.storage_key, settings=settings)
        item.is_deleted = True
        item.deleted_at = ref
        cleaned += 1
    if cleaned:
        db.commit()
    return cleaned

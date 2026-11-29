"""Local static media storage abstraction and upload security validation."""

from __future__ import annotations

import re
import struct
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.exceptions import AppError

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PUBLIC_CATALOGUE_MEDIA_ROOT = BACKEND_ROOT / "storage" / "public" / "experiences"
PRIVATE_USER_MEDIA_ROOT = BACKEND_ROOT / "storage" / "private" / "user_journeys"

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MIN_IMAGE_DIMENSION = 100
MAX_IMAGE_DIMENSION = 4096

ALLOWED_MIME_BY_EXT = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
}

_SAFE_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SAFE_FILENAME_RE = re.compile(r"^[a-f0-9]{32}\.(?:png|jpg|webp)$")


@dataclass(frozen=True)
class StoredMediaAsset:
    """Metadata returned after validating and persisting a public catalogue image."""

    public_url: str
    content_type: str
    width: int
    height: int
    size_bytes: int
    storage_backend: str = "LOCAL_STATIC"


def _parse_png_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise AppError(message="Invalid PNG file.", code="invalid_image_file", status_code=422)
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def _parse_webp_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 30 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise AppError(message="Invalid WebP file.", code="invalid_image_file", status_code=422)
    chunk = data[12:16]
    if chunk == b"VP8 " and len(data) >= 30:
        w, h = struct.unpack("<HH", data[26:30])
        return w & 0x3FFF, h & 0x3FFF
    if chunk == b"VP8L" and len(data) >= 25:
        bits = struct.unpack("<I", data[21:25])[0]
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b"VP8X" and len(data) >= 30:
        w = int.from_bytes(data[24:27], "little") + 1
        h = int.from_bytes(data[27:30], "little") + 1
        return w, h
    raise AppError(message="Unsupported WebP variant.", code="invalid_image_file", status_code=422)


def _strip_jpeg_metadata_and_get_dimensions(data: bytes) -> tuple[bytes, int, int]:
    """Parse JPEG SOF dimensions and strip EXIF/APP1-APP15 metadata segments."""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise AppError(message="Invalid JPEG file.", code="invalid_image_file", status_code=422)

    out = bytearray(b"\xff\xd8")
    pos = 2
    width = 0
    height = 0
    sof_markers = {
        0xC0,
        0xC1,
        0xC2,
        0xC3,
        0xC5,
        0xC6,
        0xC7,
        0xC9,
        0xCA,
        0xCB,
        0xCD,
        0xCE,
        0xCF,
    }

    while pos < len(data):
        if data[pos] != 0xFF:
            raise AppError(
                message="Malformed JPEG stream.", code="invalid_image_file", status_code=422
            )
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            break
        marker = data[pos]
        pos += 1

        if marker == 0xD9:  # EOI
            out.extend(b"\xff\xd9")
            break
        if marker == 0xDA:  # SOS: copy entropy-coded scan to EOF
            out.extend(b"\xff\xda")
            out.extend(data[pos:])
            break
        if marker == 0x00 or (0xD0 <= marker <= 0xD7):
            out.extend(bytes([0xFF, marker]))
            continue
        if pos + 2 > len(data):
            raise AppError(
                message="Truncated JPEG segment.", code="invalid_image_file", status_code=422
            )
        seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
        if seg_len < 2 or pos + seg_len > len(data):
            raise AppError(
                message="Invalid JPEG segment length.", code="invalid_image_file", status_code=422
            )
        seg_payload = data[pos + 2 : pos + seg_len]
        if marker in sof_markers and len(seg_payload) >= 5:
            height, width = struct.unpack(">HH", seg_payload[1:5])

        # Strip EXIF/IPTC/XMP/Comment segments (APP1..APP15 and COM), keep JFIF APP0
        if (0xE1 <= marker <= 0xEF) or marker == 0xFE:
            pos += seg_len
            continue

        out.extend(bytes([0xFF, marker]))
        out.extend(data[pos : pos + seg_len])
        pos += seg_len

    if width <= 0 or height <= 0:
        raise AppError(
            message="Could not read JPEG dimensions.", code="invalid_image_file", status_code=422
        )
    return bytes(out), width, height


def validate_and_store_public_image(
    *,
    experience_slug: str,
    original_filename: str | None,
    raw_bytes: bytes,
    root_dir: Path = PUBLIC_CATALOGUE_MEDIA_ROOT,
) -> StoredMediaAsset:
    """Validate signature, dimensions, and size, strip metadata, and save safely."""
    if not _SAFE_SLUG_RE.match(experience_slug):
        raise AppError(
            message="Invalid experience slug for media path.",
            code="invalid_media_path",
            status_code=400,
        )
    if not raw_bytes or len(raw_bytes) > MAX_IMAGE_BYTES:
        raise AppError(
            message="Uploaded image must be between 1 byte and 5 MB.",
            code="invalid_image_size",
            status_code=422,
        )

    lower_name = (original_filename or "").strip().lower()
    if lower_name.endswith(".svg") or b"<svg" in raw_bytes[:512].lower():
        raise AppError(
            message="SVG uploads are not permitted; upload PNG, JPEG, or WebP.",
            code="unsupported_image_format",
            status_code=422,
        )

    if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
        clean_bytes = raw_bytes
        width, height = _parse_png_dimensions(raw_bytes)
    elif raw_bytes.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
        clean_bytes, width, height = _strip_jpeg_metadata_and_get_dimensions(raw_bytes)
    elif raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        ext = "webp"
        clean_bytes = raw_bytes
        width, height = _parse_webp_dimensions(raw_bytes)
    else:
        raise AppError(
            message="Unsupported or invalid image signature. Allowed: PNG, JPEG, WebP.",
            code="unsupported_image_format",
            status_code=422,
        )

    if not (
        MIN_IMAGE_DIMENSION <= width <= MAX_IMAGE_DIMENSION
        and MIN_IMAGE_DIMENSION <= height <= MAX_IMAGE_DIMENSION
    ):
        raise AppError(
            message=(
                f"Image dimensions must be between {MIN_IMAGE_DIMENSION}px "
                f"and {MAX_IMAGE_DIMENSION}px."
            ),
            code="invalid_image_dimensions",
            status_code=422,
        )

    safe_name = f"{uuid.uuid4().hex}.{ext}"
    target_dir = (root_dir / experience_slug).resolve()
    root_resolved = root_dir.resolve()
    if root_resolved not in target_dir.parents:
        raise AppError(message="Invalid target path.", code="invalid_media_path", status_code=400)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = (target_dir / safe_name).resolve()
    if target_dir not in target_file.parents:
        raise AppError(message="Invalid target file.", code="invalid_media_path", status_code=400)

    target_file.write_bytes(clean_bytes)
    return StoredMediaAsset(
        public_url=f"/media/experiences/{experience_slug}/{safe_name}",
        content_type=ALLOWED_MIME_BY_EXT[ext],
        width=width,
        height=height,
        size_bytes=len(clean_bytes),
    )


def resolve_public_media_file(
    experience_slug: str,
    filename: str,
    root_dir: Path = PUBLIC_CATALOGUE_MEDIA_ROOT,
) -> tuple[Path, str]:
    """Safely resolve a public catalogue media file without path traversal."""
    if not _SAFE_SLUG_RE.match(experience_slug) or not _SAFE_FILENAME_RE.match(filename):
        raise AppError(message="Media not found.", code="media_not_found", status_code=404)

    root_resolved = root_dir.resolve()
    candidate = (root_resolved / experience_slug / filename).resolve()
    if root_resolved not in candidate.parents or not candidate.is_file():
        raise AppError(message="Media not found.", code="media_not_found", status_code=404)

    ext = filename.rsplit(".", 1)[-1].lower()
    content_type = ALLOWED_MIME_BY_EXT.get(ext)
    if not content_type:
        raise AppError(message="Media not found.", code="media_not_found", status_code=404)
    return candidate, content_type

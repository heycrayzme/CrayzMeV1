"""Deterministic pure-Python SVG & PNG social card renderer (zero external calls/metadata)."""

from __future__ import annotations

import html
import struct
import zlib
from typing import Literal

CardFormat = Literal["square", "portrait", "story", "og"]

FORMAT_DIMENSIONS: dict[CardFormat, tuple[int, int]] = {
    "square": (1080, 1080),
    "portrait": (1080, 1350),
    "story": (1080, 1920),
    "og": (1200, 630),
}


def _wrap_lines(text: str, max_chars: int = 34, max_lines: int = 3) -> list[str]:
    words = text.strip().split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word[:max_chars]
            if len(lines) >= max_lines - 1:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    return lines or [""]


def render_share_card_svg(
    *,
    share_type: str,
    public_payload: dict[str, object],
    card_format: CardFormat = "square",
) -> str:
    """Render an XSS-safe, deterministic SVG card with CRAYZME wordmark + dot under Y."""
    w, h = FORMAT_DIMENSIONS[card_format]
    bg_hex = str(public_payload.get("bg_color") or "#153D2C")
    accent_hex = str(public_payload.get("accent_color") or "#C7EA46")

    title_raw = str(
        public_payload.get("personality_name")
        or public_payload.get("achievement_title")
        or public_payload.get("badge_title")
        or public_payload.get("title")
        or "CRAYZME"
    )
    subtitle_raw = str(
        public_payload.get("tagline")
        or public_payload.get("short_description")
        or public_payload.get("description")
        or public_payload.get("subtitle")
        or "Experiences beyond routine."
    )
    cta_raw = str(public_payload.get("cta_text") or "Discover your CRAYZ")
    display_name = public_payload.get("display_name")
    opt_line = f"Shared by {display_name}" if display_name else "Less scrolling. More living."

    title_lines = _wrap_lines(title_raw, max_chars=24, max_lines=2)
    sub_lines = _wrap_lines(subtitle_raw, max_chars=38, max_lines=3)

    title_y = int(h * 0.42)
    title_svg = "".join(
        f'<text x="80" y="{title_y + idx * 68}" fill="#FFFFFF" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="56" font-weight="800">'
        f"{html.escape(line)}</text>"
        for idx, line in enumerate(title_lines)
    )
    sub_y = title_y + len(title_lines) * 68 + 30
    sub_svg = "".join(
        f'<text x="80" y="{sub_y + idx * 42}" fill="#E6F2EB" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="30" font-weight="500">'
        f"{html.escape(line)}</text>"
        for idx, line in enumerate(sub_lines)
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<rect width="{w}" height="{h}" fill="{html.escape(bg_hex)}"/>'
        f'<circle cx="{w - 140}" cy="160" r="210" '
        f'fill="{html.escape(accent_hex)}" fill-opacity="0.14"/>'
        f'<circle cx="140" cy="{h - 120}" r="180" '
        f'fill="{html.escape(accent_hex)}" fill-opacity="0.10"/>'
        f'<text x="80" y="110" fill="{html.escape(accent_hex)}" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="36" font-weight="900" '
        f'letter-spacing="4">CRAYZME</text>'
        f'<circle cx="204" cy="126" r="5" fill="{html.escape(accent_hex)}"/>'
        f'<text x="80" y="{int(h * 0.30)}" fill="{html.escape(accent_hex)}" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700" '
        f'letter-spacing="2">{html.escape(share_type.replace("_", " "))}</text>'
        f"{title_svg}"
        f"{sub_svg}"
        f'<text x="80" y="{h - 130}" fill="#B7D7C5" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="600">'
        f"{html.escape(opt_line)}</text>"
        f'<rect x="80" y="{h - 105}" width="360" height="54" rx="27" '
        f'fill="{html.escape(accent_hex)}"/>'
        f'<text x="112" y="{h - 70}" fill="#153D2C" '
        f'font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="800">'
        f"{html.escape(cta_raw)}</text>"
        "</svg>"
    )


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    s = hex_color.lstrip("#")
    if len(s) != 6:
        return fallback
    try:
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return fallback


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    chunk = chunk_type + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)


def render_share_card_png(
    *,
    share_type: str,
    public_payload: dict[str, object],
    card_format: CardFormat = "square",
) -> bytes:
    """Render a deterministic, metadata-free PNG image at exact social dimensions."""
    w, h = FORMAT_DIMENSIONS[card_format]
    bg_rgb = _hex_to_rgb(str(public_payload.get("bg_color") or "#153D2C"), (21, 61, 44))
    accent_rgb = _hex_to_rgb(str(public_payload.get("accent_color") or "#C7EA46"), (199, 234, 70))

    # Build compact RGB scanlines (no EXIF, no tEXt, no user metadata)
    bg_pixel = bytes(bg_rgb)
    accent_pixel = bytes(accent_rgb)
    cream_pixel = bytes((248, 246, 240))

    top_band = max(12, int(h * 0.03))
    card_top = int(h * 0.14)
    card_bottom = int(h * 0.86)
    card_left = int(w * 0.08)
    card_right = int(w * 0.92)
    accent_bar_y1 = int(h * 0.42)
    accent_bar_y2 = int(h * 0.44)

    full_bg_row = b"\x00" + bg_pixel * w
    top_accent_row = b"\x00" + accent_pixel * w
    card_row = (
        b"\x00"
        + bg_pixel * card_left
        + cream_pixel * (card_right - card_left)
        + bg_pixel * (w - card_right)
    )
    bar_row = (
        b"\x00"
        + bg_pixel * card_left
        + cream_pixel * 60
        + accent_pixel * max(1, card_right - card_left - 120)
        + cream_pixel * 60
        + bg_pixel * (w - card_right)
    )

    rows = bytearray()
    for y in range(h):
        if y < top_band or y >= h - top_band:
            rows.extend(top_accent_row)
        elif accent_bar_y1 <= y < accent_bar_y2:
            rows.extend(bar_row)
        elif card_top <= y < card_bottom:
            rows.extend(card_row)
        else:
            rows.extend(full_bg_row)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=1)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )

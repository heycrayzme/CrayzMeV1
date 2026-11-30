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


_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00100", "00100", "01000", "10000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _draw_rect(
    buf: bytearray, w: int, h: int, x0: int, y0: int, rw: int, rh: int, color: tuple[int, int, int]
) -> None:
    x_start = max(0, x0)
    x_end = min(w, x0 + rw)
    if x_start >= x_end:
        return
    span = bytes(color) * (x_end - x_start)
    for y in range(max(0, y0), min(h, y0 + rh)):
        idx = (y * w + x_start) * 3
        buf[idx : idx + len(span)] = span


def _draw_circle(
    buf: bytearray, w: int, h: int, cx: int, cy: int, r: int, color: tuple[int, int, int]
) -> None:
    c_bytes = bytes(color)
    r2 = r * r
    for y in range(max(0, cy - r), min(h, cy + r + 1)):
        dy2 = (y - cy) * (y - cy)
        for x in range(max(0, cx - r), min(w, cx + r + 1)):
            if (x - cx) * (x - cx) + dy2 <= r2:
                idx = (y * w + x) * 3
                buf[idx : idx + 3] = c_bytes


def _draw_text(
    buf: bytearray,
    w: int,
    h: int,
    x: int,
    y: int,
    text: str,
    scale: int,
    color: tuple[int, int, int],
) -> None:
    cursor_x = x
    advance = 6 * scale
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for row_idx, row_bits in enumerate(glyph):
            for col_idx, bit in enumerate(row_bits):
                if bit == "1":
                    _draw_rect(
                        buf,
                        w,
                        h,
                        cursor_x + col_idx * scale,
                        y + row_idx * scale,
                        scale,
                        scale,
                        color,
                    )
        cursor_x += advance


def render_share_card_png(
    *,
    share_type: str,
    public_payload: dict[str, object],
    card_format: CardFormat = "square",
) -> bytes:
    """Render a deterministic, metadata-free PNG image with CRAYZME branding and dot under Y."""
    w, h = FORMAT_DIMENSIONS[card_format]
    bg_rgb = _hex_to_rgb(str(public_payload.get("bg_color") or "#153D2C"), (21, 61, 44))
    accent_rgb = _hex_to_rgb(str(public_payload.get("accent_color") or "#C7EA46"), (199, 234, 70))
    soft_bg = (
        min(255, bg_rgb[0] + 18),
        min(255, bg_rgb[1] + 28),
        min(255, bg_rgb[2] + 22),
    )
    white = (255, 255, 255)
    muted = (196, 224, 208)

    # Initialize full background RGB buffer (zero EXIF, zero tEXt, zero user metadata)
    buf = bytearray(bytes(bg_rgb) * (w * h))

    # Decorative geometric motif circles + inner card frame
    _draw_circle(buf, w, h, w - 130, 140, 140, soft_bg)
    _draw_circle(buf, w, h, 140, h - 120, 120, soft_bg)
    _draw_rect(buf, w, h, 0, 0, w, 14, accent_rgb)
    _draw_rect(buf, w, h, 0, h - 14, w, 14, accent_rgb)

    # CRAYZME wordmark + signature dot directly beneath the Y (char index 3)
    wm_x, wm_y, wm_scale = 80, 72, 7
    _draw_text(buf, w, h, wm_x, wm_y, "CRAYZME", wm_scale, accent_rgb)
    y_center_x = wm_x + 3 * (6 * wm_scale) + (2 * wm_scale) + (wm_scale // 2)
    y_dot_cy = wm_y + 7 * wm_scale + 16
    _draw_circle(buf, w, h, y_center_x, y_dot_cy, 7, accent_rgb)

    # Share type badge label
    badge_text = share_type.replace("_", " ")
    badge_y = int(h * 0.25)
    _draw_text(buf, w, h, 80, badge_y, badge_text, 4, accent_rgb)

    # Headline & subtitle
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
    title_lines = _wrap_lines(title_raw, max_chars=18, max_lines=2)
    sub_lines = _wrap_lines(subtitle_raw, max_chars=28, max_lines=3)

    ty = int(h * 0.36)
    for line in title_lines:
        _draw_text(buf, w, h, 80, ty, line, 7, white)
        ty += 66

    sy = ty + 24
    for line in sub_lines:
        _draw_text(buf, w, h, 80, sy, line, 4, muted)
        sy += 42

    # Optional display name / tagline + CTA pill
    display_name = public_payload.get("display_name")
    opt_line = f"Shared by {display_name}" if display_name else "Less scrolling. More living."
    _draw_text(buf, w, h, 80, h - 175, opt_line[:32], 3, muted)

    cta_raw = str(public_payload.get("cta_text") or "Discover your CRAYZ")[:24]
    _draw_rect(buf, w, h, 80, h - 125, 480, 62, accent_rgb)
    _draw_text(buf, w, h, 108, h - 106, cta_raw, 3, bg_rgb)

    row_stride = w * 3
    raw_rows = bytearray()
    for y in range(h):
        start = y * row_stride
        raw_rows.append(0)
        raw_rows.extend(buf[start : start + row_stride])

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=1)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )

"""Day 3 Final Closure tests: published experience media, upload security, and serving."""

import struct
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from app.auth.dependencies import get_auth_provider
from app.auth.schemas import VerifiedExternalIdentity
from app.core.database import bind_rls_context
from app.main import create_app
from app.models.catalogue import Experience, ExperienceMedia
from app.models.enums import UserRole
from app.models.users import User, UserIdentity
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from app.services.media_storage import PUBLIC_CATALOGUE_MEDIA_ROOT
from fastapi.testclient import TestClient

from tests.test_catalogue_admin_and_discovery import FakeAuthProvider


def _make_png_bytes(width: int = 160, height: int = 120) -> bytes:
    """Build a minimal valid RGBA PNG byte stream in memory."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw_scanlines = b"".join(b"\x00" + (b"\x1b\x43\x32\xff" * width) for _ in range(height))
    idat = zlib.compress(raw_scanlines)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def test_all_published_experiences_have_valid_cover_media_and_svg_xml(test_settings) -> None:
    app = create_app(test_settings)
    client = TestClient(app)
    svg_root = Path(r"D:\crayzme_v1\frontend\public")

    with client:
        session = app.state.session_factory()
        try:
            bind_rls_context(session, auth_bootstrap=True)
            seed_initial_catalogue(session)
            seed_pilot_bengaluru_catalogue(session)
            session.commit()

            published = (
                session.query(Experience).filter(Experience.publication_status == "PUBLISHED").all()
            )
            assert len(published) == 12
            for exp in published:
                primary = next((m for m in exp.media_items if m.is_primary), None)
                assert primary is not None, f"Missing cover media for {exp.slug}"
                assert primary.url.startswith("/images/experiences/") or primary.url.startswith(
                    "/media/experiences/"
                )
                assert primary.alt_text
                if primary.url.startswith("/images/experiences/"):
                    svg_file = svg_root / primary.url.lstrip("/")
                    assert svg_file.is_file(), f"Missing SVG file {svg_file}"
                    ET.parse(svg_file)  # noqa: S314 - repo-owned static SVG asset
        finally:
            session.close()

        rec = client.post(
            "/api/v1/discovery/recommendations",
            json={
                "intent": {"starting_city": "Bengaluru"},
                "session_preferences": {"preferred_categories": ["nature", "heritage", "food"]},
            },
        )
        assert rec.status_code == 200
        cards = rec.json()["recommendations"]
        assert 1 <= len(cards) <= 3
        for card in cards:
            assert card["primary_media"] is not None
            assert card["primary_media"]["url"].startswith("/images/experiences/")
            detail = client.get(f"/api/v1/experiences/{card['slug']}")
            assert detail.status_code == 200
            assert len(detail.json()["media_items"]) >= 1


def test_admin_media_upload_security_and_public_serving(test_settings) -> None:
    fake_auth = FakeAuthProvider(
        {
            "admin-tok": VerifiedExternalIdentity(
                provider="firebase",
                provider_project_id="crayzme-test",
                external_subject="uid-media-admin",
                email="media.admin@example.com",
                email_verified=True,
                display_name="Media Admin",
            ),
            "user-tok": VerifiedExternalIdentity(
                provider="firebase",
                provider_project_id="crayzme-test",
                external_subject="uid-media-std",
                email="media.std@example.com",
                email_verified=True,
                display_name="Media User",
            ),
        }
    )

    app = create_app(test_settings)
    app.dependency_overrides[get_auth_provider] = lambda: fake_auth
    client = TestClient(app)

    uploaded_rel_path: Path | None = None
    with client:
        session = app.state.session_factory()
        try:
            bind_rls_context(session, auth_bootstrap=True)
            seed_initial_catalogue(session)
            seed_pilot_bengaluru_catalogue(session)
            admin = User(
                display_name="Media Admin",
                email="media.admin@example.com",
                home_city="Bengaluru",
                role=UserRole.ADMIN.value,
                adult_eligibility_confirmed=True,
            )
            std_user = User(
                display_name="Media User",
                email="media.std@example.com",
                home_city="Bengaluru",
                adult_eligibility_confirmed=True,
            )
            session.add_all([admin, std_user])
            session.flush()
            session.add_all(
                [
                    UserIdentity(
                        user_id=admin.id,
                        provider="firebase",
                        provider_project_id="crayzme-test",
                        external_subject="uid-media-admin",
                    ),
                    UserIdentity(
                        user_id=std_user.id,
                        provider="firebase",
                        provider_project_id="crayzme-test",
                        external_subject="uid-media-std",
                    ),
                ]
            )
            exp = (
                session.query(Experience)
                .filter(Experience.publication_status == "PUBLISHED")
                .first()
            )
            assert exp is not None
            exp_id = str(exp.id)
            exp_slug = exp.slug
            session.commit()
        finally:
            session.close()

        png_bytes = _make_png_bytes()

        forbidden = client.post(
            f"/api/v1/admin/experiences/{exp_id}/media",
            headers={"Authorization": "Bearer user-tok"},
            files={"file": ("photo.png", png_bytes, "image/png")},
            data={"alt_text": "Unauthorized upload"},
        )
        assert forbidden.status_code == 403

        svg_bad = client.post(
            f"/api/v1/admin/experiences/{exp_id}/media",
            headers={"Authorization": "Bearer admin-tok"},
            files={"file": ("evil.svg", b"<svg onload=alert(1)></svg>", "image/svg+xml")},
            data={"alt_text": "Bad SVG upload"},
        )
        assert svg_bad.status_code == 422

        exe_bad = client.post(
            f"/api/v1/admin/experiences/{exp_id}/media",
            headers={"Authorization": "Bearer admin-tok"},
            files={"file": ("fake.png", b"MZ\x90\x00not-an-image", "image/png")},
            data={"alt_text": "Executable spoofed as PNG"},
        )
        assert exe_bad.status_code == 422

        ok = client.post(
            f"/api/v1/admin/experiences/{exp_id}/media",
            headers={"Authorization": "Bearer admin-tok"},
            files={"file": ("..\\..\\cubbon.png", png_bytes, "image/png")},
            data={
                "alt_text": "Cubbon Park bamboo grove trail",
                "creator_name": "CRAYZME Field Team",
                "license_name": "Owned by CRAYZME",
                "is_primary": "true",
            },
        )
        assert ok.status_code == 201
        media_items = ok.json()["media_items"]
        uploaded = next(m for m in media_items if m["alt_text"] == "Cubbon Park bamboo grove trail")
        assert uploaded["url"].startswith(f"/media/experiences/{exp_slug}/")
        assert "\\" not in uploaded["url"]
        assert uploaded["width"] == 160
        assert uploaded["height"] == 120
        assert uploaded["is_primary"] is True

        filename = uploaded["url"].rsplit("/", 1)[-1]
        uploaded_rel_path = PUBLIC_CATALOGUE_MEDIA_ROOT / exp_slug / filename

        served = client.get(uploaded["url"])
        assert served.status_code == 200
        assert served.headers["content-type"].startswith("image/png")
        assert "max-age=86400" in served.headers["cache-control"]
        assert served.headers["x-content-type-options"] == "nosniff"

        traversal = client.get("/media/experiences/cubbon-park/../../etc/passwd")
        assert traversal.status_code == 404

        original_cover = next(m for m in media_items if m["media_type"] == "ILLUSTRATION")
        patched = client.patch(
            f"/api/v1/admin/experiences/{exp_id}/media/{original_cover['id']}",
            headers={"Authorization": "Bearer admin-tok"},
            json={"is_primary": True, "alt_text": original_cover["alt_text"]},
        )
        assert patched.status_code == 200

        archived = client.patch(
            f"/api/v1/admin/experiences/{exp_id}/media/{uploaded['id']}",
            headers={"Authorization": "Bearer admin-tok"},
            json={"publication_status": "ARCHIVED", "is_primary": False},
        )
        assert archived.status_code == 200

        session = app.state.session_factory()
        try:
            row = session.get(ExperienceMedia, uploaded["id"])
            if row is not None:
                session.delete(row)
                session.commit()
        finally:
            session.close()
        if uploaded_rel_path and uploaded_rel_path.exists():
            uploaded_rel_path.unlink()


def test_media_storage_jpeg_exif_stripping_webp_and_validation(tmp_path: Path) -> None:
    import pytest
    from app.core.exceptions import AppError
    from app.services.media_storage import (
        MAX_IMAGE_BYTES,
        resolve_public_media_file,
        validate_and_store_public_image,
    )

    # Minimal JPEG with APP1 (EXIF GPS) + SOF0 (320x240) + SOS + EOI
    app1_exif = b"\xff\xe1" + struct.pack(">H", 12) + b"Exif\x00\x00GPS!"
    sof0 = (
        b"\xff\xc0"
        + struct.pack(">H", 11)
        + b"\x08"
        + struct.pack(">HH", 240, 320)
        + b"\x01\x01\x11\x00"
    )
    jpeg_bytes = b"\xff\xd8" + app1_exif + sof0 + b"\xff\xda\x00\x04\x00\x00\xff\xd9"
    stored_jpg = validate_and_store_public_image(
        experience_slug="cubbon-park",
        original_filename="cubbon.jpg",
        raw_bytes=jpeg_bytes,
        root_dir=tmp_path,
    )
    assert stored_jpg.content_type == "image/jpeg"
    assert (stored_jpg.width, stored_jpg.height) == (320, 240)
    saved_jpg = (tmp_path / "cubbon-park" / stored_jpg.public_url.rsplit("/", 1)[-1]).read_bytes()
    assert b"GPS!" not in saved_jpg  # EXIF stripped

    # Minimal WebP VP8X (400x300)
    vp8x = (
        b"RIFF"
        + struct.pack("<I", 22)
        + b"WEBP"
        + b"VP8X"
        + struct.pack("<I", 10)
        + b"\x00\x00\x00\x00"
        + (399).to_bytes(3, "little")
        + (299).to_bytes(3, "little")
    )
    stored_webp = validate_and_store_public_image(
        experience_slug="cubbon-park",
        original_filename="cubbon.webp",
        raw_bytes=vp8x,
        root_dir=tmp_path,
    )
    assert stored_webp.content_type == "image/webp"
    assert (stored_webp.width, stored_webp.height) == (400, 300)

    # Reject invalid slug, oversized payload, and too-small dimensions
    with pytest.raises(AppError):
        validate_and_store_public_image(
            experience_slug="../bad",
            original_filename="a.png",
            raw_bytes=_make_png_bytes(),
            root_dir=tmp_path,
        )
    with pytest.raises(AppError):
        validate_and_store_public_image(
            experience_slug="cubbon-park",
            original_filename="big.png",
            raw_bytes=b"x" * (MAX_IMAGE_BYTES + 1),
            root_dir=tmp_path,
        )
    with pytest.raises(AppError):
        validate_and_store_public_image(
            experience_slug="cubbon-park",
            original_filename="tiny.png",
            raw_bytes=_make_png_bytes(width=40, height=40),
            root_dir=tmp_path,
        )
    with pytest.raises(AppError):
        resolve_public_media_file("cubbon-park", "nonexistent.png", root_dir=tmp_path)

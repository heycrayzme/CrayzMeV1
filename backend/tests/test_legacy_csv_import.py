"""Tests for legacy CSV experience catalogue validation, normalization, and idempotent import."""

from __future__ import annotations

import zipfile
from datetime import date
from pathlib import Path

from app.catalogue_import.importer import (
    EXPECTED_CSV_HEADERS,
    apply_import,
    generate_reports,
    normalize_and_reconcile,
    parse_and_validate_csv,
)
from app.models.catalogue import Experience, ExperienceSource, Provider
from app.models.enums import PublicationStatus, VerificationStatus
from app.seeds.pilot_bengaluru import seed_pilot_bengaluru_catalogue
from app.seeds.seed_data import seed_initial_catalogue
from sqlalchemy import func, select
from sqlalchemy.orm import Session

CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "imports" / "experiences_202611301651.csv"


def test_csv_validation_headers_multiline_json_and_124_ids():
    val = parse_and_validate_csv(CSV_PATH)
    assert tuple(val.headers) == EXPECTED_CSV_HEADERS
    assert val.row_count == 124
    assert val.validation_errors == []
    assert len(val.sha256) == 64
    assert val.duplicate_titles == {"Pottery Workshop": 2}
    ids = {int(r["id"]) for r in val.rows}
    assert ids == set(range(1, 125))


def test_dry_run_performs_zero_writes_and_generates_xlsx_and_reports(
    db_session: Session, tmp_path: Path
):
    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    before_count = db_session.scalar(select(func.count(Experience.id)))
    val = parse_and_validate_csv(CSV_PATH)
    plan = normalize_and_reconcile(val, db_session, reference_date=date(2026, 11, 30))

    assert len(plan.records) == 124
    # No DB writes during normalize_and_reconcile
    assert db_session.scalar(select(func.count(Experience.id))) == before_count

    # Inactive records preserved as ARCHIVED/non-public
    inactive_recs = {r.legacy_id: r for r in plan.records if not r.legacy_active}
    assert set(inactive_recs.keys()) == {2, 3, 19}
    assert all(
        r.publication_status == PublicationStatus.ARCHIVED.value for r in inactive_recs.values()
    )

    # Expired one-time events classified EXPIRED
    expired_recs = [r for r in plan.records if r.schedule_classification == "EXPIRED"]
    assert len(expired_recs) == 16
    assert all(r.publication_status == PublicationStatus.EXPIRED.value for r in expired_recs)

    # Conflicting verification flags preserved without auto-verifying
    legacy_ver_recs = [r for r in plan.records if r.legacy_verified]
    assert len(legacy_ver_recs) == 6
    assert any(r.contradictions for r in legacy_ver_recs)
    assert all(
        r.verification_status != VerificationStatus.VERIFIED.value
        for r in legacy_ver_recs
        if r.matched_experience_id is None
    )

    # High-risk safety review flagged for treks/caves/water/microlight
    assert sum(1 for r in plan.records if r.safety_review_required) >= 15

    # Reports and 13-sheet XLSX workbook generated cleanly
    outputs = generate_reports(plan, tmp_path)
    assert outputs["xlsx"].exists()
    with zipfile.ZipFile(outputs["xlsx"], "r") as zf:
        names = zf.namelist()
        assert "xl/worksheets/sheet13.xml" in names


def test_controlled_apply_is_idempotent_and_preserves_existing_verified_records(
    db_session: Session,
):
    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    existing_verified_ids = {
        e.id: (e.publication_status, e.verification_status)
        for e in db_session.scalars(
            select(Experience).where(
                Experience.verification_status == VerificationStatus.VERIFIED.value
            )
        ).all()
    }
    assert len(existing_verified_ids) == 12

    val = parse_and_validate_csv(CSV_PATH)
    plan = normalize_and_reconcile(val, db_session, reference_date=date(2026, 11, 30))
    first = apply_import(plan, db_session)
    assert first["inserted"] > 0
    assert first["skipped_idempotent"] == 0

    # Existing verified V1 records were NOT downgraded
    for eid, (pub_s, ver_s) in existing_verified_ids.items():
        row = db_session.scalar(select(Experience).where(Experience.id == eid))
        assert row is not None
        assert row.publication_status == pub_s
        assert row.verification_status == ver_s

    # Re-running apply on the same CSV is 100% idempotent
    count_after_first = db_session.scalar(select(func.count(Experience.id)))
    prov_after_first = db_session.scalar(select(func.count(Provider.id)))
    src_after_first = db_session.scalar(select(func.count(ExperienceSource.id)))

    plan2 = normalize_and_reconcile(val, db_session, reference_date=date(2026, 11, 30))
    second = apply_import(plan2, db_session)
    assert second["inserted"] == 0
    assert second["enriched"] == 0
    assert second["skipped_idempotent"] == 124
    assert db_session.scalar(select(func.count(Experience.id))) == count_after_first
    assert db_session.scalar(select(func.count(Provider.id))) == prov_after_first
    assert db_session.scalar(select(func.count(ExperienceSource.id))) == src_after_first


def test_post_import_discovery_and_constraints_with_ai_disabled(test_settings, db_session: Session):
    from app.main import create_app
    from fastapi.testclient import TestClient

    seed_initial_catalogue(db_session)
    seed_pilot_bengaluru_catalogue(db_session)
    db_session.commit()

    val = parse_and_validate_csv(CSV_PATH)
    plan = normalize_and_reconcile(val, db_session, reference_date=date(2026, 11, 30))
    apply_import(plan, db_session)

    published_slugs = {
        e.slug
        for e in db_session.scalars(
            select(Experience).where(
                Experience.publication_status == PublicationStatus.PUBLISHED.value
            )
        ).all()
    }
    assert len(published_slugs) == 12

    app = create_app(settings_override=test_settings)
    with TestClient(app) as client:
        for prompt in (
            "Something adventurous",
            "Something creative",
            "Pottery workshop",
            "Nature experience",
            "Photography walk",
            "Heritage experience",
            "Family outing",
            "Couples activity",
            "Solo activity",
            "Live music",
            "Science experience",
            "Something unusual",
            "Birdwatching",
            "Food experience",
            "Something under 500",
            "Something within two hours",
            "Something near Whitefield",
            "Weekend experience",
        ):
            res = client.post(
                "/api/v1/discovery/ask",
                json={"message": prompt, "session_key": f"csv-reg-{hash(prompt)}"},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["used_llm"] is False
            recs = body.get("recommendations", [])
            assert len(recs) <= 3
            for r in recs:
                # Never recommend unpublished, expired, inactive, or unverified imported records
                assert r["slug"] in published_slugs

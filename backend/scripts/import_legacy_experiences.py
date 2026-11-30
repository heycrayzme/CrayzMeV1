"""CLI utility to validate, dry-run, and import legacy CSV experiences into CRAYZME V1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.catalogue_import.importer import (  # noqa: E402
    apply_import,
    generate_reports,
    normalize_and_reconcile,
    parse_and_validate_csv,
)
from app.core.config import get_settings  # noqa: E402
from app.core.database import build_engine, build_session_factory  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Legacy CSV experience catalogue importer")
    parser.add_argument(
        "--file",
        default="data/imports/experiences_202611301651.csv",
        help="Path to the legacy CSV export file",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--validate", action="store_true", help="Validate CSV structure & types only")
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate reconciliation & dry-run reports without DB writes (default)",
    )
    mode.add_argument("--apply", action="store_true", help="Apply controlled transactional import")
    parser.add_argument(
        "--report-dir",
        default="docs/catalogue_import",
        help="Directory for generated markdown & Excel reports",
    )
    args = parser.parse_args(argv)

    csv_path = Path(args.file)
    if not csv_path.is_absolute():
        csv_path = BACKEND_ROOT / csv_path
    report_dir = Path(args.report_dir)
    if not report_dir.is_absolute():
        report_dir = BACKEND_ROOT / report_dir

    validation = parse_and_validate_csv(csv_path)
    print(f"CSV SHA-256: {validation.sha256}")
    print(
        f"Rows parsed: {validation.row_count}, "
        f"Validation errors: {len(validation.validation_errors)}"
    )
    if validation.validation_errors:
        for err in validation.validation_errors[:20]:
            print(f"  ERROR: {err}")
        return 1
    if args.validate:
        return 0

    settings = get_settings()
    engine = build_engine(settings)
    factory = build_session_factory(engine)
    try:
        with factory() as db:
            plan = normalize_and_reconcile(validation, db)
            outputs = generate_reports(plan, report_dir)
            print(f"Dry-run reports generated in: {report_dir}")
            for key, path in outputs.items():
                print(f"  {key}: {path.name}")
            if args.apply:
                result = apply_import(plan, db)
                print(f"Applied import: {result}")
            else:
                print("Dry-run mode: zero database writes performed.")
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

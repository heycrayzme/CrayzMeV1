"""Idempotent development-only bulk catalogue review, approval, and publication script."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import Experience, ExperienceCategory
from app.models.enums import PublicationStatus, RiskLevel, VerificationStatus
from app.models.governance import AuditEvent
from sqlalchemy import select
from sqlalchemy.orm import selectinload

MANIFEST_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "catalogue_import"
    / "dev_approval_rollback_manifest.json"
)


def _derive_search_metadata(exp: Experience) -> tuple[list[str], str | None, list[str]]:
    """Derive non-destructive search aliases, attraction_type, and themes from existing fields."""
    title_l = (exp.title or "").lower()
    tags_l = {t.lower() for t in (exp.interest_tags or [])}
    cats_l = {lk.category.slug for lk in exp.category_links if lk.category.is_active}

    aliases = list(dict.fromkeys(exp.search_aliases or []))
    if "nandi hills" in title_l and "Nandi Betta" not in aliases:
        aliases.extend(["Nandi Betta", "Nandhi Hills"])
    if "nandeswara" in title_l and "Bhoga Nandeeshwara Temple" not in aliases:
        aliases.append("Bhoga Nandeeshwara Temple")
    if "nandeeshwara" in title_l and "Bhoga Nandeswara" not in aliases:
        aliases.extend(["Bhoga Nandeswara", "Nandishwara Temple"])
    if "savandurga" in title_l and "Savanadurga" not in aliases:
        aliases.append("Savanadurga")
    if "savanadurga" in title_l and "Savandurga" not in aliases:
        aliases.append("Savandurga")
    if "shivagange" in title_l and "Sivagange" not in aliases:
        aliases.append("Sivagange")
    if "hesarghatta" in title_l and "Hesaraghatta" not in aliases:
        aliases.append("Hesaraghatta")

    attr_type = exp.attraction_type
    if not attr_type:
        if "temple" in title_l or "temple" in tags_l:
            attr_type = "temple"
        elif "palace" in title_l:
            attr_type = "palace"
        elif "fort" in title_l:
            attr_type = "fort"
        elif "lake" in title_l or "kere" in title_l or "dam" in title_l or "reservoir" in title_l:
            attr_type = "lake"
        elif "falls" in title_l or "waterfall" in title_l:
            attr_type = "waterfall"
        elif "trek" in title_l or "betta" in title_l or "hill" in title_l:
            attr_type = "hill"
        elif "museum" in title_l or "planetarium" in title_l:
            attr_type = "museum"
        elif "tufting" in title_l or "pottery" in title_l:
            attr_type = "workshop"

    themes = list(dict.fromkeys(exp.themes or []))
    if "nature" in cats_l and "nature" not in themes:
        themes.append("nature")
    if "adventure" in cats_l and "adventure" not in themes:
        themes.append("adventure")
    if "heritage" in cats_l and "history" not in themes:
        themes.append("history")
    if attr_type in {"lake", "waterfall"} and "water" not in themes:
        themes.append("water")
    if attr_type == "temple" and "spirituality" not in themes:
        themes.append("spirituality")
    if attr_type == "hill" and "mountains" not in themes:
        themes.append("mountains")

    return aliases, attr_type, themes


def run_bulk_dev_approval(*, apply: bool) -> int:
    s = get_settings()
    parsed = urlparse(s.database_url)
    db_name = parsed.path.lstrip("/")
    print(f"Environment: app_env={s.app_env}, host={parsed.hostname}:{parsed.port}, db={db_name}")
    print(f"ALLOW_DEV_CATALOGUE_APPROVAL={s.allow_dev_catalogue_approval}")

    if s.app_env.lower() == "production" or not s.allow_dev_catalogue_approval:
        print(
            "ABORT: Bulk dev approval is only allowed in non-production "
            "with ALLOW_DEV_CATALOGUE_APPROVAL=true."
        )
        return 2
    if not (db_name.endswith("_dev") or db_name.endswith("_test")):
        print(f"ABORT: Refusing to run on non-dev/test database '{db_name}'.")
        return 2

    engine = build_engine(s)
    session_factory = build_session_factory(engine)
    now = datetime.now(UTC)
    reason = (
        "DEV_BULK_APPROVAL: Authorized development search testing "
        "(independent verification pending)"
    )

    with session_factory() as db:
        bind_rls_context(db, auth_bootstrap=True)
        exps = list(
            db.scalars(
                select(Experience)
                .options(
                    selectinload(Experience.category_links).selectinload(
                        ExperienceCategory.category
                    )
                )
                .order_by(Experience.slug)
            ).all()
        )

        before_pub = Counter(e.publication_status for e in exps)
        before_ver = Counter(e.verification_status for e in exps)
        print(f"Before -> total={len(exps)}, pub={dict(before_pub)}, ver={dict(before_ver)}")

        manifest: list[dict[str, object]] = []
        skipped: dict[str, int] = Counter()
        to_approve: list[Experience] = []

        for exp in exps:
            if (
                exp.publication_status == PublicationStatus.PUBLISHED.value
                and exp.verification_status == VerificationStatus.VERIFIED.value
            ):
                skipped["already_verified_published"] += 1
                continue
            if exp.publication_status == PublicationStatus.PUBLISHED.value and exp.is_dev_approved:
                skipped["already_dev_approved"] += 1
                continue
            if exp.publication_status in {
                PublicationStatus.EXPIRED.value,
                PublicationStatus.ARCHIVED.value,
            }:
                skipped[f"excluded_{exp.publication_status.lower()}"] += 1
                continue
            if exp.is_suspended:
                skipped["excluded_suspended"] += 1
                continue
            if exp.risk_level == RiskLevel.RESTRICTED.value:
                skipped["excluded_restricted"] += 1
                continue
            if not exp.title or not exp.short_description:
                skipped["excluded_invalid_metadata"] += 1
                continue

            to_approve.append(exp)
            manifest.append(
                {
                    "id": str(exp.id),
                    "slug": exp.slug,
                    "title": exp.title,
                    "prev_publication_status": exp.publication_status,
                    "prev_verification_status": exp.verification_status,
                    "prev_is_dev_approved": exp.is_dev_approved,
                    "prev_dev_approved_at": (
                        exp.dev_approved_at.isoformat() if exp.dev_approved_at else None
                    ),
                    "prev_dev_approval_reason": exp.dev_approval_reason,
                    "prev_publication_decision_reason": exp.publication_decision_reason,
                    "prev_estimated_duration_minutes": exp.estimated_duration_minutes,
                    "prev_search_aliases": exp.search_aliases,
                    "prev_attraction_type": exp.attraction_type,
                    "prev_themes": exp.themes,
                }
            )

        print(f"Candidates to dev-approve & publish: {len(to_approve)}")
        print(f"Skipped breakdown: {dict(skipped)}")

        if not apply:
            print("DRY-RUN COMPLETE. Re-run with --apply to commit changes.")
            return 0

        MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        if to_approve or not MANIFEST_PATH.exists():
            MANIFEST_PATH.write_text(
                json.dumps(
                    {
                        "generated_at": now.isoformat(),
                        "database": db_name,
                        "count": len(manifest),
                        "records": manifest,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

        for exp in to_approve:
            aliases, attr_type, themes = _derive_search_metadata(exp)
            if not exp.estimated_duration_minutes or exp.estimated_duration_minutes <= 0:
                exp.estimated_duration_minutes = 90
            exp.is_dev_approved = True
            exp.dev_approved_at = now
            exp.dev_approval_reason = reason
            exp.publication_status = PublicationStatus.PUBLISHED.value
            exp.publication_decision_reason = reason
            exp.search_aliases = aliases
            exp.attraction_type = attr_type
            exp.themes = themes
            # Force trigger sync
            exp.search_document_text = exp.search_document_text or ""

        db.add(
            AuditEvent(
                actor_user_id=None,
                actor_type="SYSTEM",
                event_type="DEV_CATALOGUE_BULK_APPROVAL",
                target_entity="experiences",
                target_id=db_name,
                correlation_id="dev-bulk-approval",
                metadata_json={
                    "approved_count": len(to_approve),
                    "skipped": dict(skipped),
                    "manifest_path": str(MANIFEST_PATH),
                },
            )
        )
        db.commit()

        after_pub = Counter(e.publication_status for e in exps)
        after_ver = Counter(e.verification_status for e in exps)
        dev_approved_count = sum(1 for e in exps if e.is_dev_approved)
        print(
            f"After  -> total={len(exps)}, pub={dict(after_pub)}, "
            f"ver={dict(after_ver)}, dev_approved={dev_approved_count}"
        )
        print(f"Rollback manifest saved: {MANIFEST_PATH}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bulk approve imported experiences in development DB only."
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without committing")
    parser.add_argument("--apply", action="store_true", help="Apply dev approval & publication")
    args = parser.parse_args()
    return run_bulk_dev_approval(apply=bool(args.apply and not args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())

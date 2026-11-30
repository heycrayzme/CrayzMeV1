"""CSV validation, JSON metadata enrichment, normalization, reconciliation, and import."""

from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalogue_import.xlsx_writer import write_xlsx_workbook
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceMedia,
    ExperienceSource,
    Provider,
)
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceType,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    SourceType,
    VerificationStatus,
)

MAPPING_VERSION = "csv-import-v1.0.0"

EXPECTED_CSV_HEADERS: tuple[str, ...] = (
    "id",
    "title",
    "description",
    "category",
    "subcategory",
    "location_name",
    "address",
    "price_min",
    "price_max",
    "currency",
    "duration_minutes",
    "travel_time_minutes",
    "intensity",
    "indoor",
    "outdoor",
    "solo_friendly",
    "couple_friendly",
    "family_friendly",
    "group_friendly",
    "source",
    "source_url",
    "contact_url",
    "booking_url",
    "verification_date",
    "verified",
    "active",
    "metadata",
    "created_at",
    "updated_at",
    "city",
    "location",
    "available_days",
    "start_time",
    "end_time",
    "verified_at",
    "confidence",
    "comments",
    "place_id",
    "gateway_id",
    "experience_type",
    "duration_min",
    "duration_max",
    "best_time",
    "seasonality",
    "travel_time_from_gateway",
    "travel_mode",
    "booking_required",
    "provider_required",
    "verification_status",
    "availability_type",
    "experience_type_id",
)

_HIGH_RISK_PATTERNS = re.compile(
    r"\b(trek|cave|waterfall|reservoir|dam|river|kayak|coracle|microlight|"
    r"climbing|wildlife|forest|quarry|gorge|cliff)\b",
    re.IGNORECASE,
)

_HOSTED_PATTERNS = re.compile(
    r"\b(pottery|tufting|workshop|concert|festival|standup|tour|joy ride|"
    r"microlight|kayaking lesson|kayaking session|museum|planetarium|class|guided)\b",
    re.IGNORECASE,
)

_DATE_PATTERN = re.compile(
    r"\b(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(20\d{2})\b",
    re.IGNORECASE,
)
_MONTH_MAP = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:140] or "experience"


def _norm_title(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", value.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_bool(raw: str | None, field_name: str, row_id: int) -> bool | None:
    if raw is None:
        return None
    s = raw.strip().lower()
    if s in ("", "null", "none"):
        return None
    if s in ("true", "t", "1", "yes"):
        return True
    if s in ("false", "f", "0", "no"):
        return False
    raise ValueError(f"Row {row_id}: invalid boolean '{raw}' for '{field_name}'")


def _parse_int(raw: str | None, field_name: str, row_id: int) -> int | None:
    if raw is None:
        return None
    s = raw.strip()
    if s == "" or s.lower() == "null":
        return None
    try:
        return int(float(s))
    except ValueError as exc:
        raise ValueError(f"Row {row_id}: invalid integer '{raw}' for '{field_name}'") from exc


def _parse_num(raw: str | None, field_name: str, row_id: int) -> float | None:
    if raw is None:
        return None
    s = raw.strip()
    if s == "" or s.lower() == "null":
        return None
    try:
        return float(s)
    except ValueError as exc:
        raise ValueError(f"Row {row_id}: invalid numeric '{raw}' for '{field_name}'") from exc


def _parse_dt(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    s = raw.strip()
    if not s or s.lower() == "null":
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _extract_dates_from_text(text: str) -> list[date]:
    found: list[date] = []
    for day_s, mon_s, yr_s in _DATE_PATTERN.findall(text or ""):
        mon = _MONTH_MAP.get(mon_s[:3].lower())
        if mon:
            with contextlib.suppress(ValueError):
                found.append(date(int(yr_s), mon, int(day_s)))
    return found


@dataclass(slots=True)
class CsvValidationResult:
    csv_path: Path
    sha256: str
    headers: list[str]
    row_count: int
    rows: list[dict[str, str]]
    duplicate_titles: dict[str, int]
    validation_errors: list[str]


def parse_and_validate_csv(csv_path: Path) -> CsvValidationResult:
    """Strictly parse and validate the legacy CSV export using csv.DictReader."""
    raw_bytes = csv_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = list(reader.fieldnames or [])
        rows = list(reader)

    errors: list[str] = []
    if tuple(headers) != EXPECTED_CSV_HEADERS:
        errors.append(
            f"Header mismatch: expected {len(EXPECTED_CSV_HEADERS)} exact columns, "
            f"got {len(headers)}"
        )

    seen_ids: set[int] = set()
    title_counts: dict[str, int] = {}
    for idx, row in enumerate(rows, start=1):
        if len(row) != len(EXPECTED_CSV_HEADERS) or None in row:
            errors.append(f"Row {idx}: column count mismatch ({len(row)})")
            continue
        try:
            lid = _parse_int(row["id"], "id", idx)
            if lid is None or lid <= 0:
                errors.append(f"Row {idx}: missing/non-positive integer id")
            elif lid in seen_ids:
                errors.append(f"Row {idx}: duplicate legacy id {lid}")
            else:
                seen_ids.add(lid)
            _parse_bool(row["verified"], "verified", idx)
            _parse_bool(row["active"], "active", idx)
            _parse_bool(row["booking_required"], "booking_required", idx)
            _parse_bool(row["provider_required"], "provider_required", idx)
            _parse_num(row["price_min"], "price_min", idx)
            _parse_num(row["price_max"], "price_max", idx)
            _parse_int(row["duration_minutes"], "duration_minutes", idx)
            _parse_int(row["duration_min"], "duration_min", idx)
            _parse_int(row["duration_max"], "duration_max", idx)
            meta_raw = (row["metadata"] or "").strip()
            if meta_raw and meta_raw.lower() != "null":
                parsed_meta = json.loads(meta_raw)
                if not isinstance(parsed_meta, dict):
                    errors.append(f"Row {idx}: metadata JSON must be an object")
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append(str(exc))

        title = (row.get("title") or "").strip()
        if not title:
            errors.append(f"Row {idx}: blank title")
        title_counts[title] = title_counts.get(title, 0) + 1

    dup_titles = {t: c for t, c in title_counts.items() if c > 1}
    return CsvValidationResult(
        csv_path=csv_path,
        sha256=sha256,
        headers=headers,
        row_count=len(rows),
        rows=rows,
        duplicate_titles=dup_titles,
        validation_errors=errors,
    )


def _map_categories(row: dict[str, str], meta: dict[str, Any]) -> tuple[str, list[str], str]:
    """Map legacy category/subcategory/activity into the 13 active V1 category slugs."""
    title = row.get("title", "")
    desc = row.get("description", "")
    exp_type = row.get("experience_type", "")
    subcat = row.get("subcategory", "")
    leg_cat = (row.get("category") or "").strip().upper()
    blob = f"{title} {desc} {exp_type} {subcat} {meta.get('source_type_label', '')}".lower()

    secondary: list[str] = []
    if any(k in blob for k in ("pottery", "tufting", "watercolour", "toy-making", "craft", "art")):
        primary = "creative-experiences"
        rationale = "Craft/pottery/art activity matched creative-experiences"
    elif any(k in blob for k in ("bird", "wildlife", "vulture", "safari", "butterfly")):
        primary = "wildlife"
        rationale = "Birding/wildlife observation matched wildlife"
    elif any(k in blob for k in ("photo", "photography")):
        primary = "photography"
        rationale = "Dedicated photography walk/subject matched photography"
    elif any(
        k in blob for k in ("concert", "music", "utsa", "tour 2026", "beats", "live performance")
    ):
        primary = "music-entertainment"
        rationale = "Live concert/music performance matched music-entertainment"
    elif any(k in blob for k in ("science", "planetarium", "museum", "indieweb", "talk")):
        primary = "science-learning"
        rationale = "Science/museum/educational talk matched science-learning"
    elif any(k in blob for k in ("food", "coffee", "vineyard", "masala", "dining")):
        primary = "food"
        rationale = "Food/culinary/vineyard activity matched food"
    elif any(k in blob for k in ("meditation", "wellness", "yoga", "restorative")):
        primary = "wellness"
        rationale = "Wellness/restorative activity matched wellness"
    elif any(
        k in blob
        for k in (
            "trek",
            "kayak",
            "microlight",
            "climbing",
            "cave",
            "hill climb",
            "coracle",
            "motorsport",
            "football",
            "fc vs",
        )
    ):
        primary = "adventure"
        rationale = "Trek/climb/water/aerial/active sport matched adventure"
    elif any(k in blob for k in ("temple", "fort", "palace", "heritage", "monument", "kalyani")):
        primary = "heritage"
        rationale = "Temple/fort/palace/heritage site matched heritage"
    elif any(k in blob for k in ("dance", "folk", "janapada", "nrityagram", "standup", "cultural")):
        primary = "culture"
        rationale = "Folk/dance/cultural arts matched culture"
    elif any(k in blob for k in ("meetup", "community", "social", "festival")):
        primary = "social-experiences"
        rationale = "Community meetup/social festival matched social-experiences"
    elif any(k in blob for k in ("walk", "street", "neighbourhood", "town")):
        primary = "local-exploration"
        rationale = "Neighbourhood/local walk matched local-exploration"
    elif leg_cat in ("OUTDOOR", "ADVENTURE"):
        primary = "nature"
        rationale = f"Legacy {leg_cat} outdoor destination matched nature"
    elif leg_cat == "ARTS":
        primary = "creative-experiences"
        rationale = "Legacy ARTS matched creative-experiences"
    elif leg_cat == "MUSIC":
        primary = "music-entertainment"
        rationale = "Legacy MUSIC matched music-entertainment"
    elif leg_cat == "CULTURE":
        primary = "culture"
        rationale = "Legacy CULTURE matched culture"
    elif leg_cat == "FOOD":
        primary = "food"
        rationale = "Legacy FOOD matched food"
    elif leg_cat == "LEARNING":
        primary = "science-learning"
        rationale = "Legacy LEARNING matched science-learning"
    elif leg_cat == "SOCIAL":
        primary = "social-experiences"
        rationale = "Legacy SOCIAL matched social-experiences"
    else:
        primary = "local-exploration"
        rationale = f"Legacy {leg_cat or 'UNSPECIFIED'} mapped to local-exploration (non-FAMILY)"

    if "photo" in blob and primary != "photography":
        secondary.append("photography")
    if (
        any(k in blob for k in ("lake", "waterfall", "garden", "botanical", "nature"))
        and primary != "nature"
    ):
        secondary.append("nature")
    if any(k in blob for k in ("heritage", "fort", "temple")) and primary != "heritage":
        secondary.append("heritage")

    return primary, list(dict.fromkeys(secondary)), rationale


@dataclass(slots=True)
class NormalizedRecord:
    legacy_id: int
    legacy_title: str
    slug: str
    normalized_title: str
    legacy_category: str
    legacy_active: bool
    legacy_verified: bool
    legacy_verification_status: str
    availability_type: str
    schedule_classification: str
    primary_category_slug: str
    secondary_category_slugs: list[str]
    category_rationale: str
    reconciliation_status: str
    matched_experience_id: str | None
    matched_experience_slug: str | None
    proposed_action: str
    experience_type: str
    offering_type: str
    publication_status: str
    verification_status: str
    risk_level: str
    safety_review_required: bool
    safety_reason: str | None
    location_name: str
    locality: str | None
    city: str
    address: str | None
    cost_type: str
    cost_min_minor: int | None
    cost_max_minor: int | None
    duration_min_minutes: int | None
    duration_max_minutes: int | None
    travel_minutes: int | None
    suitable_companions: list[str]
    provider_name: str | None
    source_url: str | None
    source_label: str | None
    diy_instructions: str | None
    safety_information: str | None
    schedule_summary: str | None
    missing_before_meta: list[str]
    missing_after_meta: list[str]
    contradictions: list[str]
    raw_metadata: dict[str, Any]
    raw_row: dict[str, str]


@dataclass(slots=True)
class ImportPlan:
    csv_validation: CsvValidationResult
    reference_date: date
    existing_inventory: dict[str, Any]
    records: list[NormalizedRecord] = field(default_factory=list)
    providers_discovered: dict[str, dict[str, str]] = field(default_factory=dict)


def _snapshot_inventory(db: Session) -> dict[str, Any]:
    exps = list(db.scalars(select(Experience)).all())
    cats = list(db.scalars(select(Category).order_by(Category.slug)).all())
    provs = list(db.scalars(select(Provider).order_by(Provider.name)).all())
    sources = list(db.scalars(select(ExperienceSource)).all())
    media = list(db.scalars(select(ExperienceMedia)).all())
    return {
        "total_experiences": len(exps),
        "published": sum(
            1 for e in exps if e.publication_status == PublicationStatus.PUBLISHED.value
        ),
        "verified": sum(
            1 for e in exps if e.verification_status == VerificationStatus.VERIFIED.value
        ),
        "review_required": sum(
            1 for e in exps if e.publication_status == PublicationStatus.REVIEW_REQUIRED.value
        ),
        "draft": sum(1 for e in exps if e.publication_status == PublicationStatus.DRAFT.value),
        "suspended": sum(1 for e in exps if e.is_suspended),
        "archived": sum(
            1 for e in exps if e.publication_status == PublicationStatus.ARCHIVED.value
        ),
        "categories": [(c.slug, c.name, c.is_active) for c in cats],
        "providers": [(str(p.id), p.name, p.eligibility_status) for p in provs],
        "sources_count": len(sources),
        "media_count": len(media),
        "experiences": exps,
    }


def normalize_and_reconcile(
    validation: CsvValidationResult,
    db: Session,
    *,
    reference_date: date = date(2026, 11, 30),
) -> ImportPlan:
    """Normalize all 124 CSV records, enrich from JSON metadata, and reconcile with V1 DB."""
    inv = _snapshot_inventory(db)
    existing_exps: list[Experience] = inv["experiences"]
    existing_by_norm = {_norm_title(e.title): e for e in existing_exps}
    existing_by_slug = {e.slug: e for e in existing_exps}

    plan = ImportPlan(
        csv_validation=validation,
        reference_date=reference_date,
        existing_inventory={k: v for k, v in inv.items() if k != "experiences"},
    )

    seen_norm_titles: dict[str, int] = {}
    for row in validation.rows:
        lid = int(row["id"].strip())
        title = row["title"].strip()
        norm_t = _norm_title(title)
        meta_raw = (row.get("metadata") or "").strip()
        meta: dict[str, Any] = json.loads(meta_raw) if meta_raw and meta_raw != "null" else {}
        prov_list = meta.get("source_provenance") or []
        raw_wb: dict[str, Any] = (
            prov_list[0].get("raw", {}) if isinstance(prov_list, list) and prov_list else {}
        )

        # Missing before metadata extraction
        missing_before: list[str] = []
        if not (row.get("source_url") or "").strip():
            missing_before.append("source_url")
        if not (row.get("price_min") or "").strip():
            missing_before.append("price_min")
        if (
            not (row.get("duration_minutes") or "").strip()
            and not (row.get("duration_min") or "").strip()
        ):
            missing_before.append("duration")
        if not (row.get("location_name") or "").strip():
            missing_before.append("location_name")
        if not (row.get("booking_url") or "").strip():
            missing_before.append("booking_url")

        # Location enrichment from dedicated cols + metadata
        loc_name = (
            (row.get("location_name") or "").strip()
            or str(
                raw_wb.get("Place / Location") or raw_wb.get("Place from Your List") or ""
            ).strip()
            or (row.get("location") or "").strip()
            or title.split("—")[0].split("+")[0].strip()[:180]
        )
        city = (row.get("city") or "").strip() or "Bengaluru"
        locality = (row.get("location_name") or "").strip() or (
            str(raw_wb.get("Place from Your List") or "").strip() or None
        )
        if locality and len(locality) > 120:
            locality = locality[:120]
        address = (row.get("address") or "").strip() or (
            str(raw_wb.get("Starting Point") or "").strip() or None
        )

        # Source URL
        source_url = (
            (row.get("source_url") or "").strip()
            or (str(prov_list[0].get("url") or "").strip() if prov_list else None)
            or None
        )
        source_label = (row.get("source") or "").strip() or None

        # Price normalization (INR -> minor units * 100; never turn unknown into 0)
        pmin_raw = _parse_num(row.get("price_min"), "price_min", lid)
        pmax_raw = _parse_num(row.get("price_max"), "price_max", lid)
        cost_min = int(round(pmin_raw * 100)) if pmin_raw is not None else None
        cost_max = int(round(pmax_raw * 100)) if pmax_raw is not None else cost_min
        cost_note = str(
            raw_wb.get("Cost (INR)") or meta.get("current_listed_price_note") or ""
        ).lower()
        if cost_min == 0 and (cost_max is None or cost_max == 0):
            cost_type = CostType.FREE.value
        elif cost_min is not None:
            cost_type = CostType.ESTIMATED_PAID.value
        elif "free" in cost_note and "no entry" in cost_note:
            cost_type = CostType.FREE.value
            cost_min = 0
            cost_max = 0
        else:
            cost_type = CostType.UNKNOWN.value

        # Duration & travel normalization (never add travel to activity duration)
        dmin = _parse_int(row.get("duration_min"), "duration_min", lid) or _parse_int(
            row.get("duration_minutes"), "duration_minutes", lid
        )
        dmax = _parse_int(row.get("duration_max"), "duration_max", lid)
        if dmin is not None and dmin <= 0:
            dmin = None
        if dmax is not None and (dmin is None or dmax < dmin):
            dmax = dmin
        travel_min = _parse_int(
            row.get("travel_time_from_gateway"), "travel_time_from_gateway", lid
        )
        if travel_min is None:
            travel_min = _parse_int(row.get("travel_time_minutes"), "travel_time_minutes", lid)

        # Booleans & format reconciliation
        leg_active = _parse_bool(row.get("active"), "active", lid) is True
        leg_verified = _parse_bool(row.get("verified"), "verified", lid) is True
        provider_req = _parse_bool(row.get("provider_required"), "provider_required", lid) is True
        booking_req = _parse_bool(row.get("booking_required"), "booking_required", lid) is True
        avail_type = (row.get("availability_type") or "ONGOING").strip().upper()

        contradictions: list[str] = []
        if leg_verified and (row.get("verification_status") or "").strip() == "REVIEW_REQUIRED":
            contradictions.append(
                "Legacy verified=true conflicts with verification_status=REVIEW_REQUIRED"
            )

        text_blob = f"{title} {row.get('description', '')} {row.get('experience_type', '')}"
        is_hosted_activity = bool(_HOSTED_PATTERNS.search(text_blob)) or avail_type in (
            "SCHEDULED",
            "RECURRING",
        )
        if is_hosted_activity and not provider_req:
            contradictions.append(
                "Activity appears hosted/scheduled despite legacy provider_required=false"
            )

        if provider_req or booking_req or is_hosted_activity:
            exp_format = ExperienceType.HOSTED.value
        else:
            exp_format = ExperienceType.DIY.value

        # Schedule classification
        sched_notes = str(meta.get("schedule_notes") or "").strip() or None
        parsed_dates = _extract_dates_from_text(
            f"{sched_notes or ''} {row.get('description', '')} {row.get('start_time', '')}"
        )
        if avail_type == "ONGOING":
            sched_class = "ONGOING"
            offering_type = OfferingType.PERMANENT.value
        elif avail_type == "RECURRING":
            offering_type = OfferingType.RECURRING.value
            has_future = any(d >= reference_date for d in parsed_dates)
            sched_class = "RECURRING_UNCONFIRMED" if has_future else "UNKNOWN"
        else:
            offering_type = OfferingType.ONE_TIME.value
            if parsed_dates:
                if max(parsed_dates) < reference_date:
                    sched_class = "EXPIRED"
                else:
                    sched_class = "UPCOMING_UNCONFIRMED"
            else:
                sched_class = "UNKNOWN"

        # Safety review
        safety_req = bool(_HIGH_RISK_PATTERNS.search(text_blob))
        risk_level = RiskLevel.HIGH.value if safety_req else RiskLevel.LOW.value
        safety_reason = (
            "High-risk terrain/water/aerial/wildlife category requires permit & safety check"
            if safety_req
            else None
        )
        safety_info = (
            str(
                meta.get("safety_note") or raw_wb.get("Access / Safety / Verification Notes") or ""
            ).strip()
            or None
        )

        # Companions (do not mark high-risk as solo without evidence)
        companions: list[str] = []
        if _parse_bool(row.get("solo_friendly"), "solo_friendly", lid) is True and not safety_req:
            companions.append("SOLO")
        if _parse_bool(row.get("couple_friendly"), "couple_friendly", lid) is True:
            companions.append("PARTNER")
        if _parse_bool(row.get("family_friendly"), "family_friendly", lid) is True:
            companions.append("FAMILY")
        if _parse_bool(row.get("group_friendly"), "group_friendly", lid) is True:
            companions.append("FRIENDS")

        # Provider extraction
        prov_labels = meta.get("provider_source_labels") or []
        raw_prov = (
            str(meta.get("provider") or "").strip()
            or (
                str(prov_labels[0]).strip() if isinstance(prov_labels, list) and prov_labels else ""
            )
            or str(raw_wb.get("Provider / Who Runs It") or "").strip()
        )
        provider_name: str | None = None
        if raw_prov and "no single" not in raw_prov.lower() and "diy" not in raw_prov.lower():
            provider_name = raw_prov[:180]
            if provider_name not in plan.providers_discovered:
                plan.providers_discovered[provider_name] = {
                    "name": provider_name,
                    "source_url": source_url or "",
                    "status": ProviderEligibilityStatus.PENDING.value,
                }

        # Category mapping
        prim_cat, sec_cats, cat_rat = _map_categories(row, meta)

        # Duplicate & existing V1 reconciliation
        matched_exp: Experience | None = existing_by_norm.get(norm_t)
        if matched_exp is None:
            slug_cand = _slugify(title)
            matched_exp = existing_by_slug.get(slug_cand)

        if not leg_active or meta.get("test_record") is True:
            recon_status = "MANUAL_REVIEW_REQUIRED"
            proposed_action = "SKIP_OR_ARCHIVE_INACTIVE"
            pub_status = PublicationStatus.ARCHIVED.value
            verif_status = VerificationStatus.PENDING.value
        elif sched_class == "EXPIRED":
            recon_status = "NEW_EXPERIENCE"
            proposed_action = "INSERT_EXPIRED_NON_PUBLIC"
            pub_status = PublicationStatus.EXPIRED.value
            verif_status = VerificationStatus.NEEDS_REVIEW.value
        elif matched_exp is not None:
            recon_status = (
                "EXACT_MATCH_EXISTING"
                if matched_exp.verification_status == VerificationStatus.VERIFIED.value
                else "ENRICH_EXISTING"
            )
            proposed_action = "ENRICH_PRESERVING_ID"
            pub_status = matched_exp.publication_status
            verif_status = matched_exp.verification_status
        elif norm_t in seen_norm_titles:
            recon_status = "POSSIBLE_DUPLICATE"
            proposed_action = "INSERT_NON_PUBLIC_REVIEW"
            pub_status = PublicationStatus.REVIEW_REQUIRED.value
            verif_status = VerificationStatus.NEEDS_REVIEW.value
        else:
            recon_status = "NEW_EXPERIENCE"
            proposed_action = "INSERT_REVIEW_REQUIRED"
            pub_status = PublicationStatus.REVIEW_REQUIRED.value
            verif_status = VerificationStatus.NEEDS_REVIEW.value

        seen_norm_titles[norm_t] = lid

        missing_after: list[str] = []
        if not source_url:
            missing_after.append("source_url")
        if cost_min is None:
            missing_after.append("price")
        if dmin is None:
            missing_after.append("duration")
        if not safety_info:
            missing_after.append("safety_information")
        if exp_format == ExperienceType.HOSTED.value and not provider_name:
            missing_after.append("provider")

        slug = matched_exp.slug if matched_exp is not None else f"{_slugify(title)}-{lid}"

        plan.records.append(
            NormalizedRecord(
                legacy_id=lid,
                legacy_title=title,
                slug=slug,
                normalized_title=norm_t,
                legacy_category=(row.get("category") or "").strip(),
                legacy_active=leg_active,
                legacy_verified=leg_verified,
                legacy_verification_status=(row.get("verification_status") or "").strip(),
                availability_type=avail_type,
                schedule_classification=sched_class,
                primary_category_slug=prim_cat,
                secondary_category_slugs=sec_cats,
                category_rationale=cat_rat,
                reconciliation_status=recon_status,
                matched_experience_id=str(matched_exp.id) if matched_exp else None,
                matched_experience_slug=matched_exp.slug if matched_exp else None,
                proposed_action=proposed_action,
                experience_type=exp_format,
                offering_type=offering_type,
                publication_status=pub_status,
                verification_status=verif_status,
                risk_level=risk_level,
                safety_review_required=safety_req,
                safety_reason=safety_reason,
                location_name=loc_name[:200],
                locality=locality,
                city=city[:120],
                address=address,
                cost_type=cost_type,
                cost_min_minor=cost_min,
                cost_max_minor=cost_max,
                duration_min_minutes=dmin,
                duration_max_minutes=dmax,
                travel_minutes=travel_min,
                suitable_companions=companions,
                provider_name=provider_name,
                source_url=source_url,
                source_label=source_label,
                diy_instructions=(
                    str(raw_wb.get("Starting Point") or "").strip() or None
                    if exp_format == ExperienceType.DIY.value
                    else None
                ),
                safety_information=safety_info,
                schedule_summary=sched_notes,
                missing_before_meta=missing_before,
                missing_after_meta=missing_after,
                contradictions=contradictions,
                raw_metadata=meta,
                raw_row=row,
            )
        )

    return plan


def apply_import(plan: ImportPlan, db: Session) -> dict[str, int]:
    """Idempotently apply the import plan inside a single transaction (no auto-publishing)."""
    cats_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    provs_by_name = {p.name: p for p in db.scalars(select(Provider)).all()}

    # Existing legacy_id -> Experience mapping via confidential migration source marker
    legacy_marker_prefix = "[legacy_csv_id:"
    existing_legacy_sources = db.scalars(
        select(ExperienceSource).where(
            ExperienceSource.is_confidential.is_(True),
            ExperienceSource.source_title.like(f"{legacy_marker_prefix}%"),
        )
    ).all()
    legacy_id_to_exp_id: dict[int, Any] = {}
    for src in existing_legacy_sources:
        m = re.match(r"\[legacy_csv_id:(\d+)\]", src.source_title)
        if m:
            legacy_id_to_exp_id[int(m.group(1))] = src.experience_id

    inserted = 0
    enriched = 0
    skipped = 0

    for rec in plan.records:
        if rec.legacy_id in legacy_id_to_exp_id:
            skipped += 1
            continue

        prov_id = None
        if rec.provider_name:
            prov = provs_by_name.get(rec.provider_name)
            if prov is None:
                prov = Provider(
                    name=rec.provider_name,
                    website=rec.source_url,
                    eligibility_status=ProviderEligibilityStatus.PENDING.value,
                    verification_notes=f"Extracted from legacy CSV id={rec.legacy_id}",
                )
                db.add(prov)
                db.flush()
                provs_by_name[prov.name] = prov
            prov_id = prov.id

        exp: Experience | None = None
        if rec.matched_experience_id:
            exp = db.scalar(select(Experience).where(Experience.id == rec.matched_experience_id))

        if exp is None:
            desc_text = (rec.raw_row.get("description") or "").strip() or rec.legacy_title
            short_desc = desc_text[:395]
            exp = Experience(
                title=rec.legacy_title[:200],
                slug=rec.slug,
                short_description=short_desc,
                detailed_description=desc_text,
                city=rec.city,
                state="Karnataka",
                country="India",
                locality=rec.locality,
                location_name=rec.location_name,
                address_or_meeting_point=rec.address,
                experience_type=rec.experience_type,
                offering_type=rec.offering_type,
                schedule_summary=rec.schedule_summary,
                provider_id=prov_id,
                estimated_cost_min_minor=rec.cost_min_minor,
                estimated_cost_max_minor=rec.cost_max_minor,
                currency="INR",
                cost_basis=CostBasis.PER_PERSON.value,
                cost_type=rec.cost_type,
                estimated_duration_minutes=rec.duration_min_minutes,
                duration_max_minutes=rec.duration_max_minutes,
                estimated_travel_duration_minutes=rec.travel_minutes,
                suitable_companions=rec.suitable_companions,
                safety_information=rec.safety_information,
                diy_instructions=rec.diy_instructions,
                risk_level=rec.risk_level,
                verification_status=rec.verification_status,
                publication_status=rec.publication_status,
                publication_decision_reason=(
                    f"Imported via {MAPPING_VERSION} (legacy_id={rec.legacy_id}); "
                    "requires verification before publication."
                ),
            )
            db.add(exp)
            db.flush()
            inserted += 1
        else:
            # Enrich only missing fields; never downgrade VERIFIED/PUBLISHED
            if not exp.safety_information and rec.safety_information:
                exp.safety_information = rec.safety_information
            if not exp.schedule_summary and rec.schedule_summary:
                exp.schedule_summary = rec.schedule_summary
            if exp.estimated_travel_duration_minutes is None and rec.travel_minutes is not None:
                exp.estimated_travel_duration_minutes = rec.travel_minutes
            enriched += 1

        # Categories
        existing_cat_ids = {
            link.category_id
            for link in db.scalars(
                select(ExperienceCategory).where(ExperienceCategory.experience_id == exp.id)
            ).all()
        }
        prim_cat = cats_by_slug.get(rec.primary_category_slug)
        if prim_cat and prim_cat.id not in existing_cat_ids:
            db.add(
                ExperienceCategory(
                    experience_id=exp.id,
                    category_id=prim_cat.id,
                    is_primary=(len(existing_cat_ids) == 0),
                )
            )
            existing_cat_ids.add(prim_cat.id)
        for sec_slug in rec.secondary_category_slugs:
            sec_cat = cats_by_slug.get(sec_slug)
            if sec_cat and sec_cat.id not in existing_cat_ids:
                db.add(
                    ExperienceCategory(
                        experience_id=exp.id, category_id=sec_cat.id, is_primary=False
                    )
                )
                existing_cat_ids.add(sec_cat.id)

        # Confidential internal migration evidence (never exposed publicly)
        db.add(
            ExperienceSource(
                experience_id=exp.id,
                source_type=SourceType.EDITORIAL_RESEARCH.value,
                source_url=rec.source_url[:500] if rec.source_url else None,
                source_title=f"[legacy_csv_id:{rec.legacy_id}] {rec.legacy_title[:200]}",
                notes=json.dumps(
                    {
                        "mapping_version": MAPPING_VERSION,
                        "csv_sha256": plan.csv_validation.sha256,
                        "legacy_id": rec.legacy_id,
                        "legacy_category": rec.legacy_category,
                        "legacy_active": rec.legacy_active,
                        "legacy_verified": rec.legacy_verified,
                        "contradictions": rec.contradictions,
                    }
                ),
                is_confidential=True,
            )
        )

    db.commit()
    return {"inserted": inserted, "enriched": enriched, "skipped_idempotent": skipped}


def generate_reports(plan: ImportPlan, report_dir: Path) -> dict[str, Path]:
    """Write the 7 markdown reports and CRAYZME_Normalized_Experience_Catalogue.xlsx."""
    report_dir.mkdir(parents=True, exist_ok=True)
    v = plan.csv_validation
    recs = plan.records

    # 1. CSV_IMPORT_VALIDATION.md
    val_md = report_dir / "CSV_IMPORT_VALIDATION.md"
    val_md.write_text(
        "# CSV Import Validation Report\n\n"
        f"- **Source File**: `{v.csv_path}`\n"
        f"- **SHA-256**: `{v.sha256}`\n"
        f"- **Headers**: {len(v.headers)} / {len(EXPECTED_CSV_HEADERS)} exact match\n"
        f"- **Logical Records**: {v.row_count}\n"
        f"- **Duplicate Titles**: {v.duplicate_titles}\n"
        f"- **Validation Errors**: {len(v.validation_errors)}\n",
        encoding="utf-8",
    )

    # 2. LEGACY_TO_V1_FIELD_MAPPING.md
    map_md = report_dir / "LEGACY_TO_V1_FIELD_MAPPING.md"
    map_md.write_text(
        "# Legacy CSV to V1 Schema Field Mapping\n\n"
        "| Legacy Field / Metadata | V1 Target | Rule |\n"
        "|---|---|---|\n"
        "| `id` | Confidential `ExperienceSource` | Preserved internally; never V1 PK |\n"
        "| `title`, `description` | `Experience.title`, descriptions | Direct normalized map |\n"
        "| `category`, `subcategory` | `ExperienceCategory` (13 cats) | `FAMILY` -> companions |\n"
        "| `price_min`, `price_max` | `estimated_cost_min/max_minor` | INR * 100; blank=UNKNOWN |\n"
        "| `duration_min`, `duration_max` | `estimated_duration_minutes` | Separate from travel |\n"
        "| `travel_time_*` | `estimated_travel_duration_minutes` | Separate from duration |\n"
        "| `metadata` JSON | Enriched venue/safety/provider + notes | Contradictions flagged |\n",
        encoding="utf-8",
    )

    # 3. EXPERIENCE_IMPORT_DRY_RUN.md
    dry_md = report_dir / "EXPERIENCE_IMPORT_DRY_RUN.md"
    action_counts: dict[str, int] = {}
    for r in recs:
        action_counts[r.proposed_action] = action_counts.get(r.proposed_action, 0) + 1
    expired_n = sum(1 for r in recs if r.schedule_classification == "EXPIRED")
    upcoming_n = sum(1 for r in recs if r.schedule_classification == "UPCOMING_UNCONFIRMED")
    recurring_n = sum(1 for r in recs if r.schedule_classification == "RECURRING_UNCONFIRMED")
    safety_n = sum(1 for r in recs if r.safety_review_required)
    dry_md.write_text(
        "# Experience Import Dry-Run Report\n\n"
        f"- **Reference Date**: `{plan.reference_date.isoformat()}`\n"
        f"- **Total Source Records Accounted For**: `{len(recs)}`\n"
        f"- **Existing V1 Inventory**: {plan.existing_inventory}\n"
        f"- **Proposed Actions**: `{action_counts}`\n"
        f"- **Inactive Records**: {sum(1 for r in recs if not r.legacy_active)}\n"
        f"- **Expired One-Time Events**: {expired_n}\n"
        f"- **Upcoming Unconfirmed Events**: {upcoming_n}\n"
        f"- **Recurring Unconfirmed Events**: {recurring_n}\n"
        f"- **High-Risk Safety Review Required**: {safety_n}\n"
        f"- **Providers Extracted**: {len(plan.providers_discovered)}\n",
        encoding="utf-8",
    )

    # 4. CATALOGUE_DUPLICATE_RECONCILIATION.md
    dup_md = report_dir / "CATALOGUE_DUPLICATE_RECONCILIATION.md"
    dup_lines = [
        "# Catalogue Duplicate Reconciliation\n",
        "| Legacy ID | Title | Reconciliation Status | Matched V1 Slug | Notes |",
        "|---|---|---|---|---|",
    ]
    for r in recs:
        if r.reconciliation_status != "NEW_EXPERIENCE" or "pottery" in r.legacy_title.lower():
            dup_lines.append(
                f"| {r.legacy_id} | {r.legacy_title} | {r.reconciliation_status} | "
                f"{r.matched_experience_slug or '-'} | {'; '.join(r.contradictions) or '-'} |"
            )
    dup_md.write_text("\n".join(dup_lines) + "\n", encoding="utf-8")

    # 5. CATALOGUE_VERIFICATION_QUEUE.md
    ver_md = report_dir / "CATALOGUE_VERIFICATION_QUEUE.md"
    ver_lines = [
        "# Catalogue Verification & Safety Review Queue\n",
        "| Legacy ID | Title | Verification Status | Schedule | Risk | Contradictions / Missing |",
        "|---|---|---|---|---|---|",
    ]
    for r in recs:
        if r.verification_status != VerificationStatus.VERIFIED.value:
            ver_lines.append(
                f"| {r.legacy_id} | {r.legacy_title} | {r.verification_status} | "
                f"{r.schedule_classification} | {r.risk_level} | "
                f"{', '.join(r.missing_after_meta) or '-'} |"
            )
    ver_md.write_text("\n".join(ver_lines) + "\n", encoding="utf-8")

    # 6. CATALOGUE_PUBLICATION_CANDIDATES.md
    pub_md = report_dir / "CATALOGUE_PUBLICATION_CANDIDATES.md"
    pub_lines = [
        "# Catalogue Publication Candidates\n",
        "Only experiences with verified sources, complete duration/cost/safety, active status, "
        "and non-expired schedules may be published through the V1 review workflow.\n",
        "| Legacy ID | Title | Category | Format | Cost Type | Duration (min) | Missing Blockers |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in recs:
        if r.legacy_active and r.schedule_classification != "EXPIRED":
            pub_lines.append(
                f"| {r.legacy_id} | {r.legacy_title} | {r.primary_category_slug} | "
                f"{r.experience_type} | {r.cost_type} | {r.duration_min_minutes or 'UNKNOWN'} | "
                f"{', '.join(r.missing_after_meta) or 'Ready for verification review'} |"
            )
    pub_md.write_text("\n".join(pub_lines) + "\n", encoding="utf-8")

    # 7. CATEGORY_COVERAGE_REPORT.md
    cov_md = report_dir / "CATEGORY_COVERAGE_REPORT.md"
    cat_counts: dict[str, int] = {}
    for r in recs:
        cat_counts[r.primary_category_slug] = cat_counts.get(r.primary_category_slug, 0) + 1
    cov_lines = ["# Category Coverage Report (Projected Across 13 Active Categories)\n"]
    cov_lines.append(
        "| Category Slug | CSV Records Mapped | Free | <=500 INR | <=120 min | Unknown Cost |"
    )
    cov_lines.append("|---|---|---|---|---|---|")
    for slug in sorted({c[0] for c in plan.existing_inventory["categories"]}):
        sub = [r for r in recs if r.primary_category_slug == slug]
        under_500 = sum(
            1 for r in sub if r.cost_max_minor is not None and r.cost_max_minor <= 50000
        )
        under_2h = sum(
            1 for r in sub if r.duration_min_minutes is not None and r.duration_min_minutes <= 120
        )
        cov_lines.append(
            f"| {slug} | {len(sub)} | "
            f"{sum(1 for r in sub if r.cost_type == 'FREE')} | "
            f"{under_500} | {under_2h} | "
            f"{sum(1 for r in sub if r.cost_type == 'UNKNOWN')} |"
        )
    cov_md.write_text("\n".join(cov_lines) + "\n", encoding="utf-8")

    # 8. CRAYZME_Normalized_Experience_Catalogue.xlsx (13 worksheets)
    xlsx_path = report_dir / "CRAYZME_Normalized_Experience_Catalogue.xlsx"
    sheets = [
        (
            "Summary",
            ["Metric", "Value"],
            [
                ["CSV SHA-256", v.sha256],
                ["Total CSV Rows", len(recs)],
                ["Existing V1 Experiences", plan.existing_inventory["total_experiences"]],
                ["Existing Published", plan.existing_inventory["published"]],
                ["Inactive Legacy Rows", sum(1 for r in recs if not r.legacy_active)],
                [
                    "Expired One-Time Events",
                    sum(1 for r in recs if r.schedule_classification == "EXPIRED"),
                ],
                ["High-Risk Safety Items", sum(1 for r in recs if r.safety_review_required)],
                ["Providers Extracted", len(plan.providers_discovered)],
            ],
        ),
        (
            "Normalized Experiences",
            [
                "Legacy ID",
                "Title",
                "Slug",
                "Primary Category",
                "Format",
                "Offering Type",
                "Schedule",
                "Cost Type",
                "Cost Min (paise)",
                "Duration Min",
                "Risk Level",
                "Reconciliation",
                "Proposed Action",
            ],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.slug,
                    r.primary_category_slug,
                    r.experience_type,
                    r.offering_type,
                    r.schedule_classification,
                    r.cost_type,
                    r.cost_min_minor if r.cost_min_minor is not None else "UNKNOWN",
                    r.duration_min_minutes if r.duration_min_minutes is not None else "UNKNOWN",
                    r.risk_level,
                    r.reconciliation_status,
                    r.proposed_action,
                ]
                for r in recs
            ],
        ),
        (
            "Legacy ID Mapping",
            ["Legacy ID", "Legacy Title", "V1 Slug", "Matched V1 ID", "Reconciliation"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.slug,
                    r.matched_experience_id or "-",
                    r.reconciliation_status,
                ]
                for r in recs
            ],
        ),
        (
            "Existing Matches",
            ["Legacy ID", "Title", "Matched V1 ID", "Matched V1 Slug", "Status"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.matched_experience_id,
                    r.matched_experience_slug,
                    r.reconciliation_status,
                ]
                for r in recs
                if r.matched_experience_id
            ],
        ),
        (
            "Potential Duplicates",
            ["Legacy ID", "Title", "Status", "Contradictions"],
            [
                [r.legacy_id, r.legacy_title, r.reconciliation_status, "; ".join(r.contradictions)]
                for r in recs
                if r.reconciliation_status in ("POSSIBLE_DUPLICATE", "EXACT_MATCH_EXISTING")
                or "pottery" in r.legacy_title.lower()
            ],
        ),
        (
            "Category Mapping",
            ["Legacy ID", "Title", "Legacy Category", "V1 Primary", "V1 Secondary", "Rationale"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.legacy_category,
                    r.primary_category_slug,
                    ", ".join(r.secondary_category_slugs),
                    r.category_rationale,
                ]
                for r in recs
            ],
        ),
        (
            "Providers",
            ["Provider Name", "Source URL", "Eligibility Status"],
            [[p["name"], p["source_url"], p["status"]] for p in plan.providers_discovered.values()],
        ),
        (
            "Source Evidence",
            ["Legacy ID", "Title", "Source Label", "Source URL", "Legacy Verified"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.source_label or "",
                    r.source_url or "",
                    r.legacy_verified,
                ]
                for r in recs
            ],
        ),
        (
            "Missing Information",
            ["Legacy ID", "Title", "Missing Before Meta", "Missing After Meta"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    ", ".join(r.missing_before_meta),
                    ", ".join(r.missing_after_meta),
                ]
                for r in recs
            ],
        ),
        (
            "Safety Review",
            ["Legacy ID", "Title", "Risk Level", "Reason", "Safety Info"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.risk_level,
                    r.safety_reason or "",
                    r.safety_information or "",
                ]
                for r in recs
                if r.safety_review_required
            ],
        ),
        (
            "Expired Events",
            ["Legacy ID", "Title", "Availability", "Schedule Classification", "Schedule Notes"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.availability_type,
                    r.schedule_classification,
                    r.schedule_summary or "",
                ]
                for r in recs
                if r.schedule_classification == "EXPIRED"
            ],
        ),
        (
            "Publication Candidates",
            ["Legacy ID", "Title", "Category", "Format", "Missing Blockers"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.primary_category_slug,
                    r.experience_type,
                    ", ".join(r.missing_after_meta),
                ]
                for r in recs
                if r.legacy_active and r.schedule_classification != "EXPIRED"
            ],
        ),
        (
            "Manual Review Queue",
            ["Legacy ID", "Title", "Verification Status", "Contradictions", "Proposed Action"],
            [
                [
                    r.legacy_id,
                    r.legacy_title,
                    r.verification_status,
                    "; ".join(r.contradictions),
                    r.proposed_action,
                ]
                for r in recs
            ],
        ),
    ]
    write_xlsx_workbook(xlsx_path, sheets)

    return {
        "validation": val_md,
        "mapping": map_md,
        "dry_run": dry_md,
        "duplicates": dup_md,
        "verification": ver_md,
        "publication": pub_md,
        "coverage": cov_md,
        "xlsx": xlsx_path,
    }

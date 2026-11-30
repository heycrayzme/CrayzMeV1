"""Transactional admin services for experience authoring, vetting, review, and import."""

import csv
import io
import math
from datetime import UTC, datetime, timedelta
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.admin.schemas import (
    AdminActionReasonRequest,
    AdminExperienceDetail,
    AdminExperienceListResponse,
    AdminExperiencePatchRequest,
    AdminExperienceSummary,
    AdminExperienceWriteRequest,
    AdminImportRequest,
    AdminImportResponse,
    AdminImportRowError,
    AdminMediaItemResponse,
    AdminMediaPatchRequest,
    AdminProviderCreateRequest,
    AdminProviderResponse,
    AdminReviewDecisionRequest,
    AdminReviewRecordResponse,
    AdminSourceCreateRequest,
    AdminSourceResponse,
)
from app.admin.vetting import (
    classify_risk_level,
    detect_material_changes,
    get_publication_blockers,
)
from app.core.exceptions import AppError, ResourceNotFoundError
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceMedia,
    ExperienceReview,
    ExperienceSource,
    Provider,
)
from app.models.enums import (
    AuditActorType,
    PublicationStatus,
    ReviewDecision,
    VerificationStatus,
)
from app.models.governance import AuditEvent
from app.models.users import User
from app.schemas.common import PaginationMeta
from app.services.media_storage import validate_and_store_public_image


def _load_admin_experience(db: Session, experience_id: UUID) -> Experience:
    stmt = (
        select(Experience)
        .options(
            selectinload(Experience.provider),
            selectinload(Experience.sources),
            selectinload(Experience.reviews),
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
        )
        .where(Experience.id == experience_id)
    )
    exp = db.scalar(stmt)
    if exp is None:
        raise ResourceNotFoundError("Experience not found.")
    return exp


def _to_summary(exp: Experience) -> AdminExperienceSummary:
    return AdminExperienceSummary(
        id=exp.id,
        slug=exp.slug,
        title=exp.title,
        city=exp.city,
        locality=exp.locality,
        experience_type=exp.experience_type,
        offering_type=exp.offering_type,
        risk_level=exp.risk_level,
        verification_status=exp.verification_status,
        publication_status=exp.publication_status,
        is_suspended=exp.is_suspended,
        last_verified_at=exp.last_verified_at,
        validity_end_at=exp.validity_end_at,
        publication_blockers=get_publication_blockers(exp),
        source_count=len(exp.sources),
        updated_at=exp.updated_at,
    )


def _to_detail(exp: Experience) -> AdminExperienceDetail:
    summary = _to_summary(exp)
    provider_resp = (
        AdminProviderResponse(
            id=exp.provider.id,
            name=exp.provider.name,
            website=exp.provider.website,
            public_contact=exp.provider.public_contact,
            external_reference=exp.provider.external_reference,
            eligibility_status=exp.provider.eligibility_status,
            verification_notes=exp.provider.verification_notes,
            created_at=exp.provider.created_at,
        )
        if exp.provider
        else None
    )
    return AdminExperienceDetail(
        **summary.model_dump(),
        short_description=exp.short_description,
        detailed_description=exp.detailed_description,
        location_name=exp.location_name,
        address_or_meeting_point=exp.address_or_meeting_point,
        estimated_cost_min_minor=exp.estimated_cost_min_minor,
        estimated_cost_max_minor=exp.estimated_cost_max_minor,
        cost_basis=exp.cost_basis,
        cost_type=exp.cost_type,
        estimated_duration_minutes=exp.estimated_duration_minutes,
        difficulty=exp.difficulty,
        suitable_companions=list(exp.suitable_companions),
        transport_options=list(exp.transport_options),
        safety_information=exp.safety_information,
        safety_precautions=exp.safety_precautions,
        accessibility_information=exp.accessibility_information,
        diy_instructions=exp.diy_instructions,
        booking_instructions=exp.booking_instructions,
        verification_scope=exp.verification_scope,
        verification_notes=exp.verification_notes,
        evidence_confidence=exp.evidence_confidence,
        publication_decision_reason=exp.publication_decision_reason,
        provider=provider_resp,
        sources=[
            AdminSourceResponse(
                id=s.id,
                source_type=s.source_type,
                source_title=s.source_title,
                source_url=s.source_url,
                notes=s.notes,
                observed_at=s.observed_at,
                verified_at=s.verified_at,
                is_confidential=s.is_confidential,
            )
            for s in exp.sources
        ],
        reviews=[
            AdminReviewRecordResponse(
                id=r.id,
                reviewer_user_id=r.reviewer_user_id,
                decision=r.decision,
                reason=r.reason,
                evidence_references=list(r.evidence_references),
                previous_verification_status=r.previous_verification_status,
                new_verification_status=r.new_verification_status,
                previous_publication_status=r.previous_publication_status,
                new_publication_status=r.new_publication_status,
                created_at=r.created_at,
            )
            for r in sorted(exp.reviews, key=lambda x: x.created_at, reverse=True)
        ],
        media_items=[
            AdminMediaItemResponse(
                id=m.id,
                media_type=m.media_type,
                url=m.url,
                alt_text=m.alt_text,
                caption=m.caption,
                creator_name=m.creator_name,
                source_url=m.source_url,
                attribution_text=m.attribution_text,
                license_name=m.license_name,
                width=m.width,
                height=m.height,
                publication_status=m.publication_status,
                verification_status=m.verification_status,
                storage_backend=m.storage_backend,
                display_order=m.display_order,
                is_primary=m.is_primary,
            )
            for m in sorted(exp.media_items, key=lambda x: (not x.is_primary, x.display_order))
        ],
    )


def list_admin_experiences(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    q: str | None = None,
    publication_status: str | None = None,
    verification_status: str | None = None,
    risk_level: str | None = None,
    incomplete_only: bool = False,
    stale_only: bool = False,
    expired_only: bool = False,
) -> AdminExperienceListResponse:
    now = datetime.now(UTC)
    filters: list[object] = []
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(
            or_(
                Experience.title.ilike(pattern),
                Experience.slug.ilike(pattern),
                Experience.locality.ilike(pattern),
            )
        )
    if publication_status:
        filters.append(Experience.publication_status == publication_status)
    if verification_status:
        filters.append(Experience.verification_status == verification_status)
    if risk_level:
        filters.append(Experience.risk_level == risk_level)
    if incomplete_only:
        filters.append(
            or_(
                Experience.estimated_duration_minutes.is_(None),
                Experience.safety_information.is_(None),
            )
        )
    if stale_only:
        stale_cutoff = now - timedelta(days=90)
        filters.append(
            or_(Experience.last_verified_at.is_(None), Experience.last_verified_at < stale_cutoff)
        )
    if expired_only:
        filters.append(Experience.validity_end_at.is_not(None))
        filters.append(Experience.validity_end_at < now)

    total_items = int(db.scalar(select(func.count(Experience.id)).where(*filters)) or 0)
    total_pages = max(1, math.ceil(total_items / page_size)) if total_items else 0
    stmt = (
        select(Experience)
        .options(selectinload(Experience.provider), selectinload(Experience.sources))
        .where(*filters)
        .order_by(Experience.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = db.scalars(stmt).all()
    return AdminExperienceListResponse(
        items=[_to_summary(row) for row in rows],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        ),
    )


def _create_experience_record(
    db: Session, *, payload: AdminExperienceWriteRequest, actor: User
) -> Experience:
    existing = db.scalar(select(Experience).where(Experience.slug == payload.slug))
    if existing is not None:
        raise AppError(
            message=f"Experience slug '{payload.slug}' already exists.",
            code="duplicate_experience_slug",
            status_code=409,
        )

    slugs_needed = [payload.primary_category_slug, *payload.secondary_category_slugs]
    categories = db.scalars(select(Category).where(Category.slug.in_(slugs_needed))).all()
    cat_by_slug = {c.slug: c for c in categories}
    if payload.primary_category_slug not in cat_by_slug:
        raise AppError(
            message=f"Unknown primary category '{payload.primary_category_slug}'.",
            code="invalid_category",
            status_code=422,
        )

    if payload.provider_id is not None:
        provider = db.get(Provider, payload.provider_id)
        if provider is None:
            raise AppError(
                message="Referenced provider does not exist.",
                code="invalid_provider",
                status_code=422,
            )

    risk_level = (
        payload.risk_level.value
        if payload.risk_level
        else classify_risk_level(
            primary_category_slug=payload.primary_category_slug,
            difficulty=payload.difficulty.value if payload.difficulty else None,
            indoor_outdoor=payload.indoor_outdoor.value if payload.indoor_outdoor else None,
            experience_type=payload.experience_type.value,
        )
    )

    exp = Experience(
        title=payload.title,
        slug=payload.slug,
        short_description=payload.short_description,
        detailed_description=payload.detailed_description,
        country=payload.country,
        state=payload.state,
        city=payload.city,
        locality=payload.locality,
        location_name=payload.location_name,
        address_or_meeting_point=payload.address_or_meeting_point,
        geographic_coverage=payload.geographic_coverage,
        location_precision=payload.location_precision,
        latitude=payload.latitude,
        longitude=payload.longitude,
        interest_tags=payload.interest_tags,
        experience_type=payload.experience_type.value,
        offering_type=payload.offering_type.value,
        schedule_summary=payload.schedule_summary,
        operating_days=payload.operating_days,
        event_start_at=payload.event_start_at,
        event_end_at=payload.event_end_at,
        validity_start_at=payload.validity_start_at,
        validity_end_at=payload.validity_end_at,
        provider_id=payload.provider_id,
        estimated_cost_min_minor=payload.estimated_cost_min_minor,
        estimated_cost_max_minor=payload.estimated_cost_max_minor,
        currency=payload.currency.upper(),
        cost_basis=payload.cost_basis.value,
        cost_type=payload.cost_type.value,
        entry_fee_minor=payload.entry_fee_minor,
        equipment_fee_minor=payload.equipment_fee_minor,
        booking_fee_minor=payload.booking_fee_minor,
        estimated_transport_cost_minor=payload.estimated_transport_cost_minor,
        cost_inclusions=payload.cost_inclusions,
        cost_exclusions=payload.cost_exclusions,
        pricing_verified_at=payload.pricing_verified_at,
        pricing_source=payload.pricing_source,
        pricing_confidence=payload.pricing_confidence.value if payload.pricing_confidence else None,
        estimated_duration_minutes=payload.estimated_duration_minutes,
        duration_max_minutes=payload.duration_max_minutes,
        preparation_minutes=payload.preparation_minutes,
        estimated_travel_duration_minutes=payload.estimated_travel_duration_minutes,
        travel_duration_assumptions=payload.travel_duration_assumptions,
        difficulty=payload.difficulty.value if payload.difficulty else None,
        suitable_companions=payload.suitable_companions,
        age_min=payload.age_min,
        age_max=payload.age_max,
        age_suitability_confirmed=payload.age_suitability_confirmed,
        accessibility_confirmed=payload.accessibility_confirmed,
        fitness_requirements=payload.fitness_requirements,
        indoor_outdoor=payload.indoor_outdoor.value if payload.indoor_outdoor else None,
        weather_sensitive=payload.weather_sensitive,
        transport_options=payload.transport_options,
        best_time_to_visit=payload.best_time_to_visit,
        seasonality=payload.seasonality,
        opening_hours=payload.opening_hours,
        access_restrictions=payload.access_restrictions,
        safety_information=payload.safety_information,
        safety_precautions=payload.safety_precautions,
        accessibility_information=payload.accessibility_information,
        how_to_reach=payload.how_to_reach,
        public_transport_guidance=payload.public_transport_guidance,
        parking_info=payload.parking_info,
        what_to_carry=payload.what_to_carry,
        preparation_instructions=payload.preparation_instructions,
        diy_instructions=payload.diy_instructions,
        booking_instructions=payload.booking_instructions,
        cancellation_policy=payload.cancellation_policy,
        external_booking_links=payload.external_booking_links,
        risk_level=risk_level,
        verification_status=VerificationStatus.PENDING.value,
        publication_status=PublicationStatus.DRAFT.value,
        verification_scope=payload.verification_scope,
        verification_notes=payload.verification_notes,
        evidence_confidence=payload.evidence_confidence.value
        if payload.evidence_confidence
        else None,
    )
    db.add(exp)
    db.flush()

    db.add(
        ExperienceCategory(
            experience_id=exp.id,
            category_id=cat_by_slug[payload.primary_category_slug].id,
            is_primary=True,
        )
    )
    for sec_slug in dict.fromkeys(payload.secondary_category_slugs):
        if sec_slug != payload.primary_category_slug and sec_slug in cat_by_slug:
            db.add(
                ExperienceCategory(
                    experience_id=exp.id,
                    category_id=cat_by_slug[sec_slug].id,
                    is_primary=False,
                )
            )

    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_created",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"slug": exp.slug, "risk_level": exp.risk_level},
        )
    )
    return exp


def create_admin_experience(
    db: Session, *, payload: AdminExperienceWriteRequest, actor: User
) -> AdminExperienceDetail:
    exp = _create_experience_record(db, payload=payload, actor=actor)
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def get_admin_experience(db: Session, *, experience_id: UUID) -> AdminExperienceDetail:
    return _to_detail(_load_admin_experience(db, experience_id))


def patch_admin_experience(
    db: Session, *, experience_id: UUID, payload: AdminExperiencePatchRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    updates = payload.model_dump(exclude_unset=True)
    for key, val in updates.items():
        if hasattr(val, "value"):
            updates[key] = val.value

    material_changed = detect_material_changes(exp, updates)
    prev_ver = exp.verification_status
    prev_pub = exp.publication_status

    for key, val in updates.items():
        setattr(exp, key, val)

    if material_changed and (
        prev_ver == VerificationStatus.VERIFIED.value
        or prev_pub == PublicationStatus.PUBLISHED.value
    ):
        exp.verification_status = VerificationStatus.NEEDS_REVIEW.value
        exp.publication_status = PublicationStatus.REVIEW_REQUIRED.value
        db.add(
            ExperienceReview(
                experience_id=exp.id,
                reviewer_user_id=actor.id,
                decision=ReviewDecision.REVERIFY_TRIGGERED.value,
                reason=f"Material fields changed: {', '.join(material_changed)}",
                evidence_references=[],
                previous_verification_status=prev_ver,
                new_verification_status=exp.verification_status,
                previous_publication_status=prev_pub,
                new_publication_status=exp.publication_status,
            )
        )

    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_updated",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"material_changed": material_changed},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def add_experience_source(
    db: Session, *, experience_id: UUID, payload: AdminSourceCreateRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    source = ExperienceSource(
        experience_id=exp.id,
        source_type=payload.source_type.value,
        source_title=payload.source_title,
        source_url=payload.source_url,
        notes=payload.notes,
        observed_at=payload.observed_at or datetime.now(UTC),
        verified_at=payload.verified_at,
        is_confidential=payload.is_confidential,
    )
    db.add(source)
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.source_added",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"source_type": payload.source_type.value},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def submit_experience_for_review(
    db: Session, *, experience_id: UUID, payload: AdminActionReasonRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    prev_ver = exp.verification_status
    prev_pub = exp.publication_status
    exp.publication_status = PublicationStatus.REVIEW_REQUIRED.value
    if exp.verification_status == VerificationStatus.REJECTED.value:
        exp.verification_status = VerificationStatus.NEEDS_REVIEW.value

    db.add(
        ExperienceReview(
            experience_id=exp.id,
            reviewer_user_id=actor.id,
            decision=ReviewDecision.SUBMIT_REVIEW.value,
            reason=payload.reason,
            evidence_references=[],
            previous_verification_status=prev_ver,
            new_verification_status=exp.verification_status,
            previous_publication_status=prev_pub,
            new_publication_status=exp.publication_status,
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def review_experience(
    db: Session, *, experience_id: UUID, payload: AdminReviewDecisionRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    prev_ver = exp.verification_status
    prev_pub = exp.publication_status
    now = datetime.now(UTC)

    if payload.decision == "APPROVE_VERIFY":
        if not exp.sources and not payload.evidence_references:
            raise AppError(
                message=(
                    "Evidence-based verification requires at least one source or "
                    "evidence reference."
                ),
                code="verification_evidence_required",
                status_code=422,
            )
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.VERIFIED.value
        exp.last_verified_at = now
        exp.verified_by_user_id = actor.id
        exp.verification_scope = payload.verification_scope or exp.verification_scope
        exp.evidence_confidence = payload.evidence_confidence.value
        exp.next_review_at = now + timedelta(days=90)
    elif payload.decision == "REQUEST_CHANGES":
        exp.verification_status = VerificationStatus.NEEDS_REVIEW.value
        exp.publication_status = PublicationStatus.DRAFT.value
    else:
        exp.verification_status = VerificationStatus.REJECTED.value
        exp.publication_status = PublicationStatus.REJECTED.value

    db.add(
        ExperienceReview(
            experience_id=exp.id,
            reviewer_user_id=actor.id,
            decision=payload.decision,
            reason=payload.reason,
            evidence_references=payload.evidence_references,
            previous_verification_status=prev_ver,
            new_verification_status=exp.verification_status,
            previous_publication_status=prev_pub,
            new_publication_status=exp.publication_status,
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type=f"admin.experience_review.{payload.decision.lower()}",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"reason": payload.reason},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def publish_experience(
    db: Session, *, experience_id: UUID, payload: AdminActionReasonRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    blockers = get_publication_blockers(exp)
    if blockers:
        raise AppError(
            message="Experience cannot be published until all verification blockers are resolved.",
            code="publication_blocked",
            status_code=422,
            details={"blockers": blockers},
        )
    prev_ver = exp.verification_status
    prev_pub = exp.publication_status
    exp.publication_status = PublicationStatus.PUBLISHED.value
    exp.publication_decision_reason = payload.reason

    db.add(
        ExperienceReview(
            experience_id=exp.id,
            reviewer_user_id=actor.id,
            decision=ReviewDecision.PUBLISH.value,
            reason=payload.reason,
            evidence_references=[],
            previous_verification_status=prev_ver,
            new_verification_status=exp.verification_status,
            previous_publication_status=prev_pub,
            new_publication_status=exp.publication_status,
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_published",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"reason": payload.reason},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def suspend_experience(
    db: Session, *, experience_id: UUID, payload: AdminActionReasonRequest, actor: User
) -> AdminExperienceDetail:
    exp = _load_admin_experience(db, experience_id)
    prev_ver = exp.verification_status
    prev_pub = exp.publication_status
    exp.is_suspended = True
    exp.publication_status = PublicationStatus.SUSPENDED.value
    exp.publication_decision_reason = payload.reason

    db.add(
        ExperienceReview(
            experience_id=exp.id,
            reviewer_user_id=actor.id,
            decision=ReviewDecision.SUSPEND.value,
            reason=payload.reason,
            evidence_references=[],
            previous_verification_status=prev_ver,
            new_verification_status=exp.verification_status,
            previous_publication_status=prev_pub,
            new_publication_status=exp.publication_status,
        )
    )
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_suspended",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"reason": payload.reason},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def list_providers(db: Session) -> list[AdminProviderResponse]:
    rows = db.scalars(select(Provider).order_by(Provider.name.asc())).all()
    return [
        AdminProviderResponse(
            id=p.id,
            name=p.name,
            website=p.website,
            public_contact=p.public_contact,
            external_reference=p.external_reference,
            eligibility_status=p.eligibility_status,
            verification_notes=p.verification_notes,
            created_at=p.created_at,
        )
        for p in rows
    ]


def create_provider(
    db: Session, *, payload: AdminProviderCreateRequest, actor: User
) -> AdminProviderResponse:
    provider = Provider(
        name=payload.name,
        website=payload.website,
        public_contact=payload.public_contact,
        external_reference=payload.external_reference,
        eligibility_status=payload.eligibility_status.value,
        verification_notes=payload.verification_notes,
    )
    db.add(provider)
    db.flush()
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.provider_created",
            target_entity="providers",
            target_id=str(provider.id),
            metadata_json={"eligibility_status": provider.eligibility_status},
        )
    )
    db.commit()
    db.refresh(provider)
    return AdminProviderResponse(
        id=provider.id,
        name=provider.name,
        website=provider.website,
        public_contact=provider.public_contact,
        external_reference=provider.external_reference,
        eligibility_status=provider.eligibility_status,
        verification_notes=provider.verification_notes,
        created_at=provider.created_at,
    )


def import_experiences(
    db: Session, *, payload: AdminImportRequest, actor: User
) -> AdminImportResponse:
    raw_rows: list[dict[str, object]] = []
    if payload.format == "json":
        raw_rows = payload.records or []
    else:
        if not payload.csv_text:
            raise AppError(
                message="csv_text is required when format is 'csv'.",
                code="invalid_import_payload",
                status_code=422,
            )
        reader = csv.DictReader(io.StringIO(payload.csv_text))
        for row in reader:
            cleaned: dict[str, object] = dict(row)
            for list_field in ("suitable_companions", "transport_options", "interest_tags"):
                if isinstance(cleaned.get(list_field), str):
                    cleaned[list_field] = [
                        x.strip() for x in str(cleaned[list_field]).split("|") if x.strip()
                    ]
            for opt_num in ("estimated_duration_minutes", "estimated_cost_max_minor"):
                if cleaned.get(opt_num) == "":
                    cleaned[opt_num] = None
            raw_rows.append(cleaned)

    errors: list[AdminImportRowError] = []
    created_slugs: list[str] = []
    skipped_duplicates = 0
    seen_slugs_in_batch: set[str] = set()

    existing_slugs = set(db.scalars(select(Experience.slug)).all())
    valid_categories = set(db.scalars(select(Category.slug)).all())

    for idx, raw in enumerate(raw_rows):
        slug_val = str(raw.get("slug", "")).strip() or None
        try:
            item = AdminExperienceWriteRequest.model_validate(raw)
        except ValidationError as exc:
            errors.append(
                AdminImportRowError(
                    row_index=idx,
                    slug=slug_val,
                    error="; ".join(e["msg"] for e in exc.errors()),
                )
            )
            continue

        if item.primary_category_slug not in valid_categories:
            errors.append(
                AdminImportRowError(
                    row_index=idx,
                    slug=item.slug,
                    error=f"Unknown primary_category_slug '{item.primary_category_slug}'.",
                )
            )
            continue

        if item.slug in existing_slugs or item.slug in seen_slugs_in_batch:
            skipped_duplicates += 1
            continue

        seen_slugs_in_batch.add(item.slug)
        created_slugs.append(item.slug)
        if not payload.dry_run:
            _create_experience_record(db, payload=item, actor=actor)

    if not payload.dry_run:
        db.commit()

    return AdminImportResponse(
        dry_run=payload.dry_run,
        total_rows=len(raw_rows),
        created_count=len(created_slugs),
        skipped_duplicates=skipped_duplicates,
        error_count=len(errors),
        errors=errors,
        created_slugs=created_slugs,
    )


def upload_experience_media(
    db: Session,
    *,
    experience_id: UUID,
    raw_bytes: bytes,
    original_filename: str | None,
    alt_text: str,
    caption: str | None,
    creator_name: str | None,
    source_url: str | None,
    attribution_text: str | None,
    license_name: str | None,
    is_primary: bool,
    actor: User,
) -> AdminExperienceDetail:
    """Validate, store, and attach a public catalogue image to an experience."""
    exp = _load_admin_experience(db, experience_id)
    cleaned_alt = alt_text.strip()
    if len(cleaned_alt) < 3:
        raise AppError(
            message="Alternative text must be at least 3 characters.",
            code="invalid_alt_text",
            status_code=422,
        )

    stored = validate_and_store_public_image(
        experience_slug=exp.slug,
        original_filename=original_filename,
        raw_bytes=raw_bytes,
    )

    if is_primary:
        for existing in exp.media_items:
            existing.is_primary = False

    next_order = max((m.display_order for m in exp.media_items), default=-1) + 1
    media = ExperienceMedia(
        experience_id=exp.id,
        media_type="IMAGE",
        url=stored.public_url,
        alt_text=cleaned_alt[:300],
        caption=caption.strip()[:300] if caption and caption.strip() else None,
        creator_name=creator_name.strip()[:200] if creator_name and creator_name.strip() else None,
        source_url=source_url.strip()[:500] if source_url and source_url.strip() else None,
        attribution_text=(
            attribution_text.strip()[:300]
            if attribution_text and attribution_text.strip()
            else None
        ),
        license_name=license_name.strip()[:120] if license_name and license_name.strip() else None,
        width=stored.width,
        height=stored.height,
        publication_status="PUBLISHED",
        verification_status="VERIFIED",
        storage_backend=stored.storage_backend,
        visibility="PUBLIC_CATALOGUE",
        display_order=next_order,
        is_primary=is_primary or not exp.media_items,
    )
    db.add(media)
    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_media_uploaded",
            target_entity="experiences",
            target_id=str(exp.id),
            metadata_json={"url": stored.public_url, "is_primary": media.is_primary},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def patch_experience_media(
    db: Session,
    *,
    experience_id: UUID,
    media_id: UUID,
    payload: AdminMediaPatchRequest,
    actor: User,
) -> AdminExperienceDetail:
    """Update alt text, attribution, publication status, or cover designation for media."""
    exp = _load_admin_experience(db, experience_id)
    target = next((m for m in exp.media_items if m.id == media_id), None)
    if target is None:
        raise ResourceNotFoundError(message="Experience media not found.")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("is_primary") is True:
        for existing in exp.media_items:
            existing.is_primary = existing.id == target.id

    for key, val in updates.items():
        if key != "is_primary" or val is False:
            setattr(target, key, val)

    db.add(
        AuditEvent(
            actor_user_id=actor.id,
            actor_type=AuditActorType.ADMIN.value,
            event_type="admin.experience_media_updated",
            target_entity="experience_media",
            target_id=str(target.id),
            metadata_json={"fields": sorted(updates.keys())},
        )
    )
    db.commit()
    db.expire_all()
    return _to_detail(_load_admin_experience(db, exp.id))


def list_catalogue_gaps(db: Session) -> dict[str, object]:
    """Return aggregate verified category counts and privacy-preserving unmet activity demand."""
    from collections import Counter

    from app.core.database import bind_rls_context
    from app.models.discovery import DiscoveryAnalyticsEvent

    bind_rls_context(db, auth_bootstrap=True)

    cats = db.scalars(select(Category).order_by(Category.display_order)).all()
    pub_exps = db.scalars(
        select(Experience)
        .options(selectinload(Experience.category_links))
        .where(Experience.publication_status == PublicationStatus.PUBLISHED.value)
    ).all()
    cat_counts: Counter[str] = Counter()
    for exp in pub_exps:
        for lk in exp.category_links:
            if lk.is_primary:
                cat_counts[lk.category.slug] += 1

    events = db.scalars(select(DiscoveryAnalyticsEvent)).all()
    activity_gaps: Counter[str] = Counter()
    category_gaps: Counter[str] = Counter()
    for ev in events:
        meta = ev.metadata_json or {}
        if meta.get("exact_match_available") is False:
            gap_act = meta.get("activity_gap")
            if isinstance(gap_act, str) and gap_act:
                activity_gaps[gap_act] += 1
            for rc in meta.get("requested_categories") or []:
                if isinstance(rc, str) and rc:
                    category_gaps[rc] += 1

    return {
        "total_published": len(pub_exps),
        "category_coverage": [
            {
                "slug": c.slug,
                "name": c.name,
                "published_primary_count": cat_counts.get(c.slug, 0),
                "unmet_demand_count": category_gaps.get(c.slug, 0),
            }
            for c in cats
        ],
        "unmet_activity_demand": [
            {"activity": act, "request_count": cnt} for act, cnt in activity_gaps.most_common(25)
        ],
    }

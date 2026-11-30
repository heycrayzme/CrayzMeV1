"""Catalogue query service enforcing strict publication and verification gates."""

from datetime import UTC, datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ResourceNotFoundError
from app.discovery.eligibility import is_dev_approval_runtime_allowed
from app.models.catalogue import Category, Experience, ExperienceCategory, Provider
from app.models.enums import (
    ExperienceType,
    InformationReportStatus,
    ProviderEligibilityStatus,
    PublicationStatus,
    RiskLevel,
    VerificationStatus,
)
from app.models.governance import InformationReport
from app.models.users import User
from app.schemas.categories import CategoryListResponse, CategoryPublic
from app.schemas.experiences import (
    ExperienceCategoryRef,
    ExperienceDetail,
    ExperienceMediaPublic,
    ExperienceProviderPublic,
    ExperienceReportRequest,
    ExperienceReportResponse,
    ExperienceSourcePublic,
    ExperienceSummary,
)


def _eligible_experience_filters(*, now: datetime | None = None) -> tuple[object, ...]:
    """Centralized catalogue visibility filter matching discovery eligibility policy."""
    ref_now = now or datetime.now(UTC)
    dev_allowed = is_dev_approval_runtime_allowed()
    ver_cond = and_(
        Experience.verification_status == VerificationStatus.VERIFIED.value,
        Experience.last_verified_at.is_not(None),
    )
    if dev_allowed:
        ver_cond = or_(
            ver_cond,
            and_(
                Experience.is_dev_approved.is_(True),
                Experience.dev_approved_at.is_not(None),
            ),
        )
    provider_cond = or_(
        Experience.experience_type == ExperienceType.DIY.value,
        Experience.provider.has(
            Provider.eligibility_status == ProviderEligibilityStatus.ELIGIBLE.value
        ),
    )
    if dev_allowed:
        provider_cond = or_(provider_cond, Experience.is_dev_approved.is_(True))
    return (
        Experience.publication_status == PublicationStatus.PUBLISHED.value,
        ver_cond,
        Experience.is_suspended.is_(False),
        Experience.risk_level != RiskLevel.RESTRICTED.value,
        or_(Experience.validity_end_at.is_(None), Experience.validity_end_at >= ref_now),
        or_(Experience.event_end_at.is_(None), Experience.event_end_at >= ref_now),
        provider_cond,
    )


def list_active_categories(db: Session) -> CategoryListResponse:
    """Return active categories ordered for consumer display with verified counts."""
    published_count_subq = (
        select(
            ExperienceCategory.category_id.label("category_id"),
            func.count(Experience.id).label("exp_count"),
        )
        .join(Experience, Experience.id == ExperienceCategory.experience_id)
        .where(*_eligible_experience_filters())
        .group_by(ExperienceCategory.category_id)
        .subquery()
    )

    stmt = (
        select(
            Category,
            func.coalesce(published_count_subq.c.exp_count, 0).label("published_count"),
        )
        .outerjoin(published_count_subq, Category.id == published_count_subq.c.category_id)
        .where(Category.is_active.is_(True))
        .order_by(Category.display_order.asc(), Category.name.asc())
    )

    rows = db.execute(stmt).all()
    items = [
        CategoryPublic(
            id=cat.id,
            slug=cat.slug,
            name=cat.name,
            description=cat.description,
            icon_name=cat.icon_name,
            display_order=cat.display_order,
            published_experience_count=int(published_count),
        )
        for cat, published_count in rows
    ]
    return CategoryListResponse(items=items, total_items=len(items))


def _map_media(experience: Experience) -> list[ExperienceMediaPublic]:
    ordered = sorted(
        (
            m
            for m in experience.media_items
            if m.publication_status == "PUBLISHED" and m.visibility == "PUBLIC_CATALOGUE"
        ),
        key=lambda m: (not m.is_primary, m.display_order),
    )
    return [
        ExperienceMediaPublic(
            media_type=item.media_type,
            url=item.url,
            alt_text=item.alt_text,
            caption=item.caption,
            creator_name=item.creator_name,
            source_url=item.source_url,
            attribution_text=item.attribution_text,
            license_name=item.license_name,
            width=item.width,
            height=item.height,
            is_primary=item.is_primary,
        )
        for item in ordered
    ]


def _map_categories(experience: Experience) -> list[ExperienceCategoryRef]:
    ordered = sorted(
        experience.category_links,
        key=lambda link: (not link.is_primary, link.category.display_order, link.category.name),
    )
    return [
        ExperienceCategoryRef(
            slug=link.category.slug,
            name=link.category.name,
            is_primary=link.is_primary,
        )
        for link in ordered
        if link.category.is_active
    ]


def _to_summary(experience: Experience) -> ExperienceSummary:
    media_items = _map_media(experience)
    effective_verified_at = experience.last_verified_at or experience.dev_approved_at
    assert effective_verified_at is not None
    return ExperienceSummary(
        id=experience.id,
        slug=experience.slug,
        title=experience.title,
        short_description=experience.short_description,
        city=experience.city,
        state=experience.state,
        country=experience.country,
        locality=experience.locality,
        location_name=experience.location_name,
        experience_type=experience.experience_type,
        offering_type=experience.offering_type,
        estimated_cost_min_minor=experience.estimated_cost_min_minor,
        estimated_cost_max_minor=experience.estimated_cost_max_minor,
        currency=experience.currency,
        cost_basis=experience.cost_basis,
        cost_type=experience.cost_type,
        estimated_duration_minutes=experience.estimated_duration_minutes,
        duration_max_minutes=experience.duration_max_minutes,
        difficulty=experience.difficulty,
        suitable_companions=list(experience.suitable_companions),
        categories=_map_categories(experience),
        primary_media=media_items[0] if media_items else None,
        last_verified_at=experience.last_verified_at or experience.dev_approved_at,
    )


def _to_detail(experience: Experience) -> ExperienceDetail:
    summary = _to_summary(experience)
    media_items = _map_media(experience)
    provider_public = (
        ExperienceProviderPublic(
            name=experience.provider.name,
            website=experience.provider.website,
            public_contact=experience.provider.public_contact,
            eligibility_status=experience.provider.eligibility_status,
        )
        if experience.provider
        and experience.experience_type in {ExperienceType.HOSTED.value, ExperienceType.BOTH.value}
        else None
    )
    public_sources = [
        ExperienceSourcePublic(
            source_type=s.source_type,
            source_title=s.source_title,
            source_url=s.source_url,
            observed_at=s.observed_at,
            verified_at=s.verified_at,
        )
        for s in experience.sources
        if not s.is_confidential
    ]
    return ExperienceDetail(
        **summary.model_dump(),
        detailed_description=experience.detailed_description,
        address_or_meeting_point=experience.address_or_meeting_point,
        latitude=experience.latitude,
        longitude=experience.longitude,
        schedule_summary=experience.schedule_summary,
        operating_days=list(experience.operating_days),
        event_start_at=experience.event_start_at,
        event_end_at=experience.event_end_at,
        entry_fee_minor=experience.entry_fee_minor,
        equipment_fee_minor=experience.equipment_fee_minor,
        booking_fee_minor=experience.booking_fee_minor,
        estimated_transport_cost_minor=experience.estimated_transport_cost_minor,
        cost_inclusions=list(experience.cost_inclusions),
        cost_exclusions=list(experience.cost_exclusions),
        pricing_verified_at=experience.pricing_verified_at,
        pricing_source=experience.pricing_source,
        pricing_confidence=experience.pricing_confidence,
        estimated_travel_duration_minutes=experience.estimated_travel_duration_minutes,
        travel_duration_assumptions=experience.travel_duration_assumptions,
        transport_options=list(experience.transport_options),
        best_time_to_visit=experience.best_time_to_visit,
        seasonality=experience.seasonality,
        opening_hours=(
            {"summary": experience.opening_hours}
            if isinstance(experience.opening_hours, str)
            else experience.opening_hours
        ),
        access_restrictions=experience.access_restrictions,
        safety_information=experience.safety_information,
        safety_precautions=experience.safety_precautions,
        accessibility_information=experience.accessibility_information,
        accessibility_confirmed=experience.accessibility_confirmed,
        age_min=experience.age_min,
        age_max=experience.age_max,
        age_suitability_confirmed=experience.age_suitability_confirmed,
        fitness_requirements=experience.fitness_requirements,
        indoor_outdoor=experience.indoor_outdoor,
        weather_sensitive=experience.weather_sensitive,
        how_to_reach=experience.how_to_reach,
        public_transport_guidance=experience.public_transport_guidance,
        parking_info=experience.parking_info,
        what_to_carry=list(experience.what_to_carry),
        preparation_instructions=experience.preparation_instructions,
        diy_instructions=experience.diy_instructions,
        booking_instructions=experience.booking_instructions,
        cancellation_policy=experience.cancellation_policy,
        external_booking_links=list(experience.external_booking_links),
        risk_level=experience.risk_level,
        verification_scope=experience.verification_scope,
        evidence_confidence=experience.evidence_confidence,
        provider=provider_public,
        sources=public_sources,
        media_attribution=list(experience.media_attribution),
        media_items=media_items,
    )


def get_published_experience_by_slug(db: Session, slug: str) -> ExperienceDetail:
    """Retrieve a single publicly eligible experience by slug or raise 404."""
    stmt = (
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
            selectinload(Experience.provider),
            selectinload(Experience.sources),
        )
        .where(Experience.slug == slug, *_eligible_experience_filters())
    )
    experience = db.scalar(stmt)
    if experience is None:
        raise ResourceNotFoundError("Experience was not found.")
    return _to_detail(experience)


def submit_experience_information_report(
    db: Session,
    *,
    slug: str,
    payload: ExperienceReportRequest,
    user: User | None,
) -> ExperienceReportResponse:
    """Allow consumers to flag inaccurate hours, safety, access, or cost changes."""
    exp = db.scalar(
        select(Experience).where(Experience.slug == slug, *_eligible_experience_filters())
    )
    if exp is None:
        raise ResourceNotFoundError("Experience was not found.")

    report = InformationReport(
        experience_id=exp.id,
        reporter_user_id=user.id if user else None,
        report_type=payload.report_type.value,
        description=payload.description,
        status=InformationReportStatus.OPEN.value,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ExperienceReportResponse(
        id=report.id,
        report_type=report.report_type,
        status=report.status,
        message="Thank you. Your report has been queued for verification review.",
    )

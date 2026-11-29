"""Catalogue query service enforcing strict publication and verification gates."""

import math

from sqlalchemy import Select, and_, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ResourceNotFoundError
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.enums import PublicationStatus, VerificationStatus
from app.schemas.categories import CategoryListResponse, CategoryPublic
from app.schemas.common import PaginationMeta
from app.schemas.experiences import (
    ExperienceCategoryRef,
    ExperienceDetail,
    ExperienceListResponse,
    ExperienceMediaPublic,
    ExperienceSummary,
)


def _eligible_experience_filters() -> tuple[object, ...]:
    """Only verified, timestamped, published experiences are publicly visible."""
    return (
        Experience.publication_status == PublicationStatus.PUBLISHED.value,
        Experience.verification_status == VerificationStatus.VERIFIED.value,
        Experience.last_verified_at.is_not(None),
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
    ordered = sorted(experience.media_items, key=lambda m: (not m.is_primary, m.display_order))
    return [
        ExperienceMediaPublic(
            media_type=item.media_type,
            url=item.url,
            alt_text=item.alt_text,
            attribution_text=item.attribution_text,
            license_name=item.license_name,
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
    assert experience.last_verified_at is not None
    return ExperienceSummary(
        id=experience.id,
        slug=experience.slug,
        title=experience.title,
        short_description=experience.short_description,
        city=experience.city,
        state=experience.state,
        country=experience.country,
        location_name=experience.location_name,
        experience_type=experience.experience_type,
        estimated_cost_min_minor=experience.estimated_cost_min_minor,
        estimated_cost_max_minor=experience.estimated_cost_max_minor,
        currency=experience.currency,
        estimated_duration_minutes=experience.estimated_duration_minutes,
        difficulty=experience.difficulty,
        suitable_companions=list(experience.suitable_companions),
        categories=_map_categories(experience),
        primary_media=media_items[0] if media_items else None,
        last_verified_at=experience.last_verified_at,
    )


def _to_detail(experience: Experience) -> ExperienceDetail:
    summary = _to_summary(experience)
    media_items = _map_media(experience)
    return ExperienceDetail(
        **summary.model_dump(),
        detailed_description=experience.detailed_description,
        latitude=experience.latitude,
        longitude=experience.longitude,
        estimated_travel_duration_minutes=experience.estimated_travel_duration_minutes,
        travel_duration_assumptions=experience.travel_duration_assumptions,
        transport_options=list(experience.transport_options),
        best_time_to_visit=experience.best_time_to_visit,
        seasonality=experience.seasonality,
        opening_hours=experience.opening_hours,
        access_restrictions=experience.access_restrictions,
        safety_information=experience.safety_information,
        accessibility_information=experience.accessibility_information,
        diy_instructions=experience.diy_instructions,
        external_booking_links=list(experience.external_booking_links),
        media_attribution=list(experience.media_attribution),
        media_items=media_items,
    )


def _build_experience_base_stmt(
    *,
    category_slug: str | None,
    city: str | None,
    experience_type: str | None,
) -> Select[tuple[Experience]]:
    conditions: list[object] = list(_eligible_experience_filters())
    if city:
        conditions.append(func.lower(Experience.city) == city.strip().lower())
    if experience_type:
        conditions.append(Experience.experience_type == experience_type)

    stmt = select(Experience).where(and_(*conditions))

    if category_slug:
        stmt = (
            stmt.join(ExperienceCategory, ExperienceCategory.experience_id == Experience.id)
            .join(Category, Category.id == ExperienceCategory.category_id)
            .where(Category.slug == category_slug, Category.is_active.is_(True))
        )

    return stmt


def list_published_experiences(
    db: Session,
    *,
    page: int,
    page_size: int,
    category_slug: str | None = None,
    city: str | None = None,
    experience_type: str | None = None,
) -> ExperienceListResponse:
    """List paginated publicly eligible experiences with optional filters."""
    base_stmt = _build_experience_base_stmt(
        category_slug=category_slug,
        city=city,
        experience_type=experience_type,
    )

    count_stmt = select(func.count()).select_from(base_stmt.subquery())
    total_items = int(db.scalar(count_stmt) or 0)
    total_pages = math.ceil(total_items / page_size) if total_items > 0 else 0

    offset = (page - 1) * page_size
    items_stmt = (
        base_stmt.options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
        )
        .order_by(Experience.last_verified_at.desc(), Experience.title.asc())
        .offset(offset)
        .limit(page_size)
    )
    experiences = db.scalars(items_stmt).all()

    return ExperienceListResponse(
        items=[_to_summary(exp) for exp in experiences],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        ),
        applied_filters={
            "category": category_slug,
            "city": city,
            "experience_type": experience_type,
        },
    )


def get_published_experience_by_slug(db: Session, slug: str) -> ExperienceDetail:
    """Retrieve a single publicly eligible experience by slug or raise 404."""
    stmt = (
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
        )
        .where(Experience.slug == slug, *_eligible_experience_filters())
    )
    experience = db.scalar(stmt)
    if experience is None:
        raise ResourceNotFoundError("Experience was not found.")
    return _to_detail(experience)

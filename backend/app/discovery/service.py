"""Discovery orchestration: intent normalization, eligibility, 3-choice selection, analytics."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import bind_rls_context
from app.discovery.eligibility import evaluate_eligibility
from app.discovery.schemas import (
    DiscoveryAnalyticsEventRequest,
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    NormalizedIntentSummary,
    RecommendationCardPayload,
)
from app.discovery.scoring import SCORING_VERSION
from app.discovery.selector import select_three_choices
from app.models.catalogue import Experience, ExperienceCategory
from app.models.discovery import (
    DiscoveryAnalyticsEvent,
    DiscoveryRequest,
    Recommendation,
    UserExperienceSignal,
)
from app.models.enums import DiscoveryEventType, PublicationStatus, VerificationStatus
from app.models.journeys import ExperienceVisit
from app.models.users import User, UserPreference
from app.onboarding.personality_rules import PERSONALITY_DEFINITIONS
from app.schemas.experiences import ExperienceCategoryRef, ExperienceMediaPublic

_CLARIFICATION_MAP = {
    "BUDGET_EXCEEDED": "Increase your maximum budget or choose flexible budget.",
    "UNKNOWN_COST": (
        "Some experiences have unconfirmed pricing and were excluded from strict budget checks."
    ),
    "TIME_EXCEEDED": "Increase your available time to include longer or further experiences.",
    "DISTANCE_EXCEEDED": "Expand your maximum travel distance or try another starting locality.",
    "CATEGORY_UNAVAILABLE": "Explore a related category or remove strict category filters.",
    "ACCESSIBILITY_UNCONFIRMED": (
        "Accessibility has not yet been independently confirmed for remaining options."
    ),
    "FORMAT_MISMATCH": "Switch experience format to 'Both' to see both DIY and hosted options.",
    "COMPANION_INCOMPATIBLE": (
        "Adjust companion mode to see experiences suited for other group types."
    ),
    "EXPIRED_OFFERING": "Try another preferred date for active offerings.",
    "EXPIRED_EVENT": "Try another preferred date for active events.",
}


def _normalize_intent(
    db: Session,
    *,
    request: DiscoveryRecommendationRequest,
    user: User | None,
) -> tuple[NormalizedIntentSummary, tuple[str, ...]]:
    """Apply precedence: request > session > saved preferences > neutral defaults."""
    intent = request.intent
    sess = request.session_preferences
    saved: UserPreference | None = None
    if user is not None:
        saved = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))

    used_saved = False
    city = intent.starting_city
    if not city and sess and sess.starting_city:
        city = sess.starting_city
    elif not city and user and user.home_city:
        city = user.home_city
        used_saved = True
    city = city or "Bengaluru"

    # Learned affinities (soft ranking only, never hard filters)
    learned_cats: list[str] = []
    if user is not None:
        from app.models.discovery import UserInterestAffinity

        aff_rows = db.scalars(
            select(UserInterestAffinity)
            .where(UserInterestAffinity.user_id == user.id)
            .order_by(UserInterestAffinity.affinity_score.desc())
        ).all()
        learned_cats = [a.category_slug for a in aff_rows]
        if learned_cats:
            used_saved = True

    requested_categories = list(dict.fromkeys(intent.requested_categories))
    excluded_categories = list(dict.fromkeys(intent.excluded_categories))
    interests = list(dict.fromkeys(intent.interests))
    soft_interests = list(
        dict.fromkeys(
            [
                *(sess.preferred_categories if sess else []),
                *(saved.preferred_categories if saved else []),
                *learned_cats,
            ]
        )
    )
    if not interests and not requested_categories and soft_interests:
        interests = soft_interests
        used_saved = used_saved or bool(saved and saved.preferred_categories)

    # Hard constraints come ONLY from explicit current request (or explicit session overrides),
    # never silently promoted from saved onboarding answers.
    available_minutes = intent.available_minutes
    if available_minutes is None and sess and sess.preferred_duration_minutes:
        available_minutes = sess.preferred_duration_minutes

    budget_max_minor = intent.budget_max_minor
    if budget_max_minor is None and sess and sess.budget_max_minor is not None:
        budget_max_minor = sess.budget_max_minor

    companion_mode = intent.companion_mode
    if not companion_mode and sess and sess.preferred_companion_modes:
        cand_comp = sess.preferred_companion_modes[0]
        if cand_comp not in {"ANY", "FLEXIBLE", "OPEN"}:
            companion_mode = cand_comp

    transport_modes = list(intent.transport_modes)
    if not transport_modes and sess and sess.preferred_transport_modes:
        transport_modes = list(sess.preferred_transport_modes)

    experience_format = intent.experience_format
    if not experience_format and sess and sess.experience_format:
        experience_format = sess.experience_format

    novelty = intent.novelty_preference
    if not novelty:
        if sess and sess.exploration_preference:
            novelty = sess.exploration_preference
        elif saved and saved.exploration_preference:
            novelty = saved.exploration_preference
            used_saved = True
        else:
            novelty = "BALANCED"

    starting_locality = intent.starting_locality
    if starting_locality and starting_locality.strip().lower() in {
        "any",
        "any bengaluru area",
        "anywhere",
    }:
        starting_locality = None

    personality_cats: tuple[str, ...] = ()
    if user and user.crayz_personality_type:
        defn = next(
            (d for d in PERSONALITY_DEFINITIONS if d.id == user.crayz_personality_type), None
        )
        if defn:
            personality_cats = defn.suggested_categories

    return (
        NormalizedIntentSummary(
            starting_city=city,
            starting_locality=starting_locality,
            requested_categories=requested_categories,
            excluded_categories=excluded_categories,
            interests=interests,
            available_minutes=available_minutes,
            budget_max_minor=budget_max_minor,
            budget_scope=intent.budget_scope,
            companion_mode=companion_mode,
            transport_modes=transport_modes,
            max_distance_km=intent.max_distance_km,
            experience_format=experience_format,
            difficulty_preference=intent.difficulty_preference,
            indoor_outdoor_preference=intent.indoor_outdoor_preference,
            novelty_preference=novelty,
            preferred_date=intent.preferred_date,
            accessibility_required=intent.accessibility_required,
            age_of_youngest=intent.age_of_youngest,
            uses_saved_profile_defaults=used_saved,
            soft_budget_max_minor=saved.budget_max_minor if saved else None,
            soft_available_minutes=saved.preferred_duration_minutes if saved else None,
            soft_companion_modes=list(saved.preferred_companion_modes) if saved else [],
            soft_transport_modes=list(saved.preferred_transport) if saved else [],
            soft_experience_format=saved.preferred_experience_format if saved else None,
            soft_interests=soft_interests,
        ),
        personality_cats,
    )


def generate_recommendations(
    db: Session,
    *,
    request: DiscoveryRecommendationRequest,
    user: User | None,
) -> DiscoveryRecommendationResponse:
    """Run deterministic hard filtering, scoring, 3-choice selection, and demand logging."""
    if user is not None:
        bind_rls_context(db, user_id=user.id)
    else:
        bind_rls_context(db, session_key=request.session_key or "guest-default")

    norm_intent, personality_cats = _normalize_intent(db, request=request, user=user)

    excluded_ids: set[UUID] = set(request.intent.excluded_experience_ids)
    if user is not None and request.intent.exclude_completed:
        visited_ids = db.scalars(
            select(ExperienceVisit.experience_id).where(ExperienceVisit.user_id == user.id)
        ).all()
        excluded_ids.update(visited_ids)

    # Single eager-loaded query for published+verified records (avoids N+1)
    stmt = (
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
            selectinload(Experience.provider),
        )
        .where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.last_verified_at.is_not(None),
            Experience.is_suspended.is_(False),
        )
    )
    all_published = list(db.scalars(stmt).all())

    eligible, rejection_reasons = evaluate_eligibility(
        all_published,
        intent=norm_intent,
        excluded_ids=excluded_ids,
        strict_categories=True,
    )

    selected = select_three_choices(
        eligible,
        intent=norm_intent,
        personality_categories=personality_cats,
    )

    unfulfilled_codes: list[str] = []
    if len(selected) < 3:
        unfulfilled_codes = rejection_reasons[:4]
        if not selected and not unfulfilled_codes:
            unfulfilled_codes = ["NO_VERIFIED_EXPERIENCES"]
        elif len(selected) < 3 and "INSUFFICIENT_DIVERSE_OPTIONS" not in unfulfilled_codes:
            unfulfilled_codes.append("INSUFFICIENT_DIVERSE_OPTIONS")

    if len(selected) == 3:
        status_msg = "Here are 3 tailored CRAYZ recommendations for your outing."
    elif len(selected) > 0:
        noun = "experience" if len(selected) == 1 else "experiences"
        status_msg = (
            f"We found {len(selected)} verified {noun} matching your requirements. "
            "We could not find enough suitable options to fill all 3 slots."
        )
    else:
        status_msg = (
            "No verified experiences matched all of your current constraints. "
            "Adjust one or more constraints below to explore more options."
        )

    clarifications = [
        _CLARIFICATION_MAP[code] for code in unfulfilled_codes if code in _CLARIFICATION_MAP
    ]
    if not norm_intent.starting_locality and len(selected) < 3:
        clarifications.append(
            "Add your starting locality in Bengaluru for more accurate travel estimates."
        )

    # Persist discovery request & recommendations (never store raw accessibility notes)
    disc_req = DiscoveryRequest(
        user_id=user.id if user else None,
        session_key=None if user else (request.session_key or "guest-default"),
        city=norm_intent.starting_city,
        starting_locality=norm_intent.starting_locality,
        budget_max_minor=norm_intent.budget_max_minor,
        available_minutes=norm_intent.available_minutes,
        companion_mode=norm_intent.companion_mode,
        transport_preference=(
            norm_intent.transport_modes[0] if norm_intent.transport_modes else None
        ),
        experience_format=norm_intent.experience_format,
        strategy_version=SCORING_VERSION,
        recommendation_count=len(selected),
        unfulfilled_reason_codes=unfulfilled_codes,
        normalized_intent={
            "requested_categories": norm_intent.requested_categories,
            "interests": norm_intent.interests,
            "novelty_preference": norm_intent.novelty_preference,
            "accessibility_required": norm_intent.accessibility_required,
        },
        mood_tags=norm_intent.interests,
    )
    db.add(disc_req)
    db.flush()

    cards: list[RecommendationCardPayload] = []
    for pick in selected:
        cand = pick.scored.candidate
        exp = cand.experience
        ordered_cats = sorted(
            [link for link in exp.category_links if link.category.is_active],
            key=lambda lk: (not lk.is_primary, lk.category.display_order, lk.category.name),
        )
        cat_refs = [
            ExperienceCategoryRef(
                slug=lk.category.slug, name=lk.category.name, is_primary=lk.is_primary
            )
            for lk in ordered_cats
        ]
        primary_cat = next((c for c in cat_refs if c.is_primary), cat_refs[0] if cat_refs else None)
        ordered_media = sorted(
            (
                m
                for m in exp.media_items
                if m.publication_status == "PUBLISHED" and m.visibility == "PUBLIC_CATALOGUE"
            ),
            key=lambda m: (not m.is_primary, m.display_order),
        )
        primary_media = (
            ExperienceMediaPublic(
                media_type=ordered_media[0].media_type,
                url=ordered_media[0].url,
                alt_text=ordered_media[0].alt_text,
                caption=ordered_media[0].caption,
                creator_name=ordered_media[0].creator_name,
                source_url=ordered_media[0].source_url,
                attribution_text=ordered_media[0].attribution_text,
                license_name=ordered_media[0].license_name,
                width=ordered_media[0].width,
                height=ordered_media[0].height,
                is_primary=ordered_media[0].is_primary,
            )
            if ordered_media
            else None
        )

        db.add(
            Recommendation(
                discovery_request_id=disc_req.id,
                experience_id=exp.id,
                bucket=pick.bucket.value,
                rank_order=pick.rank_order,
                score=Decimal(str(pick.scored.score)),
                rationale=pick.explanation,
                explanation=pick.explanation,
                reason_codes=pick.scored.reason_codes,
                component_scores=pick.scored.components,
                limitations=list(cand.limitations),
            )
        )

        assert exp.last_verified_at is not None
        cards.append(
            RecommendationCardPayload(
                recommendation_type=pick.bucket,
                rank_order=pick.rank_order,
                experience_id=exp.id,
                slug=exp.slug,
                title=exp.title,
                short_description=exp.short_description,
                primary_category=primary_cat,
                categories=cat_refs,
                city=exp.city,
                locality=exp.locality,
                location_name=exp.location_name,
                estimated_cost_min_minor=exp.estimated_cost_min_minor,
                estimated_cost_max_minor=exp.estimated_cost_max_minor,
                currency=exp.currency,
                cost_basis=exp.cost_basis,
                cost_type=exp.cost_type,
                estimated_duration_minutes=exp.estimated_duration_minutes,
                duration_max_minutes=exp.duration_max_minutes,
                estimated_travel_duration_minutes=cand.travel_minutes,
                straight_line_distance_km=cand.distance_km,
                experience_type=exp.experience_type,
                offering_type=exp.offering_type,
                difficulty=exp.difficulty,
                suitable_companions=list(exp.suitable_companions),
                risk_level=exp.risk_level,
                last_verified_at=exp.last_verified_at,
                primary_media=primary_media,
                explanation=pick.explanation,
                reason_codes=pick.scored.reason_codes,
                limitations=list(cand.limitations),
                relevance_score=pick.scored.score,
            )
        )

    event_type = (
        DiscoveryEventType.RECOMMENDATION_GENERATED.value
        if len(cards) == 3
        else (
            DiscoveryEventType.INSUFFICIENT_RECOMMENDATIONS.value
            if len(cards) > 0
            else DiscoveryEventType.NO_MATCHING_EXPERIENCE.value
        )
    )
    db.add(
        DiscoveryAnalyticsEvent(
            discovery_request_id=disc_req.id,
            user_id=user.id if user else None,
            session_key=request.session_key,
            event_type=event_type,
            metadata_json={
                "recommendation_count": len(cards),
                "requested_categories": norm_intent.requested_categories,
                "unfulfilled_reason_codes": unfulfilled_codes,
                "strategy_version": SCORING_VERSION,
            },
        )
    )
    db.commit()

    return DiscoveryRecommendationResponse(
        discovery_request_id=disc_req.id,
        strategy_version=SCORING_VERSION,
        recommendation_count=len(cards),
        normalized_intent=norm_intent,
        recommendations=cards,
        unfulfilled_reason_codes=unfulfilled_codes,
        status_message=status_msg,
        suggested_clarifications=list(dict.fromkeys(clarifications)),
    )


def record_discovery_analytics_event(
    db: Session,
    *,
    payload: DiscoveryAnalyticsEventRequest,
    user: User | None,
) -> None:
    """Persist pseudonymous/aggregated discovery interaction event."""
    if user is not None:
        bind_rls_context(db, user_id=user.id)
        if (
            payload.event_type == DiscoveryEventType.EXPERIENCE_DETAIL_OPENED
            and payload.experience_id is not None
        ):
            db.add(
                UserExperienceSignal(
                    user_id=user.id,
                    experience_id=payload.experience_id,
                    signal_type="VIEWED",
                    metadata_json=payload.metadata,
                )
            )
    db.add(
        DiscoveryAnalyticsEvent(
            discovery_request_id=payload.discovery_request_id,
            user_id=user.id if user else None,
            session_key=payload.session_key,
            experience_id=payload.experience_id,
            event_type=payload.event_type.value,
            metadata_json=payload.metadata,
        )
    )
    db.commit()

"""Discovery orchestration: intent normalization, eligibility, 3-choice selection, analytics."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.analytics.events import emit_analytics_event
from app.core.database import bind_rls_context
from app.core.logging import correlation_id_ctx
from app.discovery.commerce import match_materials_and_products
from app.discovery.eligibility import evaluate_eligibility
from app.discovery.enablement import (
    build_cost_and_readiness,
    build_enablement_summary,
    infer_group_size,
    rank_mobility_options,
)
from app.discovery.hybrid_search import HybridCandidate, run_hybrid_retrieval
from app.discovery.innovations import (
    extract_ticketing_info,
    get_bengaluru_weather_context,
    get_cooled_down_experience_ids,
    record_experience_cooldown,
)
from app.discovery.live_validator import LiveEvaluationResult, evaluate_candidate_live_context
from app.discovery.pulse import get_pulse_summary
from app.discovery.schemas import (
    DiscoveryAnalyticsEventRequest,
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    GuestSessionClaimRequest,
    NormalizedIntentSummary,
    RecommendationCardPayload,
    RecommendationDismissRequest,
    RecommendationDisplayedRequest,
)
from app.discovery.scoring import SCORING_VERSION
from app.discovery.selector import ScoredCandidate, SelectedRecommendation, select_three_choices
from app.discovery.similarity import (
    SIMILARITY_MODEL_VERSION,
    SimilarityAssessment,
    compute_similarity_match,
)
from app.discovery.taxonomy import ADULT_RESTRICTED_ACTIVITIES
from app.discovery.temporal import (
    TemporalEligibilityResult,
    evaluate_temporal_eligibility,
    resolve_intended_date,
    strip_temporal_phrases,
)
from app.models.catalogue import Experience, ExperienceCategory
from app.models.discovery import (
    DiscoveryRequest,
    Recommendation,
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
    behavior_enabled = bool(saved.behavior_personalization_enabled) if saved else True
    learned_cats: list[str] = []
    user_excluded_cats: list[str] = []
    if user is not None:
        from app.models.discovery import UserInterestAffinity

        aff_rows = db.scalars(
            select(UserInterestAffinity)
            .where(UserInterestAffinity.user_id == user.id)
            .order_by(UserInterestAffinity.affinity_score.desc())
        ).all()
        for a in aff_rows:
            if a.excluded_by_user:
                user_excluded_cats.append(a.category_slug)
            elif behavior_enabled and float(a.affinity_score) >= 0.35:
                learned_cats.append(a.category_slug)
        if learned_cats:
            used_saved = True

    requested_categories = list(dict.fromkeys(intent.requested_categories))
    excluded_categories = list(
        dict.fromkeys(
            [
                *intent.excluded_categories,
                *[c for c in user_excluded_cats if c not in requested_categories],
                *(
                    [a for a in (saved.excluded_activities or []) if a not in requested_categories]
                    if saved
                    else []
                ),
            ]
        )
    )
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
    if (
        not interests
        and not requested_categories
        and not intent.requested_activities
        and not intent.understood_activity_label
        and soft_interests
    ):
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
            requested_activities=list(dict.fromkeys(intent.requested_activities)),
            understood_activity_label=intent.understood_activity_label,
            category_intent_strength=intent.category_intent_strength,
            excluded_categories=excluded_categories,
            motivations=list(dict.fromkeys(intent.motivations)),
            interests=interests,
            available_minutes=available_minutes,
            budget_max_minor=budget_max_minor,
            budget_is_hard=intent.budget_is_hard,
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

    from uuid import uuid4

    from app.discovery.guardrails import evaluate_intent_safety

    safety_hit = evaluate_intent_safety(request.intent)
    if safety_hit is not None:
        return DiscoveryRecommendationResponse(
            discovery_request_id=uuid4(),
            strategy_version=SCORING_VERSION,
            recommendation_strategy_version=f"{SCORING_VERSION}+{SIMILARITY_MODEL_VERSION}",
            match_summary_type="NONE",
            recommendation_count=0,
            normalized_intent=norm_intent,
            recommendations=[],
            unfulfilled_reason_codes=[safety_hit.code],
            status_message=safety_hit.reply,
            suggested_clarifications=[],
            requires_user_confirmation=False,
        )

    excluded_ids: set[UUID] = set(request.intent.excluded_experience_ids)
    cooldown_ids = get_cooled_down_experience_ids(
        db,
        user_id=user.id if user else None,
        session_key=None if user else (request.session_key or "guest-default"),
    )
    excluded_ids.update(cooldown_ids)
    weather_ctx = get_bengaluru_weather_context(norm_intent.preferred_date)
    if user is not None and request.intent.exclude_completed:
        visited_ids = db.scalars(
            select(ExperienceVisit.experience_id).where(
                ExperienceVisit.user_id == user.id,
                ExperienceVisit.is_corrected.is_(False),
            )
        ).all()
        excluded_ids.update(visited_ids)

    # Single eager-loaded query for published+verified (or dev-approved in dev) records
    from sqlalchemy import and_, or_

    from app.discovery.eligibility import is_dev_approval_runtime_allowed

    ver_filter = and_(
        Experience.verification_status == VerificationStatus.VERIFIED.value,
        Experience.last_verified_at.is_not(None),
    )
    if is_dev_approval_runtime_allowed():
        ver_filter = or_(
            ver_filter,
            and_(
                Experience.is_dev_approved.is_(True),
                Experience.dev_approved_at.is_not(None),
            ),
        )

    stmt = (
        select(Experience)
        .options(
            selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
            selectinload(Experience.media_items),
            selectinload(Experience.provider),
        )
        .where(
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            ver_filter,
            Experience.is_suspended.is_(False),
        )
    )
    all_published_raw = list(db.scalars(stmt).all())
    target_date = resolve_intended_date(
        request.intent.raw_query,
        preferred_date=norm_intent.preferred_date,
    )
    temporal_by_id: dict[UUID, TemporalEligibilityResult] = {}
    all_published: list[Experience] = []
    for exp_item in all_published_raw:
        t_res = evaluate_temporal_eligibility(db, exp_item, target_date=target_date)
        if t_res.is_eligible:
            temporal_by_id[exp_item.id] = t_res
            all_published.append(exp_item)

    from app.discovery.taxonomy import extract_theme_intent

    raw_q = strip_temporal_phrases(request.intent.raw_query or "").strip()
    is_broad_theme = bool(raw_q and extract_theme_intent(raw_q) is not None)
    hybrid_res = (
        run_hybrid_retrieval(db, raw_q, all_published)
        if raw_q and norm_intent.novelty_preference != "ADVENTUROUS" and not is_broad_theme
        else None
    )
    hybrid_by_id: dict[UUID, HybridCandidate] = (
        {c.experience.id: c for c in hybrid_res.candidates} if hybrid_res else {}
    )
    strong_dest_tiers = {"EXACT_NAME", "ALIAS", "PARTIAL_NAME", "PHONETIC_FUZZY"}
    has_dest_hits = any(c.match_tier in strong_dest_tiers for c in hybrid_by_id.values())

    conflict_detected: str | None = None
    has_adult_activity = any(
        a in ADULT_RESTRICTED_ACTIVITIES for a in norm_intent.requested_activities
    )
    has_family_context = norm_intent.companion_mode == "FAMILY" or (
        norm_intent.age_of_youngest is not None and norm_intent.age_of_youngest < 18
    )
    match_meta: dict[UUID, SimilarityAssessment] = {}
    if has_adult_activity and has_family_context:
        conflict_detected = "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY"
        eligible = []
        rejection_reasons = ["COMPANION_AGE_CONFLICT"]
        selected = []
    elif has_dest_hits and hybrid_res is not None:
        # Hybrid destination/phonetic/alias retrieval takes precedence over unknown activity tags,
        # while still enforcing every hard eligibility rule (budget, time, safety, companion, etc.).
        dest_pool = [c.experience for c in hybrid_res.candidates]
        eligible, rejection_reasons = evaluate_eligibility(
            dest_pool,
            intent=norm_intent,
            excluded_ids=excluded_ids,
            strict_categories=False,
            strict_budget=True,
        )
        elig_by_id = {c.experience.id: c for c in eligible}
        ordered_hybrid = [c for c in hybrid_res.candidates if c.experience.id in elig_by_id]
        from app.models.enums import RecommendationBucket

        buckets = [
            RecommendationBucket.SAFE_BET,
            RecommendationBucket.ADJACENT,
            RecommendationBucket.WILDCARD,
        ]
        selected = []
        for idx, hc in enumerate(ordered_hybrid[:3]):
            cand = elig_by_id[hc.experience.id]
            cand_cats = {
                lk.category.slug for lk in cand.experience.category_links if lk.category.is_active
            }
            primary_slug = next(
                (
                    lk.category.slug
                    for lk in cand.experience.category_links
                    if lk.is_primary and lk.category.is_active
                ),
                None,
            )
            scored = ScoredCandidate(
                candidate=cand,
                score=hc.final_score,
                components={"hybrid": hc.final_score},
                reason_codes=[f"HYBRID_{hc.match_tier}"],
                primary_category=primary_slug,
                all_categories=cand_cats,
            )
            selected.append(
                SelectedRecommendation(
                    bucket=buckets[idx],
                    rank_order=idx + 1,
                    scored=scored,
                    explanation=hc.explanation,
                )
            )
            if hc.match_tier in {"PHONETIC_FUZZY", "FTS", "GEO_COMPLEMENT"}:
                match_meta[cand.experience.id] = SimilarityAssessment(
                    score=hc.final_score,
                    match_type="CLOSEST",
                    matched_attributes=hc.strategies_hit,
                    explanation=hc.explanation,
                )
    else:
        eligible, rejection_reasons = evaluate_eligibility(
            all_published,
            intent=norm_intent,
            excluded_ids=excluded_ids,
            strict_categories=True,
            strict_budget=True,
        )
        selected = select_three_choices(
            eligible,
            intent=norm_intent,
            personality_categories=personality_cats,
        )

    # Stage 2 (CLOSEST) & Stage 3 (ALTERNATIVE) when < 3 exact matches and constraints are soft.
    can_broaden_cats = norm_intent.category_intent_strength != "HARD_REQUIREMENT"
    can_broaden_budget = not norm_intent.budget_is_hard
    if (
        not conflict_detected
        and not has_dest_hits
        and len(selected) < 3
        and (can_broaden_cats or can_broaden_budget)
    ):
        broad_eligible, broad_rejections = evaluate_eligibility(
            all_published,
            intent=norm_intent,
            excluded_ids=excluded_ids,
            strict_categories=not can_broaden_cats,
            strict_budget=not can_broaden_budget,
        )
        if not eligible and broad_rejections:
            rejection_reasons = broad_rejections
        picked_ids = {p.scored.candidate.experience.id for p in selected}
        remaining = [c for c in broad_eligible if c.experience.id not in picked_ids]

        sim_candidates: list[tuple[SimilarityAssessment, object]] = []
        for cand in remaining:
            exp_cats = {
                lk.category.slug for lk in cand.experience.category_links if lk.category.is_active
            }
            sim = compute_similarity_match(
                cand.experience,
                exp_cats,
                requested_categories=norm_intent.requested_categories,
                requested_activities=norm_intent.requested_activities,
                motivations=norm_intent.motivations,
                novelty_preference=norm_intent.novelty_preference,
            )
            if sim is not None:
                if (
                    norm_intent.requested_activities
                    and sim.match_type != "CLOSEST"
                    and sim.score < 0.45
                ):
                    continue
                sim_candidates.append((sim, cand))

        sim_candidates.sort(
            key=lambda pair: (
                pair[0].match_type != "CLOSEST",
                -pair[0].score,
                pair[1].experience.slug,
            )
        )
        if sim_candidates:
            from app.models.enums import RecommendationBucket

            used_buckets = {p.bucket for p in selected}
            avail_buckets = [
                b
                for b in (
                    RecommendationBucket.SAFE_BET,
                    RecommendationBucket.ADJACENT,
                    RecommendationBucket.WILDCARD,
                )
                if b not in used_buckets
            ]
            for sim, cand in sim_candidates[: 3 - len(selected)]:
                bucket = avail_buckets.pop(0)
                cand_cats = {
                    lk.category.slug
                    for lk in cand.experience.category_links
                    if lk.category.is_active
                }
                primary_slug = next(
                    (
                        lk.category.slug
                        for lk in cand.experience.category_links
                        if lk.is_primary and lk.category.is_active
                    ),
                    None,
                )
                scored = ScoredCandidate(
                    candidate=cand,
                    score=sim.score,
                    components={"similarity": sim.score},
                    reason_codes=[f"SIMILARITY_{sim.match_type}"],
                    primary_category=primary_slug,
                    all_categories=cand_cats,
                )
                selected.append(
                    SelectedRecommendation(
                        bucket=bucket,
                        rank_order=len(selected) + 1,
                        scored=scored,
                        explanation=sim.explanation,
                    )
                )
                match_meta[cand.experience.id] = sim

    # Live context validation & selective replacement (preserve unaffected slots)
    live_eval_by_id: dict[UUID, LiveEvaluationResult] = {}
    replacement_notices: list[str] = []
    unfulfilled_codes: list[str] = []
    if selected:
        final_selected: list[SelectedRecommendation] = []
        used_ids = {p.scored.candidate.experience.id for p in selected}
        fallback_pool = list(eligible)
        if len(fallback_pool) <= len(selected):
            extra_eligible, _ = evaluate_eligibility(
                all_published,
                intent=norm_intent,
                excluded_ids=excluded_ids,
                strict_categories=False,
                strict_budget=not norm_intent.budget_is_hard,
            )
            seen_fb = {c.experience.id for c in fallback_pool}
            for ec in extra_eligible:
                if ec.experience.id not in seen_fb:
                    fallback_pool.append(ec)
                    seen_fb.add(ec.experience.id)
        for idx, pick in enumerate(selected):
            exp = pick.scored.candidate.experience
            lv = evaluate_candidate_live_context(
                db,
                exp,
                target_date=target_date,
                raw_query=request.intent.raw_query,
                weather_ctx=weather_ctx,
            )
            if lv.outcome != "REPLACE":
                live_eval_by_id[exp.id] = lv
                final_selected.append(pick)
                continue

            # Selective replacement with bounded retries (max 5)
            replacement_notices.append(
                f"Replaced '{exp.title}': "
                f"{lv.replacement_reason or 'Live advisory or preference conflict.'}"
            )
            replaced = False
            retries = 0
            for rep_cand in fallback_pool:
                if retries >= 5:
                    break
                rep_exp = rep_cand.experience
                if rep_exp.id in used_ids or rep_exp.id in excluded_ids:
                    continue
                retries += 1
                rep_lv = evaluate_candidate_live_context(
                    db,
                    rep_exp,
                    target_date=target_date,
                    raw_query=request.intent.raw_query,
                    weather_ctx=weather_ctx,
                )
                if rep_lv.outcome == "REPLACE":
                    continue
                used_ids.add(rep_exp.id)
                live_eval_by_id[rep_exp.id] = rep_lv
                rep_cats = {
                    lk.category.slug for lk in rep_exp.category_links if lk.category.is_active
                }
                rep_primary = next(
                    (
                        lk.category.slug
                        for lk in rep_exp.category_links
                        if lk.is_primary and lk.category.is_active
                    ),
                    None,
                )
                rep_scored = ScoredCandidate(
                    candidate=rep_cand,
                    score=pick.scored.score,
                    components=pick.scored.components,
                    reason_codes=[*pick.scored.reason_codes, "LIVE_SELECTIVE_REPLACEMENT"],
                    primary_category=rep_primary,
                    all_categories=rep_cats,
                )
                final_selected.append(
                    SelectedRecommendation(
                        bucket=pick.bucket,
                        rank_order=idx + 1,
                        scored=rep_scored,
                        explanation=pick.explanation,
                    )
                )
                replaced = True
                break
            if not replaced:
                unfulfilled_codes.append("LIVE_REPLACEMENT_UNAVAILABLE")
        selected = final_selected

    exact_count = sum(1 for p in selected if p.scored.candidate.experience.id not in match_meta)
    closest_count = sum(
        1
        for p in selected
        if match_meta.get(p.scored.candidate.experience.id) is not None
        and match_meta[p.scored.candidate.experience.id].match_type == "CLOSEST"
    )
    alt_count = len(selected) - exact_count - closest_count

    if len(selected) == 0:
        match_summary_type = "NONE"
    elif exact_count == len(selected):
        match_summary_type = "EXACT"
    elif exact_count > 0:
        match_summary_type = "MIXED"
    elif closest_count > 0:
        match_summary_type = "CLOSEST"
    else:
        match_summary_type = "ALTERNATIVE"

    if exact_count < 3:
        for reason in rejection_reasons[:4]:
            if reason not in unfulfilled_codes:
                unfulfilled_codes.append(reason)
        if (
            len(selected) == 0
            and hybrid_res is not None
            and hybrid_res.unpublished_match_count > 0
            and "CATALOGUE_UNPUBLISHED_OR_PENDING" not in unfulfilled_codes
        ):
            unfulfilled_codes.insert(0, "CATALOGUE_UNPUBLISHED_OR_PENDING")
        if exact_count == 0 and not unfulfilled_codes:
            unfulfilled_codes = ["NO_VERIFIED_EXPERIENCES"]
        elif len(selected) < 3 and "INSUFFICIENT_DIVERSE_OPTIONS" not in unfulfilled_codes:
            unfulfilled_codes.append("INSUFFICIENT_DIVERSE_OPTIONS")

    suggested_changes: list[str] = []
    requires_confirmation = False
    if len(selected) == 0:
        requires_confirmation = True
        if (
            "BUDGET_EXCEEDED" in unfulfilled_codes or "UNKNOWN_COST" in unfulfilled_codes
        ) and norm_intent.budget_max_minor is not None:
            suggested_changes.append(
                "Increase your budget slightly or switch to a flexible budget."
            )
        if "TIME_EXCEEDED" in unfulfilled_codes and norm_intent.available_minutes is not None:
            suggested_changes.append("Allow a little more time for your outing.")
        if (
            "DISTANCE_EXCEEDED" in unfulfilled_codes or "LOCALITY_UNAVAILABLE" in unfulfilled_codes
        ) and norm_intent.starting_locality is not None:
            suggested_changes.append("Try broadening your starting locality or travel radius.")
        if "ACCESSIBILITY_UNCONFIRMED" in unfulfilled_codes:
            suggested_changes.append(
                "Keep accessibility required — currently no verified option confirms it."
            )
        if not suggested_changes:
            if norm_intent.understood_activity_label:
                suggested_changes.append(
                    f"Try exploring a related category or another activity instead of "
                    f"{norm_intent.understood_activity_label}."
                )
            elif norm_intent.requested_categories:
                suggested_changes.append(
                    "Try exploring another category or asking CRAYZ for a different activity."
                )
            else:
                suggested_changes.append(
                    "Try asking CRAYZ for a specific interest, mood, or activity in Bengaluru."
                )

    if conflict_detected == "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY":
        requires_confirmation = True
        suggested_changes = [
            "Switch companions to Friends, Partner, or Solo for this outing "
            "(keeping your budget and time limits).",
            "Choose a family-friendly food or local exploration experience instead.",
        ]
        status_msg = (
            "Pub and nightlife venues are typically age-restricted and not suited for family "
            "outings. Is this outing for friends, a partner, or solo instead?"
        )
    elif match_summary_type == "EXACT" and len(selected) == 3:
        status_msg = "Here are 3 tailored CRAYZ recommendations for your outing."
    elif match_summary_type in {"CLOSEST", "ALTERNATIVE", "MIXED"}:
        if exact_count == 0:
            status_msg = "These are the closest verified experiences to what you're looking for."
        else:
            alt_n = len(selected) - exact_count
            ex_noun = "match" if exact_count == 1 else "matches"
            alt_noun = "alternative" if alt_n == 1 else "alternatives"
            status_msg = f"Found {exact_count} exact {ex_noun} and {alt_n} {alt_noun}."
    elif len(selected) > 0:
        noun = "experience" if len(selected) == 1 else "experiences"
        status_msg = f"We found {len(selected)} verified {noun} matching your requirements."
    elif norm_intent.understood_activity_label:
        status_msg = (
            f"No verified {norm_intent.understood_activity_label} experiences "
            "are available right now."
        )
    else:
        status_msg = "No verified experiences match your current request right now."

    clarifications = [
        _CLARIFICATION_MAP[code] for code in unfulfilled_codes if code in _CLARIFICATION_MAP
    ]
    if not norm_intent.starting_locality and len(selected) < 3:
        clarifications.append(
            "Add your starting locality in Bengaluru for more accurate travel estimates."
        )

    # Persist discovery request & recommendations (never store raw accessibility notes)
    corr_id = correlation_id_ctx.get()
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
        correlation_id=corr_id if corr_id and corr_id != "-" else None,
        source_channel=getattr(request, "source_channel", "EXPLORE") or "EXPLORE",
        recommendation_count=len(selected),
        unfulfilled_reason_codes=unfulfilled_codes,
        normalized_intent={
            "requested_categories": norm_intent.requested_categories,
            "requested_activities": norm_intent.requested_activities,
            "motivations": norm_intent.motivations,
            "understood_activity_label": norm_intent.understood_activity_label,
            "max_distance_km": getattr(norm_intent, "max_distance_km", None),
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

        rec = Recommendation(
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
            similarity_model_version=SIMILARITY_MODEL_VERSION,
        )
        db.add(rec)
        db.flush()

        effective_verified_at = exp.last_verified_at or exp.dev_approved_at
        assert effective_verified_at is not None
        sim = match_meta.get(exp.id)
        unmatched_prefs: list[str] = []
        if sim is not None and norm_intent.requested_categories:
            unmatched_prefs = [
                f"Requested category '{c}' has no exact verified match"
                for c in norm_intent.requested_categories
                if c not in {cr.slug for cr in cat_refs}
            ]
        ticketing_url, ticketing_label, booking_links = extract_ticketing_info(exp)
        t_info = temporal_by_id.get(exp.id)
        lv_info = live_eval_by_id.get(exp.id)
        exp_materials, exp_products = match_materials_and_products(
            db,
            exp,
            target_date=target_date,
            budget_max_minor=norm_intent.budget_max_minor,
            age_of_youngest=norm_intent.age_of_youngest,
            raw_query=request.intent.raw_query,
        )
        grp_size = infer_group_size(norm_intent.companion_mode)
        mob_opts = rank_mobility_options(
            db,
            exp,
            origin_locality=norm_intent.starting_locality,
            distance_km=cand.distance_km,
            target_date=target_date,
            group_size=grp_size,
            budget_max_minor=norm_intent.budget_max_minor,
            weather_ctx=weather_ctx,
            accessibility_required=norm_intent.accessibility_required,
            live_advisories=list(lv_info.advisories) if lv_info else [],
        )
        cost_bd, readiness_chk = build_cost_and_readiness(
            exp,
            materials=exp_materials,
            products=exp_products,
            mobility_options=mob_opts,
            group_size=grp_size,
        )
        enable_sum = build_enablement_summary(
            exp,
            materials=exp_materials,
            products=exp_products,
            mobility_options=mob_opts,
            distance_km=cand.distance_km,
        )
        pulse_sum = get_pulse_summary(db, experience_id=exp.id, target_date_ist=target_date)
        item_limitations = list(cand.limitations)
        if weather_ctx.get("is_rainy") and getattr(exp, "weather_sensitive", False):
            item_limitations.append(
                f"Weather advisory: "
                f"{weather_ctx.get('weather_summary', 'Rain forecast in Bengaluru.')}"
            )
        if lv_info:
            for adv in lv_info.advisories:
                if adv.get("headline"):
                    item_limitations.append(str(adv["headline"]))
        merged_sources: list[dict[str, str]] = []
        seen_src: set[str] = set()
        for src in [
            *(t_info.source_urls if t_info else ()),
            *(lv_info.source_links if lv_info else ()),
        ]:
            u = src.get("url")
            if u and u not in seen_src:
                seen_src.add(u)
                merged_sources.append(src)
        cards.append(
            RecommendationCardPayload(
                recommendation_id=rec.id,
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
                last_verified_at=(
                    lv_info.verified_at
                    if lv_info and lv_info.verified_at
                    else effective_verified_at
                ),
                primary_media=primary_media,
                explanation=pick.explanation,
                match_type=sim.match_type if sim else "EXACT",
                matched_attributes=sim.matched_attributes if sim else [],
                unmatched_preferences=unmatched_prefs,
                match_explanation=sim.explanation if sim else None,
                reason_codes=pick.scored.reason_codes,
                limitations=list(dict.fromkeys(item_limitations)),
                relevance_score=pick.scored.score,
                ticketing_url=ticketing_url,
                ticketing_label=ticketing_label,
                external_booking_links=booking_links,
                applicable_dates=t_info.applicable_dates_label if t_info else None,
                live_validation_status=lv_info.live_validation_status if lv_info else "UNVERIFIED",
                live_advisories=list(lv_info.advisories) if lv_info else [],
                verification_sources=merged_sources,
                recommended_transport=lv_info.recommended_transport if lv_info else None,
                execution_mode=getattr(exp, "execution_mode", "IN_PERSON") or "IN_PERSON",
                supervision_required=bool(getattr(exp, "supervision_required", False)),
                materials=exp_materials,
                recommended_products=exp_products,
                mobility_options=mob_opts,
                cost_breakdown=cost_bd,
                readiness_checklist=readiness_chk,
                enablement_summary=enable_sum,
                pulse_summary=pulse_sum,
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
    budget_band = (
        "FREE"
        if norm_intent.budget_max_minor == 0
        else (
            "UNDER_500"
            if norm_intent.budget_max_minor is not None and norm_intent.budget_max_minor <= 50000
            else ("OVER_500" if norm_intent.budget_max_minor is not None else "FLEXIBLE")
        )
    )
    time_band = (
        "SHORT"
        if norm_intent.available_minutes is not None and norm_intent.available_minutes <= 90
        else ("HALF_DAY" if norm_intent.available_minutes is not None else "FLEXIBLE")
    )
    base_meta: dict[str, object] = {
        "recommendation_count": len(cards),
        "requested_categories": norm_intent.requested_categories,
        "requested_activities": norm_intent.requested_activities,
        "activity_gap": (
            norm_intent.requested_activities[0]
            if exact_count == 0 and norm_intent.requested_activities
            else None
        ),
        "motivations": norm_intent.motivations,
        "broad_locality": norm_intent.starting_locality,
        "budget_band": budget_band,
        "time_band": time_band,
        "exact_match_available": exact_count > 0,
        "closest_match_available": (closest_count + alt_count) > 0,
        "match_summary_type": match_summary_type,
        "conflict_detected": conflict_detected,
        "unfulfilled_reason_codes": unfulfilled_codes,
        "strategy_version": f"{SCORING_VERSION}+{SIMILARITY_MODEL_VERSION}",
    }
    emit_analytics_event(
        db,
        event_type=DiscoveryEventType.DISCOVERY_REQUESTED,
        discovery_request_id=disc_req.id,
        user_id=user.id if user else None,
        session_key=None if user else (request.session_key or "guest-default"),
        dedup_key=f"req:{disc_req.id}:requested",
        metadata=base_meta,
    )
    emit_analytics_event(
        db,
        event_type=event_type,
        discovery_request_id=disc_req.id,
        user_id=user.id if user else None,
        session_key=None if user else (request.session_key or "guest-default"),
        dedup_key=f"req:{disc_req.id}:{event_type}",
        metadata=base_meta,
    )
    if match_summary_type in {"CLOSEST", "ALTERNATIVE", "MIXED"}:
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.ALTERNATIVE_OFFERED,
            discovery_request_id=disc_req.id,
            user_id=user.id if user else None,
            session_key=None if user else (request.session_key or "guest-default"),
            dedup_key=f"req:{disc_req.id}:alt_offered",
            metadata=base_meta,
        )
    if clarifications or suggested_changes:
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.CONSTRAINT_CLARIFICATION_REQUESTED,
            discovery_request_id=disc_req.id,
            user_id=user.id if user else None,
            session_key=None if user else (request.session_key or "guest-default"),
            dedup_key=f"req:{disc_req.id}:clarification",
            metadata=base_meta,
        )
    if user is not None:
        from app.growth.attribution import mark_attribution_stage

        mark_attribution_stage(db, user_id=user.id, stage="FIRST_DISCOVERY")
    db.commit()

    return DiscoveryRecommendationResponse(
        discovery_request_id=disc_req.id,
        strategy_version=SCORING_VERSION,
        recommendation_strategy_version=f"{SCORING_VERSION}+{SIMILARITY_MODEL_VERSION}",
        match_summary_type=match_summary_type,
        recommendation_count=len(cards),
        normalized_intent=norm_intent,
        recommendations=cards,
        unfulfilled_reason_codes=unfulfilled_codes,
        status_message=status_msg,
        suggested_clarifications=list(dict.fromkeys(clarifications)),
        requires_user_confirmation=requires_confirmation,
        conflict_detected=conflict_detected,
        suggested_constraint_changes=suggested_changes,
        weather_context=weather_ctx,
        batch_urgency_note=(
            "Declined experiences are hidden for 21 days so your recommendations stay fresh "
            "and pressure-free."
        ),
        resolved_visit_date=target_date,
        replacement_notices=replacement_notices,
    )


def record_discovery_analytics_event(
    db: Session,
    *,
    payload: DiscoveryAnalyticsEventRequest,
    user: User | None,
) -> None:
    """Persist pseudonymous/aggregated discovery interaction event with deduplication."""
    if user is not None:
        bind_rls_context(db, user_id=user.id)
        if (
            payload.event_type
            in {
                DiscoveryEventType.EXPERIENCE_DETAIL_OPENED,
                DiscoveryEventType.RECOMMENDATION_VIEWED,
            }
            and payload.experience_id is not None
        ):
            from app.personal_intelligence.signals import record_learning_signal

            view_dedup = (
                f"view:{payload.discovery_request_id}:{payload.experience_id}"
                if payload.discovery_request_id
                else f"view:{payload.experience_id}:{datetime.now(UTC).date().isoformat()}"
            )
            record_learning_signal(
                db,
                user_id=user.id,
                experience_id=payload.experience_id,
                signal_type="VIEWED",
                dedup_key=view_dedup,
                signal_source="USER_ACTION",
                recommendation_id=payload.recommendation_id,
                metadata={"bucket": payload.metadata.get("bucket")} if payload.metadata else {},
            )
    elif payload.session_key:
        bind_rls_context(db, session_key=payload.session_key)

    emit_analytics_event(
        db,
        event_type=payload.event_type,
        discovery_request_id=payload.discovery_request_id,
        recommendation_id=payload.recommendation_id,
        user_id=user.id if user else None,
        session_key=None if user else payload.session_key,
        experience_id=payload.experience_id,
        dedup_key=payload.dedup_key,
        metadata=payload.metadata,
    )
    db.commit()


def mark_recommendations_displayed(
    db: Session,
    *,
    payload: RecommendationDisplayedRequest,
    user: User | None,
) -> None:
    """Mark generated recommendations as actually rendered/displayed in the UI."""
    if user is not None:
        bind_rls_context(db, user_id=user.id)
    elif payload.session_key:
        bind_rls_context(db, session_key=payload.session_key)
    else:
        bind_rls_context(db, session_key="guest-default")

    disc_req = db.scalar(
        select(DiscoveryRequest).where(DiscoveryRequest.id == payload.discovery_request_id)
    )
    if disc_req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Discovery request not found."
        )
    if user is not None and disc_req.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden.")

    recs = db.scalars(
        select(Recommendation).where(
            Recommendation.discovery_request_id == disc_req.id,
            Recommendation.id.in_(payload.recommendation_ids),
        )
    ).all()
    now = datetime.now(UTC)
    for rec in recs:
        if not rec.was_displayed:
            rec.was_displayed = True
            rec.displayed_at = now
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.RECOMMENDATION_DISPLAYED,
            discovery_request_id=disc_req.id,
            recommendation_id=rec.id,
            user_id=user.id if user else None,
            session_key=None if user else (payload.session_key or disc_req.session_key),
            experience_id=rec.experience_id,
            dedup_key=f"disp:{rec.id}",
            metadata={"bucket": rec.bucket, "rank_order": rec.rank_order},
        )
    db.commit()


def dismiss_recommendation(
    db: Session,
    *,
    recommendation_id: UUID,
    payload: RecommendationDismissRequest,
    user: User | None,
) -> None:
    """Record optional explicit 'Not for me' recommendation dismissal without auto-excluding."""
    if user is not None:
        bind_rls_context(db, user_id=user.id)
    elif payload.session_key:
        bind_rls_context(db, session_key=payload.session_key)
    else:
        bind_rls_context(db, session_key="guest-default")

    rec = db.scalar(select(Recommendation).where(Recommendation.id == recommendation_id))
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found."
        )
    disc_req = db.scalar(
        select(DiscoveryRequest).where(DiscoveryRequest.id == rec.discovery_request_id)
    )
    if disc_req is None or (user is not None and disc_req.user_id != user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden.")

    if user is not None:
        from app.personal_intelligence.signals import record_learning_signal

        record_learning_signal(
            db,
            user_id=user.id,
            experience_id=rec.experience_id,
            signal_type="DISMISSED",
            dedup_key=f"dismiss:{rec.id}",
            signal_source="USER_DISMISSAL",
            recommendation_id=rec.id,
            metadata={"dismissal_reason": payload.reason.value, "bucket": rec.bucket},
        )
    record_experience_cooldown(
        db,
        user_id=user.id if user else None,
        session_key=None if user else (payload.session_key or disc_req.session_key),
        experience_ids=[rec.experience_id],
        days=21,
        reason=payload.reason.value,
    )
    emit_analytics_event(
        db,
        event_type=DiscoveryEventType.RECOMMENDATION_DISMISSED,
        discovery_request_id=rec.discovery_request_id,
        recommendation_id=rec.id,
        user_id=user.id if user else None,
        session_key=None if user else (payload.session_key or disc_req.session_key),
        experience_id=rec.experience_id,
        dedup_key=f"dismiss:{rec.id}",
        metadata={"dismissal_reason": payload.reason.value, "bucket": rec.bucket},
    )
    db.commit()


def claim_guest_discovery_session(
    db: Session,
    *,
    payload: GuestSessionClaimRequest,
    user: User,
) -> int:
    """Transfer guest discovery requests from a matching session_key to authenticated user."""
    bind_rls_context(db, user_id=user.id, session_key=payload.session_key)
    guest_reqs = db.scalars(
        select(DiscoveryRequest).where(
            DiscoveryRequest.user_id.is_(None),
            DiscoveryRequest.session_key == payload.session_key,
        )
    ).all()
    if not guest_reqs:
        return 0
    for req in guest_reqs:
        req.user_id = user.id
        req.session_key = None
    db.commit()
    return len(guest_reqs)

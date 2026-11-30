"""Deterministic, reproducible affinity recalculation from authorized source events."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.catalogue import Experience
from app.models.discovery import UserExperienceSignal, UserInterestAffinity
from app.models.journeys import Feedback
from app.models.users import UserPreference
from app.personal_intelligence.learning_rules import (
    MAX_REPEATS_PER_EXPERIENCE,
    MAX_VIEWS_PER_CATEGORY,
    SIGNAL_WEIGHTS,
    compute_feedback_weight,
    normalize_affinity_score,
    recency_multiplier,
)


def recalculate_user_affinities(
    db: Session,
    *,
    user_id: UUID,
    now: datetime | None = None,
) -> list[UserInterestAffinity]:
    """Deterministically recompute UserInterestAffinity rows from onboarding + active signals."""
    ref_now = now or datetime.now(UTC)
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
    onboarding_cats = list(pref.preferred_categories) if pref else []
    behavior_enabled = pref.behavior_personalization_enabled if pref else True

    existing_rows = {
        row.category_slug: row
        for row in db.scalars(
            select(UserInterestAffinity).where(UserInterestAffinity.user_id == user_id)
        ).all()
    }

    deltas: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    sources: dict[str, str] = {}
    last_seen: dict[str, datetime] = {}

    if behavior_enabled:
        signals = db.scalars(
            select(UserExperienceSignal)
            .where(
                UserExperienceSignal.user_id == user_id,
                UserExperienceSignal.is_active_for_learning.is_(True),
            )
            .order_by(UserExperienceSignal.created_at.asc())
        ).all()

        exp_ids = {s.experience_id for s in signals}
        exp_cats_map: dict[UUID, list[str]] = {}
        if exp_ids:
            exps = db.scalars(
                select(Experience)
                .options(selectinload(Experience.category_links))
                .where(Experience.id.in_(exp_ids))
            ).all()
            for e in exps:
                exp_cats_map[e.id] = [
                    lk.category.slug for lk in e.category_links if lk.category.is_active
                ]

        feedback_by_visit: dict[UUID, Feedback] = {}
        fb_rows = db.scalars(select(Feedback).where(Feedback.user_id == user_id)).all()
        for fb in fb_rows:
            if fb.visit_id is not None:
                feedback_by_visit[fb.visit_id] = fb

        view_counts: dict[str, int] = defaultdict(int)
        repeat_counts: dict[UUID, int] = defaultdict(int)

        for sig in signals:
            cats = exp_cats_map.get(sig.experience_id, [])
            if not cats:
                continue
            mult = recency_multiplier(sig.created_at, now=ref_now)
            weight = 0.0
            sig_source = "BEHAVIOURAL"

            if sig.signal_type in {"VIEWED", "EXPERIENCE_VIEWED"}:
                primary_cat = cats[0]
                if view_counts[primary_cat] >= MAX_VIEWS_PER_CATEGORY:
                    continue
                view_counts[primary_cat] += 1
                weight = SIGNAL_WEIGHTS[sig.signal_type]
            elif sig.signal_type == "EXPERIENCE_REPEATED":
                if repeat_counts[sig.experience_id] >= MAX_REPEATS_PER_EXPERIENCE:
                    continue
                repeat_counts[sig.experience_id] += 1
                weight = SIGNAL_WEIGHTS[sig.signal_type]
                sig_source = "COMPLETION"
            elif sig.signal_type in {"FEEDBACK_SUBMITTED", "FEEDBACK_UPDATED"}:
                fb = feedback_by_visit.get(sig.visit_id) if sig.visit_id else None
                if fb is not None:
                    weight = compute_feedback_weight(
                        rating=fb.rating,
                        would_repeat_choice=fb.would_repeat_choice,
                        dissatisfaction_reason=fb.dissatisfaction_reason,
                        skipped=fb.skipped,
                    )
                    sig_source = "FEEDBACK"
            elif sig.signal_type == "EXPERIENCE_COMPLETION_VERIFIED":
                fb = feedback_by_visit.get(sig.visit_id) if sig.visit_id else None
                if fb is not None and not fb.skipped and (fb.rating or 3) <= 2:
                    # Negative feedback remains negative even when verification succeeds
                    weight = 0.0
                else:
                    weight = SIGNAL_WEIGHTS["EXPERIENCE_COMPLETION_VERIFIED"]
                    sig_source = "COMPLETION"
            elif sig.signal_type in SIGNAL_WEIGHTS:
                weight = SIGNAL_WEIGHTS[sig.signal_type]
                if sig.signal_type in {"COMPLETED", "EXPERIENCE_COMPLETED"}:
                    sig_source = "COMPLETION"
                elif sig.signal_type in {
                    "EXPLICIT_INTEREST_CONFIRMED",
                    "EXPLICIT_INTEREST_REMOVED",
                }:
                    sig_source = "EXPLICIT"

            if weight == 0.0:
                continue

            for cat in cats:
                deltas[cat] += weight * mult
                counts[cat] += 1
                sources[cat] = sig_source
                if cat not in last_seen or (sig.created_at and sig.created_at > last_seen[cat]):
                    last_seen[cat] = sig.created_at

    all_cats = set(onboarding_cats) | set(deltas.keys()) | set(existing_rows.keys())
    updated_rows: list[UserInterestAffinity] = []
    for cat in sorted(all_cats):
        base = 0.65 if cat in onboarding_cats else 0.25
        score = normalize_affinity_score(base, deltas.get(cat, 0.0))
        row = existing_rows.get(cat)
        if row is None:
            row = UserInterestAffinity(
                user_id=user_id,
                category_slug=cat,
                affinity_score=Decimal(str(score)),
                source=sources.get(cat, "ONBOARDING"),
                sample_count=max(1, counts.get(cat, 1)),
                last_signal_at=last_seen.get(cat),
            )
            db.add(row)
        else:
            row.affinity_score = Decimal(str(score))
            if cat in sources:
                row.source = sources[cat]
            elif cat in onboarding_cats:
                row.source = "ONBOARDING"
            row.sample_count = max(1, counts.get(cat, row.sample_count))
            if cat in last_seen:
                row.last_signal_at = last_seen[cat]
        updated_rows.append(row)

    db.flush()
    return updated_rows

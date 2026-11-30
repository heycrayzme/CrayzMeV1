"""Centralized transactional XP reward engine, reversals, and achievement evaluator."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.gamification.achievement_rules import (
    ACHIEVEMENT_RULE_VERSION,
    ACHIEVEMENT_SPECS,
    AchievementDefinitionSpec,
)
from app.gamification.level_rules import compute_level_progress
from app.gamification.reward_rules import XP_POLICY_VERSION
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import (
    DiscoveryEventType,
    OnboardingStatus,
    PassportStampStatus,
    XPSourceType,
)
from app.models.gamification import (
    Achievement,
    PassportStamp,
    RewardEntitlement,
    UserAchievement,
    XPLedger,
)
from app.models.users import User


def _utcnow() -> datetime:
    return datetime.now(UTC)


def get_effective_xp_balance(db: Session, user_id: UUID) -> int:
    """Authoritative effective XP balance computed directly from XPLedger."""
    total = db.scalar(
        select(func.coalesce(func.sum(XPLedger.xp_delta), 0)).where(XPLedger.user_id == user_id)
    )
    return int(total or 0)


def _log_gamification_event(
    db: Session,
    *,
    user_id: UUID,
    event_type: str,
    experience_id: UUID | None = None,
    metadata: dict[str, object] | None = None,
) -> None:
    db.add(
        DiscoveryAnalyticsEvent(
            user_id=user_id,
            experience_id=experience_id,
            event_type=event_type,
            metadata_json=metadata or {},
        )
    )


def award_entitlement(
    db: Session,
    *,
    user_id: UUID,
    entitlement_key: str,
    source_type: str,
    xp_amount: int,
    description: str,
    reason_code: str,
    canonical_experience_id: UUID | None = None,
    source_id: UUID | None = None,
    local_date: str | None = None,
    daily_cap: int | None = None,
) -> tuple[bool, int]:
    """Atomically award a unique XP entitlement under per-user row lock.

    Returns (awarded_now, xp_delta_applied).
    """
    if xp_amount <= 0:
        return False, 0

    # Serialize concurrent per-user reward evaluations & daily caps
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())

    existing = db.scalar(
        select(RewardEntitlement).where(
            RewardEntitlement.user_id == user_id,
            RewardEntitlement.entitlement_key == entitlement_key,
        )
    )
    if existing is not None:
        return False, 0

    if daily_cap is not None and local_date is not None:
        daily_count = int(
            db.scalar(
                select(func.count(RewardEntitlement.id)).where(
                    RewardEntitlement.user_id == user_id,
                    RewardEntitlement.source_type == source_type,
                    RewardEntitlement.local_date == local_date,
                    RewardEntitlement.status == "ACTIVE",
                )
            )
            or 0
        )
        if daily_count >= daily_cap:
            return False, 0

    prev_balance = get_effective_xp_balance(db, user_id)
    prev_level = compute_level_progress(prev_balance).current_level
    now = _utcnow()

    try:
        with db.begin_nested():
            ledger = XPLedger(
                user_id=user_id,
                source_type=source_type,
                source_id=source_id,
                canonical_experience_id=canonical_experience_id,
                entitlement_key=entitlement_key,
                idempotency_key=entitlement_key,
                xp_delta=xp_amount,
                description=description,
                reward_policy_version=XP_POLICY_VERSION,
                reason_code=reason_code,
                effective_at=now,
            )
            db.add(ledger)
            db.flush()

            ent = RewardEntitlement(
                user_id=user_id,
                entitlement_key=entitlement_key,
                source_type=source_type,
                canonical_experience_id=canonical_experience_id,
                status="ACTIVE",
                current_xp=xp_amount,
                original_ledger_entry_id=ledger.id,
                policy_version=XP_POLICY_VERSION,
                local_date=local_date,
            )
            db.add(ent)
            db.flush()
    except IntegrityError:
        return False, 0

    new_balance = prev_balance + xp_amount
    new_level = compute_level_progress(new_balance).current_level
    _log_gamification_event(
        db,
        user_id=user_id,
        event_type=DiscoveryEventType.XP_REWARD_ISSUED.value,
        experience_id=canonical_experience_id,
        metadata={"source_type": source_type, "xp_delta": xp_amount},
    )
    if new_level != prev_level:
        _log_gamification_event(
            db,
            user_id=user_id,
            event_type=DiscoveryEventType.LEVEL_REACHED.value,
            metadata={"level": new_level},
        )
    return True, xp_amount


def reverse_entitlement(
    db: Session,
    *,
    user_id: UUID,
    entitlement_key: str,
    reason_code: str,
    description: str,
) -> int:
    """Append a negative reversal ledger entry for an ACTIVE entitlement (idempotent)."""
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    ent = db.scalar(
        select(RewardEntitlement)
        .where(
            RewardEntitlement.user_id == user_id,
            RewardEntitlement.entitlement_key == entitlement_key,
        )
        .with_for_update()
    )
    if ent is None or ent.status != "ACTIVE" or ent.current_xp <= 0:
        return 0

    delta = -ent.current_xp
    now = _utcnow()
    rev_idem = f"reversal:{entitlement_key}:{now.timestamp():.6f}"
    db.add(
        XPLedger(
            user_id=user_id,
            source_type=XPSourceType.XP_REVERSAL.value,
            canonical_experience_id=ent.canonical_experience_id,
            entitlement_key=entitlement_key,
            idempotency_key=rev_idem,
            xp_delta=delta,
            description=description,
            reward_policy_version=XP_POLICY_VERSION,
            reason_code=reason_code,
            original_ledger_entry_id=ent.original_ledger_entry_id,
            effective_at=now,
        )
    )
    ent.status = "REVERSED"
    ent.current_xp = 0
    _log_gamification_event(
        db,
        user_id=user_id,
        event_type=DiscoveryEventType.XP_REWARD_REVERSED.value,
        experience_id=ent.canonical_experience_id,
        metadata={"reason_code": reason_code, "xp_delta": delta},
    )
    db.flush()
    return delta


def reinstate_entitlement(
    db: Session,
    *,
    user_id: UUID,
    entitlement_key: str,
    xp_amount: int,
    reason_code: str,
    description: str,
) -> int:
    """Restore a previously REVERSED entitlement via append-only reinstatement entry."""
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    ent = db.scalar(
        select(RewardEntitlement)
        .where(
            RewardEntitlement.user_id == user_id,
            RewardEntitlement.entitlement_key == entitlement_key,
        )
        .with_for_update()
    )
    if ent is None or ent.status != "REVERSED" or xp_amount <= 0:
        return 0

    now = _utcnow()
    reinst_idem = f"reinstate:{entitlement_key}:{now.timestamp():.6f}"
    db.add(
        XPLedger(
            user_id=user_id,
            source_type=XPSourceType.XP_REINSTATEMENT.value,
            canonical_experience_id=ent.canonical_experience_id,
            entitlement_key=entitlement_key,
            idempotency_key=reinst_idem,
            xp_delta=xp_amount,
            description=description,
            reward_policy_version=XP_POLICY_VERSION,
            reason_code=reason_code,
            original_ledger_entry_id=ent.original_ledger_entry_id,
            effective_at=now,
        )
    )
    ent.status = "ACTIVE"
    ent.current_xp = xp_amount
    _log_gamification_event(
        db,
        user_id=user_id,
        event_type=DiscoveryEventType.XP_REWARD_ISSUED.value,
        experience_id=ent.canonical_experience_id,
        metadata={"reason_code": reason_code, "xp_delta": xp_amount, "reinstated": True},
    )
    db.flush()
    return xp_amount


def ensure_achievement_catalog(db: Session) -> dict[str, Achievement]:
    """Ensure all versioned Achievement definitions exist in the catalogue table."""
    existing = {a.code: a for a in db.scalars(select(Achievement)).all()}
    for spec in ACHIEVEMENT_SPECS:
        if spec.code in existing:
            ach = existing[spec.code]
            if not ach.icon_key:
                ach.icon_key = spec.icon_key
                ach.achievement_category = spec.achievement_category
                ach.rule_version = ACHIEVEMENT_RULE_VERSION
                ach.qualification_rule_json = {
                    "rule_type": spec.rule_type,
                    "threshold": spec.threshold,
                    "category_slug": spec.category_slug,
                }
            continue
        try:
            with db.begin_nested():
                ach = Achievement(
                    code=spec.code,
                    title=spec.title,
                    description=spec.description,
                    xp_reward=0,
                    criteria_summary=spec.criteria_summary,
                    icon_key=spec.icon_key,
                    achievement_category=spec.achievement_category,
                    rule_version=ACHIEVEMENT_RULE_VERSION,
                    qualification_rule_json={
                        "rule_type": spec.rule_type,
                        "threshold": spec.threshold,
                        "category_slug": spec.category_slug,
                    },
                    is_active=True,
                )
                db.add(ach)
                db.flush()
                existing[spec.code] = ach
        except IntegrityError:
            found = db.scalar(select(Achievement).where(Achievement.code == spec.code))
            if found is not None:
                existing[spec.code] = found
    return existing


def _spec_qualified(
    spec: AchievementDefinitionSpec,
    *,
    onboarding_done: bool,
    active_stamp_count: int,
    cat_counts: Counter[str],
    distinct_cats: int,
    wildcard_count: int,
    max_repeat_visits: int,
) -> bool:
    if spec.rule_type == "ONBOARDING":
        return onboarding_done
    if spec.rule_type == "STAMP_COUNT":
        return active_stamp_count >= spec.threshold
    if spec.rule_type == "CATEGORY_STAMPS" and spec.category_slug:
        return cat_counts.get(spec.category_slug, 0) >= spec.threshold
    if spec.rule_type == "CATEGORY_DIVERSITY":
        return distinct_cats >= spec.threshold
    if spec.rule_type == "WILDCARD_COUNT":
        return wildcard_count >= spec.threshold
    if spec.rule_type == "REPEAT_VISITS":
        return max_repeat_visits >= spec.threshold
    return False


def evaluate_user_achievements(
    db: Session,
    *,
    user_id: UUID,
    trigger_source: str,
) -> list[str]:
    """Evaluate, unlock, revoke, or reinstate user achievements from trusted DB state."""
    db.scalar(select(User.id).where(User.id == user_id).with_for_update())
    catalog = ensure_achievement_catalog(db)

    user = db.scalar(select(User).where(User.id == user_id))
    onboarding_done = bool(user and user.onboarding_status == OnboardingStatus.COMPLETED.value)

    active_stamps = db.scalars(
        select(PassportStamp).where(
            PassportStamp.user_id == user_id,
            PassportStamp.status == PassportStampStatus.ACTIVE.value,
        )
    ).all()
    cat_counts = Counter(s.category_snapshot for s in active_stamps if s.category_snapshot)
    distinct_cats = len(cat_counts)
    max_repeat = max((s.verified_visit_count for s in active_stamps), default=0)

    wildcard_count = int(
        db.scalar(
            select(func.count(RewardEntitlement.id)).where(
                RewardEntitlement.user_id == user_id,
                RewardEntitlement.source_type == XPSourceType.VERIFIED_WILDCARD_COMPLETION.value,
                RewardEntitlement.status == "ACTIVE",
            )
        )
        or 0
    )

    existing_ua = {
        ua.achievement_id: ua
        for ua in db.scalars(
            select(UserAchievement).where(UserAchievement.user_id == user_id)
        ).all()
    }
    now = _utcnow()
    newly_unlocked: list[str] = []

    for spec in ACHIEVEMENT_SPECS:
        ach = catalog.get(spec.code)
        if ach is None:
            continue
        qualified = _spec_qualified(
            spec,
            onboarding_done=onboarding_done,
            active_stamp_count=len(active_stamps),
            cat_counts=cat_counts,
            distinct_cats=distinct_cats,
            wildcard_count=wildcard_count,
            max_repeat_visits=max_repeat,
        )
        ua = existing_ua.get(ach.id)

        if qualified:
            if ua is None:
                try:
                    with db.begin_nested():
                        db.add(
                            UserAchievement(
                                user_id=user_id,
                                achievement_id=ach.id,
                                status="ACTIVE",
                                qualification_source=trigger_source,
                                earned_at=now,
                            )
                        )
                        db.flush()
                    newly_unlocked.append(spec.code)
                    _log_gamification_event(
                        db,
                        user_id=user_id,
                        event_type=DiscoveryEventType.ACHIEVEMENT_EARNED.value,
                        metadata={"code": spec.code},
                    )
                except IntegrityError:
                    pass
            elif ua.status == "REVOKED":
                ua.status = "ACTIVE"
                ua.reinstated_at = now
                ua.revocation_reason = None
                newly_unlocked.append(spec.code)
                _log_gamification_event(
                    db,
                    user_id=user_id,
                    event_type=DiscoveryEventType.ACHIEVEMENT_EARNED.value,
                    metadata={"code": spec.code, "reinstated": True},
                )
        elif ua is not None and ua.status == "ACTIVE" and spec.code != "CRAYZ_JOURNEY_BEGINS":
            ua.status = "REVOKED"
            ua.revoked_at = now
            ua.revocation_reason = f"Reassessed after {trigger_source}"
            _log_gamification_event(
                db,
                user_id=user_id,
                event_type=DiscoveryEventType.ACHIEVEMENT_REVOKED.value,
                metadata={"code": spec.code},
            )
            from app.sharing.retention import revoke_shares_for_source

            revoke_shares_for_source(
                db,
                owner_user_id=user_id,
                source_entity_type="user_achievement",
                source_entity_id=spec.code,
                reason_code="ACHIEVEMENT_REVOKED",
            )

    db.flush()
    return newly_unlocked

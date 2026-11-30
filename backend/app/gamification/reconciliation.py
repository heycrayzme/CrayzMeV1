"""Dry-run and idempotent historical gamification reconciliation."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gamification.reward_engine import award_entitlement, evaluate_user_achievements
from app.gamification.reward_rules import (
    XP_REWARD_AMOUNTS,
    category_entitlement_key,
    passport_entitlement_key,
)
from app.models.enums import OnboardingStatus, PassportStampStatus, XPSourceType
from app.models.gamification import PassportStamp, RewardEntitlement, XPLedger
from app.models.users import User


@dataclass(slots=True)
class ReconciliationReport:
    dry_run: bool
    users_inspected: int = 0
    existing_ledger_entries: int = 0
    existing_onboarding_rewards: int = 0
    existing_verified_stamps: int = 0
    missing_entitlements: list[dict[str, object]] = field(default_factory=list)
    expected_xp_adjustment: int = 0
    applied_xp_adjustment: int = 0
    achievements_reconciled: int = 0


def run_gamification_reconciliation(
    db: Session,
    *,
    user_id: UUID | None = None,
    dry_run: bool = True,
) -> ReconciliationReport:
    """Inspect persisted evidence and optionally reconcile missing XP/achievement entitlements."""
    report = ReconciliationReport(dry_run=dry_run)
    users = (
        db.scalars(select(User).where(User.id == user_id)).all()
        if user_id
        else db.scalars(select(User)).all()
    )
    report.users_inspected = len(users)

    for user in users:
        ledgers = db.scalars(select(XPLedger).where(XPLedger.user_id == user.id)).all()
        report.existing_ledger_entries += len(ledgers)

        ents = {
            e.entitlement_key: e
            for e in db.scalars(
                select(RewardEntitlement).where(RewardEntitlement.user_id == user.id)
            ).all()
        }
        if "onboarding:first_completion" in ents:
            report.existing_onboarding_rewards += 1
        elif user.onboarding_status == OnboardingStatus.COMPLETED.value:
            xp = XP_REWARD_AMOUNTS["ONBOARDING_COMPLETED"]
            report.missing_entitlements.append(
                {
                    "user_id": str(user.id),
                    "entitlement_key": "onboarding:first_completion",
                    "xp": xp,
                }
            )
            report.expected_xp_adjustment += xp
            if not dry_run:
                awarded, delta = award_entitlement(
                    db,
                    user_id=user.id,
                    entitlement_key="onboarding:first_completion",
                    source_type=XPSourceType.ONBOARDING_COMPLETED.value,
                    xp_amount=xp,
                    description="Completed CRAYZME onboarding",
                    reason_code="RECONCILED_ONBOARDING",
                )
                if awarded:
                    report.applied_xp_adjustment += delta

        stamps = db.scalars(
            select(PassportStamp).where(
                PassportStamp.user_id == user.id,
                PassportStamp.status == PassportStampStatus.ACTIVE.value,
            )
        ).all()
        report.existing_verified_stamps += len(stamps)

        seen_cats: set[str] = set()
        for stamp in stamps:
            p_key = passport_entitlement_key(stamp.canonical_experience_id)
            if p_key not in ents:
                xp = XP_REWARD_AMOUNTS["UNIQUE_PASSPORT_STAMP_EARNED"]
                report.missing_entitlements.append(
                    {"user_id": str(user.id), "entitlement_key": p_key, "xp": xp}
                )
                report.expected_xp_adjustment += xp
                if not dry_run:
                    awarded, delta = award_entitlement(
                        db,
                        user_id=user.id,
                        entitlement_key=p_key,
                        source_type=XPSourceType.UNIQUE_PASSPORT_STAMP_EARNED.value,
                        xp_amount=xp,
                        description=f"Earned Passport stamp: {stamp.experience_title_snapshot}",
                        reason_code="RECONCILED_STAMP",
                        canonical_experience_id=stamp.canonical_experience_id,
                        source_id=stamp.id,
                    )
                    if awarded:
                        report.applied_xp_adjustment += delta

            if stamp.category_snapshot and stamp.category_snapshot not in seen_cats:
                seen_cats.add(stamp.category_snapshot)
                c_key = category_entitlement_key(stamp.category_snapshot)
                if c_key not in ents:
                    xp = XP_REWARD_AMOUNTS["FIRST_VERIFIED_CATEGORY"]
                    report.missing_entitlements.append(
                        {"user_id": str(user.id), "entitlement_key": c_key, "xp": xp}
                    )
                    report.expected_xp_adjustment += xp
                    if not dry_run:
                        awarded, delta = award_entitlement(
                            db,
                            user_id=user.id,
                            entitlement_key=c_key,
                            source_type=XPSourceType.FIRST_VERIFIED_CATEGORY.value,
                            xp_amount=xp,
                            description=f"First verified experience in {stamp.category_snapshot}",
                            reason_code="RECONCILED_CATEGORY",
                            canonical_experience_id=stamp.canonical_experience_id,
                        )
                        if awarded:
                            report.applied_xp_adjustment += delta

        if not dry_run:
            unlocked = evaluate_user_achievements(db, user_id=user.id, trigger_source="RECONCILE")
            report.achievements_reconciled += len(unlocked)

    if not dry_run:
        db.commit()
    return report

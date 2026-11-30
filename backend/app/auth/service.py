"""Business logic for authentication, atomic provisioning, profiles, and preferences."""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.auth.exceptions import (
    AccountDeletedError,
    AccountSuspendedError,
    IdentityNotProvisionedError,
    RecentAuthRequiredError,
    RegistrationConsentRequiredError,
    RegistrationDisabledError,
)
from app.auth.firebase_provider import AuthIdentityProvider
from app.auth.schemas import (
    AccountDeleteRequest,
    AccountDeleteResponse,
    AuthSessionResponse,
    BootstrapRequest,
    BootstrapResponse,
    OnboardingReadinessResponse,
    UserPreferencesPublic,
    UserPreferencesUpdate,
    UserProfilePublic,
    UserProfileUpdate,
    VerifiedExternalIdentity,
)
from app.core.config import Settings
from app.core.database import bind_rls_context
from app.core.exceptions import AppError
from app.core.logging import correlation_id_ctx
from app.models.catalogue import Category
from app.models.enums import AuditActorType, OnboardingStatus, UserRole, UserStatus
from app.models.governance import AuditEvent
from app.models.users import User, UserIdentity, UserPreference

logger = logging.getLogger("crayzme.auth")


def _record_audit(
    db: Session,
    *,
    event_type: str,
    target_entity: str,
    target_id: str | None = None,
    actor_user_id=None,
    actor_type: str = AuditActorType.USER.value,
    metadata: dict[str, object] | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_user_id=actor_user_id,
            actor_type=actor_type,
            event_type=event_type,
            target_entity=target_entity,
            target_id=target_id,
            correlation_id=correlation_id_ctx.get(),
            metadata_json=metadata or {},
        )
    )


def _find_identity(db: Session, verified: VerifiedExternalIdentity) -> UserIdentity | None:
    stmt = (
        select(UserIdentity)
        .options(selectinload(UserIdentity.user).selectinload(User.preferences))
        .where(
            UserIdentity.provider == verified.provider,
            UserIdentity.provider_project_id == verified.provider_project_id,
            UserIdentity.external_subject == verified.external_subject,
        )
    )
    return db.scalar(stmt)


def _assert_active_account(identity: UserIdentity) -> User:
    user = identity.user
    if identity.revoked_at is not None or user.status == UserStatus.DELETED.value:
        raise AccountDeletedError()
    if user.status == UserStatus.SUSPENDED.value:
        raise AccountSuspendedError()
    return user


def resolve_authenticated_session(
    db: Session, verified: VerifiedExternalIdentity
) -> AuthSessionResponse:
    """Resolve an already-verified external identity to its internal account if provisioned."""
    identity = _find_identity(db, verified)
    if identity is None:
        return AuthSessionResponse(
            authenticated=True,
            provisioned=False,
            provider=verified.provider,
            user=None,
        )
    user = _assert_active_account(identity)
    return AuthSessionResponse(
        authenticated=True,
        provisioned=True,
        provider=verified.provider,
        user=UserProfilePublic.model_validate(user),
    )


def resolve_required_active_user(db: Session, verified: VerifiedExternalIdentity) -> User:
    """Resolve a verified external identity to an active internal User or raise."""
    identity = _find_identity(db, verified)
    if identity is None:
        raise IdentityNotProvisionedError()
    return _assert_active_account(identity)


def bootstrap_authenticated_user(
    db: Session,
    *,
    verified: VerifiedExternalIdentity,
    payload: BootstrapRequest,
    settings: Settings,
) -> BootstrapResponse:
    """Atomically provision a new user or resolve an existing returning user."""
    bind_rls_context(db, auth_bootstrap=True)
    now = datetime.now(UTC)
    existing_identity = _find_identity(db, verified)

    if existing_identity is not None:
        user = _assert_active_account(existing_identity)
        user.last_login_at = now
        existing_identity.last_authenticated_at = now
        _record_audit(
            db,
            event_type="AUTH_LOGIN_SUCCESS",
            target_entity="users",
            target_id=str(user.id),
            actor_user_id=user.id,
            metadata={"outcome": "returning_user"},
        )
        db.commit()
        bind_rls_context(db, user_id=user.id)
        db.refresh(user)
        return BootstrapResponse(
            is_new_user=False,
            user=UserProfilePublic.model_validate(user),
        )

    if not settings.enable_public_registration:
        _record_audit(
            db,
            event_type="AUTH_REGISTRATION_BLOCKED",
            target_entity="users",
            actor_type=AuditActorType.SYSTEM.value,
            metadata={"reason": "registration_disabled"},
        )
        db.commit()
        raise RegistrationDisabledError()

    if not payload.terms_accepted:
        raise RegistrationConsentRequiredError(
            "Acceptance of the Terms of Use is required to create an account."
        )
    if not payload.privacy_acknowledged:
        raise RegistrationConsentRequiredError(
            "Acknowledgement of the Privacy Notice is required to create an account."
        )
    if not payload.adult_eligibility_confirmed:
        raise RegistrationConsentRequiredError(
            "Self-declared adult eligibility confirmation is required to create an account."
        )

    home_city = (payload.home_city or "Bengaluru").strip() or "Bengaluru"

    try:
        with db.begin_nested():
            user = User(
                display_name=verified.display_name,
                email=verified.email,
                avatar_url=verified.picture_url,
                home_city=home_city,
                status=UserStatus.ACTIVE.value,
                role=UserRole.EXPLORER.value,
                onboarding_status=OnboardingStatus.NOT_STARTED.value,
                onboarding_version="v1",
                adult_eligibility_confirmed=True,
                terms_accepted_version=payload.terms_version,
                terms_accepted_at=now,
                privacy_acknowledged_version=payload.privacy_version,
                privacy_acknowledged_at=now,
                marketing_consent=payload.marketing_consent,
                marketing_consent_updated_at=now if payload.marketing_consent else None,
                last_login_at=now,
            )
            db.add(user)
            db.flush()

            identity = UserIdentity(
                user_id=user.id,
                provider=verified.provider,
                provider_project_id=verified.provider_project_id,
                external_subject=verified.external_subject,
                email_verified=verified.email_verified,
                last_authenticated_at=now,
            )
            db.add(identity)

            preferences = UserPreference(
                user_id=user.id,
                preferred_city=home_city,
                preferred_categories=[],
                preferred_companion_modes=[],
                preferred_transport=[],
                accessibility_needs={},
                inferred_preferences={},
                preference_source="EXPLICIT",
            )
            db.add(preferences)

            _record_audit(
                db,
                event_type="AUTH_ACCOUNT_CREATED",
                target_entity="users",
                target_id=str(user.id),
                actor_user_id=user.id,
                metadata={"outcome": "created", "provider": verified.provider},
            )
            db.flush()

        db.commit()
        bind_rls_context(db, user_id=user.id)
        db.refresh(user)
        return BootstrapResponse(
            is_new_user=True,
            user=UserProfilePublic.model_validate(user),
        )
    except IntegrityError:
        # Concurrent registration race for the same external identity resolves safely.
        db.rollback()
        bind_rls_context(db, auth_bootstrap=True)
        concurrent_identity = _find_identity(db, verified)
        if concurrent_identity is not None:
            user = _assert_active_account(concurrent_identity)
            bind_rls_context(db, user_id=user.id)
            return BootstrapResponse(
                is_new_user=False,
                user=UserProfilePublic.model_validate(user),
            )
        _record_audit(
            db,
            event_type="AUTH_PROVISIONING_FAILED",
            target_entity="users",
            actor_type=AuditActorType.SYSTEM.value,
            metadata={"reason": "integrity_conflict"},
        )
        db.commit()
        raise
    except Exception:
        db.rollback()
        raise


def update_user_profile(
    db: Session, *, user: User, payload: UserProfileUpdate
) -> UserProfilePublic:
    """Update permitted non-security profile fields for the authenticated user."""
    fields_set = payload.model_fields_set
    if "display_name" in fields_set:
        user.display_name = payload.display_name
    if "home_city" in fields_set and payload.home_city is not None:
        user.home_city = payload.home_city
    if "locality" in fields_set:
        user.locality = payload.locality
    if "marketing_consent" in fields_set and payload.marketing_consent is not None:
        user.marketing_consent = payload.marketing_consent
        user.marketing_consent_updated_at = datetime.now(UTC)

    _record_audit(
        db,
        event_type="PROFILE_UPDATED",
        target_entity="users",
        target_id=str(user.id),
        actor_user_id=user.id,
        metadata={"fields": sorted(fields_set)},
    )
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    _maybe_award_profile_completion(db, user=user, pref=pref)
    db.commit()
    db.refresh(user)
    return UserProfilePublic.model_validate(user)


def _maybe_award_profile_completion(
    db: Session, *, user: User, pref: UserPreference | None
) -> None:
    """Award one-time 25 XP when core non-sensitive profile/discovery fields are completed."""
    has_name = bool(user.display_name and user.display_name.strip())
    has_city = bool(user.home_city and user.home_city.strip())
    has_core_pref = bool(pref and (pref.preferred_categories or pref.open_to_anything)) or bool(
        user.locality and user.locality.strip()
    )
    if has_name and has_city and has_core_pref:
        from app.gamification.reward_engine import award_entitlement
        from app.gamification.reward_rules import XP_REWARD_AMOUNTS
        from app.models.enums import XPSourceType

        award_entitlement(
            db,
            user_id=user.id,
            entitlement_key="profile:first_completion",
            source_type=XPSourceType.PROFILE_COMPLETED.value,
            xp_amount=XP_REWARD_AMOUNTS["PROFILE_COMPLETED"],
            description="Completed core CRAYZME profile",
            reason_code="PROFILE_COMPLETED",
        )


def get_or_create_preferences(db: Session, user: User) -> UserPreference:
    """Fetch the user's preference profile, creating an empty one if missing."""
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is None:
        pref = UserPreference(
            user_id=user.id,
            preferred_city=user.home_city,
            preferred_categories=[],
            preferred_companion_modes=[],
            preferred_transport=[],
            accessibility_needs={},
            inferred_preferences={},
            preference_source="EXPLICIT",
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def _validate_category_slugs(db: Session, slugs: list[str]) -> None:
    if not slugs:
        return
    active_slugs = set(
        db.scalars(
            select(Category.slug).where(Category.slug.in_(slugs), Category.is_active.is_(True))
        ).all()
    )
    unknown = [slug for slug in slugs if slug not in active_slugs]
    if unknown:
        raise AppError(
            message=f"Unknown or inactive category slugs: {', '.join(unknown)}.",
            code="invalid_categories",
            status_code=422,
        )


def update_user_preferences(
    db: Session,
    *,
    user: User,
    payload: UserPreferencesUpdate,
    replace: bool,
) -> UserPreferencesPublic:
    """Create, replace (PUT), or partially update (PATCH) user preferences."""
    pref = get_or_create_preferences(db, user)
    fields_set = payload.model_fields_set

    if payload.preferred_categories is not None:
        _validate_category_slugs(db, payload.preferred_categories)

    if replace:
        pref.preferred_city = payload.preferred_city or user.home_city
        pref.preferred_locality = payload.preferred_locality
        pref.preferred_categories = payload.preferred_categories or []
        pref.preferred_companion_modes = list(payload.preferred_companion_modes or [])
        pref.preferred_transport = list(payload.preferred_transport or [])
        pref.budget_min_minor = payload.budget_min_minor
        pref.budget_max_minor = payload.budget_max_minor
        pref.preferred_duration_minutes = payload.preferred_duration_minutes
        pref.max_travel_minutes = payload.max_travel_minutes
        pref.exploration_preference = payload.exploration_preference
        pref.preferred_difficulty = payload.preferred_difficulty
        pref.preferred_experience_format = payload.preferred_experience_format
        pref.accessibility_needs = dict(payload.accessibility_needs or {})
        if "crayz_personality_type" in fields_set:
            user.crayz_personality_type = payload.crayz_personality_type
    else:
        if "preferred_city" in fields_set and payload.preferred_city is not None:
            pref.preferred_city = payload.preferred_city
        if "preferred_locality" in fields_set:
            pref.preferred_locality = payload.preferred_locality
        if "preferred_categories" in fields_set and payload.preferred_categories is not None:
            pref.preferred_categories = payload.preferred_categories
        if (
            "preferred_companion_modes" in fields_set
            and payload.preferred_companion_modes is not None
        ):
            pref.preferred_companion_modes = list(payload.preferred_companion_modes)
        if "preferred_transport" in fields_set and payload.preferred_transport is not None:
            pref.preferred_transport = list(payload.preferred_transport)
        if "budget_min_minor" in fields_set:
            pref.budget_min_minor = payload.budget_min_minor
        if "budget_max_minor" in fields_set:
            pref.budget_max_minor = payload.budget_max_minor
        if "preferred_duration_minutes" in fields_set:
            pref.preferred_duration_minutes = payload.preferred_duration_minutes
        if "max_travel_minutes" in fields_set:
            pref.max_travel_minutes = payload.max_travel_minutes
        if "exploration_preference" in fields_set:
            pref.exploration_preference = payload.exploration_preference
        if "preferred_difficulty" in fields_set:
            pref.preferred_difficulty = payload.preferred_difficulty
        if "preferred_experience_format" in fields_set:
            pref.preferred_experience_format = payload.preferred_experience_format
        if "accessibility_needs" in fields_set and payload.accessibility_needs is not None:
            pref.accessibility_needs = dict(payload.accessibility_needs)
        if "crayz_personality_type" in fields_set:
            user.crayz_personality_type = payload.crayz_personality_type

    if (
        pref.budget_min_minor is not None
        and pref.budget_max_minor is not None
        and pref.budget_max_minor < pref.budget_min_minor
    ):
        raise AppError(
            message="Maximum budget must be greater than or equal to minimum budget.",
            code="invalid_budget_range",
            status_code=422,
        )

    pref.preference_source = "EXPLICIT"
    _record_audit(
        db,
        event_type="PREFERENCES_UPDATED",
        target_entity="user_preferences",
        target_id=str(pref.id),
        actor_user_id=user.id,
        metadata={"mode": "replace" if replace else "patch", "fields": sorted(fields_set)},
    )
    _maybe_award_profile_completion(db, user=user, pref=pref)
    db.commit()
    db.refresh(pref)
    return UserPreferencesPublic.model_validate(pref)


def compute_onboarding_readiness(db: Session, user: User) -> OnboardingReadinessResponse:
    """Compute completed preference sections and readiness for Batch B / Ask CRAYZ."""
    pref = get_or_create_preferences(db, user)
    sections = {
        "interests": len(pref.preferred_categories) > 0,
        "companions": len(pref.preferred_companion_modes) > 0,
        "time_budget": pref.preferred_duration_minutes is not None,
        "budget": pref.budget_max_minor is not None or pref.budget_min_minor is not None,
        "transport": len(pref.preferred_transport) > 0,
        "exploration_preference": pref.exploration_preference is not None,
        "experience_format": pref.preferred_experience_format is not None,
    }
    completed = [name for name, done in sections.items() if done]
    missing = [name for name, done in sections.items() if not done]
    ready = (
        sections["interests"] and sections["companions"] and sections["time_budget"]
    ) or user.onboarding_status == OnboardingStatus.COMPLETED.value

    return OnboardingReadinessResponse(
        onboarding_status=user.onboarding_status,
        onboarding_version=user.onboarding_version,
        completed_sections=completed,
        missing_core_fields=missing,
        ready_for_recommendations=ready,
    )


def delete_user_account(
    db: Session,
    *,
    user: User,
    verified: VerifiedExternalIdentity,
    payload: AccountDeleteRequest,
    auth_provider: AuthIdentityProvider,
    settings: Settings,
) -> AccountDeleteResponse:
    """Perform durable account deletion after verifying recent authentication."""
    now = datetime.now(UTC)
    if (
        verified.auth_time is None
        or (now - verified.auth_time).total_seconds() > settings.recent_auth_max_age_seconds
    ):
        raise RecentAuthRequiredError()

    _record_audit(
        db,
        event_type="AUTH_ACCOUNT_DELETE_REQUESTED",
        target_entity="users",
        target_id=str(user.id),
        actor_user_id=user.id,
        metadata={"reason": payload.reason or "user_requested"},
    )

    identities = db.scalars(select(UserIdentity).where(UserIdentity.user_id == user.id)).all()
    for identity in identities:
        identity.revoked_at = now
        identity.email_verified = False

    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is not None:
        db.delete(pref)

    from sqlalchemy import delete as sa_delete

    from app.core.config import get_settings
    from app.models.discovery import (
        DiscoveryAnalyticsEvent,
        DiscoveryConversation,
        DiscoveryRequest,
        Recommendation,
        UserExperienceSignal,
        UserInterestAffinity,
    )
    from app.models.gamification import (
        CompletionVerificationRequest,
        PassportStamp,
        ReviewerAssignment,
        RewardEntitlement,
        UserAchievement,
        VerificationDecisionLog,
        VerificationEvidence,
        XPLedger,
    )
    from app.models.growth import (
        AcquisitionAttribution,
        CampaignEntitlement,
        PublicShare,
        ReferralLink,
    )
    from app.models.journeys import ExperienceVisit, Feedback, Journey, JourneyTransitionLog
    from app.passport.evidence_storage import delete_private_evidence_file
    from app.sharing.retention import revoke_all_user_shares

    bind_rls_context(db, auth_bootstrap=True)
    settings = get_settings()
    ev_rows = db.scalars(
        select(VerificationEvidence).where(VerificationEvidence.user_id == user.id)
    ).all()
    for ev in ev_rows:
        delete_private_evidence_file(storage_key=ev.storage_key, settings=settings)

    verif_ids = list(
        db.scalars(
            select(CompletionVerificationRequest.id).where(
                CompletionVerificationRequest.user_id == user.id
            )
        ).all()
    )
    if verif_ids:
        db.execute(
            sa_delete(VerificationDecisionLog).where(
                VerificationDecisionLog.verification_id.in_(verif_ids)
            )
        )
        db.execute(
            sa_delete(ReviewerAssignment).where(ReviewerAssignment.verification_id.in_(verif_ids))
        )
    db.execute(sa_delete(ReviewerAssignment).where(ReviewerAssignment.reviewer_user_id == user.id))
    db.execute(sa_delete(VerificationEvidence).where(VerificationEvidence.user_id == user.id))
    db.execute(
        sa_delete(CompletionVerificationRequest).where(
            CompletionVerificationRequest.user_id == user.id
        )
    )
    db.execute(sa_delete(RewardEntitlement).where(RewardEntitlement.user_id == user.id))
    revoke_all_user_shares(db, user_id=user.id, reason_code="ACCOUNT_DELETED")
    db.execute(sa_delete(PublicShare).where(PublicShare.owner_user_id == user.id))
    db.execute(sa_delete(ReferralLink).where(ReferralLink.owner_user_id == user.id))
    db.execute(sa_delete(CampaignEntitlement).where(CampaignEntitlement.user_id == user.id))
    db.execute(sa_delete(AcquisitionAttribution).where(AcquisitionAttribution.user_id == user.id))
    db.execute(sa_delete(XPLedger).where(XPLedger.user_id == user.id))
    db.execute(sa_delete(UserAchievement).where(UserAchievement.user_id == user.id))
    db.execute(sa_delete(PassportStamp).where(PassportStamp.user_id == user.id))
    db.execute(sa_delete(Feedback).where(Feedback.user_id == user.id))
    db.execute(sa_delete(ExperienceVisit).where(ExperienceVisit.user_id == user.id))
    db.execute(sa_delete(JourneyTransitionLog).where(JourneyTransitionLog.user_id == user.id))
    db.execute(sa_delete(Journey).where(Journey.user_id == user.id))
    db.execute(sa_delete(UserExperienceSignal).where(UserExperienceSignal.user_id == user.id))
    db.execute(sa_delete(UserInterestAffinity).where(UserInterestAffinity.user_id == user.id))
    db.execute(sa_delete(DiscoveryConversation).where(DiscoveryConversation.user_id == user.id))
    user_req_ids = list(
        db.scalars(select(DiscoveryRequest.id).where(DiscoveryRequest.user_id == user.id)).all()
    )
    if user_req_ids:
        db.execute(
            sa_delete(Recommendation).where(Recommendation.discovery_request_id.in_(user_req_ids))
        )
    # Anonymize aggregate analytics events so deleted users' journeys cannot be reconstructed
    analytics_rows = db.scalars(
        select(DiscoveryAnalyticsEvent).where(DiscoveryAnalyticsEvent.user_id == user.id)
    ).all()
    for a_row in analytics_rows:
        a_row.user_id = None
        a_row.session_key = None
        a_row.correlation_id = None
        a_row.discovery_request_id = None
        a_row.recommendation_id = None
        a_row.dedup_key = None
        if a_row.metadata_json:
            a_row.metadata_json = {
                k: v
                for k, v in a_row.metadata_json.items()
                if k
                in {
                    "requested_categories",
                    "requested_activities",
                    "activity_gap",
                    "budget_band",
                    "time_band",
                    "exact_match_available",
                    "match_summary_type",
                }
            }
    db.flush()
    if user_req_ids:
        db.execute(sa_delete(DiscoveryRequest).where(DiscoveryRequest.id.in_(user_req_ids)))

    user.status = UserStatus.DELETED.value
    user.deleted_at = now
    user.deletion_reason = payload.reason or "user_requested"
    user.display_name = None
    user.email = None
    user.avatar_url = None
    user.locality = None
    user.marketing_consent = False

    _record_audit(
        db,
        event_type="AUTH_ACCOUNT_DELETED",
        target_entity="users",
        target_id=str(user.id),
        actor_user_id=user.id,
        metadata={"outcome": "local_deleted"},
    )
    db.commit()

    external_deleted = auth_provider.delete_identity(verified.external_subject)
    if not external_deleted:
        _record_audit(
            db,
            event_type="AUTH_EXTERNAL_DELETE_PENDING",
            target_entity="users",
            target_id=str(user.id),
            actor_type=AuditActorType.SYSTEM.value,
            metadata={"provider": verified.provider},
        )
        db.commit()

    return AccountDeleteResponse(
        status="deleted",
        deleted_at=now,
        external_identity_deleted=external_deleted,
    )

"""Private /me journey, visit history, feedback, personal intelligence, and next-CRAYZ endpoints."""

from uuid import UUID

from fastapi import APIRouter, Header, status

from app.api.deps import DbSessionDep
from app.auth.dependencies import CurrentUserDep
from app.core.database import bind_rls_context
from app.discovery.schemas import (
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    StructuredDiscoveryIntent,
)
from app.discovery.service import generate_recommendations
from app.journeys.schemas import (
    BookingLinkOpenedRequest,
    CancelJourneyRequest,
    CompleteJourneyRequest,
    CorrectVisitRequest,
    ExperienceLifecycleResponse,
    ExperienceVisitRead,
    FeedbackRead,
    FeedbackSubmissionRequest,
    JourneyDashboardResponse,
    JourneyItemRead,
    NextExperienceRequest,
    PlanExperienceRequest,
    PlanJourneyRequest,
    RecordBookingRequest,
    RetrospectiveVisitRequest,
    SaveJourneyRequest,
    StartExperienceRequest,
)
from app.journeys.service import (
    cancel_booking,
    cancel_journey,
    complete_journey,
    correct_visit,
    create_retrospective_visit,
    delete_saved_journey,
    get_experience_lifecycle,
    get_journey_dashboard,
    get_journey_item,
    get_visit_detail,
    list_visits,
    plan_experience,
    plan_journey,
    record_booking_link_opened,
    record_user_booking,
    repeat_experience,
    save_journey,
    start_experience,
    start_journey,
    submit_experience_review,
    submit_or_update_feedback,
)
from app.models.discovery import DiscoveryAnalyticsEvent
from app.models.enums import DiscoveryEventType
from app.personal_intelligence.schemas import (
    PersonalIntelligencePreferencesPatch,
    PersonalIntelligenceResponse,
)
from app.personal_intelligence.service import (
    get_personal_intelligence_summary,
    reset_personal_intelligence,
    update_personal_intelligence_preferences,
)

router = APIRouter(prefix="/me", tags=["journey"])


@router.get("/journey", response_model=JourneyDashboardResponse)
def get_my_journey(db: DbSessionDep, user: CurrentUserDep) -> JourneyDashboardResponse:
    return get_journey_dashboard(db, user=user)


@router.get("/journey/{journey_id}", response_model=JourneyItemRead)
def get_my_journey_item(
    journey_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return get_journey_item(db, user=user, journey_id=journey_id)


@router.post("/journey/save", response_model=JourneyItemRead, status_code=status.HTTP_201_CREATED)
def post_save_journey(
    payload: SaveJourneyRequest, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return save_journey(db, user=user, payload=payload)


@router.get("/experiences/{experience_id}/lifecycle", response_model=ExperienceLifecycleResponse)
def get_my_experience_lifecycle(
    experience_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> ExperienceLifecycleResponse:
    return get_experience_lifecycle(db, user=user, experience_id=experience_id)


@router.post("/journey/plan-experience", response_model=JourneyItemRead)
def post_plan_experience(
    payload: PlanExperienceRequest, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return plan_experience(db, user=user, payload=payload)


@router.post("/journey/start-experience", response_model=JourneyItemRead)
def post_start_experience(
    payload: StartExperienceRequest, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return start_experience(db, user=user, payload=payload)


@router.post("/experiences/{experience_id}/booking-link-opened", response_model=JourneyItemRead)
def post_booking_link_opened(
    experience_id: UUID,
    payload: BookingLinkOpenedRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> JourneyItemRead:
    return record_booking_link_opened(db, user=user, experience_id=experience_id, payload=payload)


@router.post("/journey/record-booking", response_model=JourneyItemRead)
def post_record_booking(
    payload: RecordBookingRequest, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return record_user_booking(db, user=user, payload=payload)


@router.post("/journey/{journey_id}/cancel-booking", response_model=JourneyItemRead)
def post_cancel_booking(
    journey_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return cancel_booking(db, user=user, journey_id=journey_id)


@router.post("/journey/repeat", response_model=JourneyItemRead)
def post_repeat_experience(
    payload: PlanExperienceRequest, db: DbSessionDep, user: CurrentUserDep
) -> JourneyItemRead:
    return repeat_experience(db, user=user, payload=payload)


@router.delete("/journey/{journey_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_journey(journey_id: UUID, db: DbSessionDep, user: CurrentUserDep) -> None:
    delete_saved_journey(db, user=user, journey_id=journey_id)


@router.post("/journey/{journey_id}/plan", response_model=JourneyItemRead)
def post_plan_journey(
    journey_id: UUID,
    payload: PlanJourneyRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> JourneyItemRead:
    return plan_journey(db, user=user, journey_id=journey_id, payload=payload)


@router.post("/journey/{journey_id}/start", response_model=JourneyItemRead)
def post_start_journey(journey_id: UUID, db: DbSessionDep, user: CurrentUserDep) -> JourneyItemRead:
    return start_journey(db, user=user, journey_id=journey_id)


@router.post("/journey/{journey_id}/cancel", response_model=JourneyItemRead)
def post_cancel_journey(
    journey_id: UUID,
    payload: CancelJourneyRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> JourneyItemRead:
    return cancel_journey(db, user=user, journey_id=journey_id, payload=payload)


@router.post("/journey/{journey_id}/complete", response_model=ExperienceVisitRead)
def post_complete_journey(
    journey_id: UUID,
    payload: CompleteJourneyRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> ExperienceVisitRead:
    return complete_journey(
        db,
        user=user,
        journey_id=journey_id,
        payload=payload,
        header_idempotency_key=idempotency_key,
    )


@router.post("/visits", response_model=ExperienceVisitRead, status_code=status.HTTP_201_CREATED)
def post_retrospective_visit(
    payload: RetrospectiveVisitRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> ExperienceVisitRead:
    return create_retrospective_visit(
        db,
        user=user,
        payload=payload,
        header_idempotency_key=idempotency_key,
    )


@router.get("/visits", response_model=list[ExperienceVisitRead])
def get_my_visits(db: DbSessionDep, user: CurrentUserDep) -> list[ExperienceVisitRead]:
    return list_visits(db, user=user)


@router.get("/visits/{visit_id}", response_model=ExperienceVisitRead)
def get_my_visit_detail(
    visit_id: UUID, db: DbSessionDep, user: CurrentUserDep
) -> ExperienceVisitRead:
    return get_visit_detail(db, user=user, visit_id=visit_id)


@router.post("/visits/{visit_id}/correct", response_model=ExperienceVisitRead)
def post_correct_visit(
    visit_id: UUID,
    payload: CorrectVisitRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> ExperienceVisitRead:
    return correct_visit(db, user=user, visit_id=visit_id, payload=payload)


@router.post(
    "/visits/{visit_id}/feedback",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
)
def post_visit_feedback(
    visit_id: UUID,
    payload: FeedbackSubmissionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> FeedbackRead:
    return submit_or_update_feedback(db, user=user, visit_id=visit_id, payload=payload)


@router.patch("/visits/{visit_id}/feedback", response_model=FeedbackRead)
def patch_visit_feedback(
    visit_id: UUID,
    payload: FeedbackSubmissionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> FeedbackRead:
    return submit_or_update_feedback(db, user=user, visit_id=visit_id, payload=payload)


@router.post(
    "/experiences/{experience_id}/review",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
)
def post_experience_review(
    experience_id: UUID,
    payload: FeedbackSubmissionRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> FeedbackRead:
    return submit_experience_review(
        db, user=user, experience_id=experience_id, payload=payload
    )


@router.get("/personal-intelligence", response_model=PersonalIntelligenceResponse)
def get_my_personal_intelligence(
    db: DbSessionDep, user: CurrentUserDep
) -> PersonalIntelligenceResponse:
    return get_personal_intelligence_summary(db, user=user)


@router.patch("/personal-intelligence/preferences", response_model=PersonalIntelligenceResponse)
def patch_my_personal_intelligence_preferences(
    payload: PersonalIntelligencePreferencesPatch,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> PersonalIntelligenceResponse:
    return update_personal_intelligence_preferences(db, user=user, payload=payload)


@router.post("/personal-intelligence/reset", response_model=PersonalIntelligenceResponse)
def post_reset_personal_intelligence(
    db: DbSessionDep, user: CurrentUserDep
) -> PersonalIntelligenceResponse:
    return reset_personal_intelligence(db, user=user)


@router.post("/discovery/next-experience", response_model=DiscoveryRecommendationResponse)
def post_next_experience(
    payload: NextExperienceRequest,
    db: DbSessionDep,
    user: CurrentUserDep,
) -> DiscoveryRecommendationResponse:
    bind_rls_context(db, user_id=user.id)
    novelty_map = {
        "balanced": "BALANCED",
        "fresh": "ADVENTUROUS",
        "similar": "FAMILIAR",
    }
    budget_map = {
        "free": 0,
        "budget": 50000,
        "moderate": 150000,
        "premium": 500000,
    }
    requested_cats = [payload.preferred_category] if payload.preferred_category else []
    intent = StructuredDiscoveryIntent(
        raw_query="Discover my next CRAYZ",
        requested_categories=requested_cats,
        category_intent_strength="PREFERENCE" if requested_cats else "EXPLORATORY",
        available_minutes=payload.time_available_minutes,
        budget_max_minor=budget_map.get(payload.budget or ""),
        budget_is_hard=payload.budget == "free",
        companion_mode=payload.companion_mode,
        novelty_preference=novelty_map.get(payload.novelty_mode, "BALANCED"),  # type: ignore[arg-type]
        exclude_completed=True,
        uses_saved_profile_defaults=True,
    )
    db.add(
        DiscoveryAnalyticsEvent(
            user_id=user.id,
            event_type=DiscoveryEventType.NEXT_RECOMMENDATION_REQUESTED.value,
            metadata_json={"novelty_mode": payload.novelty_mode},
        )
    )
    db.commit()
    return generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(intent=intent),
        user=user,
    )

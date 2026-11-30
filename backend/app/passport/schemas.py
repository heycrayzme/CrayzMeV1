"""Pydantic schemas for CRAYZ Passport, completion verification, and reviewer workspace."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

VerificationMethodType = Literal[
    "REVIEWER_ATTESTATION",
    "PHOTO_EVIDENCE",
    "PARTICIPATION_RECEIPT",
    "PROVIDER_ATTESTATION",
]
ReviewerDecisionType = Literal[
    "APPROVE",
    "REJECT",
    "NEEDS_INFORMATION",
    "RETURN_FOR_REASSIGNMENT",
]


class EvidenceItemRead(BaseModel):
    id: UUID
    mime_type: str
    file_size_bytes: int
    width: int
    height: int
    is_deleted: bool
    retained_until: datetime | None = None
    created_at: datetime


class VerificationRequestRead(BaseModel):
    id: UUID
    visit_id: UUID
    experience_id: UUID
    experience_title: str | None = None
    experience_slug: str | None = None
    category_slug: str | None = None
    verification_method: str
    status: str
    claimed_visit_date: datetime
    user_notes: str | None = None
    submitted_at: datetime
    reviewed_at: datetime | None = None
    decision_reason_code: str | None = None
    evidence_policy_version: str
    verification_rule_version: str
    assurance_level: str
    evidence_items: list[EvidenceItemRead] = Field(default_factory=list)
    can_resubmit: bool = False


class PassportStampSummaryRead(BaseModel):
    id: UUID
    canonical_experience_id: UUID
    experience_id: UUID
    experience_slug: str | None = None
    experience_title: str
    category_slug: str
    category_name: str
    stamp_code: str
    stamp_design_version: str
    verification_method: str | None = None
    status: str
    verified_visit_count: int
    first_verified_at: datetime | None = None
    issued_at: datetime
    revoked_at: datetime | None = None
    reinstated_at: datetime | None = None


class VerifiedVisitHistoryItem(BaseModel):
    visit_id: UUID
    visit_number: int
    visited_at: datetime
    companion_mode: str | None = None
    completion_verification_status: str


class PassportStampDetailResponse(BaseModel):
    stamp: PassportStampSummaryRead
    total_completed_visits: int
    verified_visits: list[VerifiedVisitHistoryItem] = Field(default_factory=list)
    experience_city: str | None = None
    experience_locality: str | None = None
    experience_short_description: str | None = None
    can_revisit: bool = True


class PassportDashboardResponse(BaseModel):
    explorer_since: datetime
    active_stamps_count: int
    total_verified_visits: int
    total_completed_visits: int
    categories_explored: list[str] = Field(default_factory=list)
    stamps: list[PassportStampSummaryRead] = Field(default_factory=list)
    pending_verifications: list[VerificationRequestRead] = Field(default_factory=list)
    private_notice: str = (
        "Your CRAYZ Passport and verification evidence are private by default "
        "and never shared publicly."
    )


class VerificationSubmissionRequest(BaseModel):
    verification_method: VerificationMethodType
    claimed_visit_date: datetime | None = None
    user_notes: str | None = Field(default=None, max_length=1000)
    consent_granted: bool = True
    idempotency_key: str | None = Field(default=None, max_length=128)


class VerificationResubmitRequest(BaseModel):
    claimed_visit_date: datetime | None = None
    user_notes: str | None = Field(default=None, max_length=1000)
    consent_granted: bool = True


class ReviewerVerificationQueueItem(BaseModel):
    id: UUID
    pseudonymous_submitter_ref: str
    experience_id: UUID
    experience_title: str
    verification_method: str
    status: str
    claimed_visit_date: datetime
    submitted_at: datetime
    evidence_count: int
    suspicious_reason_code: str | None = None


class ReviewerVerificationDetail(BaseModel):
    id: UUID
    pseudonymous_submitter_ref: str
    experience_id: UUID
    experience_title: str
    experience_city: str | None = None
    experience_locality: str | None = None
    verification_method: str
    status: str
    claimed_visit_date: datetime
    user_notes: str | None = None
    submitted_at: datetime
    reviewed_at: datetime | None = None
    decision_reason_code: str | None = None
    reviewer_notes: str | None = None
    suspicious_reason_code: str | None = None
    evidence_items: list[EvidenceItemRead] = Field(default_factory=list)


class ReviewerDecisionRequest(BaseModel):
    decision: ReviewerDecisionType
    decision_reason_code: str = Field(min_length=3, max_length=80)
    reviewer_notes: str | None = Field(default=None, max_length=1000)


class ReviewerAssignRequest(BaseModel):
    reviewer_user_id: UUID


class GrantReviewerRoleRequest(BaseModel):
    role: Literal["COMPLETION_REVIEWER", "EXPLORER"]

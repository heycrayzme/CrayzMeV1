export type VerificationMethod =
  | "PHOTO_EVIDENCE"
  | "PARTICIPATION_RECEIPT"
  | "REVIEWER_ATTESTATION"
  | "PROVIDER_ATTESTATION";

export type VerificationStatus =
  | "NOT_SUBMITTED"
  | "PENDING"
  | "NEEDS_INFORMATION"
  | "VERIFIED"
  | "REJECTED"
  | "WITHDRAWN"
  | "REVOKED";

export type ReviewerDecision =
  | "APPROVE"
  | "REJECT"
  | "NEEDS_INFORMATION"
  | "RETURN_FOR_REASSIGNMENT";

export interface EvidenceItemRead {
  id: string;
  mime_type: string;
  file_size_bytes: number;
  width: number;
  height: number;
  is_deleted: boolean;
  retained_until: string | null;
  created_at: string;
}

export interface VerificationRequestRead {
  id: string;
  visit_id: string;
  experience_id: string;
  experience_title: string | null;
  experience_slug: string | null;
  category_slug: string | null;
  verification_method: VerificationMethod;
  status: VerificationStatus;
  claimed_visit_date: string;
  user_notes: string | null;
  submitted_at: string;
  reviewed_at: string | null;
  decision_reason_code: string | null;
  evidence_policy_version: string;
  verification_rule_version: string;
  assurance_level: string;
  evidence_items: EvidenceItemRead[];
  can_resubmit: boolean;
}

export interface PassportStampSummary {
  id: string;
  canonical_experience_id: string;
  experience_id: string;
  experience_slug: string | null;
  experience_title: string;
  category_slug: string;
  category_name: string;
  stamp_code: string;
  stamp_design_version: string;
  verification_method: string | null;
  status: "ACTIVE" | "REVOKED";
  verified_visit_count: number;
  first_verified_at: string | null;
  issued_at: string;
  revoked_at: string | null;
  reinstated_at: string | null;
}

export interface VerifiedVisitHistoryItem {
  visit_id: string;
  visit_number: number;
  visited_at: string;
  companion_mode: string | null;
  completion_verification_status: string;
}

export interface PassportStampDetailResponse {
  stamp: PassportStampSummary;
  total_completed_visits: number;
  verified_visits: VerifiedVisitHistoryItem[];
  experience_city: string | null;
  experience_locality: string | null;
  experience_short_description: string | null;
  can_revisit: boolean;
}

export interface PassportDashboardResponse {
  explorer_since: string;
  active_stamps_count: number;
  total_verified_visits: number;
  total_completed_visits: number;
  categories_explored: string[];
  stamps: PassportStampSummary[];
  pending_verifications: VerificationRequestRead[];
  private_notice: string;
}

export interface ReviewerVerificationQueueItem {
  id: string;
  pseudonymous_submitter_ref: string;
  experience_id: string;
  experience_title: string;
  verification_method: VerificationMethod;
  status: VerificationStatus;
  claimed_visit_date: string;
  submitted_at: string;
  evidence_count: number;
  suspicious_reason_code: string | null;
}

export interface ReviewerVerificationDetail {
  id: string;
  pseudonymous_submitter_ref: string;
  experience_id: string;
  experience_title: string;
  experience_city: string | null;
  experience_locality: string | null;
  verification_method: VerificationMethod;
  status: VerificationStatus;
  claimed_visit_date: string;
  user_notes: string | null;
  submitted_at: string;
  reviewed_at: string | null;
  decision_reason_code: string | null;
  reviewer_notes: string | null;
  suspicious_reason_code: string | null;
  evidence_items: EvidenceItemRead[];
}

export function verificationStatusLabel(status: string): string {
  switch (status) {
    case "NOT_SUBMITTED":
      return "Ready to verify";
    case "PENDING":
      return "Verification submitted";
    case "NEEDS_INFORMATION":
      return "More information needed";
    case "VERIFIED":
      return "Passport stamp earned";
    case "REJECTED":
      return "Not verified";
    case "WITHDRAWN":
      return "Verification withdrawn";
    case "REVOKED":
      return "Verification revoked";
    default:
      return "Ready to verify";
  }
}

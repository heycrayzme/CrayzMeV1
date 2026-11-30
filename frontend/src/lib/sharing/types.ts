export type ShareType =
  | "PERSONALITY_CARD"
  | "PASSPORT_STAMP"
  | "ACHIEVEMENT_CARD"
  | "EXPERIENCE_RECOMMENDATION"
  | "FOUNDING_EXPLORER";

export type ShareStatus = "ACTIVE" | "REVOKED" | "EXPIRED";
export type CardFormat = "square" | "portrait" | "story" | "og";
export type ExpiryDays = 7 | 30 | 90;

export interface ShareOptionalFields {
  include_display_name: boolean;
  include_month_year: boolean;
}

export interface SharePreviewRequest {
  share_type: ShareType;
  source_id?: string | null;
  optional_fields?: ShareOptionalFields;
  campaign_code?: string | null;
}

export interface ShareCreateRequest extends SharePreviewRequest {
  consent_confirmed: boolean;
  expires_in_days?: ExpiryDays;
  idempotency_key?: string | null;
}

export interface SharePreviewResponse {
  share_type: ShareType;
  source_entity_type: string;
  source_entity_id: string;
  payload_schema_version: string;
  card_template_version: string;
  public_payload: Record<string, unknown>;
  consent_notices: string[];
  suggested_filename: string;
  is_development_content?: boolean;
  public_link_allowed?: boolean;
  public_link_restriction_reason?: string | null;
}

export interface ShareEligibilityResponse {
  has_personality: boolean;
  has_founding_explorer: boolean;
}

export interface ShareSummaryRead {
  id: string;
  share_type: ShareType;
  status: ShareStatus;
  source_entity_type: string;
  source_entity_id: string;
  public_payload: Record<string, unknown>;
  consented_at: string;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
  suggested_filename: string;
}

export interface ShareCreatedResponse extends ShareSummaryRead {
  opaque_token: string;
  public_url: string;
}

export interface PublicShareResolutionResponse {
  available: boolean;
  share_type: ShareType | null;
  status: "ACTIVE" | "UNAVAILABLE";
  public_payload: Record<string, unknown> | null;
  cta_label: string;
  cta_href: string;
  message: string | null;
  suggested_filename: string | null;
}

export interface ReferralLinkRead {
  id: string;
  code_hint: string;
  status: string;
  expires_at: string;
  revoked_at: string | null;
  campaign_code: string | null;
  created_at: string;
}

export interface ReferralCreatedResponse extends ReferralLinkRead {
  opaque_code: string;
  referral_url: string;
}

export interface PublicReferralResolutionResponse {
  valid: boolean;
  status: "ACTIVE" | "UNAVAILABLE";
  cta_label: string;
  cta_href: string;
  message: string;
}

export interface PublicCampaignResponse {
  active: boolean;
  campaign_code: string;
  campaign_slug: string;
  name: string;
  public_description: string;
  cta_label: string;
  cta_href: string;
}

export interface AttributionClaimResponse {
  attributed: boolean;
  attribution_type: string | null;
  attribution_policy_version: string;
}

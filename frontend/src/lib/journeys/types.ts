export type JourneyStatus =
  | "SAVED"
  | "SELECTED"
  | "PLANNED"
  | "GOING"
  | "COMPLETED"
  | "CANCELLED";

export type BookingStatus =
  | "NOT_APPLICABLE"
  | "NOT_BOOKED"
  | "BOOKING_LINK_OPENED"
  | "USER_CONFIRMED"
  | "PROVIDER_CONFIRMED"
  | "CANCELLED";

export type CompanionMode = "solo" | "partner" | "friends" | "family" | "group";
export type TransportPreference =
  | "car"
  | "motorcycle"
  | "public_transport"
  | "walking"
  | "cycling"
  | "undecided";
export type WouldRepeatChoice = "YES" | "MAYBE" | "NO";
export type DissatisfactionReason =
  | "PROVIDER_QUALITY"
  | "COST_DISSATISFACTION"
  | "ACCESSIBILITY_ISSUE"
  | "LOGISTICS_ISSUE"
  | "WEATHER_OR_CROWD"
  | "ACTIVITY_NOT_ENJOYED";

export interface JourneyExperienceSummary {
  id: string;
  slug: string;
  title: string;
  short_description: string | null;
  primary_category: string | null;
  primary_category_name: string | null;
  neighborhood: string | null;
  city: string | null;
  duration_minutes: number | null;
  cost_tier: string | null;
  hero_image_url: string | null;
  experience_type?: string | null;
  provider_name?: string | null;
  provider_website?: string | null;
  booking_instructions?: string | null;
}

export interface FeedbackRead {
  id: string;
  visit_id: string | null;
  rating: number | null;
  would_repeat_choice: WouldRepeatChoice | null;
  would_repeat: boolean | null;
  positive_characteristics: string[];
  negative_characteristics: string[];
  dissatisfaction_reason: DissatisfactionReason | null;
  comment: string | null;
  skipped: boolean;
  created_at: string;
  updated_at: string;
}

export interface PublicExperienceReviewItem {
  id: string;
  author_name: string;
  rating: number;
  comment: string | null;
  would_repeat_choice: string | null;
  created_at: string;
}

export interface ExperienceReviewsResponse {
  average_rating: number | null;
  review_count: number;
  reviews: PublicExperienceReviewItem[];
}

export interface ExperienceVisitRead {
  id: string;
  journey_id: string | null;
  experience_id: string;
  experience: JourneyExperienceSummary | null;
  visit_number: number;
  visited_at: string;
  completion_source: string;
  is_retrospective: boolean;
  completion_verification_status: string;
  actual_duration_minutes: number | null;
  actual_cost_minor: number | null;
  companion_mode: CompanionMode | null;
  notes: string | null;
  is_corrected: boolean;
  correction_reason: string | null;
  feedback: FeedbackRead | null;
  created_at: string;
}

export interface JourneyItemRead {
  id: string;
  experience_id: string;
  experience: JourneyExperienceSummary | null;
  status: JourneyStatus;
  source_context: string;
  recommendation_id: string | null;
  recommendation_bucket: string | null;
  planned_for: string | null;
  planned_time: string | null;
  companion_mode: CompanionMode | null;
  participant_count: number | null;
  reminder_preference: string | null;
  notes: string | null;
  started_at: string | null;
  completed_at: string | null;
  cancelled_at: string | null;
  transport_preference?: TransportPreference | null;
  booking_status?: BookingStatus;
  booking_link_opened_at?: string | null;
  booking_confirmed_at?: string | null;
  booking_provider_name?: string | null;
  booking_reference?: string | null;
  booking_amount_minor?: number | null;
  booking_participant_count?: number | null;
  booking_notes?: string | null;
  booking_cancelled_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExperienceLifecycleResponse {
  experience_id: string;
  active_journey: JourneyItemRead | null;
  latest_cancelled_journey: JourneyItemRead | null;
  latest_visit: ExperienceVisitRead | null;
  latest_verification_id: string | null;
  latest_verification_status: string | null;
  passport_stamp_id: string | null;
  passport_stamp_status: string | null;
  repeat_visit_count: number;
  recommended_primary_action:
    | "IM_GOING"
    | "PLAN_SAVED"
    | "START_EXPERIENCE"
    | "COMPLETE_EXPERIENCE"
    | "EARN_PASSPORT_STAMP"
    | "VIEW_VERIFICATION"
    | "VIEW_PASSPORT_STAMP"
    | "PLAN_AGAIN";
}

export interface JourneyDashboardResponse {
  saved: JourneyItemRead[];
  planned: JourneyItemRead[];
  going: JourneyItemRead[];
  completed_visits: ExperienceVisitRead[];
  cancelled: JourneyItemRead[];
  stats: Record<string, number>;
}

export interface LearnedInterestItem {
  category_slug: string;
  category_name: string;
  affinity_score: number;
  source: string;
  sample_count: number;
  excluded_by_user: boolean;
  is_onboarding_interest: boolean;
  last_signal_at: string | null;
}

export interface PersonalIntelligenceResponse {
  rule_version: string;
  personality_type: string | null;
  personality_title: string | null;
  experiences_completed: number;
  repeat_visits_count: number;
  categories_explored: string[];
  onboarding_interests: string[];
  learned_interests: LearnedInterestItem[];
  excluded_categories: string[];
  excluded_activities: string[];
  behavior_personalization_enabled: boolean;
  personalization_reset_at: string | null;
  explanation: string;
}

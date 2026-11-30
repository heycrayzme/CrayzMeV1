export type JourneyStatus =
  | "SAVED"
  | "SELECTED"
  | "PLANNED"
  | "GOING"
  | "COMPLETED"
  | "CANCELLED";

export type CompanionMode = "solo" | "partner" | "friends" | "family" | "group";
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
}

export interface FeedbackRead {
  id: string;
  visit_id: string;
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
  created_at: string;
  updated_at: string;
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

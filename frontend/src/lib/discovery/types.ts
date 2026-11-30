import type { ExperienceCategoryRef, ExperienceMediaPublic } from "@/lib/types";

export interface DiscoveryIntentDraft {
  raw_query: string;
  quick_replies: string[];
  budget_max_minor: number | null;
  available_minutes: number | null;
  companion_mode: string | null;
  starting_city: string;
  created_at: number;
}

export interface StructuredDiscoveryIntent {
  raw_query?: string | null;
  interests?: string[];
  requested_categories?: string[];
  requested_activities?: string[];
  understood_activity_label?: string | null;
  starting_city: string;
  starting_locality?: string | null;
  available_minutes?: number | null;
  budget_max_minor?: number | null;
  budget_scope?: "TOTAL_WITH_TRAVEL" | "ACTIVITY_ONLY" | "FLEXIBLE" | null;
  companion_mode?: string | null;
  group_size?: number | null;
  transport_modes?: string[];
  max_distance_km?: number | null;
  novelty_preference?: "FAMILIAR" | "BALANCED" | "ADVENTUROUS" | null;
  difficulty_preference?: "EASY" | "MODERATE" | "CHALLENGING" | "EXPERT" | null;
  experience_format?: "DIY" | "HOSTED" | "BOTH" | null;
  preferred_date?: string | null;
  accessibility_required?: boolean;
  age_of_youngest?: number | null;
  excluded_experience_ids?: string[];
  exclude_completed?: boolean;
  quick_replies?: string[];
  uses_saved_profile_defaults?: boolean;
}

export interface RecommendationCardPayload {
  recommendation_id?: string | null;
  recommendation_type: "SAFE_BET" | "ADJACENT" | "WILDCARD";
  rank_order: number;
  experience_id: string;
  slug: string;
  title: string;
  short_description: string;
  primary_category: ExperienceCategoryRef | null;
  categories: ExperienceCategoryRef[];
  city: string;
  locality: string | null;
  location_name: string;
  estimated_cost_min_minor: number | null;
  estimated_cost_max_minor: number | null;
  currency: string;
  cost_basis: string;
  cost_type: string;
  estimated_duration_minutes: number | null;
  duration_max_minutes: number | null;
  estimated_travel_duration_minutes: number | null;
  straight_line_distance_km: number | null;
  experience_type: string;
  offering_type: string;
  difficulty: string | null;
  suitable_companions: string[];
  risk_level: string;
  last_verified_at: string;
  primary_media: ExperienceMediaPublic | null;
  explanation: string;
  match_type?: "EXACT" | "CLOSEST" | "ALTERNATIVE";
  matched_attributes?: string[];
  unmatched_preferences?: string[];
  match_explanation?: string | null;
  reason_codes: string[];
  limitations: string[];
  relevance_score: number;
}

export interface DiscoveryRecommendationResponse {
  discovery_request_id: string;
  strategy_version: string;
  recommendation_strategy_version?: string;
  match_summary_type?: "EXACT" | "MIXED" | "CLOSEST" | "ALTERNATIVE" | "NONE";
  recommendation_count: number;
  normalized_intent: {
    starting_city: string;
    starting_locality: string | null;
    requested_categories: string[];
    requested_activities?: string[];
    understood_activity_label?: string | null;
    category_intent_strength?: "EXPLORATORY" | "PREFERENCE" | "HARD_REQUIREMENT";
    motivations?: string[];
    interests: string[];
    available_minutes: number | null;
    budget_max_minor: number | null;
    companion_mode: string | null;
    experience_format: string | null;
    novelty_preference: string;
    uses_saved_profile_defaults: boolean;
  };
  recommendations: RecommendationCardPayload[];
  unfulfilled_reason_codes: string[];
  status_message: string;
  suggested_clarifications: string[];
  requires_user_confirmation?: boolean;
  conflict_detected?: string | null;
  suggested_constraint_changes?: string[];
}

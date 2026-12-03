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
  ticketing_url?: string | null;
  ticketing_label?: string | null;
  external_booking_links?: Array<{ label: string; url: string }>;
  applicable_dates?: string | null;
  live_validation_status?: string;
  live_advisories?: Array<{
    advisory_type?: string;
    severity?: string;
    headline?: string;
    details?: string;
    recommended_transport?: string | null;
    effective_period?: string;
    source_url?: string | null;
  }>;
  verification_sources?: Array<{ label: string; url: string }>;
  recommended_transport?: string | null;
  execution_mode?: string;
  supervision_required?: boolean;
  materials?: Array<{
    material_id: string;
    material_name: string;
    requirement_type: string;
    household_alternative?: string | null;
    user_already_has?: boolean;
  }>;
  recommended_products?: Array<{
    product_id: string;
    title: string;
    slug: string;
    price_minor: number | null;
    currency: string;
    price_verified: boolean;
    stock_status: string;
    purchase_url?: string | null;
    rental_url?: string | null;
    is_rental: boolean;
    is_sponsored: boolean;
    is_affiliate: boolean;
    disclosure_label?: string | null;
  }>;
  mobility_options?: Array<{
    mode: string;
    provider_name: string;
    fare_label: string;
    is_estimated: boolean;
    return_journey_note?: string | null;
    last_mile_note?: string | null;
    booking_url?: string | null;
  }>;
  cost_breakdown?: {
    group_size: number;
    currency: string;
    mandatory_cost_minor: number;
    optional_cost_minor: number;
    total_estimated_min_minor: number;
    total_estimated_max_minor: number;
    has_unconfirmed_prices: boolean;
  } | null;
  readiness_checklist?: {
    items: string[];
    disclaimer: string;
  } | null;
  pulse_summary?: {
    suppressed_low_volume: boolean;
    unique_views: number | null;
    explicit_interest: number | null;
    is_venue_crowd_measurement: boolean;
    note: string;
  } | null;
}

export interface DiscoveryComboStop {
  stop_order: number;
  intent_segment: string;
  experience_id: string;
  slug: string;
  title: string;
  locality: string | null;
  estimated_duration_minutes: number | null;
  estimated_cost_min_minor: number | null;
  ticketing_url?: string | null;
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
  weather_context?: {
    date: string;
    city: string;
    is_rainy: boolean;
    rain_probability_pct: number | null;
    weather_summary: string;
    source: string;
  } | null;
  batch_urgency_note?: string | null;
  combo_bundle?: {
    title: string;
    locality: string;
    stop_count: number;
    total_duration_minutes: number;
    total_cost_min_minor: number;
    stops: DiscoveryComboStop[];
  } | null;
  resolved_visit_date?: string | null;
  replacement_notices?: string[];
}

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface CategoryPublic {
  id: string;
  slug: string;
  name: string;
  description: string;
  icon_name: string | null;
  display_order: number;
  published_experience_count: number;
}

export interface CategoryListResponse {
  items: CategoryPublic[];
  total_items: number;
}

export interface ExperienceCategoryRef {
  slug: string;
  name: string;
  is_primary: boolean;
}

export interface ExperienceMediaPublic {
  media_type: string;
  url: string;
  alt_text: string;
  caption?: string | null;
  creator_name?: string | null;
  source_url?: string | null;
  attribution_text: string | null;
  license_name: string | null;
  width?: number | null;
  height?: number | null;
  is_primary: boolean;
}

export interface ExperienceProviderPublic {
  name: string;
  website: string | null;
  public_contact: string | null;
  eligibility_status: string;
}

export interface ExperienceSourcePublic {
  source_type: string;
  source_title: string;
  source_url: string | null;
  observed_at: string | null;
  verified_at: string | null;
}

export interface ExperienceSummary {
  id: string;
  slug: string;
  title: string;
  short_description: string;
  city: string;
  state: string;
  country: string;
  locality?: string | null;
  location_name: string;
  experience_type: "DIY" | "HOSTED" | "BOTH" | string;
  offering_type?: string;
  estimated_cost_min_minor: number | null;
  estimated_cost_max_minor: number | null;
  currency: string;
  cost_basis?: string;
  cost_type?: string;
  estimated_duration_minutes: number | null;
  duration_max_minutes?: number | null;
  difficulty: string | null;
  suitable_companions: string[];
  categories: ExperienceCategoryRef[];
  primary_media: ExperienceMediaPublic | null;
  last_verified_at: string;
}

export interface ExperienceDetail extends ExperienceSummary {
  detailed_description: string;
  address_or_meeting_point?: string | null;
  latitude: string | null;
  longitude: string | null;
  schedule_summary?: string | null;
  operating_days?: string[];
  event_start_at?: string | null;
  event_end_at?: string | null;
  entry_fee_minor?: number | null;
  equipment_fee_minor?: number | null;
  booking_fee_minor?: number | null;
  estimated_transport_cost_minor?: number | null;
  cost_inclusions?: string[];
  cost_exclusions?: string[];
  pricing_verified_at?: string | null;
  pricing_source?: string | null;
  pricing_confidence?: string | null;
  estimated_travel_duration_minutes: number | null;
  travel_duration_assumptions: string | null;
  transport_options: string[];
  best_time_to_visit: string | null;
  seasonality: string | null;
  opening_hours: Record<string, unknown> | null;
  access_restrictions: string | null;
  safety_information: string | null;
  safety_precautions?: string | null;
  accessibility_information: string | null;
  accessibility_confirmed?: boolean;
  age_min?: number | null;
  age_max?: number | null;
  age_suitability_confirmed?: boolean;
  fitness_requirements?: string | null;
  indoor_outdoor?: string | null;
  weather_sensitive?: boolean;
  how_to_reach?: string | null;
  public_transport_guidance?: string | null;
  parking_info?: string | null;
  what_to_carry?: string[];
  preparation_instructions?: string | null;
  diy_instructions: string | null;
  booking_instructions?: string | null;
  cancellation_policy?: string | null;
  external_booking_links: Array<Record<string, string>>;
  is_expired?: boolean;
  temporal_status?: string;
  applicable_dates?: string | null;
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
  execution_mode?: string;
  grade_min?: number | null;
  grade_max?: number | null;
  supervision_required?: boolean;
  learning_outcomes?: string[];
  completion_criteria?: string[];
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
    description: string;
    price_minor: number | null;
    currency: string;
    price_verified: boolean;
    stock_status: string;
    delivery_days_min?: number | null;
    delivery_days_max?: number | null;
    purchase_url?: string | null;
    rental_url?: string | null;
    is_rental: boolean;
    is_sponsored: boolean;
    is_affiliate: boolean;
    disclosure_label?: string | null;
    safety_notes?: string | null;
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
  risk_level?: string;
  verification_scope?: string | null;
  evidence_confidence?: string | null;
  provider?: ExperienceProviderPublic | null;
  sources?: ExperienceSourcePublic[];
  media_attribution: Array<Record<string, string>>;
  media_items: ExperienceMediaPublic[];
}

export interface ExperienceListResponse {
  items: ExperienceSummary[];
  pagination: PaginationMeta;
  applied_filters: Record<string, string | null>;
}

export interface PlatformConfigResponse {
  product_name: string;
  primary_tagline: string;
  secondary_tagline: string;
  supported_geography: string;
  api_version: string;
  features: {
    guest_discovery: boolean;
    auth_enabled: boolean;
    public_registration: boolean;
    maps_enabled: boolean;
    ai_personalization_enabled: boolean;
  };
}

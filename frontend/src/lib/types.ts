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
  attribution_text: string | null;
  license_name: string | null;
  is_primary: boolean;
}

export interface ExperienceSummary {
  id: string;
  slug: string;
  title: string;
  short_description: string;
  city: string;
  state: string;
  country: string;
  location_name: string;
  experience_type: "DIY" | "HOSTED" | "BOTH" | string;
  estimated_cost_min_minor: number | null;
  estimated_cost_max_minor: number | null;
  currency: string;
  estimated_duration_minutes: number | null;
  difficulty: string | null;
  suitable_companions: string[];
  categories: ExperienceCategoryRef[];
  primary_media: ExperienceMediaPublic | null;
  last_verified_at: string;
}

export interface ExperienceDetail extends ExperienceSummary {
  detailed_description: string;
  latitude: string | null;
  longitude: string | null;
  estimated_travel_duration_minutes: number | null;
  travel_duration_assumptions: string | null;
  transport_options: string[];
  best_time_to_visit: string | null;
  seasonality: string | null;
  opening_hours: Record<string, unknown> | null;
  access_restrictions: string | null;
  safety_information: string | null;
  accessibility_information: string | null;
  diy_instructions: string | null;
  external_booking_links: Array<Record<string, string>>;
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

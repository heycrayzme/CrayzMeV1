export type AuthStatus =
  | "loading"
  | "unauthenticated"
  | "needs_registration"
  | "authenticated";

export interface UserProfile {
  id: string;
  display_name: string | null;
  email: string | null;
  avatar_url: string | null;
  home_city: string;
  locality: string | null;
  status: string;
  role: string;
  crayz_personality_type: string | null;
  onboarding_status: "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED" | string;
  onboarding_version: string;
  onboarding_completed_at: string | null;
  adult_eligibility_confirmed: boolean;
  terms_accepted_version: string | null;
  terms_accepted_at: string | null;
  privacy_acknowledged_version: string | null;
  privacy_acknowledged_at: string | null;
  marketing_consent: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserPreferences {
  user_id: string;
  preferred_city: string;
  preferred_locality: string | null;
  preferred_categories: string[];
  preferred_companion_modes: string[];
  preferred_transport: string[];
  budget_min_minor: number | null;
  budget_max_minor: number | null;
  budget_currency: string;
  preferred_duration_minutes: number | null;
  max_travel_minutes: number | null;
  exploration_preference: string | null;
  preferred_difficulty: string | null;
  preferred_experience_format: string | null;
  accessibility_needs: Record<string, unknown>;
  preference_source: string;
  updated_at: string;
}

export interface OnboardingReadiness {
  onboarding_status: string;
  onboarding_version: string;
  completed_sections: string[];
  missing_core_fields: string[];
  ready_for_recommendations: boolean;
}

export interface BootstrapPayload {
  terms_accepted: boolean;
  terms_version: string;
  privacy_acknowledged: boolean;
  privacy_version: string;
  adult_eligibility_confirmed: boolean;
  marketing_consent: boolean;
  home_city?: string;
}

export interface AuthSessionResponse {
  authenticated: boolean;
  provisioned: boolean;
  provider: string;
  user: UserProfile | null;
}

export interface BootstrapResponse {
  is_new_user: boolean;
  user: UserProfile;
}

export interface ProfileUpdatePayload {
  display_name?: string | null;
  home_city?: string | null;
  locality?: string | null;
  marketing_consent?: boolean;
}

export interface PreferencesUpdatePayload {
  preferred_city?: string | null;
  preferred_locality?: string | null;
  preferred_categories?: string[];
  preferred_companion_modes?: string[];
  preferred_transport?: string[];
  budget_min_minor?: number | null;
  budget_max_minor?: number | null;
  preferred_duration_minutes?: number | null;
  max_travel_minutes?: number | null;
  exploration_preference?: string | null;
  preferred_difficulty?: string | null;
  preferred_experience_format?: string | null;
  crayz_personality_type?: string | null;
}

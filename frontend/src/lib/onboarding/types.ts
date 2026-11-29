export interface OptionItem {
  id: string;
  label: string;
  description?: string | null;
}

export interface PersonalityDefinitionPublic {
  id: string;
  display_name: string;
  short_description: string;
  template_description: string;
  icon_name: string;
  visual_theme: string;
  suggested_categories: string[];
}

export interface OnboardingConfig {
  onboarding_version: string;
  total_steps: number;
  supported_steps: OptionItem[];
  interest_options: OptionItem[];
  companion_options: OptionItem[];
  social_preference_options: OptionItem[];
  time_options: OptionItem[];
  budget_options: OptionItem[];
  locality_suggestions: string[];
  transport_options: OptionItem[];
  travel_radius_options: OptionItem[];
  novelty_options: OptionItem[];
  difficulty_options: OptionItem[];
  experience_format_options: OptionItem[];
  accessibility_options: OptionItem[];
  personalities: PersonalityDefinitionPublic[];
}

export interface OnboardingPreferencesPayload {
  preferred_categories: string[];
  open_to_anything: boolean;
  preferred_companion_modes: string[];
  social_preferences: string[];
  preferred_duration_minutes: number | null;
  time_flexible: boolean;
  budget_min_minor: number | null;
  budget_max_minor: number | null;
  budget_scope: "TOTAL_WITH_TRAVEL" | "ACTIVITY_ONLY" | "FLEXIBLE" | null;
  preferred_city: string | null;
  preferred_locality: string | null;
  preferred_transport: string[];
  travel_radius_km: number | null;
  exploration_preference: "FAMILIAR" | "BALANCED" | "ADVENTUROUS" | null;
  preferred_difficulty: "EASY" | "MODERATE" | "CHALLENGING" | "EXPERT" | null;
  preferred_experience_format: "DIY" | "HOSTED" | "BOTH" | null;
  accessibility_needs: Record<string, unknown>;
  adaptive_answers: Record<string, string>;
  skipped_sections: string[];
}

export interface PersonalityResult {
  primary_id: string;
  primary_name: string;
  secondary_id: string | null;
  secondary_name: string | null;
  short_description: string;
  template_description: string;
  icon_name: string;
  visual_theme: string;
  suggested_categories: string[];
  reason_codes: string[];
  rule_version: string;
  is_fun_exploration_profile: boolean;
}

export interface CompletenessResult {
  percentage: number;
  completed_dimensions: string[];
  missing_dimensions: string[];
  suggested_next_action: string | null;
}

export interface EarnedAchievement {
  code: string;
  title: string;
  description: string;
  earned_at: string;
}

export interface GamificationSummary {
  xp_balance: number;
  current_level: string;
  next_level: string | null;
  next_level_threshold: number | null;
  xp_to_next_level: number;
  progress_percent: number;
  achievements: EarnedAchievement[];
}

export interface OnboardingState {
  onboarding_status: "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED" | string;
  onboarding_version: string;
  current_step: number;
  state_version: number;
  completed_sections: string[];
  missing_core_fields: string[];
  skipped_sections: string[];
  completeness: CompletenessResult;
  personality: PersonalityResult | null;
  preferred_display_personality: string | null;
  ready_for_recommendations: boolean;
  started_at: string | null;
  completed_at: string | null;
}

export interface OnboardingCompleteResponse {
  state: OnboardingState;
  personality: PersonalityResult;
  completeness: CompletenessResult;
  gamification: GamificationSummary;
  xp_awarded_now: number;
  achievement_unlocked_now: boolean;
}

export interface PersonalityPreviewResponse {
  personality: PersonalityResult;
  completeness: CompletenessResult;
}

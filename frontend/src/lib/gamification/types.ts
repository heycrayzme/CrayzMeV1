export interface EarnedAchievementPublic {
  code: string;
  title: string;
  description: string;
  earned_at: string;
  icon_key?: string | null;
  achievement_category?: string;
  status?: string;
}

export interface AchievementCatalogItem {
  code: string;
  title: string;
  description: string;
  criteria_summary: string;
  icon_key: string;
  achievement_category: string;
  earned: boolean;
  status: string | null;
  earned_at: string | null;
  revoked_at: string | null;
  current_progress: number;
  target_progress: number;
}

export interface XPLedgerEntryRead {
  id: string;
  source_type: string;
  xp_delta: number;
  description: string;
  reason_code: string | null;
  reward_policy_version: string;
  canonical_experience_id: string | null;
  effective_at: string;
  created_at: string;
}

export interface XPHistoryResponse {
  xp_balance: number;
  total_count: number;
  items: XPLedgerEntryRead[];
}

export interface GamificationPreferences {
  hide_xp_display: boolean;
  hide_achievement_progress: boolean;
  disable_celebratory_animations: boolean;
  disable_achievement_notifications: boolean;
}

export interface GamificationSummaryResponse {
  xp_balance: number;
  current_level: string;
  next_level: string | null;
  next_level_threshold: number | null;
  xp_to_next_level: number;
  progress_percent: number;
  achievements: EarnedAchievementPublic[];
  reward_policy_version?: string;
  level_policy_version?: string;
  current_level_min_xp?: number;
  highest_level?: string;
  active_stamps_count?: number;
  verified_categories_count?: number;
  preferences?: GamificationPreferences;
}

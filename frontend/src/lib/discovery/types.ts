export interface DiscoveryIntentDraft {
  raw_query: string;
  quick_replies: string[];
  budget_max_minor: number | null;
  available_minutes: number | null;
  companion_mode: string | null;
  starting_city: string;
  created_at: number;
}

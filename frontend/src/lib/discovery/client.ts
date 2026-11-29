import type { DiscoveryIntentDraft } from "@/lib/discovery/types";

const DISCOVERY_DRAFT_KEY = "crayzme_discovery_draft_v1";
const DRAFT_TTL_MS = 4 * 60 * 60 * 1000;

export function saveDiscoveryDraft(draft: Omit<DiscoveryIntentDraft, "created_at">): void {
  if (typeof window === "undefined") return;
  const record: DiscoveryIntentDraft = {
    ...draft,
    created_at: Date.now(),
  };
  try {
    window.sessionStorage.setItem(DISCOVERY_DRAFT_KEY, JSON.stringify(record));
  } catch {
    // Ignore storage errors gracefully.
  }
}

export function loadDiscoveryDraft(): DiscoveryIntentDraft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(DISCOVERY_DRAFT_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as DiscoveryIntentDraft;
    if (!parsed.created_at || Date.now() - parsed.created_at > DRAFT_TTL_MS) {
      window.sessionStorage.removeItem(DISCOVERY_DRAFT_KEY);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function clearDiscoveryDraft(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(DISCOVERY_DRAFT_KEY);
  } catch {
    // Ignore.
  }
}

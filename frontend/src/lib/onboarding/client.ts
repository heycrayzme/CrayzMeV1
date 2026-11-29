import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  GamificationSummary,
  OnboardingCompleteResponse,
  OnboardingConfig,
  OnboardingPreferencesPayload,
  OnboardingState,
  PersonalityPreviewResponse,
} from "@/lib/onboarding/types";

const GUEST_ONBOARDING_KEY = "crayzme_guest_onboarding_v1";
const GUEST_TTL_MS = 24 * 60 * 60 * 1000;

export function emptyOnboardingPreferences(): OnboardingPreferencesPayload {
  return {
    preferred_categories: [],
    open_to_anything: false,
    preferred_companion_modes: [],
    social_preferences: [],
    preferred_duration_minutes: null,
    time_flexible: false,
    budget_min_minor: null,
    budget_max_minor: null,
    budget_scope: null,
    preferred_city: "Bengaluru",
    preferred_locality: null,
    preferred_transport: [],
    travel_radius_km: null,
    exploration_preference: null,
    preferred_difficulty: null,
    preferred_experience_format: null,
    accessibility_needs: {},
    adaptive_answers: {},
    skipped_sections: [],
  };
}

export interface GuestOnboardingDraft {
  step: number;
  preferences: OnboardingPreferencesPayload;
  preview: PersonalityPreviewResponse | null;
  expiresAt: number;
}

export function saveGuestOnboardingDraft(
  step: number,
  preferences: OnboardingPreferencesPayload,
  preview: PersonalityPreviewResponse | null,
): void {
  if (typeof window === "undefined") return;
  // Never store sensitive accessibility requirements or auth tokens in guest browser storage.
  const sanitizedPreferences: OnboardingPreferencesPayload = {
    ...preferences,
    accessibility_needs: {},
  };
  const draft: GuestOnboardingDraft = {
    step,
    preferences: sanitizedPreferences,
    preview,
    expiresAt: Date.now() + GUEST_TTL_MS,
  };
  try {
    window.localStorage.setItem(GUEST_ONBOARDING_KEY, JSON.stringify(draft));
  } catch {
    // Ignore storage quota errors gracefully.
  }
}

export function loadGuestOnboardingDraft(): GuestOnboardingDraft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(GUEST_ONBOARDING_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as GuestOnboardingDraft;
    if (!parsed.expiresAt || Date.now() > parsed.expiresAt) {
      window.localStorage.removeItem(GUEST_ONBOARDING_KEY);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function clearGuestOnboardingDraft(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(GUEST_ONBOARDING_KEY);
  } catch {
    // Ignore.
  }
}

async function onboardingFetch<T>(
  path: string,
  init: RequestInit = {},
  token?: string,
): Promise<T> {
  const { apiBaseUrl } = getFrontendConfig();
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init.headers,
      },
      cache: "no-store",
    });
  } catch {
    throw new ApiClientError("Unable to reach the CRAYZME service.", 503, "network_error");
  }

  if (!response.ok) {
    let code = `http_${response.status}`;
    let message = `Request failed with status ${response.status}.`;
    try {
      const errBody = (await response.json()) as {
        error?: { code?: string; message?: string };
      };
      if (errBody.error?.code) code = errBody.error.code;
      if (errBody.error?.message) message = errBody.error.message;
    } catch {
      // Preserve safe fallback message.
    }
    throw new ApiClientError(message, response.status, code);
  }

  return (await response.json()) as T;
}

export function fetchOnboardingConfig(): Promise<OnboardingConfig> {
  return onboardingFetch<OnboardingConfig>("/api/v1/onboarding/config", { method: "GET" });
}

export function previewGuestPersonality(
  preferences: OnboardingPreferencesPayload,
): Promise<PersonalityPreviewResponse> {
  return onboardingFetch<PersonalityPreviewResponse>("/api/v1/onboarding/personality/preview", {
    method: "POST",
    body: JSON.stringify(preferences),
  });
}

export function fetchMyOnboardingState(token: string): Promise<OnboardingState> {
  return onboardingFetch<OnboardingState>("/api/v1/me/onboarding", { method: "GET" }, token);
}

export function saveOnboardingProgress(
  token: string,
  payload: {
    current_step: number;
    expected_state_version?: number;
    preferences: OnboardingPreferencesPayload;
  },
): Promise<OnboardingState> {
  return onboardingFetch<OnboardingState>(
    "/api/v1/me/onboarding/progress",
    { method: "PATCH", body: JSON.stringify(payload) },
    token,
  );
}

export function completeOnboarding(
  token: string,
  payload: {
    preferences: OnboardingPreferencesPayload;
    expected_state_version?: number;
    replace_existing?: boolean;
  },
): Promise<OnboardingCompleteResponse> {
  return onboardingFetch<OnboardingCompleteResponse>(
    "/api/v1/me/onboarding/complete",
    { method: "POST", body: JSON.stringify(payload) },
    token,
  );
}

export function recalculatePersonality(token: string): Promise<OnboardingState> {
  return onboardingFetch<OnboardingState>(
    "/api/v1/me/onboarding/recalculate-personality",
    { method: "POST" },
    token,
  );
}

export function fetchGamificationSummary(token: string): Promise<GamificationSummary> {
  return onboardingFetch<GamificationSummary>(
    "/api/v1/me/gamification/summary",
    { method: "GET" },
    token,
  );
}

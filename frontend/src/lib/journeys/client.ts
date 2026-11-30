import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type { DiscoveryRecommendationResponse } from "@/lib/discovery/types";
import type {
  CompanionMode,
  DissatisfactionReason,
  ExperienceVisitRead,
  FeedbackRead,
  JourneyDashboardResponse,
  JourneyItemRead,
  PersonalIntelligenceResponse,
  WouldRepeatChoice,
} from "@/lib/journeys/types";

const JOURNEY_CACHE_KEY = "crayzme_journey_cache_v1";

export function clearJourneyClientCache(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(JOURNEY_CACHE_KEY);
  } catch {
    // Ignore storage errors.
  }
}

async function journeyFetch<T>(
  path: string,
  token: string | null,
  init: RequestInit = {},
): Promise<T> {
  if (!token) {
    throw new ApiClientError("Sign in to access your private journey.", 401);
  }
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string; message?: string };
      detail = body.detail || body.message || detail;
    } catch {
      // ignore json parse error
    }
    throw new ApiClientError(detail, res.status);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export async function fetchMyJourney(token: string | null): Promise<JourneyDashboardResponse> {
  return journeyFetch<JourneyDashboardResponse>("/me/journey", token);
}

export async function saveExperienceToJourney(
  token: string | null,
  payload: {
    experience_id: string;
    source_context?: string;
    recommendation_id?: string | null;
    recommendation_bucket?: string | null;
    status?: "SAVED" | "SELECTED";
    notes?: string | null;
  },
): Promise<JourneyItemRead> {
  return journeyFetch<JourneyItemRead>("/me/journey/save", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function removeSavedJourney(
  token: string | null,
  journeyId: string,
): Promise<void> {
  return journeyFetch<void>(`/me/journey/${encodeURIComponent(journeyId)}`, token, {
    method: "DELETE",
  });
}

export async function planJourneyItem(
  token: string | null,
  journeyId: string,
  payload: {
    planned_for?: string | null;
    planned_time?: string | null;
    companion_mode?: CompanionMode | null;
    participant_count?: number | null;
    reminder_preference?: string | null;
    notes?: string | null;
  },
): Promise<JourneyItemRead> {
  return journeyFetch<JourneyItemRead>(`/me/journey/${encodeURIComponent(journeyId)}/plan`, token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function startJourneyItem(
  token: string | null,
  journeyId: string,
): Promise<JourneyItemRead> {
  return journeyFetch<JourneyItemRead>(
    `/me/journey/${encodeURIComponent(journeyId)}/start`,
    token,
    { method: "POST" },
  );
}

export async function cancelJourneyItem(
  token: string | null,
  journeyId: string,
  reason?: string,
): Promise<JourneyItemRead> {
  return journeyFetch<JourneyItemRead>(
    `/me/journey/${encodeURIComponent(journeyId)}/cancel`,
    token,
    {
      method: "POST",
      body: JSON.stringify({ reason: reason ?? null }),
    },
  );
}

export async function completeJourneyItem(
  token: string | null,
  journeyId: string,
  payload: {
    visited_at?: string | null;
    actual_duration_minutes?: number | null;
    actual_cost_minor?: number | null;
    companion_mode?: CompanionMode | null;
    notes?: string | null;
    idempotency_key?: string | null;
  },
): Promise<ExperienceVisitRead> {
  return journeyFetch<ExperienceVisitRead>(
    `/me/journey/${encodeURIComponent(journeyId)}/complete`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function createRetrospectiveVisit(
  token: string | null,
  payload: {
    experience_id: string;
    visited_at: string;
    actual_duration_minutes?: number | null;
    actual_cost_minor?: number | null;
    companion_mode?: CompanionMode | null;
    notes?: string | null;
    idempotency_key?: string | null;
  },
): Promise<ExperienceVisitRead> {
  return journeyFetch<ExperienceVisitRead>("/me/visits", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function submitVisitFeedback(
  token: string | null,
  visitId: string,
  payload: {
    rating?: number | null;
    would_repeat_choice?: WouldRepeatChoice | null;
    positive_characteristics?: string[];
    negative_characteristics?: string[];
    dissatisfaction_reason?: DissatisfactionReason | null;
    comment?: string | null;
    skipped?: boolean;
  },
): Promise<FeedbackRead> {
  return journeyFetch<FeedbackRead>(
    `/me/visits/${encodeURIComponent(visitId)}/feedback`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function correctVisit(
  token: string | null,
  visitId: string,
  payload: {
    visited_at?: string | null;
    notes?: string | null;
    mark_cancelled?: boolean;
    correction_reason: string;
  },
): Promise<ExperienceVisitRead> {
  return journeyFetch<ExperienceVisitRead>(
    `/me/visits/${encodeURIComponent(visitId)}/correct`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function fetchPersonalIntelligence(
  token: string | null,
): Promise<PersonalIntelligenceResponse> {
  return journeyFetch<PersonalIntelligenceResponse>("/me/personal-intelligence", token);
}

export async function updatePersonalIntelligencePreferences(
  token: string | null,
  payload: {
    behavior_personalization_enabled?: boolean;
    excluded_activities?: string[];
    correct_category?: string;
    corrected_action?: "BOOST" | "REDUCE" | "EXCLUDE" | "INCLUDE";
  },
): Promise<PersonalIntelligenceResponse> {
  return journeyFetch<PersonalIntelligenceResponse>(
    "/me/personal-intelligence/preferences",
    token,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
  );
}

export async function resetPersonalIntelligence(
  token: string | null,
): Promise<PersonalIntelligenceResponse> {
  return journeyFetch<PersonalIntelligenceResponse>("/me/personal-intelligence/reset", token, {
    method: "POST",
  });
}

export async function fetchNextExperienceRecommendations(
  token: string | null,
  payload: {
    mood?: string | null;
    budget?: string | null;
    companion_mode?: CompanionMode | null;
    time_available_minutes?: number | null;
    preferred_category?: string | null;
    novelty_mode?: "balanced" | "fresh" | "similar";
  },
): Promise<DiscoveryRecommendationResponse> {
  return journeyFetch<DiscoveryRecommendationResponse>(
    "/me/discovery/next-experience",
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

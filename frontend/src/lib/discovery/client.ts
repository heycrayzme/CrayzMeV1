import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  DiscoveryIntentDraft,
  DiscoveryRecommendationResponse,
  StructuredDiscoveryIntent,
} from "@/lib/discovery/types";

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

export async function fetchDiscoveryRecommendations(
  payload: {
    intent: StructuredDiscoveryIntent;
    session_preferences?: Record<string, unknown> | null;
    session_key?: string | null;
  },
  token?: string | null,
): Promise<DiscoveryRecommendationResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}/api/v1/discovery/recommendations`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(payload),
      cache: "no-store",
    });
  } catch {
    throw new ApiClientError("Unable to reach the discovery service.", 503, "network_error");
  }

  if (!response.ok) {
    let message = "Could not load recommendations.";
    let code = `http_${response.status}`;
    try {
      const body = (await response.json()) as { error?: { message?: string; code?: string } };
      if (body.error?.message) message = body.error.message;
      if (body.error?.code) code = body.error.code;
    } catch {
      // ignore
    }
    throw new ApiClientError(message, response.status, code);
  }
  return (await response.json()) as DiscoveryRecommendationResponse;
}

export async function recordDiscoveryEvent(
  event: {
    event_type: string;
    discovery_request_id?: string;
    experience_id?: string;
    metadata?: Record<string, string>;
  },
  token?: string | null,
): Promise<void> {
  const { apiBaseUrl } = getFrontendConfig();
  try {
    await fetch(`${apiBaseUrl}/api/v1/discovery/analytics/events`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(event),
    });
  } catch {
    // Analytics must never block UX.
  }
}

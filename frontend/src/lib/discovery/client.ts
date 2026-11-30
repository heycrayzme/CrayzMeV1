import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  DiscoveryIntentDraft,
  DiscoveryRecommendationResponse,
  StructuredDiscoveryIntent,
} from "@/lib/discovery/types";

const DISCOVERY_DRAFT_KEY = "crayzme_discovery_draft_v1";
const DISCOVERY_SESSION_KEY = "crayzme_discovery_session_key_v1";
const DRAFT_TTL_MS = 4 * 60 * 60 * 1000;

export function getOrCreateDiscoverySessionKey(): string {
  if (typeof window === "undefined") return "guest-ssr";
  try {
    const existing = window.sessionStorage.getItem(DISCOVERY_SESSION_KEY);
    if (existing) return existing;
    const created = `sess_${Math.random().toString(36).slice(2, 12)}_${Date.now().toString(36)}`;
    window.sessionStorage.setItem(DISCOVERY_SESSION_KEY, created);
    return created;
  } catch {
    return "guest-default";
  }
}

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

export interface DiscoveryMessagePublic {
  id: string;
  role: "USER" | "ASSISTANT" | "SYSTEM";
  content: string;
  extracted_intent_json: Record<string, unknown>;
  discovery_request_id: string | null;
  created_at: string;
}

export interface DiscoveryConversationStateResponse {
  conversation_id: string;
  title: string;
  temporary_overrides: Record<string, unknown>;
  messages: DiscoveryMessagePublic[];
}

export interface PendingPermanentUpdate {
  confirmation_id: string;
  field_key: string;
  summary: string;
  current_value: unknown;
  proposed_value: unknown;
}

export interface LifecycleConfirmationPayload {
  confirmation_token: string;
  action: string;
  experience_id: string;
  experience_title: string;
  resolved_date_iso: string | null;
  resolved_date_label: string | null;
  prompt: string;
}

export interface ConfirmLifecycleResponse {
  status: string;
  message: string;
  action: string;
  journey_id: string | null;
  visit_id: string | null;
  redirect_href: string;
}

export interface AskCrayzTurnResponse {
  action: string;
  assistant_message: string;
  used_llm: boolean;
  fallback_reason: string | null;
  conversation: DiscoveryConversationStateResponse;
  discovery_response: DiscoveryRecommendationResponse | null;
  pending_permanent_update: PendingPermanentUpdate | null;
  lifecycle_confirmation?: LifecycleConfirmationPayload | null;
}

export const DISCOVERY_SYNC_EVENT = "crayzme:discovery-updated";

export function broadcastDiscoveryUpdate(payload: {
  discoveryResponse?: DiscoveryRecommendationResponse | null;
  temporaryOverrides?: Record<string, unknown>;
}): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(DISCOVERY_SYNC_EVENT, { detail: payload }));
}

export function clearPrivateDiscoveryClientState(): void {
  clearDiscoveryDraft();
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(DISCOVERY_SESSION_KEY);
  } catch {
    // ignore
  }
}

export async function fetchActiveConversation(
  token?: string | null,
): Promise<DiscoveryConversationStateResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/discovery/conversations/active`, {
    headers: {
      Accept: "application/json",
      "X-Discovery-Session": getOrCreateDiscoverySessionKey(),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    cache: "no-store",
  });
  if (!res.ok) throw new ApiClientError("Could not load Ask CRAYZ session.", res.status);
  return (await res.json()) as DiscoveryConversationStateResponse;
}

export async function askCrayzTurn(
  payload: {
    message: string;
    conversation_id?: string;
    quick_replies?: string[];
    session_preferences?: Record<string, unknown> | null;
    current_page?: string | null;
    viewing_experience_slug?: string | null;
    displayed_experience_ids?: string[];
  },
  token?: string | null,
): Promise<AskCrayzTurnResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/discovery/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      ...payload,
      session_key: getOrCreateDiscoverySessionKey(),
    }),
    cache: "no-store",
  });
  if (!res.ok) throw new ApiClientError("Could not process Ask CRAYZ request.", res.status);
  return (await res.json()) as AskCrayzTurnResponse;
}

export async function confirmConversationLifecycle(
  conversationId: string,
  payload: { confirmation_token: string; override_date?: string | null },
  token: string,
): Promise<ConfirmLifecycleResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(
    `${apiBaseUrl}/api/v1/discovery/conversations/${encodeURIComponent(conversationId)}/confirm-lifecycle`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) {
    throw new ApiClientError("Could not confirm action.", res.status);
  }
  return (await res.json()) as ConfirmLifecycleResponse;
}

export async function confirmConversationPreferences(
  conversationId: string,
  payload: { confirmation_id?: string; overrides?: Record<string, unknown> },
  token: string,
): Promise<DiscoveryConversationStateResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(
    `${apiBaseUrl}/api/v1/discovery/conversations/${encodeURIComponent(conversationId)}/confirm-preferences`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(payload),
    },
  );
  if (!res.ok) throw new ApiClientError("Could not save permanent preferences.", res.status);
  return (await res.json()) as DiscoveryConversationStateResponse;
}

export async function resetConversationContext(
  conversationId: string,
  token?: string | null,
): Promise<DiscoveryConversationStateResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(
    `${apiBaseUrl}/api/v1/discovery/conversations/${encodeURIComponent(conversationId)}/reset`,
    {
      method: "POST",
      headers: {
        "X-Discovery-Session": getOrCreateDiscoverySessionKey(),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    },
  );
  if (!res.ok) throw new ApiClientError("Could not reset Ask CRAYZ session.", res.status);
  return (await res.json()) as DiscoveryConversationStateResponse;
}

export async function recordDiscoveryEvent(
  event: {
    event_type: string;
    discovery_request_id?: string;
    recommendation_id?: string;
    experience_id?: string;
    dedup_key?: string;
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
      body: JSON.stringify({
        ...event,
        session_key: token ? undefined : getOrCreateDiscoverySessionKey(),
      }),
    });
  } catch {
    // Analytics must never block UX.
  }
}

export async function markRecommendationsDisplayed(
  discoveryRequestId: string,
  recommendationIds: string[],
  token?: string | null,
): Promise<void> {
  if (!discoveryRequestId || recommendationIds.length === 0) return;
  const { apiBaseUrl } = getFrontendConfig();
  try {
    await fetch(`${apiBaseUrl}/api/v1/discovery/recommendations/displayed`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        discovery_request_id: discoveryRequestId,
        recommendation_ids: recommendationIds,
        session_key: token ? undefined : getOrCreateDiscoverySessionKey(),
      }),
    });
  } catch {
    // Non-blocking display telemetry.
  }
}

export async function dismissRecommendation(
  recommendationId: string,
  reason: string,
  token?: string | null,
): Promise<void> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(
    `${apiBaseUrl}/api/v1/discovery/recommendations/${encodeURIComponent(recommendationId)}/dismiss`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        reason,
        session_key: token ? undefined : getOrCreateDiscoverySessionKey(),
      }),
    },
  );
  if (!res.ok) throw new ApiClientError("Could not dismiss recommendation.", res.status);
}

export async function claimGuestDiscoverySession(token: string): Promise<void> {
  const sessionKey = getOrCreateDiscoverySessionKey();
  if (!sessionKey) return;
  const { apiBaseUrl } = getFrontendConfig();
  try {
    await fetch(`${apiBaseUrl}/api/v1/discovery/claim-guest-session`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ session_key: sessionKey }),
    });
  } catch {
    // Best-effort guest session claim after login.
  }
}

import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  AchievementCatalogItem,
  GamificationPreferences,
  GamificationSummaryResponse,
  XPHistoryResponse,
} from "@/lib/gamification/types";

const GAMIFICATION_CACHE_KEY = "crayzme_gamification_cache_v1";

export function clearGamificationClientCache(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(GAMIFICATION_CACHE_KEY);
  } catch {
    // ignore
  }
}

async function gamifFetch<T>(
  path: string,
  token: string | null,
  init: RequestInit = {},
): Promise<T> {
  if (!token) {
    throw new ApiClientError("Sign in to view your progression.", 401);
  }
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/me/gamification${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init.headers as Record<string, string> | undefined),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string; message?: string };
      detail = body.detail || body.message || detail;
    } catch {
      // ignore
    }
    throw new ApiClientError(detail, res.status);
  }
  return (await res.json()) as T;
}

export async function fetchGamificationSummary(
  token: string | null,
): Promise<GamificationSummaryResponse> {
  return gamifFetch<GamificationSummaryResponse>("/summary", token);
}

export async function fetchGamificationXPHistory(
  token: string | null,
  limit = 20,
  offset = 0,
): Promise<XPHistoryResponse> {
  return gamifFetch<XPHistoryResponse>(`/xp-history?limit=${limit}&offset=${offset}`, token);
}

export async function fetchAchievementCatalog(
  token: string | null,
): Promise<AchievementCatalogItem[]> {
  return gamifFetch<AchievementCatalogItem[]>("/achievements", token);
}

export async function updateGamificationPreferences(
  token: string | null,
  payload: Partial<GamificationPreferences>,
): Promise<GamificationPreferences> {
  return gamifFetch<GamificationPreferences>("/preferences", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function recordExperienceExploration(
  token: string | null,
  experienceId: string,
): Promise<{ awarded: boolean; xp_delta: number; xp_balance: number; message: string }> {
  return gamifFetch("/exploration-events", token, {
    method: "POST",
    body: JSON.stringify({ experience_id: experienceId }),
  });
}

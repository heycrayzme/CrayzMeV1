import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  AttributionClaimResponse,
  CardFormat,
  PublicCampaignResponse,
  PublicReferralResolutionResponse,
  PublicShareResolutionResponse,
  ReferralCreatedResponse,
  ReferralLinkRead,
  ShareCreatedResponse,
  ShareCreateRequest,
  ShareEligibilityResponse,
  SharePreviewRequest,
  SharePreviewResponse,
  ShareSummaryRead,
} from "@/lib/sharing/types";

const SHARING_CACHE_KEY = "crayzme_sharing_cache_v1";
const GROWTH_CONTEXT_KEY = "crayzme_growth_context_v1";

export interface StoredGrowthContext {
  referralCode?: string;
  campaignSlug?: string;
  sessionKey?: string;
}

export function clearSharingClientCache(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(SHARING_CACHE_KEY);
    window.sessionStorage.removeItem(GROWTH_CONTEXT_KEY);
  } catch {
    // ignore storage failures
  }
}

export function saveGrowthContext(ctx: StoredGrowthContext): void {
  if (typeof window === "undefined") return;
  try {
    const existing = getGrowthContext();
    const merged: StoredGrowthContext = { ...existing, ...ctx };
    window.sessionStorage.setItem(GROWTH_CONTEXT_KEY, JSON.stringify(merged));
  } catch {
    // ignore
  }
}

export function getGrowthContext(): StoredGrowthContext {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.sessionStorage.getItem(GROWTH_CONTEXT_KEY);
    if (!raw) return {};
    return JSON.parse(raw) as StoredGrowthContext;
  } catch {
    return {};
  }
}

function mapStatusFallback(status: number): string {
  if (status === 401) return "Your session has expired. Please sign in again.";
  if (status === 403) return "You do not have permission to perform this action.";
  if (status === 404) return "This share subject is no longer available.";
  if (status >= 500) return "Temporary server issue. Please try again in a moment.";
  return `Request failed (${status})`;
}

async function extractApiErrorMessage(res: Response): Promise<string> {
  const fallback = mapStatusFallback(res.status);
  try {
    const body = (await res.json()) as {
      error?: { code?: string; message?: string };
      detail?: string;
      message?: string;
    };
    const msg = body.error?.message || body.detail || body.message;
    if (msg && msg.trim().length > 0) {
      return msg;
    }
  } catch {
    // ignore non-JSON responses
  }
  return fallback;
}

async function authFetch<T>(
  path: string,
  token: string | null,
  init: RequestInit = {},
): Promise<T> {
  if (!token) {
    throw new ApiClientError("Your session has expired. Please sign in to continue.", 401);
  }
  const { apiBaseUrl } = getFrontendConfig();
  let res: Response;
  try {
    res = await fetch(`${apiBaseUrl}/api/v1${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...(init.headers as Record<string, string> | undefined),
      },
    });
  } catch {
    throw new ApiClientError(
      "Network unavailable. Please check your connection and try again.",
      0,
    );
  }
  if (!res.ok) {
    const detail = await extractApiErrorMessage(res);
    throw new ApiClientError(detail, res.status);
  }
  return (await res.json()) as T;
}

export async function previewShareCard(
  token: string | null,
  payload: SharePreviewRequest,
): Promise<SharePreviewResponse> {
  return authFetch<SharePreviewResponse>("/me/shares/preview", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function createShareLink(
  token: string | null,
  payload: ShareCreateRequest,
): Promise<ShareCreatedResponse> {
  return authFetch<ShareCreatedResponse>("/me/shares", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function listMyShares(token: string | null): Promise<ShareSummaryRead[]> {
  return authFetch<ShareSummaryRead[]>("/me/shares", token);
}

export async function fetchShareEligibility(
  token: string | null,
): Promise<ShareEligibilityResponse> {
  return authFetch<ShareEligibilityResponse>("/me/shares/eligibility", token);
}

export async function revokeMyShare(
  token: string | null,
  shareId: string,
): Promise<ShareSummaryRead> {
  return authFetch<ShareSummaryRead>(`/me/shares/${shareId}/revoke`, token, {
    method: "POST",
  });
}

export async function downloadPreviewPng(
  token: string | null,
  payload: SharePreviewRequest,
  cardFormat: CardFormat,
  suggestedFilename: string,
): Promise<void> {
  if (!token) {
    throw new ApiClientError("Your session has expired. Please sign in to download.", 401);
  }
  const { apiBaseUrl } = getFrontendConfig();
  let res: Response;
  try {
    res = await fetch(
      `${apiBaseUrl}/api/v1/me/shares/preview/image?card_format=${encodeURIComponent(cardFormat)}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      },
    );
  } catch {
    throw new ApiClientError(
      "Network unavailable. Please check your connection and try again.",
      0,
    );
  }
  if (!res.ok) {
    const detail = await extractApiErrorMessage(res);
    throw new ApiClientError(detail || "Card generation failed. Please try again.", res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const baseName = suggestedFilename.replace(/\.png$/i, "");
  const a = document.createElement("a");
  a.href = url;
  a.download = `${baseName}-${cardFormat}.png`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function listMyReferrals(token: string | null): Promise<ReferralLinkRead[]> {
  return authFetch<ReferralLinkRead[]>("/me/referrals", token);
}

export async function createMyReferral(
  token: string | null,
  campaignCode?: string | null,
): Promise<ReferralCreatedResponse> {
  return authFetch<ReferralCreatedResponse>("/me/referrals", token, {
    method: "POST",
    body: JSON.stringify({ campaign_code: campaignCode || null }),
  });
}

export async function revokeMyReferral(
  token: string | null,
  referralId: string,
): Promise<ReferralLinkRead> {
  return authFetch<ReferralLinkRead>(`/me/referrals/${referralId}/revoke`, token, {
    method: "POST",
  });
}

export async function claimStoredGrowthAttribution(
  token: string | null,
): Promise<AttributionClaimResponse | null> {
  if (!token) return null;
  const ctx = getGrowthContext();
  if (!ctx.referralCode && !ctx.campaignSlug && !ctx.sessionKey) {
    return null;
  }
  const res = await authFetch<AttributionClaimResponse>("/public/attribution/claim", token, {
    method: "POST",
    body: JSON.stringify({
      referral_code: ctx.referralCode || null,
      campaign_slug: ctx.campaignSlug || null,
      session_key: ctx.sessionKey || null,
    }),
  });
  if (typeof window !== "undefined") {
    try {
      window.sessionStorage.removeItem(GROWTH_CONTEXT_KEY);
    } catch {
      // ignore
    }
  }
  return res;
}

export async function fetchPublicShare(token: string): Promise<PublicShareResolutionResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/public/shares/${encodeURIComponent(token)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiClientError(`Share lookup failed (${res.status})`, res.status);
  }
  return (await res.json()) as PublicShareResolutionResponse;
}

export async function fetchPublicReferral(code: string): Promise<PublicReferralResolutionResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/public/referrals/${encodeURIComponent(code)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiClientError(`Referral lookup failed (${res.status})`, res.status);
  }
  return (await res.json()) as PublicReferralResolutionResponse;
}

export async function fetchPublicCampaign(slug: string): Promise<PublicCampaignResponse> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}/api/v1/public/campaigns/${encodeURIComponent(slug)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiClientError(`Campaign lookup failed (${res.status})`, res.status);
  }
  return (await res.json()) as PublicCampaignResponse;
}

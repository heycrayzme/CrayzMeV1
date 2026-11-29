import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type { PaginationMeta } from "@/lib/types";

export interface AdminExperienceSummary {
  id: string;
  slug: string;
  title: string;
  city: string;
  locality: string | null;
  experience_type: string;
  offering_type: string;
  risk_level: string;
  verification_status: string;
  publication_status: string;
  is_suspended: boolean;
  last_verified_at: string | null;
  validity_end_at: string | null;
  publication_blockers: string[];
  source_count: number;
  updated_at: string;
}

export interface AdminExperienceDetail extends AdminExperienceSummary {
  short_description: string;
  detailed_description: string;
  location_name: string;
  address_or_meeting_point: string | null;
  estimated_cost_min_minor: number | null;
  estimated_cost_max_minor: number | null;
  cost_basis: string;
  cost_type: string;
  estimated_duration_minutes: number | null;
  difficulty: string | null;
  suitable_companions: string[];
  transport_options: string[];
  safety_information: string | null;
  safety_precautions: string | null;
  accessibility_information: string | null;
  diy_instructions: string | null;
  booking_instructions: string | null;
  verification_notes: string | null;
  publication_decision_reason: string | null;
  sources: Array<{
    id: string;
    source_type: string;
    source_title: string;
    source_url: string | null;
    verified_at: string | null;
    is_confidential: boolean;
  }>;
  reviews: Array<{
    id: string;
    decision: string;
    reason: string;
    previous_publication_status: string;
    new_publication_status: string;
    created_at: string;
  }>;
  media_items?: Array<{
    id: string;
    media_type: string;
    url: string;
    alt_text: string;
    caption: string | null;
    creator_name: string | null;
    source_url: string | null;
    attribution_text: string | null;
    license_name: string | null;
    width: number | null;
    height: number | null;
    publication_status: string;
    verification_status: string;
    storage_backend: string;
    display_order: number;
    is_primary: boolean;
  }>;
}

async function adminFetch<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
      ...init?.headers,
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let msg = `Admin request failed (${res.status})`;
    let code = `http_${res.status}`;
    try {
      const err = (await res.json()) as { error?: { message?: string; code?: string } };
      if (err.error?.message) msg = err.error.message;
      if (err.error?.code) code = err.error.code;
    } catch {
      // ignore
    }
    throw new ApiClientError(msg, res.status, code);
  }
  return (await res.json()) as T;
}

export async function fetchAdminExperiences(
  token: string,
  params: { q?: string; status?: string; incomplete?: boolean; stale?: boolean } = {},
): Promise<{ items: AdminExperienceSummary[]; pagination: PaginationMeta }> {
  const qs = new URLSearchParams();
  if (params.q) qs.set("q", params.q);
  if (params.status) qs.set("publication_status", params.status);
  if (params.incomplete) qs.set("incomplete_only", "true");
  if (params.stale) qs.set("stale_only", "true");
  const query = qs.toString();
  return adminFetch(`/api/v1/admin/experiences${query ? `?${query}` : ""}`, token);
}

export async function fetchAdminExperienceDetail(
  token: string,
  id: string,
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}`, token);
}

export async function createAdminExperience(
  token: string,
  payload: Record<string, unknown>,
): Promise<AdminExperienceDetail> {
  return adminFetch("/api/v1/admin/experiences", token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function patchAdminExperience(
  token: string,
  id: string,
  payload: Record<string, unknown>,
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}`, token, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function addAdminSource(
  token: string,
  id: string,
  payload: { source_type: string; source_title: string; source_url?: string; verified_at?: string },
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}/sources`, token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function submitAdminReviewDecision(
  token: string,
  id: string,
  payload: { decision: "APPROVE_VERIFY" | "REQUEST_CHANGES" | "REJECT"; reason: string },
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}/review`, token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function publishAdminExperience(
  token: string,
  id: string,
  reason: string,
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}/publish`, token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reason }),
  });
}

export async function suspendAdminExperience(
  token: string,
  id: string,
  reason: string,
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}/suspend`, token, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ reason }),
  });
}

export async function uploadAdminMedia(
  token: string,
  id: string,
  formData: FormData,
): Promise<AdminExperienceDetail> {
  return adminFetch(`/api/v1/admin/experiences/${encodeURIComponent(id)}/media`, token, {
    method: "POST",
    body: formData,
  });
}

export async function patchAdminMedia(
  token: string,
  id: string,
  mediaId: string,
  payload: {
    alt_text?: string;
    attribution_text?: string | null;
    license_name?: string | null;
    creator_name?: string | null;
    is_primary?: boolean;
  },
): Promise<AdminExperienceDetail> {
  return adminFetch(
    `/api/v1/admin/experiences/${encodeURIComponent(id)}/media/${encodeURIComponent(mediaId)}`,
    token,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
}

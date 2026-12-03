import { getFrontendConfig } from "@/lib/config";
import type {
  CategoryListResponse,
  ExperienceDetail,
  ExperienceListResponse,
  PlatformConfigResponse,
} from "@/lib/types";

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const { apiBaseUrl } = getFrontendConfig();
  const url = `${apiBaseUrl}${path}`;

  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        Accept: "application/json",
        ...init?.headers,
      },
      cache: init?.cache ?? "no-store",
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
      // Ignore malformed error JSON and keep safe fallback message.
    }
    throw new ApiClientError(message, response.status, code);
  }

  return (await response.json()) as T;
}

export async function apiRequest<T>(
  path: string,
  options?: { method?: string; token?: string; body?: unknown },
): Promise<T> {
  return requestJson<T>(path, {
    method: options?.method ?? "GET",
    headers: {
      ...(options?.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...(options?.body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    ...(options?.body !== undefined ? { body: JSON.stringify(options.body) } : {}),
  });
}

export function savePendingWhatsAppOptIn(whatsappNumber: string, optIn: boolean): void {
  if (typeof window === "undefined") return;
  const cleaned = whatsappNumber.trim();
  if (!cleaned) {
    window.localStorage.removeItem("crayzme_pending_wa_optin");
    return;
  }
  window.localStorage.setItem(
    "crayzme_pending_wa_optin",
    JSON.stringify({ whatsapp_number: cleaned, opt_in: optIn }),
  );
}

export async function flushPendingWhatsAppOptIn(token: string | null): Promise<void> {
  if (typeof window === "undefined" || !token) return;
  const raw = window.localStorage.getItem("crayzme_pending_wa_optin");
  if (!raw) return;
  try {
    const parsed = JSON.parse(raw) as { whatsapp_number?: string; opt_in?: boolean };
    if (parsed.whatsapp_number) {
      await apiRequest("/me/whatsapp-opt-in", {
        method: "POST",
        token,
        body: {
          whatsapp_number: parsed.whatsapp_number,
          opt_in: parsed.opt_in ?? true,
        },
      });
    }
    window.localStorage.removeItem("crayzme_pending_wa_optin");
  } catch {
    // Non-fatal; keep or ignore
  }
}

export async function fetchCategories(): Promise<CategoryListResponse> {
  return requestJson<CategoryListResponse>("/api/v1/categories");
}

export interface ExperienceQuery {
  page?: number;
  pageSize?: number;
  category?: string;
  city?: string;
  experienceType?: string;
  q?: string;
  locality?: string;
  costMaxMinor?: number;
  durationMaxMinutes?: number;
  difficulty?: string;
}

export async function fetchExperiences(
  query: ExperienceQuery = {},
): Promise<ExperienceListResponse> {
  const params = new URLSearchParams();
  if (query.page) params.set("page", String(query.page));
  if (query.pageSize) params.set("page_size", String(query.pageSize));
  if (query.category) params.set("category", query.category);
  if (query.city) params.set("city", query.city);
  if (query.experienceType) params.set("experience_type", query.experienceType);
  if (query.q) params.set("q", query.q);
  if (query.locality) params.set("locality", query.locality);
  if (query.costMaxMinor !== undefined) params.set("cost_max_minor", String(query.costMaxMinor));
  if (query.durationMaxMinutes !== undefined)
    params.set("duration_max_minutes", String(query.durationMaxMinutes));
  if (query.difficulty) params.set("difficulty", query.difficulty);

  const qs = params.toString();
  return requestJson<ExperienceListResponse>(`/api/v1/experiences${qs ? `?${qs}` : ""}`);
}

export async function submitExperienceReport(
  slug: string,
  payload: { report_type: string; description: string },
  token?: string | null,
): Promise<{ id: string; report_type: string; status: string; message: string }> {
  return requestJson(`/api/v1/experiences/${encodeURIComponent(slug)}/reports`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
  });
}

export async function fetchExperienceBySlug(slug: string): Promise<ExperienceDetail> {
  return requestJson<ExperienceDetail>(`/api/v1/experiences/${encodeURIComponent(slug)}`);
}

export async function fetchPlatformConfig(): Promise<PlatformConfigResponse> {
  return requestJson<PlatformConfigResponse>("/api/v1/platform/config");
}

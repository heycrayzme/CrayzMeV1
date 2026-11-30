import { ApiClientError } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";
import type {
  EvidenceItemRead,
  PassportDashboardResponse,
  PassportStampDetailResponse,
  ReviewerDecision,
  ReviewerVerificationDetail,
  ReviewerVerificationQueueItem,
  VerificationMethod,
  VerificationRequestRead,
} from "@/lib/passport/types";

const PASSPORT_CACHE_KEY = "crayzme_passport_cache_v1";

export function clearPassportClientCache(): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.removeItem(PASSPORT_CACHE_KEY);
  } catch {
    // ignore
  }
}

async function passportFetch<T>(
  path: string,
  token: string | null,
  init: RequestInit = {},
): Promise<T> {
  if (!token) {
    throw new ApiClientError("Sign in to access your CRAYZ Passport.", 401);
  }
  const { apiBaseUrl } = getFrontendConfig();
  const isForm = init.body instanceof FormData;
  const headers: Record<string, string> = {
    Authorization: `Bearer ${token}`,
    ...(isForm ? {} : { "Content-Type": "application/json" }),
  };
  const res = await fetch(`${apiBaseUrl}/api/v1${path}`, {
    ...init,
    headers: {
      ...headers,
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
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function fetchMyPassport(token: string | null): Promise<PassportDashboardResponse> {
  return passportFetch<PassportDashboardResponse>("/me/passport", token);
}

export async function fetchStampDetail(
  token: string | null,
  stampId: string,
): Promise<PassportStampDetailResponse> {
  return passportFetch<PassportStampDetailResponse>(
    `/me/passport/stamps/${encodeURIComponent(stampId)}`,
    token,
  );
}

export async function submitVisitVerification(
  token: string | null,
  visitId: string,
  payload: {
    verification_method: VerificationMethod;
    claimed_visit_date?: string | null;
    user_notes?: string | null;
    consent_granted: boolean;
    idempotency_key?: string | null;
  },
): Promise<VerificationRequestRead> {
  return passportFetch<VerificationRequestRead>(
    `/me/visits/${encodeURIComponent(visitId)}/verification`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function uploadVerificationEvidence(
  token: string | null,
  verificationId: string,
  file: File,
): Promise<EvidenceItemRead> {
  const form = new FormData();
  form.append("file", file);
  return passportFetch<EvidenceItemRead>(
    `/me/verifications/${encodeURIComponent(verificationId)}/evidence`,
    token,
    {
      method: "POST",
      body: form,
    },
  );
}

export async function withdrawVerification(
  token: string | null,
  verificationId: string,
): Promise<VerificationRequestRead> {
  return passportFetch<VerificationRequestRead>(
    `/me/verifications/${encodeURIComponent(verificationId)}/withdraw`,
    token,
    { method: "POST" },
  );
}

export async function resubmitVerification(
  token: string | null,
  verificationId: string,
  payload: {
    claimed_visit_date?: string | null;
    user_notes?: string | null;
    consent_granted: boolean;
  },
): Promise<VerificationRequestRead> {
  return passportFetch<VerificationRequestRead>(
    `/me/verifications/${encodeURIComponent(verificationId)}/resubmit`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function fetchReviewerQueue(
  token: string | null,
): Promise<ReviewerVerificationQueueItem[]> {
  return passportFetch<ReviewerVerificationQueueItem[]>("/reviewer/verifications", token);
}

export async function fetchReviewerVerificationDetail(
  token: string | null,
  verificationId: string,
): Promise<ReviewerVerificationDetail> {
  return passportFetch<ReviewerVerificationDetail>(
    `/reviewer/verifications/${encodeURIComponent(verificationId)}`,
    token,
  );
}

export async function submitReviewerDecision(
  token: string | null,
  verificationId: string,
  payload: {
    decision: ReviewerDecision;
    decision_reason_code: string;
    reviewer_notes?: string | null;
  },
): Promise<ReviewerVerificationDetail> {
  return passportFetch<ReviewerVerificationDetail>(
    `/reviewer/verifications/${encodeURIComponent(verificationId)}/decision`,
    token,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function fetchReviewerEvidenceObjectUrl(
  token: string | null,
  verificationId: string,
  evidenceId: string,
): Promise<string> {
  if (!token) throw new ApiClientError("Authentication required.", 401);
  const { apiBaseUrl } = getFrontendConfig();
  const res = await fetch(
    `${apiBaseUrl}/api/v1/reviewer/verifications/${encodeURIComponent(verificationId)}/evidence/${encodeURIComponent(evidenceId)}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    },
  );
  if (!res.ok) {
    throw new ApiClientError("Could not load private evidence.", res.status);
  }
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

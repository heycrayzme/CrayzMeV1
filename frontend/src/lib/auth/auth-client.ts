import { ApiClientError } from "@/lib/api-client";
import type {
  AuthSessionResponse,
  BootstrapPayload,
  BootstrapResponse,
  OnboardingReadiness,
  PreferencesUpdatePayload,
  ProfileUpdatePayload,
  UserPreferences,
  UserProfile,
} from "@/lib/auth/auth-types";
import { getFrontendConfig } from "@/lib/config";

async function authedRequest<T>(
  path: string,
  token: string,
  init: RequestInit = {},
): Promise<T> {
  const { apiBaseUrl } = getFrontendConfig();
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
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

export function fetchAuthSession(token: string): Promise<AuthSessionResponse> {
  return authedRequest<AuthSessionResponse>("/api/v1/auth/session", token, { method: "GET" });
}

export function bootstrapAccount(
  token: string,
  payload: BootstrapPayload,
): Promise<BootstrapResponse> {
  return authedRequest<BootstrapResponse>("/api/v1/auth/bootstrap", token, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function notifyLocalLogout(token: string): Promise<{ status: string }> {
  return authedRequest<{ status: string }>("/api/v1/auth/logout", token, { method: "POST" });
}

export function fetchMyProfile(token: string): Promise<UserProfile> {
  return authedRequest<UserProfile>("/api/v1/me", token, { method: "GET" });
}

export function updateMyProfile(
  token: string,
  payload: ProfileUpdatePayload,
): Promise<UserProfile> {
  return authedRequest<UserProfile>("/api/v1/me", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchMyPreferences(token: string): Promise<UserPreferences> {
  return authedRequest<UserPreferences>("/api/v1/me/preferences", token, { method: "GET" });
}

export function patchMyPreferences(
  token: string,
  payload: PreferencesUpdatePayload,
): Promise<UserPreferences> {
  return authedRequest<UserPreferences>("/api/v1/me/preferences", token, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function fetchMyOnboarding(token: string): Promise<OnboardingReadiness> {
  return authedRequest<OnboardingReadiness>("/api/v1/me/onboarding", token, { method: "GET" });
}

export function deleteMyAccount(
  token: string,
  reason?: string,
): Promise<{ status: string; deleted_at: string; external_identity_deleted: boolean }> {
  return authedRequest("/api/v1/me", token, {
    method: "DELETE",
    body: JSON.stringify({
      confirmation_text: "DELETE MY ACCOUNT",
      reason: reason || undefined,
    }),
  });
}

/**
 * Prevent open redirect vulnerabilities by accepting only safe internal relative paths.
 */
export function validateSafeReturnUrl(
  candidate: string | null | undefined,
  fallback = "/discover",
): string {
  if (!candidate) return fallback;
  const trimmed = candidate.trim();
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.startsWith("/\\")) {
    return fallback;
  }
  if (trimmed === "/login" || trimmed === "/signup") {
    return fallback;
  }
  return trimmed;
}

export function resolvePostLoginRoute(
  user: UserProfile,
  isNewUser: boolean,
  returnTo?: string | null,
): string {
  if (isNewUser || user.onboarding_status === "NOT_STARTED") {
    return "/onboarding";
  }
  if (user.onboarding_status === "IN_PROGRESS" && !returnTo) {
    return "/onboarding";
  }
  return validateSafeReturnUrl(returnTo, "/discover");
}

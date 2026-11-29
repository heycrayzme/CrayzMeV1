import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { LoginView } from "@/components/auth/login-view";
import { SignupView } from "@/components/auth/signup-view";
import SettingsPage from "@/app/profile/settings/page";
import { resolvePostLoginRoute, validateSafeReturnUrl } from "@/lib/auth/auth-client";
import type { AuthContextValue } from "@/lib/auth/auth-provider";
import type { UserProfile } from "@/lib/auth/auth-types";

const pushMock = vi.fn();
const replaceMock = vi.fn();
let currentParams = new URLSearchParams();

const baseUser: UserProfile = {
  id: "u-1",
  display_name: "Meera Nair",
  email: "meera@example.test",
  avatar_url: null,
  home_city: "Bengaluru",
  locality: "Indiranagar",
  status: "ACTIVE",
  role: "EXPLORER",
  crayz_personality_type: null,
  onboarding_status: "COMPLETED",
  onboarding_version: "v1",
  onboarding_completed_at: "2026-11-29T00:00:00Z",
  adult_eligibility_confirmed: true,
  terms_accepted_version: "v1-draft",
  terms_accepted_at: "2026-11-29T00:00:00Z",
  privacy_acknowledged_version: "v1-draft",
  privacy_acknowledged_at: "2026-11-29T00:00:00Z",
  marketing_consent: false,
  last_login_at: "2026-11-29T00:00:00Z",
  created_at: "2026-11-29T00:00:00Z",
  updated_at: "2026-11-29T00:00:00Z",
};

const mockAuth: AuthContextValue = {
  status: "unauthenticated",
  firebaseConfigured: true,
  user: null,
  firebaseEmail: null,
  error: null,
  clearError: vi.fn(),
  signInWithGoogle: vi.fn(),
  completeRegistration: vi.fn(),
  switchGoogleAccount: vi.fn(),
  signOut: vi.fn(),
  refreshProfile: vi.fn(),
  getFreshIdToken: vi.fn(),
};

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  usePathname: () => "/profile",
  useSearchParams: () => currentParams,
}));

vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => mockAuth,
}));

describe("Authentication, Safe Redirects, and Protected Routes", () => {
  beforeEach(() => {
    currentParams = new URLSearchParams();
    pushMock.mockReset();
    replaceMock.mockReset();
    mockAuth.status = "unauthenticated";
    mockAuth.user = null;
    mockAuth.error = null;
    vi.mocked(mockAuth.signInWithGoogle).mockReset();
  });

  it("blocks open redirects in validateSafeReturnUrl", () => {
    expect(validateSafeReturnUrl("https://evil.example/phish")).toBe("/discover");
    expect(validateSafeReturnUrl("//evil.example")).toBe("/discover");
    expect(validateSafeReturnUrl("/login")).toBe("/discover");
    expect(validateSafeReturnUrl("/experiences/cubbon-park")).toBe("/experiences/cubbon-park");
  });

  it("routes new users to /onboarding and returning completed users to safe returnTo", () => {
    expect(resolvePostLoginRoute({ ...baseUser, onboarding_status: "NOT_STARTED" }, true)).toBe(
      "/onboarding",
    );
    expect(resolvePostLoginRoute(baseUser, false, "/experiences/cubbon-park")).toBe(
      "/experiences/cubbon-park",
    );
  });

  it("renders LoginView and handles error messages", () => {
    mockAuth.error = "Sign-in was cancelled before completing.";
    render(<LoginView />);

    expect(screen.getByRole("heading", { name: /welcome back, explorer\./i })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/cancelled/i);
    expect(screen.getByRole("button", { name: /continue with google/i })).toBeInTheDocument();
  });

  it("requires registration acknowledgements on SignupView before calling signInWithGoogle", async () => {
    currentParams = new URLSearchParams("returnTo=/experiences/lalbagh&intent=save");
    vi.mocked(mockAuth.signInWithGoogle).mockResolvedValue({
      isNewUser: true,
      user: { ...baseUser, onboarding_status: "NOT_STARTED" },
    });

    render(<SignupView />);
    expect(
      screen.getByText(/join crayzme to return to your selected experience/i),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /continue with google/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/accept the draft terms/i);
    expect(mockAuth.signInWithGoogle).not.toHaveBeenCalled();

    const checkboxes = screen.getAllByRole("checkbox");
    fireEvent.click(checkboxes[0]!);
    fireEvent.click(checkboxes[1]!);
    fireEvent.click(checkboxes[2]!);
    fireEvent.click(screen.getByRole("button", { name: /continue with google/i }));

    await waitFor(() => {
      expect(mockAuth.signInWithGoogle).toHaveBeenCalledTimes(1);
    });
    expect(pushMock).toHaveBeenCalledWith("/onboarding");
  });

  it("protects private routes from guests and reveals content for authenticated users", () => {
    render(
      <ProtectedRoute>
        <div>Secret Explorer Content</div>
      </ProtectedRoute>,
    );
    expect(screen.queryByText("Secret Explorer Content")).not.toBeInTheDocument();
    expect(screen.getByText(/sign in to access your personal space/i)).toBeInTheDocument();

    mockAuth.status = "authenticated";
    mockAuth.user = baseUser;
    render(
      <ProtectedRoute>
        <div>Secret Explorer Content</div>
      </ProtectedRoute>,
    );
    expect(screen.getByText("Secret Explorer Content")).toBeInTheDocument();
  });

  it("requires explicit DELETE MY ACCOUNT confirmation on Account Settings", () => {
    mockAuth.status = "authenticated";
    mockAuth.user = baseUser;
    render(<SettingsPage />);

    const deleteBtn = screen.getByRole("button", { name: /permanently delete account/i });
    expect(deleteBtn).toBeDisabled();

    fireEvent.change(screen.getByPlaceholderText("DELETE MY ACCOUNT"), {
      target: { value: "DELETE MY ACCOUNT" },
    });
    expect(deleteBtn).not.toBeDisabled();
  });
});

import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import type { AuthContextValue } from "@/lib/auth/auth-provider";

const mockAuthState: AuthContextValue = {
  status: "unauthenticated",
  firebaseConfigured: false,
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
  usePathname: () => "/explore",
}));

vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => mockAuthState,
}));

describe("Navigation and Footer", () => {
  beforeEach(() => {
    mockAuthState.status = "unauthenticated";
    mockAuthState.user = null;
  });

  it("shows Log in and Join CRAYZME for guests and toggles mobile menu", () => {
    render(<Navbar />);

    expect(screen.getByRole("link", { name: "Log in" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Join CRAYZME" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Explore" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Discover" })).not.toBeInTheDocument();

    const menuButton = screen.getByRole("button", { name: /open navigation menu/i });
    expect(menuButton).toHaveAttribute("aria-expanded", "false");

    fireEvent.click(menuButton);
    expect(menuButton).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("navigation", { name: /mobile navigation/i })).toBeInTheDocument();
  });

  it("shows authenticated links and account menu when signed in", () => {
    mockAuthState.status = "authenticated";
    mockAuthState.user = {
      id: "u-1",
      display_name: "Aarav Rao",
      email: "aarav@example.test",
      avatar_url: null,
      home_city: "Bengaluru",
      locality: null,
      status: "ACTIVE",
      role: "EXPLORER",
      crayz_personality_type: null,
      onboarding_status: "NOT_STARTED",
      onboarding_version: "v1",
      onboarding_completed_at: null,
      adult_eligibility_confirmed: true,
      terms_accepted_version: "v1-draft",
      terms_accepted_at: null,
      privacy_acknowledged_version: "v1-draft",
      privacy_acknowledged_at: null,
      marketing_consent: false,
      last_login_at: null,
      created_at: "2026-11-29T00:00:00Z",
      updated_at: "2026-11-29T00:00:00Z",
    };

    render(<Navbar />);
    expect(screen.getByRole("link", { name: "My Journey" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "My Passport" })).toBeInTheDocument();

    const accountButton = screen.getByRole("button", { name: /open account menu/i });
    fireEvent.click(accountButton);
    expect(screen.getByRole("menuitem", { name: "My Profile" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "My Preferences" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Account Settings" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Switch Google account" })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: "Log out" })).toBeInTheDocument();
  });

  it("renders CRAYZME brand taglines and draft legal links in footer", () => {
    render(<Footer />);

    expect(screen.getByText("Follow what you love.")).toBeInTheDocument();
    expect(screen.getByText(/experiences beyond routine/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /privacy policy \(draft\)/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /terms of use \(draft\)/i })).toBeInTheDocument();
  });
});

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AskCrayzLauncher } from "@/components/discovery/ask-crayz-launcher";
import { AskCrayzPanel } from "@/components/discovery/ask-crayz-panel";
import { OnboardingFlow } from "@/components/onboarding/onboarding-flow";
import { PersonalityReveal } from "@/components/onboarding/personality-reveal";
import { loadDiscoveryDraft } from "@/lib/discovery/client";
import * as onboardingClient from "@/lib/onboarding/client";
import type { OnboardingConfig } from "@/lib/onboarding/types";

const pushMock = vi.fn();
let currentSearchParams = new URLSearchParams();

const mockAuthState = {
  status: "unauthenticated" as const,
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
  getFreshIdToken: vi.fn().mockResolvedValue(null),
};

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
  usePathname: () => "/",
  useSearchParams: () => currentSearchParams,
}));

vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => mockAuthState,
}));

const sampleConfig: OnboardingConfig = {
  onboarding_version: "v1",
  total_steps: 5,
  supported_steps: [{ id: "1", label: "Interests" }],
  interest_options: [
    { id: "nature", label: "Nature" },
    { id: "food", label: "Food" },
  ],
  companion_options: [
    { id: "SOLO", label: "Just me" },
    { id: "FAMILY", label: "Family" },
  ],
  social_preference_options: [{ id: "PEACEFUL_PLACES", label: "Prefer peaceful places" }],
  time_options: [{ id: "120", label: "1–2 hours" }],
  budget_options: [{ id: "0:50000", label: "Under ₹500" }],
  locality_suggestions: ["Indiranagar"],
  transport_options: [{ id: "PUBLIC_TRANSPORT", label: "Public transport" }],
  travel_radius_options: [{ id: "25", label: "Up to 25 km" }],
  novelty_options: [
    { id: "BALANCED", label: "A Little Adventurous", description: "Balanced stretch." },
  ],
  difficulty_options: [{ id: "EASY", label: "Relaxed / Easy" }],
  experience_format_options: [{ id: "DIY", label: "Explore independently — DIY" }],
  accessibility_options: [{ id: "PREFER_NOT_TO_SPECIFY", label: "Prefer not to specify" }],
  personalities: [],
};

describe("Gamified Onboarding, Personality Reveal, and Ask CRAYZ", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.sessionStorage.clear();
    currentSearchParams = new URLSearchParams();
    pushMock.mockReset();
    vi.spyOn(onboardingClient, "fetchOnboardingConfig").mockResolvedValue(sampleConfig);
  });

  it("walks through guest onboarding 5 screens, adaptive follow-up, and personality reveal", async () => {
    vi.spyOn(onboardingClient, "previewGuestPersonality").mockResolvedValue({
      personality: {
        primary_id: "NATURE_EXPLORER",
        primary_name: "Nature Explorer",
        secondary_id: null,
        secondary_name: null,
        short_description: "Outdoors",
        template_description: "You find inspiration in the outdoors.",
        icon_name: "trees",
        visual_theme: "forest",
        suggested_categories: ["nature"],
        reason_codes: ["INTEREST_MATCH:nature"],
        rule_version: "v1",
        is_fun_exploration_profile: true,
      },
      completeness: {
        percentage: 55,
        completed_dimensions: ["interests", "companions"],
        missing_dimensions: ["budget"],
        suggested_next_action: "Add your budget preference.",
      },
    });

    render(<OnboardingFlow />);

    await waitFor(() => {
      expect(screen.getByText(/what makes you feel alive\?/i)).toBeInTheDocument();
    });

    // Screen 1 -> select Nature
    fireEvent.click(screen.getByRole("button", { name: /nature/i }));
    fireEvent.click(screen.getByRole("button", { name: /continue/i }));

    // Screen 2 -> select Family triggers adaptive question
    await waitFor(() => {
      expect(screen.getByText(/who's your adventure partner\?/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Family" }));
    expect(
      screen.getByText(/should we prioritize family-friendly experiences\?/i),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /continue/i }));

    // Screen 3 -> Time & Budget
    expect(screen.getByText(/make time for what you love\./i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /continue/i }));

    // Screen 4 -> City & Transport
    expect(screen.getByText(/every adventure starts somewhere\./i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /continue/i }));

    // Screen 5 -> Reveal
    expect(screen.getByText(/how far outside your routine would you go\?/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /reveal my crayz/i }));

    await waitFor(() => {
      expect(screen.getByText("Nature Explorer")).toBeInTheDocument();
    });
    expect(
      screen.getByText(/save your crayz personality and unlock your first achievement/i),
    ).toBeInTheDocument();
  });

  it("renders authenticated XP and achievement on PersonalityReveal", () => {
    render(
      <PersonalityReveal
        personality={{
          primary_id: "NATURE_EXPLORER",
          primary_name: "Nature Explorer",
          secondary_id: "CREATIVE_SOUL",
          secondary_name: "Creative Soul",
          short_description: "Outdoors",
          template_description: "Template text",
          icon_name: "trees",
          visual_theme: "forest",
          suggested_categories: ["nature"],
          reason_codes: [],
          rule_version: "v1",
          is_fun_exploration_profile: true,
        }}
        completeness={{
          percentage: 85,
          completed_dimensions: ["interests"],
          missing_dimensions: ["budget"],
          suggested_next_action: null,
        }}
        isAuthenticated
        xpAwardedNow={50}
        gamification={{
          xp_balance: 50,
          current_level: "Curious Soul",
          next_level: "Explorer",
          next_level_threshold: 100,
          xp_to_next_level: 50,
          progress_percent: 50,
          achievements: [
            {
              code: "CRAYZ_JOURNEY_BEGINS",
              title: "CRAYZ Journey Begins",
              description: "First step beyond routine.",
              earned_at: "2026-11-30T00:00:00Z",
            },
          ],
        }}
        selectedInterests={["nature"]}
        explorationPreference="BALANCED"
        onRetake={vi.fn()}
      />,
    );

    expect(screen.getByText(/\+50 xp earned/i)).toBeInTheDocument();
    expect(screen.getByText("CRAYZ Journey Begins")).toBeInTheDocument();
    expect(screen.getByText("50 XP")).toBeInTheDocument();
  });

  it("preserves Ask CRAYZ structured query and quick replies into /explore", async () => {
    render(<AskCrayzPanel />);

    fireEvent.change(screen.getByLabelText(/tell us what you feel like doing/i), {
      target: { value: "Quiet lakeside walk this Saturday" },
    });
    fireEvent.click(screen.getByRole("button", { name: /ask crayz/i }));

    const saved = loadDiscoveryDraft();
    expect(saved?.raw_query).toBe("Quiet lakeside walk this Saturday");
    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith("/explore");
    });

    fireEvent.click(screen.getByRole("button", { name: "Free experiences" }));
    const savedChip = loadDiscoveryDraft();
    expect(savedChip?.raw_query).toBe("Free experiences");
    expect(savedChip?.budget_max_minor).toBe(0);
  });

  it("opens and closes floating Ask CRAYZ launcher", () => {
    render(<AskCrayzLauncher />);

    const launcher = screen.getByRole("button", { name: /open ask crayz assistant/i });
    fireEvent.click(launcher);
    expect(
      screen.getByRole("dialog", { name: /ask crayz discovery assistant/i }),
    ).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(
      screen.queryByRole("dialog", { name: /ask crayz discovery assistant/i }),
    ).not.toBeInTheDocument();
  });
});

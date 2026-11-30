import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
  usePathname: () => "/explore",
}));

const useAuthMock = vi.fn();
vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => useAuthMock(),
}));

vi.mock("@/lib/journeys/client", () => ({
  fetchMyJourney: vi.fn().mockResolvedValue({
    saved: [
      {
        id: "j-1",
        experience_id: "exp-1",
        experience: {
          id: "exp-1",
          slug: "cubbon-park-morning-walk",
          title: "Cubbon Park Morning Walk",
          short_description: "A calm tree-lined walk.",
          primary_category: "nature",
          primary_category_name: "Nature",
          neighborhood: "Cubbon Park",
          city: "Bengaluru",
          duration_minutes: 90,
          cost_tier: "FREE",
          hero_image_url: null,
        },
        status: "SAVED",
        source_context: "EXPLORE",
        recommendation_id: null,
        recommendation_bucket: "SAFE_BET",
        planned_for: null,
        planned_time: null,
        companion_mode: null,
        participant_count: null,
        reminder_preference: null,
        notes: null,
        started_at: null,
        completed_at: null,
        cancelled_at: null,
        created_at: "2026-11-30T08:00:00Z",
        updated_at: "2026-11-30T08:00:00Z",
      },
    ],
    planned: [],
    going: [],
    completed_visits: [],
    cancelled: [],
    stats: { saved_count: 1, planned_count: 0, going_count: 0, completed_count: 0 },
  }),
  fetchPersonalIntelligence: vi.fn().mockResolvedValue({
    rule_version: "pi-v1.0.0",
    personality_type: "explorer",
    personality_title: "Urban Explorer",
    experiences_completed: 0,
    repeat_visits_count: 0,
    categories_explored: [],
    onboarding_interests: ["nature"],
    learned_interests: [
      {
        category_slug: "nature",
        category_name: "Nature",
        affinity_score: 0.75,
        source: "ONBOARDING",
        sample_count: 1,
        excluded_by_user: false,
        is_onboarding_interest: true,
        last_signal_at: null,
      },
    ],
    excluded_categories: [],
    excluded_activities: [],
    behavior_personalization_enabled: true,
    personalization_reset_at: null,
    explanation: "Your personal profile is still developing from your onboarding preferences.",
  }),
  fetchNextExperienceRecommendations: vi.fn().mockResolvedValue({
    discovery_request_id: "req-1",
    strategy_version: "v1",
    recommendation_count: 1,
    normalized_intent: {
      starting_city: "Bengaluru",
      starting_locality: null,
      requested_categories: [],
      interests: ["nature"],
      available_minutes: null,
      budget_max_minor: null,
      companion_mode: null,
      experience_format: null,
      novelty_preference: "BALANCED",
      uses_saved_profile_defaults: true,
    },
    recommendations: [],
    unfulfilled_reason_codes: [],
    status_message: "Here are 3 fresh picks for your next CRAYZ.",
    suggested_clarifications: [],
  }),
  saveExperienceToJourney: vi.fn(),
  removeSavedJourney: vi.fn(),
  planJourneyItem: vi.fn(),
  startJourneyItem: vi.fn(),
  cancelJourneyItem: vi.fn(),
  completeJourneyItem: vi.fn(),
  submitVisitFeedback: vi.fn(),
  correctVisit: vi.fn(),
  updatePersonalIntelligencePreferences: vi.fn(),
  resetPersonalIntelligence: vi.fn(),
}));

import { JourneyDashboard } from "@/components/journeys/journey-dashboard";
import { JourneySaveButton } from "@/components/journeys/journey-save-button";
import { fetchMyJourney, fetchPersonalIntelligence } from "@/lib/journeys/client";

describe("Day 4 Batch A Journey UI", () => {
  beforeEach(() => {
    pushMock.mockReset();
    useAuthMock.mockReset();
    vi.mocked(fetchMyJourney).mockResolvedValue({
      saved: [
        {
          id: "j-1",
          experience_id: "exp-1",
          experience: {
            id: "exp-1",
            slug: "cubbon-park-morning-walk",
            title: "Cubbon Park Morning Walk",
            short_description: "A calm tree-lined walk.",
            primary_category: "nature",
            primary_category_name: "Nature",
            neighborhood: "Cubbon Park",
            city: "Bengaluru",
            duration_minutes: 90,
            cost_tier: "FREE",
            hero_image_url: null,
          },
          status: "SAVED",
          source_context: "EXPLORE",
          recommendation_id: null,
          recommendation_bucket: "SAFE_BET",
          planned_for: null,
          planned_time: null,
          companion_mode: null,
          participant_count: null,
          reminder_preference: null,
          notes: null,
          started_at: null,
          completed_at: null,
          cancelled_at: null,
          created_at: "2026-11-30T08:00:00Z",
          updated_at: "2026-11-30T08:00:00Z",
        },
      ],
      planned: [],
      going: [],
      completed_visits: [],
      cancelled: [],
      stats: { saved_count: 1, planned_count: 0, going_count: 0, completed_count: 0 },
    });
    vi.mocked(fetchPersonalIntelligence).mockResolvedValue({
      rule_version: "pi-v1.0.0",
      personality_type: "explorer",
      personality_title: "Urban Explorer",
      experiences_completed: 0,
      repeat_visits_count: 0,
      categories_explored: [],
      onboarding_interests: ["nature"],
      learned_interests: [
        {
          category_slug: "nature",
          category_name: "Nature",
          affinity_score: 0.75,
          source: "ONBOARDING",
          sample_count: 1,
          excluded_by_user: false,
          is_onboarding_interest: true,
          last_signal_at: null,
        },
      ],
      excluded_categories: [],
      excluded_activities: [],
      behavior_personalization_enabled: true,
      personalization_reset_at: null,
      explanation: "Your personal profile is still developing from your onboarding preferences.",
    });
  });

  it("redirects guest users to login when clicking Save for later", async () => {
    useAuthMock.mockReturnValue({
      status: "unauthenticated",
      getFreshIdToken: async () => null,
    });
    render(<JourneySaveButton experienceId="exp-1" />);

    fireEvent.click(screen.getByTestId("save-journey-btn-exp-1"));
    expect(pushMock).toHaveBeenCalledWith("/login?next=%2Fexplore");
  });

  it("renders private My Journey dashboard with saved item and Personal Intelligence panel", async () => {
    const stableGetToken = async () => "fake-token";
    useAuthMock.mockReturnValue({
      status: "authenticated",
      getFreshIdToken: stableGetToken,
    });

    render(<JourneyDashboard />);

    await waitFor(() => {
      expect(screen.getByText("Cubbon Park Morning Walk")).toBeInTheDocument();
    });
    expect(screen.getByText("Private to you")).toBeInTheDocument();
    expect(screen.getByTestId("personal-intelligence-panel")).toBeInTheDocument();
    expect(screen.getByText("Urban Explorer")).toBeInTheDocument();
    expect(screen.getByTestId("discover-next-crayz-btn")).toBeInTheDocument();
  });
});

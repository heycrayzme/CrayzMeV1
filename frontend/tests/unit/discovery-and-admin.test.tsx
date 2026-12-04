import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import DiscoverPage from "@/app/discover/page";
import ExplorePage from "@/app/explore/page";
import AdminExperiencesPage from "@/app/admin/experiences/page";
import * as apiClient from "@/lib/api-client";
import * as discoveryClient from "@/lib/discovery/client";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/explore",
}));

const mockGetFreshIdToken = vi.fn().mockResolvedValue(null);

vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => ({
    status: "unauthenticated",
    user: null,
    getFreshIdToken: mockGetFreshIdToken,
  }),
}));

describe("Day 3 Batch A Discovery & Admin UI", () => {
  it("renders up to 3 recommendation cards and handles 0-result clarification state", async () => {
    vi.spyOn(apiClient, "fetchCategories").mockResolvedValue({
      items: [
        {
          id: "1",
          slug: "nature",
          name: "Nature",
          description: "Parks",
          icon_name: "trees",
          display_order: 1,
          published_experience_count: 3,
        },
      ],
      total_items: 1,
    });

    const spyRec = vi.spyOn(discoveryClient, "fetchDiscoveryRecommendations");
    spyRec.mockResolvedValueOnce({
      discovery_request_id: "req-1",
      strategy_version: "v1",
      recommendation_count: 2,
      normalized_intent: {
        starting_city: "Bengaluru",
        starting_locality: null,
        requested_categories: [],
        interests: [],
        available_minutes: null,
        budget_max_minor: null,
        companion_mode: null,
        experience_format: null,
        novelty_preference: "BALANCED",
        uses_saved_profile_defaults: false,
      },
      recommendations: [
        {
          recommendation_type: "SAFE_BET",
          rank_order: 1,
          experience_id: "exp-1",
          slug: "cubbon-park",
          title: "Cubbon Park",
          short_description: "Central green park",
          primary_category: { slug: "nature", name: "Nature", is_primary: true },
          categories: [{ slug: "nature", name: "Nature", is_primary: true }],
          city: "Bengaluru",
          locality: "Cubbon Park",
          location_name: "Kasturba Road",
          estimated_cost_min_minor: 0,
          estimated_cost_max_minor: 0,
          currency: "INR",
          cost_basis: "PER_PERSON",
          cost_type: "FREE",
          estimated_duration_minutes: 60,
          duration_max_minutes: 120,
          estimated_travel_duration_minutes: null,
          straight_line_distance_km: null,
          experience_type: "DIY",
          offering_type: "PERMANENT",
          difficulty: "EASY",
          suitable_companions: ["SOLO", "FAMILY"],
          risk_level: "LOW",
          last_verified_at: "2026-11-30T00:00:00Z",
          primary_media: null,
          explanation: "Matches your interest in nature.",
          reason_codes: ["PRIMARY_INTEREST_MATCH"],
          limitations: [],
          relevance_score: 0.91,
        },
        {
          recommendation_type: "ADJACENT",
          rank_order: 2,
          experience_id: "exp-2",
          slug: "jakkur-lake",
          title: "Jakkur Lake Birding Loop",
          short_description: "Restored wetland",
          primary_category: { slug: "wildlife", name: "Wildlife", is_primary: true },
          categories: [{ slug: "wildlife", name: "Wildlife", is_primary: true }],
          city: "Bengaluru",
          locality: "Jakkur",
          location_name: "Jakkur",
          estimated_cost_min_minor: 0,
          estimated_cost_max_minor: 0,
          currency: "INR",
          cost_basis: "PER_PERSON",
          cost_type: "FREE",
          estimated_duration_minutes: 75,
          duration_max_minutes: 120,
          estimated_travel_duration_minutes: null,
          straight_line_distance_km: null,
          experience_type: "DIY",
          offering_type: "PERMANENT",
          difficulty: "EASY",
          suitable_companions: ["SOLO"],
          risk_level: "MODERATE",
          last_verified_at: "2026-11-30T00:00:00Z",
          primary_media: null,
          explanation: "Complements your nature interest.",
          reason_codes: ["FREE_EXPERIENCE"],
          limitations: [],
          relevance_score: 0.82,
        },
      ],
      unfulfilled_reason_codes: ["INSUFFICIENT_DIVERSE_OPTIONS"],
      status_message: "We found 2 verified experiences matching your requirements.",
      suggested_clarifications: ["Add your starting locality in Bengaluru for more accurate travel estimates."],
    });

    render(<DiscoverPage />);
    expect(await screen.findByText("Cubbon Park")).toBeInTheDocument();
    expect(screen.getByText("Jakkur Lake Birding Loop")).toBeInTheDocument();
    expect(screen.getByText("Safe Bet")).toBeInTheDocument();
    expect(screen.getByText("Adjacent")).toBeInTheDocument();

    // Test 0-result update
    spyRec.mockResolvedValueOnce({
      discovery_request_id: "req-2",
      strategy_version: "v1",
      recommendation_count: 0,
      normalized_intent: {
        starting_city: "Bengaluru",
        starting_locality: null,
        requested_categories: [],
        interests: [],
        available_minutes: 10,
        budget_max_minor: null,
        companion_mode: null,
        experience_format: null,
        novelty_preference: "BALANCED",
        uses_saved_profile_defaults: false,
      },
      recommendations: [],
      unfulfilled_reason_codes: ["TIME_EXCEEDED"],
      status_message: "No verified experiences matched all of your current constraints.",
      suggested_clarifications: ["Increase your available time to include longer or further experiences."],
    });

    fireEvent.click(screen.getByRole("button", { name: /refine preferences/i }));
    fireEvent.click(screen.getByRole("button", { name: /apply filters/i }));
    await waitFor(() => {
      expect(
        screen.getByText(/No verified experiences matched all of your current constraints/i),
      ).toBeInTheDocument();
    });
  });

  it("gates admin workspace behind authentication", () => {
    render(<AdminExperiencesPage />);
    expect(screen.getByText(/Admin Experience Workspace/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /log in/i })).toBeInTheDocument();
  });

  it("renders personalized 3-choice Explore dashboard without unrestricted catalogue", async () => {
    vi.spyOn(apiClient, "fetchCategories").mockResolvedValue({ items: [], total_items: 0 });
    vi.spyOn(discoveryClient, "fetchDiscoveryRecommendations").mockResolvedValueOnce({
      discovery_request_id: "req-exp",
      strategy_version: "v1",
      recommendation_count: 0,
      normalized_intent: {
        starting_city: "Bengaluru",
        starting_locality: null,
        requested_categories: [],
        interests: [],
        available_minutes: null,
        budget_max_minor: null,
        companion_mode: null,
        experience_format: null,
        novelty_preference: "BALANCED",
        uses_saved_profile_defaults: false,
      },
      recommendations: [],
      unfulfilled_reason_codes: [],
      status_message: "No verified experiences matched all of your current constraints.",
      suggested_clarifications: [],
    });

    render(<ExplorePage />);
    expect(
      await screen.findByRole("heading", { name: /what's your crayz today\?/i }),
    ).toBeInTheDocument();
  });
});

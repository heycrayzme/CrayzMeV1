import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import DiscoverPage from "@/app/discover/page";
import { AskCrayzPanel, formatConsumerMessage } from "@/components/discovery/ask-crayz-panel";
import * as apiClient from "@/lib/api-client";
import * as discoveryClient from "@/lib/discovery/client";
import { DiscoveryProvider } from "@/lib/discovery/store";
import type { DiscoveryRecommendationResponse } from "@/lib/discovery/types";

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

function makeResponse(
  id: string,
  slugs: string[],
  statusMessage: string,
): DiscoveryRecommendationResponse {
  return {
    discovery_request_id: id,
    strategy_version: "v1.0.0",
    match_summary_type: slugs.length > 0 ? "EXACT" : "NONE",
    recommendation_count: slugs.length,
    normalized_intent: {
      starting_city: "Bengaluru",
      starting_locality: null,
      requested_categories: slugs.length ? ["nature"] : ["social-experiences"],
      requested_activities: slugs.length ? [] : ["pub-activity"],
      understood_activity_label: slugs.length ? null : "pub activity",
      interests: [],
      available_minutes: null,
      budget_max_minor: null,
      companion_mode: null,
      experience_format: null,
      novelty_preference: "BALANCED",
      uses_saved_profile_defaults: false,
    },
    recommendations: slugs.map((slug, idx) => ({
      recommendation_type: idx === 0 ? "SAFE_BET" : idx === 1 ? "ADJACENT" : "WILDCARD",
      rank_order: idx + 1,
      experience_id: `exp-${slug}`,
      slug,
      title: slug === "cubbon-park" ? "Cubbon Park" : slug,
      short_description: "Verified experience",
      primary_category: { slug: "nature", name: "Nature", is_primary: true },
      categories: [{ slug: "nature", name: "Nature", is_primary: true }],
      city: "Bengaluru",
      locality: "Central",
      location_name: "Bengaluru",
      estimated_cost_min_minor: 0,
      estimated_cost_max_minor: 0,
      currency: "INR",
      cost_basis: "PER_PERSON",
      cost_type: "FREE",
      estimated_duration_minutes: 60,
      duration_max_minutes: 90,
      estimated_travel_duration_minutes: 15,
      straight_line_distance_km: 3,
      experience_type: "DIY",
      offering_type: "GENERAL_EXPERIENCE",
      difficulty: "EASY",
      suitable_companions: ["SOLO"],
      risk_level: "LOW",
      last_verified_at: new Date().toISOString(),
      primary_media: null,
      explanation: "Fits your preferences.",
      reason_codes: [],
      limitations: [],
      relevance_score: 0.9,
    })),
    unfulfilled_reason_codes: [],
    status_message: statusMessage,
    suggested_clarifications: [],
  };
}

describe("DiscoveryProvider Single Source of Truth & Synchronization", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "fetchCategories").mockResolvedValue({
      total_items: 1,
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
    });
    vi.spyOn(discoveryClient, "fetchActiveConversation").mockResolvedValue({
      conversation_id: "conv-1",
      title: "Ask CRAYZ",
      temporary_overrides: {},
      messages: [],
    });
  });

  it("replaces and clears Explore recommendations when Ask CRAYZ submits a new query", async () => {
    vi.spyOn(discoveryClient, "fetchDiscoveryRecommendations").mockResolvedValue(
      makeResponse("req-1", ["cubbon-park"], "Initial picks"),
    );
    vi.spyOn(discoveryClient, "askCrayzTurn").mockResolvedValue({
      action: "REFINE_DISCOVERY",
      assistant_message: "I couldn't find a verified pub activity right now.",
      used_llm: false,
      fallback_reason: null,
      conversation: {
        conversation_id: "conv-1",
        title: "Ask CRAYZ",
        temporary_overrides: { requested_activities: ["pub-activity"] },
        messages: [],
      },
      discovery_response: makeResponse(
        "req-2",
        [],
        "I couldn't find a verified pub activity right now.",
      ),
      pending_permanent_update: null,
    });

    render(
      <DiscoveryProvider>
        <DiscoverPage />
      </DiscoveryProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Cubbon Park")).toBeInTheDocument();
    });

    const input = screen.getByLabelText(/tell us what you feel like doing/i);
    fireEvent.change(input, { target: { value: "some pub activity" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: false });

    await waitFor(() => {
      expect(screen.queryByText("Cubbon Park")).not.toBeInTheDocument();
      expect(
        screen.getByText(/I couldn't find a verified pub activity right now/i),
      ).toBeInTheDocument();
    });
  });

  it("does not submit on Shift+Enter and ignores stale async responses", async () => {
    let resolveFirst!: (val: DiscoveryRecommendationResponse) => void;
    const firstPromise = new Promise<DiscoveryRecommendationResponse>((r) => {
      resolveFirst = r;
    });
    vi.spyOn(discoveryClient, "fetchDiscoveryRecommendations").mockReturnValueOnce(firstPromise);

    const askSpy = vi.spyOn(discoveryClient, "askCrayzTurn").mockResolvedValue({
      action: "REFINE_DISCOVERY",
      assistant_message: "Newer pub response",
      used_llm: false,
      fallback_reason: null,
      conversation: {
        conversation_id: "conv-1",
        title: "Ask CRAYZ",
        temporary_overrides: {},
        messages: [],
      },
      discovery_response: makeResponse("req-newer", [], "Newer pub response"),
      pending_permanent_update: null,
    });

    render(
      <DiscoveryProvider>
        <DiscoverPage />
        <AskCrayzPanel compact />
      </DiscoveryProvider>,
    );

    const inputs = screen.getAllByLabelText(/tell us what you feel like doing/i);
    const firstInput = inputs[0]!;
    fireEvent.change(firstInput, { target: { value: "line 1" } });
    fireEvent.keyDown(firstInput, { key: "Enter", shiftKey: true });
    expect(askSpy).not.toHaveBeenCalled();

    fireEvent.change(firstInput, { target: { value: "some pub activity" } });
    fireEvent.keyDown(firstInput, { key: "Enter", shiftKey: false });

    await waitFor(() => {
      expect(screen.getByText("Newer pub response")).toBeInTheDocument();
    });

    // Resolve older initial request AFTER newer response arrived -> must be ignored!
    resolveFirst(makeResponse("req-older", ["cubbon-park"], "Stale older response"));
    await waitFor(() => {
      expect(screen.queryByText("Cubbon Park")).not.toBeInTheDocument();
      expect(screen.getByText("Newer pub response")).toBeInTheDocument();
    });
  });

  it("formats legacy internal enum tokens as natural language and submits quick chips directly", async () => {
    expect(formatConsumerMessage("CREATIVE_WORKSHOP")).toBe("Something creative");
    expect(formatConsumerMessage("SURPRISE_ME")).toBe("Surprise me");

    const askSpy = vi.spyOn(discoveryClient, "askCrayzTurn").mockResolvedValue({
      action: "REFINE_DISCOVERY",
      assistant_message: "Here are creative options.",
      used_llm: false,
      fallback_reason: null,
      conversation: {
        conversation_id: "conv-1",
        title: "Ask CRAYZ",
        temporary_overrides: {},
        messages: [
          {
            id: "m1",
            role: "USER",
            content: "CREATIVE_WORKSHOP",
            extracted_intent_json: {},
            discovery_request_id: null,
            created_at: new Date().toISOString(),
          },
        ],
      },
      discovery_response: makeResponse("req-chip", ["cubbon-park"], "Here are creative options."),
      pending_permanent_update: null,
    });

    render(
      <DiscoveryProvider>
        <AskCrayzPanel layout="workspace" />
      </DiscoveryProvider>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Something creative" }));
    await waitFor(() => {
      expect(askSpy).toHaveBeenCalledTimes(1);
    });
    expect(screen.queryByText("CREATIVE_WORKSHOP")).not.toBeInTheDocument();
    expect(screen.getAllByText(/Something creative/i).length).toBeGreaterThan(0);
  });
});

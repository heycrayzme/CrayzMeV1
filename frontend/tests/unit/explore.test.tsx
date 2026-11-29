import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ExploreCatalog } from "@/components/explore/explore-catalog";
import * as apiClient from "@/lib/api-client";

const pushMock = vi.fn();
let currentParams = new URLSearchParams();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
  useSearchParams: () => currentParams,
}));

describe("ExploreCatalog", () => {
  beforeEach(() => {
    currentParams = new URLSearchParams();
    pushMock.mockReset();
  });

  it("renders honest empty state when backend returns zero published experiences", async () => {
    vi.spyOn(apiClient, "fetchCategories").mockResolvedValue({
      items: [
        {
          id: "cat-1",
          slug: "nature",
          name: "Nature",
          description: "Green spaces",
          icon_name: "trees",
          display_order: 1,
          published_experience_count: 0,
        },
      ],
      total_items: 1,
    });
    vi.spyOn(apiClient, "fetchExperiences").mockResolvedValue({
      items: [],
      pagination: { page: 1, page_size: 12, total_items: 0, total_pages: 0 },
      applied_filters: {},
    });

    render(<ExploreCatalog />);

    await waitFor(() => {
      expect(
        screen.getByText(/verified bengaluru experiences are being reviewed/i),
      ).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: "Nature" })).toBeInTheDocument();
  });

  it("renders graceful error state and retry button when API fails", async () => {
    vi.spyOn(apiClient, "fetchCategories").mockRejectedValue(
      new apiClient.ApiClientError("Unable to reach the CRAYZME service.", 503, "network_error"),
    );
    vi.spyOn(apiClient, "fetchExperiences").mockRejectedValue(
      new apiClient.ApiClientError("Unable to reach the CRAYZME service.", 503, "network_error"),
    );

    render(<ExploreCatalog />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });
    expect(screen.getByText(/unable to load catalogue/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
  });

  it("renders verified experiences and updates filter URL on click", async () => {
    vi.spyOn(apiClient, "fetchCategories").mockResolvedValue({
      items: [
        {
          id: "cat-1",
          slug: "nature",
          name: "Nature",
          description: "Green spaces",
          icon_name: "trees",
          display_order: 1,
          published_experience_count: 1,
        },
      ],
      total_items: 1,
    });
    vi.spyOn(apiClient, "fetchExperiences").mockResolvedValue({
      items: [
        {
          id: "exp-1",
          slug: "verified-walk",
          title: "Verified Morning Walk",
          short_description: "A verified test walk.",
          city: "Bengaluru",
          state: "Karnataka",
          country: "India",
          location_name: "Central Park",
          experience_type: "DIY",
          estimated_cost_min_minor: 0,
          estimated_cost_max_minor: 0,
          currency: "INR",
          estimated_duration_minutes: 60,
          difficulty: "EASY",
          suitable_companions: ["SOLO"],
          categories: [{ slug: "nature", name: "Nature", is_primary: true }],
          primary_media: null,
          last_verified_at: "2026-11-29T00:00:00Z",
        },
      ],
      pagination: { page: 1, page_size: 12, total_items: 1, total_pages: 1 },
      applied_filters: {},
    });

    render(<ExploreCatalog />);

    await waitFor(() => {
      expect(screen.getByText("Verified Morning Walk")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Nature" }));
    expect(pushMock).toHaveBeenCalledWith("/explore?category=nature");
  });
});

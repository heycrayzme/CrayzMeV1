import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/passport",
}));

const useAuthMock = vi.fn();
vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => useAuthMock(),
}));

vi.mock("@/lib/passport/client", () => ({
  fetchMyPassport: vi.fn(),
  fetchStampDetail: vi.fn(),
  withdrawVerification: vi.fn(),
  submitVisitVerification: vi.fn(),
  uploadVerificationEvidence: vi.fn(),
}));

import { PassportDashboard } from "@/components/passport/passport-dashboard";
import { StampArtwork } from "@/components/passport/stamp-artwork";
import { fetchMyPassport, fetchStampDetail } from "@/lib/passport/client";

describe("Day 4 Batch B Passport & Verification UI", () => {
  const stableGetToken = async () => "fake-token";

  beforeEach(() => {
    useAuthMock.mockReset();
    useAuthMock.mockReturnValue({
      status: "authenticated",
      user: { display_name: "Asha" },
      getFreshIdToken: stableGetToken,
    });
  });

  it("renders encouraging empty Passport state when no stamps exist", async () => {
    vi.mocked(fetchMyPassport).mockResolvedValue({
      explorer_since: "2026-11-01T00:00:00Z",
      active_stamps_count: 0,
      total_verified_visits: 0,
      total_completed_visits: 1,
      categories_explored: [],
      stamps: [],
      pending_verifications: [],
      private_notice: "Private by default.",
    });

    render(<PassportDashboard />);
    await waitFor(() => {
      expect(
        screen.getByText("Your Passport is waiting for your first CRAYZ."),
      ).toBeInTheDocument();
    });
    expect(screen.getByTestId("passport-empty-state")).toBeInTheDocument();
  });

  it("renders earned Passport stamps and opens stamp detail with repeat visit history", async () => {
    vi.mocked(fetchMyPassport).mockResolvedValue({
      explorer_since: "2026-11-01T00:00:00Z",
      active_stamps_count: 1,
      total_verified_visits: 2,
      total_completed_visits: 2,
      categories_explored: ["Nature"],
      stamps: [
        {
          id: "stamp-1",
          canonical_experience_id: "exp-1",
          experience_id: "exp-1",
          experience_slug: "cubbon-park-morning-walk",
          experience_title: "Cubbon Park Morning Walk",
          category_slug: "nature",
          category_name: "Nature",
          stamp_code: "CRAYZ-CUBBON-01",
          stamp_design_version: "stamp-v1",
          verification_method: "PHOTO_EVIDENCE",
          status: "ACTIVE",
          verified_visit_count: 2,
          first_verified_at: "2026-11-28T08:00:00Z",
          issued_at: "2026-11-28T09:00:00Z",
          revoked_at: null,
          reinstated_at: null,
        },
      ],
      pending_verifications: [],
      private_notice: "Private by default.",
    });
    vi.mocked(fetchStampDetail).mockResolvedValue({
      stamp: {
        id: "stamp-1",
        canonical_experience_id: "exp-1",
        experience_id: "exp-1",
        experience_slug: "cubbon-park-morning-walk",
        experience_title: "Cubbon Park Morning Walk",
        category_slug: "nature",
        category_name: "Nature",
        stamp_code: "CRAYZ-CUBBON-01",
        stamp_design_version: "stamp-v1",
        verification_method: "PHOTO_EVIDENCE",
        status: "ACTIVE",
        verified_visit_count: 2,
        first_verified_at: "2026-11-28T08:00:00Z",
        issued_at: "2026-11-28T09:00:00Z",
        revoked_at: null,
        reinstated_at: null,
      },
      total_completed_visits: 2,
      verified_visits: [
        {
          visit_id: "v-2",
          visit_number: 2,
          visited_at: "2026-11-29T08:00:00Z",
          companion_mode: "solo",
          completion_verification_status: "VERIFIED",
        },
      ],
      experience_city: "Bengaluru",
      experience_locality: "Cubbon Park",
      experience_short_description: "Calm morning walk.",
      can_revisit: true,
    });

    render(<PassportDashboard />);
    await waitFor(() => {
      expect(screen.getByTestId("passport-stamp-card-stamp-1")).toBeInTheDocument();
    });
    fireEvent.click(screen.getByTestId("passport-stamp-card-stamp-1"));
    await waitFor(() => {
      expect(screen.getByTestId("passport-stamp-detail")).toBeInTheDocument();
    });
    expect(screen.getByText("CRAYZ-CUBBON-01")).toBeInTheDocument();
  });

  it("renders original SVG stamp artwork for all 13 categories", () => {
    const categories = [
      "nature",
      "adventure",
      "heritage",
      "culture",
      "photography",
      "food",
      "wellness",
      "creative-experiences",
      "local-exploration",
      "wildlife",
      "music-entertainment",
      "social-experiences",
      "science-learning",
    ];
    for (const slug of categories) {
      const { unmount } = render(
        <StampArtwork
          categorySlug={slug}
          categoryName={slug}
          title="Test"
          stampCode="CODE"
          verifiedVisitCount={2}
        />,
      );
      expect(screen.getByRole("img", { name: `${slug} verified stamp` })).toBeInTheDocument();
      unmount();
    }
  });
});

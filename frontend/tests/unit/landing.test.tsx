import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { CategoryGrid } from "@/components/landing/category-grid";
import { ExperienceBuckets } from "@/components/landing/experience-buckets";
import { PassportPreview } from "@/components/landing/passport-preview";
import HomePage from "@/app/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  usePathname: () => "/",
}));

vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => ({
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
  }),
}));

vi.mock("@/lib/api-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api-client")>("@/lib/api-client");
  return {
    ...actual,
    fetchCategories: vi.fn().mockResolvedValue({
      total_items: 2,
      items: [
        {
          id: "11111111-1111-1111-1111-111111111111",
          slug: "nature",
          name: "Nature",
          description: "Botanical gardens and green pockets.",
          icon_name: "trees",
          display_order: 1,
          published_experience_count: 0,
        },
        {
          id: "22222222-2222-2222-2222-222222222222",
          slug: "adventure",
          name: "Adventure",
          description: "Trail climbs and outdoor challenges.",
          icon_name: "mountain",
          display_order: 2,
          published_experience_count: 0,
        },
      ],
    }),
  };
});

describe("Landing Page & Brand Components", () => {
  it("renders hero headline, CTAs, Ask CRAYZ section, and core sections", async () => {
    const page = await HomePage();
    render(page);

    expect(
      screen.getByRole("heading", { name: /life happens beyond routine\./i }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /discover my crayz/i }).length).toBeGreaterThan(0);
    expect(screen.getByRole("link", { name: /explore experiences/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/tell us what you feel like doing/i)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Nature" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Adventure" })).toBeInTheDocument();
  });

  it("renders Safe Bet, Adjacent, and Wildcard with clear illustrative labelling", () => {
    render(<ExperienceBuckets />);

    expect(screen.getByText("Safe Bet")).toBeInTheDocument();
    expect(screen.getByText("Something you already love.")).toBeInTheDocument();
    expect(screen.getByText("Adjacent")).toBeInTheDocument();
    expect(
      screen.getByText("Something related that expands your interests."),
    ).toBeInTheDocument();
    expect(screen.getByText("Wildcard")).toBeInTheDocument();
    expect(
      screen.getByText("Something unexpected that remains within your practical constraints."),
    ).toBeInTheDocument();
    expect(screen.getByText(/illustrative recommendation model/i)).toBeInTheDocument();
  });

  it("renders CRAYZ Passport preview clearly labelled as illustrative", () => {
    render(<PassportPreview />);

    expect(screen.getByText(/illustrative preview/i)).toBeInTheDocument();
    expect(screen.getByText(/your lifetime crayz passport/i)).toBeInTheDocument();
    expect(screen.getByText(/verification required/i)).toBeInTheDocument();
  });

  it("renders honest fallback when categories list is empty", () => {
    render(<CategoryGrid categories={[]} />);
    expect(screen.getByText(/categories are temporarily unavailable/i)).toBeInTheDocument();
  });
});

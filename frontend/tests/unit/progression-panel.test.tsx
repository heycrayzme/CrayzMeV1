import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const useAuthMock = vi.fn();
vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => useAuthMock(),
}));

vi.mock("@/lib/gamification/client", () => ({
  fetchGamificationSummary: vi.fn(),
  fetchAchievementCatalog: vi.fn(),
  fetchGamificationXPHistory: vi.fn(),
  updateGamificationPreferences: vi.fn(),
  recordExplorationEvent: vi.fn(),
  clearGamificationClientCache: vi.fn(),
}));

import { ProgressionPanel } from "@/components/gamification/progression-panel";
import {
  fetchAchievementCatalog,
  fetchGamificationSummary,
  fetchGamificationXPHistory,
  updateGamificationPreferences,
} from "@/lib/gamification/client";

describe("Day 5 Batch A ProgressionPanel & Healthy Gamification", () => {
  const stableGetToken = async () => "fake-token";

  const baseSummary = {
    xp_balance: 210,
    current_level: "Explorer",
    next_level: "Adventurer",
    next_level_threshold: 500,
    xp_to_next_level: 290,
    progress_percent: 28,
    current_level_min_xp: 100,
    highest_level: "Explorer",
    active_stamps_count: 1,
    verified_categories_count: 1,
    reward_policy_version: "xp-v1.0.0",
    level_policy_version: "levels-v1.0.0",
    achievements: [
      {
        code: "CRAYZ_JOURNEY_BEGINS",
        title: "CRAYZ Journey Begins",
        description: "First step beyond routine.",
        earned_at: "2026-11-29T10:00:00Z",
        icon_key: "curiosity",
        achievement_category: "ONBOARDING",
        status: "ACTIVE",
      },
    ],
    preferences: {
      hide_xp_display: false,
      hide_achievement_progress: false,
      disable_celebratory_animations: false,
      disable_achievement_notifications: false,
    },
  };

  const baseCatalog = [
    {
      code: "CRAYZ_JOURNEY_BEGINS",
      title: "CRAYZ Journey Begins",
      description: "First step beyond routine.",
      criteria_summary: "Complete CRAYZME onboarding.",
      icon_key: "curiosity",
      achievement_category: "ONBOARDING",
      earned: true,
      status: "ACTIVE",
      earned_at: "2026-11-29T10:00:00Z",
      revoked_at: null,
      current_progress: 1,
      target_progress: 1,
    },
    {
      code: "FIRST_CRAYZ",
      title: "First CRAYZ",
      description: "Earned your first verified Passport stamp.",
      criteria_summary: "Earn 1 active lifetime Passport stamp.",
      icon_key: "stamp",
      achievement_category: "MILESTONE",
      earned: false,
      status: null,
      earned_at: null,
      revoked_at: null,
      current_progress: 0,
      target_progress: 1,
    },
  ];

  const baseHistory = {
    xp_balance: 210,
    total_count: 2,
    items: [
      {
        id: "xp-1",
        source_type: "ONBOARDING_COMPLETED",
        xp_delta: 50,
        description: "Completed onboarding",
        reason_code: "ONBOARDING_COMPLETED",
        reward_policy_version: "xp-v1.0.0",
        canonical_experience_id: null,
        effective_at: "2026-11-29T10:00:00Z",
        created_at: "2026-11-29T10:00:00Z",
      },
      {
        id: "xp-2",
        source_type: "XP_REVERSAL",
        xp_delta: -100,
        description: "Reversed revoked Passport stamp",
        reason_code: "STAMP_REVOKED",
        reward_policy_version: "xp-v1.0.0",
        canonical_experience_id: null,
        effective_at: "2026-11-30T10:00:00Z",
        created_at: "2026-11-30T10:00:00Z",
      },
    ],
  };

  beforeEach(() => {
    useAuthMock.mockReset();
    useAuthMock.mockReturnValue({
      status: "authenticated",
      user: { display_name: "Ananya" },
      getFreshIdToken: stableGetToken,
    });
    vi.mocked(fetchGamificationSummary).mockResolvedValue(baseSummary);
    vi.mocked(fetchAchievementCatalog).mockResolvedValue(baseCatalog);
    vi.mocked(fetchGamificationXPHistory).mockResolvedValue(baseHistory);
  });

  it("renders Explorer level, XP progress, earned & locked hexagonal badges, and reversal history", async () => {
    render(<ProgressionPanel />);

    await waitFor(() => {
      expect(screen.getByText(/210 XP/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/Explorer Level: Explorer/i)).toBeInTheDocument();
    expect(screen.getByText(/290 XP to reach Adventurer \(500 XP\)/i)).toBeInTheDocument();
    expect(screen.getByText("CRAYZ Journey Begins")).toBeInTheDocument();
    expect(screen.getByText("First CRAYZ")).toBeInTheDocument();
    expect(screen.getByText(/-100 XP/i)).toBeInTheDocument();
    expect(screen.getByText(/Reversed revoked Passport stamp/i)).toBeInTheDocument();
  });

  it("hides XP display and progress bars when healthy gamification preferences are toggled", async () => {
    vi.mocked(updateGamificationPreferences).mockResolvedValue({
      hide_xp_display: true,
      hide_achievement_progress: true,
      disable_celebratory_animations: true,
      disable_achievement_notifications: true,
    });

    render(<ProgressionPanel />);

    await waitFor(() => {
      expect(screen.getByTestId("xp-balance-badge")).toHaveTextContent("210 XP");
    });

    const hideXpCheckbox = screen.getByTestId("toggle-hide-xp");
    fireEvent.click(hideXpCheckbox);

    await waitFor(() => {
      expect(updateGamificationPreferences).toHaveBeenCalledWith("fake-token", {
        hide_xp_display: true,
      });
    });

    expect(screen.queryByTestId("xp-balance-badge")).not.toBeInTheDocument();
  });
});

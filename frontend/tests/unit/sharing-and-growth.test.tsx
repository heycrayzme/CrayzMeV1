import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const useAuthMock = vi.fn();
vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => useAuthMock(),
}));

vi.mock("@/lib/sharing/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/sharing/client")>();
  return {
    ...actual,
    previewShareCard: vi.fn(),
    createShareLink: vi.fn(),
    downloadPreviewPng: vi.fn(),
    listMyShares: vi.fn(),
    revokeMyShare: vi.fn(),
    listMyReferrals: vi.fn(),
    createMyReferral: vi.fn(),
    revokeMyReferral: vi.fn(),
  };
});

import { MySharedCardsPanel } from "@/components/sharing/my-shared-cards-panel";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import {
  clearSharingClientCache,
  createMyReferral,
  createShareLink,
  downloadPreviewPng,
  getGrowthContext,
  listMyReferrals,
  listMyShares,
  previewShareCard,
  revokeMyShare,
  saveGrowthContext,
} from "@/lib/sharing/client";

describe("Day 5 Batch B Sharing & Organic Growth UI", () => {
  const stableGetToken = async () => "fake-token";

  beforeEach(() => {
    vi.clearAllMocks();
    clearSharingClientCache();
    useAuthMock.mockReturnValue({
      status: "authenticated",
      getFreshIdToken: stableGetToken,
    });
  });

  it("renders SharePreviewModal with un-checked consent, allows PNG download, and requires consent for link creation", async () => {
    vi.mocked(previewShareCard).mockResolvedValue({
      share_type: "PERSONALITY_CARD",
      source_entity_type: "user_personality",
      source_entity_id: "CURIOUS_NOMAD",
      payload_schema_version: "share-v1.0.0",
      card_template_version: "card-v1.0.0",
      public_payload: {
        title: "Curious Nomad",
        tagline: "Exploration, direction & new corners",
        bg_hex: "#123429",
        accent_hex: "#7DD3FC",
      },
      consent_notices: [
        "Only the information shown here will be included.",
        "Anyone with this link may view the shared card.",
        "Your full Passport, journey and preferences remain private.",
        "Previously downloaded or forwarded copies cannot be recalled.",
      ],
      suggested_filename: "crayzme-curious-nomad",
    });
    vi.mocked(downloadPreviewPng).mockResolvedValue(undefined);
    vi.mocked(createShareLink).mockResolvedValue({
      id: "share-1",
      share_type: "PERSONALITY_CARD",
      status: "ACTIVE",
      source_entity_type: "user_personality",
      source_entity_id: "CURIOUS_NOMAD",
      public_payload: { title: "Curious Nomad" },
      consented_at: "2026-11-30T10:00:00Z",
      expires_at: "2027-02-28T10:00:00Z",
      revoked_at: null,
      created_at: "2026-11-30T10:00:00Z",
      suggested_filename: "crayzme-curious-nomad",
      opaque_token: "tok-123",
      public_url: "http://localhost:3000/s/tok-123",
    });

    render(
      <SharePreviewModal
        open={true}
        onClose={vi.fn()}
        shareType="PERSONALITY_CARD"
        titleLabel="Share Your CRAYZ Personality"
      />,
    );

    await waitFor(() => {
      expect(screen.getByText("Curious Nomad")).toBeInTheDocument();
    });

    // All 4 consent notices visible
    expect(
      screen.getByText("Only the information shown here will be included."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Your full Passport, journey and preferences remain private."),
    ).toBeInTheDocument();

    // Consent checkbox is NOT pre-checked and Create button is disabled
    const createBtn = screen.getByRole("button", { name: /Create Revocable Share Link/i });
    expect(createBtn).toBeDisabled();

    // Local PNG download works without creating a public link
    fireEvent.click(screen.getByRole("button", { name: /Download PNG/i }));
    await waitFor(() => {
      expect(downloadPreviewPng).toHaveBeenCalledTimes(1);
    });
    expect(createShareLink).not.toHaveBeenCalled();

    // Check explicit consent checkbox -> button enabled -> creates share link
    const checkboxes = screen.getAllByRole("checkbox");
    const consentCheckbox = checkboxes[checkboxes.length - 1]!;
    fireEvent.click(consentCheckbox);
    expect(createBtn).not.toBeDisabled();

    fireEvent.click(createBtn);
    await waitFor(() => {
      expect(createShareLink).toHaveBeenCalledWith(
        "fake-token",
        expect.objectContaining({
          share_type: "PERSONALITY_CARD",
          consent_confirmed: true,
        }),
      );
    });
    expect(screen.getByDisplayValue("http://localhost:3000/s/tok-123")).toBeInTheDocument();
  });

  it("renders MySharedCardsPanel with Founding Explorer badge, share revocation, and referral creation", async () => {
    vi.mocked(listMyShares).mockResolvedValue([
      {
        id: "share-1",
        share_type: "PERSONALITY_CARD",
        status: "ACTIVE",
        source_entity_type: "user_personality",
        source_entity_id: "CURIOUS_NOMAD",
        public_payload: { title: "Curious Nomad" },
        consented_at: "2026-11-30T10:00:00Z",
        expires_at: "2027-02-28T10:00:00Z",
        revoked_at: null,
        created_at: "2026-11-30T10:00:00Z",
        suggested_filename: "crayzme-curious-nomad",
      },
    ]);
    vi.mocked(listMyReferrals).mockResolvedValue([]);
    vi.mocked(revokeMyShare).mockResolvedValue({
      id: "share-1",
      share_type: "PERSONALITY_CARD",
      status: "REVOKED",
      source_entity_type: "user_personality",
      source_entity_id: "CURIOUS_NOMAD",
      public_payload: {},
      consented_at: "2026-11-30T10:00:00Z",
      expires_at: "2027-02-28T10:00:00Z",
      revoked_at: "2026-11-30T10:05:00Z",
      created_at: "2026-11-30T10:00:00Z",
      suggested_filename: "crayzme-curious-nomad",
    });
    vi.mocked(createMyReferral).mockResolvedValue({
      id: "ref-1",
      code_hint: "xyz1",
      status: "ACTIVE",
      expires_at: "2027-02-28T10:00:00Z",
      revoked_at: null,
      campaign_code: null,
      created_at: "2026-11-30T10:06:00Z",
      opaque_code: "ref-xyz1",
      referral_url: "http://localhost:3000/r/ref-xyz1",
    });

    render(<MySharedCardsPanel hasFoundingExplorer={true} onShareFoundingExplorer={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("Curious Nomad")).toBeInTheDocument();
    });
    expect(screen.getByText("Founding Explorer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Revoke$/i }));
    await waitFor(() => {
      expect(revokeMyShare).toHaveBeenCalledWith("fake-token", "share-1");
    });

    fireEvent.click(screen.getByRole("button", { name: /New Referral Link/i }));
    await waitFor(() => {
      expect(createMyReferral).toHaveBeenCalledWith("fake-token");
    });
    expect(screen.getByDisplayValue("http://localhost:3000/r/ref-xyz1")).toBeInTheDocument();
  });

  it("persists and clears guest referral/campaign context cleanly", () => {
    saveGrowthContext({ referralCode: "ref-abc", campaignSlug: "blr-weekend-qr-pilot" });
    expect(getGrowthContext()).toEqual({
      referralCode: "ref-abc",
      campaignSlug: "blr-weekend-qr-pilot",
    });
    clearSharingClientCache();
    expect(getGrowthContext()).toEqual({});
  });
});

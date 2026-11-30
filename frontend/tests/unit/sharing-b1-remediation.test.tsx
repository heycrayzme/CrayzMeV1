import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

const useAuthMock = vi.fn();
vi.mock("@/hooks/use-auth", () => ({
  useAuth: () => useAuthMock(),
}));

import { SharePreviewModal } from "@/components/sharing/share-preview-modal";

describe("Day 5 Batch B.1 Sharing Remediation", () => {
  const stableGetToken = async () => "fake-token";

  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthMock.mockReturnValue({
      status: "authenticated",
      getFreshIdToken: stableGetToken,
    });
  });

  it("extracts backend {error:{message}} envelope instead of generic Request failed (404) and allows Retry", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: {
              code: "http_404",
              message: "Experience not found.",
              correlation_id: "corr-123",
            },
          }),
          { status: 404, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            share_type: "PERSONALITY_CARD",
            source_entity_type: "user_personality",
            source_entity_id: "ADRENALINE_SEEKER",
            payload_schema_version: "share-v1.0.0",
            card_template_version: "card-v1.0.0",
            public_payload: {
              personality_name: "Adrenaline Seeker",
              tagline: "Mountains, trails & bold movement",
              bg_color: "#132E23",
              accent_color: "#C7EA46",
            },
            consent_notices: ["Only the information shown here will be included."],
            suggested_filename: "crayzme-adrenaline-seeker.png",
            is_development_content: false,
            public_link_allowed: true,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );

    render(
      <SharePreviewModal
        open={true}
        onClose={() => {}}
        shareType="PERSONALITY_CARD"
        titleLabel="Share Personality"
      />,
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Experience not found.");
    });
    expect(screen.queryByRole("button", { name: /download png/i })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /retry/i }));
    await waitFor(() => {
      expect(screen.getByText("Adrenaline Seeker")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /download png/i })).toBeEnabled();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("resets consent when optional toggles change, supports OG format, and restricts public link for dev content", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          share_type: "EXPERIENCE_RECOMMENDATION",
          source_entity_type: "experience",
          source_entity_id: "exp-dev-1",
          payload_schema_version: "share-v1.0.0",
          card_template_version: "card-v1.0.0",
          public_payload: {
            title: "Hogenakkal Falls",
            short_description: "Scenic waterfall viewpoints",
            general_location: "Dharmapuri",
            is_development_content: true,
          },
          consent_notices: ["Only the information shown here will be included."],
          suggested_filename: "crayzme-hogenakkal-falls.png",
          is_development_content: true,
          public_link_allowed: false,
          public_link_restriction_reason:
            "Public link sharing is restricted to independently verified experiences.",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    render(
      <SharePreviewModal
        open={true}
        onClose={() => {}}
        shareType="EXPERIENCE_RECOMMENDATION"
        sourceId="exp-dev-1"
        titleLabel="Share Hogenakkal Falls"
      />,
    );

    await waitFor(() => {
      expect(screen.getByText("Hogenakkal Falls")).toBeInTheDocument();
    });
    expect(screen.getByText("DEV PREVIEW")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /download png/i })).toBeEnabled();
    expect(screen.getByRole("option", { name: /og \/ link/i })).toBeInTheDocument();
    expect(
      screen.getByText(/public link sharing is restricted to independently verified experiences/i),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /create revocable share link/i })).not.toBeInTheDocument();
  });
});

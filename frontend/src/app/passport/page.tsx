import type { Metadata } from "next";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { PreviewRouteShell } from "@/components/layout/preview-route-shell";

export const metadata: Metadata = {
  title: "My Passport",
  description: "Verified CRAYZ Passport stamps and XP preview.",
  robots: { index: false, follow: false },
};

export default function PassportPage() {
  return (
    <ProtectedRoute>
      <PreviewRouteShell
        badgeLabel="Scheduled for Day 4+"
        title="Your verified CRAYZ Passport"
        summary="Verified completions earn one lifetime Passport stamp per experience, XP ledger entries, exploration levels, and shareable milestones."
        plannedCapabilities={[
          "One lifetime verified Passport stamp per experience",
          "Repeat-visit history without inflating unique stamp counts",
          "Idempotent XP ledger, levels, and achievement badges",
        ]}
      />
    </ProtectedRoute>
  );
}

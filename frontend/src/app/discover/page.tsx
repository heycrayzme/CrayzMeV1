import type { Metadata } from "next";

import { PreviewRouteShell } from "@/components/layout/preview-route-shell";

export const metadata: Metadata = {
  title: "Discover My CRAYZ",
  description: "Constraint-aware Safe Bet, Adjacent, and Wildcard discovery preview.",
};

export default function DiscoverPage() {
  return (
    <PreviewRouteShell
      badgeLabel="Scheduled for Day 2+"
      title="Constraint-aware CRAYZ discovery"
      summary="Soon you'll be able to pick your available hours, budget, companion mode, and mood to receive tailored Safe Bet, Adjacent, and Wildcard recommendations in Bengaluru."
      plannedCapabilities={[
        "Filter by time window, budget in INR, and solo/group companion fit",
        "Balanced Safe Bet, Adjacent, and Wildcard recommendation buckets",
        "Deterministic rule-based scoring without requiring external AI",
      ]}
    />
  );
}

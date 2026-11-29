import type { Metadata } from "next";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { PreviewRouteShell } from "@/components/layout/preview-route-shell";

export const metadata: Metadata = {
  title: "My Journey",
  description: "Experience lifecycle management preview.",
  robots: { index: false, follow: false },
};

export default function JourneyPage() {
  return (
    <ProtectedRoute>
      <PreviewRouteShell
        badgeLabel="Scheduled for Day 3+"
        title="Save & plan your journeys"
        summary="Track experiences from Selected to Going, Completed, and repeat visits — with separate completion verification."
        plannedCapabilities={[
          "Save experiences and set target dates",
          "Transition journeys across Selected, Going, Completed, and Cancelled",
          "Log repeat visits and post-experience reflections",
        ]}
      />
    </ProtectedRoute>
  );
}

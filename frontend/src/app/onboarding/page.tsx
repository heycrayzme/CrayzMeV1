import type { Metadata } from "next";

import { PreviewRouteShell } from "@/components/layout/preview-route-shell";

export const metadata: Metadata = {
  title: "Onboarding Preview",
  description: "Gamified CRAYZ personality onboarding preview.",
  robots: { index: false, follow: false },
};

export default function OnboardingPage() {
  return (
    <PreviewRouteShell
      badgeLabel="Scheduled for Day 2"
      title="Gamified CRAYZ personality onboarding"
      summary="Onboarding will help identify your CRAYZ exploration style and save your persistent preferences in Bengaluru."
      plannedCapabilities={[
        "Quick interactive preference & curiosity quiz",
        "CRAYZ personality classification",
        "Persistent user preference profile stored on the backend",
      ]}
    />
  );
}

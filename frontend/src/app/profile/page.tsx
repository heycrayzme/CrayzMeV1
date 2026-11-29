import type { Metadata } from "next";

import { PreviewRouteShell } from "@/components/layout/preview-route-shell";

export const metadata: Metadata = {
  title: "Profile Preview",
  description: "Google authentication and user preferences preview.",
  robots: { index: false, follow: false },
};

export default function ProfilePage() {
  return (
    <PreviewRouteShell
      badgeLabel="Scheduled for Day 2"
      title="Account & preferences"
      summary="Firebase Google Authentication and persistent profile preferences will launch in Day 2. Day 1 supports guest discovery without sign-in."
      plannedCapabilities={[
        "Sign in with Google via Firebase Authentication",
        "Manage city, budget, travel-time, and accessibility preferences",
        "View earned achievements and Passport summary",
      ]}
    />
  );
}

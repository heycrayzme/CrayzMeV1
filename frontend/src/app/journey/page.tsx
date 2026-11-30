import type { Metadata } from "next";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { JourneyDashboard } from "@/components/journeys/journey-dashboard";

export const metadata: Metadata = {
  title: "My Journey",
  description: "Your private CRAYZME journey, completed experiences, and evolving preferences.",
};

export default function JourneyPage() {
  return (
    <ProtectedRoute>
      <JourneyDashboard />
    </ProtectedRoute>
  );
}

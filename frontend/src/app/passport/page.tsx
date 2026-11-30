import type { Metadata } from "next";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { PassportDashboard } from "@/components/passport/passport-dashboard";

export const metadata: Metadata = {
  title: "CRAYZ Passport",
  description: "Your private lifetime collection of independently verified real-world CRAYZ stamps.",
};

export default function PassportPage() {
  return (
    <ProtectedRoute>
      <PassportDashboard />
    </ProtectedRoute>
  );
}

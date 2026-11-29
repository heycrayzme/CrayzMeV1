import type { Metadata } from "next";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Privacy Policy (Draft)",
  description: "Draft Privacy Policy for CRAYZME — pending legal review before public launch.",
};

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6 lg:px-8">
      <Badge variant="draft">DRAFT — Pending Legal Review</Badge>
      <h1 className="mt-4 text-3xl font-extrabold text-[var(--crayz-forest)]">
        Privacy Policy (Draft)
      </h1>
      <Card className="mt-6 space-y-4 text-sm leading-relaxed text-[var(--crayz-charcoal)]">
        <p>
          <strong>Notice:</strong> This Privacy Policy is a Day 1 working draft and is not yet
          finalized for public production launch.
        </p>
        <p>
          CRAYZME is designed to support guest discovery without requiring an account. When Google
          authentication and personal Passport features are enabled in subsequent sprint days, only
          minimal identity and preference data required for personalization and verification will be
          stored.
        </p>
        <p>
          Server logs redact credentials, tokens, and private user identifiers.
        </p>
      </Card>
    </div>
  );
}

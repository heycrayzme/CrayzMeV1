import type { Metadata } from "next";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Terms of Use (Draft)",
  description: "Draft Terms of Use for CRAYZME — pending legal review before public launch.",
};

export default function TermsPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6 lg:px-8">
      <Badge variant="draft">DRAFT — Pending Legal Review</Badge>
      <h1 className="mt-4 text-3xl font-extrabold text-[var(--crayz-forest)]">
        Terms of Use (Draft)
      </h1>
      <Card className="mt-6 space-y-4 text-sm leading-relaxed text-[var(--crayz-charcoal)]">
        <p>
          <strong>Notice:</strong> These Terms of Use are a Day 1 working draft and are not yet
          finalized for public production launch.
        </p>
        <p>
          CRAYZME provides structured guidance for independently pursued DIY experiences and hosted
          activities. Participants remain responsible for assessing local weather, terrain,
          official permits, and personal fitness before embarking on any outdoor or indoor activity.
        </p>
      </Card>
    </div>
  );
}

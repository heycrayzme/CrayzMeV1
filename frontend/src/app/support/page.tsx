import type { Metadata } from "next";
import Link from "next/link";

import { SupportContactCard } from "@/components/support/support-contact-card";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Support & Verification",
  description:
    "How CRAYZME verifies catalogue information, handles safety updates, and supports explorers in Bengaluru.",
};

export default function SupportPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 lg:px-8">
      <Badge variant="sage">Support &amp; Trust</Badge>
      <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
        How we keep experience details honest and safe
      </h1>

      <div className="mt-8 space-y-6">
        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            Why is the public catalogue currently empty or small?
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            On Day 1, CRAYZME seeds Bengaluru candidate destinations in draft status only. No place
            is published publicly until opening hours, entry costs, access permissions, and safety
            notes are verified.
          </p>
        </Card>

        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            How Passport verification works
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Marking a journey completed does not automatically issue a Passport stamp. Completion
            verification is tracked separately so stamps remain trustworthy milestones.
          </p>
        </Card>

        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            Reporting inaccurate hours or safety changes
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            You can report venue updates directly from any experience page or reach out to our team
            at{" "}
            <a
              href="mailto:hey@crayzme.com"
              className="font-semibold text-[var(--crayz-forest)] underline"
            >
              hey@crayzme.com
            </a>
            .
          </p>
        </Card>

        <SupportContactCard />
      </div>

      <div className="mt-8">
        <Link href="/explore" className={buttonClasses("secondary", "md")}>
          Return to Explore
        </Link>
      </div>
    </div>
  );
}

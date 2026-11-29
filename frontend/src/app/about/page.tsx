import type { Metadata } from "next";
import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "About CRAYZME",
  description:
    "Learn how CRAYZME helps people in Bengaluru discover, verify, and remember real-world DIY and hosted experiences.",
};

export default function AboutPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 lg:px-8">
      <Badge variant="lime">Follow what you love.</Badge>
      <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
        Experiences beyond routine, built for real life
      </h1>
      <p className="mt-4 text-lg leading-relaxed text-[var(--crayz-ink-muted)]">
        CRAYZME is a real-world experience discovery and personal memory platform launching first in
        Bengaluru, India. We believe meaningful moments shouldn&apos;t depend on expensive tickets
        or algorithmic feeds.
      </p>

      <div className="mt-10 grid gap-6 sm:grid-cols-2">
        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            DIY &amp; Hosted, Never Ticket-Locked
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Whether it&apos;s an early-morning solo walk through a botanical garden or a hosted
            studio workshop, CRAYZME treats independent exploration and curated sessions equally.
          </p>
        </Card>
        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            AI-Enabled, Not AI-Dependent
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Core discovery, constraint filtering, journey tracking, and Passport verification run on
            structured, transparent domain rules without requiring an LLM.
          </p>
        </Card>
        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            Verification Before Publication
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Candidate places remain unpublished drafts until costs, timings, access rules, and
            safety information are checked against real supporting evidence.
          </p>
        </Card>
        <Card>
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">
            Meaningful CRAYZ Passport
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Each verified experience awards a single lifetime Passport stamp while supporting
            unlimited repeat visits, XP progression, and personal reflections.
          </p>
        </Card>
      </div>

      <div className="mt-10 flex flex-wrap gap-3">
        <Link href="/explore" className={buttonClasses("primary", "md")}>
          Explore experiences
        </Link>
        <Link href="/support" className={buttonClasses("outline", "md")}>
          Support &amp; verification info
        </Link>
      </div>
    </div>
  );
}

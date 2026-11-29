import type { Metadata } from "next";
import Link from "next/link";
import { Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Discover Your CRAYZ",
  description: "Welcome to CRAYZME onboarding — find your exploration personality in under a minute.",
  robots: { index: false, follow: false },
};

export default function OnboardingPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6 lg:px-8">
      <Card className="p-8 sm:p-10">
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant="lime">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Onboarding Welcome
          </Badge>
          <Badge variant="outline">5-Step Flow Coming in Batch B</Badge>
        </div>

        <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
          Let&apos;s discover your CRAYZ.
        </h1>
        <p className="mt-3 text-lg leading-relaxed text-[var(--crayz-ink-muted)]">
          Find your exploration personality in under a minute.
        </p>

        <div className="mt-6 rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-5 text-sm leading-relaxed text-[var(--crayz-charcoal)]">
          The interactive five-step gamified onboarding and personality reveal will launch in Day 2
          Batch B. Meanwhile, you can set your starting preferences anytime or resume onboarding
          later without losing your place.
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/profile/preferences" className={buttonClasses("primary", "md")}>
            Set preferences now
          </Link>
          <Link href="/discover" className={buttonClasses("secondary", "md")}>
            Resume later &amp; explore
          </Link>
        </div>
      </Card>
    </div>
  );
}

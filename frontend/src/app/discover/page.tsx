"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Compass, Sparkles } from "lucide-react";

import { AskCrayzPanel } from "@/components/discovery/ask-crayz-panel";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { loadDiscoveryDraft } from "@/lib/discovery/client";
import type { DiscoveryIntentDraft } from "@/lib/discovery/types";

export default function DiscoverPage() {
  const { status, user } = useAuth();
  const [draft, setDraft] = useState<DiscoveryIntentDraft | null>(null);

  useEffect(() => {
    setDraft(loadDiscoveryDraft());
  }, []);

  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
      <Badge variant="lime">Day 3 Preview · Deterministic Discovery</Badge>
      <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
        Discover your next CRAYZ
      </h1>
      <p className="mt-2 text-base text-[var(--crayz-ink-muted)]">
        Personalized Safe Bet, Adjacent, and Wildcard recommendations launch in Day 3 using
        deterministic constraint scoring (zero LLM dependency).
      </p>

      {draft ? (
        <Card className="mt-6 border-[var(--crayz-forest)]/25 bg-[var(--crayz-lime)]/25 p-6">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            Preserved Ask CRAYZ Request
          </div>
          {draft.raw_query ? (
            <p className="mt-2 text-base font-semibold text-[var(--crayz-forest)]">
              &ldquo;{draft.raw_query}&rdquo;
            </p>
          ) : null}
          <div className="mt-3 flex flex-wrap gap-2">
            <Badge variant="forest">City: {draft.starting_city}</Badge>
            {draft.quick_replies.map((chip) => (
              <Badge key={chip} variant="outline">
                {chip.replaceAll("_", " ")}
              </Badge>
            ))}
            {draft.available_minutes ? (
              <Badge variant="outline">{draft.available_minutes} min</Badge>
            ) : null}
            {draft.budget_max_minor !== null ? (
              <Badge variant="outline">Up to ₹{Math.round(draft.budget_max_minor / 100)}</Badge>
            ) : null}
          </div>
        </Card>
      ) : null}

      {status === "authenticated" && user ? (
        <Card className="mt-6 p-5">
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Active Explorer Profile
          </p>
          <p className="mt-1 text-sm font-bold text-[var(--crayz-forest)]">
            {user.crayz_personality_type
              ? `Personality: ${user.crayz_personality_type.replaceAll("_", " ")} · City: ${user.home_city}`
              : `Home city: ${user.home_city} · Onboarding ${user.onboarding_status.replaceAll("_", " ")}`}
          </p>
        </Card>
      ) : null}

      <Card className="mt-6 p-6">
        <AskCrayzPanel onSubmitted={() => setDraft(loadDiscoveryDraft())} />
      </Card>

      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/explore" className={buttonClasses("secondary", "md")}>
          <Compass className="h-4 w-4" aria-hidden="true" />
          Browse verified Explore catalogue
        </Link>
        <Link href="/onboarding" className={buttonClasses("outline", "md")}>
          Take / Update CRAYZ quiz
        </Link>
      </div>
    </div>
  );
}

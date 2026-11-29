"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Compass, Sparkles } from "lucide-react";

import { XpProgress } from "@/components/gamification/xp-progress";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { fetchGamificationSummary, fetchMyOnboardingState } from "@/lib/onboarding/client";
import type { GamificationSummary, OnboardingState } from "@/lib/onboarding/types";

export function HomePersonalizedBanner() {
  const { status, user, getFreshIdToken } = useAuth();
  const [onbState, setOnbState] = useState<OnboardingState | null>(null);
  const [gamification, setGamification] = useState<GamificationSummary | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      if (status !== "authenticated") {
        setOnbState(null);
        setGamification(null);
        return;
      }
      const token = await getFreshIdToken();
      if (!token || !active) return;
      try {
        const [onb, gam] = await Promise.all([
          fetchMyOnboardingState(token),
          fetchGamificationSummary(token),
        ]);
        if (!active) return;
        setOnbState(onb);
        setGamification(gam);
      } catch {
        // Keep silent fallback if transient network error occurs.
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [status, getFreshIdToken]);

  if (status !== "authenticated" || !user) {
    return null;
  }

  if (user.onboarding_status !== "COMPLETED") {
    return (
      <section className="mx-auto max-w-6xl px-4 pt-6 sm:px-6 lg:px-8">
        <Card className="border-[var(--crayz-forest)]/20 bg-[var(--crayz-lime)]/30 p-6">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <Badge variant="forest">Welcome to CRAYZME</Badge>
              <h2 className="mt-2 text-xl font-extrabold text-[var(--crayz-forest)]">
                Continue discovering your CRAYZ
              </h2>
              <p className="mt-1 text-sm text-[var(--crayz-charcoal)]">
                {onbState
                  ? `Profile completeness: ${onbState.completeness.percentage}% — finish the quick quiz to unlock your first achievement.`
                  : "Finish the 5-step exploration quiz in under a minute."}
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link href="/onboarding" className={buttonClasses("primary", "md")}>
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Resume onboarding
              </Link>
              <Link href="/explore" className={buttonClasses("outline", "md")}>
                Explore catalogue
              </Link>
            </div>
          </div>
        </Card>
      </section>
    );
  }

  return (
    <section className="mx-auto max-w-6xl px-4 pt-6 sm:px-6 lg:px-8">
      <Card className="border-[var(--crayz-border)] bg-white p-6 sm:p-8">
        <div className="grid items-center gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <Badge variant="lime">
              {onbState?.personality?.primary_name || user.crayz_personality_type || "Explorer"}
            </Badge>
            <h2 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)]">
              Welcome back, {user.display_name || "Explorer"}. What&apos;s your CRAYZ today?
            </h2>
            <div className="mt-5 flex flex-wrap gap-2.5">
              <Link href="/discover" className={buttonClasses("primary", "sm")}>
                <Compass className="h-4 w-4" aria-hidden="true" />
                Find my next CRAYZ
              </Link>
              <Link href="/explore" className={buttonClasses("secondary", "sm")}>
                Explore experiences
              </Link>
              <Link href="/journey" className={buttonClasses("outline", "sm")}>
                My Journey
              </Link>
              <Link href="/passport" className={buttonClasses("outline", "sm")}>
                My Passport
              </Link>
            </div>
          </div>
          {gamification ? (
            <div className="lg:col-span-5">
              <XpProgress gamification={gamification} compact />
            </div>
          ) : null}
        </div>
      </Card>
    </section>
  );
}

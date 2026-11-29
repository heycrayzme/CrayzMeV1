import Link from "next/link";
import { ArrowRight, CheckCircle2, Compass, MapPin, ShieldCheck, Sparkles } from "lucide-react";

import { AskCrayzSection } from "@/components/discovery/ask-crayz-panel";
import { CategoryGrid } from "@/components/landing/category-grid";
import { ExperienceBuckets } from "@/components/landing/experience-buckets";
import { HeroIllustration } from "@/components/landing/hero-illustration";
import { HomePersonalizedBanner } from "@/components/landing/home-personalized-banner";
import { PassportPreview } from "@/components/landing/passport-preview";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { MotionReveal } from "@/components/ui/motion-reveal";
import { fetchCategories } from "@/lib/api-client";
import type { CategoryPublic } from "@/lib/types";

export const dynamic = "force-dynamic";

const JOURNEY_STEPS = [
  {
    step: "01",
    title: "Discover",
    text: "Start with your time, budget, energy, and who you are exploring with — solo or with company.",
  },
  {
    step: "02",
    title: "Personalize",
    text: "Get Safe Bet, Adjacent, and Wildcard ideas matched to your CRAYZ profile without AI dependency.",
  },
  {
    step: "03",
    title: "Plan & Experience",
    text: "Follow clear DIY instructions or verified hosted options with honest travel and safety notes.",
  },
  {
    step: "04",
    title: "Verify & Stamp",
    text: "Confirm your visit to earn a lifetime CRAYZ Passport stamp, XP, and repeat-visit memories.",
  },
];

async function loadCategoriesSafe(): Promise<CategoryPublic[]> {
  try {
    const res = await fetchCategories();
    return res.items;
  } catch {
    return [];
  }
}

export default async function HomePage() {
  const categories = await loadCategoriesSafe();

  return (
    <div>
      <HomePersonalizedBanner />
      {/* Hero Section */}
      <section className="mx-auto max-w-6xl px-4 pt-10 pb-16 sm:px-6 sm:pt-14 lg:px-8 lg:pt-20">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <Badge variant="lime">
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              Launching first in Bengaluru, India
            </Badge>

            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-5xl lg:text-6xl">
              Life happens beyond routine.
            </h1>

            <p className="mt-5 max-w-2xl text-lg leading-relaxed text-[var(--crayz-ink-muted)]">
              Discover experiences that match your curiosity, your time and your budget. Explore
              independently or with others, and build your lifetime CRAYZ Passport.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link href="/onboarding" className={buttonClasses("primary", "lg")}>
                Discover my CRAYZ
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link href="/explore" className={buttonClasses("outline", "lg")}>
                Explore experiences
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap gap-6 text-sm font-medium text-[var(--crayz-forest)]">
              <span className="inline-flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                DIY &amp; hosted experiences
              </span>
              <span className="inline-flex items-center gap-2">
                <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                Verified field details only
              </span>
              <span className="inline-flex items-center gap-2">
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                Follow what you love
              </span>
            </div>
          </div>

          <div className="lg:col-span-5">
            <HeroIllustration />
          </div>
        </div>
      </section>

      {/* Primary Discovery CTA Strip */}
      <section className="border-y border-[var(--crayz-border)] bg-[var(--crayz-forest)] text-[var(--crayz-cream)]">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-4 px-4 py-7 sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-[var(--crayz-lime)]">
              Experiences beyond routine
            </p>
            <p className="mt-1 text-lg font-semibold">
              Not dependent on ticketed events — built for everyday curiosity.
            </p>
          </div>
          <Link href="/explore" className={buttonClasses("primary", "md")}>
            Browse Bengaluru catalogue
          </Link>
        </div>
      </section>

      <AskCrayzSection />

      {/* Categories Section */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
        <MotionReveal>
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <Badge variant="sage">Curated Pillars</Badge>
              <h2 className="mt-3 text-2xl font-bold tracking-tight text-[var(--crayz-forest)] sm:text-3xl">
                Explore by what moves you
              </h2>
            </div>
            <Link
              href="/explore"
              className="text-sm font-bold text-[var(--crayz-forest)] hover:underline"
            >
              View all categories →
            </Link>
          </div>

          <div className="mt-8">
            <CategoryGrid categories={categories} />
          </div>
        </MotionReveal>
      </section>

      {/* Safe Bet / Adjacent / Wildcard */}
      <section className="border-y border-[var(--crayz-border)] bg-[var(--crayz-cream-warm)]/60">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
          <MotionReveal>
            <ExperienceBuckets />
          </MotionReveal>
        </div>
      </section>

      {/* How CRAYZME Works */}
      <section id="how-it-works" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
        <MotionReveal>
          <div className="max-w-2xl">
            <Badge variant="outline">The Journey</Badge>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-[var(--crayz-forest)] sm:text-3xl">
              How CRAYZME turns spare hours into real stories
            </h2>
          </div>

          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {JOURNEY_STEPS.map((item) => (
              <Card key={item.step}>
                <span className="text-xs font-extrabold tracking-widest text-[var(--crayz-forest)]">
                  STEP {item.step}
                </span>
                <h3 className="mt-3 text-lg font-bold text-[var(--crayz-forest)]">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
                  {item.text}
                </p>
              </Card>
            ))}
          </div>
        </MotionReveal>
      </section>

      {/* CRAYZ Passport & Gamification Preview */}
      <section className="border-y border-[var(--crayz-border)] bg-[var(--crayz-cream-warm)]/50">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
          <MotionReveal>
            <PassportPreview />
          </MotionReveal>
        </div>
      </section>

      {/* Bengaluru-first Launch & Final CTA */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:px-8">
        <Card className="bg-[var(--crayz-forest)] p-8 text-[var(--crayz-cream)] sm:p-12">
          <div className="grid items-center gap-8 lg:grid-cols-12">
            <div className="lg:col-span-8">
              <Badge variant="lime">Bengaluru-First Launch</Badge>
              <h2 className="mt-4 text-2xl font-extrabold tracking-tight sm:text-4xl">
                Follow what you love — starting right in Bengaluru.
              </h2>
              <p className="mt-3 max-w-2xl text-base leading-relaxed text-[var(--crayz-sage)]">
                From early morning botanical walks and lakeside resets to heritage temples and
                hands-on studios, every published CRAYZME experience is checked for practical costs,
                timings, and safety.
              </p>
            </div>
            <div className="flex flex-wrap gap-3 lg:col-span-4 lg:justify-end">
              <Link href="/onboarding" className={buttonClasses("primary", "lg")}>
                <Compass className="h-4 w-4" aria-hidden="true" />
                Discover my CRAYZ
              </Link>
            </div>
          </div>
        </Card>
      </section>
    </div>
  );
}

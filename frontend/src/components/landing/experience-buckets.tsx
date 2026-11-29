import { Compass, ShieldCheck, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

interface BucketItem {
  id: string;
  label: string;
  marker: string;
  definition: string;
  illustrativeExample: string;
  constraintNote: string;
  icon: typeof ShieldCheck;
  accentClass: string;
}

const BUCKETS: BucketItem[] = [
  {
    id: "safe-bet",
    label: "Safe Bet",
    marker: "01 · Familiar Anchor",
    definition: "Something you already love.",
    illustrativeExample:
      "Illustrative example: A calm early-morning botanical garden loop when you already enjoy quiet green walks.",
    constraintNote: "High confidence · Low friction",
    icon: ShieldCheck,
    accentClass: "border-t-4 border-t-[var(--crayz-forest)]",
  },
  {
    id: "adjacent",
    label: "Adjacent",
    marker: "02 · Gentle Stretch",
    definition: "Something related that expands your interests.",
    illustrativeExample:
      "Illustrative example: Pairing your morning walk habit with an architectural heritage trail or filter-coffee story.",
    constraintNote: "Bridges existing curiosity",
    icon: Compass,
    accentClass: "border-t-4 border-t-[var(--crayz-sage)]",
  },
  {
    id: "wildcard",
    label: "Wildcard",
    marker: "03 · Unexpected Spark",
    definition: "Something unexpected that remains within your practical constraints.",
    illustrativeExample:
      "Illustrative example: A beginner pottery studio hour or twilight astronomy session that still fits your budget and time.",
    constraintNote: "Fresh territory · Same constraints",
    icon: Sparkles,
    accentClass: "border-t-4 border-t-[var(--crayz-lime)]",
  },
];

export function ExperienceBuckets() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Badge variant="sage">Illustrative Recommendation Model</Badge>
          <h2 className="mt-3 text-2xl font-bold tracking-tight text-[var(--crayz-forest)] sm:text-3xl">
            Three thoughtful ways to step beyond routine
          </h2>
        </div>
        <p className="max-w-md text-sm text-[var(--crayz-ink-muted)]">
          The examples below illustrate how Safe Bet, Adjacent, and Wildcard work. Personalized
          recommendations launch in Day 2.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {BUCKETS.map((bucket) => {
          const Icon = bucket.icon;
          return (
            <Card key={bucket.id} className={bucket.accentClass}>
              <div className="flex items-center justify-between gap-3">
                <span className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
                  {bucket.marker}
                </span>
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--crayz-cream)] text-[var(--crayz-forest)]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
              </div>
              <h3 className="mt-4 text-xl font-bold text-[var(--crayz-forest)]">{bucket.label}</h3>
              <p className="mt-2 text-base font-medium text-[var(--crayz-charcoal)]">
                {bucket.definition}
              </p>
              <p className="mt-4 rounded-xl bg-[var(--crayz-cream)] p-3.5 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
                {bucket.illustrativeExample}
              </p>
              <p className="mt-4 text-xs font-semibold uppercase tracking-wide text-[var(--crayz-forest)]">
                {bucket.constraintNote}
              </p>
            </Card>
          );
        })}
      </div>
    </div>
  );
}

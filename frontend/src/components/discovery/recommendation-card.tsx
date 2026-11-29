"use client";

import Link from "next/link";
import { AlertCircle, Clock, Compass, MapPin, ShieldCheck, Sparkles, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";

const BUCKET_META: Record<
  RecommendationCardPayload["recommendation_type"],
  { label: string; subtitle: string; badgeVariant: "lime" | "forest" | "outline"; border: string }
> = {
  SAFE_BET: {
    label: "Safe Bet",
    subtitle: "Familiar & strong constraint fit",
    badgeVariant: "lime",
    border: "border-[var(--crayz-forest)]/30",
  },
  ADJACENT: {
    label: "Adjacent",
    subtitle: "Complementary discovery",
    badgeVariant: "forest",
    border: "border-[var(--crayz-sage)]/40",
  },
  WILDCARD: {
    label: "Wildcard",
    subtitle: "Fresh angle within your limits",
    badgeVariant: "outline",
    border: "border-[var(--crayz-forest)]/20",
  },
};

interface RecommendationCardProps {
  card: RecommendationCardPayload;
  onOpenDetail?: (card: RecommendationCardPayload) => void;
}

export function RecommendationCard({ card, onOpenDetail }: RecommendationCardProps) {
  const meta = BUCKET_META[card.recommendation_type];
  const imgUrl =
    card.primary_media?.url ||
    `/images/experiences/${card.primary_category?.slug ?? "nature"}.svg`;
  const verifiedDate = new Date(card.last_verified_at).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

  const costText =
    card.cost_type === "FREE"
      ? "Free entry"
      : formatCurrencyRange(card.estimated_cost_min_minor, card.estimated_cost_max_minor, card.currency);

  return (
    <Card
      className={`flex h-full flex-col overflow-hidden border-2 bg-white transition hover:shadow-md ${meta.border}`}
      data-testid={`recommendation-card-${card.recommendation_type.toLowerCase()}`}
    >
      <div className="relative aspect-[16/9] w-full overflow-hidden bg-[var(--crayz-forest)]/5">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={imgUrl}
          alt={card.primary_media?.alt_text ?? `${card.title} illustration`}
          className="h-full w-full object-cover"
        />
        <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
          <Badge variant={meta.badgeVariant}>
            <Sparkles className="h-3 w-3" aria-hidden="true" />
            {meta.label}
          </Badge>
          <Badge variant="outline" className="bg-white/95">
            {card.experience_type}
          </Badge>
        </div>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
          {meta.subtitle}
          {card.primary_category ? ` · ${card.primary_category.name}` : ""}
        </p>

        <h2 className="mt-1.5 text-xl font-extrabold text-[var(--crayz-forest)]">{card.title}</h2>

        <p className="mt-1 flex items-center gap-1.5 text-xs font-medium text-[var(--crayz-ink-muted)]">
          <MapPin className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {card.locality ? `${card.locality}, ${card.city}` : card.location_name}
        </p>

        <p className="mt-3 rounded-xl bg-[var(--crayz-cream)] px-3 py-2.5 text-sm font-medium text-[var(--crayz-forest)]">
          {card.explanation}
        </p>

        <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-[var(--crayz-ink-muted)]">
          <div className="flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5 text-[var(--crayz-forest)]" aria-hidden="true" />
            <span>
              {formatDurationMinutes(card.estimated_duration_minutes)}
              {card.estimated_travel_duration_minutes
                ? ` (+~${card.estimated_travel_duration_minutes}m travel)`
                : ""}
            </span>
          </div>
          <div className="font-semibold text-[var(--crayz-forest)]">
            {costText} ({card.cost_basis === "PER_GROUP" ? "group" : "person"})
          </div>
          {card.suitable_companions.length > 0 ? (
            <div className="col-span-2 flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5 text-[var(--crayz-forest)]" aria-hidden="true" />
              <span>Suited for: {card.suitable_companions.slice(0, 4).join(", ")}</span>
            </div>
          ) : null}
        </div>

        {card.limitations.length > 0 ? (
          <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50/70 px-3 py-2 text-xs text-amber-950">
            <p className="flex items-center gap-1 font-semibold">
              <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              Good to know
            </p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {card.limitations.slice(0, 2).map((lim) => (
                <li key={lim}>{lim}</li>
              ))}
            </ul>
          </div>
        ) : null}

        <div className="mt-auto pt-4">
          <div className="mb-3 flex items-center justify-between text-[11px] text-[var(--crayz-ink-muted)]">
            <span className="inline-flex items-center gap-1 font-semibold text-[var(--crayz-forest)]">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Verified {verifiedDate}
            </span>
            <span>Risk: {card.risk_level}</span>
          </div>

          <Link
            href={`/experiences/${encodeURIComponent(card.slug)}`}
            onClick={() => onOpenDetail?.(card)}
            className={`${buttonClasses("primary", "md")} w-full justify-center`}
          >
            <Compass className="h-4 w-4" aria-hidden="true" />
            View Experience
          </Link>
        </div>
      </div>
    </Card>
  );
}

"use client";

import Link from "next/link";
import { AlertCircle, Clock, Compass, MapPin, Sparkles, Wallet } from "lucide-react";

import { JourneySaveButton } from "@/components/journeys/journey-save-button";
import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ExperienceImage } from "@/components/ui/experience-image";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";

const BUCKET_META: Record<
  RecommendationCardPayload["recommendation_type"],
  { label: string; subtitle: string; badgeVariant: "lime" | "forest" | "outline"; border: string }
> = {
  SAFE_BET: {
    label: "Safe Bet",
    subtitle: "Something you'll love.",
    badgeVariant: "lime",
    border: "border-[var(--crayz-forest)]/30",
  },
  ADJACENT: {
    label: "Adjacent",
    subtitle: "Explore a related interest.",
    badgeVariant: "forest",
    border: "border-[var(--crayz-sage)]/40",
  },
  WILDCARD: {
    label: "Wildcard",
    subtitle: "Try something different.",
    badgeVariant: "outline",
    border: "border-[var(--crayz-forest)]/20",
  },
};

function formatExperienceTypeLabel(value: string): string {
  if (value === "DIY") return "DIY";
  if (value === "HOSTED") return "Hosted";
  return "DIY / Hosted";
}

interface RecommendationCardProps {
  card: RecommendationCardPayload;
  onOpenDetail?: (card: RecommendationCardPayload) => void;
}

export function RecommendationCard({ card, onOpenDetail }: RecommendationCardProps) {
  const meta = BUCKET_META[card.recommendation_type];
  const costText =
    card.cost_type === "FREE"
      ? "Free entry"
      : formatCurrencyRange(
          card.estimated_cost_min_minor,
          card.estimated_cost_max_minor,
          card.currency,
        );

  const hasImportantNotice = card.risk_level !== "LOW" || card.limitations.length > 0;
  const primaryNotice =
    card.limitations[0] ||
    (card.risk_level !== "LOW"
      ? `${card.risk_level.charAt(0) + card.risk_level.slice(1).toLowerCase()} physical/safety awareness required.`
      : null);

  return (
    <Card
      className={`flex h-full flex-col overflow-hidden border-2 bg-white transition hover:shadow-md ${meta.border}`}
      data-testid={`recommendation-card-${card.recommendation_type.toLowerCase()}`}
    >
      <div className="relative">
        <ExperienceImage
          src={card.primary_media?.url}
          alt={card.primary_media?.alt_text ?? `${card.title} illustration`}
          categorySlug={card.primary_category?.slug}
          mediaType={card.primary_media?.media_type}
          width={card.primary_media?.width}
          height={card.primary_media?.height}
          priority
          showKindBadge
        />
        <div className="absolute left-3 top-3 flex flex-wrap gap-1.5">
          <Badge variant={meta.badgeVariant}>
            <Sparkles className="h-3 w-3" aria-hidden="true" />
            {meta.label}
          </Badge>
          <Badge variant="outline" className="bg-white/95">
            {formatExperienceTypeLabel(card.experience_type)}
          </Badge>
        </div>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <p className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
          {meta.subtitle}
          {card.primary_category ? ` · ${card.primary_category.name}` : ""}
        </p>

        <h2 className="mt-1 text-lg font-extrabold leading-snug text-[var(--crayz-forest)]">
          {card.title}
        </h2>

        <p className="mt-1 flex items-center gap-1.5 text-xs font-medium text-[var(--crayz-ink-muted)]">
          <MapPin className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span className="truncate">
            {card.locality ? `${card.locality}, ${card.city}` : card.location_name}
          </span>
        </p>

        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs font-medium text-[var(--crayz-forest)]">
          <span className="inline-flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            {formatDurationMinutes(card.estimated_duration_minutes)}
          </span>
          <span className="inline-flex items-center gap-1 font-semibold">
            <Wallet className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            {costText}
          </span>
        </div>

        <p className="mt-3 rounded-xl bg-[var(--crayz-cream)] px-3 py-2 text-xs leading-relaxed font-medium text-[var(--crayz-forest)]">
          {card.match_type && card.match_type !== "EXACT" && card.match_explanation
            ? card.match_explanation
            : card.explanation}
        </p>

        {hasImportantNotice && primaryNotice ? (
          <div className="mt-2.5 flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50/80 px-2.5 py-2 text-[11px] text-amber-950">
            <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span className="line-clamp-2">{primaryNotice}</span>
          </div>
        ) : null}

        <div className="mt-auto space-y-2 pt-4">
          <Link
            href={`/experiences/${encodeURIComponent(card.slug)}`}
            onClick={() => onOpenDetail?.(card)}
            className={`${buttonClasses("primary", "md")} w-full justify-center`}
          >
            <Compass className="h-4 w-4" aria-hidden="true" />
            View Experience
          </Link>
          <JourneySaveButton
            experienceId={card.experience_id}
            sourceContext="EXPLORE"
            recommendationBucket={card.recommendation_type}
            compact
          />
        </div>
      </div>
    </Card>
  );
}

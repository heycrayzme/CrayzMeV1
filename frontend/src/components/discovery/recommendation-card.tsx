"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CalendarPlus, Clock, Compass, MapPin, Share2, Sparkles, ThumbsDown, Wallet } from "lucide-react";
import { useState } from "react";

import { JourneySaveButton } from "@/components/journeys/journey-save-button";
import { PlanExperienceModal } from "@/components/journeys/plan-experience-modal";
import { QuickShareButtons } from "@/components/sharing/quick-share-buttons";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ExperienceImage } from "@/components/ui/experience-image";
import { useAuth } from "@/hooks/use-auth";
import { dismissRecommendation } from "@/lib/discovery/client";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";
import { savePendingGuestCommitment } from "@/lib/journeys/client";

const DISMISS_REASONS: Array<{ code: string; label: string }> = [
  { code: "NOT_INTERESTED_IN_ACTIVITY", label: "Not interested in this activity" },
  { code: "TOO_EXPENSIVE", label: "Too expensive" },
  { code: "TOO_FAR", label: "Too far" },
  { code: "NOT_ENOUGH_TIME", label: "Not enough time" },
  { code: "NOT_SUITABLE_FOR_COMPANIONS", label: "Not suitable for companions" },
  { code: "SAFETY_CONCERN", label: "Safety concern" },
  { code: "ACCESSIBILITY_CONCERN", label: "Accessibility concern" },
  { code: "ALREADY_EXPERIENCED", label: "Already experienced" },
  { code: "NOT_TODAY", label: "Not today" },
  { code: "OTHER", label: "Other" },
];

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
  discoveryRequestId?: string | null;
  onOpenDetail?: (card: RecommendationCardPayload) => void;
  onDismiss?: (card: RecommendationCardPayload, reason: string) => void;
}

export function RecommendationCard({
  card,
  discoveryRequestId = null,
  onOpenDetail,
  onDismiss,
}: RecommendationCardProps) {
  const router = useRouter();
  const { status, getFreshIdToken } = useAuth();
  const [showDismissMenu, setShowDismissMenu] = useState(false);
  const [dismissedMsg, setDismissedMsg] = useState<string | null>(null);
  const [dismissBusy, setDismissBusy] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const [planOpen, setPlanOpen] = useState(false);

  const detailHref = card.recommendation_id
    ? `/experiences/${encodeURIComponent(card.slug)}?rec=${encodeURIComponent(card.recommendation_id)}&bucket=${encodeURIComponent(card.recommendation_type)}${discoveryRequestId ? `&req=${encodeURIComponent(discoveryRequestId)}` : ""}`
    : `/experiences/${encodeURIComponent(card.slug)}`;

  function handleImGoingClick() {
    if (status !== "authenticated") {
      savePendingGuestCommitment({
        action: "IM_GOING",
        experienceId: card.experience_id,
        experienceSlug: card.slug,
        recommendationId: card.recommendation_id ?? null,
        recommendationBucket: card.recommendation_type,
        discoveryRequestId,
      });
      router.push(`/login?next=${encodeURIComponent(detailHref)}`);
      return;
    }
    setPlanOpen(true);
  }

  async function handleDismissReason(reasonCode: string) {
    if (!card.recommendation_id || dismissBusy) return;
    setDismissBusy(true);
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      await dismissRecommendation(card.recommendation_id, reasonCode, token);
      setDismissedMsg("Got it — we'll remember that for this session.");
      setShowDismissMenu(false);
      onDismiss?.(card, reasonCode);
    } catch {
      setShowDismissMenu(false);
    } finally {
      setDismissBusy(false);
    }
  }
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

        {card.materials && card.materials.length > 0 ? (
          <div className="mt-2.5 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/50 px-2.5 py-2 text-[11px]">
            <p className="font-bold text-[var(--crayz-forest)]">
              🧰 Materials ({card.materials.length})
              {card.supervision_required ? " · Adult supervision recommended" : ""}
            </p>
            <p className="mt-0.5 line-clamp-2 text-[var(--crayz-ink-muted)]">
              {card.materials
                .slice(0, 3)
                .map((m) =>
                  m.household_alternative
                    ? `${m.material_name} (alt: ${m.household_alternative})`
                    : m.material_name,
                )
                .join(", ")}
            </p>
            {card.recommended_products && card.recommended_products.length > 0 ? (
              <p className="mt-1 text-[10px] text-[var(--crayz-ink-muted)]">
                Optional kit: <strong>{card.recommended_products[0]?.title}</strong> (
                {card.recommended_products[0]?.stock_status === "UNKNOWN"
                  ? "Availability unverified"
                  : card.recommended_products[0]?.stock_status}
                {card.recommended_products[0]?.disclosure_label
                  ? ` · ${card.recommended_products[0]?.disclosure_label}`
                  : ""}
                )
              </p>
            ) : null}
          </div>
        ) : null}

        {card.mobility_options && card.mobility_options.length > 0 ? (
          <div className="mt-2.5 rounded-xl border border-[var(--crayz-border)] bg-white px-2.5 py-2 text-[11px]">
            <p className="font-bold text-[var(--crayz-forest)]">
              🚌 Mobility: {card.mobility_options[0]?.provider_name} · {card.mobility_options[0]?.fare_label}
            </p>
            {card.cost_breakdown ? (
              <p className="mt-0.5 text-[10px] text-[var(--crayz-ink-muted)]">
                Est. total ({card.cost_breakdown.group_size}x): ₹
                {Math.round(card.cost_breakdown.total_estimated_min_minor / 100)}–₹
                {Math.round(card.cost_breakdown.total_estimated_max_minor / 100)}
                {card.cost_breakdown.has_unconfirmed_prices ? " (includes estimates)" : ""}
              </p>
            ) : null}
          </div>
        ) : null}

        {card.applicable_dates || card.recommended_transport || (card.live_advisories && card.live_advisories.length > 0) ? (
          <div className="mt-2.5 space-y-1.5 rounded-xl border border-[var(--crayz-border)] bg-white px-2.5 py-2 text-[11px]">
            {card.applicable_dates ? (
              <p className="font-bold text-[var(--crayz-forest)]">
                📅 Dates: {card.applicable_dates}
              </p>
            ) : null}
            {card.recommended_transport ? (
              <p className="font-semibold text-emerald-900">
                🚇 Recommended: {card.recommended_transport}
              </p>
            ) : null}
            {card.live_advisories && card.live_advisories.length > 0 ? (
              <p className="text-amber-900">
                ⚠️ {card.live_advisories[0]?.headline}
              </p>
            ) : null}
            <p className="text-[10px] text-[var(--crayz-ink-muted)]">
              Verified:{" "}
              {new Date(card.last_verified_at).toLocaleDateString("en-IN", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })}
              {card.verification_sources && card.verification_sources[0]?.url ? (
                <>
                  {" · "}
                  <a
                    href={card.verification_sources[0].url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-semibold text-[var(--crayz-forest)] underline"
                  >
                    {card.verification_sources[0]?.label || "Source"}
                  </a>
                </>
              ) : null}
            </p>
          </div>
        ) : null}

        {card.materials && card.materials.length > 0 ? (
          <div className="mt-2.5 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/50 px-2.5 py-2 text-[11px]">
            <p className="font-bold text-[var(--crayz-forest)]">
              🧰 Materials ({card.materials.length})
              {card.supervision_required ? " · Adult supervision recommended" : ""}
            </p>
            <p className="mt-0.5 line-clamp-2 text-[var(--crayz-ink-muted)]">
              {card.materials
                .slice(0, 3)
                .map((m) =>
                  m.household_alternative
                    ? `${m.material_name} (alt: ${m.household_alternative})`
                    : m.material_name,
                )
                .join(", ")}
            </p>
            {card.recommended_products && card.recommended_products.length > 0 ? (
              <p className="mt-1 text-[10px] text-[var(--crayz-ink-muted)]">
                Optional kit: <strong>{card.recommended_products[0]?.title}</strong> (
                {card.recommended_products[0]?.stock_status === "UNKNOWN"
                  ? "Availability unverified"
                  : card.recommended_products[0]?.stock_status}
                {card.recommended_products[0]?.disclosure_label
                  ? ` · ${card.recommended_products[0]?.disclosure_label}`
                  : ""}
                )
              </p>
            ) : null}
          </div>
        ) : null}

        {card.mobility_options && card.mobility_options.length > 0 ? (
          <div className="mt-2.5 rounded-xl border border-[var(--crayz-border)] bg-white px-2.5 py-2 text-[11px]">
            <p className="font-bold text-[var(--crayz-forest)]">
              🚌 Mobility: {card.mobility_options[0]?.provider_name} · {card.mobility_options[0]?.fare_label}
            </p>
            {card.cost_breakdown ? (
              <p className="mt-0.5 text-[10px] text-[var(--crayz-ink-muted)]">
                Est. total ({card.cost_breakdown.group_size}x): ₹
                {Math.round(card.cost_breakdown.total_estimated_min_minor / 100)}–₹
                {Math.round(card.cost_breakdown.total_estimated_max_minor / 100)}
                {card.cost_breakdown.has_unconfirmed_prices ? " (includes estimates)" : ""}
              </p>
            ) : null}
          </div>
        ) : null}

        <div className="mt-auto space-y-2 pt-4">
          <Link
            href={detailHref}
            onClick={() => onOpenDetail?.(card)}
            className={`${buttonClasses("primary", "md")} w-full justify-center`}
          >
            <Compass className="h-4 w-4" aria-hidden="true" />
            View Experience
          </Link>
          <div className="grid grid-cols-2 gap-2">
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="w-full justify-center"
              onClick={handleImGoingClick}
            >
              <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
              I&apos;m Going!
            </Button>
            <JourneySaveButton
              experienceId={card.experience_id}
              sourceContext="EXPLORE"
              recommendationId={card.recommendation_id ?? null}
              recommendationBucket={card.recommendation_type}
              compact
            />
          </div>
          {card.ticketing_url ? (
            <a
              href={card.ticketing_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-amber-500 px-3 py-2 text-xs font-extrabold text-white shadow-xs hover:bg-amber-600"
            >
              {card.ticketing_label || "Book Tickets"} ↗
            </a>
          ) : null}
          <QuickShareButtons title={card.title} slug={card.slug} locality={card.locality} />
          {status === "authenticated" ? (
            <button
              type="button"
              onClick={() => setShareOpen(true)}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-[var(--crayz-border)] py-1.5 text-xs font-semibold text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]"
            >
              <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
              Share Experience
            </button>
          ) : null}
          {card.recommendation_id ? (
            dismissedMsg ? (
              <p
                className="text-center text-[11px] font-medium text-[var(--crayz-ink-muted)]"
                data-testid="recommendation-dismissed-notice"
              >
                {dismissedMsg}
              </p>
            ) : (
              <div>
                <button
                  type="button"
                  onClick={() => setShowDismissMenu((prev) => !prev)}
                  className="inline-flex w-full items-center justify-center gap-1 rounded-lg py-1 text-[11px] font-semibold text-[var(--crayz-ink-muted)] hover:text-[var(--crayz-forest)]"
                  data-testid={`not-for-me-btn-${card.recommendation_type.toLowerCase()}`}
                >
                  <ThumbsDown className="h-3 w-3" aria-hidden="true" />
                  Not for me
                </button>
                {showDismissMenu ? (
                  <div
                    className="mt-1.5 flex flex-wrap gap-1 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-2"
                    data-testid={`dismiss-reasons-${card.recommendation_type.toLowerCase()}`}
                  >
                    {DISMISS_REASONS.map((r) => (
                      <button
                        key={r.code}
                        type="button"
                        disabled={dismissBusy}
                        onClick={() => void handleDismissReason(r.code)}
                        className="rounded-full border border-[var(--crayz-forest)]/20 bg-white px-2.5 py-1 text-[10px] font-semibold text-[var(--crayz-forest)] hover:bg-[var(--crayz-lime)]/30"
                      >
                        {r.label}
                      </button>
                    ))}
                  </div>
                ) : null}
              </div>
            )
          ) : null}
        </div>
      </div>
      <SharePreviewModal
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        shareType="EXPERIENCE_RECOMMENDATION"
        sourceId={card.experience_id}
        titleLabel={`Share ${card.title}`}
      />
      <PlanExperienceModal
        open={planOpen}
        onClose={() => setPlanOpen(false)}
        experienceId={card.experience_id}
        experienceTitle={card.title}
        categorySlug={card.primary_category?.slug ?? null}
        imageUrl={card.primary_media?.url ?? null}
        recommendationId={card.recommendation_id ?? null}
        recommendationBucket={card.recommendation_type}
        sourceContext="EXPLORE"
      />
    </Card>
  );
}

import { Suspense } from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  ArrowLeft,
  Clock,
  Compass,
  ExternalLink,
  MapPin,
  ShieldAlert,
  ShieldCheck,
  Train,
  Users,
} from "lucide-react";

import { ExternalProviderLink } from "@/components/experiences/external-provider-link";
import { ExperienceReviewsSection } from "@/components/experiences/experience-reviews-section";
import { ReportIssueForm } from "@/components/experiences/report-issue-form";
import { ExperienceExplorationTracker } from "@/components/gamification/exploration-tracker";
import { ExperienceLifecycleActions } from "@/components/journeys/experience-lifecycle-actions";
import { JourneySaveButton } from "@/components/journeys/journey-save-button";
import { ShareExperienceButton } from "@/components/sharing/share-experience-button";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ExperienceImage } from "@/components/ui/experience-image";
import { ApiClientError, fetchExperienceBySlug } from "@/lib/api-client";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";
import type { ExperienceDetail } from "@/lib/types";

export const dynamic = "force-dynamic";

interface PageProps {
  params: Promise<{ slug: string }>;
  searchParams?: Promise<{ rec?: string; req?: string }>;
}

async function loadExperience(slug: string): Promise<ExperienceDetail | null> {
  try {
    return await fetchExperienceBySlug(slug);
  } catch (err) {
    if (err instanceof ApiClientError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { slug } = await params;
  const experience = await loadExperience(slug);
  if (!experience) {
    return {
      title: "Experience Not Found",
      robots: { index: false, follow: false },
    };
  }
  return {
    title: experience.title,
    description: experience.short_description,
    alternates: { canonical: `/experiences/${encodeURIComponent(experience.slug)}` },
  };
}

export default async function ExperienceDetailPage({ params, searchParams }: PageProps) {
  const { slug } = await params;
  const sp = searchParams ? await searchParams : {};
  const recommendationId = typeof sp.rec === "string" && sp.rec ? sp.rec : null;
  const discoveryRequestId = typeof sp.req === "string" && sp.req ? sp.req : null;
  const experience = await loadExperience(slug);

  if (!experience) {
    notFound();
  }

  const mediaItems = experience.media_items ?? [];
  const primaryMedia =
    mediaItems.find((item) => item.is_primary) ?? mediaItems[0] ?? null;
  const secondaryMedia = mediaItems.filter((item) => item !== primaryMedia);
  const primaryCategorySlug =
    experience.categories.find((cat) => cat.is_primary)?.slug ??
    experience.categories[0]?.slug ??
    "nature";

  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
      <Link
        href="/explore"
        className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Explore
      </Link>

      <div className="mt-6 space-y-6">
        <div className="overflow-hidden rounded-2xl border border-[var(--crayz-forest)]/15 bg-white shadow-sm">
          <ExperienceImage
            src={primaryMedia?.url}
            alt={primaryMedia?.alt_text ?? `${experience.title} illustration`}
            categorySlug={primaryCategorySlug}
            mediaType={primaryMedia?.media_type}
            width={primaryMedia?.width}
            height={primaryMedia?.height}
            priority
            showKindBadge
          />
          {primaryMedia &&
          (primaryMedia.caption ||
            primaryMedia.attribution_text ||
            primaryMedia.creator_name ||
            primaryMedia.license_name) ? (
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--crayz-forest)]/10 bg-[var(--crayz-cream)]/60 px-4 py-2.5 text-xs text-[var(--crayz-ink-muted)]">
              <span>
                {primaryMedia.caption ?? primaryMedia.attribution_text ?? "Visual asset"}
                {primaryMedia.creator_name ? ` · ${primaryMedia.creator_name}` : ""}
              </span>
              <span className="font-medium">{primaryMedia.license_name ?? ""}</span>
            </div>
          ) : null}
        </div>

        {secondaryMedia.length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {secondaryMedia.map((item) => (
              <div
                key={item.url}
                className="overflow-hidden rounded-xl border border-[var(--crayz-forest)]/10 bg-white"
              >
                <ExperienceImage
                  src={item.url}
                  alt={item.alt_text}
                  categorySlug={primaryCategorySlug}
                  mediaType={item.media_type}
                  width={item.width}
                  height={item.height}
                  showKindBadge
                />
                {item.attribution_text || item.caption ? (
                  <p className="px-3 py-1.5 text-[11px] text-[var(--crayz-ink-muted)]">
                    {item.caption ?? item.attribution_text}
                  </p>
                ) : null}
              </div>
            ))}
          </div>
        ) : null}

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="lime">{experience.experience_type}</Badge>
          <Badge variant="forest">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Verified Catalogue Entry
          </Badge>
          {experience.categories.map((cat) => (
            <Badge key={cat.slug} variant="outline">
              {cat.name}
            </Badge>
          ))}
        </div>

        <h1 className="text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
          {experience.title}
        </h1>
        {experience.is_expired ? (
          <div className="rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-950" data-testid="historical-experience-banner">
            Historical Experience ({experience.temporal_status || "EXPIRED"})
            {experience.applicable_dates ? ` · Scheduled dates: ${experience.applicable_dates}` : ""}.
            Active booking and recommendation actions are disabled.
          </div>
        ) : experience.applicable_dates ? (
          <p className="text-sm font-bold text-[var(--crayz-forest)]">
            📅 Confirmed dates: {experience.applicable_dates}
          </p>
        ) : null}
        {experience.live_advisories && experience.live_advisories.length > 0 ? (
          <div className="space-y-1.5 rounded-2xl border border-amber-200 bg-amber-50/80 p-4 text-xs text-amber-950">
            <p className="font-extrabold uppercase tracking-wider">Live Advisories</p>
            {experience.live_advisories.map((adv, idx) => (
              <p key={idx}>
                • <strong>{adv.headline}</strong>
                {adv.details ? ` — ${adv.details}` : ""}
              </p>
            ))}
          </div>
        ) : null}
        <p className="text-lg leading-relaxed text-[var(--crayz-ink-muted)]">
          {experience.short_description}
        </p>

        <div className="grid gap-4 sm:grid-cols-3">
          <Card className="p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              Location
            </p>
            <p className="mt-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
              {experience.location_name}, {experience.city}
            </p>
          </Card>

          <Card className="p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              Duration &amp; Cost
            </p>
            <p className="mt-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
              {formatDurationMinutes(experience.estimated_duration_minutes)} ·{" "}
              {formatCurrencyRange(
                experience.estimated_cost_min_minor,
                experience.estimated_cost_max_minor,
                experience.currency,
              )}
            </p>
          </Card>

          <Card className="p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">
              <Users className="h-3.5 w-3.5" aria-hidden="true" />
              Companions
            </p>
            <p className="mt-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
              {experience.suitable_companions.length > 0
                ? experience.suitable_companions.join(", ")
                : "Flexible"}
            </p>
          </Card>
        </div>

        <Suspense fallback={null}>
          <ExperienceLifecycleActions
            experienceId={experience.id}
            experienceSlug={experience.slug}
            experienceTitle={experience.title}
            experienceType={experience.experience_type}
            categorySlug={experience.categories[0]?.slug ?? null}
            imageUrl={experience.media_items[0]?.url ?? null}
            providerName={experience.provider?.name ?? null}
            providerWebsite={experience.provider?.website ?? null}
            bookingLinks={experience.external_booking_links
              .map((l) => l.url)
              .filter((u): u is string => Boolean(u))}
            bookingInstructions={experience.booking_instructions}
          />
        </Suspense>

        <Card className="space-y-4 p-6 sm:p-8">
          <h2 className="text-xl font-bold text-[var(--crayz-forest)]">Overview</h2>
          <p className="whitespace-pre-line text-base leading-relaxed text-[var(--crayz-charcoal)]">
            {experience.detailed_description}
          </p>

          {experience.diy_instructions ? (
            <div className="rounded-2xl bg-[var(--crayz-cream)] p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                <Compass className="h-4 w-4" aria-hidden="true" />
                DIY Participation Guidance
              </h3>
              <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-[var(--crayz-charcoal)]">
                {experience.diy_instructions}
              </p>
            </div>
          ) : null}

          {experience.booking_instructions || experience.provider ? (
            <div className="rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-5">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                Hosted Organizer &amp; External Booking
              </h3>
              {experience.provider ? (
                <p className="mt-2 text-sm font-semibold text-[var(--crayz-forest)]">
                  Organizer: {experience.provider.name}
                  {experience.provider.public_contact
                    ? ` · ${experience.provider.public_contact}`
                    : ""}
                </p>
              ) : null}
              {experience.booking_instructions ? (
                <p className="mt-1 text-sm text-[var(--crayz-charcoal)]">
                  {experience.booking_instructions}
                </p>
              ) : null}
              <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                External booking links open the organizer&apos;s own site. CRAYZME does not reserve
                slots or process payments.
              </p>
              {experience.provider?.website && !experience.is_expired ? (
                <a
                  href={experience.provider.website}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={`${buttonClasses("outline", "sm")} mt-3 inline-flex`}
                >
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  Visit organizer website
                </a>
              ) : null}
            </div>
          ) : null}

          {(experience.how_to_reach ||
            experience.public_transport_guidance ||
            experience.parking_info ||
            (experience.latitude && experience.longitude)) ? (
            <div className="grid gap-4 rounded-2xl border border-[var(--crayz-border)] p-5 sm:grid-cols-2">
              <div>
                <h3 className="flex items-center gap-1.5 text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                  <Train className="h-4 w-4" aria-hidden="true" />
                  Getting There
                </h3>
                {experience.how_to_reach ? (
                  <p className="mt-2 text-sm text-[var(--crayz-charcoal)]">
                    {experience.how_to_reach}
                  </p>
                ) : null}
                {experience.public_transport_guidance ? (
                  <p className="mt-1.5 text-xs text-[var(--crayz-ink-muted)]">
                    Public transit: {experience.public_transport_guidance}
                  </p>
                ) : null}
                {experience.parking_info ? (
                  <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                    Parking: {experience.parking_info}
                  </p>
                ) : null}
              </div>
              <div className="flex flex-col justify-between">
                <div>
                  <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                    Timing &amp; Cost Details
                  </h3>
                  <p className="mt-2 text-xs text-[var(--crayz-charcoal)]">
                    Cost type: {experience.cost_type?.replaceAll("_", " ") ?? "Unknown"} (
                    {experience.cost_basis === "PER_GROUP" ? "per group" : "per person"})
                  </p>
                  {experience.best_time_to_visit ? (
                    <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                      Recommended time: {experience.best_time_to_visit}
                    </p>
                  ) : null}
                  {experience.schedule_summary ? (
                    <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                      Schedule: {experience.schedule_summary}
                    </p>
                  ) : null}
                </div>
                {experience.latitude && experience.longitude ? (
                  <ExternalProviderLink
                    href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                      `${experience.latitude},${experience.longitude}`,
                    )}`}
                    experienceId={experience.id}
                    recommendationId={recommendationId}
                    discoveryRequestId={discoveryRequestId}
                    referralSource="GOOGLE_MAPS_DIRECTIONS"
                    className={`${buttonClasses("outline", "sm")} mt-3 inline-flex self-start`}
                  >
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    Open external directions
                  </ExternalProviderLink>
                ) : null}
              </div>
            </div>
          ) : null}

          <div className="grid gap-4 rounded-2xl border border-[var(--crayz-border)] p-5 sm:grid-cols-2">
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
                Accessibility &amp; Age Suitability
              </h3>
              <p className="mt-1.5 text-sm text-[var(--crayz-charcoal)]">
                {experience.accessibility_confirmed
                  ? experience.accessibility_information || "Confirmed accessible."
                  : experience.accessibility_information ||
                    "Accessibility has not been independently confirmed."}
              </p>
              <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                Age suitability:{" "}
                {experience.age_suitability_confirmed
                  ? experience.age_min !== null && experience.age_min !== undefined
                    ? `Ages ${experience.age_min}+`
                    : "Confirmed for general ages"
                  : "Unconfirmed — check locally"}
              </p>
            </div>
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
                What to carry &amp; Verification
              </h3>
              {experience.what_to_carry && experience.what_to_carry.length > 0 ? (
                <p className="mt-1.5 text-sm text-[var(--crayz-charcoal)]">
                  Carry: {experience.what_to_carry.join(", ")}
                </p>
              ) : null}
              <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                Last verified:{" "}
                {new Date(experience.last_verified_at).toLocaleDateString("en-IN", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                })}{" "}
                · Risk level: {experience.risk_level ?? "LOW"}
              </p>
              {experience.sources && experience.sources.length > 0 ? (
                <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                  Source: {experience.sources[0]?.source_title}
                </p>
              ) : null}
            </div>
          </div>

          {experience.safety_information ? (
            <div className="rounded-2xl border border-amber-700/20 bg-amber-50/70 p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-amber-950">
                <ShieldAlert className="h-4 w-4" aria-hidden="true" />
                Safety &amp; Access Notes
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-amber-950">
                {experience.safety_information}
              </p>
              {experience.access_restrictions ? (
                <p className="mt-2 text-sm text-amber-900">{experience.access_restrictions}</p>
              ) : null}
            </div>
          ) : null}

          {experience.materials && experience.materials.length > 0 ? (
            <div className="space-y-3 rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/40 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                  Required Materials &amp; Household Alternatives
                </h3>
                {experience.grade_min !== null && experience.grade_min !== undefined ? (
                  <span className="rounded-full bg-white px-2.5 py-0.5 text-xs font-bold text-[var(--crayz-forest)]">
                    Grades {experience.grade_min}–{experience.grade_max ?? 12}
                  </span>
                ) : null}
              </div>
              <ul className="space-y-1.5 text-sm">
                {experience.materials.map((m) => (
                  <li key={m.material_id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-white px-3 py-2 text-xs">
                    <span>
                      <strong>{m.material_name}</strong>{" "}
                      <span className="text-[var(--crayz-ink-muted)]">({m.requirement_type})</span>
                    </span>
                    {m.household_alternative ? (
                      <span className="text-emerald-800">Household alt: {m.household_alternative}</span>
                    ) : null}
                  </li>
                ))}
              </ul>
              {experience.recommended_products && experience.recommended_products.length > 0 ? (
                <div className="space-y-2 pt-2">
                  <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
                    Optional Partner Kits &amp; Rentals
                  </p>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {experience.recommended_products.map((prod) => (
                      <div key={prod.product_id} className="rounded-xl border border-[var(--crayz-border)] bg-white p-3 text-xs">
                        <p className="font-bold text-[var(--crayz-forest)]">{prod.title}</p>
                        <p className="mt-0.5 text-[var(--crayz-ink-muted)]">
                          {prod.price_verified && prod.price_minor !== null
                            ? `₹${Math.round(prod.price_minor / 100)}`
                            : "Price unverified"}{" "}
                          ·{" "}
                          {prod.stock_status === "UNKNOWN"
                            ? "Stock unverified"
                            : prod.stock_status}
                        </p>
                        {prod.disclosure_label ? (
                          <p className="mt-1 text-[10px] font-semibold text-amber-800">
                            {prod.disclosure_label}
                          </p>
                        ) : null}
                        {(prod.purchase_url || prod.rental_url) ? (
                          <a
                            href={(prod.purchase_url || prod.rental_url) ?? "#"}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-1.5 inline-block font-bold text-[var(--crayz-forest)] underline"
                          >
                            {prod.is_rental ? "View Rental Option ↗" : "View Partner Link ↗"}
                          </a>
                        ) : null}
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          ) : null}

          {experience.mobility_options && experience.mobility_options.length > 0 ? (
            <div className="space-y-3 rounded-2xl border border-[var(--crayz-border)] bg-white p-5">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                CRAYZ Mobility &amp; Return Planning
              </h3>
              <div className="grid gap-2 sm:grid-cols-2">
                {experience.mobility_options.map((m, idx) => (
                  <div key={idx} className="rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/40 p-3 text-xs">
                    <p className="font-bold text-[var(--crayz-forest)]">
                      {m.provider_name} · {m.fare_label}
                    </p>
                    {m.last_mile_note ? <p className="mt-0.5 text-[var(--crayz-ink-muted)]">{m.last_mile_note}</p> : null}
                    {m.return_journey_note ? <p className="mt-0.5 text-[11px] text-[var(--crayz-charcoal)]">Return: {m.return_journey_note}</p> : null}
                    {m.booking_url ? (
                      <a href={m.booking_url} target="_blank" rel="noopener noreferrer" className="mt-1 inline-block font-bold text-[var(--crayz-forest)] underline">
                        Open Partner Booking ↗
                      </a>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          {experience.readiness_checklist && experience.readiness_checklist.items.length > 0 ? (
            <div className="space-y-2 rounded-2xl border border-[var(--crayz-border)] bg-white p-5 text-xs">
              <h3 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                Experience Cost &amp; Readiness Checklist
              </h3>
              {experience.cost_breakdown ? (
                <p className="font-semibold text-[var(--crayz-forest)]">
                  Estimated Total ({experience.cost_breakdown.group_size} person): ₹
                  {Math.round(experience.cost_breakdown.total_estimated_min_minor / 100)}–₹
                  {Math.round(experience.cost_breakdown.total_estimated_max_minor / 100)}
                  {" "}(Mandatory: ₹{Math.round(experience.cost_breakdown.mandatory_cost_minor / 100)} · Optional: ₹{Math.round(experience.cost_breakdown.optional_cost_minor / 100)})
                </p>
              ) : null}
              <ul className="list-disc space-y-1 pl-5 text-[var(--crayz-charcoal)]">
                {experience.readiness_checklist.items.map((it, idx) => (
                  <li key={idx}>{it}</li>
                ))}
              </ul>
              <p className="text-[11px] text-[var(--crayz-ink-muted)]">{experience.readiness_checklist.disclaimer}</p>
            </div>
          ) : null}
        </Card>

        <ExperienceReviewsSection
          experienceId={experience.id}
          experienceTitle={experience.title}
        />

        <ReportIssueForm slug={experience.slug} />

        <ExperienceExplorationTracker experienceId={experience.id} />

        <div className="flex flex-wrap items-center gap-3">
          <JourneySaveButton
            experienceId={experience.id}
            sourceContext="EXPERIENCE_DETAIL"
            recommendationId={recommendationId}
          />
          <ShareExperienceButton experienceId={experience.id} experienceTitle={experience.title} />
          <Link href="/explore" className={buttonClasses("primary", "md")}>
            Back to Explore
          </Link>
          <Link href="/journey" className={buttonClasses("outline", "md")}>
            Open My Journey
          </Link>
        </div>
      </div>
    </div>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, Clock, Compass, MapPin, ShieldAlert, ShieldCheck, Users } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiClientError, fetchExperienceBySlug } from "@/lib/api-client";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";
import type { ExperienceDetail } from "@/lib/types";

export const dynamic = "force-dynamic";

interface PageProps {
  params: Promise<{ slug: string }>;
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

export default async function ExperienceDetailPage({ params }: PageProps) {
  const { slug } = await params;
  const experience = await loadExperience(slug);

  if (!experience) {
    notFound();
  }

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

        <Card className="space-y-4 p-6 sm:p-8">
          <h2 className="text-xl font-bold text-[var(--crayz-forest)]">Overview</h2>
          <p className="whitespace-pre-line text-base leading-relaxed text-[var(--crayz-charcoal)]">
            {experience.detailed_description}
          </p>

          {experience.diy_instructions ? (
            <div className="rounded-2xl bg-[var(--crayz-cream)] p-5">
              <h3 className="flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                <Compass className="h-4 w-4" aria-hidden="true" />
                DIY Execution Guidance
              </h3>
              <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-[var(--crayz-charcoal)]">
                {experience.diy_instructions}
              </p>
            </div>
          ) : null}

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
        </Card>

        <div className="flex flex-wrap gap-3">
          <Link
            href={`/signup?returnTo=${encodeURIComponent(`/experiences/${experience.slug}`)}&intent=save`}
            className={buttonClasses("primary", "md")}
          >
            Save experience (Join CRAYZME)
          </Link>
          <Link href="/explore" className={buttonClasses("outline", "md")}>
            Browse more experiences
          </Link>
        </div>
      </div>
    </div>
  );
}

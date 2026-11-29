"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, Compass, RefreshCw, SlidersHorizontal, Sparkles } from "lucide-react";

import { RecommendationCard } from "@/components/discovery/recommendation-card";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError, fetchCategories } from "@/lib/api-client";
import {
  fetchDiscoveryRecommendations,
  loadDiscoveryDraft,
  recordDiscoveryEvent,
} from "@/lib/discovery/client";
import type {
  DiscoveryRecommendationResponse,
  StructuredDiscoveryIntent,
} from "@/lib/discovery/types";
import { loadGuestOnboardingDraft } from "@/lib/onboarding/client";
import type { CategoryPublic } from "@/lib/types";

const LOCALITIES = [
  "",
  "Cubbon Park",
  "Indiranagar",
  "Koramangala",
  "Jayanagar",
  "Basavanagudi",
  "Malleswaram",
  "Sadashivanagar",
  "Whitefield",
  "HSR Layout",
  "Yelahanka",
  "Jakkur",
];

const COMPANIONS = [
  { value: "", label: "Any" },
  { value: "SOLO", label: "Solo" },
  { value: "PARTNER", label: "Partner" },
  { value: "FAMILY", label: "Family" },
  { value: "FRIENDS", label: "Friends" },
];

export default function DiscoverPage() {
  const { status, user, getFreshIdToken } = useAuth();
  const [categories, setCategories] = useState<CategoryPublic[]>([]);

  // Structured intent controls
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [startingLocality, setStartingLocality] = useState<string>("");
  const [availableMinutes, setAvailableMinutes] = useState<string>("");
  const [budgetMaxInr, setBudgetMaxInr] = useState<string>("");
  const [companionMode, setCompanionMode] = useState<string>("");
  const [experienceFormat, setExperienceFormat] = useState<"DIY" | "HOSTED" | "BOTH">("BOTH");
  const [preferredDate, setPreferredDate] = useState<string>("");
  const [accessibilityRequired, setAccessibilityRequired] = useState<boolean>(false);

  const [response, setResponse] = useState<DiscoveryRecommendationResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [initialized, setInitialized] = useState<boolean>(false);

  useEffect(() => {
    void fetchCategories()
      .then((res) => setCategories(res.items))
      .catch(() => setCategories([]));
  }, []);

  const runDiscovery = useCallback(
    async (overrideIntent?: Partial<StructuredDiscoveryIntent>) => {
      setLoading(true);
      setErrorMsg(null);
      try {
        const token = status === "authenticated" ? await getFreshIdToken() : null;
        const guestDraft = status !== "authenticated" ? loadGuestOnboardingDraft() : null;

        const parsedMinutes = availableMinutes ? Number(availableMinutes) : null;
        const parsedBudgetMinor =
          budgetMaxInr.trim() !== "" ? Math.max(0, Math.round(Number(budgetMaxInr) * 100)) : null;

        const intent: StructuredDiscoveryIntent = {
          starting_city: "Bengaluru",
          starting_locality: startingLocality || null,
          requested_categories: selectedCategories,
          interests: selectedCategories,
          available_minutes:
            parsedMinutes && Number.isFinite(parsedMinutes) ? parsedMinutes : null,
          budget_max_minor:
            parsedBudgetMinor !== null && Number.isFinite(parsedBudgetMinor)
              ? parsedBudgetMinor
              : null,
          companion_mode: companionMode || null,
          experience_format: experienceFormat,
          preferred_date: preferredDate || null,
          accessibility_required: accessibilityRequired,
          ...overrideIntent,
        };

        const data = await fetchDiscoveryRecommendations(
          {
            intent,
            session_preferences: guestDraft
              ? {
                  preferred_categories: guestDraft.preferences.preferred_categories,
                  preferred_companion_modes: guestDraft.preferences.preferred_companion_modes,
                  preferred_transport_modes: guestDraft.preferences.preferred_transport,
                  preferred_duration_minutes: guestDraft.preferences.preferred_duration_minutes,
                  budget_max_minor: guestDraft.preferences.budget_max_minor,
                  exploration_preference: guestDraft.preferences.exploration_preference,
                  experience_format: guestDraft.preferences.preferred_experience_format,
                }
              : null,
          },
          token,
        );
        setResponse(data);
      } catch (err) {
        setErrorMsg(
          err instanceof ApiClientError ? err.message : "Could not generate recommendations.",
        );
      } finally {
        setLoading(false);
      }
    },
    [
      accessibilityRequired,
      availableMinutes,
      budgetMaxInr,
      companionMode,
      experienceFormat,
      getFreshIdToken,
      preferredDate,
      selectedCategories,
      startingLocality,
      status,
    ],
  );

  // Hydrate initial controls from Ask CRAYZ draft and fire initial deterministic fetch
  useEffect(() => {
    if (initialized || status === "loading") return;
    const draft = loadDiscoveryDraft();
    const initialCats: string[] = [];
    if (draft?.quick_replies?.length) {
      const chipMap: Record<string, string> = {
        NATURE_ESCAPE: "nature",
        HERITAGE_WALK: "heritage",
        CREATIVE_WORKSHOP: "creative-experiences",
        FOOD_TRAIL: "food",
        FREE_OUTING: "",
      };
      for (const chip of draft.quick_replies) {
        const mapped = chipMap[chip];
        if (mapped) initialCats.push(mapped);
      }
    }
    if (initialCats.length) setSelectedCategories(initialCats);
    if (draft?.available_minutes) setAvailableMinutes(String(draft.available_minutes));
    if (draft?.budget_max_minor !== null && draft?.budget_max_minor !== undefined) {
      setBudgetMaxInr(String(Math.round(draft.budget_max_minor / 100)));
    }
    if (draft?.companion_mode) setCompanionMode(draft.companion_mode);

    setInitialized(true);
    void runDiscovery({
      requested_categories: initialCats,
      interests: initialCats,
      available_minutes: draft?.available_minutes ?? null,
      budget_max_minor: draft?.budget_max_minor ?? null,
      companion_mode: draft?.companion_mode ?? null,
    });
  }, [initialized, runDiscovery, status]);

  const toggleCategory = (slug: string) => {
    setSelectedCategories((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug],
    );
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge variant="lime">Deterministic 3-Choice Discovery · Zero LLM</Badge>
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
            Your 3 CRAYZ picks in Bengaluru
          </h1>
          <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
            Safe Bet, Adjacent, and Wildcard — strictly filtered by your real-world constraints.
          </p>
        </div>

        {status === "authenticated" && user ? (
          <div className="rounded-xl border border-[var(--crayz-border)] bg-white px-4 py-2.5 text-xs">
            <span className="font-bold text-[var(--crayz-forest)]">
              {user.crayz_personality_type
                ? user.crayz_personality_type.replaceAll("_", " ")
                : "Signed in"}
            </span>
            <span className="text-[var(--crayz-ink-muted)]"> · {user.home_city}</span>
          </div>
        ) : null}
      </div>

      {/* Constraint Controls */}
      <Card className="mt-6 p-5">
        <div className="flex items-center gap-2 text-sm font-bold text-[var(--crayz-forest)]">
          <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
          Set your outing constraints
        </div>

        <div className="mt-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Categories (leave empty for open discovery)
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {categories.map((cat) => {
              const active = selectedCategories.includes(cat.slug);
              return (
                <button
                  key={cat.slug}
                  type="button"
                  onClick={() => toggleCategory(cat.slug)}
                  aria-pressed={active}
                  className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? "bg-[var(--crayz-forest)] text-white"
                      : "border border-[var(--crayz-border)] bg-[var(--crayz-cream)] text-[var(--crayz-forest)] hover:bg-[var(--crayz-lime)]/35"
                  }`}
                >
                  {cat.name}
                </button>
              );
            })}
          </div>
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          <div>
            <label htmlFor="disc-locality" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Starting locality
            </label>
            <select
              id="disc-locality"
              value={startingLocality}
              onChange={(e) => setStartingLocality(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            >
              {LOCALITIES.map((loc) => (
                <option key={loc || "ANY"} value={loc}>
                  {loc || "Any Bengaluru area"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="disc-time" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Available time (min)
            </label>
            <input
              id="disc-time"
              type="number"
              min={15}
              max={1440}
              placeholder="e.g. 120"
              value={availableMinutes}
              onChange={(e) => setAvailableMinutes(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            />
          </div>

          <div>
            <label htmlFor="disc-budget" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Max budget (₹)
            </label>
            <input
              id="disc-budget"
              type="number"
              min={0}
              max={50000}
              placeholder="0 for Free"
              value={budgetMaxInr}
              onChange={(e) => setBudgetMaxInr(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            />
          </div>

          <div>
            <label htmlFor="disc-companion" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Companions
            </label>
            <select
              id="disc-companion"
              value={companionMode}
              onChange={(e) => setCompanionMode(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            >
              {COMPANIONS.map((c) => (
                <option key={c.value || "ANY"} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="disc-format" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Format
            </label>
            <select
              id="disc-format"
              value={experienceFormat}
              onChange={(e) => setExperienceFormat(e.target.value as "DIY" | "HOSTED" | "BOTH")}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            >
              <option value="BOTH">DIY &amp; Hosted</option>
              <option value="DIY">DIY only</option>
              <option value="HOSTED">Hosted only</option>
            </select>
          </div>

          <div>
            <label htmlFor="disc-date" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Preferred date
            </label>
            <input
              id="disc-date"
              type="date"
              value={preferredDate}
              onChange={(e) => setPreferredDate(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <label className="inline-flex items-center gap-2 text-xs font-medium text-[var(--crayz-forest)]">
            <input
              type="checkbox"
              checked={accessibilityRequired}
              onChange={(e) => setAccessibilityRequired(e.target.checked)}
              className="h-4 w-4 rounded border-[var(--crayz-border)]"
            />
            Require independently confirmed accessibility
          </label>

          <Button type="button" onClick={() => void runDiscovery()} disabled={loading}>
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            {loading ? "Finding matches..." : "Update 3 picks"}
          </Button>
        </div>
      </Card>

      {/* Results Area */}
      <div className="mt-8">
        {loading ? (
          <div className="grid gap-6 md:grid-cols-3">
            {[1, 2, 3].map((idx) => (
              <Skeleton key={idx} className="h-96 w-full rounded-2xl" />
            ))}
          </div>
        ) : errorMsg ? (
          <Card className="p-6 text-center">
            <AlertTriangle className="mx-auto h-8 w-8 text-amber-600" aria-hidden="true" />
            <p className="mt-2 font-semibold text-[var(--crayz-forest)]">{errorMsg}</p>
            <Button className="mt-4" variant="secondary" onClick={() => void runDiscovery()}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Retry discovery
            </Button>
          </Card>
        ) : response ? (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold text-[var(--crayz-forest)]">
                {response.status_message}
              </p>
              <span className="text-xs text-[var(--crayz-ink-muted)]">
                Strategy {response.strategy_version} · {response.recommendation_count}/3 slots
              </span>
            </div>

            {response.recommendations.length > 0 ? (
              <div className="grid gap-6 md:grid-cols-3">
                {response.recommendations.map((card) => (
                  <RecommendationCard
                    key={card.experience_id}
                    card={card}
                    onOpenDetail={(opened) => {
                      void recordDiscoveryEvent({
                        event_type: "EXPERIENCE_DETAIL_OPENED",
                        discovery_request_id: response.discovery_request_id,
                        experience_id: opened.experience_id,
                        metadata: { bucket: opened.recommendation_type },
                      });
                    }}
                  />
                ))}
              </div>
            ) : (
              <Card className="p-8 text-center">
                <Compass className="mx-auto h-10 w-10 text-[var(--crayz-forest)]" aria-hidden="true" />
                <h2 className="mt-3 text-lg font-extrabold text-[var(--crayz-forest)]">
                  No verified experiences matched every constraint
                </h2>
                <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
                  We never relax your constraints silently or show unverified listings. Try
                  adjusting one of the options below.
                </p>
              </Card>
            )}

            {response.suggested_clarifications.length > 0 ? (
              <Card className="border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-5">
                <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                  User-controlled ways to broaden results
                </p>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[var(--crayz-ink-muted)]">
                  {response.suggested_clarifications.map((tip) => (
                    <li key={tip}>{tip}</li>
                  ))}
                </ul>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setSelectedCategories([]);
                      void runDiscovery({ requested_categories: [], interests: [] });
                    }}
                  >
                    Clear category filter
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setBudgetMaxInr("");
                      setAvailableMinutes("");
                      void runDiscovery({ budget_max_minor: null, available_minutes: null });
                    }}
                  >
                    Clear time &amp; budget limits
                  </Button>
                </div>
              </Card>
            ) : null}
          </div>
        ) : null}
      </div>

      <div className="mt-10 flex flex-wrap gap-3">
        <Link href="/explore" className={buttonClasses("secondary", "md")}>
          <Compass className="h-4 w-4" aria-hidden="true" />
          Browse full Explore catalogue
        </Link>
        <Link href="/onboarding" className={buttonClasses("outline", "md")}>
          Update CRAYZ quiz
        </Link>
      </div>
    </div>
  );
}

"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { AlertTriangle, Compass, RefreshCw, SlidersHorizontal, Sparkles } from "lucide-react";

import { AskCrayzPanel } from "@/components/discovery/ask-crayz-panel";
import { RecommendationCard } from "@/components/discovery/recommendation-card";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError, fetchCategories } from "@/lib/api-client";
import {
  DISCOVERY_SYNC_EVENT,
  fetchDiscoveryRecommendations,
  getOrCreateDiscoverySessionKey,
  loadDiscoveryDraft,
  recordDiscoveryEvent,
} from "@/lib/discovery/client";
import { useDiscoveryStore } from "@/lib/discovery/store";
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
  const [showRefinePanel, setShowRefinePanel] = useState(false);

  // Optional advanced constraint controls (hidden by default behind "Refine preferences")
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [startingLocality, setStartingLocality] = useState<string>("");
  const [availableMinutes, setAvailableMinutes] = useState<string>("");
  const [budgetMaxInr, setBudgetMaxInr] = useState<string>("");
  const [companionMode, setCompanionMode] = useState<string>("");
  const [experienceFormat, setExperienceFormat] = useState<"DIY" | "HOSTED" | "BOTH">("BOTH");
  const [preferredDate, setPreferredDate] = useState<string>("");
  const [accessibilityRequired, setAccessibilityRequired] = useState<boolean>(false);

  const store = useDiscoveryStore();
  const [localResponse, setLocalResponse] = useState<DiscoveryRecommendationResponse | null>(null);
  const [localLoading, setLocalLoading] = useState<boolean>(true);
  const [localErrorMsg, setLocalErrorMsg] = useState<string | null>(null);
  const [initialized, setInitialized] = useState<boolean>(false);
  const requestSeqRef = useRef(0);

  const response = store ? store.discoveryResponse : localResponse;
  const loading = store ? store.loading : localLoading;
  const errorMsg = store ? store.error : localErrorMsg;

  useEffect(() => {
    void fetchCategories()
      .then((res) => setCategories(res.items))
      .catch(() => setCategories([]));
  }, []);

  // Keep effective preference controls synchronized with the authoritative discovery response
  useEffect(() => {
    if (!response) return;
    const norm = response.normalized_intent;
    setSelectedCategories(norm.requested_categories ?? []);
    setAvailableMinutes(norm.available_minutes ? String(norm.available_minutes) : "");
    setBudgetMaxInr(
      norm.budget_max_minor !== null && norm.budget_max_minor !== undefined
        ? String(Math.round(norm.budget_max_minor / 100))
        : "",
    );
    setCompanionMode(norm.companion_mode ?? "");
  }, [response]);

  // Synchronize recommendations when Ask CRAYZ updates discovery state outside DiscoveryProvider
  useEffect(() => {
    const handler = (ev: Event) => {
      const detail = (
        ev as CustomEvent<{ discoveryResponse?: DiscoveryRecommendationResponse | null }>
      ).detail;
      if (detail?.discoveryResponse && !store) {
        requestSeqRef.current += 1;
        setLocalResponse(detail.discoveryResponse);
        setLocalLoading(false);
        setLocalErrorMsg(null);
      }
    };
    window.addEventListener(DISCOVERY_SYNC_EVENT, handler);
    return () => window.removeEventListener(DISCOVERY_SYNC_EVENT, handler);
  }, [store]);

  const runDiscovery = useCallback(
    async (overrideIntent?: Partial<StructuredDiscoveryIntent>) => {
      const seq = store ? store.beginRequest() : ++requestSeqRef.current;
      if (!store) {
        setLocalLoading(true);
        setLocalErrorMsg(null);
      }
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
          experience_format: experienceFormat === "BOTH" ? null : experienceFormat,
          preferred_date: preferredDate || null,
          accessibility_required: accessibilityRequired,
          ...overrideIntent,
        };

        const data = await fetchDiscoveryRecommendations(
          {
            intent,
            session_key: getOrCreateDiscoverySessionKey(),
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
        if (store) {
          store.applyDiscoveryResponse(seq, data);
        } else if (seq === requestSeqRef.current) {
          setLocalResponse(data);
        }
      } catch (err) {
        const msg =
          err instanceof ApiClientError ? err.message : "Could not generate recommendations.";
        if (store) {
          store.failRequest(seq, msg);
        } else if (seq === requestSeqRef.current) {
          setLocalErrorMsg(msg);
        }
      } finally {
        if (!store && seq === requestSeqRef.current) {
          setLocalLoading(false);
        }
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
      store,
    ],
  );

  // Automatic initial onboarding-driven recommendations on load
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

  const effectiveInterests =
    response?.normalized_intent.requested_categories?.length
      ? response.normalized_intent.requested_categories
      : response?.normalized_intent.interests ?? [];

  const displayedIds = response?.recommendations.map((r) => r.experience_id) ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-10 sm:px-6 lg:px-8">
      {/* Section A: Personalized Greeting */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          {status === "authenticated" && user?.display_name ? (
            <Badge variant="lime">Welcome back, {user.display_name}</Badge>
          ) : (
            <Badge variant="lime">Personalized for Bengaluru</Badge>
          )}
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
            What&apos;s your CRAYZ today?
          </h1>
          <p className="mt-1 text-base text-[var(--crayz-ink-muted)]">
            Your next experience starts here.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => setShowRefinePanel((v) => !v)}
          aria-expanded={showRefinePanel}
        >
          <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
          {showRefinePanel ? "Hide preferences" : "Refine preferences"}
        </Button>
      </div>

      {/* Section C: Why these experiences? + Compact Preference Chips */}
      {response ? (
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[var(--crayz-border)] bg-white px-4 py-3 text-xs">
          <span className="font-semibold text-[var(--crayz-forest)]">
            {response.normalized_intent.understood_activity_label
              ? `Showing results for: ${response.normalized_intent.understood_activity_label}.`
              : effectiveInterests.length > 0
                ? `Based on your interest in ${effectiveInterests
                    .slice(0, 3)
                    .map((s) => s.replaceAll("-", " "))
                    .join(", ")}.`
                : "Picked from verified Bengaluru experiences."}
          </span>
          {response.normalized_intent.budget_max_minor !== null ? (
            <Badge variant="outline">
              {response.normalized_intent.budget_max_minor === 0
                ? "Free only"
                : `Max ₹${Math.round(response.normalized_intent.budget_max_minor / 100)}`}
            </Badge>
          ) : null}
          {response.normalized_intent.available_minutes ? (
            <Badge variant="outline">{response.normalized_intent.available_minutes} min</Badge>
          ) : null}
          {response.normalized_intent.companion_mode ? (
            <Badge variant="outline">{response.normalized_intent.companion_mode}</Badge>
          ) : null}
        </div>
      ) : null}

      {/* Optional Hidden-by-Default Detailed Constraints Panel */}
      {showRefinePanel ? (
        <Card className="p-5">
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Optional filter adjustments
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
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

          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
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
                placeholder="Flexible"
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
                placeholder="Flexible"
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
            <Button type="button" size="sm" onClick={() => void runDiscovery()} disabled={loading}>
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Apply filters
            </Button>
          </div>
        </Card>
      ) : null}

      {/* Section B: Personalized Recommendations (max 3) */}
      <div>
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
              Try again
            </Button>
          </Card>
        ) : response ? (
          <div className="space-y-6">
            {response.recommendations.length > 0 &&
            (response.match_summary_type === "CLOSEST" ||
              response.match_summary_type === "ALTERNATIVE" ||
              response.match_summary_type === "MIXED") ? (
              <div
                className="rounded-2xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] px-4 py-3 text-sm font-semibold text-[var(--crayz-forest)]"
                data-testid="closest-match-banner"
              >
                These are the closest experiences to what you&apos;re looking for.
              </div>
            ) : null}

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
                  {response.status_message}
                </h2>
                {response.suggested_constraint_changes &&
                response.suggested_constraint_changes.length > 0 ? (
                  <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
                    {response.suggested_constraint_changes[0]}
                  </p>
                ) : response.suggested_clarifications.length > 0 ? (
                  <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
                    {response.suggested_clarifications[0]}
                  </p>
                ) : null}
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {response.conflict_detected === "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY" ? (
                    <Button
                      size="sm"
                      onClick={() => {
                        setCompanionMode("FRIENDS");
                        void runDiscovery({
                          companion_mode: "FRIENDS",
                          requested_activities: response.normalized_intent.requested_activities,
                          understood_activity_label:
                            response.normalized_intent.understood_activity_label,
                        });
                      }}
                    >
                      Switch to Friends
                    </Button>
                  ) : null}
                  <Button
                    size="sm"
                    variant={
                      response.conflict_detected === "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY"
                        ? "outline"
                        : "primary"
                    }
                    onClick={() => {
                      setSelectedCategories([]);
                      void runDiscovery({ requested_categories: [], requested_activities: [] });
                    }}
                  >
                    Explore closest options
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setBudgetMaxInr("");
                      void runDiscovery({ budget_max_minor: null });
                    }}
                  >
                    Allow flexible budget
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setAvailableMinutes("");
                      void runDiscovery({ available_minutes: null });
                    }}
                  >
                    Allow more time
                  </Button>
                </div>
              </Card>
            )}
          </div>
        ) : null}
      </div>

      {/* Section D: Conversational Refinement */}
      <Card className="p-6">
        <AskCrayzPanel displayedExperienceIds={displayedIds} />
      </Card>

      {/* Section E: Journey Awareness */}
      <Card className="flex flex-wrap items-center justify-between gap-4 border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-5">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
            Your CRAYZ Journey
          </p>
          <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
            Pick an experience above to inspect its full plan, or review your saved preferences.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/journey" className={buttonClasses("outline", "sm")}>
            My Journey
          </Link>
          <Link href="/onboarding" className={buttonClasses("outline", "sm")}>
            Update quiz
          </Link>
        </div>
      </Card>
    </div>
  );
}

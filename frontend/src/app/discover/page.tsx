"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Compass,
  MessageSquareText,
  RefreshCw,
  Send,
  SlidersHorizontal,
  Sparkles,
  X,
} from "lucide-react";

import { AskCrayzPanel } from "@/components/discovery/ask-crayz-panel";
import { RecommendationCard } from "@/components/discovery/recommendation-card";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError, fetchCategories } from "@/lib/api-client";
import {
  askCrayzTurn,
  broadcastDiscoveryUpdate,
  DISCOVERY_SYNC_EVENT,
  fetchDiscoveryRecommendations,
  getOrCreateDiscoverySessionKey,
  loadDiscoveryDraft,
  markRecommendationsDisplayed,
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
  const [mobileChatOpen, setMobileChatOpen] = useState(false);
  const [mobileQuery, setMobileQuery] = useState("");
  const [mobileBusy, setMobileBusy] = useState(false);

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
  const resultsTopRef = useRef<HTMLDivElement | null>(null);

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

  const displayedReqIdsRef = useRef<Set<string>>(new Set());
  useEffect(() => {
    if (!response?.discovery_request_id) return;
    if (displayedReqIdsRef.current.has(response.discovery_request_id)) return;
    const recIds = response.recommendations
      .map((r) => r.recommendation_id)
      .filter((id): id is string => typeof id === "string" && id.length > 0);
    if (recIds.length === 0) return;
    displayedReqIdsRef.current.add(response.discovery_request_id);
    const tokenPromise =
      status === "authenticated" ? getFreshIdToken() : Promise.resolve(null);
    void tokenPromise.then((tok) =>
      markRecommendationsDisplayed(response.discovery_request_id, recIds, tok),
    );
  }, [response, status, getFreshIdToken]);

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
        const recIds = data.recommendations
          .map((r) => r.recommendation_id)
          .filter((id): id is string => typeof id === "string" && id.length > 0);
        if (recIds.length > 0) {
          void markRecommendationsDisplayed(data.discovery_request_id, recIds, token);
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

  const handleMobileSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const cleanText = mobileQuery.trim();
    if (!cleanText || mobileBusy) return;
    setMobileBusy(true);
    const reqVersion = store?.beginRequest(cleanText) ?? ++requestSeqRef.current;
    if (!store) {
      setLocalLoading(true);
      setLocalErrorMsg(null);
    }
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const guestDraft = status !== "authenticated" ? loadGuestOnboardingDraft() : null;
      const res = await askCrayzTurn(
        {
          message: cleanText,
          conversation_id: store?.conversationId ?? undefined,
          quick_replies: [],
          current_page: "/explore",
          displayed_experience_ids: displayedIds,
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
      if (res.discovery_response) {
        if (store) {
          store.applyDiscoveryResponse(reqVersion, res.discovery_response, {
            conversationId: res.conversation.conversation_id,
            temporaryOverrides: res.conversation.temporary_overrides,
            label: cleanText,
          });
        } else if (reqVersion === requestSeqRef.current) {
          setLocalResponse(res.discovery_response);
        }
        broadcastDiscoveryUpdate({
          discoveryResponse: res.discovery_response,
          temporaryOverrides: res.conversation.temporary_overrides,
        });
      }
      setMobileQuery("");
      setMobileChatOpen(false);
      resultsTopRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch {
      const msg = "Could not update recommendations right now. Please try again.";
      if (store) {
        store.failRequest(reqVersion, msg);
      } else if (reqVersion === requestSeqRef.current) {
        setLocalErrorMsg(msg);
      }
    } finally {
      setMobileBusy(false);
      if (!store && reqVersion === requestSeqRef.current) {
        setLocalLoading(false);
      }
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 pt-6 pb-36 sm:px-6 lg:px-8 lg:py-8">
      <div className="lg:grid lg:grid-cols-12 lg:items-start lg:gap-6">
        {/* Desktop Left Column (~35%): Persistent Conversation Workspace */}
        <aside
          aria-label="Ask CRAYZ conversation workspace"
          className="hidden lg:sticky lg:top-20 lg:col-span-4 lg:flex lg:h-[calc(100vh-6.5rem)]"
        >
          <div className="flex h-full w-full flex-col rounded-3xl border border-[var(--crayz-border)] bg-white p-4 shadow-xs">
            <AskCrayzPanel layout="workspace" displayedExperienceIds={displayedIds} />
          </div>
        </aside>

        {/* Right Column (~65% on Desktop, Full Width on Mobile): Recommendations & Context */}
        <div ref={resultsTopRef} className="space-y-5 lg:col-span-8">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              {status === "authenticated" && user?.display_name ? (
                <Badge variant="lime">Welcome back, {user.display_name}</Badge>
              ) : (
                <Badge variant="lime">Personalized for Bengaluru</Badge>
              )}
              <h1 className="mt-1.5 text-2xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-3xl">
                What&apos;s your CRAYZ today?
              </h1>
              <p className="mt-0.5 text-sm text-[var(--crayz-ink-muted)]">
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

          {/* Current Discovery Intention & Compact Preference Chips */}
          {response ? (
            <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-[var(--crayz-border)] bg-white px-4 py-2.5 text-xs">
              <span className="font-semibold text-[var(--crayz-forest)]">
                {response.normalized_intent.understood_activity_label
                  ? response.recommendation_count === 0
                    ? `No verified matches for: ${response.normalized_intent.understood_activity_label}.`
                    : `Showing results for: ${response.normalized_intent.understood_activity_label}.`
                  : response.normalized_intent.requested_categories.length > 0
                    ? `Showing ${response.normalized_intent.requested_categories
                        .slice(0, 3)
                        .map((s) => s.replaceAll("-", " "))
                        .join(", ")} options.`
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

              <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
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

          {/* Recommendations Area (max 3) */}
          <div>
            {errorMsg ? (
              <Card className="mb-4 border-amber-300 bg-amber-50/70 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-sm font-semibold text-amber-950">
                    <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{errorMsg}</span>
                  </div>
                  <Button size="sm" variant="secondary" onClick={() => void runDiscovery()}>
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                    Try again
                  </Button>
                </div>
              </Card>
            ) : null}

            {loading ? (
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {[1, 2, 3].map((idx) => (
                  <Skeleton key={idx} className="h-88 w-full rounded-2xl" />
                ))}
              </div>
            ) : response ? (
              <div className="space-y-4">
                {response.replacement_notices && response.replacement_notices.length > 0 ? (
                  <div className="rounded-2xl border border-amber-300 bg-amber-50 px-4 py-2.5 text-xs font-semibold text-amber-950">
                    {response.replacement_notices.join(" · ")}
                  </div>
                ) : null}

                {response.weather_context || response.batch_urgency_note ? (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-[var(--crayz-border)] bg-white px-4 py-2.5 text-xs">
                    {response.weather_context ? (
                      <span className="font-semibold text-[var(--crayz-forest)]">
                        {response.weather_context.is_rainy ? "🌧️ " : "☀️ "}
                        {response.weather_context.weather_summary}
                      </span>
                    ) : null}
                    {response.batch_urgency_note ? (
                      <span className="rounded-full bg-[var(--crayz-cream)] px-3 py-1 font-semibold text-[var(--crayz-forest)]">
                        {response.batch_urgency_note}
                      </span>
                    ) : null}
                  </div>
                ) : null}

                {response.combo_bundle ? (
                  <div className="rounded-2xl border-2 border-[var(--crayz-forest)]/30 bg-[var(--crayz-cream)] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="text-[11px] font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
                          Combined Outing Plan · {response.combo_bundle.stop_count} Stops in {response.combo_bundle.locality}
                        </p>
                        <h3 className="text-base font-extrabold text-[var(--crayz-ink)]">
                          {response.combo_bundle.title}
                        </h3>
                      </div>
                      <span className="rounded-full bg-[var(--crayz-forest)] px-3 py-1 text-xs font-bold text-white">
                        ~{Math.round(response.combo_bundle.total_duration_minutes / 60)}h · Est. ₹
                        {Math.round(response.combo_bundle.total_cost_min_minor / 100)}
                      </span>
                    </div>
                    <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                      {response.combo_bundle.stops.map((stop) => (
                        <Link
                          key={stop.experience_id}
                          href={`/experiences/${encodeURIComponent(stop.slug)}`}
                          className="rounded-xl border border-[var(--crayz-border)] bg-white p-3 text-xs hover:border-[var(--crayz-forest)]"
                        >
                          <p className="font-bold text-[var(--crayz-forest)]">
                            Stop {stop.stop_order}: {stop.title}
                          </p>
                          <p className="mt-0.5 text-[var(--crayz-ink-muted)]">
                            {stop.locality || "Bengaluru"} · {stop.intent_segment}
                          </p>
                        </Link>
                      ))}
                    </div>
                  </div>
                ) : null}

                {response.recommendations.length > 0 &&
                (response.match_summary_type === "CLOSEST" ||
                  response.match_summary_type === "ALTERNATIVE" ||
                  response.match_summary_type === "MIXED") ? (
                  <div
                    className="rounded-2xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] px-4 py-2.5 text-sm font-semibold text-[var(--crayz-forest)]"
                    data-testid="closest-match-banner"
                  >
                    These are the closest experiences to what you&apos;re looking for.
                  </div>
                ) : null}

                {response.recommendations.length > 0 ? (
                  <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                    {response.recommendations.map((card) => (
                      <RecommendationCard
                        key={card.experience_id}
                        card={card}
                        discoveryRequestId={response.discovery_request_id}
                        onOpenDetail={(opened) => {
                          const tokenPromise =
                            status === "authenticated" ? getFreshIdToken() : Promise.resolve(null);
                          void tokenPromise.then((tok) => {
                            void recordDiscoveryEvent(
                              {
                                event_type: "EXPERIENCE_DETAIL_OPENED",
                                discovery_request_id: response.discovery_request_id,
                                recommendation_id: opened.recommendation_id ?? undefined,
                                experience_id: opened.experience_id,
                                dedup_key: `detail:${response.discovery_request_id}:${opened.experience_id}`,
                                metadata: { bucket: opened.recommendation_type },
                              },
                              tok,
                            );
                            if (opened.recommendation_id) {
                              void recordDiscoveryEvent(
                                {
                                  event_type: "RECOMMENDATION_VIEWED",
                                  discovery_request_id: response.discovery_request_id,
                                  recommendation_id: opened.recommendation_id,
                                  experience_id: opened.experience_id,
                                  dedup_key: `rec_view:${opened.recommendation_id}`,
                                  metadata: { bucket: opened.recommendation_type },
                                },
                                tok,
                              );
                            }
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
                    response.suggested_constraint_changes.length > 0 &&
                    response.suggested_constraint_changes[0] !== response.status_message ? (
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
                        Explore verified Bengaluru picks
                      </Button>
                      {response.normalized_intent.budget_max_minor !== null ? (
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
                      ) : null}
                      {response.normalized_intent.available_minutes !== null ? (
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
                      ) : null}
                    </div>
                  </Card>
                )}
              </div>
            ) : null}
          </div>

          {/* Journey Awareness */}
          <Card className="flex flex-wrap items-center justify-between gap-4 border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                Your CRAYZ Journey
              </p>
              <p className="mt-0.5 text-xs text-[var(--crayz-ink-muted)]">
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
      </div>

      {/* Mobile Persistent Bottom Ask CRAYZ Composer */}
      <div
        className="fixed inset-x-0 bottom-0 z-40 border-t border-[var(--crayz-border)] bg-white/95 px-3 pt-2 pb-[calc(0.6rem+env(safe-area-inset-bottom))] shadow-lg backdrop-blur lg:hidden"
        data-testid="mobile-ask-composer"
      >
        <form onSubmit={(e) => void handleMobileSubmit(e)} className="mx-auto flex max-w-2xl items-center gap-2">
          <button
            type="button"
            onClick={() => setMobileChatOpen(true)}
            aria-expanded={mobileChatOpen}
            aria-label="Open conversation history"
            className="inline-flex min-h-10 shrink-0 items-center gap-1 rounded-full border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 text-xs font-bold text-[var(--crayz-forest)]"
          >
            <MessageSquareText className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Chat</span>
          </button>
          <input
            type="text"
            value={mobileQuery}
            onChange={(e) => setMobileQuery(e.target.value)}
            placeholder="What do you feel like doing?"
            aria-label="Ask CRAYZ mobile input"
            maxLength={300}
            className="min-h-10 flex-1 rounded-full border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 text-sm text-[var(--crayz-charcoal)] focus:border-[var(--crayz-forest)]"
          />
          <Button type="submit" size="sm" disabled={mobileBusy} aria-label="Send message">
            <Send className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
        </form>
      </div>

      {/* Mobile Expandable Conversation Bottom Sheet */}
      {mobileChatOpen ? (
        <div
          role="dialog"
          aria-label="Ask CRAYZ conversation sheet"
          className="fixed inset-0 z-50 flex flex-col justify-end bg-black/40 lg:hidden"
        >
          <div className="flex h-[82dvh] flex-col rounded-t-3xl bg-white p-4 pb-[calc(1rem+env(safe-area-inset-bottom))] shadow-2xl">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-sm font-extrabold text-[var(--crayz-forest)]">
                Ask CRAYZ Conversation
              </span>
              <button
                type="button"
                onClick={() => setMobileChatOpen(false)}
                aria-label="Close conversation sheet"
                className="rounded-full p-1.5 text-[var(--crayz-ink-muted)] hover:bg-[var(--crayz-cream)]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <div className="min-h-0 flex-1">
              <AskCrayzPanel
                layout="workspace"
                displayedExperienceIds={displayedIds}
                onSubmitted={() => {
                  setMobileChatOpen(false);
                  resultsTopRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
                }}
              />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

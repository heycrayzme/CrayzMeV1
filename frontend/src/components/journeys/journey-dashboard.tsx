"use client";

import Link from "next/link";
import {
  Award,
  Bookmark,
  Calendar,
  CheckCircle2,
  Compass,
  History,
  Lock,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Star,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { RecommendationCard } from "@/components/discovery/recommendation-card";
import { VerificationSubmitModal } from "@/components/passport/verification-submit-modal";
import { Badge } from "@/components/ui/badge";
import { ExperienceImage } from "@/components/ui/experience-image";
import { verificationStatusLabel } from "@/lib/passport/types";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import {
  cancelJourneyItem,
  completeJourneyItem,
  correctVisit,
  fetchMyJourney,
  fetchNextExperienceRecommendations,
  fetchPersonalIntelligence,
  planJourneyItem,
  removeSavedJourney,
  resetPersonalIntelligence,
  saveExperienceToJourney,
  startJourneyItem,
  submitVisitFeedback,
  updatePersonalIntelligencePreferences,
} from "@/lib/journeys/client";
import type {
  CompanionMode,
  DissatisfactionReason,
  ExperienceVisitRead,
  JourneyDashboardResponse,
  JourneyItemRead,
  PersonalIntelligenceResponse,
  WouldRepeatChoice,
} from "@/lib/journeys/types";

const POSITIVE_CHIPS = ["Great atmosphere", "Well paced", "Great value", "Memorable"];
const NEGATIVE_CHIPS = ["Too crowded", "Timing felt off", "Costly", "Not my vibe"];
const DISSATISFACTION_OPTIONS: { value: DissatisfactionReason; label: string }[] = [
  { value: "PROVIDER_QUALITY", label: "Provider or host issue" },
  { value: "COST_DISSATISFACTION", label: "Cost didn't match expectations" },
  { value: "LOGISTICS_ISSUE", label: "Timing or logistics friction" },
  { value: "ACCESSIBILITY_ISSUE", label: "Crowd or access issue" },
  { value: "WEATHER_OR_CROWD", label: "Weather or crowd factor" },
  { value: "ACTIVITY_NOT_ENJOYED", label: "Didn't enjoy the activity itself" },
];

export function JourneyDashboard() {
  const { status, getFreshIdToken } = useAuth();
  const [dashboard, setDashboard] = useState<JourneyDashboardResponse | null>(null);
  const [intelligence, setIntelligence] = useState<PersonalIntelligenceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Next CRAYZ state
  const [noveltyMode, setNoveltyMode] = useState<"balanced" | "fresh" | "similar">("balanced");
  const [nextPicks, setNextPicks] = useState<RecommendationCardPayload[] | null>(null);
  const [nextSummary, setNextSummary] = useState<string | null>(null);
  const [nextBusy, setNextBusy] = useState(false);

  // Inline Plan editor state
  const [planningJourney, setPlanningJourney] = useState<JourneyItemRead | null>(null);
  const [planDate, setPlanDate] = useState("");
  const [planTime, setPlanTime] = useState("Morning (8-11 AM)");
  const [planCompanion, setPlanCompanion] = useState<CompanionMode>("solo");
  const [planNotes, setPlanNotes] = useState("");

  // 3-Step Completion & Feedback modal state
  const [completingJourney, setCompletingJourney] = useState<JourneyItemRead | null>(null);
  const [completionStep, setCompletionStep] = useState<1 | 2 | 3>(1);
  const [completedVisit, setCompletedVisit] = useState<ExperienceVisitRead | null>(null);
  const [completeNotes, setCompleteNotes] = useState("");
  const [completeCompanion, setCompleteCompanion] = useState<CompanionMode>("solo");
  const [fbRating, setFbRating] = useState<number>(5);
  const [fbRepeat, setFbRepeat] = useState<WouldRepeatChoice>("YES");
  const [fbPositives, setFbPositives] = useState<string[]>([]);
  const [fbNegatives, setFbNegatives] = useState<string[]>([]);
  const [fbReason, setFbReason] = useState<DissatisfactionReason | "">("");
  const [fbComment, setFbComment] = useState("");

  // Controlled visit correction state
  const [correctingVisit, setCorrectingVisit] = useState<ExperienceVisitRead | null>(null);
  const [correctionReason, setCorrectionReason] = useState("");
  const [correctionCancel, setCorrectionCancel] = useState(false);

  // Passport verification submission modal state
  const [verifyingVisit, setVerifyingVisit] = useState<ExperienceVisitRead | null>(null);

  const loadAll = useCallback(async () => {
    if (status !== "authenticated") return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const [jData, piData] = await Promise.all([
        fetchMyJourney(token),
        fetchPersonalIntelligence(token),
      ]);
      setDashboard(jData);
      setIntelligence(piData);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load your journey.");
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken, status]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handleDiscoverNext() {
    setNextBusy(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const res = await fetchNextExperienceRecommendations(token, {
        novelty_mode: noveltyMode,
      });
      setNextPicks(res.recommendations);
      setNextSummary(res.status_message);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not fetch next recommendations.");
    } finally {
      setNextBusy(false);
    }
  }

  async function handleSavePlan(e: React.FormEvent) {
    e.preventDefault();
    if (!planningJourney) return;
    setBusyId(planningJourney.id);
    try {
      const token = await getFreshIdToken();
      await planJourneyItem(token, planningJourney.id, {
        planned_for: planDate ? new Date(planDate).toISOString() : null,
        planned_time: planTime || null,
        companion_mode: planCompanion,
        notes: planNotes || null,
      });
      setPlanningJourney(null);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to save plan.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleStart(journeyId: string) {
    setBusyId(journeyId);
    try {
      const token = await getFreshIdToken();
      await startJourneyItem(token, journeyId);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to start experience.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCancel(journeyId: string) {
    setBusyId(journeyId);
    try {
      const token = await getFreshIdToken();
      await cancelJourneyItem(token, journeyId);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to cancel.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleRemoveSaved(journeyId: string) {
    setBusyId(journeyId);
    try {
      const token = await getFreshIdToken();
      await removeSavedJourney(token, journeyId);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to remove saved item.");
    } finally {
      setBusyId(null);
    }
  }

  function openCompletionFlow(item: JourneyItemRead) {
    setCompletingJourney(item);
    setCompletionStep(1);
    setCompletedVisit(null);
    setCompleteCompanion(item.companion_mode ?? "solo");
    setCompleteNotes(item.notes ?? "");
    setFbRating(5);
    setFbRepeat("YES");
    setFbPositives([]);
    setFbNegatives([]);
    setFbReason("");
    setFbComment("");
  }

  function openFeedbackForVisit(visit: ExperienceVisitRead) {
    setCompletingJourney(null);
    setCompletedVisit(visit);
    setCompletionStep(2);
    setFbRating(visit.feedback?.rating ?? 5);
    setFbRepeat(visit.feedback?.would_repeat_choice ?? "YES");
    setFbPositives(visit.feedback?.positive_characteristics ?? []);
    setFbNegatives(visit.feedback?.negative_characteristics ?? []);
    setFbReason(visit.feedback?.dissatisfaction_reason ?? "");
    setFbComment(visit.feedback?.comment ?? "");
  }

  async function handleConfirmCompletion() {
    if (!completingJourney) return;
    setBusyId(completingJourney.id);
    try {
      const token = await getFreshIdToken();
      const visit = await completeJourneyItem(token, completingJourney.id, {
        companion_mode: completeCompanion,
        notes: completeNotes || null,
        idempotency_key: `complete-${completingJourney.id}-${Date.now()}`,
      });
      setCompletedVisit(visit);
      setCompletionStep(2);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not mark experience completed.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleSubmitFeedback(skipped: boolean) {
    if (!completedVisit) return;
    setBusyId(completedVisit.id);
    try {
      const token = await getFreshIdToken();
      await submitVisitFeedback(token, completedVisit.id, {
        rating: skipped ? null : fbRating,
        would_repeat_choice: skipped ? null : fbRepeat,
        positive_characteristics: skipped ? [] : fbPositives,
        negative_characteristics: skipped ? [] : fbNegatives,
        dissatisfaction_reason: skipped || !fbReason ? null : fbReason,
        comment: skipped || !fbComment ? null : fbComment,
        skipped,
      });
      setCompletionStep(3);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not save feedback.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleRepeatVisit(experienceId: string) {
    setBusyId(experienceId);
    try {
      const token = await getFreshIdToken();
      await saveExperienceToJourney(token, {
        experience_id: experienceId,
        source_context: "REPEAT_VISIT",
        status: "SAVED",
      });
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not add repeat visit.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCorrectionSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!correctingVisit || correctionReason.trim().length < 3) return;
    setBusyId(correctingVisit.id);
    try {
      const token = await getFreshIdToken();
      await correctVisit(token, correctingVisit.id, {
        mark_cancelled: correctionCancel,
        correction_reason: correctionReason.trim(),
      });
      setCorrectingVisit(null);
      setCorrectionReason("");
      setCorrectionCancel(false);
      await loadAll();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not correct visit.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleTogglePersonalization(enabled: boolean) {
    try {
      const token = await getFreshIdToken();
      const updated = await updatePersonalIntelligencePreferences(token, {
        behavior_personalization_enabled: enabled,
      });
      setIntelligence(updated);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update preference.");
    }
  }

  async function handleInterestAction(
    categorySlug: string,
    action: "BOOST" | "REDUCE" | "EXCLUDE" | "INCLUDE",
  ) {
    try {
      const token = await getFreshIdToken();
      const updated = await updatePersonalIntelligencePreferences(token, {
        correct_category: categorySlug,
        corrected_action: action,
      });
      setIntelligence(updated);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update interest.");
    }
  }

  async function handleResetPersonalization() {
    try {
      const token = await getFreshIdToken();
      const updated = await resetPersonalIntelligence(token);
      setIntelligence(updated);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to reset personalization.");
    }
  }

  if (loading && !dashboard) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10">
        <p className="text-sm font-semibold text-[var(--crayz-ink-muted)]">
          Loading your private journey...
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      {/* Header + Next CRAYZ CTA */}
      <div className="flex flex-col gap-4 rounded-2xl border border-[var(--crayz-forest)]/15 bg-white p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-[var(--crayz-forest)]">My Journey</h1>
            <Badge variant="outline" className="gap-1 text-xs">
              <Lock className="h-3 w-3" aria-hidden="true" />
              Private to you
            </Badge>
          </div>
          <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
            Track what you save, plan, complete, and enjoy — shaping your next CRAYZ.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Next experience novelty preference"
            value={noveltyMode}
            onChange={(e) =>
              setNoveltyMode(e.target.value as "balanced" | "fresh" | "similar")
            }
            className="rounded-xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] px-3 py-2 text-xs font-bold text-[var(--crayz-forest)]"
          >
            <option value="balanced">Balanced next picks</option>
            <option value="fresh">Something fresh</option>
            <option value="similar">Similar to what I enjoyed</option>
          </select>
          <button
            type="button"
            onClick={() => void handleDiscoverNext()}
            disabled={nextBusy}
            data-testid="discover-next-crayz-btn"
            className="inline-flex items-center gap-2 rounded-xl bg-[var(--crayz-forest)] px-4 py-2.5 text-xs font-bold text-white transition hover:opacity-95 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" aria-hidden="true" />
            {nextBusy ? "Finding..." : "Discover my next CRAYZ"}
          </button>
        </div>
      </div>

      {errorMsg ? (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
          {errorMsg}
        </div>
      ) : null}

      {/* Next CRAYZ Inline Results */}
      {nextPicks ? (
        <section className="space-y-3" data-testid="next-crayz-results">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                Your Next CRAYZ Picks
              </h2>
              {nextSummary ? (
                <p className="text-xs text-[var(--crayz-ink-muted)]">{nextSummary}</p>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => setNextPicks(null)}
              className="text-xs font-semibold text-[var(--crayz-ink-muted)] hover:underline"
            >
              Hide
            </button>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {nextPicks.map((card) => (
              <RecommendationCard key={card.experience_id} card={card} />
            ))}
          </div>
        </section>
      ) : null}

      {/* Completion & Feedback Flow Modal */}
      {(completingJourney || completedVisit) && (
        <Card
          className="border-2 border-[var(--crayz-forest)] bg-white p-5 shadow-lg"
          data-testid="completion-feedback-flow"
        >
          {completionStep === 1 && completingJourney ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Did you complete this CRAYZ?
                </h2>
                <button
                  type="button"
                  onClick={() => setCompletingJourney(null)}
                  className="text-xs font-semibold text-[var(--crayz-ink-muted)]"
                >
                  Close
                </button>
              </div>
              <p className="text-sm font-semibold text-[var(--crayz-charcoal)]">
                {completingJourney.experience?.title}
              </p>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="text-xs font-bold text-[var(--crayz-forest)]">
                  Who did you go with?
                  <select
                    value={completeCompanion}
                    onChange={(e) => setCompleteCompanion(e.target.value as CompanionMode)}
                    className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                  >
                    <option value="solo">Solo</option>
                    <option value="partner">Partner</option>
                    <option value="friends">Friends</option>
                    <option value="family">Family</option>
                    <option value="group">Group</option>
                  </select>
                </label>
                <label className="text-xs font-bold text-[var(--crayz-forest)]">
                  Private reflection note (optional)
                  <input
                    type="text"
                    value={completeNotes}
                    onChange={(e) => setCompleteNotes(e.target.value)}
                    placeholder="Saved only for your private history"
                    className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                  />
                </label>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void handleConfirmCompletion()}
                  disabled={busyId === completingJourney.id}
                  data-testid="confirm-complete-btn"
                  className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
                >
                  Yes, mark completed
                </button>
                <button
                  type="button"
                  onClick={() => setCompletingJourney(null)}
                  className="rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-forest)]"
                >
                  Not yet
                </button>
              </div>
            </div>
          ) : null}

          {completionStep === 2 && completedVisit ? (
            <div className="space-y-4">
              <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                How was your experience?
              </h2>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold text-[var(--crayz-ink-muted)]">Rating:</span>
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setFbRating(star)}
                    aria-label={`Rate ${star} out of 5`}
                    className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-bold ${
                      fbRating === star
                        ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)] text-white"
                        : "border-[var(--crayz-forest)]/20 bg-white text-[var(--crayz-forest)]"
                    }`}
                  >
                    <Star className="h-3.5 w-3.5" aria-hidden="true" />
                    {star}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold text-[var(--crayz-ink-muted)]">
                  Would you do something like this again?
                </span>
                {(["YES", "MAYBE", "NO"] as WouldRepeatChoice[]).map((choice) => (
                  <button
                    key={choice}
                    type="button"
                    onClick={() => setFbRepeat(choice)}
                    className={`rounded-lg border px-3 py-1 text-xs font-bold ${
                      fbRepeat === choice
                        ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)]/15 text-[var(--crayz-forest)]"
                        : "border-[var(--crayz-forest)]/20 text-[var(--crayz-ink-muted)]"
                    }`}
                  >
                    {choice}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap gap-1.5">
                {POSITIVE_CHIPS.map((chip) => {
                  const active = fbPositives.includes(chip);
                  return (
                    <button
                      key={chip}
                      type="button"
                      onClick={() =>
                        setFbPositives((prev) =>
                          active ? prev.filter((c) => c !== chip) : [...prev, chip],
                        )
                      }
                      className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                        active
                          ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)]/15 text-[var(--crayz-forest)]"
                          : "border-[var(--crayz-forest)]/20 text-[var(--crayz-ink-muted)]"
                      }`}
                    >
                      + {chip}
                    </button>
                  );
                })}
                {NEGATIVE_CHIPS.map((chip) => {
                  const active = fbNegatives.includes(chip);
                  return (
                    <button
                      key={chip}
                      type="button"
                      onClick={() =>
                        setFbNegatives((prev) =>
                          active ? prev.filter((c) => c !== chip) : [...prev, chip],
                        )
                      }
                      className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                        active
                          ? "border-amber-700 bg-amber-50 text-amber-950"
                          : "border-[var(--crayz-forest)]/20 text-[var(--crayz-ink-muted)]"
                      }`}
                    >
                      - {chip}
                    </button>
                  );
                })}
              </div>

              {(fbRating <= 2 || fbRepeat === "NO") && (
                <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                  What got in the way? (Helps us not penalize the activity unfairly)
                  <select
                    value={fbReason}
                    onChange={(e) =>
                      setFbReason(e.target.value as DissatisfactionReason | "")
                    }
                    className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                  >
                    <option value="">Select reason (optional)</option>
                    {DISSATISFACTION_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              <input
                type="text"
                value={fbComment}
                onChange={(e) => setFbComment(e.target.value)}
                placeholder="Optional private takeaway..."
                className="block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
              />

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void handleSubmitFeedback(false)}
                  data-testid="submit-feedback-btn"
                  className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
                >
                  Save feedback
                </button>
                <button
                  type="button"
                  onClick={() => void handleSubmitFeedback(true)}
                  data-testid="skip-feedback-btn"
                  className="rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-ink-muted)]"
                >
                  Skip for now
                </button>
              </div>
            </div>
          ) : null}

          {completionStep === 3 ? (
            <div className="space-y-3">
              <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                Your journey continues.
              </h2>
              <p className="text-sm text-[var(--crayz-ink-muted)]">
                Your experience is recorded privately in your journey history.
              </p>
              <div className="flex flex-wrap gap-2">
                {completedVisit ? (
                  <button
                    type="button"
                    onClick={() => {
                      const v = completedVisit;
                      setCompletingJourney(null);
                      setCompletedVisit(null);
                      setVerifyingVisit(v);
                    }}
                    className="rounded-xl bg-[#9be15d] px-4 py-2 text-xs font-extrabold text-[var(--crayz-forest)]"
                  >
                    Earn your Passport stamp
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => {
                    setCompletingJourney(null);
                    setCompletedVisit(null);
                    void handleDiscoverNext();
                  }}
                  className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
                >
                  Discover my next CRAYZ
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCompletingJourney(null);
                    setCompletedVisit(null);
                  }}
                  className="rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-forest)]"
                >
                  Done
                </button>
              </div>
            </div>
          ) : null}
        </Card>
      )}

      {/* Inline Plan Form */}
      {planningJourney ? (
        <Card className="border border-[var(--crayz-forest)]/25 bg-white p-5">
          <form onSubmit={(e) => void handleSavePlan(e)} className="space-y-3">
            <h2 className="text-base font-extrabold text-[var(--crayz-forest)]">
              Plan: {planningJourney.experience?.title}
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="text-xs font-bold text-[var(--crayz-forest)]">
                Planned Date
                <input
                  type="date"
                  value={planDate}
                  onChange={(e) => setPlanDate(e.target.value)}
                  className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                />
              </label>
              <label className="text-xs font-bold text-[var(--crayz-forest)]">
                Time Window
                <input
                  type="text"
                  value={planTime}
                  onChange={(e) => setPlanTime(e.target.value)}
                  className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                />
              </label>
              <label className="text-xs font-bold text-[var(--crayz-forest)]">
                Companions
                <select
                  value={planCompanion}
                  onChange={(e) => setPlanCompanion(e.target.value as CompanionMode)}
                  className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                >
                  <option value="solo">Solo</option>
                  <option value="partner">Partner</option>
                  <option value="friends">Friends</option>
                  <option value="family">Family</option>
                  <option value="group">Group</option>
                </select>
              </label>
            </div>
            <input
              type="text"
              value={planNotes}
              onChange={(e) => setPlanNotes(e.target.value)}
              placeholder="Private planning note..."
              className="block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
            />
            <div className="flex gap-2">
              <button
                type="submit"
                className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                Save Plan
              </button>
              <button
                type="button"
                onClick={() => setPlanningJourney(null)}
                className="rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-ink-muted)]"
              >
                Cancel
              </button>
            </div>
          </form>
        </Card>
      ) : null}

      {/* Your Next CRAYZ Hero Card */}
      {dashboard?.planned?.[0] ? (
        <Card className="border-2 border-[var(--crayz-forest)]/25 bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="h-16 w-24 overflow-hidden rounded-xl border border-stone-200 shrink-0">
                <ExperienceImage
                  src={dashboard.planned[0].experience?.hero_image_url}
                  alt={dashboard.planned[0].experience?.title ?? "Next CRAYZ"}
                  categorySlug={dashboard.planned[0].experience?.primary_category ?? undefined}
                  width={160}
                  height={110}
                />
              </div>
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                  Your next CRAYZ
                </p>
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  {dashboard.planned[0].experience?.title}
                </h2>
                <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--crayz-ink-muted)]">
                  <span>
                    {dashboard.planned[0].planned_for
                      ? new Date(dashboard.planned[0].planned_for).toLocaleDateString("en-IN", {
                          weekday: "short",
                          day: "numeric",
                          month: "short",
                        })
                      : "Date flexible"}
                    {dashboard.planned[0].planned_time ? ` · ${dashboard.planned[0].planned_time}` : ""}
                  </span>
                  {dashboard.planned[0].booking_status === "USER_CONFIRMED" && (
                    <Badge variant="lime">Booking recorded by you</Badge>
                  )}
                  {dashboard.planned[0].booking_status === "BOOKING_LINK_OPENED" && (
                    <Badge variant="outline">Booking link opened</Badge>
                  )}
                </div>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => {
                  const nextId = dashboard.planned[0]?.id;
                  if (nextId) void handleStart(nextId);
                }}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                Start experience
              </button>
              {dashboard.planned[0].experience?.slug && (
                <Link
                  href={`/experiences/${encodeURIComponent(dashboard.planned[0].experience.slug)}`}
                  className="inline-flex items-center rounded-xl border border-[var(--crayz-forest)]/25 px-3 py-2 text-xs font-bold text-[var(--crayz-forest)]"
                >
                  View experience
                </Link>
              )}
            </div>
          </div>
        </Card>
      ) : null}

      {/* Ready to Earn Your Passport Stamp */}
      {(() => {
        const readyVisits = (dashboard?.completed_visits ?? []).filter((v) =>
          ["NOT_SUBMITTED", "NEEDS_INFORMATION", "PENDING"].includes(v.completion_verification_status),
        );
        if (readyVisits.length === 0) return null;
        return (
          <Card className="space-y-3 border border-emerald-200 bg-emerald-50/50 p-5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider text-emerald-900">
                <Award className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Ready to earn your Passport stamp ({readyVisits.length})
              </h2>
              <Link href="/passport" className="text-xs font-bold text-emerald-800 hover:underline">
                Open My Passport
              </Link>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {readyVisits.map((visit) => {
                const st = visit.completion_verification_status;
                const actionLabel =
                  st === "NEEDS_INFORMATION"
                    ? "Provide additional information"
                    : st === "PENDING"
                      ? "Continue verification"
                      : "Earn my stamp";
                return (
                  <div
                    key={visit.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-white p-3"
                  >
                    <div>
                      <p className="text-sm font-bold text-[var(--crayz-forest)]">
                        {visit.experience?.title}
                      </p>
                      <p className="text-xs text-[var(--crayz-ink-muted)]">
                        {verificationStatusLabel(st)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setVerifyingVisit(visit)}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-emerald-800"
                    >
                      <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      {actionLabel}
                    </button>
                  </div>
                );
              })}
            </div>
          </Card>
        );
      })()}

      {/* Going / Planned / Saved Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Going */}
        <Card className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-4">
          <h2 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
            <Play className="h-4 w-4" aria-hidden="true" />
            Going Now ({dashboard?.going.length ?? 0})
          </h2>
          {dashboard?.going.length ? (
            dashboard.going.map((item) => (
              <div
                key={item.id}
                className="space-y-2 rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3"
              >
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  {item.experience?.title}
                </p>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => openCompletionFlow(item)}
                    className="inline-flex items-center gap-1 rounded-lg bg-[var(--crayz-forest)] px-2.5 py-1.5 text-xs font-bold text-white"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Complete
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleCancel(item.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[var(--crayz-forest)]/20 bg-white px-2.5 py-1.5 text-xs font-semibold text-[var(--crayz-ink-muted)]"
                  >
                    <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    Cancel
                  </button>
                </div>
              </div>
            ))
          ) : (
            <p className="text-xs text-[var(--crayz-ink-muted)]">
              No active outing right now. Start a planned or saved experience when you head out.
            </p>
          )}
        </Card>

        {/* Planned */}
        <Card className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-4">
          <h2 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
            <Calendar className="h-4 w-4" aria-hidden="true" />
            Planned ({dashboard?.planned.length ?? 0})
          </h2>
          {dashboard?.planned.length ? (
            dashboard.planned.map((item) => (
              <div
                key={item.id}
                className="space-y-2 rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3"
              >
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  {item.experience?.title}
                </p>
                <p className="text-xs text-[var(--crayz-ink-muted)]">
                  {item.planned_for
                    ? new Date(item.planned_for).toLocaleDateString("en-IN", {
                        day: "numeric",
                        month: "short",
                      })
                    : "Date flexible"}
                  {item.planned_time ? ` · ${item.planned_time}` : ""}
                  {item.companion_mode ? ` · ${item.companion_mode}` : ""}
                </p>
                {item.booking_status === "USER_CONFIRMED" && (
                  <p className="text-[11px] font-bold text-emerald-700">Booking recorded by you</p>
                )}
                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => void handleStart(item.id)}
                    className="rounded-lg bg-[var(--crayz-forest)] px-2.5 py-1.5 text-xs font-bold text-white"
                  >
                    Start experience
                  </button>
                  <button
                    type="button"
                    onClick={() => setPlanningJourney(item)}
                    className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1.5 text-xs font-bold text-[var(--crayz-forest)]"
                  >
                    Reschedule
                  </button>
                  <button
                    type="button"
                    onClick={() => openCompletionFlow(item)}
                    className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1.5 text-xs font-bold text-[var(--crayz-forest)]"
                  >
                    Complete
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleCancel(item.id)}
                    className="rounded-lg border border-[var(--crayz-forest)]/15 bg-white px-2.5 py-1.5 text-xs text-[var(--crayz-ink-muted)]"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            ))
          ) : (
            <p className="text-xs text-[var(--crayz-ink-muted)]">
              Pick a date and companion mode on any saved experience to plan ahead.
            </p>
          )}
        </Card>

        {/* Saved */}
        <Card className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-4">
          <h2 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
            <Bookmark className="h-4 w-4" aria-hidden="true" />
            Saved ({dashboard?.saved.length ?? 0})
          </h2>
          {dashboard?.saved.length ? (
            dashboard.saved.map((item) => (
              <div
                key={item.id}
                className="space-y-2 rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3"
              >
                <Link
                  href={`/experiences/${encodeURIComponent(item.experience?.slug ?? "")}`}
                  className="text-sm font-bold text-[var(--crayz-forest)] hover:underline"
                >
                  {item.experience?.title}
                </Link>
                <div className="flex flex-wrap gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setPlanningJourney(item);
                      setPlanNotes(item.notes ?? "");
                    }}
                    className="rounded-lg bg-[var(--crayz-forest)] px-2.5 py-1.5 text-xs font-bold text-white"
                  >
                    Plan
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleStart(item.id)}
                    className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1.5 text-xs font-bold text-[var(--crayz-forest)]"
                  >
                    Going
                  </button>
                  <button
                    type="button"
                    onClick={() => openCompletionFlow(item)}
                    className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1.5 text-xs font-bold text-[var(--crayz-forest)]"
                  >
                    Complete
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleRemoveSaved(item.id)}
                    aria-label="Remove saved"
                    className="rounded-lg border border-[var(--crayz-forest)]/15 bg-white px-2 py-1.5 text-xs text-[var(--crayz-ink-muted)]"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            ))
          ) : (
            <p className="text-xs text-[var(--crayz-ink-muted)]">
              Nothing saved yet.{" "}
              <Link href="/explore" className="font-bold text-[var(--crayz-forest)] underline">
                Ask CRAYZ in Explore
              </Link>{" "}
              to save ideas here.
            </p>
          )}
        </Card>
      </div>

      {/* Passport Verification Submission Modal */}
      {verifyingVisit ? (
        <VerificationSubmitModal
          visit={verifyingVisit}
          onClose={() => setVerifyingVisit(null)}
          onSubmitted={() => void loadAll()}
        />
      ) : null}

      {/* Controlled Correction Form */}
      {correctingVisit ? (
        <Card className="border border-amber-300 bg-amber-50/70 p-4">
          <form onSubmit={(e) => void handleCorrectionSubmit(e)} className="space-y-3">
            <h3 className="text-sm font-extrabold text-[var(--crayz-forest)]">
              Correct Visit: {correctingVisit.experience?.title}
            </h3>
            <label className="flex items-center gap-2 text-xs font-semibold text-[var(--crayz-charcoal)]">
              <input
                type="checkbox"
                checked={correctionCancel}
                onChange={(e) => setCorrectionCancel(e.target.checked)}
              />
              Mark this completion as accidental / cancelled
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={correctionReason}
              onChange={(e) => setCorrectionReason(e.target.value)}
              placeholder="Reason for correction (min 3 chars)"
              className="block w-full rounded-xl border border-[var(--crayz-forest)]/20 bg-white px-3 py-2 text-sm"
            />
            <div className="flex gap-2">
              <button
                type="submit"
                className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                Apply correction
              </button>
              <button
                type="button"
                onClick={() => setCorrectingVisit(null)}
                className="rounded-xl border border-[var(--crayz-forest)]/20 bg-white px-4 py-2 text-xs font-bold"
              >
                Cancel
              </button>
            </div>
          </form>
        </Card>
      ) : null}

      {/* Completed History & Personal Experience Intelligence */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Chronological Experience History */}
        <Card className="space-y-4 border border-[var(--crayz-forest)]/15 bg-white p-5">
          <h2 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
            <History className="h-4 w-4" aria-hidden="true" />
            Completed Experience History ({dashboard?.completed_visits.length ?? 0})
          </h2>
          {dashboard?.completed_visits.length ? (
            <div className="space-y-3">
              {dashboard.completed_visits.map((visit) => (
                <div
                  key={visit.id}
                  className="space-y-2 rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-[var(--crayz-forest)]">
                        {visit.experience?.title}
                      </p>
                      <p className="text-xs text-[var(--crayz-ink-muted)]">
                        Visit #{visit.visit_number} ·{" "}
                        {new Date(visit.visited_at).toLocaleDateString("en-IN", {
                          day: "numeric",
                          month: "short",
                          year: "numeric",
                        })}
                        {visit.companion_mode ? ` · ${visit.companion_mode}` : ""}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant={visit.completion_verification_status === "VERIFIED" ? "lime" : "outline"}>
                        {verificationStatusLabel(visit.completion_verification_status)}
                      </Badge>
                      {visit.feedback && !visit.feedback.skipped && visit.feedback.rating ? (
                        <Badge variant="lime">★ {visit.feedback.rating}/5</Badge>
                      ) : null}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {visit.completion_verification_status !== "VERIFIED" &&
                    visit.completion_verification_status !== "PENDING" ? (
                      <button
                        type="button"
                        onClick={() => setVerifyingVisit(visit)}
                        data-testid={`earn-stamp-btn-${visit.id}`}
                        className="rounded-lg bg-[var(--crayz-forest)] px-2.5 py-1 text-xs font-bold text-white"
                      >
                        Earn your Passport stamp
                      </button>
                    ) : null}
                    {!visit.feedback || visit.feedback.skipped ? (
                      <button
                        type="button"
                        onClick={() => openFeedbackForVisit(visit)}
                        className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1 text-xs font-bold text-[var(--crayz-forest)]"
                      >
                        Share feedback
                      </button>
                    ) : null}
                    <button
                      type="button"
                      onClick={() => void handleRepeatVisit(visit.experience_id)}
                      className="rounded-lg border border-[var(--crayz-forest)]/25 bg-white px-2.5 py-1 text-xs font-bold text-[var(--crayz-forest)]"
                    >
                      Do it again
                    </button>
                    <button
                      type="button"
                      onClick={() => setCorrectingVisit(visit)}
                      className="rounded-lg border border-[var(--crayz-forest)]/15 bg-white px-2.5 py-1 text-xs text-[var(--crayz-ink-muted)]"
                    >
                      Correct
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-[var(--crayz-ink-muted)]">
              Complete an experience to build your personal history.
            </p>
          )}
        </Card>

        {/* Your CRAYZ is evolving */}
        <Card
          className="space-y-4 border border-[var(--crayz-forest)]/15 bg-white p-5"
          data-testid="personal-intelligence-panel"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
              <Compass className="h-4 w-4" aria-hidden="true" />
              Your CRAYZ is evolving
            </h2>
            {intelligence?.personality_title ? (
              <Badge variant="forest">{intelligence.personality_title}</Badge>
            ) : null}
          </div>

          <p className="text-xs leading-relaxed text-[var(--crayz-ink-muted)]">
            {intelligence?.explanation}
          </p>

          <label className="flex items-center justify-between rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-bold text-[var(--crayz-forest)]">
            <span>Adapt recommendations from my completed experiences</span>
            <input
              type="checkbox"
              checked={intelligence?.behavior_personalization_enabled ?? true}
              onChange={(e) => void handleTogglePersonalization(e.target.checked)}
              data-testid="toggle-behavior-personalization"
            />
          </label>

          {intelligence?.learned_interests.length ? (
            <div className="space-y-2">
              <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
                Your active interest signals
              </p>
              {intelligence.learned_interests.map((item) => (
                <div
                  key={item.category_slug}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--crayz-forest)]/15 px-3 py-2"
                >
                  <div>
                    <p className="text-xs font-bold text-[var(--crayz-forest)]">
                      {item.category_name}
                      {item.excluded_by_user ? " (Excluded)" : ""}
                    </p>
                    <p className="text-[11px] text-[var(--crayz-ink-muted)]">
                      {item.is_onboarding_interest ? "Onboarding interest" : "Learned from activity"}
                    </p>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => void handleInterestAction(item.category_slug, "BOOST")}
                      aria-label={`More ${item.category_name}`}
                      className="rounded-lg border border-[var(--crayz-forest)]/20 p-1.5 text-[var(--crayz-forest)]"
                    >
                      <ThumbsUp className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleInterestAction(item.category_slug, "REDUCE")}
                      aria-label={`Less ${item.category_name}`}
                      className="rounded-lg border border-[var(--crayz-forest)]/20 p-1.5 text-[var(--crayz-ink-muted)]"
                    >
                      <ThumbsDown className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void handleInterestAction(
                          item.category_slug,
                          item.excluded_by_user ? "INCLUDE" : "EXCLUDE",
                        )
                      }
                      className="rounded-lg border border-[var(--crayz-forest)]/20 px-2 py-1 text-[11px] font-bold text-[var(--crayz-forest)]"
                    >
                      {item.excluded_by_user ? "Include" : "Exclude"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : null}

          <div className="pt-2">
            <button
              type="button"
              onClick={() => void handleResetPersonalization()}
              data-testid="reset-personalization-btn"
              className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-xs font-bold text-[var(--crayz-ink-muted)] hover:bg-[var(--crayz-cream)]"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset learned personalization (keeps visit history)
            </button>
          </div>
        </Card>
      </div>
    </div>
  );
}

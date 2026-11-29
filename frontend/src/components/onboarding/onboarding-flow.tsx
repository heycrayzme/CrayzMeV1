"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, ArrowLeft, ArrowRight, Check, Sparkles } from "lucide-react";

import { PersonalityReveal } from "@/components/onboarding/personality-reveal";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import { cn } from "@/lib/cn";
import {
  clearGuestOnboardingDraft,
  completeOnboarding,
  emptyOnboardingPreferences,
  fetchGamificationSummary,
  fetchMyOnboardingState,
  fetchOnboardingConfig,
  loadGuestOnboardingDraft,
  previewGuestPersonality,
  saveGuestOnboardingDraft,
  saveOnboardingProgress,
} from "@/lib/onboarding/client";
import type {
  CompletenessResult,
  GamificationSummary,
  OnboardingConfig,
  OnboardingPreferencesPayload,
  PersonalityResult,
} from "@/lib/onboarding/types";

export function OnboardingFlow() {
  const searchParams = useSearchParams();
  const isRetakeParam = searchParams.get("retake") === "1";
  const isTransferParam = searchParams.get("transfer") === "1";

  const { status, refreshProfile, getFreshIdToken } = useAuth();
  const isAuthenticated = status === "authenticated";

  const [config, setConfig] = useState<OnboardingConfig | null>(null);
  const [step, setStep] = useState(1);
  const [prefs, setPrefs] = useState<OnboardingPreferencesPayload>(emptyOnboardingPreferences());
  const [stateVersion, setStateVersion] = useState<number | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [revealData, setRevealData] = useState<{
    personality: PersonalityResult;
    completeness: CompletenessResult;
    gamification?: GamificationSummary | null;
    xpAwardedNow?: number;
  } | null>(null);

  const [pendingGuestTransfer, setPendingGuestTransfer] =
    useState<OnboardingPreferencesPayload | null>(null);
  const [showSocialExtras, setShowSocialExtras] = useState(false);

  useEffect(() => {
    let active = true;
    async function init() {
      setLoading(true);
      try {
        const cfg = await fetchOnboardingConfig();
        if (!active) return;
        setConfig(cfg);

        const guestDraft = loadGuestOnboardingDraft();

        if (status === "authenticated") {
          const token = await getFreshIdToken();
          if (!token || !active) return;
          const [onbState, gamSummary] = await Promise.all([
            fetchMyOnboardingState(token),
            fetchGamificationSummary(token),
          ]);
          if (!active) return;
          setStateVersion(onbState.state_version);

          if (guestDraft && (isTransferParam || onbState.onboarding_status !== "COMPLETED")) {
            setPendingGuestTransfer(guestDraft.preferences);
            setPrefs(guestDraft.preferences);
            setStep(5);
          } else if (
            onbState.onboarding_status === "COMPLETED" &&
            onbState.personality &&
            !isRetakeParam
          ) {
            setRevealData({
              personality: onbState.personality,
              completeness: onbState.completeness,
              gamification: gamSummary,
              xpAwardedNow: 0,
            });
          } else if (onbState.onboarding_status === "IN_PROGRESS" && onbState.current_step > 0) {
            setStep(Math.min(5, onbState.current_step + 1));
          }
        } else if (status === "unauthenticated" || status === "needs_registration") {
          if (guestDraft) {
            setPrefs(guestDraft.preferences);
            if (guestDraft.preview && !isRetakeParam) {
              setRevealData({
                personality: guestDraft.preview.personality,
                completeness: guestDraft.preview.completeness,
              });
            } else {
              setStep(isRetakeParam ? 1 : guestDraft.step || 1);
            }
          }
        }
      } catch (err) {
        if (active) {
          setError(err instanceof ApiClientError ? err.message : "Could not load onboarding.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    if (status !== "loading") {
      void init();
    }
    return () => {
      active = false;
    };
  }, [status, getFreshIdToken, isRetakeParam, isTransferParam]);

  const toggleArrayValue = (arr: string[], value: string): string[] =>
    arr.includes(value) ? arr.filter((v) => v !== value) : [...arr, value];

  const handleNext = async () => {
    setError(null);
    if (step === 1 && prefs.preferred_categories.length === 0 && !prefs.open_to_anything) {
      setError("Pick at least one interest or choose 'Open to anything' to continue.");
      return;
    }

    const nextStep = Math.min(5, step + 1);
    if (isAuthenticated) {
      try {
        const token = await getFreshIdToken();
        if (token) {
          const updated = await saveOnboardingProgress(token, {
            current_step: step,
            expected_state_version: stateVersion,
            preferences: prefs,
          });
          setStateVersion(updated.state_version);
        }
      } catch (err) {
        setError(err instanceof ApiClientError ? err.message : "Could not save step progress.");
        return;
      }
    } else {
      saveGuestOnboardingDraft(nextStep, prefs, null);
    }
    setStep(nextStep);
  };

  const handleReveal = async (overridePrefs?: OnboardingPreferencesPayload) => {
    const finalPrefs = overridePrefs ?? prefs;
    setError(null);
    setSubmitting(true);
    try {
      if (isAuthenticated) {
        const token = await getFreshIdToken();
        if (!token) {
          setError("Please sign in again.");
          return;
        }
        const res = await completeOnboarding(token, {
          preferences: finalPrefs,
          expected_state_version: stateVersion,
          replace_existing: true,
        });
        clearGuestOnboardingDraft();
        setPendingGuestTransfer(null);
        setStateVersion(res.state.state_version);
        await refreshProfile();
        setRevealData({
          personality: res.personality,
          completeness: res.completeness,
          gamification: res.gamification,
          xpAwardedNow: res.xp_awarded_now,
        });
      } else {
        const preview = await previewGuestPersonality(finalPrefs);
        saveGuestOnboardingDraft(5, finalPrefs, preview);
        setRevealData({
          personality: preview.personality,
          completeness: preview.completeness,
        });
      }
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not calculate personality.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSkipStep = () => {
    const sectionKeyByStep: Record<number, string> = {
      2: "companions",
      3: "budget",
      4: "transport",
      5: "novelty",
    };
    const key = sectionKeyByStep[step];
    const nextPrefs = key
      ? { ...prefs, skipped_sections: [...new Set([...prefs.skipped_sections, key])] }
      : prefs;
    setPrefs(nextPrefs);
    if (step < 5) {
      setStep(step + 1);
    } else {
      void handleReveal(nextPrefs);
    }
  };

  if (loading || !config) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        <Skeleton className="h-96 w-full rounded-3xl" />
      </div>
    );
  }

  if (revealData) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <PersonalityReveal
          personality={revealData.personality}
          completeness={revealData.completeness}
          isAuthenticated={isAuthenticated}
          gamification={revealData.gamification}
          xpAwardedNow={revealData.xpAwardedNow}
          selectedInterests={prefs.preferred_categories}
          explorationPreference={prefs.exploration_preference}
          onRetake={() => {
            setRevealData(null);
            setStep(1);
          }}
        />
      </div>
    );
  }

  const progressPercent = Math.round((step / 5) * 100);
  const showFamilyAdaptive = prefs.preferred_companion_modes.includes("FAMILY");
  const showWalkAdaptive = !showFamilyAdaptive && prefs.preferred_transport.includes("PUBLIC_TRANSPORT");

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 lg:px-8">
      {pendingGuestTransfer ? (
        <Card className="mb-6 border-[var(--crayz-forest)] bg-[var(--crayz-lime)]/35 p-5">
          <p className="text-sm font-bold text-[var(--crayz-forest)]">
            Transfer your guest onboarding choices to your account?
          </p>
          <p className="mt-1 text-xs text-[var(--crayz-charcoal)]">
            Confirm below to save your selected preferences, reveal your personality, and claim your
            50 XP reward.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={submitting}
              onClick={() => void handleReveal(pendingGuestTransfer)}
            >
              Save &amp; Reveal my CRAYZ
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                clearGuestOnboardingDraft();
                setPendingGuestTransfer(null);
                setPrefs(emptyOnboardingPreferences());
                setStep(1);
              }}
            >
              Start fresh
            </Button>
          </div>
        </Card>
      ) : null}

      <div className="mb-6">
        <div className="flex items-center justify-between text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
          <span>Step {step} of 5</span>
          <span>{progressPercent}%</span>
        </div>
        <div
          className="mt-2 h-2 w-full overflow-hidden rounded-full bg-[var(--crayz-cream-warm)]"
          role="progressbar"
          aria-valuenow={progressPercent}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Onboarding progress"
        >
          <div
            className="h-full rounded-full bg-[var(--crayz-forest)] transition-all duration-300"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      <Card className="p-6 sm:p-8">
        {step === 1 ? (
          <div>
            <Badge variant="lime">Screen 1 · Interests</Badge>
            <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              What makes you feel alive?
            </h1>
            <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
              Pick the things you love. We will help you discover more.
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {config.interest_options.map((item) => {
                const selected = prefs.preferred_categories.includes(item.id);
                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() =>
                      setPrefs((prev) => ({
                        ...prev,
                        open_to_anything: false,
                        preferred_categories: toggleArrayValue(prev.preferred_categories, item.id),
                      }))
                    }
                    className={cn(
                      "flex min-h-14 items-center justify-between rounded-2xl border p-3.5 text-left transition-all",
                      selected
                        ? "border-[var(--crayz-forest)] bg-[var(--crayz-lime)]/55 font-bold text-[var(--crayz-forest)]"
                        : "border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 text-[var(--crayz-charcoal)] hover:border-[var(--crayz-forest)]",
                    )}
                  >
                    <span className="text-sm">{item.label}</span>
                    {selected ? <Check className="h-4 w-4 shrink-0" aria-hidden="true" /> : null}
                  </button>
                );
              })}

              <button
                type="button"
                aria-pressed={prefs.open_to_anything}
                onClick={() =>
                  setPrefs((prev) => ({
                    ...prev,
                    open_to_anything: !prev.open_to_anything,
                  }))
                }
                className={cn(
                  "flex min-h-14 items-center justify-between rounded-2xl border p-3.5 text-left transition-all",
                  prefs.open_to_anything
                    ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)] font-bold text-[var(--crayz-lime)]"
                    : "border-dashed border-[var(--crayz-forest)]/40 bg-white text-[var(--crayz-forest)]",
                )}
              >
                <span className="flex items-center gap-2 text-sm">
                  <Sparkles className="h-4 w-4" aria-hidden="true" />
                  Open to anything / Surprise me
                </span>
                {prefs.open_to_anything ? <Check className="h-4 w-4" aria-hidden="true" /> : null}
              </button>
            </div>
          </div>
        ) : null}

        {step === 2 ? (
          <div>
            <Badge variant="sage">Screen 2 · Companions</Badge>
            <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              Who&apos;s your adventure partner?
            </h1>
            <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
              Choose everyone you usually explore with — you can pick more than one.
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              {config.companion_options.map((opt) => {
                const selected = prefs.preferred_companion_modes.includes(opt.id);
                return (
                  <button
                    key={opt.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() =>
                      setPrefs((prev) => ({
                        ...prev,
                        preferred_companion_modes: toggleArrayValue(
                          prev.preferred_companion_modes,
                          opt.id,
                        ),
                      }))
                    }
                    className={cn(
                      "flex min-h-14 items-center justify-between rounded-2xl border p-4 text-left text-sm transition-all",
                      selected
                        ? "border-[var(--crayz-forest)] bg-[var(--crayz-lime)]/55 font-bold text-[var(--crayz-forest)]"
                        : "border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60",
                    )}
                  >
                    <span>{opt.label}</span>
                    {selected ? <Check className="h-4 w-4" aria-hidden="true" /> : null}
                  </button>
                );
              })}
            </div>

            {showFamilyAdaptive ? (
              <div className="mt-5 rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-4">
                <p className="text-xs font-bold uppercase text-[var(--crayz-forest)]">
                  Optional Follow-up
                </p>
                <p className="mt-1 text-sm font-semibold text-[var(--crayz-charcoal)]">
                  Should we prioritize family-friendly experiences?
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {[
                    { id: "FAMILY_FRIENDLY_YES", label: "Yes, family-friendly" },
                    { id: "FAMILY_FRIENDLY_FLEXIBLE", label: "Either is fine" },
                  ].map((ans) => (
                    <Button
                      key={ans.id}
                      type="button"
                      size="sm"
                      variant={
                        prefs.adaptive_answers.family_friendly === ans.id ? "primary" : "outline"
                      }
                      onClick={() =>
                        setPrefs((prev) => ({
                          ...prev,
                          adaptive_answers: { ...prev.adaptive_answers, family_friendly: ans.id },
                        }))
                      }
                    >
                      {ans.label}
                    </Button>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="mt-5">
              <button
                type="button"
                onClick={() => setShowSocialExtras((v) => !v)}
                className="text-xs font-bold text-[var(--crayz-forest)] underline"
              >
                {showSocialExtras ? "Hide social comfort options" : "+ Optional social comfort"}
              </button>
              {showSocialExtras ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  {config.social_preference_options.map((opt) => {
                    const active = prefs.social_preferences.includes(opt.id);
                    return (
                      <Button
                        key={opt.id}
                        type="button"
                        size="sm"
                        variant={active ? "primary" : "outline"}
                        onClick={() =>
                          setPrefs((prev) => ({
                            ...prev,
                            social_preferences: toggleArrayValue(prev.social_preferences, opt.id),
                          }))
                        }
                      >
                        {opt.label}
                      </Button>
                    );
                  })}
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        {step === 3 ? (
          <div>
            <Badge variant="lime">Screen 3 · Time &amp; Budget</Badge>
            <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              Make time for what you love.
            </h1>

            <div className="mt-6 space-y-6">
              <div>
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  Typical time available
                </p>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  {config.time_options.map((opt) => {
                    const isFlex = opt.id === "FLEXIBLE";
                    const active = isFlex
                      ? prefs.time_flexible
                      : !prefs.time_flexible && prefs.preferred_duration_minutes === Number(opt.id);
                    return (
                      <Button
                        key={opt.id}
                        type="button"
                        size="sm"
                        variant={active ? "primary" : "outline"}
                        onClick={() =>
                          setPrefs((prev) => ({
                            ...prev,
                            time_flexible: isFlex,
                            preferred_duration_minutes: isFlex ? null : Number(opt.id),
                          }))
                        }
                      >
                        {opt.label}
                      </Button>
                    );
                  })}
                </div>
              </div>

              <div>
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  Typical budget per person (including estimated travel)
                </p>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  {config.budget_options.map((opt) => {
                    const isFlex = opt.id === "FLEXIBLE";
                    const [minStr, maxStr] = opt.id.split(":");
                    const active = isFlex
                      ? prefs.budget_scope === "FLEXIBLE"
                      : prefs.budget_scope !== "FLEXIBLE" &&
                        prefs.budget_min_minor === Number(minStr) &&
                        prefs.budget_max_minor === Number(maxStr);
                    return (
                      <Button
                        key={opt.id}
                        type="button"
                        size="sm"
                        variant={active ? "primary" : "outline"}
                        onClick={() =>
                          setPrefs((prev) => ({
                            ...prev,
                            budget_scope: isFlex ? "FLEXIBLE" : "TOTAL_WITH_TRAVEL",
                            budget_min_minor: isFlex ? null : Number(minStr),
                            budget_max_minor: isFlex ? null : Number(maxStr),
                          }))
                        }
                      >
                        {opt.label}
                      </Button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        ) : null}

        {step === 4 ? (
          <div>
            <Badge variant="sage">Screen 4 · City &amp; Mobility</Badge>
            <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              Every adventure starts somewhere.
            </h1>

            <div className="mt-6 space-y-6">
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                  Starting city
                  <input
                    type="text"
                    value={prefs.preferred_city ?? "Bengaluru"}
                    onChange={(e) =>
                      setPrefs((prev) => ({ ...prev, preferred_city: e.target.value }))
                    }
                    className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal"
                  />
                </label>

                <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                  Approximate locality (optional)
                  <input
                    type="text"
                    value={prefs.preferred_locality ?? ""}
                    onChange={(e) =>
                      setPrefs((prev) => ({
                        ...prev,
                        preferred_locality: e.target.value || null,
                      }))
                    }
                    placeholder="Or pick a suggestion below"
                    className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal"
                  />
                </label>
              </div>

              {prefs.preferred_city &&
              prefs.preferred_city.trim().toLowerCase() !== "bengaluru" ? (
                <p className="rounded-xl bg-amber-50 p-3 text-xs text-amber-950">
                  CRAYZME is launching Bengaluru-first. Your home city is saved, and initial
                  catalogue coverage is focused on Bengaluru &amp; nearby Karnataka.
                </p>
              ) : null}

              <div className="flex flex-wrap gap-2">
                {config.locality_suggestions.map((loc) => (
                  <Button
                    key={loc}
                    type="button"
                    size="sm"
                    variant={prefs.preferred_locality === loc ? "primary" : "outline"}
                    onClick={() => setPrefs((prev) => ({ ...prev, preferred_locality: loc }))}
                  >
                    {loc}
                  </Button>
                ))}
              </div>

              <div>
                <p className="text-sm font-bold text-[var(--crayz-forest)]">How do you get around?</p>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  {config.transport_options.map((opt) => (
                    <Button
                      key={opt.id}
                      type="button"
                      size="sm"
                      variant={prefs.preferred_transport.includes(opt.id) ? "primary" : "outline"}
                      onClick={() =>
                        setPrefs((prev) => ({
                          ...prev,
                          preferred_transport: toggleArrayValue(prev.preferred_transport, opt.id),
                        }))
                      }
                    >
                      {opt.label}
                    </Button>
                  ))}
                </div>
              </div>

              {showWalkAdaptive ? (
                <div className="rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-4">
                  <p className="text-xs font-bold uppercase text-[var(--crayz-forest)]">
                    Optional Follow-up
                  </p>
                  <p className="mt-1 text-sm font-semibold">
                    How much walking from a metro or bus stop works for you?
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {[
                      { id: "WALK_SHORT", label: "Up to 10 min walk" },
                      { id: "WALK_MEDIUM", label: "10–25 min walk is fine" },
                    ].map((ans) => (
                      <Button
                        key={ans.id}
                        type="button"
                        size="sm"
                        variant={
                          prefs.adaptive_answers.public_transport_walk === ans.id
                            ? "primary"
                            : "outline"
                        }
                        onClick={() =>
                          setPrefs((prev) => ({
                            ...prev,
                            adaptive_answers: {
                              ...prev.adaptive_answers,
                              public_transport_walk: ans.id,
                            },
                          }))
                        }
                      >
                        {ans.label}
                      </Button>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        {step === 5 ? (
          <div>
            <Badge variant="lime">Screen 5 · Novelty &amp; Format</Badge>
            <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              How far outside your routine would you go?
            </h1>

            <div className="mt-6 grid gap-3 md:grid-cols-3">
              {config.novelty_options.map((opt) => {
                const selected = prefs.exploration_preference === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() =>
                      setPrefs((prev) => ({
                        ...prev,
                        exploration_preference: opt.id as "FAMILIAR" | "BALANCED" | "ADVENTUROUS",
                      }))
                    }
                    className={cn(
                      "flex flex-col justify-between rounded-2xl border p-4 text-left transition-all",
                      selected
                        ? "border-[var(--crayz-forest)] bg-[var(--crayz-lime)]/55 text-[var(--crayz-forest)]"
                        : "border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60",
                    )}
                  >
                    <p className="text-base font-extrabold">{opt.label}</p>
                    <p className="mt-2 text-xs leading-relaxed text-[var(--crayz-ink-muted)]">
                      {opt.description}
                    </p>
                  </button>
                );
              })}
            </div>

            <div className="mt-6 space-y-4">
              <div>
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  Experience format (optional)
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {config.experience_format_options.map((opt) => (
                    <Button
                      key={opt.id}
                      type="button"
                      size="sm"
                      variant={prefs.preferred_experience_format === opt.id ? "primary" : "outline"}
                      onClick={() =>
                        setPrefs((prev) => ({
                          ...prev,
                          preferred_experience_format: opt.id as "DIY" | "HOSTED" | "BOTH",
                        }))
                      }
                    >
                      {opt.label}
                    </Button>
                  ))}
                </div>
              </div>

              <div>
                <p className="text-sm font-bold text-[var(--crayz-forest)]">
                  Physical effort preference (optional)
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {config.difficulty_options.map((opt) => (
                    <Button
                      key={opt.id}
                      type="button"
                      size="sm"
                      variant={prefs.preferred_difficulty === opt.id ? "primary" : "outline"}
                      onClick={() =>
                        setPrefs((prev) => ({
                          ...prev,
                          preferred_difficulty: opt.id as "EASY" | "MODERATE" | "CHALLENGING",
                        }))
                      }
                    >
                      {opt.label}
                    </Button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        ) : null}

        {error ? (
          <div
            role="alert"
            className="mt-6 flex items-start gap-2 rounded-xl border border-red-700/25 bg-red-50 p-3.5 text-sm text-red-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        ) : null}

        <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--crayz-border)] pt-6">
          <div className="flex gap-2">
            {step > 1 ? (
              <Button variant="outline" onClick={() => setStep((s) => Math.max(1, s - 1))}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Back
              </Button>
            ) : null}
            {step > 1 ? (
              <Button variant="ghost" onClick={handleSkipStep}>
                Skip for now
              </Button>
            ) : null}
          </div>

          {step < 5 ? (
            <Button variant="primary" onClick={() => void handleNext()}>
              Continue
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          ) : (
            <Button variant="primary" disabled={submitting} onClick={() => void handleReveal()}>
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              {submitting ? "Revealing..." : "Reveal my CRAYZ"}
            </Button>
          )}
        </div>
      </Card>
    </div>
  );
}

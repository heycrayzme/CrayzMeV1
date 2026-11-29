"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check, Compass, MessageSquareText, RotateCcw, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { cn } from "@/lib/cn";
import {
  askCrayzTurn,
  confirmConversationPreferences,
  type DiscoveryConversationStateResponse,
  fetchActiveConversation,
  resetConversationContext,
  saveDiscoveryDraft,
} from "@/lib/discovery/client";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import { loadGuestOnboardingDraft } from "@/lib/onboarding/client";

export const QUICK_REPLIES = [
  { id: "SURPRISE_ME", label: "Surprise me", budget: null, minutes: null, companion: null },
  { id: "UNDER_500", label: "Under ₹500", budget: 50000, minutes: null, companion: null },
  { id: "FAMILY_OUTING", label: "Family outing", budget: null, minutes: null, companion: "FAMILY" },
  { id: "SOLO_ADVENTURE", label: "Solo adventure", budget: null, minutes: null, companion: "SOLO" },
  { id: "SOMETHING_NEARBY", label: "Something nearby", budget: null, minutes: 120, companion: null },
  { id: "WEEKEND_ESCAPE", label: "Weekend escape", budget: null, minutes: 480, companion: null },
] as const;

interface AskCrayzPanelProps {
  compact?: boolean;
  onSubmitted?: () => void;
}

export function AskCrayzPanel({ compact = false, onSubmitted }: AskCrayzPanelProps) {
  const router = useRouter();
  const { status, getFreshIdToken } = useAuth();
  const [query, setQuery] = useState("");
  const [selectedReplies, setSelectedReplies] = useState<string[]>([]);
  const [conv, setConv] = useState<DiscoveryConversationStateResponse | null>(null);
  const [latestPicks, setLatestPicks] = useState<RecommendationCardPayload[]>([]);
  const [pendingPermanent, setPendingPermanent] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusNote, setStatusNote] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function loadConv() {
      if (status === "loading") return;
      try {
        const token = status === "authenticated" ? await getFreshIdToken() : null;
        const data = await fetchActiveConversation(token);
        if (active) setConv(data);
      } catch {
        // Non-blocking in case backend is unavailable in unit tests
      }
    }
    void loadConv();
    return () => {
      active = false;
    };
  }, [getFreshIdToken, status]);

  const toggleReply = (id: string) => {
    setSelectedReplies((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const matched = QUICK_REPLIES.filter((item) => selectedReplies.includes(item.id));
    const budget = matched.find((m) => m.budget !== null)?.budget ?? null;
    const minutes = matched.find((m) => m.minutes !== null)?.minutes ?? null;
    const companion = matched.find((m) => m.companion !== null)?.companion ?? null;

    saveDiscoveryDraft({
      raw_query: query.trim(),
      quick_replies: selectedReplies,
      budget_max_minor: budget,
      available_minutes: minutes,
      companion_mode: companion,
      starting_city: "Bengaluru",
    });

    if (!query.trim() && selectedReplies.length === 0) {
      onSubmitted?.();
      router.push("/discover");
      return;
    }

    setBusy(true);
    setStatusNote(null);
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const guestDraft = status !== "authenticated" ? loadGuestOnboardingDraft() : null;
      const res = await askCrayzTurn(
        {
          message: query.trim() || selectedReplies.join(", "),
          conversation_id: conv?.conversation_id,
          quick_replies: selectedReplies,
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
      setConv(res.conversation);
      setLatestPicks(res.discovery_response.recommendations);
      setPendingPermanent(res.pending_permanent_update);
      setQuery("");
      onSubmitted?.();
    } catch {
      onSubmitted?.();
      router.push("/discover");
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmPermanent = async () => {
    if (!conv || status !== "authenticated") return;
    setBusy(true);
    try {
      const token = await getFreshIdToken();
      if (!token) return;
      const updated = await confirmConversationPreferences(
        conv.conversation_id,
        pendingPermanent ?? conv.temporary_overrides,
        token,
      );
      setConv(updated);
      setPendingPermanent(null);
      setStatusNote("Saved to your permanent profile preferences.");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    if (!conv) return;
    setBusy(true);
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const updated = await resetConversationContext(conv.conversation_id, token);
      setConv(updated);
      setPendingPermanent(null);
      setLatestPicks([]);
      setStatusNote("Temporary session constraints cleared.");
    } finally {
      setBusy(false);
    }
  };

  const hasTempOverrides = Boolean(
    conv && Object.keys(conv.temporary_overrides ?? {}).length > 0,
  );

  return (
    <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Badge variant="lime">
          <MessageSquareText className="h-3.5 w-3.5" aria-hidden="true" />
          Ask CRAYZ · Persistent Companion
        </Badge>
        <span className="text-xs text-[var(--crayz-ink-muted)]">
          Deterministic rules · Zero LLM required
        </span>
      </div>

      {conv && conv.messages.length > 0 ? (
        <div
          className="max-h-40 space-y-2 overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-3 text-xs"
          aria-label="Conversation history"
        >
          {conv.messages.slice(-4).map((msg) => (
            <div
              key={msg.id}
              className={cn(
                "rounded-xl px-3 py-2",
                msg.role === "USER"
                  ? "ml-6 bg-[var(--crayz-forest)] text-white"
                  : msg.role === "SYSTEM"
                    ? "bg-amber-50 text-amber-900"
                    : "mr-6 bg-white text-[var(--crayz-forest)]",
              )}
            >
              <span className="font-bold">{msg.role === "USER" ? "You: " : "CRAYZ: "}</span>
              {msg.content}
            </div>
          ))}
        </div>
      ) : null}

      <div>
        <label
          htmlFor={compact ? "ask-crayz-drawer-input" : "ask-crayz-home-input"}
          className="block text-sm font-bold text-[var(--crayz-forest)]"
        >
          What&apos;s your CRAYZ today?
        </label>
        <textarea
          id={compact ? "ask-crayz-drawer-input" : "ask-crayz-home-input"}
          rows={compact ? 2 : 3}
          maxLength={300}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. Pottery or heritage walk under ₹500 for 2 hours..."
          className="mt-2 w-full rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-3.5 text-sm text-[var(--crayz-charcoal)] focus:border-[var(--crayz-forest)]"
        />
      </div>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Quick-start discovery chips">
        {QUICK_REPLIES.map((chip) => {
          const active = selectedReplies.includes(chip.id);
          return (
            <button
              key={chip.id}
              type="button"
              aria-pressed={active}
              onClick={() => toggleReply(chip.id)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors",
                active
                  ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)] text-[var(--crayz-lime)]"
                  : "border-[var(--crayz-border)] bg-white text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]",
              )}
            >
              {chip.label}
            </button>
          );
        })}
      </div>

      {hasTempOverrides ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-xs">
          <span className="font-medium text-[var(--crayz-forest)]">
            Active temporary session filters applied (does not overwrite saved profile).
          </span>
          <div className="flex flex-wrap gap-2">
            {status === "authenticated" ? (
              <Button
                type="button"
                size="sm"
                variant="secondary"
                disabled={busy}
                onClick={() => void handleConfirmPermanent()}
              >
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
                Save permanently
              </Button>
            ) : null}
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={() => void handleReset()}
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset
            </Button>
          </div>
        </div>
      ) : null}

      {statusNote ? (
        <p className="text-xs font-semibold text-[var(--crayz-forest)]">{statusNote}</p>
      ) : null}

      {latestPicks.length > 0 ? (
        <div className="space-y-1.5 rounded-2xl border border-[var(--crayz-border)] bg-white p-3">
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Top {latestPicks.length} picks for this request
          </p>
          {latestPicks.map((p) => (
            <Link
              key={p.experience_id}
              href={`/experiences/${encodeURIComponent(p.slug)}`}
              className="flex items-center justify-between rounded-xl px-2.5 py-1.5 text-xs hover:bg-[var(--crayz-cream)]"
            >
              <span className="font-bold text-[var(--crayz-forest)]">{p.title}</span>
              <Badge variant="outline">{p.recommendation_type.replace("_", " ")}</Badge>
            </Link>
          ))}
        </div>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <p className="text-xs text-[var(--crayz-ink-muted)]">
          Temporary changes stay in this session unless you confirm saving them.
        </p>
        <Button type="submit" variant="primary" size={compact ? "sm" : "md"} disabled={busy}>
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          {busy ? "Thinking..." : "Continue to Discover"}
        </Button>
      </div>
    </form>
  );
}

export function AskCrayzSection() {
  return (
    <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="rounded-3xl border border-[var(--crayz-border)] bg-white p-6 shadow-xs sm:p-8">
        <div className="mb-4 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
          <Compass className="h-4 w-4" aria-hidden="true" />
          Conversational Discovery Entry Point
        </div>
        <AskCrayzPanel />
      </div>
    </section>
  );
}

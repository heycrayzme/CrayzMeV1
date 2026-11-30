"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Check, Compass, MessageSquareText, RotateCcw, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { cn } from "@/lib/cn";
import {
  askCrayzTurn,
  broadcastDiscoveryUpdate,
  confirmConversationPreferences,
  type DiscoveryConversationStateResponse,
  fetchActiveConversation,
  type PendingPermanentUpdate,
  resetConversationContext,
  saveDiscoveryDraft,
} from "@/lib/discovery/client";
import { useDiscoveryStore } from "@/lib/discovery/store";
import type { RecommendationCardPayload } from "@/lib/discovery/types";
import { loadGuestOnboardingDraft } from "@/lib/onboarding/client";

export const QUICK_REPLIES = [
  { id: "SOMETHING_NEARBY", label: "Something nearby", budget: null, minutes: 120, companion: null },
  { id: "FREE_EXPERIENCES", label: "Free experiences", budget: 0, minutes: null, companion: null },
  { id: "FAMILY_OUTING", label: "Family time", budget: null, minutes: null, companion: "FAMILY" },
  { id: "ADVENTUROUS", label: "Something adventurous", budget: null, minutes: null, companion: null },
  { id: "CREATIVE_WORKSHOP", label: "Something creative", budget: null, minutes: null, companion: null },
  { id: "SURPRISE_ME", label: "Surprise me", budget: null, minutes: null, companion: null },
  { id: "SOMETHING_DIFFERENT", label: "Something different", budget: null, minutes: null, companion: null },
] as const;

interface AskCrayzPanelProps {
  compact?: boolean;
  onSubmitted?: () => void;
  displayedExperienceIds?: string[];
}

export function AskCrayzPanel({
  compact = false,
  onSubmitted,
  displayedExperienceIds = [],
}: AskCrayzPanelProps) {
  const router = useRouter();
  const pathname = usePathname() || "/";
  const { status, getFreshIdToken } = useAuth();
  const store = useDiscoveryStore();
  const [query, setQuery] = useState("");
  const [selectedReplies, setSelectedReplies] = useState<string[]>([]);
  const [conv, setConv] = useState<DiscoveryConversationStateResponse | null>(null);
  const [localLatestPicks, setLocalLatestPicks] = useState<RecommendationCardPayload[]>([]);
  const [pendingPermanent, setPendingPermanent] = useState<PendingPermanentUpdate | null>(null);
  const [busy, setBusy] = useState(false);
  const [statusNote, setStatusNote] = useState<string | null>(null);

  const latestPicks = store ? (store.discoveryResponse?.recommendations ?? []) : localLatestPicks;

  const viewingExperienceSlug = pathname.startsWith("/experiences/")
    ? pathname.replace("/experiences/", "").split("/")[0] || null
    : null;

  useEffect(() => {
    let active = true;
    async function loadConv() {
      if (status === "loading") return;
      try {
        const token = status === "authenticated" ? await getFreshIdToken() : null;
        const data = await fetchActiveConversation(token);
        if (active) setConv(data);
      } catch {
        // Non-blocking when backend is unavailable in unit tests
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

  const runTurn = async (messageText: string, replies: string[]) => {
    if (busy) return;
    setBusy(true);
    setStatusNote(null);
    const reqVersion = store?.beginRequest(messageText) ?? 0;
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const guestDraft = status !== "authenticated" ? loadGuestOnboardingDraft() : null;
      const res = await askCrayzTurn(
        {
          message: messageText,
          conversation_id: conv?.conversation_id ?? store?.conversationId ?? undefined,
          quick_replies: replies,
          current_page: pathname,
          viewing_experience_slug: viewingExperienceSlug,
          displayed_experience_ids: displayedExperienceIds,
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
      if (res.discovery_response) {
        const applied =
          store?.applyDiscoveryResponse(reqVersion, res.discovery_response, {
            conversationId: res.conversation.conversation_id,
            temporaryOverrides: res.conversation.temporary_overrides,
            label: messageText,
          }) ?? true;
        if (applied) {
          setLocalLatestPicks(res.discovery_response.recommendations);
          broadcastDiscoveryUpdate({
            discoveryResponse: res.discovery_response,
            temporaryOverrides: res.conversation.temporary_overrides,
          });
        }
      }
      setPendingPermanent(res.pending_permanent_update);
      setQuery("");
      onSubmitted?.();
      if (pathname === "/") {
        router.push("/explore");
      }
    } catch {
      store?.failRequest(reqVersion, "Could not update recommendations right now. Please try again.");
      setStatusNote("Could not reach Ask CRAYZ right now. Please try again.");
      if (pathname === "/") {
        router.push("/explore");
      }
    } finally {
      setBusy(false);
    }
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
      router.push("/explore");
      return;
    }

    await runTurn(query.trim() || selectedReplies.join(", "), selectedReplies);
  };

  const handleConfirmPermanent = async () => {
    if (!conv || !pendingPermanent || status !== "authenticated") return;
    setBusy(true);
    try {
      const token = await getFreshIdToken();
      if (!token) return;
      const updated = await confirmConversationPreferences(
        conv.conversation_id,
        { confirmation_id: pendingPermanent.confirmation_id },
        token,
      );
      setConv(updated);
      setPendingPermanent(null);
      setStatusNote("Confirmed and saved permanently to your profile.");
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
      setLocalLatestPicks([]);
      setSelectedReplies([]);
      broadcastDiscoveryUpdate({ temporaryOverrides: {} });
      setStatusNote("Temporary session filters cleared.");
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
          Ask CRAYZ
        </Badge>
        {viewingExperienceSlug ? (
          <span className="text-[11px] font-semibold text-[var(--crayz-forest)]">
            Asking about this experience
          </span>
        ) : null}
      </div>

      {conv && conv.messages.length > 0 ? (
        <div
          className="max-h-44 space-y-2 overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-3 text-xs"
          aria-label="Conversation history"
        >
          {conv.messages.slice(-5).map((msg) => (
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
          Tell us what you feel like doing...
        </label>
        <textarea
          id={compact ? "ask-crayz-drawer-input" : "ask-crayz-home-input"}
          rows={compact ? 2 : 2}
          maxLength={300}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if (!busy) {
                void handleSubmit(e as unknown as FormEvent);
              }
            }
          }}
          placeholder="e.g. Some pub activity, live music, pottery, or No trekking today..."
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

      {pendingPermanent ? (
        <div className="rounded-xl border border-[var(--crayz-forest)]/30 bg-[var(--crayz-lime)]/25 p-3 text-xs">
          <p className="font-bold text-[var(--crayz-forest)]">{pendingPermanent.summary}</p>
          <p className="mt-1 text-[var(--crayz-ink-muted)]">
            Current: {String(pendingPermanent.current_value)} → Proposed:{" "}
            {String(pendingPermanent.proposed_value)}
          </p>
          <div className="mt-2 flex gap-2">
            <Button
              type="button"
              size="sm"
              disabled={busy}
              onClick={() => void handleConfirmPermanent()}
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Confirm permanent update
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setPendingPermanent(null)}
            >
              Keep temporary
            </Button>
          </div>
        </div>
      ) : null}

      {hasTempOverrides ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-xs">
          <span className="font-medium text-[var(--crayz-forest)]">
            Session filters active (profile unchanged).
          </span>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={busy}
            onClick={() => void handleReset()}
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            Reset chat
          </Button>
        </div>
      ) : null}

      {statusNote ? (
        <p className="text-xs font-semibold text-[var(--crayz-forest)]">{statusNote}</p>
      ) : null}

      {latestPicks.length > 0 && compact ? (
        <div className="space-y-1.5 rounded-2xl border border-[var(--crayz-border)] bg-white p-3">
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Updated {latestPicks.length} picks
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
        <span className="text-xs text-[var(--crayz-ink-muted)]">
          Changes apply to this session unless you confirm saving them.
        </span>
        <Button type="submit" variant="primary" size={compact ? "sm" : "md"} disabled={busy}>
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          {busy ? "Thinking..." : "Ask CRAYZ"}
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
          Personal Experience Companion
        </div>
        <AskCrayzPanel />
      </div>
    </section>
  );
}

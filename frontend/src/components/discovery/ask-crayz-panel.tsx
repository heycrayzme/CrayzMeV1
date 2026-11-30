"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowDown,
  Check,
  Compass,
  MessageSquareText,
  RotateCcw,
  Send,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { cn } from "@/lib/cn";
import {
  askCrayzTurn,
  broadcastDiscoveryUpdate,
  confirmConversationLifecycle,
  confirmConversationPreferences,
  type DiscoveryConversationStateResponse,
  fetchActiveConversation,
  type LifecycleConfirmationPayload,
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

const ENUM_TO_NATURAL_LABEL: Record<string, string> = {
  CREATIVE_WORKSHOP: "Something creative",
  SURPRISE_ME: "Surprise me",
  SOMETHING_DIFFERENT: "Something different",
  SOMETHING_NEARBY: "Something nearby",
  NEARBY: "Something nearby",
  FREE_EXPERIENCES: "Free experiences",
  FAMILY_OUTING: "Family time",
  FAMILY_TIME: "Family time",
  ADVENTUROUS: "Something adventurous",
  ADVENTURE: "Something adventurous",
  NATURE_ESCAPE: "Nature escape",
  HERITAGE_WALK: "Heritage walk",
  FOOD_TRAIL: "Food trail",
};

/** Replace any legacy internal enum tokens in stored messages at presentation time. */
export function formatConsumerMessage(raw: string): string {
  const trimmed = raw.trim();
  if (ENUM_TO_NATURAL_LABEL[trimmed]) {
    return ENUM_TO_NATURAL_LABEL[trimmed];
  }
  let formatted = raw;
  for (const [token, label] of Object.entries(ENUM_TO_NATURAL_LABEL)) {
    if (formatted.includes(token)) {
      formatted = formatted.replaceAll(token, label);
    }
  }
  return formatted;
}

interface AskCrayzPanelProps {
  compact?: boolean;
  layout?: "default" | "workspace";
  onSubmitted?: () => void;
  displayedExperienceIds?: string[];
}

export function AskCrayzPanel({
  compact = false,
  layout = "default",
  onSubmitted,
  displayedExperienceIds = [],
}: AskCrayzPanelProps) {
  const router = useRouter();
  const pathname = usePathname() || "/";
  const { status, getFreshIdToken } = useAuth();
  const store = useDiscoveryStore();
  const [query, setQuery] = useState("");
  const [conv, setConv] = useState<DiscoveryConversationStateResponse | null>(null);
  const [localLatestPicks, setLocalLatestPicks] = useState<RecommendationCardPayload[]>([]);
  const [pendingPermanent, setPendingPermanent] = useState<PendingPermanentUpdate | null>(null);
  const [pendingLifecycle, setPendingLifecycle] = useState<LifecycleConfirmationPayload | null>(null);
  const [lifecycleOverrideDate, setLifecycleOverrideDate] = useState("");
  const [showLifecycleDateEdit, setShowLifecycleDateEdit] = useState(false);
  const [busy, setBusy] = useState(false);
  const [statusNote, setStatusNote] = useState<string | null>(null);
  const [showJumpLatest, setShowJumpLatest] = useState(false);

  const historyRef = useRef<HTMLDivElement | null>(null);
  const stickToBottomRef = useRef(true);

  const latestPicks = store ? (store.discoveryResponse?.recommendations ?? []) : localLatestPicks;
  const isWorkspace = layout === "workspace";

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
        if (active) {
          setConv(data);
          store?.setConversationMeta({
            conversationId: data.conversation_id,
            temporaryOverrides: data.temporary_overrides,
          });
        }
      } catch {
        // Non-blocking when backend is unavailable in unit tests
      }
    }
    void loadConv();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [getFreshIdToken, status]);

  // Clear local conversation state when shared store resets (e.g. logout)
  useEffect(() => {
    if (store && store.conversationId === null && store.discoveryResponse === null) {
      setConv(null);
      setPendingPermanent(null);
      setStatusNote(null);
    }
  }, [store]);

  // Scroll only the conversation container to the latest message without moving the page
  useEffect(() => {
    const el = historyRef.current;
    if (!el) return;
    if (stickToBottomRef.current) {
      el.scrollTop = el.scrollHeight;
      setShowJumpLatest(false);
    } else if (conv?.messages.length) {
      setShowJumpLatest(true);
    }
  }, [conv?.messages.length]);

  const handleHistoryScroll = () => {
    const el = historyRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    const atBottom = distanceFromBottom <= 28;
    stickToBottomRef.current = atBottom;
    if (atBottom) {
      setShowJumpLatest(false);
    }
  };

  const scrollToLatest = () => {
    const el = historyRef.current;
    if (!el) return;
    stickToBottomRef.current = true;
    el.scrollTop = el.scrollHeight;
    setShowJumpLatest(false);
  };

  const runTurn = async (messageText: string, replies: string[]) => {
    if (busy) return;
    const cleanText = messageText.trim();
    if (!cleanText && replies.length === 0) return;

    const matchedChip = QUICK_REPLIES.find((c) => replies.includes(c.id));
    const displayMessage = cleanText || matchedChip?.label || "Surprise me";

    saveDiscoveryDraft({
      raw_query: displayMessage,
      quick_replies: replies,
      budget_max_minor: matchedChip?.budget ?? null,
      available_minutes: matchedChip?.minutes ?? null,
      companion_mode: matchedChip?.companion ?? null,
      starting_city: "Bengaluru",
    });

    setBusy(true);
    setStatusNote(null);
    stickToBottomRef.current = true;
    const reqVersion = store?.beginRequest(displayMessage) ?? 0;

    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const guestDraft = status !== "authenticated" ? loadGuestOnboardingDraft() : null;
      const res = await askCrayzTurn(
        {
          message: displayMessage,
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
            label: displayMessage,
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
      setPendingLifecycle(res.lifecycle_confirmation ?? null);
      setShowLifecycleDateEdit(false);
      setLifecycleOverrideDate("");
      setQuery("");
      onSubmitted?.();
      if (pathname === "/" && res.discovery_response) {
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
    if (!query.trim()) {
      if (pathname === "/") {
        onSubmitted?.();
        router.push("/explore");
      }
      return;
    }
    await runTurn(query.trim(), []);
  };

  const handleQuickChipClick = async (chip: (typeof QUICK_REPLIES)[number]) => {
    if (busy) return;
    await runTurn(chip.label, [chip.id]);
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
      setStatusNote("Saved permanently to your profile.");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    if (!conv || busy) return;
    setBusy(true);
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const updated = await resetConversationContext(conv.conversation_id, token);
      setConv(updated);
      setPendingPermanent(null);
      setLocalLatestPicks([]);
      store?.setConversationMeta({
        conversationId: updated.conversation_id,
        temporaryOverrides: {},
      });
      broadcastDiscoveryUpdate({ temporaryOverrides: {} });
      setStatusNote("Let's start fresh with your usual preferences.");
    } finally {
      setBusy(false);
    }
  };

  const hasTempOverrides = Boolean(
    conv && Object.keys(conv.temporary_overrides ?? {}).length > 0,
  );
  const inputId = isWorkspace
    ? "ask-crayz-workspace-input"
    : compact
      ? "ask-crayz-drawer-input"
      : "ask-crayz-home-input";

  return (
    <form
      onSubmit={(e) => void handleSubmit(e)}
      className={cn(isWorkspace ? "flex h-full min-h-0 flex-col gap-3" : "space-y-4")}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Badge variant="lime">
          <MessageSquareText className="h-3.5 w-3.5" aria-hidden="true" />
          Ask CRAYZ
        </Badge>
        <div className="flex items-center gap-2">
          {viewingExperienceSlug ? (
            <span className="text-[11px] font-semibold text-[var(--crayz-forest)]">
              Asking about this experience
            </span>
          ) : null}
          {hasTempOverrides ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleReset()}
              className="inline-flex items-center gap-1 rounded-full border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-2.5 py-1 text-[11px] font-semibold text-[var(--crayz-forest)] hover:bg-[var(--crayz-lime)]/30"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              Start fresh
            </button>
          ) : null}
        </div>
      </div>

      {hasTempOverrides ? (
        <p className="text-[11px] font-medium text-[var(--crayz-ink-muted)]">
          Personalized for this outing (your saved profile stays unchanged unless you confirm).
        </p>
      ) : null}

      {conv && conv.messages.length > 0 ? (
        <div className={cn("relative", isWorkspace ? "flex-1 min-h-0 flex flex-col" : "")}>
          <div
            ref={historyRef}
            onScroll={handleHistoryScroll}
            className={cn(
              "space-y-2 overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-3 text-xs",
              isWorkspace ? "flex-1 min-h-[160px]" : "max-h-48",
            )}
            aria-label="Conversation history"
            data-testid="ask-crayz-history"
          >
            {conv.messages.map((msg) => (
              <div
                key={msg.id}
                className={cn(
                  "rounded-xl px-3 py-2 leading-relaxed",
                  msg.role === "USER"
                    ? "ml-6 bg-[var(--crayz-forest)] text-white"
                    : msg.role === "SYSTEM"
                      ? "bg-amber-50 text-amber-900"
                      : "mr-4 bg-white text-[var(--crayz-forest)] shadow-2xs",
                )}
              >
                <span className="font-bold">{msg.role === "USER" ? "You: " : "CRAYZ: "}</span>
                {formatConsumerMessage(msg.content)}
              </div>
            ))}
          </div>
          {showJumpLatest ? (
            <button
              type="button"
              onClick={scrollToLatest}
              className="absolute right-3 bottom-2 inline-flex items-center gap-1 rounded-full bg-[var(--crayz-forest)] px-2.5 py-1 text-[11px] font-semibold text-[var(--crayz-lime)] shadow"
            >
              <ArrowDown className="h-3 w-3" aria-hidden="true" />
              Latest
            </button>
          ) : null}
        </div>
      ) : isWorkspace ? (
        <div className="flex flex-1 min-h-[140px] flex-col justify-center rounded-2xl border border-dashed border-[var(--crayz-border)] bg-[var(--crayz-cream)]/40 p-4 text-xs text-[var(--crayz-ink-muted)]">
          <p className="font-semibold text-[var(--crayz-forest)]">
            Tell CRAYZ what kind of outing you&apos;re in the mood for.
          </p>
          <p className="mt-1">
            Try &ldquo;Something outdoors under ₹500&rdquo;, &ldquo;Some adventure&rdquo;, or tap a
            quick idea below.
          </p>
        </div>
      ) : null}

      {pendingLifecycle && conv ? (
        <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-xs space-y-2">
          <p className="font-bold text-emerald-950">{pendingLifecycle.prompt}</p>
          {pendingLifecycle.resolved_date_label && (
            <p className="text-emerald-800">Date: {pendingLifecycle.resolved_date_label}</p>
          )}
          {showLifecycleDateEdit && (
            <input
              type="date"
              aria-label="Change planned date"
              value={lifecycleOverrideDate}
              onChange={(e) => setLifecycleOverrideDate(e.target.value)}
              className="rounded-lg border border-emerald-300 bg-white px-2.5 py-1 text-xs"
            />
          )}
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              disabled={busy}
              onClick={async () => {
                if (!conv || !pendingLifecycle) return;
                setBusy(true);
                try {
                  const token = await getFreshIdToken();
                  if (!token) {
                    setStatusNote("Please sign in to confirm this action.");
                    return;
                  }
                  const confirmed = await confirmConversationLifecycle(
                    conv.conversation_id,
                    {
                      confirmation_token: pendingLifecycle.confirmation_token,
                      override_date: lifecycleOverrideDate || null,
                    },
                    token,
                  );
                  setPendingLifecycle(null);
                  setStatusNote(confirmed.message);
                } catch (err) {
                  setStatusNote(err instanceof Error ? err.message : "Could not confirm action.");
                } finally {
                  setBusy(false);
                }
              }}
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Confirm plan
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setShowLifecycleDateEdit((v) => !v)}
            >
              Change date
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setPendingLifecycle(null)}
            >
              Cancel
            </Button>
          </div>
        </div>
      ) : null}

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
              Save to profile
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => setPendingPermanent(null)}
            >
              Just for now
            </Button>
          </div>
        </div>
      ) : null}

      {statusNote ? (
        <p className="text-xs font-semibold text-[var(--crayz-forest)]">{statusNote}</p>
      ) : null}

      {latestPicks.length > 0 && compact && !isWorkspace ? (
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

      <div
        className="flex flex-wrap gap-1.5"
        role="group"
        aria-label="Quick-start discovery chips"
      >
        {QUICK_REPLIES.map((chip) => (
          <button
            key={chip.id}
            type="button"
            disabled={busy}
            onClick={() => void handleQuickChipClick(chip)}
            className="rounded-full border border-[var(--crayz-border)] bg-white px-2.5 py-1 text-[11px] font-semibold text-[var(--crayz-forest)] transition-colors hover:bg-[var(--crayz-cream)] disabled:opacity-50"
          >
            {chip.label}
          </button>
        ))}
      </div>

      <div className="flex items-end gap-2">
        <div className="flex-1">
          <label htmlFor={inputId} className="sr-only">
            Tell us what you feel like doing...
          </label>
          <textarea
            id={inputId}
            rows={isWorkspace || compact ? 2 : 2}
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
            placeholder="What do you feel like doing?"
            className="w-full resize-none rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm text-[var(--crayz-charcoal)] focus:border-[var(--crayz-forest)]"
          />
        </div>
        <Button
          type="submit"
          variant="primary"
          size="md"
          disabled={busy}
          aria-label="Ask CRAYZ"
          className="shrink-0"
        >
          <Send className="h-4 w-4" aria-hidden="true" />
          <span>{busy ? "..." : "Ask CRAYZ"}</span>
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

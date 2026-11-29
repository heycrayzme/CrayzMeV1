"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { Compass, MessageSquareText, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { saveDiscoveryDraft } from "@/lib/discovery/client";
import { cn } from "@/lib/cn";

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
  const [query, setQuery] = useState("");
  const [selectedReplies, setSelectedReplies] = useState<string[]>([]);

  const toggleReply = (id: string) => {
    setSelectedReplies((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleSubmit = (e: FormEvent) => {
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

    onSubmitted?.();
    router.push("/discover");
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Badge variant="lime">
          <MessageSquareText className="h-3.5 w-3.5" aria-hidden="true" />
          Ask CRAYZ · Discovery Preview
        </Badge>
        <span className="text-xs text-[var(--crayz-ink-muted)]">
          Deterministic rules · Zero LLM required
        </span>
      </div>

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
          placeholder="I have four hours this Saturday and want to explore somewhere peaceful..."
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

      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <p className="text-xs text-[var(--crayz-ink-muted)]">
          Conversational recommendations launch in Day 3; your structured constraints are saved for
          discovery.
        </p>
        <Button type="submit" variant="primary" size={compact ? "sm" : "md"}>
          <Sparkles className="h-4 w-4" aria-hidden="true" />
          Continue to Discover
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

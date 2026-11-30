"use client";

import Link from "next/link";
import { CheckCircle2, History, X } from "lucide-react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { createRetrospectiveVisit, submitVisitFeedback } from "@/lib/journeys/client";
import type { CompanionMode, ExperienceVisitRead } from "@/lib/journeys/types";

interface RetrospectiveVisitModalProps {
  open: boolean;
  onClose: () => void;
  experienceId: string;
  experienceTitle: string;
  onRecorded?: (visit: ExperienceVisitRead) => void;
}

export function RetrospectiveVisitModal({
  open,
  onClose,
  experienceId,
  experienceTitle,
  onRecorded,
}: RetrospectiveVisitModalProps) {
  const { getFreshIdToken } = useAuth();
  const todayStr = new Date().toISOString().slice(0, 10);
  const [visitDate, setVisitDate] = useState(todayStr);
  const [durationMins, setDurationMins] = useState("");
  const [companionMode, setCompanionMode] = useState<CompanionMode>("solo");
  const [notes, setNotes] = useState("");
  const [rating, setRating] = useState<number>(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedVisit, setSavedVisit] = useState<ExperienceVisitRead | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState(() => `retro-${experienceId}-${Date.now()}`);

  useEffect(() => {
    if (!open) {
      setError(null);
      setSavedVisit(null);
      setIdempotencyKey(`retro-${experienceId}-${Date.now()}`);
    }
  }, [open, experienceId]);

  if (!open) return null;

  async function handleSave() {
    if (busy) return;
    if (!visitDate || visitDate > todayStr) {
      setError("Please select a valid past or today's date (future dates are not allowed).");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      const visit = await createRetrospectiveVisit(token, {
        experience_id: experienceId,
        visited_at: `${visitDate}T12:00:00+05:30`,
        actual_duration_minutes: durationMins.trim() ? Number(durationMins) : null,
        companion_mode: companionMode,
        notes: notes.trim() || null,
        idempotency_key: idempotencyKey,
      });
      if (rating >= 1 && rating <= 5) {
        await submitVisitFeedback(token, visit.id, {
          rating,
          would_repeat_choice: rating >= 4 ? "YES" : rating === 3 ? "MAYBE" : "NO",
          skipped: false,
        }).catch(() => null);
      }
      setSavedVisit(visit);
      onRecorded?.(visit);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record retrospective visit.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3 sm:p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={`Record past visit to ${experienceTitle}`}
    >
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-white p-5 sm:p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-stone-100 pb-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-700">
              <History className="h-3.5 w-3.5" aria-hidden="true" /> Retrospective Visit
            </p>
            <h2 className="mt-1 text-lg font-extrabold text-[var(--crayz-forest)]">
              I&apos;ve already experienced {experienceTitle}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close retrospective visit modal"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {savedVisit ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-950">
              <p className="flex items-center gap-2 text-sm font-bold">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Visit recorded! Verify your visit to earn your Passport stamp.
              </p>
              <p className="mt-1 text-xs text-emerald-800">
                Retrospective visits appear in My Journey and can enter Passport verification.
              </p>
            </div>
            <div className="flex flex-wrap justify-end gap-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose}>
                Close
              </Button>
              <Link
                href="/passport"
                className="inline-flex items-center rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                Open My Passport
              </Link>
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-3.5">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Historical visit date
                <input
                  type="date"
                  max={todayStr}
                  value={visitDate}
                  onChange={(e) => setVisitDate(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>

              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Duration (minutes, optional)
                <input
                  type="number"
                  min={5}
                  max={1440}
                  value={durationMins}
                  onChange={(e) => setDurationMins(e.target.value)}
                  placeholder="e.g., 120"
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Companions (optional)
                <select
                  value={companionMode}
                  onChange={(e) => setCompanionMode(e.target.value as CompanionMode)}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                >
                  <option value="solo">Solo</option>
                  <option value="partner">Couple</option>
                  <option value="family">Family</option>
                  <option value="friends">Friends</option>
                  <option value="group">Group</option>
                </select>
              </label>

              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Optional rating (1-5)
                <select
                  value={rating}
                  onChange={(e) => setRating(Number(e.target.value))}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                >
                  <option value={0}>Skip rating</option>
                  <option value={5}>5 - Loved it</option>
                  <option value={4}>4 - Great</option>
                  <option value={3}>3 - Good</option>
                  <option value={2}>2 - Okay</option>
                  <option value={1}>1 - Not for me</option>
                </select>
              </label>
            </div>

            <label className="block text-xs font-bold text-[var(--crayz-forest)]">
              Personal notes (optional)
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                maxLength={500}
                className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
              />
            </label>

            {error && (
              <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </p>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose}>
                Cancel
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={busy}
                onClick={() => void handleSave()}
              >
                {busy ? "Recording..." : "Record past visit"}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

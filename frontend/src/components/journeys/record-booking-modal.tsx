"use client";

import { CheckCircle2, Ticket, X } from "lucide-react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { recordUserBooking } from "@/lib/journeys/client";
import type { JourneyItemRead } from "@/lib/journeys/types";

interface RecordBookingModalProps {
  open: boolean;
  onClose: () => void;
  experienceId: string;
  experienceTitle: string;
  journeyId?: string | null;
  defaultProviderName?: string | null;
  recommendationId?: string | null;
  recommendationBucket?: string | null;
  onRecorded?: (journey: JourneyItemRead) => void;
}

export function RecordBookingModal({
  open,
  onClose,
  experienceId,
  experienceTitle,
  journeyId = null,
  defaultProviderName = "",
  recommendationId = null,
  recommendationBucket = null,
  onRecorded,
}: RecordBookingModalProps) {
  const { getFreshIdToken } = useAuth();
  const [providerName, setProviderName] = useState(defaultProviderName ?? "");
  const [visitDate, setVisitDate] = useState("");
  const [visitTime, setVisitTime] = useState("Morning");
  const [participants, setParticipants] = useState("1");
  const [amountInr, setAmountInr] = useState("");
  const [bookingRef, setBookingRef] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recorded, setRecorded] = useState<JourneyItemRead | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState(() => `book-${experienceId}-${Date.now()}`);

  useEffect(() => {
    if (!open) {
      setError(null);
      setRecorded(null);
      setIdempotencyKey(`book-${experienceId}-${Date.now()}`);
    } else if (defaultProviderName && !providerName) {
      setProviderName(defaultProviderName);
    }
  }, [open, experienceId, defaultProviderName, providerName]);

  if (!open) return null;

  async function handleSubmit() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      const parsedAmount = amountInr.trim() ? Math.round(Number(amountInr) * 100) : null;
      const parsedParticipants = participants.trim() ? Number(participants) : 1;
      const res = await recordUserBooking(token, {
        experience_id: experienceId,
        journey_id: journeyId,
        planned_for: visitDate ? `${visitDate}T09:00:00+05:30` : null,
        planned_time: visitTime || null,
        provider_name: providerName.trim() || null,
        participant_count: Number.isFinite(parsedParticipants) ? parsedParticipants : 1,
        amount_minor: parsedAmount !== null && Number.isFinite(parsedAmount) ? parsedAmount : null,
        booking_reference: bookingRef.trim() || null,
        notes: notes.trim() || null,
        recommendation_id: recommendationId,
        recommendation_bucket: recommendationBucket,
        idempotency_key: idempotencyKey,
      });
      setRecorded(res);
      onRecorded?.(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record booking.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3 sm:p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={`Record booking for ${experienceTitle}`}
    >
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-white p-5 sm:p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-stone-100 pb-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-700">
              <Ticket className="h-3.5 w-3.5" aria-hidden="true" /> External Booking Record
            </p>
            <h2 className="mt-1 text-lg font-extrabold text-[var(--crayz-forest)]">
              I&apos;ve booked {experienceTitle}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close booking modal"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {recorded ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-950">
              <p className="flex items-center gap-2 text-sm font-bold">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Booking recorded by you.
              </p>
              <p className="mt-1 text-xs text-emerald-800">
                Added to My Journey as a user-confirmed external booking.
              </p>
            </div>
            <div className="flex justify-end">
              <Button type="button" variant="primary" size="sm" onClick={onClose}>
                Done
              </Button>
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-3.5">
            <p className="rounded-xl bg-[var(--crayz-cream)] px-3 py-2 text-xs text-[var(--crayz-ink-muted)]">
              Record bookings made directly with the organizer. Never enter card or payment details.
            </p>

            <label className="block text-xs font-bold text-[var(--crayz-forest)]">
              Provider / organizer (optional)
              <input
                type="text"
                value={providerName}
                onChange={(e) => setProviderName(e.target.value)}
                maxLength={200}
                className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
              />
            </label>

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Visit date
                <input
                  type="date"
                  value={visitDate}
                  onChange={(e) => setVisitDate(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Visit time
                <input
                  type="text"
                  value={visitTime}
                  onChange={(e) => setVisitTime(e.target.value)}
                  placeholder="e.g., 10:30 AM"
                  maxLength={32}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Participants
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={participants}
                  onChange={(e) => setParticipants(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Amount paid (INR, optional)
                <input
                  type="number"
                  min={0}
                  value={amountInr}
                  onChange={(e) => setAmountInr(e.target.value)}
                  placeholder="e.g., 1500"
                  className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
            </div>

            <label className="block text-xs font-bold text-[var(--crayz-forest)]">
              Private booking reference (optional)
              <input
                type="text"
                value={bookingRef}
                onChange={(e) => setBookingRef(e.target.value)}
                maxLength={120}
                placeholder="Kept private — never shown in shares or analytics"
                className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
              />
            </label>

            <label className="block text-xs font-bold text-[var(--crayz-forest)]">
              Notes (optional)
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
                onClick={() => void handleSubmit()}
              >
                {busy ? "Recording..." : "Save booking record"}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

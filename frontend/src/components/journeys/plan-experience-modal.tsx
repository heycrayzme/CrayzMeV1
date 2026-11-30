"use client";

import Link from "next/link";
import { Calendar, CheckCircle2, Clock, Compass, Users, X } from "lucide-react";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { ExperienceImage } from "@/components/ui/experience-image";
import { useAuth } from "@/hooks/use-auth";
import { planExperience } from "@/lib/journeys/client";
import type {
  CompanionMode,
  JourneyItemRead,
  TransportPreference,
} from "@/lib/journeys/types";

interface PlanExperienceModalProps {
  open: boolean;
  onClose: () => void;
  experienceId: string;
  experienceTitle: string;
  categorySlug?: string | null;
  imageUrl?: string | null;
  recommendationId?: string | null;
  recommendationBucket?: string | null;
  sourceContext?: string;
  initialDate?: string;
  initialTime?: string;
  initialCompanion?: CompanionMode;
  initialTransport?: TransportPreference;
  onPlanned?: (journey: JourneyItemRead) => void;
}

const TIME_OPTIONS = ["Morning", "Afternoon", "Evening", "Flexible", "Specific time"] as const;
const COMPANION_OPTIONS: { value: CompanionMode; label: string }[] = [
  { value: "solo", label: "Solo" },
  { value: "partner", label: "Couple" },
  { value: "family", label: "Family" },
  { value: "friends", label: "Friends" },
  { value: "group", label: "Group" },
];
const TRANSPORT_OPTIONS: { value: TransportPreference; label: string }[] = [
  { value: "car", label: "Car" },
  { value: "motorcycle", label: "Motorcycle" },
  { value: "public_transport", label: "Public transport" },
  { value: "walking", label: "Walking" },
  { value: "cycling", label: "Cycling" },
  { value: "undecided", label: "Undecided" },
];

export function PlanExperienceModal({
  open,
  onClose,
  experienceId,
  experienceTitle,
  categorySlug = null,
  imageUrl = null,
  recommendationId = null,
  recommendationBucket = null,
  sourceContext = "EXPERIENCE_DETAIL",
  initialDate = "",
  initialTime = "Flexible",
  initialCompanion = "solo",
  initialTransport = "undecided",
  onPlanned,
}: PlanExperienceModalProps) {
  const { getFreshIdToken } = useAuth();
  const [plannedDate, setPlannedDate] = useState(initialDate);
  const [timeSlot, setTimeSlot] = useState<string>(initialTime);
  const [specificTime, setSpecificTime] = useState("09:00");
  const [companionMode, setCompanionMode] = useState<CompanionMode>(initialCompanion);
  const [transportPref, setTransportPref] = useState<TransportPreference>(initialTransport);
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successJourney, setSuccessJourney] = useState<JourneyItemRead | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState(() => `plan-${experienceId}-${Date.now()}`);

  useEffect(() => {
    if (!open) {
      setError(null);
      setSuccessJourney(null);
      setIdempotencyKey(`plan-${experienceId}-${Date.now()}`);
    }
  }, [open, experienceId]);

  if (!open) return null;

  async function handleConfirm() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      const plannedForIso = plannedDate ? `${plannedDate}T09:00:00+05:30` : null;
      const resolvedTime =
        timeSlot === "Specific time" ? `Specific (${specificTime})` : timeSlot;
      const result = await planExperience(token, {
        experience_id: experienceId,
        planned_for: plannedForIso,
        planned_time: resolvedTime,
        companion_mode: companionMode,
        transport_preference: transportPref,
        notes: notes.trim() || null,
        source_context: sourceContext,
        recommendation_id: recommendationId,
        recommendation_bucket: recommendationBucket,
        idempotency_key: idempotencyKey,
      });
      setSuccessJourney(result);
      onPlanned?.(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save your plan.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3 sm:p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={`Plan ${experienceTitle}`}
    >
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-[var(--crayz-border)] bg-white p-5 sm:p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-stone-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="h-12 w-16 overflow-hidden rounded-xl border border-stone-200 shrink-0">
              <ExperienceImage
                src={imageUrl}
                alt={experienceTitle}
                categorySlug={categorySlug ?? undefined}
                width={120}
                height={90}
              />
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-emerald-700">
                I&apos;m Going!
              </p>
              <h2 className="text-lg font-extrabold text-[var(--crayz-forest)] line-clamp-2">
                {experienceTitle}
              </h2>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close planning modal"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {successJourney ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-950">
              <p className="flex items-center gap-2 text-sm font-bold">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Your CRAYZ is planned! Find it in My Journey.
              </p>
              <p className="mt-1 text-xs text-emerald-800">
                {successJourney.planned_for
                  ? `Planned for ${new Date(successJourney.planned_for).toLocaleDateString("en-IN", {
                      weekday: "short",
                      day: "numeric",
                      month: "short",
                    })}`
                  : "Flexible date"}{" "}
                · {successJourney.planned_time ?? "Flexible"}
              </p>
            </div>
            <div className="flex flex-wrap justify-end gap-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose}>
                Stay here
              </Button>
              <Link
                href="/journey"
                className="inline-flex items-center rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white hover:opacity-95"
              >
                Open My Journey
              </Link>
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                <span className="flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
                  Planned visit date (optional)
                </span>
                <input
                  type="date"
                  value={plannedDate}
                  onChange={(e) => setPlannedDate(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm text-[var(--crayz-charcoal)]"
                />
              </label>

              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                <span className="flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  Preferred time
                </span>
                <select
                  aria-label="Preferred time"
                  value={timeSlot}
                  onChange={(e) => setTimeSlot(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm text-[var(--crayz-charcoal)]"
                >
                  {TIME_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {timeSlot === "Specific time" && (
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                Specific time
                <input
                  type="time"
                  value={specificTime}
                  onChange={(e) => setSpecificTime(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm"
                />
              </label>
            )}

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                <span className="flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5" aria-hidden="true" />
                  Companions
                </span>
                <select
                  aria-label="Companions"
                  value={companionMode}
                  onChange={(e) => setCompanionMode(e.target.value as CompanionMode)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm text-[var(--crayz-charcoal)]"
                >
                  {COMPANION_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-xs font-bold text-[var(--crayz-forest)]">
                <span className="flex items-center gap-1.5">
                  <Compass className="h-3.5 w-3.5" aria-hidden="true" />
                  Transport preference
                </span>
                <select
                  aria-label="Transport preference"
                  value={transportPref}
                  onChange={(e) => setTransportPref(e.target.value as TransportPreference)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm text-[var(--crayz-charcoal)]"
                >
                  {TRANSPORT_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <label className="block text-xs font-bold text-[var(--crayz-forest)]">
              Personal notes (private, optional)
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                maxLength={500}
                placeholder="Meeting point, gear to carry, or reminders..."
                className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3 py-2 text-sm text-[var(--crayz-charcoal)]"
              />
            </label>

            {error && (
              <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </p>
            )}

            <div className="flex flex-wrap justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose}>
                Cancel
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                disabled={busy}
                onClick={() => void handleConfirm()}
              >
                {busy ? "Saving plan..." : "Confirm my plan"}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

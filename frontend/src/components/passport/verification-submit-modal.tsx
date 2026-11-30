"use client";

import { Award, Lock, Upload, X } from "lucide-react";
import { useState } from "react";

import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import type { ExperienceVisitRead } from "@/lib/journeys/types";
import {
  submitVisitVerification,
  uploadVerificationEvidence,
} from "@/lib/passport/client";
import type { VerificationMethod } from "@/lib/passport/types";

interface VerificationSubmitModalProps {
  visit: ExperienceVisitRead;
  onClose: () => void;
  onSubmitted: () => void;
}

export function VerificationSubmitModal({
  visit,
  onClose,
  onSubmitted,
}: VerificationSubmitModalProps) {
  const { getFreshIdToken } = useAuth();
  const [method, setMethod] = useState<VerificationMethod>("PHOTO_EVIDENCE");
  const [notes, setNotes] = useState("");
  const [consent, setConsent] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submittedOk, setSubmittedOk] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!consent) {
      setErrorMsg("Please confirm reviewer access consent before submitting.");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const created = await submitVisitVerification(token, visit.id, {
        verification_method: method,
        claimed_visit_date: visit.visited_at,
        user_notes: notes.trim() || null,
        consent_granted: true,
        idempotency_key: `verif-${visit.id}-${Date.now()}`,
      });
      for (const file of files.slice(0, 3)) {
        await uploadVerificationEvidence(token, created.id, file);
      }
      setSubmittedOk(true);
      onSubmitted();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not submit verification.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card
      className="border-2 border-[var(--crayz-forest)] bg-white p-5 shadow-lg"
      data-testid="verification-submit-modal"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-extrabold text-[var(--crayz-forest)]">
            <Award className="h-5 w-5" aria-hidden="true" />
            Earn your Passport stamp
          </h2>
          <p className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
            {visit.experience?.title} · Visit #{visit.visit_number}
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close verification form"
          className="rounded-lg p-1 text-[var(--crayz-ink-muted)] hover:bg-[var(--crayz-cream)]"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {submittedOk ? (
        <div className="mt-4 space-y-3">
          <p className="text-sm font-bold text-emerald-800">
            Verification submitted! Your submission is now under review.
          </p>
          <p className="text-xs text-[var(--crayz-ink-muted)]">
            You can continue exploring or planning your next CRAYZ while we review it.
          </p>
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
          >
            Done
          </button>
        </div>
      ) : (
        <form onSubmit={(e) => void handleSubmit(e)} className="mt-4 space-y-4">
          <div className="rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3 text-xs leading-relaxed text-[var(--crayz-charcoal)]">
            <p className="flex items-center gap-1.5 font-bold text-[var(--crayz-forest)]">
              <Lock className="h-3.5 w-3.5" aria-hidden="true" />
              Evidence Privacy &amp; Retention
            </p>
            <p className="mt-1">
              Evidence is reviewed only by an authorized completion reviewer, never shown publicly,
              never used for ads, and automatically removed after the 30-day post-decision window.
              Please avoid uploading ID documents, financial details, home addresses, or other
              people&apos;s identifiable faces.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-bold text-[var(--crayz-forest)]">
              Verification Method
              <select
                value={method}
                onChange={(e) => setMethod(e.target.value as VerificationMethod)}
                className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
              >
                <option value="PHOTO_EVIDENCE">Photo from experience</option>
                <option value="PARTICIPATION_RECEIPT">Ticket / booking receipt</option>
                <option value="PROVIDER_ATTESTATION">Provider confirmation</option>
                <option value="REVIEWER_ATTESTATION">Reviewer attestation</option>
              </select>
            </label>

            <label className="text-xs font-bold text-[var(--crayz-forest)]">
              Upload Evidence (up to 3 JPEG/PNG/WebP, max 5 MB)
              <span className="mt-1 flex items-center gap-2 rounded-xl border border-dashed border-[var(--crayz-forest)]/30 px-3 py-2 text-xs font-semibold text-[var(--crayz-ink-muted)]">
                <Upload className="h-4 w-4 shrink-0" aria-hidden="true" />
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  multiple
                  onChange={(e) => setFiles(Array.from(e.target.files ?? []).slice(0, 3))}
                  className="w-full text-xs"
                />
              </span>
            </label>
          </div>

          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Optional context for the reviewer..."
            className="block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
          />

          <label className="flex items-start gap-2 text-xs font-semibold text-[var(--crayz-charcoal)]">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              data-testid="verification-consent-checkbox"
            />
            <span>
              I consent to an authorized completion reviewer inspecting this evidence solely to
              verify my participation.
            </span>
          </label>

          {errorMsg ? <p className="text-xs font-semibold text-red-700">{errorMsg}</p> : null}

          <div className="flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={busy}
              data-testid="submit-verification-btn"
              className="rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white disabled:opacity-60"
            >
              {busy ? "Submitting..." : "Submit for verification"}
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-ink-muted)]"
            >
              Maybe later
            </button>
          </div>
        </form>
      )}
    </Card>
  );
}

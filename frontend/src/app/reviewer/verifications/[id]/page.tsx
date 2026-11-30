"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, CheckCircle2, HelpCircle, RotateCcw, XCircle } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  fetchReviewerEvidenceObjectUrl,
  fetchReviewerVerificationDetail,
  submitReviewerDecision,
} from "@/lib/passport/client";
import {
  type ReviewerDecision,
  type ReviewerVerificationDetail,
  verificationStatusLabel,
} from "@/lib/passport/types";

function ReviewerDetailView() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const verificationId = params?.id ?? "";
  const { status, getFreshIdToken } = useAuth();
  const [detail, setDetail] = useState<ReviewerVerificationDetail | null>(null);
  const [evidenceUrls, setEvidenceUrls] = useState<Record<string, string>>({});
  const [reasonCode, setReasonCode] = useState("VERIFIED_PARTICIPATION");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadDetail = useCallback(async () => {
    if (status !== "authenticated" || !verificationId) return;
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const data = await fetchReviewerVerificationDetail(token, verificationId);
      setDetail(data);
      const urls: Record<string, string> = {};
      for (const ev of data.evidence_items) {
        if (!ev.is_deleted) {
          urls[ev.id] = await fetchReviewerEvidenceObjectUrl(token, verificationId, ev.id);
        }
      }
      setEvidenceUrls(urls);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load verification.");
    }
  }, [getFreshIdToken, status, verificationId]);

  useEffect(() => {
    void loadDetail();
  }, [loadDetail]);

  useEffect(() => {
    return () => {
      Object.values(evidenceUrls).forEach((u) => URL.revokeObjectURL(u));
    };
  }, [evidenceUrls]);

  async function handleDecision(decision: ReviewerDecision) {
    if (!reasonCode.trim() || reasonCode.trim().length < 3) {
      setErrorMsg("Provide a meaningful decision reason code (min 3 characters).");
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const updated = await submitReviewerDecision(token, verificationId, {
        decision,
        decision_reason_code: reasonCode.trim(),
        reviewer_notes: notes.trim() || null,
      });
      setDetail(updated);
      if (decision === "RETURN_FOR_REASSIGNMENT") {
        router.push("/reviewer/verifications");
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Decision failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <Link
        href="/reviewer/verifications"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-[var(--crayz-forest)] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Verification Queue
      </Link>

      {errorMsg ? (
        <Card className="border border-red-200 bg-red-50 p-4 text-sm text-red-900">
          {errorMsg}
        </Card>
      ) : null}

      {detail ? (
        <Card className="space-y-5 border border-[var(--crayz-forest)]/15 bg-white p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="font-mono text-xs font-bold text-[var(--crayz-ink-muted)]">
                Request {detail.id} · Submitter {detail.pseudonymous_submitter_ref}
              </p>
              <h1 className="mt-1 text-xl font-extrabold text-[var(--crayz-forest)]">
                {detail.experience_title}
              </h1>
              <p className="text-xs text-[var(--crayz-ink-muted)]">
                Claimed Date:{" "}
                {new Date(detail.claimed_visit_date).toLocaleDateString("en-IN", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                })}{" "}
                · Method: {detail.verification_method.replace(/_/g, " ").toLowerCase()}
              </p>
            </div>
            <Badge variant="lime">{verificationStatusLabel(detail.status)}</Badge>
          </div>

          {detail.user_notes ? (
            <div className="rounded-xl bg-[var(--crayz-cream)] p-3 text-xs text-[var(--crayz-charcoal)]">
              <span className="font-bold text-[var(--crayz-forest)]">Submitter note:</span>{" "}
              {detail.user_notes}
            </div>
          ) : null}

          {/* Authenticated Private Evidence */}
          <div className="space-y-2">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
              Submitted Evidence ({detail.evidence_items.length})
            </h2>
            {detail.evidence_items.length === 0 ? (
              <p className="text-xs text-[var(--crayz-ink-muted)]">
                No image evidence attached to this submission.
              </p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-3">
                {detail.evidence_items.map((ev) => (
                  <div
                    key={ev.id}
                    className="overflow-hidden rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-2"
                  >
                    {evidenceUrls[ev.id] ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={evidenceUrls[ev.id]}
                        alt="Submitted verification evidence"
                        className="h-44 w-full rounded-lg object-cover"
                      />
                    ) : (
                      <div className="flex h-44 items-center justify-center text-xs text-[var(--crayz-ink-muted)]">
                        Loading evidence...
                      </div>
                    )}
                    <p className="mt-1 text-[11px] text-[var(--crayz-ink-muted)]">
                      {ev.mime_type} · {ev.width}×{ev.height}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Decision Controls */}
          <div className="space-y-3 border-t border-[var(--crayz-forest)]/15 pt-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="text-xs font-bold text-[var(--crayz-forest)]">
                Decision Reason Code
                <input
                  type="text"
                  value={reasonCode}
                  onChange={(e) => setReasonCode(e.target.value)}
                  className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                />
              </label>
              <label className="text-xs font-bold text-[var(--crayz-forest)]">
                Internal Reviewer Notes (optional)
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  className="mt-1 block w-full rounded-xl border border-[var(--crayz-forest)]/20 px-3 py-2 text-sm"
                />
              </label>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleDecision("APPROVE")}
                data-testid="reviewer-approve-btn"
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                Approve
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleDecision("NEEDS_INFORMATION")}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--crayz-forest)]/25 px-4 py-2 text-xs font-bold text-[var(--crayz-forest)]"
              >
                <HelpCircle className="h-4 w-4" aria-hidden="true" />
                Request Info
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleDecision("REJECT")}
                data-testid="reviewer-reject-btn"
                className="inline-flex items-center gap-1.5 rounded-xl border border-red-300 bg-red-50 px-4 py-2 text-xs font-bold text-red-900"
              >
                <XCircle className="h-4 w-4" aria-hidden="true" />
                Reject
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleDecision("RETURN_FOR_REASSIGNMENT")}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--crayz-forest)]/20 px-4 py-2 text-xs font-bold text-[var(--crayz-ink-muted)]"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                Return for Reassignment
              </button>
            </div>
          </div>
        </Card>
      ) : null}
    </div>
  );
}

export default function ReviewerVerificationDetailPage() {
  return (
    <ProtectedRoute>
      <ReviewerDetailView />
    </ProtectedRoute>
  );
}

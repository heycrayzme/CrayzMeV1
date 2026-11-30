"use client";

import Link from "next/link";
import { ClipboardCheck, Shield } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { fetchReviewerQueue } from "@/lib/passport/client";
import {
  type ReviewerVerificationQueueItem,
  verificationStatusLabel,
} from "@/lib/passport/types";

function ReviewerQueueView() {
  const { status, getFreshIdToken } = useAuth();
  const [items, setItems] = useState<ReviewerVerificationQueueItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    if (status !== "authenticated") return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const data = await fetchReviewerQueue(token);
      setItems(data);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Completion reviewer access required.",
      );
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken, status]);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--crayz-forest)]/15 bg-white p-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-extrabold text-[var(--crayz-forest)]">
              Completion Verification Queue
            </h1>
            <Badge variant="outline" className="gap-1 text-xs">
              <Shield className="h-3 w-3" aria-hidden="true" />
              Assigned Only
            </Badge>
          </div>
          <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
            Least-privilege reviewer workspace. Only submissions explicitly assigned to you appear
            here.
          </p>
        </div>
      </div>

      {errorMsg ? (
        <Card className="border border-red-200 bg-red-50 p-4 text-sm text-red-900">
          {errorMsg}
        </Card>
      ) : null}

      {loading ? (
        <p className="text-sm text-[var(--crayz-ink-muted)]">Loading assigned queue...</p>
      ) : items.length === 0 ? (
        <Card className="p-6 text-center text-sm text-[var(--crayz-ink-muted)]">
          No verification requests are currently assigned to you.
        </Card>
      ) : (
        <div className="space-y-3" data-testid="reviewer-queue-list">
          {items.map((item) => (
            <Card
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 border border-[var(--crayz-forest)]/15 bg-white p-4"
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold text-[var(--crayz-ink-muted)]">
                    {item.pseudonymous_submitter_ref}
                  </span>
                  <Badge variant="outline">{verificationStatusLabel(item.status)}</Badge>
                  {item.suspicious_reason_code ? (
                    <Badge variant="lime">{item.suspicious_reason_code}</Badge>
                  ) : null}
                </div>
                <p className="text-sm font-extrabold text-[var(--crayz-forest)]">
                  {item.experience_title}
                </p>
                <p className="text-xs text-[var(--crayz-ink-muted)]">
                  Claimed:{" "}
                  {new Date(item.claimed_visit_date).toLocaleDateString("en-IN", {
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                  })}{" "}
                  · Method: {item.verification_method.replace(/_/g, " ").toLowerCase()} ·{" "}
                  {item.evidence_count} evidence file(s)
                </p>
              </div>
              <Link
                href={`/reviewer/verifications/${encodeURIComponent(item.id)}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                <ClipboardCheck className="h-4 w-4" aria-hidden="true" />
                Review
              </Link>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ReviewerVerificationsPage() {
  return (
    <ProtectedRoute>
      <ReviewerQueueView />
    </ProtectedRoute>
  );
}

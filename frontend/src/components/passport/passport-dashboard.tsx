"use client";

import Link from "next/link";
import {
  Award,
  CheckCircle2,
  Clock,
  Compass,
  Lock,
  Repeat,
  RotateCcw,
  Share2,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StampArtwork } from "@/components/passport/stamp-artwork";
import { PassportInnovationsPanel } from "@/components/passport/passport-innovations-panel";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  fetchMyPassport,
  fetchStampDetail,
  withdrawVerification,
} from "@/lib/passport/client";
import {
  type PassportDashboardResponse,
  type PassportStampDetailResponse,
  verificationStatusLabel,
} from "@/lib/passport/types";

export function PassportDashboard() {
  const { status, user, getFreshIdToken } = useAuth();
  const [passport, setPassport] = useState<PassportDashboardResponse | null>(null);
  const [selectedStamp, setSelectedStamp] = useState<PassportStampDetailResponse | null>(null);
  const [shareStampId, setShareStampId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadPassport = useCallback(async () => {
    if (status !== "authenticated") return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const data = await fetchMyPassport(token);
      setPassport(data);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load your CRAYZ Passport.");
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken, status]);

  useEffect(() => {
    void loadPassport();
  }, [loadPassport]);

  async function handleOpenStamp(stampId: string) {
    try {
      const token = await getFreshIdToken();
      const detail = await fetchStampDetail(token, stampId);
      setSelectedStamp(detail);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load stamp details.");
    }
  }

  async function handleWithdraw(verificationId: string) {
    try {
      const token = await getFreshIdToken();
      await withdrawVerification(token, verificationId);
      await loadPassport();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not withdraw verification.");
    }
  }

  if (loading && !passport) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10">
        <p className="text-sm font-semibold text-[var(--crayz-ink-muted)]">
          Opening your private CRAYZ Passport...
        </p>
      </div>
    );
  }

  const explorerSince = passport?.explorer_since
    ? new Date(passport.explorer_since).toLocaleDateString("en-IN", {
        month: "short",
        year: "numeric",
      })
    : "2026";

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      {/* Passport Cover */}
      <div className="rounded-3xl border-2 border-[var(--crayz-forest)] bg-[var(--crayz-forest)] p-6 text-white shadow-md sm:p-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-white/10 px-3 py-1 text-xs font-bold">
              <Lock className="h-3.5 w-3.5 text-[#9be15d]" aria-hidden="true" />
              Private Digital Passport
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
              {user?.display_name ? `${user.display_name}'s CRAYZ Passport` : "CRAYZ Passport"}
            </h1>
            <p className="text-xs text-white/80 sm:text-sm">
              Explorer since {explorerSince} · Independently verified real-world experiences.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-3 text-center">
            <div className="rounded-2xl bg-white/10 px-4 py-3">
              <p className="text-xl font-extrabold text-[#9be15d]" data-testid="passport-stamps-count">
                {passport?.active_stamps_count ?? 0}
              </p>
              <p className="text-[11px] font-semibold text-white/80">Unique Stamps</p>
            </div>
            <div className="rounded-2xl bg-white/10 px-4 py-3">
              <p className="text-xl font-extrabold text-white" data-testid="passport-verified-count">
                {passport?.total_verified_visits ?? 0}
              </p>
              <p className="text-[11px] font-semibold text-white/80">Verified Visits</p>
            </div>
            <div className="rounded-2xl bg-white/10 px-4 py-3">
              <p className="text-xl font-extrabold text-white">
                {passport?.categories_explored.length ?? 0}
              </p>
              <p className="text-[11px] font-semibold text-white/80">Categories</p>
            </div>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-white/75">
          <p>{passport?.private_notice}</p>
          <Link
            href="/profile#progression"
            className="inline-flex items-center gap-1 font-semibold text-[var(--crayz-lime)] underline-offset-2 hover:underline"
          >
            <Award className="h-3.5 w-3.5" aria-hidden="true" />
            View Explorer Level & Achievements
          </Link>
        </div>
      </div>

      {errorMsg ? (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
          {errorMsg}
        </div>
      ) : null}

      {/* Stamp Detail Dialog */}
      {selectedStamp ? (
        <Card
          className="border-2 border-[var(--crayz-forest)] bg-white p-6 shadow-lg"
          data-testid="passport-stamp-detail"
        >
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-center gap-4">
              <StampArtwork
                categorySlug={selectedStamp.stamp.category_slug}
                categoryName={selectedStamp.stamp.category_name}
                title={selectedStamp.stamp.experience_title}
                stampCode={selectedStamp.stamp.stamp_code}
                verifiedVisitCount={selectedStamp.stamp.verified_visit_count}
                status={selectedStamp.stamp.status}
                size="lg"
              />
              <div>
                <Badge variant={selectedStamp.stamp.status === "ACTIVE" ? "lime" : "outline"}>
                  {selectedStamp.stamp.status === "ACTIVE" ? "Verified by CRAYZME" : "Revoked"}
                </Badge>
                <h2 className="mt-1 text-xl font-extrabold text-[var(--crayz-forest)]">
                  {selectedStamp.stamp.experience_title}
                </h2>
                <p className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
                  {selectedStamp.stamp.category_name}
                  {selectedStamp.experience_locality ? ` · ${selectedStamp.experience_locality}` : ""}
                </p>
                <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                  First verified:{" "}
                  {selectedStamp.stamp.first_verified_at
                    ? new Date(selectedStamp.stamp.first_verified_at).toLocaleDateString("en-IN", {
                        day: "numeric",
                        month: "short",
                        year: "numeric",
                      })
                    : "—"}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setShareStampId(selectedStamp.stamp.id)}
              className="mr-2 inline-flex items-center gap-1.5 rounded-lg border border-[var(--crayz-forest)]/25 px-3 py-1.5 text-xs font-semibold text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]"
            >
              <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
              Share Stamp
            </button>
            <button
              type="button"
              onClick={() => setSelectedStamp(null)}
              aria-label="Close stamp detail"
              className="rounded-lg p-1 text-[var(--crayz-ink-muted)] hover:bg-[var(--crayz-cream)]"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl bg-[var(--crayz-cream)] p-3 text-xs">
              <p className="font-bold text-[var(--crayz-forest)]">Total Completed Visits</p>
              <p className="mt-0.5 text-lg font-extrabold">{selectedStamp.total_completed_visits}</p>
            </div>
            <div className="rounded-xl bg-[var(--crayz-cream)] p-3 text-xs">
              <p className="font-bold text-[var(--crayz-forest)]">Verified Visits</p>
              <p className="mt-0.5 text-lg font-extrabold">
                {selectedStamp.stamp.verified_visit_count}
              </p>
            </div>
            <div className="rounded-xl bg-[var(--crayz-cream)] p-3 text-xs">
              <p className="font-bold text-[var(--crayz-forest)]">Stamp Code</p>
              <p className="mt-0.5 font-mono text-xs font-bold">
                {selectedStamp.stamp.stamp_code}
              </p>
            </div>
          </div>

          {selectedStamp.verified_visits.length > 0 ? (
            <div className="mt-4 space-y-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
                Verified Visit History
              </h3>
              {selectedStamp.verified_visits.map((v) => (
                <div
                  key={v.visit_id}
                  className="flex items-center justify-between rounded-xl border border-[var(--crayz-forest)]/15 px-3 py-2 text-xs"
                >
                  <span className="font-bold text-[var(--crayz-forest)]">
                    Visit #{v.visit_number} ·{" "}
                    {new Date(v.visited_at).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                      year: "numeric",
                    })}
                  </span>
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Verified
                  </span>
                </div>
              ))}
            </div>
          ) : null}

          {selectedStamp.can_revisit && selectedStamp.stamp.experience_slug ? (
            <div className="mt-4 flex gap-2">
              <Link
                href={`/experiences/${encodeURIComponent(selectedStamp.stamp.experience_slug)}`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--crayz-forest)] px-4 py-2 text-xs font-bold text-white"
              >
                <Repeat className="h-3.5 w-3.5" aria-hidden="true" />
                Experience it again
              </Link>
            </div>
          ) : null}
        </Card>
      ) : null}

      {/* Stamp Collection OR Encouraging Empty State */}
      {passport && passport.stamps.length > 0 ? (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-lg font-extrabold text-[var(--crayz-forest)]">
              <Award className="h-5 w-5" aria-hidden="true" />
              Your Stamp Collection ({passport.stamps.length})
            </h2>
            <Link href="/journey" className="text-xs font-bold text-[var(--crayz-forest)] underline">
              Verify more visits in My Journey
            </Link>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" data-testid="passport-stamps-grid">
            {passport.stamps.map((stamp) => (
              <button
                key={stamp.id}
                type="button"
                onClick={() => void handleOpenStamp(stamp.id)}
                data-testid={`passport-stamp-card-${stamp.id}`}
                className="flex items-center gap-4 rounded-2xl border border-[var(--crayz-forest)]/15 bg-white p-4 text-left shadow-xs transition hover:border-[var(--crayz-forest)] hover:shadow-md"
              >
                <StampArtwork
                  categorySlug={stamp.category_slug}
                  categoryName={stamp.category_name}
                  title={stamp.experience_title}
                  stampCode={stamp.stamp_code}
                  verifiedVisitCount={stamp.verified_visit_count}
                  status={stamp.status}
                  size="md"
                />
                <div className="min-w-0 flex-1 space-y-1">
                  <p className="truncate text-sm font-extrabold text-[var(--crayz-forest)]">
                    {stamp.experience_title}
                  </p>
                  <p className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
                    {stamp.category_name}
                  </p>
                  <p className="text-[11px] text-[var(--crayz-ink-muted)]">
                    {stamp.verified_visit_count} verified visit
                    {stamp.verified_visit_count === 1 ? "" : "s"}
                  </p>
                </div>
              </button>
            ))}
          </div>
        </section>
      ) : (
        <Card
          className="space-y-4 border border-[var(--crayz-forest)]/15 bg-white p-8 text-center"
          data-testid="passport-empty-state"
        >
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--crayz-cream)] text-[var(--crayz-forest)]">
            <ShieldCheck className="h-7 w-7" aria-hidden="true" />
          </div>
          <h2 className="text-xl font-extrabold text-[var(--crayz-forest)]">
            Your Passport is waiting for your first CRAYZ.
          </h2>
          <p className="mx-auto max-w-md text-sm text-[var(--crayz-ink-muted)]">
            Complete an experience in My Journey and submit quick verification to earn your first
            lifetime stamp. Self-reported visits stay private in My Journey until verified.
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <Link
              href="/explore"
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--crayz-forest)] px-4 py-2.5 text-xs font-bold text-white"
            >
              <Sparkles className="h-4 w-4" aria-hidden="true" />
              Discover my next CRAYZ
            </Link>
            <Link
              href="/journey"
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--crayz-forest)]/25 bg-white px-4 py-2.5 text-xs font-bold text-[var(--crayz-forest)]"
            >
              <Compass className="h-4 w-4" aria-hidden="true" />
              View completed experiences
            </Link>
          </div>
        </Card>
      )}

      {/* Pending Verifications */}
      {passport && passport.pending_verifications.length > 0 ? (
        <Card className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-5">
          <h2 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
            <Clock className="h-4 w-4" aria-hidden="true" />
            Pending Verification Requests ({passport.pending_verifications.length})
          </h2>
          <div className="space-y-2.5">
            {passport.pending_verifications.map((req) => (
              <div
                key={req.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-3.5"
              >
                <div>
                  <p className="text-sm font-bold text-[var(--crayz-forest)]">
                    {req.experience_title ?? "CRAYZ Experience"}
                  </p>
                  <p className="text-xs text-[var(--crayz-ink-muted)]">
                    {verificationStatusLabel(req.status)} · Submitted{" "}
                    {new Date(req.submitted_at).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                    })}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => void handleWithdraw(req.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-[var(--crayz-forest)]/20 bg-white px-3 py-1.5 text-xs font-bold text-[var(--crayz-ink-muted)]"
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                  Withdraw
                </button>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
      <PassportInnovationsPanel />
      <SharePreviewModal
        open={Boolean(shareStampId)}
        onClose={() => setShareStampId(null)}
        shareType="PASSPORT_STAMP"
        sourceId={shareStampId}
        titleLabel="Share Verified Passport Stamp"
      />
    </div>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import { Award, Copy, ExternalLink, Link2, Share2, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  createMyReferral,
  listMyReferrals,
  listMyShares,
  revokeMyReferral,
  revokeMyShare,
} from "@/lib/sharing/client";
import type {
  ReferralCreatedResponse,
  ReferralLinkRead,
  ShareSummaryRead,
} from "@/lib/sharing/types";

interface MySharedCardsPanelProps {
  hasFoundingExplorer?: boolean;
  onShareFoundingExplorer?: () => void;
}

export function MySharedCardsPanel({
  hasFoundingExplorer = false,
  onShareFoundingExplorer,
}: MySharedCardsPanelProps) {
  const { getFreshIdToken } = useAuth();
  const [shares, setShares] = useState<ShareSummaryRead[]>([]);
  const [referrals, setReferrals] = useState<ReferralLinkRead[]>([]);
  const [latestReferral, setLatestReferral] = useState<ReferralCreatedResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      const [sList, rList] = await Promise.all([listMyShares(token), listMyReferrals(token)]);
      setShares(sList);
      setReferrals(rList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load shared cards.");
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleRevokeShare(id: string) {
    setBusyId(id);
    try {
      const token = await getFreshIdToken();
      const updated = await revokeMyShare(token, id);
      setShares((prev) => prev.map((s) => (s.id === id ? updated : s)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not revoke share.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCreateReferral() {
    setBusyId("create-referral");
    setError(null);
    try {
      const token = await getFreshIdToken();
      const created = await createMyReferral(token);
      setLatestReferral(created);
      setReferrals((prev) => [created, ...prev]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create referral link.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleRevokeReferral(id: string) {
    setBusyId(id);
    try {
      const token = await getFreshIdToken();
      const updated = await revokeMyReferral(token, id);
      setReferrals((prev) => prev.map((r) => (r.id === id ? updated : r)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not revoke referral.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6">
      {hasFoundingExplorer && (
        <Card className="border-amber-200 bg-amber-50/70 p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="rounded-xl bg-amber-100 p-2.5 text-amber-800">
                <Award className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-amber-800">
                  Founding Explorer
                </p>
                <h3 className="text-base font-bold text-stone-900">
                  Early Bengaluru Explorer Recognition
                </h3>
                <p className="text-xs text-stone-600">
                  Private by default. Share your Founding Explorer card only when you choose.
                </p>
              </div>
            </div>
            {onShareFoundingExplorer && (
              <Button type="button" size="sm" variant="outline" onClick={onShareFoundingExplorer}>
                <Share2 className="mr-1.5 h-3.5 w-3.5" />
                Share Badge
              </Button>
            )}
          </div>
        </Card>
      )}

      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-bold text-stone-900">My Shared Cards</h3>
            <p className="text-xs text-stone-500">
              Only cards you explicitly consented to publish appear here. Revoke any link anytime.
              Previously downloaded or externally forwarded copies cannot be remotely recalled.
            </p>
          </div>
        </div>

        {loading ? (
          <p className="mt-4 text-sm text-stone-500">Loading shared cards...</p>
        ) : shares.length === 0 ? (
          <p className="mt-4 rounded-xl bg-stone-50 p-4 text-sm text-stone-600">
            You have no shared cards yet. Your Passport, Journey, and Personality remain private.
          </p>
        ) : (
          <div className="mt-4 space-y-3">
            {shares.map((share) => {
              const title = String(
                share.public_payload.personality_name ??
                  share.public_payload.achievement_title ??
                  share.public_payload.badge_title ??
                  share.public_payload.title ??
                  share.public_payload.display_name ??
                  share.share_type.replaceAll("_", " "),
              );
              const subtitle = share.public_payload.tagline ??
                share.public_payload.short_description ??
                share.public_payload.description ??
                share.public_payload.subtitle;
              return (
                <div
                  key={share.id}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-stone-200 p-3.5"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-stone-900 break-words">
                        {title}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          share.status === "ACTIVE"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-stone-200 text-stone-700"
                        }`}
                      >
                        {share.status}
                      </span>
                    </div>
                    {typeof subtitle === "string" && subtitle.length > 0 && (
                      <p className="mt-0.5 text-xs text-stone-600 line-clamp-1">{subtitle}</p>
                    )}
                    <p className="mt-1 text-xs text-stone-500">
                      {share.share_type.replaceAll("_", " ")} • Created{" "}
                      {new Date(share.created_at).toLocaleDateString()} • Expires{" "}
                      {new Date(share.expires_at).toLocaleDateString()}
                    </p>
                  </div>
                  {share.status === "ACTIVE" && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={busyId === share.id}
                      onClick={() => void handleRevokeShare(share.id)}
                    >
                      <Trash2 className="mr-1.5 h-3.5 w-3.5" />
                      Revoke
                    </Button>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>

      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-bold text-stone-900">Invite Friends to CRAYZME</h3>
            <p className="text-xs text-stone-500">
              Create a personal referral link. No XP or cash incentives—just real-world discovery.
            </p>
          </div>
          <Button
            type="button"
            size="sm"
            disabled={busyId === "create-referral"}
            onClick={() => void handleCreateReferral()}
          >
            <Link2 className="mr-1.5 h-3.5 w-3.5" />
            New Referral Link
          </Button>
        </div>

        {latestReferral && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 space-y-2">
            <p className="text-xs font-semibold text-emerald-900">Your new referral link</p>
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="text"
                readOnly
                value={latestReferral.referral_url}
                className="flex-1 rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs"
              />
              <Button
                type="button"
                size="sm"
                variant="outline"
                onClick={() => void navigator.clipboard.writeText(latestReferral.referral_url)}
              >
                <Copy className="mr-1.5 h-3.5 w-3.5" /> Copy
              </Button>
              <a
                href={`https://wa.me/?text=${encodeURIComponent(
                  `Discover Bengaluru experiences beyond routine with CRAYZME: ${latestReferral.referral_url}`,
                )}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700"
              >
                WhatsApp <ExternalLink className="ml-1.5 h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        )}

        {referrals.length > 0 && (
          <div className="mt-4 space-y-2.5">
            {referrals.map((ref) => (
              <div
                key={ref.id}
                className="flex items-center justify-between rounded-xl border border-stone-200 px-3.5 py-2.5 text-xs"
              >
                <div>
                  <span className="font-semibold text-stone-900">Code …{ref.code_hint}</span>
                  <span className="ml-2 text-stone-500">({ref.status})</span>
                </div>
                {ref.status === "ACTIVE" && (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={busyId === ref.id}
                    onClick={() => void handleRevokeReferral(ref.id)}
                  >
                    Revoke
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}

        {error && (
          <p role="alert" className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {error}
          </p>
        )}
      </Card>
    </div>
  );
}

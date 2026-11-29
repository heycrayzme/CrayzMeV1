"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ExperienceImage } from "@/components/ui/experience-image";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import {
  addAdminSource,
  type AdminExperienceDetail,
  fetchAdminExperienceDetail,
  patchAdminMedia,
  publishAdminExperience,
  submitAdminReviewDecision,
  suspendAdminExperience,
  uploadAdminMedia,
} from "@/lib/admin/client";

export default function AdminExperienceDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { status, getFreshIdToken } = useAuth();
  const [detail, setDetail] = useState<AdminExperienceDetail | null>(null);
  const [sourceTitle, setSourceTitle] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [reviewReason, setReviewReason] = useState("");
  const [mediaFile, setMediaFile] = useState<File | null>(null);
  const [mediaAlt, setMediaAlt] = useState("");
  const [mediaCreator, setMediaCreator] = useState("");
  const [mediaLicense, setMediaLicense] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (status !== "authenticated" || !id) return;
    try {
      const token = await getFreshIdToken();
      if (!token) return;
      setDetail(await fetchAdminExperienceDetail(token, id));
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not load experience.");
    }
  }, [getFreshIdToken, id, status]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAction = async (fn: (token: string) => Promise<AdminExperienceDetail>) => {
    setBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      if (!token) throw new Error("Missing token");
      setDetail(await fn(token));
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Action failed.");
    } finally {
      setBusy(false);
    }
  };

  if (!detail) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10">
        <Link href="/admin/experiences" className="text-sm font-semibold text-[var(--crayz-forest)]">
          ← Back to Admin Catalogue
        </Link>
        {error ? <p className="mt-4 text-sm font-semibold text-red-700">{error}</p> : <p className="mt-4 text-sm">Loading...</p>}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-10">
      <Link href="/admin/experiences" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Admin Catalogue
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[var(--crayz-forest)]">{detail.title}</h1>
          <p className="text-xs text-[var(--crayz-ink-muted)]">/{detail.slug} · {detail.locality ?? detail.city}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Badge variant={detail.publication_status === "PUBLISHED" ? "lime" : "outline"}>{detail.publication_status}</Badge>
          <Badge variant="outline">{detail.verification_status}</Badge>
          <Badge variant="outline">Risk: {detail.risk_level}</Badge>
        </div>
      </div>

      {error ? <Card className="border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</Card> : null}

      {detail.publication_blockers.length > 0 ? (
        <Card className="border-amber-200 bg-amber-50 p-4">
          <p className="text-xs font-bold uppercase text-amber-900">Publication Blockers</p>
          <ul className="mt-1 list-disc pl-5 text-xs text-amber-950">
            {detail.publication_blockers.map((b) => (
              <li key={b}>{b}</li>
            ))}
          </ul>
        </Card>
      ) : null}

      <Card className="space-y-3 p-5">
        <h2 className="text-base font-bold text-[var(--crayz-forest)]">Verification Sources ({detail.sources.length})</h2>
        {detail.sources.map((s) => (
          <div key={s.id} className="rounded-lg border border-[var(--crayz-border)] p-3 text-xs">
            <span className="font-bold">{s.source_title}</span> ({s.source_type})
            {s.source_url ? <p className="text-[var(--crayz-ink-muted)]">{s.source_url}</p> : null}
          </div>
        ))}
        <div className="grid gap-2 pt-2 sm:grid-cols-3">
          <input
            placeholder="Source title"
            value={sourceTitle}
            onChange={(e) => setSourceTitle(e.target.value)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <input
            placeholder="https://official-source..."
            value={sourceUrl}
            onChange={(e) => setSourceUrl(e.target.value)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <Button
            size="sm"
            variant="secondary"
            disabled={busy || !sourceTitle.trim()}
            onClick={() =>
              void handleAction((token) =>
                addAdminSource(token, detail.id, {
                  source_type: "OFFICIAL_SITE",
                  source_title: sourceTitle.trim(),
                  source_url: sourceUrl.trim() || undefined,
                  verified_at: new Date().toISOString(),
                }),
              )
            }
          >
            Add Verified Source
          </Button>
        </div>
      </Card>

      <Card className="space-y-3 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-[var(--crayz-forest)]">
            Media Assets ({detail.media_items?.length ?? 0})
          </h2>
          {!detail.media_items || detail.media_items.length === 0 ? (
            <Badge variant="outline" className="border-amber-300 text-amber-800">
              Missing cover media
            </Badge>
          ) : null}
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          {(detail.media_items ?? []).map((m) => (
            <div
              key={m.id}
              className="space-y-2 rounded-xl border border-[var(--crayz-border)] p-3 text-xs"
            >
              <ExperienceImage
                src={m.url}
                alt={m.alt_text}
                mediaType={m.media_type}
                width={m.width}
                height={m.height}
                showKindBadge
              />
              <div className="flex flex-wrap items-center justify-between gap-1">
                <span className="font-semibold text-[var(--crayz-forest)]">
                  {m.is_primary ? "Cover Image" : "Gallery Asset"}
                </span>
                <span className="text-[11px] text-[var(--crayz-ink-muted)]">
                  {m.license_name ?? "No licence recorded"}
                </span>
              </div>
              <p className="text-[var(--crayz-ink-muted)]">{m.alt_text}</p>
              {!m.is_primary ? (
                <Button
                  size="sm"
                  variant="outline"
                  disabled={busy}
                  onClick={() =>
                    void handleAction((token) =>
                      patchAdminMedia(token, detail.id, m.id, { is_primary: true }),
                    )
                  }
                >
                  Set as Cover
                </Button>
              ) : null}
            </div>
          ))}
        </div>
        <div className="grid gap-2 border-t border-[var(--crayz-border)] pt-3 sm:grid-cols-2">
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={(e) => setMediaFile(e.target.files?.[0] ?? null)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <input
            placeholder="Alternative text (required, min 3 chars)"
            value={mediaAlt}
            onChange={(e) => setMediaAlt(e.target.value)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <input
            placeholder="Creator / photographer name"
            value={mediaCreator}
            onChange={(e) => setMediaCreator(e.target.value)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <input
            placeholder="Licence (e.g. CC BY 4.0 / Owned)"
            value={mediaLicense}
            onChange={(e) => setMediaLicense(e.target.value)}
            className="rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-xs"
          />
          <Button
            size="sm"
            variant="secondary"
            disabled={busy || !mediaFile || mediaAlt.trim().length < 3}
            onClick={() => {
              if (!mediaFile) return;
              const fd = new FormData();
              fd.append("file", mediaFile);
              fd.append("alt_text", mediaAlt.trim());
              if (mediaCreator.trim()) fd.append("creator_name", mediaCreator.trim());
              if (mediaLicense.trim()) fd.append("license_name", mediaLicense.trim());
              fd.append("is_primary", "true");
              void handleAction(async (token) => {
                const updated = await uploadAdminMedia(token, detail.id, fd);
                setMediaFile(null);
                setMediaAlt("");
                setMediaCreator("");
                setMediaLicense("");
                return updated;
              });
            }}
          >
            Upload Cover Image
          </Button>
        </div>
      </Card>

      <Card className="space-y-3 p-5">
        <h2 className="text-base font-bold text-[var(--crayz-forest)]">Review &amp; Publication Decision</h2>
        <input
          placeholder="Decision reason (required, min 5 chars)"
          value={reviewReason}
          onChange={(e) => setReviewReason(e.target.value)}
          className="w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm"
        />
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            disabled={busy || reviewReason.trim().length < 5}
            onClick={() =>
              void handleAction((token) =>
                submitAdminReviewDecision(token, detail.id, {
                  decision: "APPROVE_VERIFY",
                  reason: reviewReason.trim(),
                }),
              )
            }
          >
            Approve &amp; Verify
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={busy || reviewReason.trim().length < 5}
            onClick={() =>
              void handleAction((token) => publishAdminExperience(token, detail.id, reviewReason.trim()))
            }
          >
            Publish
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={busy || reviewReason.trim().length < 5}
            onClick={() =>
              void handleAction((token) =>
                submitAdminReviewDecision(token, detail.id, {
                  decision: "REQUEST_CHANGES",
                  reason: reviewReason.trim(),
                }),
              )
            }
          >
            Request Changes
          </Button>
          <Button
            size="sm"
            variant="outline"
            className="border-red-300 text-red-700 hover:bg-red-50"
            disabled={busy || reviewReason.trim().length < 5}
            onClick={() =>
              void handleAction((token) => suspendAdminExperience(token, detail.id, reviewReason.trim()))
            }
          >
            Suspend
          </Button>
        </div>
      </Card>
    </div>
  );
}

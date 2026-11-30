"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, Copy, Download, ExternalLink, Lock, Share2, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import {
  createShareLink,
  downloadPreviewPng,
  previewShareCard,
} from "@/lib/sharing/client";
import type {
  CardFormat,
  ExpiryDays,
  ShareCreatedResponse,
  SharePreviewResponse,
  ShareType,
} from "@/lib/sharing/types";

interface SharePreviewModalProps {
  open: boolean;
  onClose: () => void;
  shareType: ShareType;
  sourceId?: string | null;
  titleLabel?: string;
}

export function SharePreviewModal({
  open,
  onClose,
  shareType,
  sourceId = null,
  titleLabel = "Share Card",
}: SharePreviewModalProps) {
  const { getFreshIdToken } = useAuth();
  const [includeDisplayName, setIncludeDisplayName] = useState(false);
  const [includeMonthYear, setIncludeMonthYear] = useState(false);
  const [consentConfirmed, setConsentConfirmed] = useState(false);
  const [expiresInDays, setExpiresInDays] = useState<ExpiryDays>(90);
  const [cardFormat, setCardFormat] = useState<CardFormat>("square");
  const [preview, setPreview] = useState<SharePreviewResponse | null>(null);
  const [created, setCreated] = useState<ShareCreatedResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      setConsentConfirmed(false);
      setIncludeDisplayName(false);
      setIncludeMonthYear(false);
      setCreated(null);
      setError(null);
      setCopied(false);
      return;
    }
    let cancelled = false;
    async function loadPreview() {
      setLoading(true);
      setError(null);
      try {
        const token = await getFreshIdToken();
        const res = await previewShareCard(token, {
          share_type: shareType,
          source_id: sourceId,
          optional_fields: {
            include_display_name: includeDisplayName,
            include_month_year: includeMonthYear,
          },
        });
        if (!cancelled) {
          setPreview(res);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load share preview.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void loadPreview();
    return () => {
      cancelled = true;
    };
  }, [open, shareType, sourceId, includeDisplayName, includeMonthYear, getFreshIdToken]);

  const cardDisplay = useMemo(() => {
    const p = preview?.public_payload ?? {};
    return {
      headline: String(p.title ?? p.display_name ?? p.badge_title ?? "CRAYZME Explorer"),
      subtitle: String(
        p.tagline ?? p.category_name ?? p.short_description ?? p.description ?? "Experiences beyond routine",
      ),
      city: p.city ? String(p.city) : null,
      displayName: p.display_name && shareType !== "PERSONALITY_CARD" ? String(p.display_name) : null,
      monthYear: p.month_year ? String(p.month_year) : null,
      bgHex: String(p.bg_hex ?? "#153D2C"),
      accentHex: String(p.accent_hex ?? "#F59E0B"),
    };
  }, [preview, shareType]);

  if (!open) return null;

  async function handleDownload() {
    if (!preview) return;
    setActionBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      await downloadPreviewPng(
        token,
        {
          share_type: shareType,
          source_id: sourceId,
          optional_fields: {
            include_display_name: includeDisplayName,
            include_month_year: includeMonthYear,
          },
        },
        cardFormat,
        preview.suggested_filename,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not download image.");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleCreateLink() {
    if (!consentConfirmed) return;
    setActionBusy(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      const res = await createShareLink(token, {
        share_type: shareType,
        source_id: sourceId,
        optional_fields: {
          include_display_name: includeDisplayName,
          include_month_year: includeMonthYear,
        },
        consent_confirmed: true,
        expires_in_days: expiresInDays,
      });
      setCreated(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create share link.");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleCopy() {
    if (!created) return;
    try {
      await navigator.clipboard.writeText(created.public_url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not copy link to clipboard.");
    }
  }

  async function handleNativeShare() {
    if (!created) return;
    if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
      try {
        await navigator.share({
          title: cardDisplay.headline,
          text: `${cardDisplay.headline} on CRAYZME`,
          url: created.public_url,
        });
        return;
      } catch {
        // Fallback to copy
      }
    }
    await handleCopy();
  }

  const whatsappHref = created
    ? `https://wa.me/?text=${encodeURIComponent(
        `${cardDisplay.headline} — ${cardDisplay.subtitle} ${created.public_url}`,
      )}`
    : "#";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={titleLabel}
    >
      <div className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-stone-200 bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-stone-100 pb-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-700">
              <Lock className="h-3.5 w-3.5" /> Private Preview • Explicit Consent Required
            </p>
            <h2 className="mt-1 text-xl font-bold text-stone-900">{titleLabel}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close share preview"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100 hover:text-stone-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {loading && !preview ? (
          <div className="py-12 text-center text-sm text-stone-500">Generating preview...</div>
        ) : (
          <div className="mt-4 space-y-5">
            {/* Branded Card Preview */}
            <div
              className="rounded-2xl p-6 text-white shadow-inner transition-colors"
              style={{ backgroundColor: cardDisplay.bgHex }}
            >
              <div className="flex items-center justify-between text-xs font-bold uppercase tracking-[0.18em]">
                <span style={{ color: cardDisplay.accentHex }}>CRAYZME</span>
                <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] text-white">
                  {shareType.replaceAll("_", " ")}
                </span>
              </div>
              <h3 className="mt-4 text-2xl font-bold leading-snug">{cardDisplay.headline}</h3>
              <p className="mt-2 text-sm text-white/85">{cardDisplay.subtitle}</p>
              <div className="mt-5 flex flex-wrap items-center gap-2 text-xs text-white/80">
                {cardDisplay.city && (
                  <span className="rounded-full bg-white/10 px-2.5 py-1">{cardDisplay.city}</span>
                )}
                {cardDisplay.displayName && (
                  <span className="rounded-full bg-white/10 px-2.5 py-1">
                    By {cardDisplay.displayName}
                  </span>
                )}
                {cardDisplay.monthYear && (
                  <span className="rounded-full bg-white/10 px-2.5 py-1">
                    {cardDisplay.monthYear}
                  </span>
                )}
              </div>
              <p className="mt-5 text-[11px] font-semibold uppercase tracking-wider text-white/70">
                Experiences beyond routine • Less scrolling. More living.
              </p>
            </div>

            {/* Optional Field Toggles (off by default) */}
            <div className="rounded-xl border border-stone-200 bg-stone-50 p-4 space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-stone-600">
                Optional Details (Off by default)
              </p>
              <label className="flex items-center gap-2.5 text-sm text-stone-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeDisplayName}
                  onChange={(e) => setIncludeDisplayName(e.target.checked)}
                  className="h-4 w-4 rounded border-stone-300 text-emerald-700"
                />
                Include my first name / display name on this card
              </label>
              <label className="flex items-center gap-2.5 text-sm text-stone-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeMonthYear}
                  onChange={(e) => setIncludeMonthYear(e.target.checked)}
                  className="h-4 w-4 rounded border-stone-300 text-emerald-700"
                />
                Include month &amp; year (never exact timestamp or evidence)
              </label>
            </div>

            {/* Local PNG Download (works without creating a public link) */}
            <div className="rounded-xl border border-stone-200 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-stone-900">Download Image Card</p>
                  <p className="text-xs text-stone-500">
                    Save a branded PNG directly without creating a public link.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    aria-label="Card aspect ratio"
                    value={cardFormat}
                    onChange={(e) => setCardFormat(e.target.value as CardFormat)}
                    className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs font-medium text-stone-700"
                  >
                    <option value="square">Square (1080×1080)</option>
                    <option value="portrait">Portrait (1080×1350)</option>
                    <option value="story">Story (1080×1920)</option>
                  </select>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={actionBusy || !preview}
                    onClick={() => void handleDownload()}
                  >
                    <Download className="mr-1.5 h-3.5 w-3.5" />
                    Download PNG
                  </Button>
                </div>
              </div>
            </div>

            {/* Required Consent Notices & Link Creation */}
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-900">
                Before You Create a Public Link
              </p>
              <ul className="list-disc space-y-1 pl-5 text-xs text-stone-700">
                {(preview?.consent_notices ?? []).map((notice) => (
                  <li key={notice}>{notice}</li>
                ))}
              </ul>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <label className="flex items-center gap-2 text-xs font-medium text-stone-700">
                  Link expiry:
                  <select
                    aria-label="Link expiry"
                    value={expiresInDays}
                    onChange={(e) => setExpiresInDays(Number(e.target.value) as ExpiryDays)}
                    className="rounded-lg border border-stone-300 bg-white px-2 py-1 text-xs"
                  >
                    <option value={7}>7 days</option>
                    <option value={30}>30 days</option>
                    <option value={90}>90 days</option>
                  </select>
                </label>
              </div>

              <label className="flex items-start gap-2.5 text-sm font-medium text-stone-800 cursor-pointer pt-1">
                <input
                  type="checkbox"
                  checked={consentConfirmed}
                  onChange={(e) => setConsentConfirmed(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-stone-300 text-emerald-700"
                />
                <span>
                  I explicitly consent to publish only the card preview shown above via a revocable
                  public link.
                </span>
              </label>

              {!created ? (
                <Button
                  type="button"
                  disabled={!consentConfirmed || actionBusy || !preview}
                  onClick={() => void handleCreateLink()}
                  className="w-full bg-emerald-700 text-white hover:bg-emerald-800"
                >
                  <Share2 className="mr-2 h-4 w-4" />
                  Create Revocable Share Link
                </Button>
              ) : (
                <div className="space-y-3 rounded-xl border border-emerald-300 bg-white p-3.5">
                  <p className="text-xs font-semibold text-emerald-800">
                    Share link created (revocable anytime from Profile)
                  </p>
                  <input
                    type="text"
                    readOnly
                    aria-label="Generated share URL"
                    value={created.public_url}
                    className="w-full rounded-lg border border-stone-200 bg-stone-50 px-3 py-2 text-xs text-stone-700"
                  />
                  <div className="flex flex-wrap gap-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => void handleCopy()}>
                      {copied ? (
                        <>
                          <Check className="mr-1.5 h-3.5 w-3.5 text-emerald-700" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy className="mr-1.5 h-3.5 w-3.5" /> Copy Link
                        </>
                      )}
                    </Button>
                    <a
                      href={whatsappHref}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                    >
                      Share on WhatsApp <ExternalLink className="ml-1.5 h-3.5 w-3.5" />
                    </a>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={() => void handleNativeShare()}
                    >
                      <Share2 className="mr-1.5 h-3.5 w-3.5" /> Device Share
                    </Button>
                  </div>
                </div>
              )}
            </div>

            {error && (
              <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

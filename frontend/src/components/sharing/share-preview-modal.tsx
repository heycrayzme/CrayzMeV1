"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Check, Copy, Download, ExternalLink, Lock, RefreshCw, Share2, X } from "lucide-react";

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

function makeIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `share-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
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
  const [downloading, setDownloading] = useState(false);
  const [creatingLink, setCreatingLink] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reloadSeq, setReloadSeq] = useState(0);
  const [idempotencyKey, setIdempotencyKey] = useState<string>(() => makeIdempotencyKey());
  const closeButtonRef = useRef<HTMLButtonElement | null>(null);

  const handleToggleDisplayName = useCallback((checked: boolean) => {
    setIncludeDisplayName(checked);
    setConsentConfirmed(false);
    setCreated(null);
    setIdempotencyKey(makeIdempotencyKey());
  }, []);

  const handleToggleMonthYear = useCallback((checked: boolean) => {
    setIncludeMonthYear(checked);
    setConsentConfirmed(false);
    setCreated(null);
    setIdempotencyKey(makeIdempotencyKey());
  }, []);

  const handleExpiryChange = useCallback((days: ExpiryDays) => {
    setExpiresInDays(days);
    setConsentConfirmed(false);
    setCreated(null);
    setIdempotencyKey(makeIdempotencyKey());
  }, []);

  useEffect(() => {
    if (!open) {
      setConsentConfirmed(false);
      setIncludeDisplayName(false);
      setIncludeMonthYear(false);
      setPreview(null);
      setCreated(null);
      setError(null);
      setCopied(false);
      setIdempotencyKey(makeIdempotencyKey());
      return;
    }

    closeButtonRef.current?.focus();

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);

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
          setPreview(null);
          setError(err instanceof Error ? err.message : "Could not load share preview.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void loadPreview();
    return () => {
      cancelled = true;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [open, shareType, sourceId, includeDisplayName, includeMonthYear, reloadSeq, getFreshIdToken, onClose]);

  const cardDisplay = useMemo(() => {
    const p = preview?.public_payload ?? {};
    return {
      headline: String(
        p.personality_name ??
          p.achievement_title ??
          p.badge_title ??
          p.title ??
          "CRAYZME Explorer",
      ),
      subtitle: String(
        p.tagline ??
          p.short_description ??
          p.description ??
          p.subtitle ??
          p.category_name ??
          "Experiences beyond routine.",
      ),
      location: p.general_location
        ? String(p.general_location)
        : p.city
          ? String(p.city)
          : null,
      displayName: p.display_name ? String(p.display_name) : null,
      monthYear: p.month_year
        ? String(p.month_year)
        : p.participated_month_year
          ? String(p.participated_month_year)
          : null,
      bgHex: String(p.bg_color ?? p.bg_hex ?? "#153D2C"),
      accentHex: String(p.accent_color ?? p.accent_hex ?? "#C7EA46"),
      isDevContent: Boolean(preview?.is_development_content ?? p.is_development_content),
    };
  }, [preview]);

  if (!open) return null;

  const actionBusy = downloading || creatingLink;
  const publicLinkAllowed = preview?.public_link_allowed !== false;

  async function handleDownload() {
    if (!preview || actionBusy) return;
    setDownloading(true);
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
      setError(err instanceof Error ? err.message : "Card generation failed. Please try again.");
    } finally {
      setDownloading(false);
    }
  }

  async function handleCreateLink() {
    if (!consentConfirmed || !preview || !publicLinkAllowed || actionBusy) return;
    setCreatingLink(true);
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
        idempotency_key: idempotencyKey,
      });
      setCreated(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create share link.");
    } finally {
      setCreatingLink(false);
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

  const joinUrl =
    typeof window !== "undefined" ? `${window.location.origin}/signup?ref=share` : "https://crayzme.com/signup?ref=share";

  async function handleNativeShare() {
    if (!created) return;
    const shareText = `${cardDisplay.headline} — ${cardDisplay.subtitle}\n${created.public_url}\n\nJoin CRAYZME to discover curated Bengaluru experiences: ${joinUrl}`;
    if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
      try {
        await navigator.share({
          title: cardDisplay.headline,
          text: shareText,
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
        `${cardDisplay.headline} — ${cardDisplay.subtitle}\n${created.public_url}\n\nJoin CRAYZME: ${joinUrl}`,
      )}`
    : "#";

  const emailHref = created
    ? `mailto:?subject=${encodeURIComponent(`${cardDisplay.headline} on CRAYZME`)}&body=${encodeURIComponent(
        `${cardDisplay.headline} — ${cardDisplay.subtitle}\n\nView experience: ${created.public_url}\n\nWant curated Bengaluru experiences? Join CRAYZME: ${joinUrl}`,
      )}`
    : "#";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3 sm:p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label={titleLabel}
    >
      <div className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-stone-200 bg-white p-4 sm:p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-stone-100 pb-4">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-700">
              <Lock className="h-3.5 w-3.5" aria-hidden="true" /> Private Preview • Explicit Consent Required
            </p>
            <h2 className="mt-1 text-xl font-bold text-stone-900 break-words">{titleLabel}</h2>
          </div>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Close share preview"
            className="rounded-lg p-1.5 text-stone-500 hover:bg-stone-100 hover:text-stone-800 focus-visible:outline-2 focus-visible:outline-emerald-700"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {loading && !preview ? (
          <div className="py-12 text-center text-sm text-stone-500">Generating preview...</div>
        ) : !preview ? (
          <div className="mt-5 space-y-4">
            <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
              {error ?? "This share card is currently unavailable."}
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose}>
                Close
              </Button>
              <Button
                type="button"
                variant="primary"
                size="sm"
                onClick={() => setReloadSeq((n) => n + 1)}
              >
                <RefreshCw className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
                Retry
              </Button>
            </div>
          </div>
        ) : (
          <div className="mt-4 space-y-5">
            {/* Branded Card Preview */}
            <div
              className="rounded-2xl p-5 sm:p-6 text-white shadow-inner transition-colors"
              style={{ backgroundColor: cardDisplay.bgHex }}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-bold uppercase tracking-[0.18em]">
                <span className="inline-flex flex-col items-start" style={{ color: cardDisplay.accentHex }}>
                  <span>
                    CRA<span className="relative inline-block">Y<span aria-hidden="true" className="absolute -bottom-1 left-1/2 h-1 w-1 -translate-x-1/2 rounded-full" style={{ backgroundColor: cardDisplay.accentHex }} /></span>ZME
                  </span>
                </span>
                <div className="flex items-center gap-1.5">
                  {cardDisplay.isDevContent && (
                    <span className="rounded-full bg-amber-300/90 px-2 py-0.5 text-[10px] font-extrabold text-stone-900">
                      DEV PREVIEW
                    </span>
                  )}
                  <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] text-white">
                    {shareType.replaceAll("_", " ")}
                  </span>
                </div>
              </div>
              <h3 className="mt-4 text-xl sm:text-2xl font-bold leading-snug break-words">
                {cardDisplay.headline}
              </h3>
              <p className="mt-2 text-sm text-white/85 break-words">{cardDisplay.subtitle}</p>
              <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-white/80">
                {cardDisplay.location && (
                  <span className="rounded-full bg-white/10 px-2.5 py-1">{cardDisplay.location}</span>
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
                  onChange={(e) => handleToggleDisplayName(e.target.checked)}
                  className="h-4 w-4 rounded border-stone-300 text-emerald-700"
                />
                Include my first name / display name on this card
              </label>
              <label className="flex items-center gap-2.5 text-sm text-stone-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeMonthYear}
                  onChange={(e) => handleToggleMonthYear(e.target.checked)}
                  className="h-4 w-4 rounded border-stone-300 text-emerald-700"
                />
                Include month &amp; year (never exact timestamp or evidence)
              </label>
            </div>

            {/* Local PNG Download (works without creating a public link) */}
            <div className="rounded-xl border border-stone-200 bg-white p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-stone-900">Download Image Card</p>
                  <p className="text-xs text-stone-500">
                    Save a branded PNG directly without creating a public link.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label="Card aspect ratio"
                    value={cardFormat}
                    onChange={(e) => setCardFormat(e.target.value as CardFormat)}
                    className="rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-xs font-medium text-stone-700"
                  >
                    <option value="square">Square (1080×1080)</option>
                    <option value="portrait">Portrait (1080×1350)</option>
                    <option value="story">Story (1080×1920)</option>
                    <option value="og">OG / Link (1200×630)</option>
                  </select>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    disabled={actionBusy || !preview}
                    onClick={() => void handleDownload()}
                  >
                    <Download className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
                    {downloading ? "Downloading..." : "Download PNG"}
                  </Button>
                </div>
              </div>
            </div>

            {/* Required Consent Notices & Link Creation */}
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-900">
                Before You Create a Public Link
              </p>

              {!publicLinkAllowed ? (
                <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                  {preview.public_link_restriction_reason ??
                    "Public link sharing is restricted to independently verified experiences. You can still download the PNG above."}
                </p>
              ) : (
                <>
                  <ul className="list-disc space-y-1 pl-5 text-xs text-stone-700">
                    {(preview.consent_notices ?? []).map((notice) => (
                      <li key={notice}>{notice}</li>
                    ))}
                  </ul>

                  <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                    <label className="flex items-center gap-2 text-xs font-medium text-stone-700">
                      Link expiry:
                      <select
                        aria-label="Link expiry"
                        value={expiresInDays}
                        onChange={(e) => handleExpiryChange(Number(e.target.value) as ExpiryDays)}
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
                      <Share2 className="mr-2 h-4 w-4" aria-hidden="true" />
                      {creatingLink ? "Creating Share Link..." : "Create Revocable Share Link"}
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
                          href={created.public_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                        >
                          Open Preview <ExternalLink className="ml-1.5 h-3.5 w-3.5" />
                        </a>
                        <a
                          href={whatsappHref}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                        >
                          Share on WhatsApp <ExternalLink className="ml-1.5 h-3.5 w-3.5" />
                        </a>
                        <a
                          href={emailHref}
                          className="inline-flex items-center rounded-lg border border-stone-200 bg-white px-3 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-50"
                        >
                          Share via Email <ExternalLink className="ml-1.5 h-3.5 w-3.5" />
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
                </>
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

"use client";

import { useState } from "react";
import { Check, Mail, MessageCircle, Share2 } from "lucide-react";

interface QuickShareButtonsProps {
  title: string;
  slug: string;
  locality?: string | null;
}

export function QuickShareButtons({ title, slug, locality }: QuickShareButtonsProps) {
  const [copied, setCopied] = useState(false);

  const origin =
    typeof window !== "undefined" ? window.location.origin : "https://crayzme.com";
  const experienceUrl = `${origin}/experiences/${encodeURIComponent(slug)}`;
  const joinUrl = `${origin}/signup?ref=share`;
  const whereText = locality ? ` in ${locality}` : " in Bengaluru";
  const shareBody = `Check out "${title}"${whereText} on CRAYZME!\n${experienceUrl}\n\nWant curated Bengaluru experiences? Join CRAYZME here: ${joinUrl}`;

  const whatsappUrl = `https://wa.me/?text=${encodeURIComponent(shareBody)}`;
  const emailUrl = `mailto:?subject=${encodeURIComponent(`Join me at ${title} (CRAYZME)`)}&body=${encodeURIComponent(shareBody)}`;

  async function handleOtherApps() {
    if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
      try {
        await navigator.share({
          title: `${title} on CRAYZME`,
          text: shareBody,
          url: experienceUrl,
        });
        return;
      } catch {
        // User cancelled or unsupported; fallback to copy
      }
    }
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      await navigator.clipboard.writeText(shareBody);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-1.5" data-testid="quick-share-buttons">
      <a
        href={whatsappUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-emerald-600/25 bg-emerald-50 px-2.5 py-1.5 text-[11px] font-bold text-emerald-900 hover:bg-emerald-100"
      >
        <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
        WhatsApp
      </a>
      <a
        href={emailUrl}
        className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-[var(--crayz-border)] bg-white px-2.5 py-1.5 text-[11px] font-bold text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]"
      >
        <Mail className="h-3.5 w-3.5" aria-hidden="true" />
        Email
      </a>
      <button
        type="button"
        onClick={() => void handleOtherApps()}
        className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-[var(--crayz-border)] bg-white px-2.5 py-1.5 text-[11px] font-bold text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]"
      >
        {copied ? (
          <>
            <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Copied!
          </>
        ) : (
          <>
            <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
            Other Apps
          </>
        )}
      </button>
    </div>
  );
}

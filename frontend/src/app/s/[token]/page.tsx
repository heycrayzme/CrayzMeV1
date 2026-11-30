import type { Metadata } from "next";
import Link from "next/link";

import { getFrontendConfig } from "@/lib/config";
import type { PublicShareResolutionResponse } from "@/lib/sharing/types";

interface SharePageProps {
  params: Promise<{ token: string }>;
}

async function fetchShareForPage(token: string): Promise<PublicShareResolutionResponse | null> {
  const { apiBaseUrl } = getFrontendConfig();
  try {
    const res = await fetch(`${apiBaseUrl}/api/v1/public/shares/${encodeURIComponent(token)}`, {
      cache: "no-store",
    });
    if (!res.ok) return null;
    return (await res.json()) as PublicShareResolutionResponse;
  } catch {
    return null;
  }
}

export async function generateMetadata({ params }: SharePageProps): Promise<Metadata> {
  const { token } = await params;
  const data = await fetchShareForPage(token);
  const { apiBaseUrl } = getFrontendConfig();

  if (!data || !data.available || !data.public_payload) {
    return {
      title: "Shared Card Unavailable | CRAYZME",
      robots: { index: false, follow: false },
    };
  }

  const p = data.public_payload;
  const title = String(
    p.personality_name ?? p.achievement_title ?? p.badge_title ?? p.title ?? "Shared CRAYZME Card",
  );
  const description = String(
    p.tagline ??
      p.short_description ??
      p.description ??
      p.subtitle ??
      "Experiences beyond routine.",
  );
  const ogImage = `${apiBaseUrl}/api/v1/public/shares/${encodeURIComponent(token)}/image?card_format=og`;

  return {
    title: `${title} | CRAYZME`,
    description,
    robots: { index: false, follow: false },
    openGraph: {
      title: `${title} | CRAYZME`,
      description,
      images: [{ url: ogImage, width: 1200, height: 630, alt: title }],
    },
    twitter: {
      card: "summary_large_image",
      title: `${title} | CRAYZME`,
      description,
      images: [ogImage],
    },
  };
}

export default async function PublicSharePage({ params }: SharePageProps) {
  const { token } = await params;
  const data = await fetchShareForPage(token);

  if (!data || !data.available || !data.public_payload) {
    return (
      <main className="mx-auto flex min-h-[70vh] max-w-xl flex-col items-center justify-center px-6 py-16 text-center">
        <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-stone-600">
          CRAYZME
        </span>
        <h1 className="mt-4 text-2xl font-bold text-stone-900">This shared card is unavailable</h1>
        <p className="mt-2 text-sm text-stone-600">
          {data?.message ??
            "The link may have expired or been revoked by its owner. Private user data is never exposed."}
        </p>
        <Link
          href="/onboarding"
          className="mt-6 inline-flex items-center rounded-xl bg-emerald-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"
        >
          Discover your CRAYZ
        </Link>
      </main>
    );
  }

  const p = data.public_payload;
  const headline = String(
    p.personality_name ??
      p.achievement_title ??
      p.badge_title ??
      p.title ??
      "CRAYZME Explorer",
  );
  const subtitle = String(
    p.tagline ??
      p.short_description ??
      p.description ??
      p.subtitle ??
      p.category_name ??
      "Experiences beyond routine.",
  );
  const bgHex = String(p.bg_color ?? p.bg_hex ?? "#153D2C");
  const accentHex = String(p.accent_color ?? p.accent_hex ?? "#C7EA46");
  const city = p.general_location ? String(p.general_location) : p.city ? String(p.city) : null;
  const displayName = p.display_name ? String(p.display_name) : null;
  const monthYear = p.month_year
    ? String(p.month_year)
    : p.participated_month_year
      ? String(p.participated_month_year)
      : null;

  return (
    <main className="mx-auto flex min-h-[78vh] max-w-2xl flex-col items-center justify-center px-6 py-16">
      <div
        className="w-full rounded-3xl p-8 text-white shadow-xl"
        style={{ backgroundColor: bgHex }}
      >
        <div className="flex items-center justify-between text-xs font-bold uppercase tracking-[0.2em]">
          <span style={{ color: accentHex }}>
            CRA
            <span className="relative inline-block">
              Y
              <span
                aria-hidden="true"
                className="absolute -bottom-1 left-1/2 h-1 w-1 -translate-x-1/2 rounded-full"
                style={{ backgroundColor: accentHex }}
              />
            </span>
            ZME
          </span>
          <span className="rounded-full bg-white/15 px-3 py-1 text-[11px]">
            {(data.share_type ?? "CARD").replaceAll("_", " ")}
          </span>
        </div>

        <h1 className="mt-6 text-3xl font-bold leading-tight">{headline}</h1>
        <p className="mt-3 text-base text-white/90">{subtitle}</p>

        <div className="mt-6 flex flex-wrap gap-2 text-xs text-white/85">
          {city && <span className="rounded-full bg-white/10 px-3 py-1">{city}</span>}
          {displayName && (
            <span className="rounded-full bg-white/10 px-3 py-1">Shared by {displayName}</span>
          )}
          {monthYear && <span className="rounded-full bg-white/10 px-3 py-1">{monthYear}</span>}
        </div>

        <p className="mt-8 text-xs font-semibold uppercase tracking-wider text-white/75">
          Experiences beyond routine • Less scrolling. More living.
        </p>
      </div>

      <div className="mt-8 text-center">
        <Link
          href={data.cta_href || "/onboarding"}
          className="inline-flex items-center rounded-xl bg-emerald-700 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-emerald-800"
        >
          {data.cta_label || "Discover your CRAYZ"}
        </Link>
      </div>
    </main>
  );
}

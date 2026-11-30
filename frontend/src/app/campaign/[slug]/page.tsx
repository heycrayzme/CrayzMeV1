"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { fetchPublicCampaign, saveGrowthContext } from "@/lib/sharing/client";
import type { PublicCampaignResponse } from "@/lib/sharing/types";

export default function PublicCampaignPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  const router = useRouter();
  const [data, setData] = useState<PublicCampaignResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await fetchPublicCampaign(slug);
        if (!cancelled) {
          setData(res);
          if (res.active) {
            saveGrowthContext({ campaignSlug: slug });
          }
        }
      } catch {
        if (!cancelled) setData(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [slug]);

  function handleContinue() {
    if (data?.active) {
      saveGrowthContext({ campaignSlug: slug });
    }
    router.push(data?.cta_href || "/onboarding");
  }

  return (
    <main className="mx-auto flex min-h-[75vh] max-w-xl flex-col items-center justify-center px-6 py-16 text-center">
      <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold uppercase tracking-wider text-amber-800">
        CRAYZME Bengaluru
      </span>

      {loading ? (
        <p className="mt-6 text-sm text-stone-500">Loading campaign...</p>
      ) : data && data.active ? (
        <>
          <h1 className="mt-4 text-3xl font-bold text-stone-900">{data.name}</h1>
          <p className="mt-3 text-sm text-stone-600">{data.public_description}</p>
          <p className="mt-2 text-xs text-stone-500">
            Less scrolling. More living. Follow what you love.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Button type="button" onClick={handleContinue}>
              {data.cta_label || "Discover my CRAYZ"}
            </Button>
          </div>
        </>
      ) : (
        <>
          <h1 className="mt-4 text-2xl font-bold text-stone-900">Campaign currently unavailable</h1>
          <p className="mt-2 text-sm text-stone-600">
            This campaign is not active right now, but you can still discover personalized
            experiences on CRAYZME.
          </p>
          <Link
            href="/onboarding"
            className="mt-6 inline-flex items-center rounded-xl bg-emerald-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-800"
          >
            Discover your CRAYZ
          </Link>
        </>
      )}
    </main>
  );
}

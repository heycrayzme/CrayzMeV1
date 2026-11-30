"use client";

import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { fetchPublicReferral, saveGrowthContext } from "@/lib/sharing/client";
import type { PublicReferralResolutionResponse } from "@/lib/sharing/types";

export default function PublicReferralPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = use(params);
  const router = useRouter();
  const [data, setData] = useState<PublicReferralResolutionResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const res = await fetchPublicReferral(code);
        if (!cancelled) {
          setData(res);
          if (res.valid) {
            saveGrowthContext({ referralCode: code });
          }
        }
      } catch {
        if (!cancelled) {
          setData({
            valid: false,
            status: "UNAVAILABLE",
            cta_label: "Discover your CRAYZ",
            cta_href: "/onboarding",
            message: "This invite link is no longer active.",
          });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [code]);

  function handleContinue() {
    if (data?.valid) {
      saveGrowthContext({ referralCode: code });
    }
    router.push(data?.cta_href || "/onboarding");
  }

  return (
    <main className="mx-auto flex min-h-[75vh] max-w-xl flex-col items-center justify-center px-6 py-16 text-center">
      <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold uppercase tracking-wider text-emerald-800">
        CRAYZME Invite
      </span>

      {loading ? (
        <p className="mt-6 text-sm text-stone-500">Checking invitation...</p>
      ) : data?.valid ? (
        <>
          <h1 className="mt-4 text-3xl font-bold text-stone-900">
            You&apos;re invited to discover experiences beyond routine
          </h1>
          <p className="mt-3 text-sm text-stone-600">{data.message}</p>
          <p className="mt-2 text-xs text-stone-500">
            Personal, curated, and private by default—only 3 thoughtful recommendations at a time.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Button type="button" onClick={handleContinue}>
              {data.cta_label}
            </Button>
            <Link
              href="/explore"
              className="inline-flex items-center rounded-xl border border-stone-200 px-4 py-2 text-sm font-semibold text-stone-700 hover:bg-stone-50"
            >
              Browse Explore
            </Link>
          </div>
        </>
      ) : (
        <>
          <h1 className="mt-4 text-2xl font-bold text-stone-900">Invitation unavailable</h1>
          <p className="mt-2 text-sm text-stone-600">
            {data?.message ?? "This referral link has expired or been revoked."}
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

"use client";

import { useEffect, useRef, useState } from "react";

import { useAuth } from "@/hooks/use-auth";
import { recordExperienceExploration } from "@/lib/gamification/client";

export function ExperienceExplorationTracker({ experienceId }: { experienceId: string }) {
  const { status, getFreshIdToken } = useAuth();
  const firedRef = useRef<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (status !== "authenticated" || firedRef.current === experienceId) return;
    firedRef.current = experienceId;
    let active = true;
    async function track() {
      try {
        const token = await getFreshIdToken();
        const res = await recordExperienceExploration(token, experienceId);
        if (active && res.awarded && res.xp_delta > 0) {
          setNotice(res.message);
        }
      } catch {
        // Silent fallback: never block experience detail viewing.
      }
    }
    void track();
    return () => {
      active = false;
    };
  }, [experienceId, getFreshIdToken, status]);

  if (!notice) return null;

  return (
    <p
      className="inline-flex items-center rounded-full border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] px-3 py-1 text-xs font-bold text-[var(--crayz-forest)]"
      role="status"
      data-testid="exploration-xp-notice"
    >
      {notice}
    </p>
  );
}

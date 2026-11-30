"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bookmark, BookmarkCheck, CalendarPlus } from "lucide-react";
import { useState } from "react";

import { useAuth } from "@/hooks/use-auth";
import { removeSavedJourney, saveExperienceToJourney } from "@/lib/journeys/client";

interface JourneySaveButtonProps {
  experienceId: string;
  sourceContext?: string;
  recommendationId?: string | null;
  recommendationBucket?: string | null;
  compact?: boolean;
}

export function JourneySaveButton({
  experienceId,
  sourceContext = "EXPLORE",
  recommendationId = null,
  recommendationBucket = null,
  compact = false,
}: JourneySaveButtonProps) {
  const router = useRouter();
  const pathname = usePathname() || "/explore";
  const { status, getFreshIdToken } = useAuth();
  const [savedJourneyId, setSavedJourneyId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  async function handleToggleSave() {
    if (status !== "authenticated") {
      router.push(`/login?next=${encodeURIComponent(pathname)}`);
      return;
    }
    setBusy(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      if (savedJourneyId) {
        await removeSavedJourney(token, savedJourneyId);
        setSavedJourneyId(null);
      } else {
        const created = await saveExperienceToJourney(token, {
          experience_id: experienceId,
          source_context: sourceContext,
          recommendation_id: recommendationId,
          recommendation_bucket: recommendationBucket,
          status: "SAVED",
        });
        setSavedJourneyId(created.id);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not update saved state.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => void handleToggleSave()}
          disabled={busy}
          data-testid={`save-journey-btn-${experienceId}`}
          className={`inline-flex items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition ${
            savedJourneyId
              ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)]/10 text-[var(--crayz-forest)]"
              : "border-[var(--crayz-forest)]/25 bg-white text-[var(--crayz-forest)] hover:bg-[var(--crayz-cream)]"
          } ${compact ? "flex-1" : ""}`}
        >
          {savedJourneyId ? (
            <>
              <BookmarkCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Saved
            </>
          ) : (
            <>
              <Bookmark className="h-3.5 w-3.5" aria-hidden="true" />
              Save for later
            </>
          )}
        </button>

        {savedJourneyId ? (
          <Link
            href="/journey"
            className="inline-flex items-center gap-1 rounded-xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] px-2.5 py-2 text-xs font-bold text-[var(--crayz-forest)] hover:underline"
          >
            <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Plan
          </Link>
        ) : null}
      </div>
      {errorMsg ? <p className="text-[11px] text-red-700">{errorMsg}</p> : null}
    </div>
  );
}

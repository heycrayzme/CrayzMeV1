"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  Award,
  CalendarPlus,
  CheckCircle2,
  Compass,
  ExternalLink,
  History,
  Play,
  RefreshCw,
  Share2,
  ShieldCheck,
  Star,
  Ticket,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { JourneySaveButton } from "@/components/journeys/journey-save-button";
import { PlanExperienceModal } from "@/components/journeys/plan-experience-modal";
import { RecordBookingModal } from "@/components/journeys/record-booking-modal";
import { RetrospectiveVisitModal } from "@/components/journeys/retrospective-visit-modal";
import { VerificationSubmitModal } from "@/components/passport/verification-submit-modal";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  cancelJourneyItem,
  completeJourneyItem,
  consumePendingGuestCommitment,
  fetchExperienceLifecycle,
  recordBookingLinkOpened,
  savePendingGuestCommitment,
  startExperienceNow,
} from "@/lib/journeys/client";
import type { ExperienceLifecycleResponse } from "@/lib/journeys/types";

interface ExperienceLifecycleActionsProps {
  experienceId: string;
  experienceSlug: string;
  experienceTitle: string;
  experienceType: string;
  categorySlug?: string | null;
  imageUrl?: string | null;
  providerName?: string | null;
  providerWebsite?: string | null;
  bookingLinks?: string[];
  bookingInstructions?: string | null;
}

function isSafeHttpUrl(url: string | null | undefined): url is string {
  if (!url) return false;
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:";
  } catch {
    return false;
  }
}

export function ExperienceLifecycleActions({
  experienceId,
  experienceSlug,
  experienceTitle,
  experienceType,
  categorySlug = null,
  imageUrl = null,
  providerName = null,
  providerWebsite = null,
  bookingLinks = [],
  bookingInstructions = null,
}: ExperienceLifecycleActionsProps) {
  const router = useRouter();
  const pathname = usePathname() || `/experiences/${experienceSlug}`;
  const searchParams = useSearchParams();
  const { status, getFreshIdToken } = useAuth();

  const recommendationId =
    searchParams?.get("recommendation_id") ?? searchParams?.get("rec") ?? null;
  const recommendationBucket = searchParams?.get("bucket") ?? null;
  const discoveryRequestId =
    searchParams?.get("discovery_request_id") ?? searchParams?.get("req") ?? null;

  const [lifecycle, setLifecycle] = useState<ExperienceLifecycleResponse | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [planOpen, setPlanOpen] = useState(false);
  const [bookOpen, setBookOpen] = useState(false);
  const [retroOpen, setRetroOpen] = useState(false);
  const [verifyOpen, setVerifyOpen] = useState(false);
  const [shareStampOpen, setShareStampOpen] = useState(false);
  const [showBookReturnOffer, setShowBookReturnOffer] = useState(false);

  const bookingUrl = bookingLinks.find(isSafeHttpUrl) ?? (isSafeHttpUrl(providerWebsite) ? providerWebsite : null);
  const isHosted = experienceType !== "DIY" || Boolean(providerName || bookingUrl || bookingInstructions);

  const loadLifecycle = useCallback(async () => {
    if (status !== "authenticated") {
      setLifecycle(null);
      return;
    }
    try {
      const token = await getFreshIdToken();
      const data = await fetchExperienceLifecycle(token, experienceId);
      setLifecycle(data);
    } catch {
      // Non-blocking secondary state
    }
  }, [status, getFreshIdToken, experienceId]);

  useEffect(() => {
    void loadLifecycle();
  }, [loadLifecycle]);

  useEffect(() => {
    if (status !== "authenticated") return;
    const pending = consumePendingGuestCommitment(experienceId);
    if (!pending) return;
    if (pending.action === "IM_GOING") setPlanOpen(true);
    else if (pending.action === "BOOK_RECORD") setBookOpen(true);
    else if (pending.action === "RETROSPECTIVE") setRetroOpen(true);
    else if (pending.action === "START_NOW") {
      setBanner("Signed in! Click 'I'm here now' below to start your experience.");
    }
  }, [status, experienceId]);

  function requireAuth(action: "IM_GOING" | "SAVE" | "START_NOW" | "RETROSPECTIVE" | "BOOK_RECORD"): boolean {
    if (status === "authenticated") return true;
    savePendingGuestCommitment({
      action,
      experienceId,
      experienceSlug,
      recommendationId,
      recommendationBucket,
      discoveryRequestId,
    });
    const nextUrl = searchParams?.toString()
      ? `${pathname}?${searchParams.toString()}`
      : pathname;
    router.push(`/login?next=${encodeURIComponent(nextUrl)}`);
    return false;
  }

  async function handleStartNow() {
    if (!requireAuth("START_NOW")) return;
    setBusyAction("start");
    setErrorMsg(null);
    setBanner(null);
    try {
      const token = await getFreshIdToken();
      await startExperienceNow(token, {
        experience_id: experienceId,
        source_context: "EXPERIENCE_DETAIL",
        recommendation_id: recommendationId,
        recommendation_bucket: recommendationBucket,
      });
      setBanner("You're experiencing this now! Mark it completed when you finish.");
      await loadLifecycle();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not start experience.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleCompleteNow() {
    if (!lifecycle?.active_journey || busyAction) return;
    setBusyAction("complete");
    setErrorMsg(null);
    setBanner(null);
    try {
      const token = await getFreshIdToken();
      await completeJourneyItem(token, lifecycle.active_journey.id, {
        idempotency_key: `complete-${lifecycle.active_journey.id}-${Date.now()}`,
      });
      setBanner("Another CRAYZ completed! Verify your visit to earn your Passport stamp.");
      await loadLifecycle();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not complete experience.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleCancelPlan() {
    if (!lifecycle?.active_journey || busyAction) return;
    setBusyAction("cancel");
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      await cancelJourneyItem(token, lifecycle.active_journey.id, "User cancelled from experience page");
      setBanner("Plan cancelled. You can plan it again anytime.");
      await loadLifecycle();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not cancel plan.");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleBookExternal() {
    if (!bookingUrl) return;
    if (status === "authenticated") {
      try {
        const token = await getFreshIdToken();
        await recordBookingLinkOpened(token, experienceId, {
          recommendation_id: recommendationId,
          source_context: "EXPERIENCE_DETAIL",
        });
        await loadLifecycle();
      } catch {
        // Non-blocking analytics handoff
      }
    }
    setShowBookReturnOffer(true);
    window.open(bookingUrl, "_blank", "noopener,noreferrer");
  }

  const primaryAction = lifecycle?.recommended_primary_action ?? "IM_GOING";
  const activeJourney = lifecycle?.active_journey ?? null;
  const latestVisit = lifecycle?.latest_visit ?? null;

  function renderPrimaryButton(fullWidth = false) {
    const cls = fullWidth ? "w-full justify-center" : "";
    if (primaryAction === "PLAN_SAVED") {
      return (
        <Button type="button" variant="primary" size="md" className={cls} onClick={() => setPlanOpen(true)}>
          <CalendarPlus className="h-4 w-4" aria-hidden="true" />
          Plan this experience
        </Button>
      );
    }
    if (primaryAction === "START_EXPERIENCE") {
      return (
        <Button
          type="button"
          variant="primary"
          size="md"
          className={cls}
          disabled={busyAction === "start"}
          onClick={() => void handleStartNow()}
        >
          <Play className="h-4 w-4" aria-hidden="true" />
          {busyAction === "start" ? "Starting..." : "I'm here now"}
        </Button>
      );
    }
    if (primaryAction === "COMPLETE_EXPERIENCE") {
      return (
        <Button
          type="button"
          variant="primary"
          size="md"
          className={cls}
          disabled={busyAction === "complete"}
          onClick={() => void handleCompleteNow()}
        >
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          {busyAction === "complete" ? "Completing..." : "I've completed this"}
        </Button>
      );
    }
    if (primaryAction === "EARN_PASSPORT_STAMP" && latestVisit) {
      return (
        <Button type="button" variant="primary" size="md" className={cls} onClick={() => setVerifyOpen(true)}>
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          Earn my Passport stamp
        </Button>
      );
    }
    if (primaryAction === "VIEW_VERIFICATION") {
      return (
        <Link href="/passport" className={`${buttonClasses("primary", "md")} ${cls}`}>
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          View verification status
        </Link>
      );
    }
    if (primaryAction === "VIEW_PASSPORT_STAMP") {
      return (
        <Link href="/passport" className={`${buttonClasses("primary", "md")} ${cls}`}>
          <Award className="h-4 w-4" aria-hidden="true" />
          View my Passport stamp
        </Link>
      );
    }
    return (
      <Button
        type="button"
        variant="primary"
        size="md"
        className={cls}
        onClick={() => {
          if (requireAuth("IM_GOING")) setPlanOpen(true);
        }}
      >
        <Compass className="h-4 w-4" aria-hidden="true" />
        {primaryAction === "PLAN_AGAIN" ? "Plan again" : "I'm Going!"}
      </Button>
    );
  }

  return (
    <>
      <Card className="space-y-4 border-2 border-[var(--crayz-forest)]/20 bg-white p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
              Your CRAYZ Action Hub
            </p>
            {activeJourney ? (
              <div className="mt-1 flex flex-wrap items-center gap-2">
                <Badge variant="lime">Status: {activeJourney.status}</Badge>
                {activeJourney.booking_status === "USER_CONFIRMED" && (
                  <Badge variant="forest">Booking recorded by you</Badge>
                )}
                {activeJourney.planned_for && (
                  <span className="text-xs text-[var(--crayz-ink-muted)]">
                    Planned:{" "}
                    {new Date(activeJourney.planned_for).toLocaleDateString("en-IN", {
                      day: "numeric",
                      month: "short",
                    })}
                    {activeJourney.planned_time ? ` · ${activeJourney.planned_time}` : ""}
                  </span>
                )}
              </div>
            ) : null}
          </div>
          {lifecycle?.repeat_visit_count ? (
            <Badge variant="outline">Visits recorded: {lifecycle.repeat_visit_count}</Badge>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {renderPrimaryButton()}

          {(!activeJourney || primaryAction === "IM_GOING" || primaryAction === "PLAN_AGAIN") && (
            <JourneySaveButton
              experienceId={experienceId}
              sourceContext="EXPERIENCE_DETAIL"
              recommendationId={recommendationId}
              recommendationBucket={recommendationBucket}
            />
          )}

          {primaryAction !== "START_EXPERIENCE" &&
            primaryAction !== "COMPLETE_EXPERIENCE" && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={busyAction === "start"}
                onClick={() => void handleStartNow()}
              >
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                I&apos;m here now
              </Button>
            )}

          {activeJourney && (activeJourney.status === "PLANNED" || activeJourney.status === "SAVED") && (
            <>
              <Button type="button" variant="outline" size="sm" onClick={() => setPlanOpen(true)}>
                Reschedule
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                disabled={busyAction === "cancel"}
                onClick={() => void handleCancelPlan()}
              >
                Cancel plan
              </Button>
            </>
          )}

          {!latestVisit && primaryAction !== "COMPLETE_EXPERIENCE" && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                if (requireAuth("RETROSPECTIVE")) setRetroOpen(true);
              }}
            >
              <History className="h-3.5 w-3.5" aria-hidden="true" />
              I&apos;ve already experienced this
            </Button>
          )}

          {(primaryAction === "VIEW_PASSPORT_STAMP" || primaryAction === "EARN_PASSPORT_STAMP") && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => {
                if (requireAuth("IM_GOING")) setPlanOpen(true);
              }}
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Experience again
            </Button>
          )}

          {lifecycle?.passport_stamp_id && lifecycle.passport_stamp_status === "ACTIVE" && (
            <Button type="button" variant="outline" size="sm" onClick={() => setShareStampOpen(true)}>
              <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
              Share stamp
            </Button>
          )}

          {(latestVisit ||
            activeJourney?.status === "COMPLETED" ||
            activeJourney?.status === "GOING" ||
            activeJourney?.booking_status === "USER_CONFIRMED" ||
            activeJourney?.booking_status === "PROVIDER_CONFIRMED" ||
            activeJourney?.booking_status === "BOOKING_LINK_OPENED") && (
            <a href="#reviews" className={buttonClasses("outline", "sm")}>
              <Star className="h-3.5 w-3.5 text-amber-500" aria-hidden="true" />
              {latestVisit?.feedback ? "Edit review" : "Rate & review"}
            </a>
          )}
        </div>

        {/* Hosted / External Booking Handoff */}
        {isHosted && (
          <div className="rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/70 p-4 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                  External Booking Handoff
                </p>
                <p className="text-xs text-[var(--crayz-ink-muted)]">
                  Booking is completed directly with the experience provider.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {bookingUrl && (
                  <Button type="button" variant="outline" size="sm" onClick={() => void handleBookExternal()}>
                    <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                    Book Experience
                  </Button>
                )}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => {
                    if (requireAuth("BOOK_RECORD")) setBookOpen(true);
                  }}
                >
                  <Ticket className="h-3.5 w-3.5" aria-hidden="true" />
                  I&apos;ve already booked this
                </Button>
              </div>
            </div>
            {showBookReturnOffer && (
              <p className="rounded-lg bg-white px-3 py-2 text-xs text-[var(--crayz-forest)]">
                Opened provider site in a new tab. Finished booking? Click{" "}
                <button
                  type="button"
                  className="font-bold underline"
                  onClick={() => {
                    if (requireAuth("BOOK_RECORD")) setBookOpen(true);
                  }}
                >
                  I&apos;ve already booked this
                </button>{" "}
                to add it to My Journey.
              </p>
            )}
          </div>
        )}

        {/* Visible Passport Section */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/70 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <Award className="h-5 w-5 text-emerald-700 shrink-0" aria-hidden="true" />
            <p className="text-xs sm:text-sm font-semibold text-emerald-950">
              Complete and verify this experience to earn your CRAYZ Passport stamp.
            </p>
          </div>
          <Link href="/passport" className="text-xs font-bold text-emerald-800 hover:underline">
            View Passport
          </Link>
        </div>

        {banner && (
          <p className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-semibold text-emerald-900">
            {banner}
          </p>
        )}
        {errorMsg && (
          <p role="alert" className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-xs text-rose-700">
            {errorMsg}
          </p>
        )}
      </Card>

      {/* Mobile Sticky Primary Action Bar */}
      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-[var(--crayz-border)] bg-white/95 p-3 pr-36 shadow-lg backdrop-blur-xs md:hidden">
        {renderPrimaryButton(true)}
      </div>

      <PlanExperienceModal
        open={planOpen}
        onClose={() => setPlanOpen(false)}
        experienceId={experienceId}
        experienceTitle={experienceTitle}
        categorySlug={categorySlug}
        imageUrl={imageUrl}
        recommendationId={recommendationId}
        recommendationBucket={recommendationBucket}
        onPlanned={() => void loadLifecycle()}
      />
      <RecordBookingModal
        open={bookOpen}
        onClose={() => setBookOpen(false)}
        experienceId={experienceId}
        experienceTitle={experienceTitle}
        journeyId={activeJourney?.id ?? null}
        defaultProviderName={providerName}
        recommendationId={recommendationId}
        recommendationBucket={recommendationBucket}
        onRecorded={() => void loadLifecycle()}
      />
      <RetrospectiveVisitModal
        open={retroOpen}
        onClose={() => setRetroOpen(false)}
        experienceId={experienceId}
        experienceTitle={experienceTitle}
        onRecorded={() => void loadLifecycle()}
      />
      {latestVisit && verifyOpen && (
        <VerificationSubmitModal
          visit={latestVisit}
          onClose={() => setVerifyOpen(false)}
          onSubmitted={() => void loadLifecycle()}
        />
      )}
      {lifecycle?.passport_stamp_id && (
        <SharePreviewModal
          open={shareStampOpen}
          onClose={() => setShareStampOpen(false)}
          shareType="PASSPORT_STAMP"
          sourceId={lifecycle.passport_stamp_id}
          titleLabel={`Share ${experienceTitle} Stamp`}
        />
      )}
    </>
  );
}

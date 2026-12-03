"use client";

import { useCallback, useEffect, useState } from "react";
import { Star } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  fetchExperienceLifecycle,
  fetchExperienceReviews,
  submitExperienceReview,
} from "@/lib/journeys/client";
import type {
  ExperienceLifecycleResponse,
  ExperienceReviewsResponse,
  WouldRepeatChoice,
} from "@/lib/journeys/types";

interface ExperienceReviewsSectionProps {
  experienceId: string;
  experienceTitle: string;
}

export function ExperienceReviewsSection({
  experienceId,
  experienceTitle,
}: ExperienceReviewsSectionProps) {
  const { status, getFreshIdToken } = useAuth();
  const [reviewsData, setReviewsData] = useState<ExperienceReviewsResponse | null>(null);
  const [lifecycle, setLifecycle] = useState<ExperienceLifecycleResponse | null>(null);
  const [rating, setRating] = useState<number>(0);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [comment, setComment] = useState<string>("");
  const [wouldRepeat, setWouldRepeat] = useState<WouldRepeatChoice | null>(null);
  const [saving, setSaving] = useState<boolean>(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    try {
      const pub = await fetchExperienceReviews(experienceId);
      setReviewsData(pub);
    } catch {
      // Non-blocking if reviews fail to load
    }

    if (status === "authenticated") {
      try {
        const token = await getFreshIdToken();
        const lc = await fetchExperienceLifecycle(token, experienceId);
        setLifecycle(lc);
        const existingFb = lc.latest_visit?.feedback;
        if (existingFb && !existingFb.skipped) {
          if (existingFb.rating) setRating(existingFb.rating);
          if (existingFb.comment) setComment(existingFb.comment);
          if (
            existingFb.would_repeat_choice === "YES" ||
            existingFb.would_repeat_choice === "MAYBE" ||
            existingFb.would_repeat_choice === "NO"
          ) {
            setWouldRepeat(existingFb.would_repeat_choice);
          }
        }
      } catch {
        // Ignore lifecycle load errors here
      }
    }
  }, [experienceId, getFreshIdToken, status]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const activeJourney = lifecycle?.active_journey ?? null;
  const canReview = Boolean(
    lifecycle?.latest_visit ||
      activeJourney?.status === "COMPLETED" ||
      activeJourney?.status === "GOING" ||
      activeJourney?.booking_status === "USER_CONFIRMED" ||
      activeJourney?.booking_status === "PROVIDER_CONFIRMED" ||
      activeJourney?.booking_status === "BOOKING_LINK_OPENED",
  );

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setSavedMsg(null);
    if (rating < 1 || rating > 5) {
      setErrorMsg("Please select 1 to 5 stars.");
      return;
    }
    setSaving(true);
    try {
      const token = await getFreshIdToken();
      await submitExperienceReview(token, experienceId, {
        rating,
        comment: comment.trim() ? comment.trim() : null,
        would_repeat_choice: wouldRepeat,
      });
      setSavedMsg("Your star rating and review have been saved!");
      await loadData();
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Could not save your review right now.",
      );
    } finally {
      setSaving(false);
    }
  }

  const displayStars = hoverRating || rating;

  return (
    <Card id="reviews" className="space-y-5 p-6 sm:p-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-[var(--crayz-ink)]">
            Ratings &amp; Explorer Reviews
          </h2>
          <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
            Share how {experienceTitle} was once you visit or book.
          </p>
        </div>
        {reviewsData && reviewsData.review_count > 0 ? (
          <div className="flex items-center gap-2 rounded-full bg-[var(--crayz-lime)]/25 px-3.5 py-1.5">
            <Star
              className="h-4 w-4 fill-amber-500 text-amber-500"
              aria-hidden="true"
            />
            <span className="text-sm font-bold text-[var(--crayz-ink)]">
              {reviewsData.average_rating?.toFixed(1) ?? "5.0"}
            </span>
            <span className="text-xs text-[var(--crayz-ink-muted)]">
              ({reviewsData.review_count}{" "}
              {reviewsData.review_count === 1 ? "review" : "reviews"})
            </span>
          </div>
        ) : (
          <Badge variant="outline">No reviews yet</Badge>
        )}
      </div>

      {status !== "authenticated" ? (
        <p className="rounded-xl border border-black/10 bg-[var(--crayz-cream)] px-4 py-3 text-sm text-[var(--crayz-ink-muted)]">
          Sign in and mark your visit or booking above to rate with stars and leave a
          review.
        </p>
      ) : canReview ? (
        <form
          onSubmit={(e) => void handleSubmit(e)}
          className="space-y-4 rounded-2xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)]/60 p-4 sm:p-5"
        >
          <div>
            <p className="text-sm font-semibold text-[var(--crayz-ink)]">
              Your Star Rating
            </p>
            <div className="mt-2 flex items-center gap-1.5" role="group" aria-label="Star rating">
              {[1, 2, 3, 4, 5].map((starVal) => (
                <button
                  key={starVal}
                  type="button"
                  onClick={() => setRating(starVal)}
                  onMouseEnter={() => setHoverRating(starVal)}
                  onMouseLeave={() => setHoverRating(0)}
                  aria-label={`Rate ${starVal} ${starVal === 1 ? "star" : "stars"}`}
                  className="rounded-md p-1 transition-transform hover:scale-110 focus:outline-none focus:ring-2 focus:ring-[var(--crayz-forest)]"
                >
                  <Star
                    className={`h-7 w-7 ${
                      starVal <= displayStars
                        ? "fill-amber-400 text-amber-500"
                        : "text-gray-300"
                    }`}
                  />
                </button>
              ))}
              {rating > 0 ? (
                <span className="ml-2 text-xs font-semibold text-[var(--crayz-forest)]">
                  {rating} / 5 stars
                </span>
              ) : null}
            </div>
          </div>

          <div>
            <label
              htmlFor="review-comment"
              className="block text-sm font-semibold text-[var(--crayz-ink)]"
            >
              Your Review
            </label>
            <textarea
              id="review-comment"
              rows={3}
              maxLength={1500}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="What stood out? Share tips on timings, vibe, or what you loved..."
              className="mt-1.5 w-full rounded-xl border border-black/15 bg-white px-3.5 py-2.5 text-sm text-[var(--crayz-ink)] placeholder:text-gray-400 focus:border-[var(--crayz-forest)] focus:outline-none"
            />
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
              Would you go again?
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {(["YES", "MAYBE", "NO"] as WouldRepeatChoice[]).map((choice) => (
                <button
                  key={choice}
                  type="button"
                  onClick={() => setWouldRepeat(choice)}
                  className={`rounded-full border px-3.5 py-1 text-xs font-semibold transition-colors ${
                    wouldRepeat === choice
                      ? "border-[var(--crayz-forest)] bg-[var(--crayz-forest)] text-white"
                      : "border-black/15 bg-white text-[var(--crayz-ink)] hover:border-[var(--crayz-forest)]"
                  }`}
                >
                  {choice === "YES" ? "Yes" : choice === "MAYBE" ? "Maybe" : "No"}
                </button>
              ))}
            </div>
          </div>

          {errorMsg ? (
            <p className="text-sm font-medium text-red-700">{errorMsg}</p>
          ) : null}
          {savedMsg ? (
            <p className="text-sm font-semibold text-[var(--crayz-forest)]">{savedMsg}</p>
          ) : null}

          <Button type="submit" variant="primary" size="sm" disabled={saving}>
            {saving ? "Saving review..." : lifecycle?.latest_visit?.feedback ? "Update Review" : "Save Review"}
          </Button>
        </form>
      ) : (
        <p className="rounded-xl border border-black/10 bg-[var(--crayz-cream)] px-4 py-3 text-sm text-[var(--crayz-ink-muted)]">
          Went here or booked this? Click <strong>I&apos;m here now</strong>,{" "}
          <strong>I&apos;ve already experienced this</strong>, or{" "}
          <strong>Record booking</strong> above to unlock star ratings and reviews.
        </p>
      )}

      {reviewsData && reviewsData.reviews.length > 0 ? (
        <div className="space-y-3 pt-1">
          {reviewsData.reviews.map((rev) => (
            <div
              key={rev.id}
              className="rounded-2xl border border-black/10 bg-white p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-[var(--crayz-ink)]">
                    {rev.author_name}
                  </span>
                  <div className="flex items-center gap-0.5" aria-label={`${rev.rating} stars`}>
                    {[1, 2, 3, 4, 5].map((s) => (
                      <Star
                        key={s}
                        className={`h-3.5 w-3.5 ${
                          s <= rev.rating
                            ? "fill-amber-400 text-amber-500"
                            : "text-gray-200"
                        }`}
                      />
                    ))}
                  </div>
                </div>
                <span className="text-xs text-[var(--crayz-ink-muted)]">
                  {new Date(rev.created_at).toLocaleDateString("en-IN", {
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                  })}
                </span>
              </div>
              {rev.comment ? (
                <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink)]">
                  {rev.comment}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}
    </Card>
  );
}

"use client";

import { useState } from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import {
  Compass,
  HeartPulse,
  Landmark,
  Mountain,
  Palette,
  RotateCcw,
  Share2,
  Sparkles,
  Trees,
  Users,
  Utensils,
} from "lucide-react";

import { AchievementCard } from "@/components/gamification/achievement-card";
import { XpProgress } from "@/components/gamification/xp-progress";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type {
  CompletenessResult,
  GamificationSummary,
  PersonalityResult,
} from "@/lib/onboarding/types";

const ICON_BY_NAME = {
  trees: Trees,
  mountain: Mountain,
  landmark: Landmark,
  palette: Palette,
  utensils: Utensils,
  users: Users,
  "heart-pulse": HeartPulse,
  compass: Compass,
  sparkles: Sparkles,
} as const;

interface PersonalityRevealProps {
  personality: PersonalityResult;
  completeness: CompletenessResult;
  isAuthenticated: boolean;
  gamification?: GamificationSummary | null;
  xpAwardedNow?: number;
  selectedInterests: string[];
  explorationPreference: string | null;
  onRetake: () => void;
}

export function PersonalityReveal({
  personality,
  completeness,
  isAuthenticated,
  gamification,
  xpAwardedNow = 0,
  selectedInterests,
  explorationPreference,
  onRetake,
}: PersonalityRevealProps) {
  const prefersReduced = useReducedMotion();
  const [shareOpen, setShareOpen] = useState(false);
  const Icon =
    ICON_BY_NAME[personality.icon_name as keyof typeof ICON_BY_NAME] ?? Compass;

  const firstAchievement = gamification?.achievements[0];

  return (
    <motion.div
      initial={prefersReduced ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
      className="space-y-6"
    >
      <Card className="overflow-hidden border-none bg-[var(--crayz-forest)] p-6 text-[var(--crayz-cream)] sm:p-10">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <Badge variant="lime">YOUR CRAYZ PERSONALITY</Badge>
          <span className="text-xs font-medium text-[var(--crayz-sage)]">
            Rule {personality.rule_version} · Fun Exploration Profile
          </span>
        </div>

        <div className="mt-6 flex flex-col gap-6 sm:flex-row sm:items-center">
          <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-3xl bg-[var(--crayz-lime)] text-[var(--crayz-forest)]">
            <Icon className="h-10 w-10" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">
              {personality.primary_name}
            </h1>
            {personality.secondary_name ? (
              <p className="mt-1 text-sm font-semibold text-[var(--crayz-lime)]">
                Secondary affinity: {personality.secondary_name}
              </p>
            ) : null}
            <p className="mt-2 text-base font-medium text-[var(--crayz-sage)]">
              Follow your curiosity. Find your next adventure.
            </p>
          </div>
        </div>

        <p className="mt-6 max-w-2xl text-base leading-relaxed text-[var(--crayz-cream)]/95">
          {personality.template_description}
        </p>

        <div className="mt-6 flex flex-wrap gap-2">
          {selectedInterests.map((slug) => (
            <span
              key={slug}
              className="rounded-full border border-[var(--crayz-sage)]/40 bg-[var(--crayz-forest-soft)] px-3 py-1 text-xs font-semibold text-[var(--crayz-cream)]"
            >
              {slug.replaceAll("-", " ")}
            </span>
          ))}
          {explorationPreference ? (
            <span className="rounded-full bg-[var(--crayz-lime)] px-3 py-1 text-xs font-bold text-[var(--crayz-forest)]">
              {explorationPreference}
            </span>
          ) : null}
        </div>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="p-6">
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Profile Completeness
          </p>
          <div className="mt-2 flex items-baseline justify-between">
            <span className="text-3xl font-extrabold text-[var(--crayz-forest)]">
              {completeness.percentage}%
            </span>
            <span className="text-xs text-[var(--crayz-ink-muted)]">
              {completeness.completed_dimensions.length} of 8 dimensions
            </span>
          </div>
          <div
            className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-[var(--crayz-cream-warm)]"
            role="progressbar"
            aria-valuenow={completeness.percentage}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Profile completeness"
          >
            <div
              className="h-full rounded-full bg-[var(--crayz-forest)]"
              style={{ width: `${completeness.percentage}%` }}
            />
          </div>
          {completeness.suggested_next_action ? (
            <p className="mt-3 text-xs text-[var(--crayz-ink-muted)]">
              {completeness.suggested_next_action}
            </p>
          ) : null}
        </Card>

        {isAuthenticated && gamification ? (
          <div className="space-y-4">
            {xpAwardedNow > 0 ? (
              <div className="rounded-2xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-lime)]/55 px-4 py-3 text-sm font-extrabold text-[var(--crayz-forest)]">
                +{xpAwardedNow} XP earned! Welcome to your CRAYZ journey.
              </div>
            ) : null}
            <XpProgress gamification={gamification} />
            {firstAchievement ? <AchievementCard achievement={firstAchievement} /> : null}
          </div>
        ) : (
          <Card className="flex flex-col justify-between p-6">
            <div>
              <Badge variant="lime">Guest Preview</Badge>
              <h2 className="mt-3 text-lg font-extrabold text-[var(--crayz-forest)]">
                Save your CRAYZ personality and unlock your first achievement
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
                Join CRAYZME with Google to save these preferences, earn your 50 XP onboarding
                reward, and unlock the CRAYZ Journey Begins badge.
              </p>
            </div>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link href="/signup?returnTo=%2Fonboarding&transfer=1" className={buttonClasses("primary", "md")}>
                Join CRAYZME
              </Link>
              <Link href="/explore" className={buttonClasses("outline", "md")}>
                Continue exploring as a guest
              </Link>
            </div>
          </Card>
        )}
      </div>

      <Card className="flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <p className="text-sm font-bold text-[var(--crayz-forest)]">
            Ready to find experiences that match your {personality.primary_name} style?
          </p>
          <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
            This is a fun exploration profile — never a psychological assessment and never locks you
            out of other categories.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          {isAuthenticated ? (
            <Button type="button" variant="outline" size="md" onClick={() => setShareOpen(true)}>
              <Share2 className="h-4 w-4" aria-hidden="true" />
              Share Personality
            </Button>
          ) : null}
          <Link href="/discover" className={buttonClasses("secondary", "md")}>
            Find my next CRAYZ
          </Link>
          <Button variant="ghost" size="md" onClick={onRetake}>
            <RotateCcw className="h-4 w-4" aria-hidden="true" />
            Retake quiz
          </Button>
        </div>
      </Card>
      <SharePreviewModal
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        shareType="PERSONALITY_CARD"
        titleLabel="Share Your CRAYZ Personality"
      />
    </motion.div>
  );
}

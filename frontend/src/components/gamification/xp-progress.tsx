import type { GamificationSummary } from "@/lib/onboarding/types";

interface XpProgressProps {
  gamification: GamificationSummary;
  compact?: boolean;
}

export function XpProgress({ gamification, compact = false }: XpProgressProps) {
  return (
    <div className="rounded-2xl border border-[var(--crayz-border)] bg-white p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
            Current Level
          </p>
          <p className="mt-0.5 text-lg font-extrabold text-[var(--crayz-forest)]">
            {gamification.current_level}
          </p>
        </div>
        <div className="text-right">
          <p className="text-2xl font-extrabold text-[var(--crayz-forest)]">
            {gamification.xp_balance} XP
          </p>
          {gamification.next_level ? (
            <p className="text-xs text-[var(--crayz-ink-muted)]">
              {gamification.xp_to_next_level} XP to {gamification.next_level}
            </p>
          ) : (
            <p className="text-xs font-semibold text-[var(--crayz-forest)]">Top level reached</p>
          )}
        </div>
      </div>

      <div
        className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-[var(--crayz-cream-warm)]"
        role="progressbar"
        aria-valuenow={gamification.progress_percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Progress toward next exploration level"
      >
        <div
          className="h-full rounded-full bg-[var(--crayz-forest)] transition-all"
          style={{ width: `${gamification.progress_percent}%` }}
        />
      </div>

      {!compact && gamification.next_level_threshold ? (
        <div className="mt-2 flex justify-between text-[11px] font-medium text-[var(--crayz-ink-muted)]">
          <span>{gamification.current_level}</span>
          <span>
            {gamification.next_level} ({gamification.next_level_threshold} XP)
          </span>
        </div>
      ) : null}
    </div>
  );
}

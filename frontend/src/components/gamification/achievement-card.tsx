import type { EarnedAchievement } from "@/lib/onboarding/types";

export function AchievementCard({ achievement }: { achievement: EarnedAchievement }) {
  return (
    <div className="flex items-start gap-4 rounded-2xl border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-4">
      <div
        className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[var(--crayz-forest)]"
        aria-hidden="true"
      >
        <svg viewBox="0 0 40 40" className="h-8 w-8" fill="none">
          <circle cx="20" cy="20" r="16" stroke="#DFFF72" strokeWidth="2.5" />
          <path
            d="M14 20.5L18.2 24.5L26.5 15.5"
            stroke="#DFFF72"
            strokeWidth="2.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
          Achievement Unlocked
        </p>
        <h3 className="mt-0.5 text-base font-extrabold text-[var(--crayz-forest)]">
          {achievement.title}
        </h3>
        <p className="mt-1 text-xs leading-relaxed text-[var(--crayz-ink-muted)]">
          {achievement.description}
        </p>
      </div>
    </div>
  );
}

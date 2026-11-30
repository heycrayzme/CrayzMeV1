"use client";

import { Award, EyeOff, History, Share2, Shield, Sparkles, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AchievementBadge } from "@/components/gamification/achievement-badge";
import { SharePreviewModal } from "@/components/sharing/share-preview-modal";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import {
  fetchAchievementCatalog,
  fetchGamificationSummary,
  fetchGamificationXPHistory,
  updateGamificationPreferences,
} from "@/lib/gamification/client";
import type {
  AchievementCatalogItem,
  GamificationPreferences,
  GamificationSummaryResponse,
  XPHistoryResponse,
} from "@/lib/gamification/types";

export function ProgressionPanel() {
  const { status, getFreshIdToken } = useAuth();
  const [summary, setSummary] = useState<GamificationSummaryResponse | null>(null);
  const [catalog, setCatalog] = useState<AchievementCatalogItem[]>([]);
  const [history, setHistory] = useState<XPHistoryResponse | null>(null);
  const [historyOffset, setHistoryOffset] = useState(0);
  const [shareAchievementCode, setShareAchievementCode] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (status !== "authenticated") return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const token = await getFreshIdToken();
      const [sumData, catData, histData] = await Promise.all([
        fetchGamificationSummary(token),
        fetchAchievementCatalog(token),
        fetchGamificationXPHistory(token, 10, historyOffset),
      ]);
      setSummary(sumData);
      setCatalog(catData);
      setHistory(histData);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not load progression.");
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken, historyOffset, status]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function handlePrefToggle(key: keyof GamificationPreferences, value: boolean) {
    try {
      const token = await getFreshIdToken();
      const updated = await updateGamificationPreferences(token, { [key]: value });
      setSummary((prev) => (prev ? { ...prev, preferences: updated } : prev));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not update preference.");
    }
  }

  if (loading && !summary) {
    return (
      <Card className="p-6">
        <p className="text-sm text-[var(--crayz-ink-muted)]">Loading your progression...</p>
      </Card>
    );
  }

  if (!summary) return null;

  const prefs = summary.preferences ?? {
    hide_xp_display: false,
    hide_achievement_progress: false,
    disable_celebratory_animations: false,
    disable_achievement_notifications: false,
  };
  const earnedList = catalog.filter((a) => a.earned);
  const lockedList = catalog.filter((a) => !a.earned);

  return (
    <div className="space-y-6" data-testid="progression-panel">
      {errorMsg ? (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900">
          {errorMsg}
        </div>
      ) : null}

      {/* Explorer Level & XP Card */}
      {!prefs.hide_xp_display ? (
        <Card className="space-y-4 border border-[var(--crayz-forest)]/20 bg-white p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <Trophy className="h-5 w-5 text-[var(--crayz-forest)]" aria-hidden="true" />
                <h2 className="text-lg font-extrabold text-[var(--crayz-forest)]">
                  Explorer Level: {summary.current_level}
                </h2>
              </div>
              <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                Highest achieved: {summary.highest_level ?? summary.current_level} ·{" "}
                {summary.active_stamps_count ?? 0} Passport stamp(s) ·{" "}
                {summary.verified_categories_count ?? 0} verified categor
                {(summary.verified_categories_count ?? 0) === 1 ? "y" : "ies"}
              </p>
            </div>
            <Badge variant="lime" className="text-sm font-extrabold" data-testid="xp-balance-badge">
              {summary.xp_balance} XP
            </Badge>
          </div>

          <div className="space-y-1.5">
            <div
              className="h-3 w-full overflow-hidden rounded-full bg-[var(--crayz-cream)]"
              role="progressbar"
              aria-valuenow={summary.progress_percent}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label="Explorer level progress"
            >
              <div
                className={`h-full rounded-full bg-[var(--crayz-forest)] ${
                  prefs.disable_celebratory_animations
                    ? ""
                    : "transition-all duration-300 motion-reduce:transition-none"
                }`}
                style={{ width: `${summary.progress_percent}%` }}
              />
            </div>
            <p className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
              {summary.next_level
                ? `${summary.xp_to_next_level} XP to reach ${summary.next_level} (${summary.next_level_threshold} XP)`
                : "You've reached CRAYZ Legend — keep exploring and collecting new experiences!"}
            </p>
          </div>
        </Card>
      ) : (
        <Card className="flex items-center justify-between border border-[var(--crayz-forest)]/15 bg-[var(--crayz-cream)] p-4">
          <div className="flex items-center gap-2 text-xs font-bold text-[var(--crayz-forest)]">
            <EyeOff className="h-4 w-4" aria-hidden="true" />
            XP display is hidden. Your rewards continue recording safely in the background.
          </div>
        </Card>
      )}

      {/* Earned & Locked Achievements */}
      {!prefs.hide_achievement_progress ? (
        <Card className="space-y-5 border border-[var(--crayz-forest)]/15 bg-white p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
              <Award className="h-5 w-5" aria-hidden="true" />
              Achievements ({earnedList.length} earned · {lockedList.length} available)
            </h3>
          </div>

          {earnedList.length > 0 ? (
            <div className="space-y-2">
              <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
                Earned
              </p>
              <div className="grid gap-3 sm:grid-cols-2" data-testid="earned-achievements-grid">
                {earnedList.map((ach) => (
                  <div
                    key={ach.code}
                    className="flex items-center gap-3 rounded-xl border border-[var(--crayz-forest)]/20 bg-[var(--crayz-cream)] p-3"
                  >
                    <AchievementBadge title={ach.title} iconKey={ach.icon_key} earned size="sm" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-extrabold text-[var(--crayz-forest)]">
                        {ach.title}
                      </p>
                      <p className="text-xs text-[var(--crayz-ink-muted)]">{ach.description}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setShareAchievementCode(ach.code)}
                      className="shrink-0 rounded-lg border border-[var(--crayz-forest)]/20 bg-white px-2.5 py-1 text-[11px] font-semibold text-[var(--crayz-forest)] hover:bg-[var(--crayz-lime)]/20"
                    >
                      <Share2 className="mr-1 inline h-3 w-3" aria-hidden="true" />
                      Share
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          <div className="space-y-2">
            <p className="text-xs font-bold uppercase tracking-wider text-[var(--crayz-ink-muted)]">
              Available Milestones
            </p>
            <div className="grid gap-3 sm:grid-cols-2" data-testid="locked-achievements-grid">
              {lockedList.slice(0, 8).map((ach) => (
                <div
                  key={ach.code}
                  className="flex items-center gap-3 rounded-xl border border-[var(--crayz-forest)]/10 bg-white p-3"
                >
                  <AchievementBadge
                    title={ach.title}
                    iconKey={ach.icon_key}
                    earned={false}
                    size="sm"
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-xs font-extrabold text-[var(--crayz-forest)]">
                        {ach.title}
                      </p>
                      <span className="text-[11px] font-bold text-[var(--crayz-ink-muted)]">
                        {ach.current_progress}/{ach.target_progress}
                      </span>
                    </div>
                    <p className="text-[11px] text-[var(--crayz-ink-muted)]">
                      {ach.criteria_summary}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </Card>
      ) : null}

      {/* XP Activity History (with transparent reversals) */}
      {!prefs.hide_xp_display && history ? (
        <Card className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-6">
          <h3 className="flex items-center gap-2 text-base font-extrabold text-[var(--crayz-forest)]">
            <History className="h-4 w-4" aria-hidden="true" />
            XP Activity History ({history.total_count})
          </h3>
          {history.items.length === 0 ? (
            <p className="text-xs text-[var(--crayz-ink-muted)]">No XP entries recorded yet.</p>
          ) : (
            <div className="space-y-2" data-testid="xp-history-list">
              {history.items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-3 rounded-xl border border-[var(--crayz-forest)]/10 bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs"
                >
                  <div>
                    <p className="font-bold text-[var(--crayz-forest)]">{item.description}</p>
                    <p className="text-[11px] text-[var(--crayz-ink-muted)]">
                      {new Date(item.effective_at).toLocaleDateString("en-IN", {
                        day: "numeric",
                        month: "short",
                        year: "numeric",
                      })}
                    </p>
                  </div>
                  <span
                    className={`font-extrabold ${
                      item.xp_delta >= 0 ? "text-emerald-800" : "text-amber-800"
                    }`}
                  >
                    {item.xp_delta >= 0 ? `+${item.xp_delta}` : item.xp_delta} XP
                  </span>
                </div>
              ))}
            </div>
          )}
          {history.total_count > 10 ? (
            <div className="flex gap-2 pt-1">
              <button
                type="button"
                disabled={historyOffset === 0}
                onClick={() => setHistoryOffset((o) => Math.max(0, o - 10))}
                className="rounded-lg border border-[var(--crayz-forest)]/20 px-3 py-1 text-xs font-bold disabled:opacity-50"
              >
                Newer
              </button>
              <button
                type="button"
                disabled={historyOffset + 10 >= history.total_count}
                onClick={() => setHistoryOffset((o) => o + 10)}
                className="rounded-lg border border-[var(--crayz-forest)]/20 px-3 py-1 text-xs font-bold disabled:opacity-50"
              >
                Older
              </button>
            </div>
          ) : null}
        </Card>
      ) : null}

      {/* Healthy Gamification Controls */}
      <Card
        className="space-y-3 border border-[var(--crayz-forest)]/15 bg-white p-6"
        data-testid="gamification-preferences-panel"
      >
        <h3 className="flex items-center gap-2 text-sm font-extrabold uppercase tracking-wider text-[var(--crayz-forest)]">
          <Shield className="h-4 w-4" aria-hidden="true" />
          Healthy Gamification Preferences
        </h3>
        <p className="text-xs text-[var(--crayz-ink-muted)]">
          XP and achievements are optional motivation — hide them anytime without losing your
          progress or Passport stamps.
        </p>
        <div className="grid gap-2 sm:grid-cols-2">
          <label className="flex items-center justify-between rounded-xl bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-bold text-[var(--crayz-forest)]">
            <span>Hide XP &amp; level displays</span>
            <input
              type="checkbox"
              checked={prefs.hide_xp_display}
              onChange={(e) => void handlePrefToggle("hide_xp_display", e.target.checked)}
              data-testid="toggle-hide-xp"
            />
          </label>
          <label className="flex items-center justify-between rounded-xl bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-bold text-[var(--crayz-forest)]">
            <span>Hide achievement progress</span>
            <input
              type="checkbox"
              checked={prefs.hide_achievement_progress}
              onChange={(e) =>
                void handlePrefToggle("hide_achievement_progress", e.target.checked)
              }
              data-testid="toggle-hide-achievements"
            />
          </label>
          <label className="flex items-center justify-between rounded-xl bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-bold text-[var(--crayz-forest)]">
            <span>Disable celebratory animations</span>
            <input
              type="checkbox"
              checked={prefs.disable_celebratory_animations}
              onChange={(e) =>
                void handlePrefToggle("disable_celebratory_animations", e.target.checked)
              }
            />
          </label>
          <label className="flex items-center justify-between rounded-xl bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-bold text-[var(--crayz-forest)]">
            <span>Mute achievement notifications</span>
            <input
              type="checkbox"
              checked={prefs.disable_achievement_notifications}
              onChange={(e) =>
                void handlePrefToggle("disable_achievement_notifications", e.target.checked)
              }
            />
          </label>
        </div>
        <p className="flex items-center gap-1 text-[11px] text-[var(--crayz-ink-muted)]">
          <Sparkles className="h-3 w-3" aria-hidden="true" />
          No streaks, no login penalties, and no public leaderboards.
        </p>
      </Card>
      <SharePreviewModal
        open={Boolean(shareAchievementCode)}
        onClose={() => setShareAchievementCode(null)}
        shareType="ACHIEVEMENT_CARD"
        sourceId={shareAchievementCode}
        titleLabel="Share Earned Achievement"
      />
    </div>
  );
}

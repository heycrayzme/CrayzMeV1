"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2 } from "lucide-react";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError, fetchCategories } from "@/lib/api-client";
import { fetchMyPreferences, patchMyPreferences } from "@/lib/auth/auth-client";
import type { CategoryPublic } from "@/lib/types";

const COMPANION_OPTIONS = ["SOLO", "PARTNER", "FAMILY", "FRIENDS", "NEW_PEOPLE"] as const;
const TRANSPORT_OPTIONS = [
  "CAR",
  "MOTORCYCLE",
  "PUBLIC_TRANSPORT",
  "WALKING",
  "CYCLING",
  "FLEXIBLE",
] as const;
const EXPLORATION_OPTIONS = ["FAMILIAR", "BALANCED", "ADVENTUROUS"] as const;
const FORMAT_OPTIONS = ["DIY", "HOSTED", "BOTH"] as const;

function PreferencesContent() {
  const { getFreshIdToken } = useAuth();
  const [categories, setCategories] = useState<CategoryPublic[]>([]);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedCompanions, setSelectedCompanions] = useState<string[]>([]);
  const [selectedTransport, setSelectedTransport] = useState<string[]>([]);
  const [budgetMaxInr, setBudgetMaxInr] = useState<string>("");
  const [durationMinutes, setDurationMinutes] = useState<string>("");
  const [exploration, setExploration] = useState<string>("");
  const [format, setFormat] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const token = await getFreshIdToken();
        if (!token) return;
        const [catRes, prefRes] = await Promise.all([
          fetchCategories(),
          fetchMyPreferences(token),
        ]);
        if (!active) return;
        setCategories(catRes.items);
        setSelectedCategories(prefRes.preferred_categories);
        setSelectedCompanions(prefRes.preferred_companion_modes);
        setSelectedTransport(prefRes.preferred_transport);
        setBudgetMaxInr(
          prefRes.budget_max_minor !== null ? String(Math.round(prefRes.budget_max_minor / 100)) : "",
        );
        setDurationMinutes(
          prefRes.preferred_duration_minutes !== null
            ? String(prefRes.preferred_duration_minutes)
            : "",
        );
        setExploration(prefRes.exploration_preference ?? "");
        setFormat(prefRes.preferred_experience_format ?? "");
      } catch (err) {
        if (active) {
          setError(err instanceof ApiClientError ? err.message : "Could not load preferences.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [getFreshIdToken]);

  const toggleItem = (list: string[], value: string, setter: (next: string[]) => void) => {
    setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const token = await getFreshIdToken();
      if (!token) {
        setError("Session expired. Please sign in again.");
        return;
      }
      await patchMyPreferences(token, {
        preferred_categories: selectedCategories,
        preferred_companion_modes: selectedCompanions,
        preferred_transport: selectedTransport,
        budget_max_minor: budgetMaxInr.trim() ? Number(budgetMaxInr) * 100 : null,
        preferred_duration_minutes: durationMinutes.trim() ? Number(durationMinutes) : null,
        exploration_preference: exploration || null,
        preferred_experience_format: format || null,
      });
      setMessage("Preferences saved.");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not save preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
      <Link
        href="/profile"
        className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to My Profile
      </Link>

      <div className="mt-4">
        <Badge variant="sage">Account Management</Badge>
        <h1 className="mt-2 text-3xl font-extrabold text-[var(--crayz-forest)]">
          My Preferences
        </h1>
        <p className="mt-1 text-sm text-[var(--crayz-ink-muted)]">
          Only fields you explicitly choose are saved. Unselected preferences stay unset.
        </p>
      </div>

      {loading ? (
        <Card className="mt-8 p-8">
          <Skeleton className="h-48 w-full" />
        </Card>
      ) : (
        <Card className="mt-8 p-6 sm:p-8">
          <form onSubmit={(e) => void handleSave(e)} className="space-y-6">
            <div>
              <p className="text-sm font-bold text-[var(--crayz-forest)]">Interests</p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {categories.map((cat) => {
                  const active = selectedCategories.includes(cat.slug);
                  return (
                    <Button
                      key={cat.id}
                      type="button"
                      variant={active ? "primary" : "outline"}
                      size="sm"
                      onClick={() =>
                        toggleItem(selectedCategories, cat.slug, setSelectedCategories)
                      }
                    >
                      {cat.name}
                    </Button>
                  );
                })}
              </div>
            </div>

            <div>
              <p className="text-sm font-bold text-[var(--crayz-forest)]">Preferred companions</p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {COMPANION_OPTIONS.map((mode) => (
                  <Button
                    key={mode}
                    type="button"
                    variant={selectedCompanions.includes(mode) ? "primary" : "outline"}
                    size="sm"
                    onClick={() =>
                      toggleItem(selectedCompanions, mode, setSelectedCompanions)
                    }
                  >
                    {mode.replaceAll("_", " ")}
                  </Button>
                ))}
              </div>
            </div>

            <div>
              <p className="text-sm font-bold text-[var(--crayz-forest)]">Preferred transport</p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {TRANSPORT_OPTIONS.map((mode) => (
                  <Button
                    key={mode}
                    type="button"
                    variant={selectedTransport.includes(mode) ? "primary" : "outline"}
                    size="sm"
                    onClick={() =>
                      toggleItem(selectedTransport, mode, setSelectedTransport)
                    }
                  >
                    {mode.replaceAll("_", " ")}
                  </Button>
                ))}
              </div>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                Typical budget per person (INR, optional)
                <input
                  type="number"
                  min={0}
                  value={budgetMaxInr}
                  onChange={(e) => setBudgetMaxInr(e.target.value)}
                  placeholder="e.g., 500"
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal text-[var(--crayz-charcoal)]"
                />
              </label>

              <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                Typical available time (minutes, optional)
                <input
                  type="number"
                  min={15}
                  max={1440}
                  value={durationMinutes}
                  onChange={(e) => setDurationMinutes(e.target.value)}
                  placeholder="e.g., 120"
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal text-[var(--crayz-charcoal)]"
                />
              </label>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                Exploration preference
                <select
                  value={exploration}
                  onChange={(e) => setExploration(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal text-[var(--crayz-charcoal)]"
                >
                  <option value="">Not specified</option>
                  {EXPLORATION_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-sm font-bold text-[var(--crayz-forest)]">
                Experience format
                <select
                  value={format}
                  onChange={(e) => setFormat(e.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm font-normal text-[var(--crayz-charcoal)]"
                >
                  <option value="">Not specified</option>
                  {FORMAT_OPTIONS.map((opt) => (
                    <option key={opt} value={opt}>
                      {opt}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            {message ? (
              <p className="flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)]">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                {message}
              </p>
            ) : null}

            {error ? (
              <p role="alert" className="text-sm font-semibold text-red-700">
                {error}
              </p>
            ) : null}

            <Button type="submit" variant="primary" disabled={saving}>
              {saving ? "Saving..." : "Save preferences"}
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}

export default function PreferencesPage() {
  return (
    <ProtectedRoute>
      <PreferencesContent />
    </ProtectedRoute>
  );
}

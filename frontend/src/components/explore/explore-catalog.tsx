"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertTriangle, Clock, Compass, MapPin, RefreshCw, ShieldCheck } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiClientError, fetchCategories, fetchExperiences } from "@/lib/api-client";
import { formatCurrencyRange, formatDurationMinutes } from "@/lib/format";
import type { CategoryPublic, ExperienceSummary, PaginationMeta } from "@/lib/types";

interface ExploreCatalogProps {
  initialCategory?: string;
}

export function ExploreCatalog({ initialCategory }: ExploreCatalogProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const activeCategory = searchParams.get("category") ?? initialCategory ?? "";
  const activeType = searchParams.get("experience_type") ?? "";
  const activeQuery = searchParams.get("q") ?? "";
  const activeLocality = searchParams.get("locality") ?? "";
  const activeCostMax = searchParams.get("cost_max_minor") ?? "";
  const activeDurationMax = searchParams.get("duration_max_minutes") ?? "";
  const activeDifficulty = searchParams.get("difficulty") ?? "";
  const currentPage = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);

  const [searchInput, setSearchInput] = useState(activeQuery);
  const [categories, setCategories] = useState<CategoryPublic[]>([]);
  const [experiences, setExperiences] = useState<ExperienceSummary[]>([]);
  const [pagination, setPagination] = useState<PaginationMeta | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setErrorMessage(null);
    try {
      const [catRes, expRes] = await Promise.all([
        fetchCategories(),
        fetchExperiences({
          page: currentPage,
          pageSize: 12,
          category: activeCategory || undefined,
          experienceType: activeType || undefined,
          q: activeQuery || undefined,
          locality: activeLocality || undefined,
          costMaxMinor: activeCostMax ? Number(activeCostMax) : undefined,
          durationMaxMinutes: activeDurationMax ? Number(activeDurationMax) : undefined,
          difficulty: activeDifficulty || undefined,
        }),
      ]);
      setCategories(catRes.items);
      setExperiences(expRes.items);
      setPagination(expRes.pagination);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("Could not load experiences right now. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  }, [
    activeCategory,
    activeCostMax,
    activeDifficulty,
    activeDurationMax,
    activeLocality,
    activeQuery,
    activeType,
    currentPage,
  ]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const updateFilter = (next: {
    category?: string;
    experience_type?: string;
    q?: string;
    locality?: string;
    cost_max_minor?: string;
    duration_max_minutes?: string;
    difficulty?: string;
    page?: number;
  }) => {
    const params = new URLSearchParams();
    const cat = next.category !== undefined ? next.category : activeCategory;
    const type = next.experience_type !== undefined ? next.experience_type : activeType;
    const q = next.q !== undefined ? next.q : activeQuery;
    const loc = next.locality !== undefined ? next.locality : activeLocality;
    const cost = next.cost_max_minor !== undefined ? next.cost_max_minor : activeCostMax;
    const dur =
      next.duration_max_minutes !== undefined ? next.duration_max_minutes : activeDurationMax;
    const diff = next.difficulty !== undefined ? next.difficulty : activeDifficulty;
    const page = next.page ?? 1;

    if (cat) params.set("category", cat);
    if (type) params.set("experience_type", type);
    if (q) params.set("q", q);
    if (loc) params.set("locality", loc);
    if (cost) params.set("cost_max_minor", cost);
    if (dur) params.set("duration_max_minutes", dur);
    if (diff) params.set("difficulty", diff);
    if (page > 1) params.set("page", String(page));

    const qs = params.toString();
    router.push(`/explore${qs ? `?${qs}` : ""}`);
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-4 rounded-2xl border border-[var(--crayz-border)] bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm font-semibold text-[var(--crayz-forest)]">Filter by category</p>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Experience type filter">
            {["", "DIY", "HOSTED", "BOTH"].map((typeVal) => (
              <Button
                key={typeVal || "ALL"}
                variant={activeType === typeVal ? "secondary" : "outline"}
                size="sm"
                onClick={() => updateFilter({ experience_type: typeVal, page: 1 })}
              >
                {typeVal || "All modes"}
              </Button>
            ))}
          </div>
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Category filter">
          <Button
            variant={!activeCategory ? "primary" : "outline"}
            size="sm"
            onClick={() => updateFilter({ category: "", page: 1 })}
          >
            All categories
          </Button>
          {categories.map((cat) => (
            <Button
              key={cat.id}
              variant={activeCategory === cat.slug ? "primary" : "outline"}
              size="sm"
              onClick={() => updateFilter({ category: cat.slug, page: 1 })}
            >
              {cat.name}
            </Button>
          ))}
        </div>

        <div className="grid gap-3 border-t border-[var(--crayz-border)] pt-4 sm:grid-cols-2 lg:grid-cols-5">
          <form
            className="flex gap-2 lg:col-span-2"
            onSubmit={(e) => {
              e.preventDefault();
              updateFilter({ q: searchInput.trim(), page: 1 });
            }}
          >
            <input
              type="search"
              aria-label="Search experiences"
              placeholder="Search places or activities..."
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              className="w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
            />
            <Button type="submit" size="sm" variant="secondary">
              Search
            </Button>
          </form>

          <select
            aria-label="Filter by cost"
            value={activeCostMax}
            onChange={(e) => updateFilter({ cost_max_minor: e.target.value, page: 1 })}
            className="rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
          >
            <option value="">Any cost</option>
            <option value="0">Free only</option>
            <option value="15000">Up to ₹150</option>
            <option value="50000">Up to ₹500</option>
          </select>

          <select
            aria-label="Filter by duration"
            value={activeDurationMax}
            onChange={(e) => updateFilter({ duration_max_minutes: e.target.value, page: 1 })}
            className="rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
          >
            <option value="">Any duration</option>
            <option value="60">Up to 1 hr</option>
            <option value="90">Up to 1.5 hrs</option>
            <option value="120">Up to 2 hrs</option>
          </select>

          <select
            aria-label="Filter by difficulty"
            value={activeDifficulty}
            onChange={(e) => updateFilter({ difficulty: e.target.value, page: 1 })}
            className="rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm text-[var(--crayz-forest)]"
          >
            <option value="">Any difficulty</option>
            <option value="EASY">Easy</option>
            <option value="MODERATE">Moderate</option>
            <option value="CHALLENGING">Challenging</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3" aria-label="Loading experiences">
          {Array.from({ length: 3 }).map((_, idx) => (
            <Card key={idx} className="space-y-4">
              <Skeleton className="h-6 w-24" />
              <Skeleton className="h-7 w-3/4" />
              <Skeleton className="h-16 w-full" />
              <Skeleton className="h-10 w-32" />
            </Card>
          ))}
        </div>
      ) : errorMessage ? (
        <Card className="border-amber-700/30 bg-amber-50/70 p-8 text-center" role="alert">
          <AlertTriangle className="mx-auto h-8 w-8 text-amber-800" aria-hidden="true" />
          <h2 className="mt-3 text-lg font-bold text-[var(--crayz-charcoal)]">
            Unable to load catalogue
          </h2>
          <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">{errorMessage}</p>
          <Button variant="secondary" size="md" className="mt-5" onClick={() => void loadData()}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Retry
          </Button>
        </Card>
      ) : experiences.length === 0 ? (
        <Card className="p-10 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--crayz-cream)] text-[var(--crayz-forest)]">
            <Compass className="h-7 w-7" aria-hidden="true" />
          </div>
          <h2 className="mt-4 text-xl font-bold text-[var(--crayz-forest)]">
            Verified Bengaluru experiences are being reviewed
          </h2>
          <p className="mx-auto mt-2 max-w-xl text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            CRAYZME only publishes experiences after verifying costs, opening hours, access rules,
            and safety information. No unverified draft places are shown here.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            {(activeCategory || activeType) ? (
              <Button
                variant="outline"
                size="md"
                onClick={() => updateFilter({ category: "", experience_type: "", page: 1 })}
              >
                Clear filters
              </Button>
            ) : null}
            <Link href="/about" className={buttonClasses("secondary", "md")}>
              How verification works
            </Link>
          </div>
        </Card>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {experiences.map((exp) => (
              <Card key={exp.id} className="flex flex-col justify-between">
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge variant="lime">{exp.experience_type}</Badge>
                    <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--crayz-forest)]">
                      <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      Verified
                    </span>
                  </div>
                  <h2 className="mt-4 text-xl font-bold text-[var(--crayz-forest)]">{exp.title}</h2>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
                    {exp.short_description}
                  </p>
                  <div className="mt-4 space-y-1.5 text-xs text-[var(--crayz-charcoal)]">
                    <p className="flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-[var(--crayz-forest)]" aria-hidden="true" />
                      {exp.location_name}, {exp.city}
                    </p>
                    <p className="flex items-center gap-1.5">
                      <Clock className="h-3.5 w-3.5 text-[var(--crayz-forest)]" aria-hidden="true" />
                      {formatDurationMinutes(exp.estimated_duration_minutes)} ·{" "}
                      {formatCurrencyRange(
                        exp.estimated_cost_min_minor,
                        exp.estimated_cost_max_minor,
                        exp.currency,
                      )}
                    </p>
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-[var(--crayz-border)]">
                  <Link
                    href={`/experiences/${encodeURIComponent(exp.slug)}`}
                    className={buttonClasses("secondary", "sm")}
                  >
                    View details
                  </Link>
                </div>
              </Card>
            ))}
          </div>

          {pagination && pagination.total_pages > 1 ? (
            <div className="flex items-center justify-between border-t border-[var(--crayz-border)] pt-6">
              <p className="text-sm text-[var(--crayz-ink-muted)]">
                Page {pagination.page} of {pagination.total_pages} ({pagination.total_items} total)
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={pagination.page <= 1}
                  onClick={() => updateFilter({ page: pagination.page - 1 })}
                >
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={pagination.page >= pagination.total_pages}
                  onClick={() => updateFilter({ page: pagination.page + 1 })}
                >
                  Next
                </Button>
              </div>
            </div>
          ) : null}
        </div>
      )}
    </div>
  );
}

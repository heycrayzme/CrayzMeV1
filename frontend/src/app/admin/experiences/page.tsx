"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Plus, ShieldAlert, ShieldCheck } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import { type AdminExperienceSummary, fetchAdminExperiences } from "@/lib/admin/client";

export default function AdminExperiencesPage() {
  const { status, getFreshIdToken } = useAuth();
  const [items, setItems] = useState<AdminExperienceSummary[]>([]);
  const [q, setQ] = useState("");
  const [pubFilter, setPubFilter] = useState("");
  const [incompleteOnly, setIncompleteOnly] = useState(false);
  const [staleOnly, setStaleOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (status !== "authenticated") {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      if (!token) throw new Error("Missing token");
      const res = await fetchAdminExperiences(token, {
        q: q.trim() || undefined,
        status: pubFilter || undefined,
        incomplete: incompleteOnly,
        stale: staleOnly,
      });
      setItems(res.items);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Administrator or Reviewer role is required to access this workspace.",
      );
    } finally {
      setLoading(false);
    }
  }, [getFreshIdToken, incompleteOnly, pubFilter, q, staleOnly, status]);

  useEffect(() => {
    if (status !== "loading") {
      void load();
    }
  }, [load, status]);

  if (status !== "authenticated") {
    return (
      <div className="mx-auto max-w-4xl px-4 py-12">
        <Card className="p-8 text-center">
          <ShieldAlert className="mx-auto h-10 w-10 text-[var(--crayz-forest)]" aria-hidden="true" />
          <h1 className="mt-3 text-2xl font-extrabold text-[var(--crayz-forest)]">
            Admin Experience Workspace
          </h1>
          <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
            Sign in with an authorized CRAYZME administrator or reviewer account to continue.
          </p>
          <Link href="/login?returnTo=/admin/experiences" className={`${buttonClasses("primary", "md")} mt-4`}>
            Log in
          </Link>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Badge variant="forest">Editorial &amp; Verification</Badge>
          <h1 className="mt-2 text-3xl font-extrabold text-[var(--crayz-forest)]">
            Experience Catalogue Admin
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/admin/experiences/review" className={buttonClasses("outline", "sm")}>
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Review Queue
          </Link>
          <Link href="/admin/experiences/new" className={buttonClasses("primary", "sm")}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            New Draft
          </Link>
        </div>
      </div>

      <Card className="mt-6 flex flex-wrap items-center gap-3 p-4">
        <input
          type="search"
          placeholder="Search title, slug, or locality..."
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="flex-1 rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm"
        />
        <select
          value={pubFilter}
          onChange={(e) => setPubFilter(e.target.value)}
          className="rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm"
        >
          <option value="">All statuses</option>
          <option value="DRAFT">Draft</option>
          <option value="REVIEW_REQUIRED">Review Required</option>
          <option value="VERIFIED">Verified</option>
          <option value="PUBLISHED">Published</option>
          <option value="SUSPENDED">Suspended</option>
          <option value="REJECTED">Rejected</option>
        </select>
        <label className="inline-flex items-center gap-1.5 text-xs font-medium">
          <input
            type="checkbox"
            checked={incompleteOnly}
            onChange={(e) => setIncompleteOnly(e.target.checked)}
          />
          Incomplete
        </label>
        <label className="inline-flex items-center gap-1.5 text-xs font-medium">
          <input
            type="checkbox"
            checked={staleOnly}
            onChange={(e) => setStaleOnly(e.target.checked)}
          />
          Stale (&gt;90d)
        </label>
        <Button size="sm" variant="secondary" onClick={() => void load()}>
          Apply
        </Button>
      </Card>

      {error ? (
        <Card className="mt-6 border-red-200 bg-red-50 p-6 text-sm font-semibold text-red-800">
          {error}
        </Card>
      ) : loading ? (
        <p className="mt-6 text-sm text-[var(--crayz-ink-muted)]">Loading records...</p>
      ) : (
        <div className="mt-6 space-y-3">
          {items.map((exp) => (
            <Card key={exp.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    href={`/admin/experiences/${exp.id}`}
                    className="text-base font-bold text-[var(--crayz-forest)] hover:underline"
                  >
                    {exp.title}
                  </Link>
                  <Badge variant={exp.publication_status === "PUBLISHED" ? "lime" : "outline"}>
                    {exp.publication_status}
                  </Badge>
                  <Badge variant="outline">{exp.verification_status}</Badge>
                  <Badge variant="outline">Risk: {exp.risk_level}</Badge>
                </div>
                <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">
                  /{exp.slug} · {exp.locality ?? exp.city} · {exp.experience_type} ·{" "}
                  {exp.source_count} sources
                </p>
                {exp.publication_blockers.length > 0 && exp.publication_status !== "PUBLISHED" ? (
                  <p className="mt-1 text-xs text-amber-800">
                    Blocker: {exp.publication_blockers[0]}
                  </p>
                ) : null}
              </div>
              <Link href={`/admin/experiences/${exp.id}`} className={buttonClasses("outline", "sm")}>
                Manage
              </Link>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

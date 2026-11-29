"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { type AdminExperienceSummary, fetchAdminExperiences } from "@/lib/admin/client";

export default function AdminReviewQueuePage() {
  const { status, getFreshIdToken } = useAuth();
  const [items, setItems] = useState<AdminExperienceSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (status !== "authenticated") return;
    void (async () => {
      try {
        const token = await getFreshIdToken();
        if (!token) return;
        const res = await fetchAdminExperiences(token, { status: "REVIEW_REQUIRED" });
        setItems(res.items);
      } catch {
        setError("Reviewer or Administrator role required.");
      }
    })();
  }, [getFreshIdToken, status]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10">
      <Link href="/admin/experiences" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Admin Catalogue
      </Link>
      <h1 className="mt-3 text-3xl font-extrabold text-[var(--crayz-forest)]">Verification Review Queue</h1>
      {error ? <p className="mt-4 text-sm font-semibold text-red-700">{error}</p> : null}
      <div className="mt-6 space-y-3">
        {items.length === 0 ? (
          <Card className="p-6 text-sm text-[var(--crayz-ink-muted)]">No experiences currently in REVIEW_REQUIRED.</Card>
        ) : (
          items.map((exp) => (
            <Card key={exp.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-[var(--crayz-forest)]">{exp.title}</span>
                  <Badge variant="outline">{exp.verification_status}</Badge>
                  <Badge variant="outline">Risk: {exp.risk_level}</Badge>
                </div>
                <p className="mt-1 text-xs text-[var(--crayz-ink-muted)]">{exp.publication_blockers[0] ?? "Ready for review"}</p>
              </div>
              <Link href={`/admin/experiences/${exp.id}`} className={buttonClasses("primary", "sm")}>
                Review
              </Link>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}

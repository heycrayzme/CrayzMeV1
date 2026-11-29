"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import { createAdminExperience } from "@/lib/admin/client";

export default function NewAdminExperiencePage() {
  const router = useRouter();
  const { getFreshIdToken } = useAuth();
  const [title, setTitle] = useState("");
  const [slug, setSlug] = useState("");
  const [shortDesc, setShortDesc] = useState("");
  const [detailedDesc, setDetailedDesc] = useState("");
  const [category, setCategory] = useState("nature");
  const [locality, setLocality] = useState("Cubbon Park");
  const [locationName, setLocationName] = useState("");
  const [duration, setDuration] = useState("90");
  const [safetyInfo, setSafetyInfo] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const token = await getFreshIdToken();
      if (!token) throw new Error("Authentication required.");
      const created = await createAdminExperience(token, {
        title,
        slug,
        short_description: shortDesc,
        detailed_description: detailedDesc,
        primary_category_slug: category,
        locality,
        location_name: locationName || `${locality}, Bengaluru`,
        estimated_duration_minutes: Number(duration) || 60,
        suitable_companions: ["SOLO", "PARTNER", "FRIENDS"],
        safety_information: safetyInfo || "Follow local guidance.",
      });
      router.push(`/admin/experiences/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not create draft.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <Link href="/admin/experiences" className="inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--crayz-forest)]">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to Admin Catalogue
      </Link>
      <h1 className="mt-4 text-3xl font-extrabold text-[var(--crayz-forest)]">Create Draft Experience</h1>
      <Card className="mt-6 p-6">
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold">Title</label>
              <input required value={title} onChange={(e) => setTitle(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold">Slug (lowercase-hyphen)</label>
              <input required value={slug} onChange={(e) => setSlug(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold">Short description</label>
            <input required value={shortDesc} onChange={(e) => setShortDesc(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold">Detailed description</label>
            <textarea required rows={4} value={detailedDesc} onChange={(e) => setDetailedDesc(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold">Primary category</label>
              <input required value={category} onChange={(e) => setCategory(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold">Locality</label>
              <input value={locality} onChange={(e) => setLocality(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs font-semibold">Duration (min)</label>
              <input type="number" value={duration} onChange={(e) => setDuration(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold">Location name</label>
            <input value={locationName} onChange={(e) => setLocationName(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
          </div>
          <div>
            <label className="block text-xs font-semibold">Safety information</label>
            <textarea rows={2} value={safetyInfo} onChange={(e) => setSafetyInfo(e.target.value)} className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] px-3 py-2 text-sm" />
          </div>
          {error ? <p className="text-sm font-semibold text-red-700">{error}</p> : null}
          <div className="flex gap-3">
            <Button type="submit" disabled={saving}>{saving ? "Creating..." : "Create Draft"}</Button>
            <Link href="/admin/experiences" className={buttonClasses("outline", "md")}>Cancel</Link>
          </div>
        </form>
      </Card>
    </div>
  );
}

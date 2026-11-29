"use client";

import { useState } from "react";
import { Flag } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError, submitExperienceReport } from "@/lib/api-client";

const REPORT_TYPES = [
  { value: "INACCURATE_HOURS", label: "Inaccurate hours or schedule" },
  { value: "COST_CHANGE", label: "Entry fee or cost changed" },
  { value: "ACCESS_CLOSED", label: "Location or access closed" },
  { value: "SAFETY_CONCERN", label: "Safety concern" },
  { value: "OTHER", label: "Other details" },
];

export function ReportIssueForm({ slug }: { slug: string }) {
  const { status, getFreshIdToken } = useAuth();
  const [open, setOpen] = useState(false);
  const [reportType, setReportType] = useState("INACCURATE_HOURS");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (description.trim().length < 10) {
      setError("Please share at least 10 characters describing what changed.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      const res = await submitExperienceReport(
        slug,
        { report_type: reportType, description: description.trim() },
        token,
      );
      setMessage(res.message);
      setDescription("");
      setOpen(false);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not submit report.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-bold text-[var(--crayz-forest)]">
            Notice outdated hours, pricing, or access?
          </p>
          <p className="text-xs text-[var(--crayz-ink-muted)]">
            Help keep CRAYZME accurate by flagging changes for verification review.
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => setOpen((v) => !v)}>
          <Flag className="h-3.5 w-3.5" aria-hidden="true" />
          {open ? "Close" : "Report an update"}
        </Button>
      </div>

      {message ? (
        <p className="mt-3 rounded-lg bg-[var(--crayz-lime)]/30 px-3 py-2 text-xs font-semibold text-[var(--crayz-forest)]">
          {message}
        </p>
      ) : null}

      {open ? (
        <form onSubmit={(e) => void handleSubmit(e)} className="mt-4 space-y-3">
          <div>
            <label htmlFor="report-type" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              Issue type
            </label>
            <select
              id="report-type"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm"
            >
              {REPORT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="report-desc" className="block text-xs font-semibold text-[var(--crayz-ink-muted)]">
              What did you observe?
            </label>
            <textarea
              id="report-desc"
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g., Main gate closed at 5:00 PM on Tuesday..."
              className="mt-1 w-full rounded-xl border border-[var(--crayz-border)] bg-white px-3 py-2 text-sm"
            />
          </div>
          {error ? <p className="text-xs font-semibold text-red-700">{error}</p> : null}
          <Button type="submit" size="sm" disabled={submitting}>
            {submitting ? "Submitting..." : "Submit update"}
          </Button>
        </form>
      ) : null}
    </Card>
  );
}

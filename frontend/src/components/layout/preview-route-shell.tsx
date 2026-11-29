import Link from "next/link";
import { CalendarClock } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

interface PreviewRouteShellProps {
  badgeLabel: string;
  title: string;
  summary: string;
  plannedCapabilities: string[];
}

export function PreviewRouteShell({
  badgeLabel,
  title,
  summary,
  plannedCapabilities,
}: PreviewRouteShellProps) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-14 sm:px-6 lg:px-8">
      <Card className="p-8 sm:p-10">
        <div className="flex flex-wrap items-center gap-3">
          <Badge variant="lime">
            <CalendarClock className="h-3.5 w-3.5" aria-hidden="true" />
            {badgeLabel}
          </Badge>
          <Badge variant="outline">Day 1 Feature Preview</Badge>
        </div>

        <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)]">
          {title}
        </h1>
        <p className="mt-3 text-base leading-relaxed text-[var(--crayz-ink-muted)]">{summary}</p>

        <div className="mt-6 rounded-2xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] p-5">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[var(--crayz-forest)]">
            Scheduled for upcoming sprint days
          </h2>
          <ul className="mt-3 space-y-2 text-sm text-[var(--crayz-charcoal)]">
            {plannedCapabilities.map((item) => (
              <li key={item} className="flex items-start gap-2">
                <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[var(--crayz-forest)]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/explore" className={buttonClasses("secondary", "md")}>
            Explore live catalogue
          </Link>
          <Link href="/" className={buttonClasses("outline", "md")}>
            Back to home
          </Link>
        </div>
      </Card>
    </div>
  );
}

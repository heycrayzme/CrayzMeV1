"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Lock } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/hooks/use-auth";

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  const pathname = usePathname();
  const returnTo = encodeURIComponent(pathname || "/profile");

  if (status === "loading") {
    return (
      <div className="mx-auto max-w-4xl px-4 py-14 sm:px-6 lg:px-8" aria-label="Checking session">
        <Card className="space-y-4 p-8">
          <Skeleton className="h-6 w-32" />
          <Skeleton className="h-9 w-2/3" />
          <Skeleton className="h-24 w-full" />
        </Card>
      </div>
    );
  }

  if (status !== "authenticated") {
    const targetHref =
      status === "needs_registration"
        ? `/signup?returnTo=${returnTo}`
        : `/login?returnTo=${returnTo}`;

    return (
      <div className="mx-auto max-w-xl px-4 py-16 sm:px-6">
        <Card className="p-8 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--crayz-cream)] text-[var(--crayz-forest)]">
            <Lock className="h-6 w-6" aria-hidden="true" />
          </div>
          <Badge variant="lime" className="mt-4">
            Explorer Account Required
          </Badge>
          <h1 className="mt-4 text-2xl font-extrabold text-[var(--crayz-forest)]">
            {status === "needs_registration"
              ? "Finish setting up your CRAYZME account"
              : "Sign in to access your personal space"}
          </h1>
          <p className="mt-2 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
            Guest discovery is always open, while saving preferences, planning journeys, and
            building your CRAYZ Passport require signing in with Google.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link href={targetHref} className={buttonClasses("primary", "md")}>
              {status === "needs_registration" ? "Complete Join CRAYZME" : "Log in with Google"}
            </Link>
            <Link href={`/signup?returnTo=${returnTo}`} className={buttonClasses("outline", "md")}>
              Join CRAYZME
            </Link>
          </div>
        </Card>
      </div>
    );
  }

  return <>{children}</>;
}

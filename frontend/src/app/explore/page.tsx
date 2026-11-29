import { Suspense } from "react";
import type { Metadata } from "next";

import { ExploreCatalog } from "@/components/explore/explore-catalog";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = {
  title: "Explore Experiences",
  description:
    "Browse verified DIY and hosted real-world experiences in Bengaluru by category and mode.",
};

export default function ExplorePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="max-w-2xl">
        <Badge variant="lime">Bengaluru Catalogue</Badge>
        <h1 className="mt-3 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
          Explore verified experiences
        </h1>
        <p className="mt-2 text-base text-[var(--crayz-ink-muted)]">
          Every listing here comes directly from the CRAYZME catalogue and passes verification
          before publication.
        </p>
      </div>

      <div className="mt-8">
        <Suspense fallback={<Skeleton className="h-64 w-full" />}>
          <ExploreCatalog />
        </Suspense>
      </div>
    </div>
  );
}

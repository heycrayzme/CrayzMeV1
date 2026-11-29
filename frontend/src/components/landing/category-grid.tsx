import Link from "next/link";
import {
  Camera,
  Compass,
  HeartPulse,
  Landmark,
  Mountain,
  Palette,
  Theater,
  Trees,
  Utensils,
} from "lucide-react";

import type { CategoryPublic } from "@/lib/types";

const ICON_MAP = {
  trees: Trees,
  mountain: Mountain,
  landmark: Landmark,
  theater: Theater,
  camera: Camera,
  utensils: Utensils,
  "heart-pulse": HeartPulse,
  palette: Palette,
  compass: Compass,
} as const;

interface CategoryGridProps {
  categories: CategoryPublic[];
}

export function CategoryGrid({ categories }: CategoryGridProps) {
  if (categories.length === 0) {
    return (
      <div className="rounded-2xl border border-[var(--crayz-border)] bg-white p-8 text-center">
        <p className="text-base font-semibold text-[var(--crayz-forest)]">
          Categories are temporarily unavailable
        </p>
        <p className="mt-2 text-sm text-[var(--crayz-ink-muted)]">
          Please check again shortly or visit the Explore page to retry.
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {categories.map((category) => {
        const iconKey = (category.icon_name || "compass") as keyof typeof ICON_MAP;
        const Icon = ICON_MAP[iconKey] ?? Compass;

        return (
          <Link
            key={category.id}
            href={`/explore?category=${encodeURIComponent(category.slug)}`}
            className="group flex flex-col justify-between rounded-2xl border border-[var(--crayz-border)] bg-white p-5 transition-all hover:-translate-y-0.5 hover:border-[var(--crayz-forest)] hover:shadow-md focus-visible:outline-3 focus-visible:outline-[var(--crayz-forest)]"
          >
            <div>
              <div className="flex items-center justify-between gap-3">
                <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-[var(--crayz-cream)] text-[var(--crayz-forest)] transition-colors group-hover:bg-[var(--crayz-lime)]">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <span className="text-xs font-semibold text-[var(--crayz-ink-muted)]">
                  {category.published_experience_count}{" "}
                  {category.published_experience_count === 1 ? "experience" : "experiences"}
                </span>
              </div>
              <h3 className="mt-4 text-lg font-bold text-[var(--crayz-forest)]">
                {category.name}
              </h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[var(--crayz-ink-muted)]">
                {category.description}
              </p>
            </div>
            <span className="mt-4 inline-flex items-center text-xs font-bold uppercase tracking-wider text-[var(--crayz-forest)] group-hover:underline">
              Browse {category.name} →
            </span>
          </Link>
        );
      })}
    </div>
  );
}

"use client";

import { useEffect, useState } from "react";

const KNOWN_CATEGORY_SLUGS = new Set([
  "nature",
  "adventure",
  "creative-experiences",
  "culture",
  "food",
  "heritage",
  "local-exploration",
  "music-entertainment",
  "photography",
  "science-learning",
  "social-experiences",
  "wellness",
  "wildlife",
]);

export function resolveCategoryFallbackUrl(categorySlug?: string | null): string {
  const safeSlug =
    categorySlug && KNOWN_CATEGORY_SLUGS.has(categorySlug) ? categorySlug : "nature";
  return `/images/experiences/${safeSlug}.svg`;
}

export interface ExperienceImageProps {
  src?: string | null;
  alt: string;
  categorySlug?: string | null;
  mediaType?: string | null;
  width?: number | null;
  height?: number | null;
  priority?: boolean;
  aspectClassName?: string;
  className?: string;
  showKindBadge?: boolean;
}

export function ExperienceImage({
  src,
  alt,
  categorySlug,
  mediaType,
  width,
  height,
  priority = false,
  aspectClassName = "aspect-[16/9]",
  className = "",
  showKindBadge = false,
}: ExperienceImageProps) {
  const trimmedSrc = src?.trim() || "";
  const fallbackUrl = resolveCategoryFallbackUrl(categorySlug);
  const initialStage = trimmedSrc ? "primary" : "fallback";

  const [stage, setStage] = useState<"primary" | "fallback" | "inline">(initialStage);

  useEffect(() => {
    setStage(trimmedSrc ? "primary" : "fallback");
  }, [trimmedSrc, fallbackUrl]);

  const activeSrc = stage === "primary" ? trimmedSrc : fallbackUrl;
  const effectiveType =
    stage === "primary" && mediaType === "IMAGE" ? "PHOTOGRAPH" : "ILLUSTRATION";

  return (
    <div
      className={`relative w-full overflow-hidden bg-[var(--crayz-forest)]/10 ${aspectClassName} ${className}`}
      data-testid="experience-image-wrapper"
      data-image-stage={stage}
    >
      {stage === "inline" ? (
        <div
          role="img"
          aria-label={alt}
          className="flex h-full w-full flex-col justify-end bg-gradient-to-br from-[#153829] to-[#1F4E3A] p-5 text-[var(--crayz-cream)]"
        >
          <span className="mb-2 h-1.5 w-16 rounded-full bg-[var(--crayz-lime)]" />
          <p className="text-sm font-bold">{alt}</p>
          <p className="text-xs text-[#D8F3DC]/80">CRAYZME Curated Experience</p>
        </div>
      ) : (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={activeSrc}
          alt={alt}
          width={width ?? 800}
          height={height ?? 450}
          loading={priority ? "eager" : "lazy"}
          decoding="async"
          onError={() => {
            setStage((prev) => (prev === "primary" ? "fallback" : "inline"));
          }}
          className="h-full w-full object-cover"
        />
      )}

      {showKindBadge ? (
        <span className="absolute bottom-2.5 right-2.5 rounded-full bg-black/55 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-white backdrop-blur-xs">
          {effectiveType === "PHOTOGRAPH" ? "Photograph" : "Branded Illustration"}
        </span>
      ) : null}
    </div>
  );
}

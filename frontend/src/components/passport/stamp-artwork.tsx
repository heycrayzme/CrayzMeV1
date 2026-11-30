"use client";

interface StampArtworkProps {
  categorySlug: string;
  categoryName: string;
  title: string;
  stampCode: string;
  verifiedDate?: string | null;
  verifiedVisitCount?: number;
  status?: "ACTIVE" | "REVOKED";
  size?: "sm" | "md" | "lg";
}

function CategoryMotif({ slug }: { slug: string }) {
  switch (slug) {
    case "nature":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M50 28 L38 48 H46 L36 62 H64 L54 48 H62 Z" />
          <line x1="50" y1="62" x2="50" y2="72" />
        </g>
      );
    case "adventure":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinejoin="round">
          <path d="M26 66 L44 34 L54 50 L62 40 L74 66 Z" />
          <path d="M39 44 L44 47 L49 43" />
        </g>
      );
    case "heritage":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M32 66 H68 M36 66 V44 M45 66 V44 M55 66 V44 M64 66 V44" />
          <path d="M30 44 L50 30 L70 44 Z" />
        </g>
      );
    case "culture":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none">
          <circle cx="50" cy="50" r="14" />
          <path d="M50 31 V69 M31 50 H69 M37 37 L63 63 M63 37 L37 63" />
        </g>
      );
    case "photography":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinejoin="round">
          <rect x="30" y="38" width="40" height="26" rx="4" />
          <path d="M40 38 L44 32 H56 L60 38" />
          <circle cx="50" cy="51" r="7" />
        </g>
      );
    case "food":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M34 44 H60 V56 C60 63 54 67 47 67 C40 67 34 63 34 56 Z" />
          <path d="M60 47 H65 C68 47 68 55 65 55 H60" />
          <path d="M42 35 Q44 38 42 40 M50 33 Q52 36 50 39" />
        </g>
      );
    case "wellness":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M50 31 C56 41 56 54 50 64 C44 54 44 41 50 31 Z" />
          <path d="M50 64 C37 60 32 49 35 40 C42 43 47 52 50 64 Z" />
          <path d="M50 64 C63 60 68 49 65 40 C58 43 53 52 50 64 Z" />
        </g>
      );
    case "creative-experiences":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M34 66 L58 42 L64 48 L40 72 Z" />
          <path d="M58 42 L65 34 C68 37 68 42 64 48" />
        </g>
      );
    case "wildlife":
      return (
        <g fill="currentColor">
          <ellipse cx="50" cy="56" rx="9" ry="7" />
          <circle cx="38" cy="43" r="3.5" />
          <circle cx="46" cy="37" r="3.5" />
          <circle cx="54" cy="37" r="3.5" />
          <circle cx="62" cy="43" r="3.5" />
        </g>
      );
    case "music-entertainment":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <path d="M43 62 V38 L64 33 V57" />
          <circle cx="39" cy="62" r="4.5" />
          <circle cx="60" cy="57" r="4.5" />
        </g>
      );
    case "social-experiences":
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none" strokeLinecap="round">
          <circle cx="41" cy="42" r="5" />
          <circle cx="59" cy="42" r="5" />
          <path d="M32 63 C32 54 48 54 48 63" />
          <path d="M52 63 C52 54 68 54 68 63" />
        </g>
      );
    case "science-learning":
      return (
        <g stroke="currentColor" strokeWidth="2" fill="none">
          <ellipse cx="50" cy="50" rx="18" ry="7" transform="rotate(35 50 50)" />
          <ellipse cx="50" cy="50" rx="18" ry="7" transform="rotate(-35 50 50)" />
          <circle cx="50" cy="50" r="3" fill="currentColor" />
        </g>
      );
    case "local-exploration":
    default:
      return (
        <g stroke="currentColor" strokeWidth="2.2" fill="none">
          <circle cx="50" cy="50" r="16" />
          <polygon points="50,38 54,50 50,62 46,50" />
        </g>
      );
  }
}

export function StampArtwork({
  categorySlug,
  categoryName,
  verifiedVisitCount = 1,
  status = "ACTIVE",
  size = "md",
}: StampArtworkProps) {
  const dims = size === "sm" ? "h-20 w-20" : size === "lg" ? "h-32 w-32" : "h-24 w-24";
  const isRevoked = status === "REVOKED";

  return (
    <div
      className={`relative inline-flex items-center justify-center ${dims} ${
        isRevoked ? "opacity-50 grayscale" : ""
      }`}
      aria-label={`${categoryName} Passport stamp`}
    >
      <svg
        viewBox="0 0 100 100"
        className="h-full w-full text-[var(--crayz-forest)]"
        role="img"
        aria-label={`${categoryName} verified stamp`}
      >
        <circle
          cx="50"
          cy="50"
          r="45"
          fill="#f7f5ee"
          stroke="currentColor"
          strokeWidth="3"
          strokeDasharray="4 2"
        />
        <circle cx="50" cy="50" r="38" fill="none" stroke="#9be15d" strokeWidth="2" />
        <CategoryMotif slug={categorySlug} />
        <text
          x="50"
          y="85"
          textAnchor="middle"
          fontSize="7.5"
          fontWeight="800"
          fill="currentColor"
          letterSpacing="0.8"
        >
          {isRevoked ? "REVOKED" : "VERIFIED"}
        </text>
      </svg>

      {verifiedVisitCount > 1 && !isRevoked ? (
        <span
          className="absolute -right-1 -top-1 rounded-full border border-[var(--crayz-forest)] bg-[#9be15d] px-1.5 py-0.5 text-[10px] font-extrabold text-[var(--crayz-forest)]"
          title={`${verifiedVisitCount} verified visits`}
        >
          ×{verifiedVisitCount}
        </span>
      ) : null}
    </div>
  );
}

"use client";

interface AchievementBadgeProps {
  title: string;
  iconKey: string;
  earned: boolean;
  size?: "sm" | "md";
}

export function AchievementBadge({
  title,
  iconKey,
  earned,
  size = "md",
}: AchievementBadgeProps) {
  const dims = size === "sm" ? "h-12 w-12" : "h-16 w-16";

  return (
    <div
      className={`inline-flex shrink-0 items-center justify-center ${dims} ${
        earned ? "" : "opacity-40 grayscale"
      }`}
      aria-label={`${title} ${earned ? "earned" : "locked"} badge`}
    >
      <svg viewBox="0 0 80 80" className="h-full w-full" role="img" aria-label={title}>
        {/* Hexagonal shield distinct from circular Passport stamps */}
        <polygon
          points="40,5 70,22 70,58 40,75 10,58 10,22"
          fill={earned ? "#173c2b" : "#ebe8df"}
          stroke={earned ? "#9be15d" : "#9aa49e"}
          strokeWidth="3"
        />
        <polygon
          points="40,12 63,25 63,55 40,68 17,55 17,25"
          fill="none"
          stroke={earned ? "#f7f5ee" : "#b8beb9"}
          strokeWidth="1.5"
        />
        {iconKey.includes("wildcard") ? (
          <path
            d="M40 24 L44 35 L56 35 L46 42 L50 54 L40 46 L30 54 L34 42 L24 35 L36 35 Z"
            fill={earned ? "#9be15d" : "#7e8a82"}
          />
        ) : iconKey.includes("repeat") ? (
          <path
            d="M28 40 A12 12 0 1 1 40 52 M28 40 L24 35 M28 40 L33 36"
            fill="none"
            stroke={earned ? "#9be15d" : "#7e8a82"}
            strokeWidth="3"
            strokeLinecap="round"
          />
        ) : (
          <circle
            cx="40"
            cy="40"
            r="11"
            fill={earned ? "#9be15d" : "none"}
            stroke={earned ? "#f7f5ee" : "#7e8a82"}
            strokeWidth="2.5"
          />
        )}
      </svg>
    </div>
  );
}

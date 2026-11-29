import type { HTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

type BadgeVariant = "forest" | "lime" | "sage" | "outline" | "draft";

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  children: ReactNode;
}

export function Badge({ variant = "outline", className, children, ...props }: BadgeProps) {
  const styles: Record<BadgeVariant, string> = {
    forest: "bg-[var(--crayz-forest)] text-[var(--crayz-cream)]",
    lime: "bg-[var(--crayz-lime)] text-[var(--crayz-forest)] border border-[var(--crayz-forest)]/15",
    sage: "bg-[var(--crayz-sage)]/30 text-[var(--crayz-forest)]",
    outline: "border border-[var(--crayz-border)] bg-white/70 text-[var(--crayz-forest)]",
    draft: "border border-amber-700/30 bg-amber-50 text-amber-900",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold tracking-wide",
        styles[variant],
        className,
      )}
      {...props}
    >
      {children}
    </span>
  );
}

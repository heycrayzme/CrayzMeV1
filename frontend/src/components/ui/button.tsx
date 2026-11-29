import type { ButtonHTMLAttributes, ReactNode } from "react";

import { cn } from "@/lib/cn";

type ButtonVariant = "primary" | "secondary" | "outline" | "ghost";
type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  children: ReactNode;
}

export function buttonClasses(variant: ButtonVariant = "primary", size: ButtonSize = "md") {
  const base =
    "inline-flex items-center justify-center gap-2 rounded-full font-semibold transition-colors " +
    "focus-visible:outline-3 focus-visible:outline-[var(--crayz-forest)] focus-visible:outline-offset-2 " +
    "disabled:pointer-events-none disabled:opacity-50";

  const variants: Record<ButtonVariant, string> = {
    primary:
      "bg-[var(--crayz-lime)] text-[var(--crayz-forest)] hover:bg-[var(--crayz-lime-hover)] border border-[var(--crayz-forest)]/15",
    secondary:
      "bg-[var(--crayz-forest)] text-[var(--crayz-cream)] hover:bg-[var(--crayz-forest-soft)]",
    outline:
      "border border-[var(--crayz-forest)]/25 bg-transparent text-[var(--crayz-forest)] hover:bg-[var(--crayz-forest)]/5",
    ghost: "bg-transparent text-[var(--crayz-forest)] hover:bg-[var(--crayz-forest)]/5",
  };

  const sizes: Record<ButtonSize, string> = {
    sm: "min-h-9 px-4 py-1.5 text-sm",
    md: "min-h-11 px-5 py-2.5 text-sm",
    lg: "min-h-12 px-7 py-3 text-base",
  };

  return cn(base, variants[variant], sizes[size]);
}

export function Button({
  variant = "primary",
  size = "md",
  className,
  type = "button",
  children,
  ...props
}: ButtonProps) {
  return (
    <button type={type} className={cn(buttonClasses(variant, size), className)} {...props}>
      {children}
    </button>
  );
}

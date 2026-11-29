import { cn } from "@/lib/cn";

interface WordmarkProps {
  tone?: "dark" | "light";
  size?: "sm" | "md" | "lg";
  className?: string;
}

/**
 * Accessible CRAYZME wordmark with the signature dot beneath the Y.
 * Uses semantic text for screen readers and CSS positioning for the signature dot.
 */
export function CrayzmeWordmark({ tone = "dark", size = "md", className }: WordmarkProps) {
  const textTone = tone === "light" ? "text-[var(--crayz-cream)]" : "text-[var(--crayz-forest)]";
  const dotTone = tone === "light" ? "bg-[var(--crayz-lime)]" : "bg-[var(--crayz-forest)]";
  const sizeClass =
    size === "lg"
      ? "text-2xl sm:text-3xl tracking-[0.14em]"
      : size === "sm"
        ? "text-base tracking-[0.12em]"
        : "text-xl tracking-[0.13em]";

  const dotSizeClass =
    size === "lg" ? "h-1.5 w-1.5 -bottom-1.5" : size === "sm" ? "h-1 w-1 -bottom-1" : "h-1.5 w-1.5 -bottom-1";

  return (
    <span
      className={cn(
        "inline-flex items-center font-extrabold uppercase select-none",
        textTone,
        sizeClass,
        className,
      )}
    >
      <span className="sr-only">CRAYZME</span>
      <span aria-hidden="true" className="inline-flex items-baseline">
        <span>CRA</span>
        <span className="relative inline-flex flex-col items-center">
          <span>Y</span>
          <span
            className={cn(
              "absolute left-1/2 -translate-x-1/2 rounded-full",
              dotTone,
              dotSizeClass,
            )}
          />
        </span>
        <span>ZME</span>
      </span>
    </span>
  );
}

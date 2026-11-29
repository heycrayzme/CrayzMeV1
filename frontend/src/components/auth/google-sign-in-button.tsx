"use client";

import { Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";

interface GoogleSignInButtonProps {
  label?: string;
  loading?: boolean;
  disabled?: boolean;
  onClick: () => void;
  className?: string;
}

export function GoogleSignInButton({
  label = "Continue with Google",
  loading = false,
  disabled = false,
  onClick,
  className,
}: GoogleSignInButtonProps) {
  return (
    <Button
      type="button"
      variant="primary"
      size="lg"
      disabled={disabled || loading}
      onClick={onClick}
      className={cn("w-full justify-center shadow-xs", className)}
    >
      {loading ? (
        <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
      ) : (
        <svg className="h-5 w-5" viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="#102A23"
            d="M21.35 11.1h-9.17v2.73h6.51c-.33 3.81-3.5 5.44-6.5 5.44C8.36 19.27 5 16.25 5 12c0-4.1 3.2-7.27 7.2-7.27c3.09 0 4.9 1.97 4.9 1.97L19 4.72S16.56 2 12.1 2C6.42 2 2.03 6.8 2.03 12c0 5.05 4.13 10 10.22 10c5.35 0 9.25-3.67 9.25-9.09c0-1.15-.15-1.81-.15-1.81Z"
          />
        </svg>
      )}
      <span>{loading ? "Signing in..." : label}</span>
    </Button>
  );
}

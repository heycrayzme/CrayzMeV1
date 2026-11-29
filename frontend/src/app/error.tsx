"use client";

import { useEffect } from "react";
import Link from "next/link";

import { Button, buttonClasses } from "@/components/ui/button";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Unhandled frontend error:", error.message);
  }, [error]);

  return (
    <div className="mx-auto max-w-2xl px-4 py-20 text-center sm:px-6">
      <h1 className="text-3xl font-extrabold text-[var(--crayz-forest)]">
        Something went off-trail
      </h1>
      <p className="mt-3 text-base text-[var(--crayz-ink-muted)]">
        We hit an unexpected issue loading this view. You can try again or return to the home page.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Button variant="primary" onClick={reset}>
          Try again
        </Button>
        <Link href="/" className={buttonClasses("outline", "md")}>
          Return home
        </Link>
      </div>
    </div>
  );
}

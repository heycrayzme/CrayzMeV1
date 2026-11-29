import Link from "next/link";

import { buttonClasses } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-20 text-center sm:px-6">
      <p className="text-xs font-bold uppercase tracking-widest text-[var(--crayz-forest)]">404</p>
      <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-4xl">
        This trail isn&apos;t on our map yet
      </h1>
      <p className="mt-3 text-base text-[var(--crayz-ink-muted)]">
        The page or experience you requested could not be found or has not been published yet.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link href="/explore" className={buttonClasses("primary", "md")}>
          Explore experiences
        </Link>
        <Link href="/" className={buttonClasses("outline", "md")}>
          Back to home
        </Link>
      </div>
    </div>
  );
}

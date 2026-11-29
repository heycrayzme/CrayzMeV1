"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";

import { CrayzmeWordmark } from "@/components/brand/wordmark";
import { buttonClasses } from "@/components/ui/button";
import { cn } from "@/lib/cn";

const NAV_LINKS = [
  { href: "/explore", label: "Explore" },
  { href: "/discover", label: "Discover" },
  { href: "/passport", label: "Passport" },
  { href: "/about", label: "About" },
  { href: "/support", label: "Support" },
] as const;

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--crayz-border)] bg-[var(--crayz-cream)]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="flex items-center gap-2.5 rounded-lg py-1"
          aria-label="CRAYZME Home"
        >
          <CrayzmeWordmark size="md" />
        </Link>

        <nav className="hidden items-center gap-6 md:flex" aria-label="Primary navigation">
          {NAV_LINKS.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "text-sm font-medium transition-colors hover:text-[var(--crayz-forest)]",
                  active
                    ? "text-[var(--crayz-forest)] underline decoration-[var(--crayz-forest)] decoration-2 underline-offset-8"
                    : "text-[var(--crayz-ink-muted)]",
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          <Link href="/discover" className={buttonClasses("primary", "sm")}>
            Discover my CRAYZ
          </Link>
        </div>

        <button
          type="button"
          className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-xl border border-[var(--crayz-border)] text-[var(--crayz-forest)] md:hidden"
          aria-expanded={mobileOpen}
          aria-controls="mobile-nav-panel"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMobileOpen((prev) => !prev)}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen ? (
        <nav
          id="mobile-nav-panel"
          aria-label="Mobile navigation"
          className="border-t border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-4 py-4 md:hidden"
        >
          <div className="flex flex-col gap-2">
            {NAV_LINKS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    "flex min-h-11 items-center rounded-xl px-3 text-base font-medium",
                    active
                      ? "bg-[var(--crayz-forest)] text-[var(--crayz-cream)]"
                      : "text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream-warm)]",
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
            <Link
              href="/discover"
              onClick={() => setMobileOpen(false)}
              className={cn(buttonClasses("primary", "md"), "mt-2 w-full")}
            >
              Discover my CRAYZ
            </Link>
          </div>
        </nav>
      ) : null}
    </header>
  );
}

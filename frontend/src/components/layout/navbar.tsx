"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";

import { AccountMenu } from "@/components/auth/account-menu";
import { CrayzmeWordmark } from "@/components/brand/wordmark";
import { buttonClasses } from "@/components/ui/button";
import { useAuth } from "@/hooks/use-auth";
import { cn } from "@/lib/cn";

const GUEST_LINKS = [
  { href: "/explore", label: "Explore" },
  { href: "/discover", label: "Discover" },
  { href: "/#how-it-works", label: "How it works" },
] as const;

const AUTHED_LINKS = [
  { href: "/explore", label: "Explore" },
  { href: "/discover", label: "Discover" },
  { href: "/journey", label: "My Journey" },
  { href: "/passport", label: "My Passport" },
] as const;

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const pathname = usePathname();
  const { status, signOut } = useAuth();
  const isAuthenticated = status === "authenticated";
  const navLinks = isAuthenticated ? AUTHED_LINKS : GUEST_LINKS;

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
          {navLinks.map((item) => {
            const active =
              !item.href.includes("#") &&
              (pathname === item.href || pathname.startsWith(`${item.href}/`));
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

        <div className="hidden items-center gap-2.5 md:flex">
          {isAuthenticated ? (
            <AccountMenu />
          ) : (
            <>
              <Link href="/login" className={buttonClasses("ghost", "sm")}>
                Log in
              </Link>
              <Link href="/signup" className={buttonClasses("primary", "sm")}>
                Join CRAYZME
              </Link>
            </>
          )}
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
            {!isAuthenticated ? (
              <div className="mb-2 grid grid-cols-2 gap-2">
                <Link
                  href="/login"
                  onClick={() => setMobileOpen(false)}
                  className={buttonClasses("outline", "md")}
                >
                  Log in
                </Link>
                <Link
                  href="/signup"
                  onClick={() => setMobileOpen(false)}
                  className={buttonClasses("primary", "md")}
                >
                  Join CRAYZME
                </Link>
              </div>
            ) : null}

            {navLinks.map((item) => {
              const active = !item.href.includes("#") && pathname === item.href;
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

            {isAuthenticated ? (
              <div className="mt-2 border-t border-[var(--crayz-border)] pt-2 space-y-1">
                <Link
                  href="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="flex min-h-11 items-center rounded-xl px-3 text-base font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream-warm)]"
                >
                  My Profile
                </Link>
                <Link
                  href="/profile/preferences"
                  onClick={() => setMobileOpen(false)}
                  className="flex min-h-11 items-center rounded-xl px-3 text-base font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream-warm)]"
                >
                  My Preferences
                </Link>
                <Link
                  href="/profile/settings"
                  onClick={() => setMobileOpen(false)}
                  className="flex min-h-11 items-center rounded-xl px-3 text-base font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream-warm)]"
                >
                  Account Settings
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    void signOut();
                  }}
                  className="flex min-h-11 w-full items-center rounded-xl px-3 text-left text-base font-semibold text-red-700 hover:bg-red-50"
                >
                  Log out
                </button>
              </div>
            ) : null}
          </div>
        </nav>
      ) : null}
    </header>
  );
}

"use client";

import { useState } from "react";
import Link from "next/link";
import { ChevronDown, LogOut, RefreshCw, Settings, SlidersHorizontal, User } from "lucide-react";

import { useAuth } from "@/hooks/use-auth";

function getInitials(name: string | null | undefined, email: string | null | undefined): string {
  const source = (name || email || "EX").trim();
  const parts = source.split(/\s+/);
  if (parts.length >= 2 && parts[0] && parts[1]) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export function AccountMenu() {
  const { user, signOut, switchGoogleAccount } = useAuth();
  const [open, setOpen] = useState(false);

  if (!user) return null;

  const initials = getInitials(user.display_name, user.email);

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-haspopup="menu"
        aria-label="Open account menu"
        className="inline-flex min-h-11 items-center gap-2 rounded-full border border-[var(--crayz-border)] bg-white px-2.5 py-1.5 text-sm font-semibold text-[var(--crayz-forest)] transition-colors hover:border-[var(--crayz-forest)]"
      >
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-[var(--crayz-forest)] text-xs font-bold text-[var(--crayz-lime)]">
          {initials}
        </span>
        <span className="hidden max-w-28 truncate sm:inline">
          {user.display_name || "Explorer"}
        </span>
        <ChevronDown className="h-4 w-4 text-[var(--crayz-ink-muted)]" aria-hidden="true" />
      </button>

      {open ? (
        <div
          role="menu"
          aria-label="Account options"
          className="absolute right-0 z-50 mt-2 w-60 rounded-2xl border border-[var(--crayz-border)] bg-white p-2 shadow-lg"
        >
          <div className="border-b border-[var(--crayz-border)] px-3 py-2">
            <p className="truncate text-sm font-bold text-[var(--crayz-forest)]">
              {user.display_name || "Explorer"}
            </p>
            {user.email ? (
              <p className="truncate text-xs text-[var(--crayz-ink-muted)]">{user.email}</p>
            ) : null}
          </div>

          <div className="mt-1 space-y-0.5">
            <Link
              href="/profile"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream)]"
            >
              <User className="h-4 w-4" aria-hidden="true" />
              My Profile
            </Link>
            <Link
              href="/profile/preferences"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream)]"
            >
              <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
              My Preferences
            </Link>
            <Link
              href="/profile/settings"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream)]"
            >
              <Settings className="h-4 w-4" aria-hidden="true" />
              Account Settings
            </Link>
          </div>

          <div className="mt-1 border-t border-[var(--crayz-border)] pt-1 space-y-0.5">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                void switchGoogleAccount();
              }}
              className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm font-medium text-[var(--crayz-charcoal)] hover:bg-[var(--crayz-cream)]"
            >
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Switch Google account
            </button>
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                void signOut();
              }}
              className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm font-semibold text-red-700 hover:bg-red-50"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Log out
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

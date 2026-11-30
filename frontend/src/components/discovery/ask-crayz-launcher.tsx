"use client";

import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { MessageCircle, X } from "lucide-react";

import { AskCrayzPanel } from "@/components/discovery/ask-crayz-panel";

export function AskCrayzLauncher() {
  const pathname = usePathname() || "/";
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);

  if (pathname === "/explore" || pathname === "/discover") {
    return null;
  }

  return (
    <>
      <div className="fixed right-4 bottom-4 z-40 sm:right-6 sm:bottom-6">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-controls="ask-crayz-floating-panel"
          aria-label={open ? "Close Ask CRAYZ assistant" : "Open Ask CRAYZ assistant"}
          className="inline-flex min-h-12 items-center gap-2 rounded-full border border-[var(--crayz-forest)]/20 bg-[var(--crayz-forest)] px-4 py-2.5 text-sm font-bold text-[var(--crayz-lime)] shadow-lg transition-transform hover:scale-[1.02]"
        >
          {open ? (
            <X className="h-4 w-4" aria-hidden="true" />
          ) : (
            <MessageCircle className="h-4 w-4" aria-hidden="true" />
          )}
          <span>Ask CRAYZ</span>
        </button>
      </div>

      {open ? (
        <div
          id="ask-crayz-floating-panel"
          role="dialog"
          aria-label="Ask CRAYZ discovery assistant"
          className="fixed inset-x-0 bottom-0 z-50 max-h-[85vh] overflow-y-auto rounded-t-3xl border border-[var(--crayz-border)] bg-white p-5 shadow-2xl sm:inset-x-auto sm:right-6 sm:bottom-20 sm:w-full sm:max-w-md sm:rounded-3xl"
        >
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-extrabold text-[var(--crayz-forest)]">Ask CRAYZ</p>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close Ask CRAYZ"
              className="rounded-full p-1 text-[var(--crayz-ink-muted)] hover:bg-[var(--crayz-cream)]"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <AskCrayzPanel compact />
        </div>
      ) : null}
    </>
  );
}

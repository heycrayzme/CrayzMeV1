import Link from "next/link";

import { CrayzmeWordmark } from "@/components/brand/wordmark";

export function Footer() {
  return (
    <footer className="border-t border-[var(--crayz-border)] bg-[var(--crayz-forest)] text-[var(--crayz-cream)]">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <CrayzmeWordmark tone="light" size="md" />
            <p className="mt-4 text-base font-semibold text-[var(--crayz-lime)]">
              Follow what you love.
            </p>
            <p className="mt-1 max-w-md text-sm leading-relaxed text-[var(--crayz-sage)]">
              Experiences beyond routine. Built Bengaluru-first for curious minds who want real
              moments — DIY or hosted — backed by verified field details.
            </p>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--crayz-sage)]">
              Platform
            </h2>
            <ul className="mt-3 space-y-2.5 text-sm">
              <li>
                <Link href="/explore" className="hover:text-[var(--crayz-lime)]">
                  Explore experiences
                </Link>
              </li>
              <li>
                <Link href="/discover" className="hover:text-[var(--crayz-lime)]">
                  Discover my CRAYZ
                </Link>
              </li>
              <li>
                <Link href="/passport" className="hover:text-[var(--crayz-lime)]">
                  CRAYZ Passport
                </Link>
              </li>
              <li>
                <Link href="/journey" className="hover:text-[var(--crayz-lime)]">
                  Journey planner
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--crayz-sage)]">
              Trust &amp; Info
            </h2>
            <ul className="mt-3 space-y-2.5 text-sm">
              <li>
                <Link href="/about" className="hover:text-[var(--crayz-lime)]">
                  About CRAYZME
                </Link>
              </li>
              <li>
                <Link href="/support" className="hover:text-[var(--crayz-lime)]">
                  Support &amp; Verification
                </Link>
              </li>
              <li>
                <a href="mailto:hey@crayzme.com" className="hover:text-[var(--crayz-lime)]">
                  Contact Us (hey@crayzme.com)
                </a>
              </li>
              <li>
                <Link href="/partner" className="hover:text-[var(--crayz-lime)]">
                  Partner Portal
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="hover:text-[var(--crayz-lime)]">
                  Privacy Policy (Draft)
                </Link>
              </li>
              <li>
                <Link href="/terms" className="hover:text-[var(--crayz-lime)]">
                  Terms of Use (Draft)
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-3 border-t border-white/15 pt-6 text-xs text-[var(--crayz-sage)] sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} CRAYZME. Bengaluru, India.</p>
          <p>Day 1 Foundation Release — Guest discovery &amp; verified catalogue architecture.</p>
        </div>
      </div>
    </footer>
  );
}

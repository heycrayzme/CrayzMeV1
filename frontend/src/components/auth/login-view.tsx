"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, Compass, ShieldCheck } from "lucide-react";

import { GoogleSignInButton } from "@/components/auth/google-sign-in-button";
import { CrayzmeWordmark } from "@/components/brand/wordmark";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { flushPendingWhatsAppOptIn, savePendingWhatsAppOptIn } from "@/lib/api-client";
import { resolvePostLoginRoute, validateSafeReturnUrl } from "@/lib/auth/auth-client";

export function LoginView() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const returnTo = searchParams.get("returnTo");
  const { status, user, firebaseConfigured, error, clearError, signInWithGoogle, getFreshIdToken } = useAuth();
  const [submitting, setSubmitting] = useState(false);
  const [whatsappNumber, setWhatsappNumber] = useState("");
  const [whatsappOptIn, setWhatsappOptIn] = useState(true);

  useEffect(() => {
    if (status === "authenticated" && user) {
      void getFreshIdToken().then((tok) => flushPendingWhatsAppOptIn(tok));
      router.replace(resolvePostLoginRoute(user, false, returnTo));
    } else if (status === "needs_registration") {
      const safeReturn = validateSafeReturnUrl(returnTo, "/discover");
      router.replace(`/signup?returnTo=${encodeURIComponent(safeReturn)}`);
    }
  }, [status, user, router, returnTo, getFreshIdToken]);

  const handleGoogleLogin = async () => {
    clearError();
    if (whatsappNumber.trim().length >= 7) {
      savePendingWhatsAppOptIn(whatsappNumber, whatsappOptIn);
    }
    setSubmitting(true);
    try {
      const result = await signInWithGoogle();
      if (result) {
        const tok = await getFreshIdToken();
        await flushPendingWhatsAppOptIn(tok);
        router.push(resolvePostLoginRoute(result.user, result.isNewUser, returnTo));
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
      <div className="grid items-center gap-10 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <CrayzmeWordmark size="md" />
          <div className="mt-5">
            <Badge variant="lime">Bengaluru Explorer Access</Badge>
          </div>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-5xl">
            Welcome back, Explorer.
          </h1>
          <p className="mt-3 text-lg text-[var(--crayz-ink-muted)]">
            Your next CRAYZ is waiting.
          </p>

          <div className="mt-8 space-y-3 text-sm text-[var(--crayz-charcoal)]">
            <p className="flex items-center gap-2.5">
              <Compass className="h-4 w-4 text-[var(--crayz-forest)]" aria-hidden="true" />
              Pick up your saved preferences, journeys, and CRAYZ Passport.
            </p>
            <p className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-[var(--crayz-forest)]" aria-hidden="true" />
              Verified Google sign-in — no extra password to manage.
            </p>
          </div>
        </div>

        <div className="lg:col-span-6">
          <Card className="p-7 sm:p-9">
            <h2 className="text-xl font-bold text-[var(--crayz-forest)]">Sign in to CRAYZME</h2>
            <p className="mt-1.5 text-sm text-[var(--crayz-ink-muted)]">
              Use your Google account to restore your explorer profile.
            </p>

            {!firebaseConfigured ? (
              <div
                className="mt-5 rounded-xl border border-amber-700/30 bg-amber-50 p-4 text-xs leading-relaxed text-amber-950"
                role="status"
              >
                Firebase Google sign-in keys are not configured yet in{" "}
                <code>frontend/.env.local</code>. Guest discovery remains available via{" "}
                <Link href="/explore" className="font-bold underline">
                  Explore
                </Link>
                .
              </div>
            ) : null}

            {error ? (
              <div
                role="alert"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-red-700/25 bg-red-50 p-3.5 text-sm text-red-900"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{error}</span>
              </div>
            ) : null}

            <div className="mt-5 space-y-2 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-3.5 text-xs">
              <label className="block font-bold text-[var(--crayz-forest)]">
                Optional: WhatsApp number for interest-based updates
              </label>
              <input
                type="tel"
                placeholder="+91 98765 43210 (optional)"
                value={whatsappNumber}
                onChange={(e) => setWhatsappNumber(e.target.value)}
                className="w-full rounded-lg border border-[var(--crayz-border)] bg-white px-3 py-2 text-xs"
              />
              <label className="flex items-start gap-2 text-[11px] text-[var(--crayz-ink-muted)]">
                <input
                  type="checkbox"
                  checked={whatsappOptIn}
                  onChange={(e) => setWhatsappOptIn(e.target.checked)}
                  className="mt-0.5 h-3.5 w-3.5 accent-[var(--crayz-forest)]"
                />
                <span>
                  Send me CRAYZME updates on WhatsApp based on my interests when something new arrives.
                </span>
              </label>
            </div>

            <div className="mt-6">
              <GoogleSignInButton
                label="Continue with Google"
                loading={submitting || status === "loading"}
                onClick={() => void handleGoogleLogin()}
              />
            </div>

            <div className="mt-6 border-t border-[var(--crayz-border)] pt-5 text-center text-sm text-[var(--crayz-ink-muted)]">
              New to CRAYZME?{" "}
              <Link
                href={
                  returnTo
                    ? `/signup?returnTo=${encodeURIComponent(validateSafeReturnUrl(returnTo))}`
                    : "/signup"
                }
                className="font-bold text-[var(--crayz-forest)] hover:underline"
              >
                Join now.
              </Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

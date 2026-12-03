"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2 } from "lucide-react";

import { GoogleSignInButton } from "@/components/auth/google-sign-in-button";
import { CrayzmeWordmark } from "@/components/brand/wordmark";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { flushPendingWhatsAppOptIn, savePendingWhatsAppOptIn } from "@/lib/api-client";
import { resolvePostLoginRoute, validateSafeReturnUrl } from "@/lib/auth/auth-client";

export function SignupView() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const returnTo = searchParams.get("returnTo");
  const intent = searchParams.get("intent");

  const {
    status,
    user,
    firebaseConfigured,
    firebaseEmail,
    error,
    clearError,
    signInWithGoogle,
    completeRegistration,
    getFreshIdToken,
  } = useAuth();

  const [termsAccepted, setTermsAccepted] = useState(false);
  const [privacyAcknowledged, setPrivacyAcknowledged] = useState(false);
  const [adultConfirmed, setAdultConfirmed] = useState(false);
  const [marketingConsent, setMarketingConsent] = useState(false);
  const [whatsappNumber, setWhatsappNumber] = useState("");
  const [whatsappOptIn, setWhatsappOptIn] = useState(true);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (status === "authenticated" && user) {
      void getFreshIdToken().then((tok) => flushPendingWhatsAppOptIn(tok));
      router.replace(resolvePostLoginRoute(user, false, returnTo));
    }
  }, [status, user, router, returnTo, getFreshIdToken]);

  const handleJoin = async () => {
    clearError();
    setValidationError(null);

    if (!termsAccepted || !privacyAcknowledged || !adultConfirmed) {
      setValidationError(
        "Please accept the draft Terms of Use, Privacy Notice, and adult eligibility confirmation before continuing.",
      );
      return;
    }

    if (whatsappNumber.trim().length >= 7) {
      savePendingWhatsAppOptIn(whatsappNumber, whatsappOptIn);
    }

    setSubmitting(true);
    try {
      const consent = {
        terms_accepted: termsAccepted,
        terms_version: "v1-draft",
        privacy_acknowledged: privacyAcknowledged,
        privacy_version: "v1-draft",
        adult_eligibility_confirmed: adultConfirmed,
        marketing_consent: marketingConsent,
        home_city: "Bengaluru",
      };

      const result =
        status === "needs_registration"
          ? await completeRegistration(consent)
          : await signInWithGoogle({ consent });

      if (result) {
        router.push(resolvePostLoginRoute(result.user, result.isNewUser, returnTo));
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:px-8 lg:py-16">
      <div className="grid items-start gap-10 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <CrayzmeWordmark size="md" />
          <div className="mt-5">
            <Badge variant="lime">Join CRAYZME</Badge>
          </div>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-[var(--crayz-forest)] sm:text-5xl">
            Your next adventure starts here.
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-[var(--crayz-ink-muted)]">
            Discover what makes you feel alive, save your experiences and build your lifetime CRAYZ
            Passport.
          </p>

          <ul className="mt-8 space-y-3 text-sm font-medium text-[var(--crayz-forest)]">
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              No new password to remember.
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              Free to start.
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              Your preferences remain under your control.
            </li>
          </ul>
        </div>

        <div className="lg:col-span-6">
          <Card className="p-7 sm:p-9">
            <h2 className="text-xl font-bold text-[var(--crayz-forest)]">
              {status === "needs_registration"
                ? "Complete your explorer registration"
                : "Create your explorer account"}
            </h2>

            {intent === "save" ? (
              <p className="mt-2 rounded-xl bg-[var(--crayz-cream)] px-3.5 py-2.5 text-xs font-medium text-[var(--crayz-forest)]">
                Join CRAYZME to return to your selected experience and save your preferences.
              </p>
            ) : null}

            {status === "needs_registration" && firebaseEmail ? (
              <p className="mt-2 rounded-xl bg-[var(--crayz-lime)]/40 px-3.5 py-2.5 text-xs font-semibold text-[var(--crayz-forest)]">
                Signed in with Google ({firebaseEmail}). Confirm the items below to create your
                account.
              </p>
            ) : null}

            {!firebaseConfigured ? (
              <div
                className="mt-5 rounded-xl border border-amber-700/30 bg-amber-50 p-4 text-xs leading-relaxed text-amber-950"
                role="status"
              >
                Firebase Google sign-in keys are not configured yet in{" "}
                <code>frontend/.env.local</code>. See <code>backend/docs/FIREBASE_SETUP.md</code>.
              </div>
            ) : null}

            <div className="mt-6 space-y-3.5 text-sm text-[var(--crayz-charcoal)]">
              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  checked={termsAccepted}
                  onChange={(e) => setTermsAccepted(e.target.checked)}
                  className="mt-1 h-4 w-4 accent-[var(--crayz-forest)]"
                />
                <span>
                  I accept the{" "}
                  <Link href="/terms" className="font-semibold text-[var(--crayz-forest)] underline">
                    Terms of Use (Draft)
                  </Link>{" "}
                  <span className="text-red-700">*</span>
                </span>
              </label>

              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  checked={privacyAcknowledged}
                  onChange={(e) => setPrivacyAcknowledged(e.target.checked)}
                  className="mt-1 h-4 w-4 accent-[var(--crayz-forest)]"
                />
                <span>
                  I acknowledge the{" "}
                  <Link
                    href="/privacy"
                    className="font-semibold text-[var(--crayz-forest)] underline"
                  >
                    Privacy Notice (Draft)
                  </Link>{" "}
                  <span className="text-red-700">*</span>
                </span>
              </label>

              <label className="flex items-start gap-3">
                <input
                  type="checkbox"
                  checked={adultConfirmed}
                  onChange={(e) => setAdultConfirmed(e.target.checked)}
                  className="mt-1 h-4 w-4 accent-[var(--crayz-forest)]"
                />
                <span>
                  I confirm that I am an adult (18+) eligible to create an account{" "}
                  <span className="text-xs text-[var(--crayz-ink-muted)]">
                    (self-declared eligibility)
                  </span>{" "}
                  <span className="text-red-700">*</span>
                </span>
              </label>

              <label className="flex items-start gap-3 border-t border-[var(--crayz-border)] pt-3">
                <input
                  type="checkbox"
                  checked={marketingConsent}
                  onChange={(e) => setMarketingConsent(e.target.checked)}
                  className="mt-1 h-4 w-4 accent-[var(--crayz-forest)]"
                />
                <span className="text-xs text-[var(--crayz-ink-muted)]">
                  Optional: Send me curated Bengaluru experience notes and product updates.
                </span>
              </label>

              <div className="space-y-2 rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)]/60 p-3 text-xs">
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
            </div>

            {validationError || error ? (
              <div
                role="alert"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-red-700/25 bg-red-50 p-3.5 text-sm text-red-900"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{validationError || error}</span>
              </div>
            ) : null}

            <div className="mt-6">
              <GoogleSignInButton
                label={
                  status === "needs_registration"
                    ? "Create account & continue"
                    : "Continue with Google"
                }
                loading={submitting || status === "loading"}
                onClick={() => void handleJoin()}
              />
            </div>

            <div className="mt-6 border-t border-[var(--crayz-border)] pt-5 text-center text-sm text-[var(--crayz-ink-muted)]">
              Already have an account?{" "}
              <Link
                href={
                  returnTo
                    ? `/login?returnTo=${encodeURIComponent(validateSafeReturnUrl(returnTo))}`
                    : "/login"
                }
                className="font-bold text-[var(--crayz-forest)] hover:underline"
              >
                Log in.
              </Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

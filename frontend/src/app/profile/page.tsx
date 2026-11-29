"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { CheckCircle2, Mail, MapPin, SlidersHorizontal, Settings } from "lucide-react";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import { updateMyProfile } from "@/lib/auth/auth-client";

function ProfileContent() {
  const { user, refreshProfile, getFreshIdToken } = useAuth();
  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [homeCity, setHomeCity] = useState(user?.home_city ?? "Bengaluru");
  const [locality, setLocality] = useState(user?.locality ?? "");
  const [marketingConsent, setMarketingConsent] = useState(user?.marketing_consent ?? false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setDisplayName(user.display_name ?? "");
      setHomeCity(user.home_city ?? "Bengaluru");
      setLocality(user.locality ?? "");
      setMarketingConsent(user.marketing_consent);
    }
  }, [user]);

  if (!user) return null;

  const initials = (user.display_name || user.email || "EX")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0] ?? "")
    .join("")
    .toUpperCase();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);
    setError(null);

    try {
      const token = await getFreshIdToken();
      if (!token) {
        setError("Session expired. Please sign in again.");
        return;
      }
      await updateMyProfile(token, {
        display_name: displayName || null,
        home_city: homeCity || "Bengaluru",
        locality: locality || null,
        marketing_consent: marketingConsent,
      });
      await refreshProfile();
      setMessage("Profile updated.");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--crayz-forest)] text-xl font-extrabold text-[var(--crayz-lime)]">
            {initials}
          </div>
          <div>
            <Badge variant="lime">Explorer Profile</Badge>
            <h1 className="mt-1.5 text-2xl font-extrabold text-[var(--crayz-forest)] sm:text-3xl">
              {user.display_name || "CRAYZME Explorer"}
            </h1>
            <p className="mt-1 flex items-center gap-1.5 text-sm text-[var(--crayz-ink-muted)]">
              <Mail className="h-3.5 w-3.5" aria-hidden="true" />
              {user.email || "Verified Google email"}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link href="/profile/preferences" className={buttonClasses("outline", "sm")}>
            <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
            Preferences
          </Link>
          <Link href="/profile/settings" className={buttonClasses("outline", "sm")}>
            <Settings className="h-4 w-4" aria-hidden="true" />
            Account Settings
          </Link>
        </div>
      </div>

      <div className="mt-8 grid gap-6 md:grid-cols-3">
        <Card className="p-5">
          <p className="text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">Home City</p>
          <p className="mt-2 flex items-center gap-1.5 text-base font-bold text-[var(--crayz-forest)]">
            <MapPin className="h-4 w-4" aria-hidden="true" />
            {user.home_city}
          </p>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">
            Onboarding Status
          </p>
          <p className="mt-2 text-base font-bold text-[var(--crayz-forest)]">
            {user.onboarding_status.replaceAll("_", " ")}
          </p>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-bold uppercase text-[var(--crayz-ink-muted)]">Member Since</p>
          <p className="mt-2 text-base font-bold text-[var(--crayz-forest)]">
            {new Date(user.created_at).toLocaleDateString("en-IN", {
              year: "numeric",
              month: "short",
              day: "numeric",
            })}
          </p>
        </Card>
      </div>

      <Card className="mt-8 p-6 sm:p-8">
        <h2 className="text-lg font-bold text-[var(--crayz-forest)]">Edit Profile Details</h2>
        <form onSubmit={(e) => void handleSubmit(e)} className="mt-5 space-y-5">
          <div className="grid gap-5 sm:grid-cols-2">
            <label className="block text-sm font-semibold text-[var(--crayz-forest)]">
              Display name
              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                maxLength={120}
                className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm text-[var(--crayz-charcoal)]"
              />
            </label>

            <label className="block text-sm font-semibold text-[var(--crayz-forest)]">
              Home city
              <input
                type="text"
                value={homeCity}
                onChange={(e) => setHomeCity(e.target.value)}
                maxLength={120}
                required
                className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm text-[var(--crayz-charcoal)]"
              />
            </label>
          </div>

          <label className="block text-sm font-semibold text-[var(--crayz-forest)]">
            Approximate starting area / locality (optional)
            <input
              type="text"
              value={locality}
              onChange={(e) => setLocality(e.target.value)}
              placeholder="e.g., Indiranagar, Jayanagar, Koramangala"
              maxLength={160}
              className="mt-1.5 w-full rounded-xl border border-[var(--crayz-border)] bg-[var(--crayz-cream)] px-3.5 py-2.5 text-sm text-[var(--crayz-charcoal)]"
            />
          </label>

          <label className="flex items-center gap-3 text-sm text-[var(--crayz-charcoal)]">
            <input
              type="checkbox"
              checked={marketingConsent}
              onChange={(e) => setMarketingConsent(e.target.checked)}
              className="h-4 w-4 accent-[var(--crayz-forest)]"
            />
            <span>Receive optional curated Bengaluru experience notes</span>
          </label>

          {message ? (
            <p className="flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)]">
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              {message}
            </p>
          ) : null}

          {error ? (
            <p role="alert" className="text-sm font-semibold text-red-700">
              {error}
            </p>
          ) : null}

          <Button type="submit" variant="primary" disabled={saving}>
            {saving ? "Saving..." : "Save profile"}
          </Button>
        </form>
      </Card>
    </div>
  );
}

export default function ProfilePage() {
  return (
    <ProtectedRoute>
      <ProfileContent />
    </ProtectedRoute>
  );
}

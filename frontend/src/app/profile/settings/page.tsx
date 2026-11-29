"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertTriangle, ArrowLeft, LogOut, RefreshCw, Shield } from "lucide-react";

import { ProtectedRoute } from "@/components/auth/protected-route";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { ApiClientError } from "@/lib/api-client";
import { deleteMyAccount } from "@/lib/auth/auth-client";

function SettingsContent() {
  const router = useRouter();
  const { signOut, switchGoogleAccount, getFreshIdToken } = useAuth();
  const [confirmText, setConfirmText] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleDelete = async () => {
    if (confirmText.trim() !== "DELETE MY ACCOUNT") {
      setError('Type "DELETE MY ACCOUNT" exactly to confirm deletion.');
      return;
    }

    setDeleting(true);
    setError(null);
    try {
      const token = await getFreshIdToken(true);
      if (!token) {
        setError("Please sign in again recently before deleting your account.");
        return;
      }
      await deleteMyAccount(token);
      await signOut();
      router.push("/");
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Account deletion failed. Please sign in again and retry.",
      );
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6 lg:px-8">
      <Link
        href="/profile"
        className="inline-flex items-center gap-2 text-sm font-semibold text-[var(--crayz-forest)] hover:underline"
      >
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to My Profile
      </Link>

      <div className="mt-4">
        <Badge variant="outline">Account Settings</Badge>
        <h1 className="mt-2 text-3xl font-extrabold text-[var(--crayz-forest)]">
          Session, privacy &amp; account controls
        </h1>
      </div>

      <div className="mt-8 space-y-6">
        <Card className="space-y-4">
          <h2 className="text-lg font-bold text-[var(--crayz-forest)]">Session Management</h2>
          <div className="flex flex-wrap gap-3">
            <Button variant="outline" onClick={() => void switchGoogleAccount()}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" />
              Switch Google account
            </Button>
            <Button variant="secondary" onClick={() => void signOut()}>
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Log out
            </Button>
          </div>
        </Card>

        <Card className="space-y-3">
          <h2 className="flex items-center gap-2 text-lg font-bold text-[var(--crayz-forest)]">
            <Shield className="h-4 w-4" aria-hidden="true" />
            Privacy &amp; Data
          </h2>
          <p className="text-sm text-[var(--crayz-ink-muted)]">
            Review our{" "}
            <Link href="/privacy" className="font-semibold text-[var(--crayz-forest)] underline">
              Privacy Policy (Draft)
            </Link>{" "}
            and{" "}
            <Link href="/terms" className="font-semibold text-[var(--crayz-forest)] underline">
              Terms of Use (Draft)
            </Link>
            .
          </p>
        </Card>

        <Card className="border-red-700/25 bg-red-50/40 p-6">
          <h2 className="flex items-center gap-2 text-lg font-bold text-red-900">
            <AlertTriangle className="h-5 w-5" aria-hidden="true" />
            Delete Account
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-red-950">
            Deleting your account permanently removes your personal profile and saved preferences,
            revokes your identity link, and requires a recent Google sign-in.
          </p>

          <label className="mt-4 block text-xs font-bold uppercase tracking-wider text-red-900">
            Type DELETE MY ACCOUNT to confirm
            <input
              type="text"
              value={confirmText}
              onChange={(e) => setConfirmText(e.target.value)}
              placeholder="DELETE MY ACCOUNT"
              className="mt-1.5 w-full rounded-xl border border-red-700/30 bg-white px-3.5 py-2.5 text-sm font-normal text-[var(--crayz-charcoal)]"
            />
          </label>

          {error ? (
            <p role="alert" className="mt-3 text-sm font-semibold text-red-700">
              {error}
            </p>
          ) : null}

          <div className="mt-4">
            <Button
              type="button"
              variant="outline"
              disabled={deleting || confirmText.trim() !== "DELETE MY ACCOUNT"}
              onClick={() => void handleDelete()}
              className="border-red-700/40 text-red-800 hover:bg-red-100"
            >
              {deleting ? "Deleting..." : "Permanently delete account"}
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <ProtectedRoute>
      <SettingsContent />
    </ProtectedRoute>
  );
}

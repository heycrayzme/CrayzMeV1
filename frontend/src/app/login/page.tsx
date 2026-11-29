import { Suspense } from "react";
import type { Metadata } from "next";

import { LoginView } from "@/components/auth/login-view";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = {
  title: "Log in",
  description: "Sign in to CRAYZME with Google to access your profile, preferences, and Passport.",
};

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-5xl p-8"><Skeleton className="h-80 w-full" /></div>}>
      <LoginView />
    </Suspense>
  );
}

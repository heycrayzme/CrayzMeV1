import { Suspense } from "react";
import type { Metadata } from "next";

import { SignupView } from "@/components/auth/signup-view";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = {
  title: "Join CRAYZME",
  description:
    "Join CRAYZME with Google to save your preferences, plan experiences, and build your CRAYZ Passport.",
};

export default function SignupPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-5xl p-8"><Skeleton className="h-80 w-full" /></div>}>
      <SignupView />
    </Suspense>
  );
}

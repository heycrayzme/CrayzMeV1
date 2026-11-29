import { Suspense } from "react";
import type { Metadata } from "next";

import { OnboardingFlow } from "@/components/onboarding/onboarding-flow";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = {
  title: "Discover Your CRAYZ",
  description:
    "Take the 5-step interactive CRAYZME exploration quiz and reveal your CRAYZ personality.",
  robots: { index: false, follow: false },
};

export default function OnboardingPage() {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-3xl px-4 py-12">
          <Skeleton className="h-96 w-full rounded-3xl" />
        </div>
      }
    >
      <OnboardingFlow />
    </Suspense>
  );
}

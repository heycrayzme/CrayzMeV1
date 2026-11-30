"use client";

import type { ReactNode } from "react";

import { useAuth } from "@/hooks/use-auth";
import { recordDiscoveryEvent } from "@/lib/discovery/client";

interface ExternalProviderLinkProps {
  href: string;
  experienceId: string;
  recommendationId?: string | null;
  discoveryRequestId?: string | null;
  referralSource?: string;
  className?: string;
  children: ReactNode;
}

function isApprovedExternalUrl(url: string): boolean {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

export function ExternalProviderLink({
  href,
  experienceId,
  recommendationId = null,
  discoveryRequestId = null,
  referralSource = "EXPERIENCE_DETAIL",
  className,
  children,
}: ExternalProviderLinkProps) {
  const { status, getFreshIdToken } = useAuth();

  if (!isApprovedExternalUrl(href)) {
    return null;
  }

  async function handleClick() {
    try {
      const token = status === "authenticated" ? await getFreshIdToken() : null;
      await recordDiscoveryEvent(
        {
          event_type: "EXTERNAL_PROVIDER_LINK_OPENED",
          experience_id: experienceId,
          recommendation_id: recommendationId ?? undefined,
          discovery_request_id: discoveryRequestId ?? undefined,
          metadata: { referral_source: referralSource },
        },
        token,
      );
    } catch {
      // Non-blocking provider referral telemetry.
    }
  }

  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      onClick={() => void handleClick()}
      className={className}
      data-testid="external-provider-link"
    >
      {children}
    </a>
  );
}

import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AuthProvider } from "@/lib/auth/auth-provider";
import { DiscoveryProvider } from "@/lib/discovery/store";
import { AskCrayzLauncher } from "@/components/discovery/ask-crayz-launcher";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { getFrontendConfig } from "@/lib/config";
import "./globals.css";

const { siteUrl, appEnv } = getFrontendConfig();
const isStaging = appEnv === "staging";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    default: "CRAYZME — Follow what you love | Experiences beyond routine",
    template: "%s | CRAYZME",
  },
  description:
    "Discover real-world experiences in Bengaluru that match your curiosity, your time, and your budget. Explore DIY or hosted experiences and build your lifetime CRAYZ Passport.",
  alternates: {
    canonical: "/",
  },
  openGraph: {
    type: "website",
    locale: "en_IN",
    url: siteUrl,
    siteName: "CRAYZME",
    title: "CRAYZME — Life happens beyond routine.",
    description:
      "Follow what you love. Constraint-aware real-world experience discovery starting in Bengaluru, India.",
  },
  twitter: {
    card: "summary_large_image",
    title: "CRAYZME — Follow what you love.",
    description:
      "Experiences beyond routine. Discover verified DIY and hosted experiences in Bengaluru.",
  },
  robots: isStaging
    ? { index: false, follow: false }
    : { index: true, follow: true },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-full focus:bg-[var(--crayz-lime)] focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-[var(--crayz-forest)]"
        >
          Skip to main content
        </a>
        <AuthProvider>
          <DiscoveryProvider>
            <Navbar />
            <main id="main-content" className="flex-1">
              {children}
            </main>
            <AskCrayzLauncher />
            <Footer />
          </DiscoveryProvider>
        </AuthProvider>
      </body>
    </html>
  );
}

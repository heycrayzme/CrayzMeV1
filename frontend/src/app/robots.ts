import type { MetadataRoute } from "next";

import { getFrontendConfig } from "@/lib/config";

export default function robots(): MetadataRoute.Robots {
  const { appEnv, siteUrl } = getFrontendConfig();

  if (appEnv === "staging") {
    return {
      rules: {
        userAgent: "*",
        disallow: "/",
      },
    };
  }

  return {
    rules: {
      userAgent: "*",
      allow: ["/", "/explore", "/about", "/support", "/experiences/"],
      disallow: ["/onboarding", "/journey", "/passport", "/profile", "/api/"],
    },
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}

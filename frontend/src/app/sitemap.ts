import type { MetadataRoute } from "next";

import { fetchExperiences } from "@/lib/api-client";
import { getFrontendConfig } from "@/lib/config";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const { siteUrl, appEnv } = getFrontendConfig();
  if (appEnv === "staging") {
    return [];
  }

  const staticRoutes: MetadataRoute.Sitemap = [
    { url: `${siteUrl}/`, changeFrequency: "daily", priority: 1.0 },
    { url: `${siteUrl}/explore`, changeFrequency: "daily", priority: 0.9 },
    { url: `${siteUrl}/about`, changeFrequency: "weekly", priority: 0.6 },
    { url: `${siteUrl}/support`, changeFrequency: "weekly", priority: 0.5 },
  ];

  try {
    const response = await fetchExperiences({ page: 1, pageSize: 50 });
    const experienceEntries: MetadataRoute.Sitemap = response.items.map((item) => ({
      url: `${siteUrl}/experiences/${encodeURIComponent(item.slug)}`,
      lastModified: item.last_verified_at,
      changeFrequency: "weekly",
      priority: 0.8,
    }));
    return [...staticRoutes, ...experienceEntries];
  } catch {
    return staticRoutes;
  }
}

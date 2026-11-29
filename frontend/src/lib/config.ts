export interface FrontendConfig {
  appEnv: string;
  siteUrl: string;
  apiBaseUrl: string;
}

function resolveApiBaseUrl(): string {
  if (typeof window === "undefined") {
    return (
      process.env.API_INTERNAL_URL ||
      process.env.NEXT_PUBLIC_API_BASE_URL ||
      "http://127.0.0.1:8000"
    ).replace(/\/+$/, "");
  }
  return (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/+$/, "");
}

export function getFrontendConfig(): FrontendConfig {
  return {
    appEnv: process.env.NEXT_PUBLIC_APP_ENV || "development",
    siteUrl: (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/+$/, ""),
    apiBaseUrl: resolveApiBaseUrl(),
  };
}

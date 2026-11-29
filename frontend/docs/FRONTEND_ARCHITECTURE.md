# CRAYZME Frontend Architecture

- **Framework**: Next.js 15 App Router with React 19 and TypeScript (`strict: true`, `noUncheckedIndexedAccess: true`).
- **Styling**: Tailwind CSS v4 with CSS custom properties in `src/app/globals.css`.
- **API Integration**:
  - Centralized config in `src/lib/config.ts`.
  - Same-origin `/api/v1/:path*` rewrite in `next.config.ts` proxying to `API_INTERNAL_URL` (`http://127.0.0.1:8000` locally).
  - Typed HTTP client in `src/lib/api-client.ts` with `ApiClientError`.
- **Business Logic Boundary**: Frontend never decides XP, Passport stamp issuance, verification status, or authorization.

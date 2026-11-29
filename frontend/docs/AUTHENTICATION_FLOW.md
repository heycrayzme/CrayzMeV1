# CRAYZME Frontend Authentication Flow

- **Firebase Client SDK**: Initialized once in `src/lib/firebase/client.ts` using public `NEXT_PUBLIC_FIREBASE_*` keys. Raw tokens are never written to `localStorage`, `sessionStorage`, or cookies.
- **Popup + Mobile Redirect Fallback**: `signInWithGoogle` attempts `signInWithPopup` with `prompt: "select_account"` and falls back to `signInWithRedirect` if popups are blocked.
- **State Provider**: `AuthProvider` (`src/lib/auth/auth-provider.tsx`) subscribes to `onIdTokenChanged`, checks `/api/v1/auth/session`, and exposes `status` (`loading` | `unauthenticated` | `needs_registration` | `authenticated`).
- **Post-Login Routing**:
  - New users / `NOT_STARTED` onboarding → `/onboarding`
  - Returning completed users → validated internal `returnTo` or `/discover`
  - Open redirects (`//`, `https://`, `/login`, `/signup`) are blocked by `validateSafeReturnUrl`.
- **Protected Routes**: `/profile`, `/profile/preferences`, `/profile/settings`, `/journey`, and `/passport` use `<ProtectedRoute>` to block unauthenticated rendering and prompt sign-in.

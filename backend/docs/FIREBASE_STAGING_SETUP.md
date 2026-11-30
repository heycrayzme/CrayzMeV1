# Firebase Staging Setup & Day 6 Batch C Browser Checklist

## 1. Staging Firebase Project Configuration (Manual / User-Approved)
1. Create a dedicated Firebase project (e.g., `crayzme-staging`), **separate** from any production project.
2. Enable **Authentication -> Sign-in method -> Google**; set support email.
3. Add **Authorized Domains**: `localhost` (local verification only if needed), `staging.crayzme.com` (staging frontend).
4. Register a **Web App** to obtain public `NEXT_PUBLIC_FIREBASE_*` keys for `frontend/.env.staging`.
5. Generate a **Service Account** JSON (`Firebase Admin SDK`), store in Secret Manager, and mount/reference via `GOOGLE_APPLICATION_CREDENTIALS` on backend (`AUTH_ENABLED=true`, `AUTH_EMULATOR_ENABLED=false`, `FIREBASE_PROJECT_ID=<staging-id>`).
6. Never commit service-account JSONs or disable token verification (`AUTH_ENABLED=false` is forbidden in staging/prod).

## 2. Day 6 Batch C — Real Authenticated Browser Acceptance Checklist
- [ ] Sign in with real Google account on `/login` and `/signup` -> verify `/api/v1/auth/session` + bootstrap.
- [ ] Complete 5-screen onboarding -> verify Personality Reveal + `CRAYZ_JOURNEY_BEGINS` + 50 XP.
- [ ] Preview Personality Card -> Download PNG without publishing -> verify no share created.
- [ ] Explicitly consent and create Personality Share Link -> open `/s/{token}` in Incognito -> revoke -> verify `UNAVAILABLE`.
- [ ] Complete Wildcard journey -> submit verification -> reviewer approves -> Passport stamp + XP -> share stamp -> revoke verification -> verify cascade revocation.
- [ ] User A creates referral `/r/{code}` -> User B signs in with a second Google account -> verify first-touch attribution & self-referral block.
- [ ] Sign out -> verify client caches cleared; test Account Deletion -> verify shares/referrals invalidated.

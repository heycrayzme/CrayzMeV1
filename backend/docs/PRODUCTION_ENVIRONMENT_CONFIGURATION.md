# Production & Staging Environment Configuration

Templates created (placeholders only; existing `.env` files untouched):
- `backend/.env.staging.example`
- `backend/.env.production.example`
- `frontend/.env.staging.example`

## Mandatory Production Invariants (`app/core/config.py`)
1. `APP_ENV=production`, `ENABLE_API_DOCS=false`, `LOG_LEVEL=INFO` (or `WARNING`).
2. `AUTH_ENABLED=true`, `AUTH_EMULATOR_ENABLED=false`, `FIREBASE_PROJECT_ID` non-empty, `FIREBASE_AUTH_EMULATOR_HOST` unset.
3. `DATABASE_URL` must use `postgresql+psycopg://` with `sslmode=require` and no dev credentials/loopback markers.
4. `ALLOWED_ORIGINS` and `TRUSTED_HOSTS` must list explicit production HTTPS origins/hosts (no `*`, no `localhost`, no `127.0.0.1`).
5. `PUBLIC_SITE_URL` must start with `https://`.
6. `AI_ENABLED=false` by default; optional Gemini key injected only via Secret Manager.

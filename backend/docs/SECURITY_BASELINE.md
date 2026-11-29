# CRAYZME Backend Security Baseline

1. **Configuration Separation**:
   - `APP_ENV=production` rejects development database credentials, loopback DB hosts, `localhost` CORS origins, wildcard `*` CORS/hosts, `DEBUG` logging, and enabled API docs (`ENABLE_API_DOCS=true`).
2. **Transport & HTTP Hardening**:
   - Explicit `CORSMiddleware` allowlist (`GET`, `OPTIONS`; `allow_credentials=False` on Day 1).
   - `TrustedHostMiddleware` validation.
   - Security headers injected on every response (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`).
3. **Structured Log Sanitization**:
   - JSON logs propagate `correlation_id` without logging headers, cookies, passwords, tokens, or database credentials.
   - DSN credentials (`postgresql+psycopg://user:pass@`) and `Bearer` tokens are scrubbed automatically.
4. **Catalogue & Data Safety**:
   - All SQLAlchemy queries are parameterized.
   - Pagination `page_size` capped at `50`.
   - Database CHECK constraint prevents publishing unverified experiences.
5. **Authentication Boundary (Day 2)**:
   - Server-side `require_authenticated_actor()` raises `501` until Firebase ID token verification is implemented on Day 2; no development bypass exists.

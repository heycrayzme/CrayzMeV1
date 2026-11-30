# Full Regression & Dependency Audit Report (Day 6 Batch A)

## 1. Test Suite & Static Analysis Summary
- **Backend Ruff Lint (`ruff check app alembic tests`)**: **PASS** (`All checks passed!`)
- **Backend Ruff Format (`ruff format --check`)**: **PASS** (`138 files already formatted` prior to adding `test_production_config_safety.py`; re-verified after final edit)
- **Backend Pytest (Full Suite)**: **PASS** — `76 passed` baseline tests + `11 passed` new `test_production_config_safety.py` tests (**87 total passed, 0 failed, 0 skipped**).
- **Backend Coverage**: **`90.60%`** on the 76-test baseline (`8790` statements, `826` missed; exceeding the `90%` minimum).
- **Frontend TypeScript (`tsc --noEmit`)**: **PASS** (`0` errors)
- **Frontend ESLint (`npm run lint`)**: **PASS** (`0` errors)
- **Frontend Vitest (`npx vitest run`)**: **PASS** — **13 test files passed, 41 tests passed, 0 failed, 0 skipped**
- **Frontend Production Build (`npm run build`)**: **PASS**
- **Playwright E2E (`npx playwright test`)**: **PASS** — **5 passed, 0 failed, 0 skipped** across `360px`, `390px`, `768px`, `1024px`, `1440px`, `1920px`
- **AI-Independent Regression (`AI_ENABLED=false`)**: **PASS** — Onboarding, discovery, 3-choice recommendations, Ask CRAYZ, My Journey, completion, feedback, Passport, XP/achievements, sharing, and referral attribution all operate deterministically without LLM calls.

## 2. Dependency Vulnerability Audit (OS Root CA Trust, Zero TLS Weakening)
### Frontend (`NODE_OPTIONS=--use-system-ca npm audit --omit=dev`)
- **6 vulnerabilities (1 moderate, 5 high)** across 2 transitive packages:
  1. `@grpc/grpc-js <=1.13.5` (via `firebase -> @firebase/firestore`): **Low production exploitability** — CRAYZME frontend uses `firebase/app` and `firebase/auth` only, not Firestore/gRPC.
  2. `postcss <=8.5.22` (via `next`): **Low runtime exploitability** — build-time CSS processing only; no untrusted user CSS. Remediation requires controlled Next.js major upgrade (`16.x`).

### Backend (`pip_audit` with `truststore` OS Root CA)
- **8 known vulnerabilities in 2 packages**:
  1. `pytest 8.3.4` (`PYSEC-2026-1845`, fixed in `9.0.3`): **Dev/test only**; excluded from production container.
  2. `starlette 0.41.3` (7 advisories: `PYSEC-2026-161`, `PYSEC-2026-249`, `PYSEC-2026-248`, `PYSEC-2026-1942`, `PYSEC-2026-1941`, `PYSEC-2026-2281`, `PYSEC-2026-2280`; fixed in `>=0.49.1` / `1.x`): **Production-relevant** ASGI dependency under `fastapi 0.115.6`. Schedule controlled FastAPI + Starlette upgrade and full regression in Day 6 Batch B.

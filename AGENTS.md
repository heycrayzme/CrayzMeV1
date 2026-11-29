# CRAYZME Engineering & Agent Guidelines

## 1. Repository Organization Rules

- Only two application directories are permitted at the repository root: `backend/` and `frontend/`.
- Do not create root-level `docs/`, `scripts/`, `tests/`, `data/`, `infrastructure/`, `assets/`, `config/`, `deployment/`, `database/`, `services/`, or `shared/` folders.
- Keep backend docs, scripts, migrations, and tests inside `backend/`; keep frontend docs, media, scripts, and tests inside `frontend/`.

## 2. Greenfield & Safety Rules

- Never import code, migrations, credentials, or database state from any legacy CRAYZME project.
- Never run destructive database operations (`DROP`, `TRUNCATE` on dev/prod) without explicit approval.
- Never commit `.env` files, service account JSONs, private keys, or secrets.

## 3. Coding & Architecture Conventions

- Modular monolith architecture; no microservices, Redis, vector databases, or LLM dependencies for core flows.
- Backend: keep SQLAlchemy queries in `app/services/`, strict Pydantic schemas in `app/schemas/`, and never expose `audit_events` or unverified/unpublished experiences publicly.
- Frontend: TypeScript strict mode, centralized API client in `src/lib/api-client.ts`, no business logic or authorization decisions in React components.

## 4. Database & Verification Rules

- All schema changes must go through Alembic migrations (`backend/alembic/versions/`).
- Only `PUBLISHED` experiences with `verification_status = 'VERIFIED'` and `last_verified_at IS NOT NULL` may be exposed publicly.
- Never invent costs, hours, safety notes, or verification status for real places.

## 5. Testing & Day Boundaries

- Backend tests run against real PostgreSQL (`crayzme_v1_test`) with Ruff lint/format and >=85% coverage.
- Frontend checks require `npm run typecheck`, `npm run lint`, `npm run test`, and `npm run build`.
- Respect sprint day scope boundaries; do not prematurely implement future-day auth, XP awarding, or payment features.

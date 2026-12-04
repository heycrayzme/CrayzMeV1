# CRAYZME

**Follow what you love.** *Experiences beyond routine.*

CRAYZME is a real-world experience discovery, commitment, Passport verification, gamification, and personal experience intelligence platform launching first in **Bengaluru, India**.

**Core Principle**: *AI-enabled, not AI-dependent.* All discovery, hybrid search, planning, booking handoff, Passport verification, XP, and sharing workflows execute deterministically with `AI_ENABLED=false`.

## Technology Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL 18 (`pg_trgm` + FTS), Pydantic v2, Uvicorn, Pytest, Ruff
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS v4, Lucide Icons, Motion for React, Vitest, React Testing Library, Playwright
- **Infrastructure**: Docker, Docker Compose, GitHub Actions

## Repository Structure

```text
.
├── .github/workflows/ci.yml
├── .gitignore
├── .gitattributes
├── AGENTS.md
├── README.md
├── docker-compose.yml
├── backend/
│   ├── alembic/
│   ├── app/
│   ├── data/imports/
│   ├── docs/
│   ├── scripts/
│   └── tests/
└── frontend/
    ├── docs/
    ├── scripts/
    ├── src/
    └── tests/
```

## Prerequisites

- Python 3.12+
- Node.js 22+ & npm
- PostgreSQL 18 (local binaries or Docker)
- A dedicated Firebase project for Google Authentication (see `backend/docs/FIREBASE_SETUP.md`)

## Quick Start & Reproducibility

1. **Clone the repository**:
   ```powershell
   git clone https://github.com/heycrayzme/CrayzMeV1.git
   cd CrayzMeV1
   ```

2. **Configure environment files** (never commit real secrets):
   - Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL`, `FIREBASE_PROJECT_ID`, `GOOGLE_APPLICATION_CREDENTIALS` (or ADC), and `AI_ENABLED=false`.
   - Copy `frontend/.env.example` to `frontend/.env.local` and set `NEXT_PUBLIC_FIREBASE_*` web keys and `API_INTERNAL_URL=http://127.0.0.1:8000`.

3. **Backend setup, PostgreSQL (`127.0.0.1:5434`), migrations, and catalogue restoration**:
   ```powershell
   cd backend
   .\scripts\setup.ps1
   .\scripts\install.ps1
   .\scripts\init-local-db.ps1 -Port 5434
   .\.venv\Scripts\alembic.exe upgrade head
   .\scripts\seed.ps1
   .\.venv\Scripts\python.exe scripts/import_legacy_experiences.py --file data/imports/experiences_202611301651.csv --apply
   .\.venv\Scripts\python.exe scripts/enrich_experience_catalogue.py --apply
   .\scripts\start.ps1
   ```
   *(Port `5434` is used by default to avoid conflicts on `5432`/`5433`. All application, partner, passport, and reference tables are managed via forward-only Alembic migrations (`alembic upgrade head`) — never rely on runtime DDL in production. For development search testing of imported records, see `backend/scripts/approve_dev_catalogue.py`.)*

4. **Frontend setup and startup**:
   ```powershell
   cd frontend
   .\scripts\setup.ps1
   .\scripts\install.ps1
   npm run build
   npm run start
   ```

## Local URLs

- Consumer Website: `http://127.0.0.1:3000`
- Backend API: `http://127.0.0.1:8000`
- PostgreSQL (loopback only): `127.0.0.1:5434` (`crayzme_v1_dev`, `crayzme_v1_test`)

## Automated Tests & Quality Gates

- **Backend** (`AI_ENABLED=false`):
  - `cd backend; .\.venv\Scripts\ruff.exe check app tests`
  - `cd backend; .\.venv\Scripts\alembic.exe current`
  - `cd backend; .\.venv\Scripts\pytest.exe --cov=app -q`
- **Frontend**:
  - `cd frontend; npx tsc --noEmit; npm run lint; npm run build`
  - `cd frontend; npx vitest run`
  - `cd frontend; npx playwright test`

## Current Implementation Status (V1 Development Checkpoint `v0.5.0-dev`)

- **Day 1–2**: Modular FastAPI monolith, PostgreSQL schema + RLS, Firebase Google Auth, atomic user provisioning, consumer site.
- **Day 3**: 5-step gamified onboarding, deterministic CRAYZ personality & Ask CRAYZ hybrid search (`pg_trgm` + FTS + alias normalization, `AI_ENABLED=false`).
- **Day 4**: Private My Journey lifecycle, repeat visits, feedback, personal intelligence, CRAYZ Passport stamps, private verification evidence & reviewer workflow.
- **Day 5 (Batches A, B, B.1, C)**: Deterministic XP engine, explorer levels, achievements, privacy-preserving sharing & branded PNG cards (`square`, `portrait`, `story`, `og`), referrals & Founding Explorer campaigns, external booking handoff, retrospective visits, and Ask CRAYZ lifecycle commands.
- **Catalogue**: Master legacy import (`124` source records -> `156` total experiences) + source-backed enrichment (`73.94%` average completeness).
- **Staging / Production**: Pending external staging environment, credentials, and independent verification of imported dev-approved experiences.

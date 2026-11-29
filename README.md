# CRAYZME

**Follow what you love.** *Experiences beyond routine.*

CRAYZME is a real-world experience discovery, participation, gamification, and personal experience intelligence platform launching first in **Bengaluru, India**.

## Technology Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL 18, Pydantic v2, Uvicorn, Pytest, Ruff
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

## Quick Start (Windows PowerShell)

1. **Backend setup, local PostgreSQL (`127.0.0.1:5434`), migration, and seed**:
   ```powershell
   cd backend
   .\scripts\setup.ps1
   .\scripts\install.ps1
   .\scripts\init-local-db.ps1 -Port 5434
   .\scripts\migrate.ps1
   .\scripts\seed.ps1
   .\scripts\start.ps1
   ```
   *(Port `5434` is used by default because `5432` and `5433` were occupied on the local development host.)*

2. **Frontend setup and startup**:
   ```powershell
   cd frontend
   .\scripts\setup.ps1
   .\scripts\install.ps1
   .\scripts\start.ps1
   ```

## Local URLs

- Consumer Website: `http://localhost:3000`
- Backend API: `http://127.0.0.1:8000`
- PostgreSQL (loopback only): `127.0.0.1:5434` (`crayzme_v1_dev`, `crayzme_v1_test`)

## Test Commands

- Backend: `cd backend; .\scripts\test.ps1`
- Frontend: `cd frontend; .\scripts\test.ps1`
- Frontend Production Build: `cd frontend; npm run build`

## Current Implementation Status

- **Day 1 Complete Locally**: Backend modular monolith, 19-entity PostgreSQL schema + Alembic migration, idempotent category & draft Bengaluru candidate seed, public catalogue/health/platform APIs, and responsive consumer website.
- **Day 2 Batch A Complete Locally**: Firebase Google Authentication boundary (`firebase-admin` + Firebase JS SDK), atomic user provisioning, `/login`, `/signup`, `/profile`, `/profile/preferences`, `/profile/settings`, protected routes, and onboarding readiness APIs. Live Google sign-in requires configuring a dedicated `CRAYZME V1` Firebase project (see `backend/docs/FIREBASE_SETUP.md`).
- **Staging Deployment**: Pending external staging environment and credentials.
- **Day 2 Batch B & Day 3+ Deferred**: Full 5-step gamified onboarding, onboarding XP awards, Ask CRAYZ conversational discovery, scoring engine, journey transitions, Passport stamp issuance.

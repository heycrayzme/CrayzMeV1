# CRAYZME Backend Day 1 Acceptance Checklist

- [x] FastAPI modular monolith created with `create_app()` factory and lifespan management.
- [x] Environment config (`backend/.env.example`) with strict production validation.
- [x] Isolated PostgreSQL 18.6 cluster on `127.0.0.1:5434` (port `5433` already occupied on host) with `crayzme_v1_dev` and `crayzme_v1_test`.
- [x] All 19 relational entities modeled in SQLAlchemy 2.x with Alembic migrations.
- [x] Idempotent seed script creates 9 categories and 15 unverified candidate records (`DRAFT` / `REVIEW_REQUIRED`).
- [x] Public endpoints (`/health`, `/ready`, `/api/v1/categories`, `/api/v1/experiences`, `/api/v1/experiences/{slug}`, `/api/v1/platform/config`) verified.
- [ ] Staging deployment pending external environment and credentials.

# CRAYZME Backend Architecture

## Overview

CRAYZME uses a Python 3.12 + FastAPI modular monolith backed by PostgreSQL 18 and SQLAlchemy 2.x.

## Layering

- `app/core/`: Environment configuration (`Settings`), database engine/session factory, structured JSON logging with correlation ID propagation, security middleware, and safe HTTP exception handlers.
- `app/models/`: SQLAlchemy 2.x ORM models representing all 19 core domain entities with UUID primary keys, UTC timestamps, explicit foreign keys, and database check/uniqueness constraints.
- `app/schemas/`: Strict Pydantic v2 response models ensuring internal audit, governance, and private fields are never exposed publicly.
- `app/services/`: Domain query and readiness logic separated from HTTP route handlers.
- `app/api/v1/`: Versioned REST endpoints (`/health`, `/ready`, `/api/v1/categories`, `/api/v1/experiences`, `/api/v1/experiences/{slug}`, `/api/v1/platform/config`).
- `app/seeds/`: Idempotent seed runner for core categories and unverified Bengaluru candidate places.

## Future Integration Boundaries (Day 2+)

- **Authentication**: `app/core/security.py` defines `AuthenticatedActor` and `require_authenticated_actor()` for Day 2 Firebase Google Authentication (`ENABLE_AUTH=false` on Day 1, zero development bypass).
- **Maps**: Structured `latitude`, `longitude`, and `location_name` columns are ready for Leaflet + map tile attribution.
- **Object Storage**: `experience_media` stores asset URLs, license metadata, and attribution without hardcoding a specific cloud vendor.
- **AI Personalization**: `discovery_requests` and `recommendations` capture structured constraints and buckets (`SAFE_BET`, `ADJACENT`, `WILDCARD`) without requiring an LLM or vector store.

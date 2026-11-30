# Staging Deployment Plan & Cost-Conscious Architecture

## 1. Recommended Staging & Launch Architecture
- **Frontend (Next.js 15)**: Vercel (or Cloud Run container) with automatic HTTPS, `NEXT_PUBLIC_API_BASE_URL` pointing to API origin, `noindex` on `/s/[token]`, `/r/[code]`.
- **Backend (FastAPI + Uvicorn/Gunicorn)**: Google Cloud Run (Bengaluru/Mumbai `asia-south1`, min-instances `0` in staging / `1` in prod) or Railway/Render managed container behind HTTPS.
- **Database (PostgreSQL 16)**: Managed Cloud SQL for PostgreSQL / Neon / Supabase Postgres (dedicated `crayzme_app` non-superuser role with `FORCE ROW LEVEL SECURITY`, TLS `sslmode=require`, automated daily backups).
- **Auth**: Dedicated Firebase Staging Project (`Google Sign-In` enabled) separate from Production Firebase Project.
- **Secrets**: Cloud Secret Manager / platform encrypted env vars; never committed `.env` files.

## 2. Hosting Comparison
| Option | Pros | Tradeoffs | Best Fit |
|---|---|---|---|
| **Vercel + Cloud Run + Cloud SQL (`asia-south1`)** | Low latency to Bengaluru, clean IAM/Secret Manager, auto-TLS | Cloud SQL minimum ~$10–$25/mo | Recommended for Production & Staging |
| **Vercel + Railway / Render** | Fastest initial setup, low fixed cost (~$15/mo) | Less granular VPC/KMS control than GCP | Fast Private Beta |
| **Single VM (Docker Compose + Caddy)** | Lowest raw compute ($6–$12/mo) | Manual OS patching, backup scripts, single point of failure | Not recommended past internal testing |

## 3. Infrastructure Cost Estimates (USD/month)
*Assumptions*: `AI_ENABLED=false` (or optional capped Gemini calls), `asia-south1` region, server-rendered PNG share cards on demand (no heavy GPU/CDN), 10–25MB/user/year storage.
- **Private Beta (~50–100 users)**: **~\$15–\$30/mo** (Vercel Hobby/Pro, Cloud Run scale-to-zero, Neon/Render/small Cloud SQL micro instance, Firebase Spark free tier).
- **First 1,000 Bengaluru Users**: **~\$45–\$85/mo** (Vercel Pro \$20, Cloud Run 1 warm instance + burst ~\$15, Managed Postgres 1vCPU/2GB + backups ~\$15–\$35, GCS private evidence bucket + monitoring ~\$5–\$15).
- **10,000 Registered Users**: **~\$130–\$240/mo** (Vercel Pro \$20, Cloud Run 2 instances ~\$45–\$80, Managed Postgres 2vCPU/4GB + HA/backups ~\$50–\$100, GCS + Redis rate limiting ~\$15–\$40).

## 4. Migrations, Rollback & Incident Response
1. Run `alembic upgrade head` in a pre-deploy migration job before shifting traffic.
2. Keep `growth_campaigns` `INACTIVE` during deploy; verify `/health` and `/api/v1/platform/info`.
3. Rollback: shift Cloud Run / Vercel traffic back to previous immutable revision; run `alembic downgrade -1` only if backward-incompatible schema change occurred (avoid destructive drops during rollout).

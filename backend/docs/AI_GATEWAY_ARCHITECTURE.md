# Centralized Optional AI Gateway Architecture

Implemented in `backend/app/ai/` (`schemas.py`, `usage.py`, `providers.py`, `gateway.py`) and `backend/app/core/config.py`.

- **Default State**: `AI_ENABLED=false` (zero paid API calls by default).
- **Provider Adapter**: `LLMProviderAdapter` protocol with `OpenAIProviderAdapter` (`httpx`, configurable timeout `10s`, max retries `1`, max output tokens `500`).
- **Spending & Concurrency Controls**: Thread-safe `AIUsageTracker` reserves per-user daily requests (`AI_MAX_REQUESTS_PER_USER_PER_DAY=20`) and conservative INR budget (`AI_DAILY_BUDGET_INR=100.00`). Application-level estimated spending controls are **not** guaranteed provider billing limits.
- **Deterministic Fallback**: Any disabled flag, missing key, budget/rate limit, timeout, provider error, or invalid JSON/Pydantic validation automatically falls back to `extract_deterministic_proposal(...)`.

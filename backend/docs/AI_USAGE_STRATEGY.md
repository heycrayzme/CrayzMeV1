# CRAYZME AI Usage Strategy

CRAYZME is **AI-enabled, not AI-dependent**. Day 2, Batch B and Day 3, Batch A execute with **zero runtime LLM dependency**: no OpenAI, Gemini, Claude, LangChain, LangGraph, vector databases, embeddings, or autonomous AI agents are called at runtime.

All core onboarding, personality classification, profile completeness, XP awards, achievements, and preference persistence run deterministically via Python business rules, Pydantic validation, predefined templates, SVG assets, and PostgreSQL transactions.

## Capability Classification

| Capability | Processing type | LLM required |
|---|---|---|
| Authentication | Conventional | No |
| Onboarding | Conventional | No |
| Adaptive onboarding questions | Deterministic | No |
| Personality classification | Deterministic | No |
| Profile completeness | Deterministic | No |
| XP awards | Deterministic | No |
| Achievements | Deterministic | No |
| Preference persistence | Conventional | No |
| Recommendation eligibility | Deterministic | No |
| Recommendation ranking | Deterministic | No |
| Passport issuance | Deterministic | No |
| Natural-language intent extraction | Optional LLM | Future |
| Conversational refinement | Optional LLM | Future |
| Catalogue information extraction | Optional LLM | Future |
| Personalized narrative generation | Optional LLM | Future |

## Future LLM Gateway Policy

When optional LLM capabilities are introduced in future batches, they must:

1. Route through a single centralized backend gateway rather than direct client or ad-hoc service calls.
2. Be gated by explicit feature flags.
3. Store and validate credentials securely on the backend only.
4. Enforce rate limits, timeouts, and usage/cost controls.
5. Always provide a deterministic fallback so CRAYZME remains fully operational if an LLM provider is disabled or unavailable.

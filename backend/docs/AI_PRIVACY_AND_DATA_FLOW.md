# AI Privacy & Data Flow

- **Identity & Authorization**: User identity is derived strictly from verified Firebase tokens and bound to PostgreSQL RLS (`app.current_user_id`), never from LLM output or client-supplied user IDs.
- **Data Minimization (`MinimizedAIContext`)**: When `AI_ENABLED=true`, only city, active session overrides, current page/slug, and sanitized user message are sent to the LLM adapter.
- **Excluded from External AI**: Emails, Firebase UIDs, bearer tokens, raw accessibility notes, full journey history, and private admin/provider evidence are never sent to external LLM providers.
- **No Direct DB Access**: The LLM proposes a `LLMIntentProposal` JSON object; the backend independently validates category slugs, numeric bounds, and authorization before running deterministic queries.

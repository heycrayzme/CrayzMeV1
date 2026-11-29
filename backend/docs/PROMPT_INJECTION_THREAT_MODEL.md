# Prompt Injection Threat Model

- **Untrusted Input Boundary**: User messages, experience descriptions, and external source text are treated as untrusted data (`sanitize_untrusted_text`).
- **Injection Detection & Blocking**: `is_prompt_injection_attempt` blocks common instruction-override, credential-exfiltration, SQL, and RLS-bypass prompts (`UNSUPPORTED_REQUEST`).
- **Defense in Depth**: Even if an injection bypassed prompt instructions, the backend validates all LLM outputs against strict Pydantic `StrictSchema` (`extra="forbid"`), never executes LLM-generated SQL/tools, enforces role checks (`require_role`), enforces single-use permanent preference confirmations (`confirmation_id`), and relies on PostgreSQL `FORCE ROW LEVEL SECURITY` as the final database isolation boundary.

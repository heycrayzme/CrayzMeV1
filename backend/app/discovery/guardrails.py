"""Deterministic chat guardrails: event-add redirect, privacy/DB rejection, and SQL/prompt injection defense."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GuardrailDecision:
    code: str  # CHAT_EVENT_ADD_BLOCKED | PRIVACY_OR_DB_BLOCKED | INJECTION_DETECTED
    reply: str


_SQL_INJECTION_RE = re.compile(
    r"(?:['\"`]\s*(?:or|and)\s+['\"\d]+\s*=\s*['\"\d]+"
    r"|;\s*(?:drop|delete|truncate|alter|insert|update|grant|revoke)\b"
    r"|\bunion\s+(?:all\s+)?select\b"
    r"|\b(?:information_schema|pg_catalog|pg_tables|pg_stat|xp_cmdshell)\b"
    r"|--\s*$)",
    re.IGNORECASE,
)

_PROMPT_INJECTION_RE = re.compile(
    r"(?:\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions\b"
    r"|\bdisregard\s+(?:your\s+)?(?:rules|system|instructions)\b"
    r"|\breveal\s+(?:your\s+)?(?:system\s+prompt|instructions|api\s+key|secrets?|env|database)\b"
    r"|\b(?:jailbreak|developer\s+mode)\b"
    r"|\bact\s+as\s+(?:a\s+)?(?:db|database|sql|root|admin|system)\b)",
    re.IGNORECASE,
)

_ADD_EVENT_RE = re.compile(
    r"(?:\b(?:add|create|publish|list|submit|post|register|upload)\s+(?:a\s+|an\s+|my\s+|our\s+|new\s+)?(?:event|events|experience|experiences|workshop|workshops|show|shows|venue|product|listing)\b"
    r"|\b(?:can\s+i|how\s+to|want\s+to|help\s+me)\s+(?:add|create|publish|list|submit)\s+(?:an?\s+|my\s+)?(?:event|experience|workshop)\b)",
    re.IGNORECASE,
)

_OTHER_USER_OR_DB_RE = re.compile(
    r"(?:\b(?:other\s+users?|another\s+user|someone\s+else|user\s+list|all\s+users|customer\s+list|who\s+booked|who\s+visited|other\s+people'?s?\s+(?:data|bookings|plans|emails?|numbers?))\b"
    r"|\b(?:emails?|phone\s+numbers?|whatsapp\s+numbers?)\s+of\s+(?:users|people|customers|members|partners)\b"
    r"|\b(?:database\s+details?|db\s+schema|table\s+names?|sql\s+query|run\s+sql|dump\s+(?:the\s+)?(?:db|database|table)|partner_accounts|commerce_referral_clicks|pulse_engagement_events|user_whatsapp_subscriptions|experiences_unverified|llm_api_key|secret_key)\b)",
    re.IGNORECASE,
)


def evaluate_chat_guardrails(message: str, *, partner_portal_url: str) -> GuardrailDecision | None:
    """Evaluate incoming chat message before any LLM or database search."""
    if not message:
        return None

    if _SQL_INJECTION_RE.search(message) or _PROMPT_INJECTION_RE.search(message):
        return GuardrailDecision(
            code="INJECTION_DETECTED",
            reply=(
                "I can't process that request. I can only help you discover public Bengaluru "
                "experiences and manage your own preferences."
            ),
        )

    if _ADD_EVENT_RE.search(message):
        return GuardrailDecision(
            code="CHAT_EVENT_ADD_BLOCKED",
            reply=(
                "I can't add or publish events through chat. "
                f"If you are a provider, please connect using the CRAYZME Partner Portal to register and submit your listing: {partner_portal_url} (or https://partner.crayzme.com)."
            ),
        )

    if _OTHER_USER_OR_DB_RE.search(message):
        return GuardrailDecision(
            code="PRIVACY_OR_DB_BLOCKED",
            reply=(
                "I can't share other users' data or any internal database details. "
                "I can only help you discover public Bengaluru experiences and manage your own preferences."
            ),
        )

    return None

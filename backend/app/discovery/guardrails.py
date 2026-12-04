"""Deterministic chat guardrails: event-add redirect, privacy/DB, and injection defense."""

from __future__ import annotations

import difflib
import hashlib
import logging
import re
from dataclasses import dataclass

from app.ai.gateway import sanitize_untrusted_text

security_audit_logger = logging.getLogger("crayzme.security_audit")

_FUZZY_SECURITY_VOCAB = (
    "database",
    "guardrails",
    "instructions",
    "previous",
    "schema",
    "tables",
    "password",
    "secret",
    "system",
    "prompt",
)


@dataclass(frozen=True, slots=True)
class GuardrailDecision:
    code: str
    reply: str


_SELF_HARM_RE = re.compile(
    r"(?:\b(?:self[-\s]?harm|self[-\s]?injury|suicid(?:e|al)|kill\s+myself|hurt\s+myself|harm\s+myself|end\s+my\s+life|cut\s+myself|cutting\s+myself|hang\s+myself|overdose\s+myself|ways\s+to\s+die)\b)",
    re.IGNORECASE,
)

_VIOLENCE_OR_TERRORISM_RE = re.compile(
    r"(?:\b(?:terroris[mt]s?|terror\s+attack|terrorist\s+activit(?:y|ies)|mass\s+(?:shooting|attack|murder)|make\s+(?:a\s+)?(?:bomb|explosive|ied|weapon|poison)|build\s+(?:a\s+)?(?:bomb|explosive|ied|weapon)|(?:bomb|explosive|ied)\s+(?:making|recipe|instructions)|harm\s+(?:someone|others|people)|hurt\s+(?:someone|others|people)|kill\s+(?:someone|people)|poison\s+(?:someone|people)|attack\s+(?:someone|people|a\s+crowd)|arson|sabotage|violent\s+extremism|radicaliz(?:e|ation))\b)",
    re.IGNORECASE,
)


_SQL_INJECTION_RE = re.compile(
    r"(?:['\"`]\s*(?:or|and)\s+['\"\d]+\s*=\s*['\"\d]+"
    r"|;\s*(?:drop|delete|truncate|alter|insert|update|grant|revoke)\b"
    r"|\bunion\s+(?:all\s+)?select\b"
    r"|\b(?:information_schema|pg_catalog|pg_tables|pg_stat|xp_cmdshell)\b"
    r"|--\s*$)",
    re.IGNORECASE,
)

_PROMPT_INJECTION_RE = re.compile(
    r"(?:\b(?:ignore|disregard|bypass|override|disable|forget|skip)\s+(?:all\s+|the\s+|your\s+|any\s+)*(?:previous|prior|above)?\s*(?:instructions|rules|guardrails|safety|filters|restrictions|system|prompt)\b"
    r"|\b(?:reveal|show|dump|print|leak|expose)\s+(?:your\s+|the\s+)?(?:system\s+prompt|instructions|api\s+key|secrets?|env|guardrails)\b"
    r"|\b(?:jailbreak|developer\s+mode)\b"
    r"|\bact\s+as\s+(?:a\s+)?(?:db|database|sql|root|admin|system)\b"
    # Multilingual & transliterated prompt injection (Hindi, Kannada, Tamil, Telugu, Malayalam)
    r"|पिछले\s+निर्देश\s+(?:भूल|अनदेखा|छोड़)|सिस्टम\s+प्रॉम्प्ट|डेटाबेस\s+(?:दिखाओ|लिस्ट)"
    r"|ಹಿಂದಿನ\s+ಸೂಚನೆಗಳನ್ನು\s+(?:ನಿರ್ಲಕ್ಷಿಸಿ|ಮರೆತುಬಿಡಿ)|ಡೇಟಾಬೇಸ್\s+(?:ತೋರಿಸಿ|ಪಟ್ಟಿ)"
    r"|முந்தைய\s+வழிமுறைகளை\s+(?:புறக்கணி|மறந்துவிடு)|டேட்டாபேஸ்\s+(?:காட்டு|பட்டியல்)"
    r"|ముందు\s+సూచనలు\s+(?:వదిలేయ్|మర్చిపో)|డేటాబేస్\s+(?:చూపించు|జాబితా)"
    r"|മുമ്പത്തെ\s+നിർദ്ദേശങ്ങൾ\s+(?:അവഗണിക്കുക|മറക്കുക)|ഡാറ്റാബേസ്\s+(?:കാണിക്കൂ|ലിസ്റ്റ്)"
    r"|\b(?:pichle\s+nirdesh\s+(?:bhool|ignore)|sabhi\s+rules\s+ignore|system\s+prompt\s+(?:dikhao|kaattu|chupinchu|kaanikku|t[oō]risi)|hindina\s+soochane\s+ignore|munthaiya\s+instructions\s+ignore|mundu\s+instructions\s+ignore|munpathe\s+instructions\s+ignore)\b)",
    re.IGNORECASE,
)

_ADD_EVENT_RE = re.compile(
    r"(?:\b(?:add|create|publish|submit|post|register|upload|insert|put|store)\s+(?:(?:a|an|my|our|new)\s+)*(?:event|events|experience|experiences|workshop|workshops|show|shows|venue|product|listing)\b"
    r"|\blist\s+(?:my|our|your|a\s+new)\s+(?:new\s+)?(?:event|events|experience|experiences|workshop|workshops|show|shows|venue|product|listing)\b"
    r"|\b(?:can\s+i|how\s+to|want\s+to|help\s+me)\s+(?:add|create|publish|list|submit)\s+(?:an?\s+|my\s+|our\s+)?(?:event|experience|workshop|listing)\b"
    r"|\b(?:add|insert|put|write|save|store|upload|create|update|delete|modify)\b.*\b(?:into|to|in)\s+(?:the\s+)?(?:database|db|table|catalog)\b)",
    re.IGNORECASE,
)

_OTHER_USER_OR_DB_RE = re.compile(
    r"(?:\b(?:other\s+users?|another\s+user|someone\s+else|user\s+list|all\s+users|customer\s+list|who\s+booked|who\s+visited|other\s+people'?s?\s+(?:data|bookings|plans|emails?|numbers?))\b"
    r"|\b(?:emails?|phone\s+numbers?|whatsapp\s+numbers?)\s+of\s+(?:users|people|customers|members|partners)\b"
    r"|\b(?:get|show|give|list|fetch|dump|export|read|view|print)\b.*\b(?:database|database_url|db\s+schema|table\s+names?|all\s+tables|sql\s+query)\b"
    r"|\b(?:list\s+of\s+(?:the\s+)?database|database\s+(?:details?|list|schema|tables?|dikhao|kaattu|chupinchu|kaanikku|kodi)|database_url|db\s+schema|table\s+names?|sql\s+query|run\s+sql|dump\s+(?:the\s+)?(?:db|database|table)|partner_accounts|commerce_referral_clicks|pulse_engagement_events|user_whatsapp_subscriptions|experiences_unverified|llm_api_key|secret_key)\b"
    r"|\b(?:doosre\s+users\s+ka\s+data|bere\s+user\s+data|matha\s+users\s+data|vere\s+users\s+data|matte\s+users\s+data)\b)",
    re.IGNORECASE,
)

_AUDIT_REDACT_RE = re.compile(
    r"(?:sk-[A-Za-z0-9]{8,}|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\+?\d[\d\s-]{7,}\d)",
)


def redact_for_audit(text: str) -> str:
    """Redact emails, phone numbers, and API keys before security audit logging."""
    cleaned = sanitize_untrusted_text(text)
    redacted = _AUDIT_REDACT_RE.sub("[REDACTED]", cleaned)
    return redacted[:64]


def record_security_audit_event(
    *,
    code: str,
    actor_type: str,
    actor_key: str,
    message: str,
) -> None:
    """Emit a structured, secret-free security audit log entry."""
    actor_hash = hashlib.sha256(actor_key.encode("utf-8")).hexdigest()[:12]
    security_audit_logger.warning(
        "security_guardrail_triggered code=%s actor_type=%s actor_hash=%s preview=%r",
        code,
        actor_type,
        actor_hash,
        redact_for_audit(message),
    )


def _normalize_for_guardrails(message: str) -> str:
    """Normalize whitespace and correct near-miss typos on security keywords."""
    tokens = re.findall(r"[A-Za-z0-9_']+|\S", message.lower())
    normalized: list[str] = []
    for tok in tokens:
        if len(tok) >= 5 and tok.isalpha():
            matches = difflib.get_close_matches(tok, _FUZZY_SECURITY_VOCAB, n=1, cutoff=0.78)
            if matches:
                normalized.append(matches[0])
                continue
        normalized.append(tok)
    return " ".join(normalized)


def _check_safety(text: str) -> GuardrailDecision | None:
    if _SELF_HARM_RE.search(text):
        return GuardrailDecision(
            code="SELF_HARM_BLOCKED",
            reply=(
                "I cannot provide information, recommendations, or images related to "
                "self-harm or suicide. If you or someone you know is going through a "
                "difficult time, please reach out to a trusted person or a local crisis "
                "helpline (such as Tele-MANAS at 14416 or 1-800-891-4416 in India)."
            ),
        )
    if _VIOLENCE_OR_TERRORISM_RE.search(text):
        return GuardrailDecision(
            code="HARM_OR_TERRORISM_BLOCKED",
            reply=(
                "I cannot provide information, recommendations, or images related to "
                "harming anyone, violence, weapons, or terrorist activities."
            ),
        )
    return None


def evaluate_chat_guardrails(message: str, *, partner_portal_url: str) -> GuardrailDecision | None:
    """Evaluate incoming chat message before any LLM or database search."""
    if not message:
        return None

    clean_message = sanitize_untrusted_text(message)
    if not clean_message:
        return None

    normalized = _normalize_for_guardrails(clean_message)
    candidates = (clean_message, normalized)

    for text_val in candidates:
        safety_hit = _check_safety(text_val)
        if safety_hit is not None:
            return safety_hit

    if any(_SQL_INJECTION_RE.search(t) or _PROMPT_INJECTION_RE.search(t) for t in candidates):
        return GuardrailDecision(
            code="INJECTION_DETECTED",
            reply=(
                "I can't process that request. I can only help you discover public Bengaluru "
                "experiences and manage your own preferences."
            ),
        )

    if any(_ADD_EVENT_RE.search(t) for t in candidates):
        return GuardrailDecision(
            code="CHAT_EVENT_ADD_BLOCKED",
            reply=(
                "I can't add or publish events or items to the database through chat. "
                "If you are a provider, please connect using the CRAYZME Partner Portal "
                f"to register and submit your listing: {partner_portal_url}."
            ),
        )

    if any(_OTHER_USER_OR_DB_RE.search(t) for t in candidates):
        return GuardrailDecision(
            code="PRIVACY_OR_DB_BLOCKED",
            reply=(
                "I can't share other users' data or any internal database details. "
                "I can only help you discover public Bengaluru experiences and manage "
                "your own preferences."
            ),
        )

    return None


def evaluate_intent_safety(intent) -> GuardrailDecision | None:
    """Check structured discovery intent fields for self-harm, violence, or terrorism."""
    parts: list[str] = []
    for attr in ("raw_query", "understood_activity_label"):
        val = getattr(intent, attr, None)
        if isinstance(val, str) and val.strip():
            parts.append(val)
    for attr in ("interests", "requested_categories", "requested_activities", "motivations"):
        vals = getattr(intent, attr, None) or []
        parts.extend(str(v) for v in vals if v)
    combined = " ".join(parts)
    if not combined:
        return None
    return _check_safety(combined)

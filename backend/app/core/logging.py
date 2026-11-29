"""Structured JSON logging with correlation ID propagation and secret sanitization."""

import json
import logging
import re
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")

_SENSITIVE_KEY_TOKENS = (
    "password",
    "passwd",
    "secret",
    "token",
    "authorization",
    "cookie",
    "credential",
    "api_key",
    "apikey",
    "database_url",
    "dsn",
    "private_key",
    "email",
)

_DSN_CREDENTIAL_RE = re.compile(r"(postgresql(?:\+\w+)?://[^:\s]+:)([^@\s]+)(@)", re.IGNORECASE)
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)

_STANDARD_LOG_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys())


def sanitize_text(value: str) -> str:
    """Redact credentials and bearer tokens from free-form log strings."""
    redacted = _DSN_CREDENTIAL_RE.sub(r"\1[REDACTED]\3", value)
    redacted = _BEARER_RE.sub(r"\1[REDACTED]", redacted)
    return redacted


def sanitize_value(key: str, value: Any) -> Any:
    """Redact sensitive values recursively by key name and value patterns."""
    lowered = key.lower()
    if any(token in lowered for token in _SENSITIVE_KEY_TOKENS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): sanitize_value(str(k), v) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize_value(key, item) for item in value]
    if isinstance(value, str):
        return sanitize_text(value)
    return value


class JsonLogFormatter(logging.Formatter):
    """Emit structured, sanitized single-line JSON log records."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "correlation_id": getattr(record, "correlation_id", correlation_id_ctx.get()),
            "message": sanitize_text(record.getMessage()),
        }

        for attr_key, attr_val in record.__dict__.items():
            if attr_key in _STANDARD_LOG_ATTRS or attr_key.startswith("_"):
                continue
            payload[attr_key] = sanitize_value(attr_key, attr_val)

        if record.exc_info and record.exc_info[0] is not None:
            payload["exception_type"] = record.exc_info[0].__name__

        return json.dumps(payload, default=str, ensure_ascii=True)


def configure_logging(log_level: str) -> None:
    """Configure root and uvicorn loggers to emit structured JSON logs."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    for logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        target = logging.getLogger(logger_name)
        target.handlers.clear()
        target.propagate = True
        target.setLevel(getattr(logging, log_level.upper(), logging.INFO))

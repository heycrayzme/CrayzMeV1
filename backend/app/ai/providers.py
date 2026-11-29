"""Provider-independent LLM adapter interface and OpenAI HTTP adapter."""

from typing import Protocol

import httpx

from app.core.config import Settings


class LLMProviderError(Exception):
    """Raised when an external LLM provider call fails or times out."""


class LLMProviderAdapter(Protocol):
    """Abstract adapter for optional hosted LLM providers."""

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_output_tokens: int,
    ) -> str: ...


class OpenAIProviderAdapter:
    """Minimal httpx-based OpenAI chat completions adapter with timeout and retry."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.llm_api_key
        self._model = settings.llm_model
        self._timeout = settings.llm_timeout_seconds
        self._max_retries = settings.llm_max_retries

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_output_tokens: int,
    ) -> str:
        if not self._api_key:
            raise LLMProviderError("LLM API key is not configured.")

        payload = {
            "model": self._model,
            "response_format": {"type": "json_object"},
            "max_tokens": max_output_tokens,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        last_exc: Exception | None = None
        for _ in range(self._max_retries + 1):
            try:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                if resp.status_code >= 400:
                    raise LLMProviderError(f"Provider returned status {resp.status_code}")
                data = resp.json()
                return str(data["choices"][0]["message"]["content"])
            except Exception as exc:
                last_exc = exc
        raise LLMProviderError(f"Provider request failed: {type(last_exc).__name__}")

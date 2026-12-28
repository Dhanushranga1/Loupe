"""Groq chat client. Groq's API is OpenAI-compatible, so this is plain HTTP."""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx

from .client import LLMError
from .messages import ChatResponse, Message, ToolSpec
from .wire import message_to_wire, parse_chat_response, tool_to_wire

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_BACKOFF_SECONDS = 30.0


def _backoff_seconds(response: httpx.Response | None, attempt: int) -> float:
    retry_after = response.headers.get("retry-after", "") if response is not None else ""
    delay = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else 2.0**attempt
    return min(delay, MAX_BACKOFF_SECONDS)


def _json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError as error:
        raise LLMError("Model API returned a body that is not JSON") from error
    if not isinstance(body, dict):
        raise LLMError("Model API returned JSON that is not an object")
    return body


class GroqClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        *,
        base_url: str = GROQ_BASE_URL,
        http: httpx.Client | None = None,
        max_retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries cannot be negative")
        self._api_key = api_key
        self._model = model
        self._url = f"{base_url}/chat/completions"
        self._http = http or httpx.Client(timeout=60.0)
        self._max_retries = max_retries
        self._sleep = sleep

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None, **options: Any) -> GroqClient:
        """The model is required, not defaulted: names change and we should not guess one."""
        source = os.environ if env is None else env
        missing = [name for name in ("GROQ_API_KEY", "GROQ_MODEL") if not source.get(name)]
        if missing:
            raise LLMError(f"Set {' and '.join(missing)} in the environment.")
        return cls(source["GROQ_API_KEY"], source["GROQ_MODEL"], **options)

    def chat(
        self, messages: Sequence[Message], tools: Sequence[ToolSpec] | None = None, *, max_tokens: int = 1024
    ) -> ChatResponse:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [message_to_wire(message) for message in messages],
            "max_tokens": max_tokens,
        }
        if tools:
            payload["tools"] = [tool_to_wire(tool) for tool in tools]
        return parse_chat_response(self._post(payload))

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._api_key}"}
        for attempt in range(self._max_retries + 1):
            response = self._send(payload, headers)
            if response is not None and response.status_code == 200:
                return _json_body(response)
            if response is not None and response.status_code not in RETRYABLE_STATUS:
                raise LLMError(f"Model API returned {response.status_code}: {response.text[:300]}")
            if attempt < self._max_retries:
                self._sleep(_backoff_seconds(response, attempt))
        status = response.status_code if response is not None else "no response"
        raise LLMError(f"Model API still failing after {self._max_retries} retries ({status})")

    def _send(self, payload: dict[str, Any], headers: dict[str, str]) -> httpx.Response | None:
        try:
            return self._http.post(self._url, json=payload, headers=headers)
        except httpx.TransportError:
            return None

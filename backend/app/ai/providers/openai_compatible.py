"""One adapter for every provider that speaks the OpenAI chat-completions shape.

Groq, OpenRouter, Together, Fireworks, DeepInfra, vLLM, LM Studio and OpenAI
itself all take the same request body and answer with the same envelope, so only
base_url, key and model change between them. Adding a provider is a line of
configuration, not a new file.
"""
import json
import logging
import os
from typing import Any, AsyncGenerator, Dict, List, Optional

import httpx

from .base import BaseLLMProvider, LLMProviderError

logger = logging.getLogger(__name__)


class OpenAICompatibleProvider(BaseLLMProvider):
    name = "openai_compatible"

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ):
        self.base_url = (base_url or os.getenv("OPENAI_COMPATIBLE_BASE_URL", "")).rstrip("/")
        if not self.base_url:
            raise ValueError(
                "An OpenAI-compatible provider needs a base_url "
                "(OPENAI_COMPATIBLE_BASE_URL), for example https://api.groq.com/openai/v1."
            )

        self.api_key = api_key or os.getenv("OPENAI_COMPATIBLE_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_COMPATIBLE_API_KEY is required for an OpenAI-compatible provider.")

        self.model = model or os.getenv("OPENAI_COMPATIBLE_MODEL")
        if not self.model:
            raise ValueError("A model is required for an OpenAI-compatible provider (provider:model).")

        env_timeout = os.getenv("LLM_TIMEOUT_SECONDS")
        if timeout is not None:
            self.timeout = timeout
        elif env_timeout is not None:
            self.timeout = float(env_timeout)
        else:
            self.timeout = 150.0

        self.extra_headers = dict(extra_headers or {})
        self.last_usage: Optional[Dict[str, Any]] = None
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            headers.update(self.extra_headers)
            self._client = httpx.AsyncClient(headers=headers, timeout=self.timeout)
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Passes every message through, system ones included.

        The coach prompt is several system messages (persona and safety rules,
        then the <USER_CONTEXT> block, then a language reminder). This provider
        keeps them all, in order, so a fallback answers with the same voice and
        the same numbers as the primary.
        """
        converted: List[Dict[str, str]] = []
        for message in messages:
            role = message.get("role", "user")
            if role not in ("system", "user", "assistant"):
                role = "user"
            content = message.get("content", "")
            if content is None:
                continue
            converted.append({"role": role, "content": content})
        return converted

    def _payload(self, messages: List[Dict[str, str]], stream: bool) -> Dict[str, Any]:
        return {
            "model": self.model,
            "messages": self._convert_messages(messages),
            "stream": stream,
        }

    def _record_usage(self, data: Dict[str, Any]) -> None:
        usage = data.get("usage") or {}
        if not usage:
            return
        self.last_usage = {
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
        }

    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        url = f"{self.base_url}/chat/completions"
        try:
            response = await self.client.post(url, json=self._payload(messages, stream=False))
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise exc
        except Exception as exc:  # pragma: no cover - defensive
            raise LLMProviderError(f"OpenAI-compatible request failed: {exc}") from exc

        self._record_usage(data)
        choices = data.get("choices") or []
        if not choices:
            raise LLMProviderError("OpenAI-compatible provider returned no choices.")
        message = choices[0].get("message") or {}
        return message.get("content") or ""

    async def stream_response(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/chat/completions"
        async with self.client.stream("POST", url, json=self._payload(messages, stream=True)) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                raw = line[len("data:"):].strip()
                if raw == "[DONE]":
                    break
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                self._record_usage(data)
                for choice in data.get("choices") or []:
                    delta = choice.get("delta") or {}
                    chunk = delta.get("content")
                    if chunk:
                        yield chunk

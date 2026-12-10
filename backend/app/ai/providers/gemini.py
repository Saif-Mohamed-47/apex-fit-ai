import os
import json
import asyncio
import httpx
import logging
from typing import List, Dict, Any, AsyncGenerator, Optional
from .base import BaseLLMProvider, GeminiContentBlockedError, GeminiEmptyResponseError

logger = logging.getLogger(__name__)

class GeminiProvider(BaseLLMProvider):
    name = "gemini"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, timeout: Optional[float] = None, max_retries: Optional[int] = None, backoff_factor: Optional[float] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable or argument is required for GeminiProvider.")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
        
        env_timeout = os.getenv("LLM_TIMEOUT_SECONDS")
        if timeout is not None:
            self.timeout = timeout
        elif env_timeout is not None:
            self.timeout = float(env_timeout)
        else:
            # Thinking models (e.g. gemini-4-hydrogen) spend well over a thousand
            # reasoning tokens per reply, so a short default turns normal answers
            # into ReadTimeout -> 503. Keep this generous.
            self.timeout = 150.0

        self.max_retries = max_retries if max_retries is not None else int(os.getenv("GEMINI_MAX_RETRIES", "2"))
        self.backoff_factor = backoff_factor if backoff_factor is not None else float(os.getenv("GEMINI_BACKOFF_FACTOR", "0.5"))
            
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.last_usage: Optional[Dict[str, Any]] = None
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {"x-goog-api-key": self.api_key}
            self._client = httpx.AsyncClient(headers=headers, timeout=self.timeout)
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    def _convert_messages(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """Converts OpenAI-style message dicts to Gemini API format.

        Gemini accepts a single system_instruction, so every system message is
        joined into it. Keeping only the last one would drop the persona, the
        safety rules and the <USER_CONTEXT> block, which are all separate
        system messages in the coach prompt.
        """
        system_parts: List[str] = []
        contents = []

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")

            if role == "system":
                if content:
                    system_parts.append(content)
            elif role == "assistant":
                contents.append({"role": "model", "parts": [{"text": content}]})
            else:  # "user"
                contents.append({"role": "user", "parts": [{"text": content}]})

        payload = {"contents": contents}
        if system_parts:
            payload["system_instruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

        return payload

    def _mask_secret(self, text: str) -> str:
        """Sanitizes text to prevent API key leakage in error messages."""
        if self.api_key and self.api_key in text:
            return text.replace(self.api_key, "***MASKED_API_KEY***")
        return text

    def _extract_text_from_candidate(self, candidate: Dict[str, Any]) -> str:
        finish_reason = candidate.get("finishReason")
        if finish_reason and finish_reason not in ("STOP", "MAX_TOKENS", None):
            raise GeminiContentBlockedError(finish_reason=finish_reason)
            
        parts = candidate.get("content", {}).get("parts", [])
        # Thinking models may split one answer across several parts and send their
        # own reasoning as a `thought` part. Taking parts[0] silently dropped the
        # rest of the reply, so join every non-thought part in order.
        text_parts = [p.get("text", "") for p in parts if not p.get("thought")]
        if not text_parts:
            raise GeminiEmptyResponseError("Candidate returned no text parts.")

        return "".join(text_parts)

    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        url = f"{self.base_url}/models/{self.model}:generateContent"
        payload = self._convert_messages(messages)
        
        last_exception = None
        attempts = max(1, self.max_retries + 1)
        for attempt in range(attempts):
            try:
                response = await self.client.post(url, json=payload)
                if response.status_code in (429, 503) and attempt < attempts - 1:
                    await asyncio.sleep(self.backoff_factor * (2 ** attempt))
                    continue
                response.raise_for_status()
                data = response.json()

                metadata = data.get("usageMetadata") or {}
                if metadata:
                    # Thinking tokens are billed as output, so they count here too.
                    self.last_usage = {
                        "prompt_tokens": metadata.get("promptTokenCount"),
                        "completion_tokens": (metadata.get("candidatesTokenCount") or 0)
                        + (metadata.get("thoughtsTokenCount") or 0),
                    }

                candidates = data.get("candidates", [])
                if not candidates:
                    prompt_feedback = data.get("promptFeedback", {})
                    block_reason = prompt_feedback.get("blockReason")
                    if block_reason:
                        raise GeminiContentBlockedError(finish_reason=f"PROMPT_BLOCKED_{block_reason}")
                    raise GeminiEmptyResponseError()
                    
                return self._extract_text_from_candidate(candidates[0])
            except (httpx.HTTPStatusError, httpx.TimeoutException) as e:
                last_exception = e
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code in (429, 503) and attempt < attempts - 1:
                    await asyncio.sleep(self.backoff_factor * (2 ** attempt))
                    continue
                break
            except Exception as e:
                last_exception = e
                break

        if last_exception:
            raise last_exception
        raise GeminiEmptyResponseError("Failed to generate response from Gemini.")

    async def stream_response(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/models/{self.model}:streamGenerateContent?alt=sse"
        payload = self._convert_messages(messages)
        
        attempts = max(1, self.max_retries + 1)
        last_exception = None
        for attempt in range(attempts):
            try:
                async with self.client.stream("POST", url, json=payload) as response:
                    if response.status_code in (429, 503) and attempt < attempts - 1:
                        await asyncio.sleep(self.backoff_factor * (2 ** attempt))
                        continue
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            raw_json = line[len("data: "):].strip()
                            if raw_json == "[DONE]":
                                break
                            try:
                                data = json.loads(raw_json)
                                candidates = data.get("candidates", [])
                                if candidates:
                                    text_chunk = self._extract_text_from_candidate(candidates[0])
                                    if text_chunk:
                                        yield text_chunk
                            except (json.JSONDecodeError, GeminiEmptyResponseError):
                                continue
                            except GeminiContentBlockedError as e:
                                logger.warning("Gemini stream content blocked: %s", e)
                                yield "\n[Response truncated due to safety guardrails]"
                                break
                    return
            except httpx.HTTPStatusError as e:
                last_exception = e
                if e.response.status_code in (429, 503) and attempt < attempts - 1:
                    await asyncio.sleep(self.backoff_factor * (2 ** attempt))
                    continue
                break
            except Exception as e:
                last_exception = e
                break

        if last_exception:
            raise last_exception
        raise GeminiEmptyResponseError("Failed to stream response from Gemini.")

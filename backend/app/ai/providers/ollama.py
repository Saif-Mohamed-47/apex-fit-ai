import os
import json
import httpx
import logging
from typing import List, Dict, Any, AsyncGenerator, Optional
from .base import BaseLLMProvider, LLMProviderError

logger = logging.getLogger(__name__)

class OllamaProvider(BaseLLMProvider):
    name = "ollama"

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None, timeout: Optional[float] = None):
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip('/')
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3:latest")
        
        env_timeout = os.getenv("LLM_TIMEOUT_SECONDS")
        if timeout is not None:
            self.timeout = timeout
        elif env_timeout is not None:
            self.timeout = float(env_timeout)
        else:
            # Slow local models on CPU need room; keep the same generous default
            # as the Gemini provider so behaviour does not depend on the provider.
            self.timeout = 150.0
            
        self.last_usage: Optional[Dict[str, Any]] = None
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def generate_response(self, messages: List[Dict[str, str]]) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        
        try:
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            if data.get("prompt_eval_count") is not None or data.get("eval_count") is not None:
                self.last_usage = {
                    "prompt_tokens": data.get("prompt_eval_count"),
                    "completion_tokens": data.get("eval_count"),
                }
            return data.get("message", {}).get("content", "")
        except httpx.TimeoutException as e:
            raise LLMProviderError(f"Ollama request timed out after {self.timeout}s: {e}") from e
        except Exception as e:
            logger.error("Ollama provider error: %s", e)
            raise LLMProviderError(f"Ollama request failed: {e}") from e

    async def stream_response(self, messages: List[Dict[str, str]]) -> AsyncGenerator[str, None]:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True
        }
        
        try:
            async with self.client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        chunk = data.get("message", {}).get("content", "")
                        if chunk:
                            yield chunk
        except httpx.TimeoutException as e:
            raise LLMProviderError(f"Ollama stream timed out after {self.timeout}s: {e}") from e
        except Exception as e:
            logger.error("Ollama stream error: %s", e)
            raise LLMProviderError(f"Ollama stream failed: {e}") from e

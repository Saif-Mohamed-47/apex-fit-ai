import os
from typing import List, Optional, Tuple

from .providers.base import BaseLLMProvider
from .providers.ollama import OllamaProvider
from .providers.gemini import GeminiProvider
from .providers.openai_compatible import OpenAICompatibleProvider
from .failover import FallbackLLMProvider

SUPPORTED_PROVIDERS = ("ollama", "gemini", "openai_compatible")

# Everything that speaks the OpenAI chat-completions shape shares one adapter.
OPENAI_COMPATIBLE_ALIASES = ("openai", "openai_compatible", "groq", "openrouter", "together", "fireworks", "deepinfra")


def parse_provider_spec(spec: str) -> Tuple[str, Optional[str]]:
    """Reads one `provider:model` entry from LLM_PRIMARY / LLM_FALLBACKS."""
    raw = (spec or "").strip()
    if not raw:
        raise ValueError("Empty LLM provider spec.")
    name, _, model = raw.partition(":")
    name = name.strip().lower()
    model = model.strip() or None
    return name, model


def build_provider(name: str, model: Optional[str] = None) -> BaseLLMProvider:
    if name == "ollama":
        return OllamaProvider(model=model) if model else OllamaProvider()
    if name == "gemini":
        return GeminiProvider(model=model) if model else GeminiProvider()
    if name in OPENAI_COMPATIBLE_ALIASES:
        return OpenAICompatibleProvider(model=model)
    raise ValueError(
        f"Unsupported LLM provider: '{name}'. Supported providers: "
        + ", ".join(f"'{supported}'" for supported in SUPPORTED_PROVIDERS)
        + "."
    )


# A free tier runs out mid-day, and one model is not enough for a coach people
# depend on. A Gemini deployment therefore gets a chain even when the
# environment names none, so a restart or a fresh deploy keeps the second and
# third model instead of quietly going back to a single one.
DEFAULT_LLM_PRIMARY = "gemini:gemini-flash-latest"
DEFAULT_LLM_FALLBACKS = "gemini:gemini-3.5-flash,gemini:gemini-flash-lite-latest"


def _default_chain_specs() -> Optional[Tuple[str, str]]:
    """The built-in chain, for the deployment it was written for only."""
    if os.getenv("LLM_PROVIDER", "ollama").strip().lower() != "gemini":
        return None
    if not os.getenv("GEMINI_API_KEY", "").strip():
        # GeminiProvider refuses to build without a key, and a missing key is a
        # configuration error the caller reports far more clearly on its own.
        return None
    return DEFAULT_LLM_PRIMARY, DEFAULT_LLM_FALLBACKS


def provider_chain_from_env() -> Optional[FallbackLLMProvider]:
    """Builds the failover chain from LLM_PRIMARY + LLM_FALLBACKS.

    With no LLM_PRIMARY a Gemini deployment gets DEFAULT_LLM_PRIMARY and
    DEFAULT_LLM_FALLBACKS, so the chain survives a restart that forgets the
    environment. Every other provider keeps the single-provider behaviour.
    """
    primary = os.getenv("LLM_PRIMARY", "").strip()
    fallbacks = os.getenv("LLM_FALLBACKS", "").strip()
    if not primary:
        defaults = _default_chain_specs()
        if defaults is None:
            return None
        primary, default_fallbacks = defaults
        fallbacks = fallbacks or default_fallbacks

    specs: List[str] = [primary]
    specs.extend(part for part in fallbacks.split(",") if part.strip())
    providers = [build_provider(*parse_provider_spec(spec)) for spec in specs]
    return FallbackLLMProvider(providers)


def get_llm_provider(provider_name: Optional[str] = None) -> BaseLLMProvider:
    """Returns the provider the coach should use.

    An explicit name always wins and returns that provider alone, which is what
    the tests and one-off scripts want. Otherwise LLM_PRIMARY + LLM_FALLBACKS
    build a failover chain; with neither set, the single LLM_PROVIDER is used,
    exactly as before.
    """
    if provider_name:
        return build_provider(provider_name.lower().strip())

    chain = provider_chain_from_env()
    if chain is not None:
        return chain

    name = os.getenv("LLM_PROVIDER", "ollama").lower().strip()
    return build_provider(name)

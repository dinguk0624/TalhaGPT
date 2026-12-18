"""Create a model provider from application configuration."""

from __future__ import annotations

from ..config import (
    AI_PROVIDER,
    ANTHROPIC_API_KEY,
    ANTHROPIC_BASE_URL,
    MODEL_NAME,
    OLLAMA_HOST,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_COMPATIBLE_API_KEY,
    OPENAI_COMPATIBLE_BASE_URL,
)
from .anthropic import AnthropicProvider
from .base import ModelProvider
from .ollama import OllamaProvider
from .openai_compatible import OpenAICompatibleProvider


def create_provider(
    provider_name: str = AI_PROVIDER,
    model_name: str = MODEL_NAME,
) -> ModelProvider:
    provider = provider_name.casefold().replace("-", "_")
    if provider == "claude":
        provider = "anthropic"

    if provider == "ollama":
        return OllamaProvider(host=OLLAMA_HOST, model_name=model_name)
    if provider == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for the OpenAI provider.")
        return OpenAICompatibleProvider(
            model_name=model_name,
            base_url=OPENAI_BASE_URL,
            api_key=OPENAI_API_KEY,
            provider_name="OpenAI",
        )
    if provider == "anthropic":
        return AnthropicProvider(
            model_name=model_name,
            api_key=ANTHROPIC_API_KEY,
            base_url=ANTHROPIC_BASE_URL,
        )
    if provider == "openai_compatible":
        return OpenAICompatibleProvider(
            model_name=model_name,
            base_url=OPENAI_COMPATIBLE_BASE_URL,
            api_key=OPENAI_COMPATIBLE_API_KEY,
        )
    raise ValueError(
        "Unsupported AI_PROVIDER. Choose ollama, openai, anthropic, "
        "or openai_compatible."
    )

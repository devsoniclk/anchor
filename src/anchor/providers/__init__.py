"""Provider layer — unified interface for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a completion request.

        Args:
            messages: Chat messages in OpenAI format [{"role": ..., "content": ...}].
            model: Exact model version string.
            **kwargs: Provider-specific params (temperature, max_tokens, etc.)

        Returns:
            Response dict with at least:
                - "content": str — the model's text response
                - "model": str — actual model used
                - "usage": dict — token usage
                - "raw": Any — raw provider response
        """
        ...

    def get_model_info(self, model: str) -> dict[str, Any]:
        """Get info about a model.

        Args:
            model: Model identifier.

        Returns:
            Dict with name, version, pricing info (best-effort).
        """
        return {"name": model, "version": model, "pricing": None}


# Provider registry
_providers: dict[str, type[BaseProvider]] = {}


def register_provider(name: str, cls: type[BaseProvider]) -> None:
    """Register a provider class by name."""
    _providers[name] = cls


def get_provider(name: str) -> BaseProvider:
    """Get a provider instance by name.

    Args:
        name: Provider name (e.g. 'openai', 'anthropic', 'litellm').

    Returns:
        Instantiated provider.

    Raises:
        ImportError: If the provider's SDK is not installed.
        KeyError: If provider is not registered.
    """
    if name not in _providers:
        # Try lazy imports
        if name == "openai":
            from anchor.providers.openai import OpenAIProvider
            register_provider("openai", OpenAIProvider)
        elif name == "anthropic":
            from anchor.providers.anthropic import AnthropicProvider
            register_provider("anthropic", AnthropicProvider)
        elif name == "litellm":
            from anchor.providers.litellm import LiteLLMProvider
            register_provider("litellm", LiteLLMProvider)
        else:
            raise KeyError(f"Unknown provider: '{name}'. Available: openai, anthropic, litellm")

    return _providers[name]()


__all__ = ["BaseProvider", "get_provider", "register_provider"]

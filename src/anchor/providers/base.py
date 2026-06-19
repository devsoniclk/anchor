"""Base provider — abstract interface for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseProvider(ABC):
    """Abstract base class for LLM providers.

    All providers must implement the `complete` method, which takes
    messages in OpenAI chat format and returns a normalized response dict.
    """

    @abstractmethod
    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a completion request to the provider.

        Args:
            messages: Chat messages in OpenAI format.
            model: Exact model version string.
            **kwargs: Provider-specific params (temperature, max_tokens, etc.)

        Returns:
            Normalized response dict with keys:
                - content: str — the text response
                - model: str — actual model used
                - usage: dict — token usage {"prompt_tokens", "completion_tokens"}
                - raw: Any — raw provider response object
        """
        ...

    def get_model_info(self, model: str) -> dict[str, Any]:
        """Get metadata about a model.

        Args:
            model: Model identifier.

        Returns:
            Dict with name, version, pricing info.
        """
        return {"name": model, "version": model, "pricing": None}

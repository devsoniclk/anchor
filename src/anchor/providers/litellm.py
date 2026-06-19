"""LiteLLM provider — unified interface wrapping litellm.completion()."""

from __future__ import annotations

from typing import Any

from anchor.providers.base import BaseProvider


class LiteLLMProvider(BaseProvider):
    """Provider using LiteLLM for unified access to 100+ LLM providers.

    This is the recommended provider — it supports OpenAI, Anthropic, Google,
    Mistral, and many more through a single interface.

    Requires: pip install litellm
    """

    def __init__(self, **kwargs: Any):
        try:
            import litellm  # noqa: F401
        except ImportError:
            raise ImportError(
                "The 'litellm' package is required for LiteLLMProvider. "
                "Install it with: pip install litellm"
            )
        self._kwargs = kwargs

    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        from litellm import completion

        merged = {**self._kwargs, **kwargs}
        response = completion(model=model, messages=messages, **merged)

        content = response.choices[0].message.content or ""
        usage = {}
        if response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": getattr(response.usage, "total_tokens", None),
            }

        return {
            "content": content,
            "model": response.model,
            "usage": usage,
            "raw": response,
        }

    def get_model_info(self, model: str) -> dict[str, Any]:
        try:
            from litellm import get_model_info as _get_info

            info = _get_info(model)
            return {
                "name": model,
                "version": model,
                "provider": info.get("litellm_provider", "unknown"),
                "pricing": {
                    "input_cost_per_token": info.get("input_cost_per_token"),
                    "output_cost_per_token": info.get("output_cost_per_token"),
                },
            }
        except Exception:
            return {"name": model, "version": model, "provider": "unknown", "pricing": None}

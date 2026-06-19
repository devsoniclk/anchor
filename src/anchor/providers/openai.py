"""OpenAI provider — wraps the OpenAI Python SDK."""

from __future__ import annotations

from typing import Any

from anchor.providers.base import BaseProvider


class OpenAIProvider(BaseProvider):
    """Provider using the OpenAI Python SDK directly.

    Requires: pip install openai
    """

    def __init__(self, api_key: str | None = None, **client_kwargs: Any):
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "The 'openai' package is required for OpenAIProvider. "
                "Install it with: pip install openai"
            )
        self._client = OpenAI(api_key=api_key, **client_kwargs)

    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        response = self._client.chat.completions.create(
            model=model,
            messages=messages,
            **kwargs,
        )

        content = response.choices[0].message.content or ""
        usage = {}
        if response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        return {
            "content": content,
            "model": response.model,
            "usage": usage,
            "raw": response,
        }

    def get_model_info(self, model: str) -> dict[str, Any]:
        return {
            "name": model,
            "version": model,
            "provider": "openai",
            "pricing": None,
        }

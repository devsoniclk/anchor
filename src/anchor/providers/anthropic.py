"""Anthropic provider — wraps the Anthropic Python SDK."""

from __future__ import annotations

from typing import Any

from anchor.providers.base import BaseProvider


class AnthropicProvider(BaseProvider):
    """Provider using the Anthropic Python SDK directly.

    Requires: pip install anthropic
    """

    def __init__(self, api_key: str | None = None, **client_kwargs: Any):
        try:
            import anthropic
        except ImportError:
            raise ImportError(
                "The 'anthropic' package is required for AnthropicProvider. "
                "Install it with: pip install anthropic"
            )
        self._client = anthropic.Anthropic(api_key=api_key, **client_kwargs)

    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        # Extract system message if present
        system_msg = None
        chat_messages = []
        for msg in messages:
            if msg.get("role") == "system":
                system_msg = msg["content"]
            else:
                chat_messages.append(msg)

        create_kwargs = dict(
            model=model,
            messages=chat_messages,
            max_tokens=kwargs.pop("max_tokens", 4096),
            **kwargs,
        )
        if system_msg:
            create_kwargs["system"] = system_msg

        response = self._client.messages.create(**create_kwargs)

        content = ""
        for block in response.content:
            if block.type == "text":
                content += block.text

        usage = {
            "prompt_tokens": response.usage.input_tokens,
            "completion_tokens": response.usage.output_tokens,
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
            "provider": "anthropic",
            "pricing": None,
        }

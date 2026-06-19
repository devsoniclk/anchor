"""anchor — Pin agents to model versions, snapshot behavior, diff outputs."""

__version__ = "0.1.0"

from anchor.registry import ModelRegistry

_registry: ModelRegistry | None = None


def _get_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry.from_config("anchor.yaml")
    return _registry


def complete(messages: list[dict], model: str = "default", **kwargs):
    """Complete using a pinned logical model name.

    Args:
        messages: Chat messages in OpenAI format.
        model: Logical model name from anchor.yaml.
        **kwargs: Additional provider kwargs (temperature, max_tokens, etc.)

    Returns:
        Provider response object.
    """
    reg = _get_registry()
    provider_name, version, params = reg.resolve(model)

    # Merge config params with call-time kwargs (kwargs override)
    merged = {**params, **kwargs}

    # Import provider dynamically
    from anchor.providers import get_provider

    provider = get_provider(provider_name)
    return provider.complete(messages=messages, model=version, **merged)


__all__ = ["ModelRegistry", "complete", "__version__"]

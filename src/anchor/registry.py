"""Model registry — maps logical names to pinned model versions."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ModelPin:
    """A pinned model configuration."""

    logical_name: str
    provider: str
    version: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class RegistryViolation:
    """A config validation issue."""

    logical_name: str
    message: str
    severity: str = "error"  # "error" or "warning"


# Known alias patterns (without date/version suffixes)
ALIAS_PATTERNS: list[re.Pattern] = [
    re.compile(r"^gpt-4$"),
    re.compile(r"^gpt-4o$"),
    re.compile(r"^gpt-4o-mini$"),
    re.compile(r"^gpt-3\.5-turbo$"),
    re.compile(r"^gpt-5$"),
    re.compile(r"^claude-3-opus$"),
    re.compile(r"^claude-3-sonnet$"),
    re.compile(r"^claude-3-haiku$"),
    re.compile(r"^claude-3\.5-sonnet$"),
    re.compile(r"^claude-3\.5-haiku$"),
    re.compile(r"^gemini-pro$"),
    re.compile(r"^gemini-ultra$"),
    re.compile(r"^gemini-1\.5-pro$"),
    re.compile(r"^gemini-1\.5-flash$"),
    re.compile(r"^mistral-large$"),
    re.compile(r"^mistral-medium$"),
    re.compile(r"^llama-3-70b$"),
    re.compile(r"^llama-3-8b$"),
]


def is_alias(version: str) -> bool:
    """Check if a model version string looks like a bare alias."""
    return any(p.match(version) for p in ALIAS_PATTERNS)


class ModelRegistry:
    """Registry mapping logical model names to pinned versions."""

    def __init__(self, pins: dict[str, ModelPin], rules: dict[str, Any] | None = None):
        self._pins = pins
        self._rules = rules or {}

    @classmethod
    def from_config(cls, path: str | Path) -> ModelRegistry:
        """Load registry from an anchor.yaml config file.

        Args:
            path: Path to anchor.yaml.

        Returns:
            Configured ModelRegistry instance.

        Raises:
            FileNotFoundError: If config file doesn't exist.
            ValueError: If config is invalid.
        """
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Config not found: {p}")

        with open(p) as f:
            raw = yaml.safe_load(f)

        if not isinstance(raw, dict) or "models" not in raw:
            raise ValueError("Config must have a 'models' key")

        pins: dict[str, ModelPin] = {}
        for name, cfg in raw["models"].items():
            if not isinstance(cfg, dict):
                raise ValueError(f"Model '{name}' must be a mapping")
            if "provider" not in cfg or "version" not in cfg:
                raise ValueError(f"Model '{name}' must have 'provider' and 'version'")

            params = {k: v for k, v in cfg.items() if k not in ("provider", "version")}
            pins[name] = ModelPin(
                logical_name=name,
                provider=cfg["provider"],
                version=cfg["version"],
                params=params,
            )

        rules = raw.get("rules", {})
        return cls(pins=pins, rules=rules)

    def resolve(self, logical_name: str) -> tuple[str, str, dict[str, Any]]:
        """Resolve a logical name to (provider, exact_version, params).

        Args:
            logical_name: The logical model name (e.g. 'reasoner').

        Returns:
            Tuple of (provider_name, model_version, params_dict).

        Raises:
            KeyError: If logical name not found.
        """
        if logical_name not in self._pins:
            raise KeyError(f"Unknown model: '{logical_name}'. Available: {list(self._pins)}")
        pin = self._pins[logical_name]
        return pin.provider, pin.version, pin.params

    def get_pin(self, logical_name: str) -> ModelPin:
        """Get the full ModelPin for a logical name."""
        if logical_name not in self._pins:
            raise KeyError(f"Unknown model: '{logical_name}'")
        return self._pins[logical_name]

    @property
    def pins(self) -> dict[str, ModelPin]:
        return dict(self._pins)

    @property
    def rules(self) -> dict[str, Any]:
        return dict(self._rules)

    def validate_config(self) -> list[RegistryViolation]:
        """Validate all pins are exact versions, not aliases.

        Returns:
            List of violations found.
        """
        violations: list[RegistryViolation] = []
        forbid_aliases = self._rules.get("forbid_aliases", False)
        warn_on_unpinned = self._rules.get("warn_on_unpinned", False)

        for name, pin in self._pins.items():
            if is_alias(pin.version):
                severity = "error" if forbid_aliases else "warning"
                violations.append(
                    RegistryViolation(
                        logical_name=name,
                        message=f"Pinned version '{pin.version}' is a bare alias. "
                        f"Use an exact version like '{pin.version}-20250414'.",
                        severity=severity,
                    )
                )

            if warn_on_unpinned and not re.search(r"\d{8}|\d+\.\d+", pin.version):
                violations.append(
                    RegistryViolation(
                        logical_name=name,
                        message=f"Version '{pin.version}' may not be a pinned version (no date or version number).",
                        severity="warning",
                    )
                )

        return violations

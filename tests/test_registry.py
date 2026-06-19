"""Tests for anchor.registry."""

import tempfile
from pathlib import Path

import pytest

from anchor.registry import ModelRegistry, ModelPin, is_alias


class TestIsAlias:
    def test_known_aliases(self):
        assert is_alias("gpt-4") is True
        assert is_alias("gpt-4o") is True
        assert is_alias("gpt-4o-mini") is True
        assert is_alias("claude-3-opus") is True
        assert is_alias("claude-3-sonnet") is True
        assert is_alias("gemini-pro") is True

    def test_pinned_versions(self):
        assert is_alias("gpt-4-0613") is False
        assert is_alias("gpt-4o-2024-08-06") is False
        assert is_alias("claude-opus-4-8") is False
        assert is_alias("claude-3-5-sonnet-20241022") is False


class TestModelRegistry:
    def _write_config(self, content: str) -> str:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(content)
            return f.name

    def test_from_config_basic(self):
        path = self._write_config("""
models:
  reasoner: { provider: anthropic, version: "claude-opus-4-8" }
  cheap: { provider: anthropic, version: "claude-haiku-4-5-20251001" }
rules:
  forbid_aliases: true
""")
        reg = ModelRegistry.from_config(path)
        assert "reasoner" in reg.pins
        assert "cheap" in reg.pins
        assert reg.pins["reasoner"].provider == "anthropic"

    def test_resolve(self):
        path = self._write_config("""
models:
  coder: { provider: openai, version: "gpt-4.1-2025-04-14", temperature: 0.0 }
""")
        reg = ModelRegistry.from_config(path)
        provider, version, params = reg.resolve("coder")
        assert provider == "openai"
        assert version == "gpt-4.1-2025-04-14"
        assert params["temperature"] == 0.0

    def test_resolve_unknown_raises(self):
        path = self._write_config("""
models:
  x: { provider: openai, version: "gpt-4.1-2025-04-14" }
""")
        reg = ModelRegistry.from_config(path)
        with pytest.raises(KeyError):
            reg.resolve("nonexistent")

    def test_validate_detects_alias(self):
        path = self._write_config("""
models:
  bad: { provider: openai, version: "gpt-4" }
rules:
  forbid_aliases: true
""")
        reg = ModelRegistry.from_config(path)
        violations = reg.validate_config()
        assert len(violations) == 1
        assert violations[0].severity == "error"
        assert "alias" in violations[0].message.lower()

    def test_validate_clean_config(self):
        path = self._write_config("""
models:
  good: { provider: openai, version: "gpt-4-0613" }
rules:
  forbid_aliases: true
""")
        reg = ModelRegistry.from_config(path)
        violations = reg.validate_config()
        assert len(violations) == 0

    def test_missing_models_key(self):
        path = self._write_config("rules: {}")
        with pytest.raises(ValueError, match="models"):
            ModelRegistry.from_config(path)

    def test_missing_provider(self):
        path = self._write_config("""
models:
  bad: { version: "gpt-4" }
""")
        with pytest.raises(ValueError, match="provider"):
            ModelRegistry.from_config(path)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            ModelRegistry.from_config("/nonexistent/anchor.yaml")

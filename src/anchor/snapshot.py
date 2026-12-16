"""Snapshot store — record and load golden-suite prompt/response pairs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SnapshotStore:
    """Store for golden-suite prompt/response pairs in JSONL format.

    Each line is a JSON object with: prompt, model, response, timestamp, metadata.
    """

    def __init__(self, base_dir: str | Path = "snapshots"):
        # Created on demand: record() makes the suite's folder, and reading
        # or diffing should not leave an empty snapshots/ folder behind.
        self._base_dir = Path(base_dir)

    def record(
        self,
        suite_path: str | Path,
        model_name: str,
        prompt: str,
        response: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Record a prompt/response pair to a suite file.

        Args:
            suite_path: Path to the JSONL suite file (relative or absolute).
            model_name: The model that produced this response.
            prompt: The input prompt.
            response: The model's response.
            metadata: Optional extra metadata to store.
        """
        path = Path(suite_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        entry = {
            "prompt": prompt,
            "model": model_name,
            "response": response,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
        }

        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def load(
        self,
        suite_path: str | Path,
        model_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """Load entries from a suite file.

        Args:
            suite_path: Path to the JSONL suite file.
            model_name: If set, filter to only entries for this model.

        Returns:
            List of entry dicts with keys: prompt, model, response, timestamp, metadata.
        """
        path = Path(suite_path)
        if not path.exists():
            return []

        entries: list[dict[str, Any]] = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                entry = json.loads(line)
                if model_name is None or entry.get("model") == model_name:
                    entries.append(entry)

        return entries

    def list_models(self, suite_path: str | Path) -> list[str]:
        """List all unique model names in a suite file.

        Args:
            suite_path: Path to the JSONL suite file.

        Returns:
            Sorted list of unique model names.
        """
        entries = self.load(suite_path)
        return sorted(set(e["model"] for e in entries))

    def list_suites(self) -> list[Path]:
        """List all suite files in the base directory."""
        return sorted(self._base_dir.glob("*.jsonl"))


def record_from_completion(
    suite_path: str | Path,
    model_name: str,
    prompt: str,
    completion_response: dict[str, Any],
    metadata: dict[str, Any] | None = None,
) -> None:
    """Convenience: record from a provider completion response dict.

    Args:
        suite_path: Path to the suite file.
        model_name: Logical or actual model name.
        prompt: The input prompt.
        completion_response: Response dict from a provider's complete() method.
        metadata: Optional extra metadata.
    """
    store = SnapshotStore()
    store.record(
        suite_path=suite_path,
        model_name=model_name,
        prompt=prompt,
        response=completion_response.get("content", ""),
        metadata={
            **(metadata or {}),
            "usage": completion_response.get("usage", {}),
            "actual_model": completion_response.get("model", model_name),
        },
    )

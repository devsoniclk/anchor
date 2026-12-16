"""Diff engine — textual and semantic comparison of model responses."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class PromptDiff:
    """Diff result for a single prompt."""

    prompt: str
    response_a: str
    response_b: str
    text_diff: str
    text_similarity: float  # 0.0 to 1.0


@dataclass
class DiffReport:
    """Aggregate report from comparing two model runs on a suite."""

    model_a: str
    model_b: str
    diffs: list[PromptDiff] = field(default_factory=list)

    @property
    def mean_similarity(self) -> float:
        if not self.diffs:
            return 1.0
        return sum(d.text_similarity for d in self.diffs) / len(self.diffs)

    @property
    def drifted_count(self, threshold: float = 0.8) -> int:
        """Count prompts with similarity below threshold."""
        return sum(1 for d in self.diffs if d.text_similarity < threshold)

    def to_text(self) -> str:
        """Render the report as human-readable text."""
        lines = [
            f"=== Drift Report: {self.model_a} → {self.model_b} ===",
            f"Prompts compared: {len(self.diffs)}",
            f"Mean similarity: {self.mean_similarity:.2%}",
            f"Drifted prompts (< 80% similar): {self.drifted_count}",
            "",
        ]
        for i, d in enumerate(self.diffs, 1):
            lines.append(f"--- Prompt {i} ---")
            lines.append(f"Similarity: {d.text_similarity:.2%}")
            if d.text_similarity < 1.0:
                lines.append(d.text_diff)
            else:
                lines.append("  (identical)")
            lines.append("")
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the report to a dict."""
        return {
            "model_a": self.model_a,
            "model_b": self.model_b,
            "mean_similarity": self.mean_similarity,
            "drifted_count": self.drifted_count,
            "prompts": [
                {
                    "prompt": d.prompt,
                    "similarity": d.text_similarity,
                    "text_diff": d.text_diff,
                    "response_a_preview": d.response_a[:200],
                    "response_b_preview": d.response_b[:200],
                }
                for d in self.diffs
            ],
        }


class DiffEngine:
    """Engine for comparing model responses textually and semantically."""

    def text_diff(self, response_a: str, response_b: str) -> str:
        """Compute a unified diff between two response strings.

        Args:
            response_a: First response text.
            response_b: Second response text.

        Returns:
            Unified diff string.
        """
        # Compare lines without their endings and join with newlines, so the
        # ---/+++/@@ headers and a last line with no trailing newline each
        # stay on a line of their own.
        diff = difflib.unified_diff(
            response_a.splitlines(), response_b.splitlines(),
            fromfile="model_a", tofile="model_b",
            lineterm="",
        )
        return "\n".join(diff)

    def semantic_score(self, response_a: str, response_b: str) -> float:
        """Compute a semantic similarity score between two responses.

        Uses token (word) overlap ratio (Jaccard-like). For production use,
        swap in embedding-based similarity.

        Args:
            response_a: First response text.
            response_b: Second response text.

        Returns:
            Similarity score from 0.0 (completely different) to 1.0 (identical).
        """
        if not response_a and not response_b:
            return 1.0
        if not response_a or not response_b:
            return 0.0

        tokens_a = set(response_a.lower().split())
        tokens_b = set(response_b.lower().split())

        if not tokens_a and not tokens_b:
            return 1.0

        intersection = tokens_a & tokens_b
        union = tokens_a | tokens_b

        return len(intersection) / len(union) if union else 1.0

    def suite_diff(
        self,
        suite_a: str | Path,
        suite_b: str | Path,
    ) -> DiffReport:
        """Diff two suite files prompt-by-prompt.

        Suites are matched by prompt text. Each suite should contain
        entries for one model each.

        Args:
            suite_a: Path to first suite JSONL file.
            suite_b: Path to second suite JSONL file.

        Returns:
            DiffReport with per-prompt diffs and aggregate scores.
        """
        entries_a = _load_suite_dict(suite_a)
        entries_b = _load_suite_dict(suite_b)

        # Determine model names from first entry
        model_a = "model_a"
        model_b = "model_b"
        if entries_a:
            model_a = next(iter(entries_a.values())).get("model", "model_a")
        if entries_b:
            model_b = next(iter(entries_b.values())).get("model", "model_b")

        # Match by prompt
        all_prompts = set(entries_a.keys()) | set(entries_b.keys())
        diffs: list[PromptDiff] = []

        for prompt in sorted(all_prompts):
            resp_a = entries_a.get(prompt, {}).get("response", "")
            resp_b = entries_b.get(prompt, {}).get("response", "")

            text_diff = self.text_diff(resp_a, resp_b)
            similarity = self.semantic_score(resp_a, resp_b)

            diffs.append(PromptDiff(
                prompt=prompt,
                response_a=resp_a,
                response_b=resp_b,
                text_diff=text_diff,
                text_similarity=similarity,
            ))

        return DiffReport(model_a=model_a, model_b=model_b, diffs=diffs)


def _load_suite_dict(path: str | Path) -> dict[str, dict[str, Any]]:
    """Load a JSONL suite into a dict keyed by prompt text."""
    p = Path(path)
    result: dict[str, dict[str, Any]] = {}
    if not p.exists():
        return result
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            result[entry["prompt"]] = entry
    return result

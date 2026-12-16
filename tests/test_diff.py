"""Tests for anchor.diff."""

import json
import tempfile
from pathlib import Path

from anchor.diff import DiffEngine, DiffReport, PromptDiff


class TestDiffEngine:
    def setup_method(self):
        self.engine = DiffEngine()

    def test_text_diff_identical(self):
        diff = self.engine.text_diff("hello world", "hello world")
        assert diff == ""

    def test_text_diff_different(self):
        diff = self.engine.text_diff("hello world", "hello, world!")
        assert "model_a" in diff
        assert "model_b" in diff
        assert "-" in diff or "+" in diff

    def test_semantic_score_identical(self):
        score = self.engine.semantic_score("the cat sat", "the cat sat")
        assert score == 1.0

    def test_semantic_score_similar(self):
        score = self.engine.semantic_score("the cat sat on the mat", "the cat sat upon the mat")
        assert score > 0.5

    def test_semantic_score_different(self):
        score = self.engine.semantic_score("hello world", "quantum physics is complex")
        assert score < 0.3

    def test_semantic_score_empty(self):
        assert self.engine.semantic_score("", "") == 1.0
        assert self.engine.semantic_score("hello", "") == 0.0
        assert self.engine.semantic_score("", "hello") == 0.0

    def test_suite_diff(self):
        tmpdir = tempfile.mkdtemp()
        suite_a = Path(tmpdir) / "a.jsonl"
        suite_b = Path(tmpdir) / "b.jsonl"

        entries = [
            {"prompt": "q1", "model": "m1", "response": "answer one"},
            {"prompt": "q2", "model": "m1", "response": "answer two"},
        ]
        with open(suite_a, "w") as f:
            for e in entries:
                f.write(json.dumps(e) + "\n")

        entries_b = [
            {"prompt": "q1", "model": "m2", "response": "answer one modified"},
            {"prompt": "q2", "model": "m2", "response": "answer two"},
        ]
        with open(suite_b, "w") as f:
            for e in entries_b:
                f.write(json.dumps(e) + "\n")

        report = self.engine.suite_diff(str(suite_a), str(suite_b))
        assert isinstance(report, DiffReport)
        assert len(report.diffs) == 2
        assert report.model_a == "m1"
        assert report.model_b == "m2"
        # q1 should be different, q2 identical
        assert report.diffs[0].text_similarity < 1.0
        assert report.diffs[1].text_similarity == 1.0

    def test_report_to_text(self):
        report = DiffReport(
            model_a="a", model_b="b",
            diffs=[PromptDiff(
                prompt="test", response_a="a", response_b="b",
                text_diff="--- a\n+++ b", text_similarity=0.5,
            )],
        )
        text = report.to_text()
        assert "Drift Report" in text
        assert "Mean similarity" in text

    def test_report_to_dict(self):
        report = DiffReport(model_a="a", model_b="b", diffs=[])
        d = report.to_dict()
        assert d["model_a"] == "a"
        assert isinstance(d["prompts"], list)


def test_text_diff_keeps_headers_and_last_line_separate():
    diff = DiffEngine().text_diff("a\nb\nc", "a\nB\nC")
    assert diff.splitlines() == [
        "--- model_a",
        "+++ model_b",
        "@@ -1,3 +1,3 @@",
        " a",
        "-b",
        "-c",
        "+B",
        "+C",
    ]


def test_cli_diff_prints_brackets_in_responses_verbatim(tmp_path, monkeypatch):
    from click.testing import CliRunner

    from anchor.cli import main
    from anchor.snapshot import SnapshotStore

    monkeypatch.chdir(tmp_path)
    suite = tmp_path / "suite.jsonl"
    store = SnapshotStore(base_dir=tmp_path)
    store.record(suite, "old", "q", "use [bold]x[/bold] here")
    store.record(suite, "new", "q", "use [red]y[/red] here")

    result = CliRunner().invoke(
        main, ["diff", "--suite", str(suite), "--from-model", "old", "--to-model", "new"]
    )

    assert result.exit_code == 0, result.output
    assert "[bold]x[/bold]" in result.output
    assert "[red]y[/red]" in result.output
    assert not (tmp_path / "snapshots").exists()

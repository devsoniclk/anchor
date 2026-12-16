"""Tests for anchor.snapshot."""

import json
import tempfile
from pathlib import Path

from anchor.snapshot import SnapshotStore


class TestSnapshotStore:
    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.store = SnapshotStore(base_dir=self.tmpdir)

    def _suite_path(self) -> str:
        return str(Path(self.tmpdir) / "test_suite.jsonl")

    def test_record_and_load(self):
        path = self._suite_path()
        self.store.record(path, "model_a", "What is 2+2?", "4")
        self.store.record(path, "model_a", "Capital of France?", "Paris")

        entries = self.store.load(path)
        assert len(entries) == 2
        assert entries[0]["prompt"] == "What is 2+2?"
        assert entries[0]["response"] == "4"
        assert entries[0]["model"] == "model_a"
        assert "timestamp" in entries[0]

    def test_load_filtered_by_model(self):
        path = self._suite_path()
        self.store.record(path, "model_a", "q1", "a1")
        self.store.record(path, "model_b", "q1", "a2")
        self.store.record(path, "model_a", "q2", "a3")

        entries_a = self.store.load(path, model_name="model_a")
        assert len(entries_a) == 2

        entries_b = self.store.load(path, model_name="model_b")
        assert len(entries_b) == 1

    def test_load_nonexistent(self):
        entries = self.store.load("/nonexistent/file.jsonl")
        assert entries == []

    def test_list_models(self):
        path = self._suite_path()
        self.store.record(path, "alpha", "q", "a")
        self.store.record(path, "beta", "q", "a")
        self.store.record(path, "alpha", "q2", "a2")

        models = self.store.list_models(path)
        assert models == ["alpha", "beta"]

    def test_metadata_stored(self):
        path = self._suite_path()
        self.store.record(path, "m", "prompt", "resp", metadata={"temp": 0.5})
        entries = self.store.load(path)
        assert entries[0]["metadata"]["temp"] == 0.5


def test_store_does_not_create_its_folder_until_recording(tmp_path):
    base = tmp_path / "snapshots"
    store = SnapshotStore(base_dir=base)
    assert not base.exists()
    assert store.list_suites() == []

    store.record(base / "suite.jsonl", "m", "p", "r")
    assert store.list_suites() == [base / "suite.jsonl"]

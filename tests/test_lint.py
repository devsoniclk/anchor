"""Tests for anchor.lint."""

import tempfile
from pathlib import Path

from anchor.lint import AliasGuard, LintViolation


class TestAliasGuard:
    def setup_method(self):
        self.guard = AliasGuard()

    def _write_temp(self, content: str, suffix: str = ".py") -> str:
        with tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False) as f:
            f.write(content)
            return f.name

    def test_detects_gpt4_alias(self):
        path = self._write_temp('model = "gpt-4"\n')
        violations = self.guard.scan_file(path)
        assert len(violations) == 1
        assert "gpt-4" in violations[0].message
        assert violations[0].line == 1

    def test_detects_claude_alias(self):
        path = self._write_temp('model = "claude-3-opus"\n')
        violations = self.guard.scan_file(path)
        assert len(violations) == 1
        assert "claude-3-opus" in violations[0].message

    def test_no_violation_for_pinned_version(self):
        path = self._write_temp('model = "gpt-4-0613"\n')
        violations = self.guard.scan_file(path)
        assert len(violations) == 0

    def test_detects_multiple_aliases(self):
        code = '''
models = ["gpt-4", "claude-3-opus", "gemini-pro"]
'''
        path = self._write_temp(code)
        violations = self.guard.scan_file(path)
        assert len(violations) == 3

    def test_scan_directory(self):
        tmpdir = tempfile.mkdtemp()
        # Create a file with an alias
        p = Path(tmpdir) / "config.py"
        p.write_text('model = "gpt-4o"\n')

        violations = self.guard.scan_directory(tmpdir)
        assert len(violations) >= 1
        assert any("gpt-4o" in v.message for v in violations)

    def test_scan_directory_skips_venv(self):
        tmpdir = tempfile.mkdtemp()
        venv_dir = Path(tmpdir) / ".venv"
        venv_dir.mkdir()
        p = venv_dir / "config.py"
        p.write_text('model = "gpt-4"\n')

        violations = self.guard.scan_directory(tmpdir)
        assert len(violations) == 0

    def test_violation_attributes(self):
        path = self._write_temp('model = "gpt-4"\n')
        violations = self.guard.scan_file(path)
        v = violations[0]
        assert v.file == path
        assert v.line == 1
        assert v.column > 0
        assert v.suggested_fix
        assert v.severity == "warning"

    def test_nonexistent_file(self):
        violations = self.guard.scan_file("/nonexistent/file.py")
        assert violations == []

    def test_non_python_extensions(self):
        path = self._write_temp('model: "gpt-4"\n', suffix=".yaml")
        violations = self.guard.scan_file(path)
        assert len(violations) == 1

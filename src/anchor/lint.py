"""Alias guard — lint code for bare model aliases."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass
class LintViolation:
    """A detected bare alias in source code."""

    file: str
    line: int
    column: int
    message: str
    suggested_fix: str
    severity: str = "warning"


# Patterns for known bare aliases (without date/version suffixes)
# Each tuple: (regex_pattern, example_fix_description)
ALIAS_RULES: list[tuple[str, str]] = [
    # OpenAI
    (r'["\']gpt-4["\']', 'gpt-4 → gpt-4-0613 or gpt-4-turbo-2024-04-09'),
    (r'["\']gpt-4o["\']', 'gpt-4o → gpt-4o-2024-08-06'),
    (r'["\']gpt-4o-mini["\']', 'gpt-4o-mini → gpt-4o-mini-2024-07-18'),
    (r'["\']gpt-3\.5-turbo["\']', 'gpt-3.5-turbo → gpt-3.5-turbo-0125'),
    (r'["\']gpt-5["\']', 'gpt-5 → gpt-5-2025-05-14 or latest dated version'),
    # Anthropic
    (r'["\']claude-3-opus["\']', 'claude-3-opus → claude-3-opus-20240229'),
    (r'["\']claude-3-sonnet["\']', 'claude-3-sonnet → claude-3-sonnet-20240229'),
    (r'["\']claude-3-haiku["\']', 'claude-3-haiku → claude-3-haiku-20240307'),
    (r'["\']claude-3\.5-sonnet["\']', 'claude-3.5-sonnet → claude-3-5-sonnet-20241022'),
    (r'["\']claude-3\.5-haiku["\']', 'claude-3.5-haiku → claude-3-5-haiku-20241022'),
    # Google
    (r'["\']gemini-pro["\']', 'gemini-pro → gemini-pro-1.0 or specific version'),
    (r'["\']gemini-ultra["\']', 'gemini-ultra → specific versioned name'),
    (r'["\']gemini-1\.5-pro["\']', 'gemini-1.5-pro → gemini-1.5-pro-002'),
    (r'["\']gemini-1\.5-flash["\']', 'gemini-1.5-flash → gemini-1.5-flash-002'),
    # Mistral
    (r'["\']mistral-large["\']', 'mistral-large → mistral-large-2407'),
    (r'["\']mistral-medium["\']', 'mistral-medium → specific versioned name'),
    # Meta
    (r'["\']llama-3-70b["\']', 'llama-3-70b → llama-3-70b-instruct or specific version'),
    (r'["\']llama-3-8b["\']', 'llama-3-8b → llama-3-8b-instruct or specific version'),
]

# Compile patterns for efficiency
_COMPILED_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(pattern), fix) for pattern, fix in ALIAS_RULES
]


class AliasGuard:
    """Linter that detects bare model aliases in source code."""

    def __init__(self, extra_rules: list[tuple[str, str]] | None = None):
        """Initialize with optional extra alias patterns.

        Args:
            extra_rules: Additional (regex_pattern, fix_description) tuples.
        """
        self._rules = list(_COMPILED_RULES)
        if extra_rules:
            for pattern, fix in extra_rules:
                self._rules.append((re.compile(pattern), fix))

    def scan_file(self, path: str | Path) -> list[LintViolation]:
        """Scan a single file for bare aliases.

        Args:
            path: Path to source file.

        Returns:
            List of violations found.
        """
        p = Path(path)
        if not p.exists() or not p.is_file():
            return []

        violations: list[LintViolation] = []

        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, PermissionError):
            return []

        for line_num, line in enumerate(text.splitlines(), start=1):
            for compiled_pattern, fix_description in self._rules:
                for match in compiled_pattern.finditer(line):
                    violations.append(LintViolation(
                        file=str(p),
                        line=line_num,
                        column=match.start() + 1,
                        message=f"Bare model alias detected: {match.group()}. "
                                f"Use a pinned version instead.",
                        suggested_fix=fix_description,
                    ))

        return violations

    def scan_directory(
        self,
        path: str | Path,
        extensions: Sequence[str] = (".py", ".yaml", ".yml", ".json", ".toml", ".cfg", ".env"),
    ) -> list[LintViolation]:
        """Recursively scan a directory for bare aliases.

        Args:
            path: Root directory to scan.
            extensions: File extensions to check.

        Returns:
            List of all violations found, sorted by file then line.
        """
        root = Path(path)
        if not root.exists():
            return []

        violations: list[LintViolation] = []

        if root.is_file():
            return self.scan_file(root)

        for ext in extensions:
            for file_path in root.rglob(f"*{ext}"):
                # Skip common non-source directories
                parts = file_path.parts
                if any(p in parts for p in (".venv", "venv", "node_modules", ".git", "__pycache__")):
                    continue
                violations.extend(self.scan_file(file_path))

        violations.sort(key=lambda v: (v.file, v.line, v.column))
        return violations

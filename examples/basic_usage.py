"""Basic usage example for anchor."""

# 1. Pin your models in anchor.yaml, then use them by logical name:
#
#   from anchor import complete
#   response = complete(messages=[{"role": "user", "content": "Hello"}], model="reasoner")

# 2. Or work with the registry directly:
from anchor.registry import ModelRegistry

# For demo purposes, create an in-memory config
import tempfile
import os

config_content = """
models:
  reasoner: { provider: litellm, version: "claude-opus-4-8", temperature: 0.0 }
  cheap: { provider: litellm, version: "claude-haiku-4-5-20251001", temperature: 0.7 }
rules:
  forbid_aliases: true
"""

# Write temp config for demo
with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
    f.write(config_content)
    config_path = f.name

try:
    reg = ModelRegistry.from_config(config_path)

    # Resolve a logical name
    provider, version, params = reg.resolve("reasoner")
    print(f"Provider: {provider}")
    print(f"Version:  {version}")
    print(f"Params:   {params}")

    # Validate config
    violations = reg.validate_config()
    if violations:
        for v in violations:
            print(f"  {v.severity}: {v.message}")
    else:
        print("Config is valid!")

    # 3. Snapshot and diff examples
    from anchor.snapshot import SnapshotStore
    from anchor.diff import DiffEngine

    store = SnapshotStore(base_dir="/tmp/anchor_demo")

    # Record some entries
    store.record("demo_suite.jsonl", "model_a", "What is 2+2?", "4")
    store.record("demo_suite.jsonl", "model_a", "Capital of France?", "Paris")
    store.record("demo_suite.jsonl", "model_b", "What is 2+2?", "The answer is 4.")
    store.record("demo_suite.jsonl", "model_b", "Capital of France?", "The capital of France is Paris.")

    # Load and diff
    engine = DiffEngine()
    report = engine.suite_diff(
        "/tmp/anchor_demo/demo_suite.jsonl",
        "/tmp/anchor_demo/demo_suite.jsonl",  # Same file, but entries are filtered by model
    )

    # For a real diff, you'd have separate suite files per model
    # Here we demonstrate the diff engine directly
    diff_text = engine.text_diff("Hello world", "Hello, world!")
    print(f"\nText diff:\n{diff_text}")

    score = engine.semantic_score("The capital of France is Paris", "Paris is France's capital")
    print(f"Semantic similarity: {score:.2%}")

    # 4. Lint example
    from anchor.lint import AliasGuard

    guard = AliasGuard()
    # Scan current file
    violations = guard.scan_file(__file__)
    if violations:
        for v in violations:
            print(f"  Lint: {v.file}:{v.line}:{v.column} - {v.message}")
    else:
        print("\nNo bare aliases in this file!")

finally:
    os.unlink(config_path)

# anchor

> Your provider changed the model behind gpt-5 last night. Your agent's behavior changed too. You didn't get a notification. **anchor** would have.

**anchor** is a thin interface that pins your agent to specific model versions, snapshots their behavior, and diffs outputs when you swap models — so silent deprecations and alias changes can't break production.

## Features

- **Pin by logical name** — map `reasoner`, `cheap`, `fast` to exact model versions in `anchor.yaml`
- **Behavior snapshots** — record golden suites of prompt→response pairs for regression testing
- **Drift detection** — re-run suites against a new model and diff the outputs (textual + semantic)
- **Alias guard linter** — catch bare aliases like `gpt-4` or `claude-3-opus` in your codebase before they silently change

## Quickstart

### 1. Pin your models

Create `anchor.yaml` in your project root:

```yaml
models:
  reasoner: { provider: anthropic, version: "claude-opus-4-8" }
  cheap: { provider: anthropic, version: "claude-haiku-4-5-20251001" }
  coder: { provider: openai, version: "gpt-4.1-2025-04-14" }
rules:
  forbid_aliases: true
```

### 2. Use pinned models in code

```python
from anchor import complete

# Always uses the exact pinned version — no surprises
response = complete(messages=[{"role": "user", "content": "Hello"}], model="reasoner")
```

### 3. Snapshot a golden suite

```bash
anchor snapshot --suite examples/golden_suite.jsonl --model reasoner
```

### 4. Diff behavior when swapping models

```bash
anchor diff --suite examples/golden_suite.jsonl --from reasoner --to cheap
```

### 5. Lint for bare aliases in CI

```bash
anchor lint ./src
```

## Provider Layer

anchor wraps [LiteLLM](https://github.com/BerriAI/litellm) for unified access to OpenAI, Anthropic, and 100+ other providers through a single interface.

```python
from anchor.providers import LiteLLMProvider

provider = LiteLLMProvider()
response = provider.complete(
    messages=[{"role": "user", "content": "Explain quantum computing"}],
    model="claude-opus-4-8",
    temperature=0.7,
)
```

## Diff Reports

```python
from anchor.diff import DiffEngine

engine = DiffEngine()
report = engine.suite_diff("snapshots/model_a.jsonl", "snapshots/model_b.jsonl")
print(report.to_text())
# Per-prompt diffs with text similarity scores
# Aggregate: mean similarity 0.87, 3/10 prompts drifted significantly
```

## Alias Guard

The linter detects bare model aliases that could silently change:

```python
# ❌ Bad — alias, could point to anything
model = "gpt-4"
model = "claude-3-opus"

# ✅ Good — pinned version
model = "gpt-4-0613"
model = "claude-opus-4-8"
```

## License

MIT

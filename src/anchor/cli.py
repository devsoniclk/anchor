"""CLI — command-line interface for anchor."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group()
@click.version_option(package_name="anchor")
def main():
    """anchor — pin models, snapshot behavior, detect drift."""


@main.command()
@click.argument("path", default=".")
@click.option("--json-output", is_flag=True, help="Output as JSON")
def lint(path: str, json_output: bool):
    """Scan source files for bare model aliases."""
    from anchor.lint import AliasGuard

    guard = AliasGuard()
    violations = guard.scan_directory(path)

    if json_output:
        data = [
            {
                "file": v.file,
                "line": v.line,
                "column": v.column,
                "message": v.message,
                "suggested_fix": v.suggested_fix,
                "severity": v.severity,
            }
            for v in violations
        ]
        click.echo(json.dumps(data, indent=2))
    else:
        if not violations:
            console.print("[green]✓ No bare aliases found.[/green]")
            return

        table = Table(title="Alias Guard Results")
        table.add_column("File", style="cyan")
        table.add_column("Line", style="yellow", justify="right")
        table.add_column("Message")
        table.add_column("Suggested Fix", style="green")

        for v in violations:
            table.add_row(v.file, str(v.line), v.message, v.suggested_fix)

        console.print(table)
        console.print(f"\n[red]{len(violations)} violation(s) found.[/red]")

    sys.exit(1 if violations else 0)


@main.command()
@click.option("--suite", required=True, help="Path to JSONL suite file")
@click.option("--model", required=True, help="Model name (logical or actual)")
@click.option("--prompt", help="Single prompt to record (instead of running a suite)")
@click.option("--response", help="Response text (with --prompt)")
def snapshot(suite: str, model: str, prompt: str | None, response: str | None):
    """Record model responses to a golden suite."""
    from anchor.snapshot import SnapshotStore

    store = SnapshotStore()

    if prompt and response:
        store.record(suite, model, prompt, response)
        console.print(f"[green]✓ Recorded 1 entry to {suite}[/green]")
    else:
        # Load existing suite entries and display status
        entries = store.load(suite)
        models = store.list_models(suite)
        console.print(f"Suite: {suite}")
        console.print(f"Entries: {len(entries)}")
        console.print(f"Models: {', '.join(models) if models else '(none)'}")
        console.print("[yellow]Use --prompt and --response to record a single entry.[/yellow]")


@main.command()
@click.option("--suite", required=True, help="Path to JSONL suite file")
@click.option("--from-model", "from_model", required=True, help="Source model name")
@click.option("--to-model", "to_model", required=True, help="Target model name")
@click.option("--json-output", is_flag=True, help="Output as JSON")
def diff(suite: str, from_model: str, to_model: str, json_output: bool):
    """Diff responses between two models on the same suite."""
    from anchor.diff import DiffEngine
    from anchor.snapshot import SnapshotStore

    store = SnapshotStore()
    entries_a = store.load(suite, model_name=from_model)
    entries_b = store.load(suite, model_name=to_model)

    if not entries_a:
        console.print(f"[red]No entries found for model '{from_model}' in {suite}[/red]")
        sys.exit(1)
    if not entries_b:
        console.print(f"[red]No entries found for model '{to_model}' in {suite}[/red]")
        sys.exit(1)

    # Write temp files for diff engine
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f_a:
        for e in entries_a:
            f_a.write(json.dumps(e) + "\n")
        temp_a = f_a.name

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f_b:
        for e in entries_b:
            f_b.write(json.dumps(e) + "\n")
        temp_b = f_b.name

    engine = DiffEngine()
    report = engine.suite_diff(temp_a, temp_b)

    # Clean up temp files
    Path(temp_a).unlink(missing_ok=True)
    Path(temp_b).unlink(missing_ok=True)

    if json_output:
        click.echo(json.dumps(report.to_dict(), indent=2))
    else:
        # Model output can contain [brackets]; print it as plain text so Rich
        # does not read them as markup.
        console.print(report.to_text(), markup=False, highlight=False)


@main.command("config")
@click.argument("action", type=click.Choice(["validate"]))
@click.option("--config", "config_path", default="anchor.yaml", help="Path to anchor.yaml")
def config_cmd(action: str, config_path: str):
    """Validate anchor.yaml configuration."""
    from anchor.registry import ModelRegistry

    try:
        reg = ModelRegistry.from_config(config_path)
    except (FileNotFoundError, ValueError) as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)

    violations = reg.validate_config()

    if not violations:
        console.print("[green]✓ Configuration is valid.[/green]")
        table = Table(title="Pinned Models")
        table.add_column("Logical Name", style="cyan")
        table.add_column("Provider")
        table.add_column("Version", style="green")
        for name, pin in reg.pins.items():
            table.add_row(name, pin.provider, pin.version)
        console.print(table)
    else:
        for v in violations:
            style = "red" if v.severity == "error" else "yellow"
            console.print(f"[{style}]{v.severity.upper()}: {v.logical_name}: {v.message}[/{style}]")
        sys.exit(1)


if __name__ == "__main__":
    main()

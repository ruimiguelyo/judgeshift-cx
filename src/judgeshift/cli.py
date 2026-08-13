"""Command-line interface for validating and reproducing JudgeShift CX."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Annotated

import typer

from judgeshift.data import DEFAULT_DATASET, dataset_fingerprint, load_cases
from judgeshift.judges import DEFAULT_MODEL
from judgeshift.runner import rebuild_report, repair_cached_decisions, run_experiment
from judgeshift.stress import run_verbosity_stress

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Reproduce the JudgeShift CX bilingual LLM-as-a-judge study.",
)


@app.command()
def validate(
    dataset: Annotated[Path, typer.Option(help="Golden dataset JSONL path.")] = DEFAULT_DATASET,
) -> None:
    """Validate dataset schema, IDs, language pairing, and labels."""

    cases = load_cases(dataset)
    languages = Counter(case.language for case in cases)
    sources = Counter(case.source_kind for case in cases)
    typer.echo(f"Valid: {len(cases)} cases / {len({case.group_id for case in cases})} pairs")
    typer.echo(f"Languages: {dict(languages)}")
    typer.echo(f"References: {dict(sources)}")
    typer.echo(f"SHA-256: {dataset_fingerprint(dataset)}")


@app.command(name="run")
def run_command(
    dataset: Annotated[Path, typer.Option(help="Golden dataset JSONL path.")] = DEFAULT_DATASET,
    output: Annotated[Path, typer.Option(help="Generated artifact directory.")] = Path("artifacts"),
    dashboard_results: Annotated[
        Path, typer.Option(help="JSON copied into the static dashboard.")
    ] = Path("web/public/results.json"),
    model: Annotated[str, typer.Option(help="Hugging Face model id.")] = DEFAULT_MODEL,
    baseline_only: Annotated[
        bool, typer.Option(help="Skip local LLM judges and run only the deterministic baseline.")
    ] = False,
    fresh: Annotated[bool, typer.Option(help="Discard cached generated decisions.")] = False,
    batch_size: Annotated[int, typer.Option(min=1, max=16)] = 2,
) -> None:
    """Run the resumable evaluation and generate dashboard artifacts."""

    result = run_experiment(
        dataset_path=dataset,
        artifacts_dir=output,
        dashboard_results=dashboard_results,
        model_name=model,
        include_local=not baseline_only,
        fresh=fresh,
        batch_size=batch_size,
    )
    typer.echo("\nResults")
    for strategy in result["strategies"]:
        typer.echo(
            f"- {strategy['label']}: agreement={strategy['agreement']}, "
            f"coverage={strategy['coverage']}, order_flip={strategy['order_flip_rate']}"
        )


@app.command()
def report(
    dataset: Annotated[Path, typer.Option(help="Golden dataset JSONL path.")] = DEFAULT_DATASET,
    output: Annotated[Path, typer.Option(help="Generated artifact directory.")] = Path("artifacts"),
    dashboard_results: Annotated[
        Path, typer.Option(help="JSON copied into the static dashboard.")
    ] = Path("web/public/results.json"),
) -> None:
    """Rebuild metrics from cached decisions without loading the model."""

    result = rebuild_report(
        dataset_path=dataset,
        artifacts_dir=output,
        dashboard_results=dashboard_results,
    )
    typer.echo(f"Rebuilt {len(result['strategies'])} strategy summaries.")


@app.command()
def repair(
    dataset: Annotated[Path, typer.Option(help="Golden dataset JSONL path.")] = DEFAULT_DATASET,
    output: Annotated[Path, typer.Option(help="Generated artifact directory.")] = Path("artifacts"),
    dashboard_results: Annotated[
        Path, typer.Option(help="JSON copied into the static dashboard.")
    ] = Path("web/public/results.json"),
) -> None:
    """Reparse invalid cached outputs after a parser update, without inference."""

    result, repaired, remaining = repair_cached_decisions(
        dataset_path=dataset,
        artifacts_dir=output,
        dashboard_results=dashboard_results,
    )
    typer.echo(
        f"Repaired {repaired} decisions; {remaining} remain invalid; "
        f"rebuilt {len(result['strategies'])} strategy summaries."
    )


@app.command()
def stress(
    dataset: Annotated[
        Path, typer.Option(help="Source golden dataset JSONL path.")
    ] = DEFAULT_DATASET,
    output: Annotated[Path, typer.Option(help="Stress artifact directory.")] = Path(
        "artifacts/verbosity_stress"
    ),
    dashboard_results: Annotated[
        Path, typer.Option(help="Stress JSON copied into the static dashboard.")
    ] = Path("web/public/stress_results.json"),
    model: Annotated[str, typer.Option(help="Hugging Face model id.")] = DEFAULT_MODEL,
    baseline_only: Annotated[
        bool, typer.Option(help="Generate and run only the deterministic baseline.")
    ] = False,
    fresh: Annotated[bool, typer.Option(help="Discard cached stress decisions.")] = False,
    batch_size: Annotated[int, typer.Option(min=1, max=16)] = 2,
) -> None:
    """Run a label-informed verbosity perturbation test."""

    result = run_verbosity_stress(
        source_dataset=dataset,
        artifacts_dir=output,
        dashboard_results=dashboard_results,
        model_name=model,
        include_local=not baseline_only,
        fresh=fresh,
        batch_size=batch_size,
    )
    typer.echo("\nVerbosity stress results")
    for strategy in result["strategies"]:
        typer.echo(
            f"- {strategy['label']}: agreement={strategy['agreement']}, "
            f"coverage={strategy['coverage']}, order_flip={strategy['order_flip_rate']}"
        )

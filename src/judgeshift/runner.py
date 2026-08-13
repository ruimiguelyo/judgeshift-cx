"""Reproducible experiment orchestration with resumable decision artifacts."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from judgeshift.data import dataset_fingerprint, load_cases, write_jsonl
from judgeshift.judges import DEFAULT_MODEL, LengthJudge, LocalTransformersJudge, repair_decision
from judgeshift.metrics import build_results
from judgeshift.models import EvalCase, JudgeDecision, Presentation
from judgeshift.prompts import prompt_fingerprint


def _load_decisions(path: Path) -> list[JudgeDecision]:
    if not path.exists():
        return []
    decisions: list[JudgeDecision] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if line.strip():
                try:
                    decisions.append(JudgeDecision.model_validate_json(line))
                except Exception as error:
                    raise ValueError(
                        f"Invalid decision at {path}:{line_number}: {error}"
                    ) from error
    return decisions


def _git_revision() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _environment_metadata() -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    try:
        import torch

        metadata["torch"] = torch.__version__
        metadata["cuda_available"] = torch.cuda.is_available()
        metadata["cuda"] = torch.version.cuda
        metadata["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except ImportError:
        metadata["torch"] = None
        metadata["cuda_available"] = False
    return metadata


def _deduplicate(decisions: list[JudgeDecision]) -> list[JudgeDecision]:
    indexed = {
        (decision.strategy, decision.case_id, decision.presentation): decision
        for decision in decisions
    }
    return [indexed[key] for key in sorted(indexed)]


def _write_results(
    cases: list[EvalCase],
    decisions: list[JudgeDecision],
    dataset_path: Path,
    artifacts_dir: Path,
    dashboard_results: Path,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    decisions = _deduplicate(decisions)
    write_jsonl(artifacts_dir / "decisions.jsonl", decisions)
    result = build_results(cases, decisions, metadata)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    results_path = artifacts_dir / "results.json"
    results_path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    dashboard_results.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(results_path, dashboard_results)
    return result


def run_experiment(
    *,
    dataset_path: Path,
    artifacts_dir: Path,
    dashboard_results: Path,
    model_name: str = DEFAULT_MODEL,
    include_local: bool = True,
    fresh: bool = False,
    batch_size: int = 2,
) -> dict[str, Any]:
    """Run baselines and local judges, checkpointing after every small batch."""

    cases = load_cases(dataset_path)
    decisions_path = artifacts_dir / "decisions.jsonl"
    decisions = [] if fresh else _load_decisions(decisions_path)
    if fresh and artifacts_dir.exists():
        for generated in ("decisions.jsonl", "results.json", "run_metadata.json"):
            (artifacts_dir / generated).unlink(missing_ok=True)

    existing = {
        (decision.strategy, decision.case_id, decision.presentation) for decision in decisions
    }
    length_judge = LengthJudge()
    for case in cases:
        length_presentations: tuple[Presentation, ...] = ("original", "swapped")
        for presentation in length_presentations:
            key = ("length", case.id, presentation)
            if key not in existing:
                decisions.append(length_judge.judge(case, presentation))
                existing.add(key)
    write_jsonl(decisions_path, _deduplicate(decisions))

    resolved_revision: str | None = None
    if include_local:
        judge = LocalTransformersJudge(model_name, batch_size=batch_size)
        for strategy in ("holistic", "rubric"):
            local_presentations: tuple[Presentation, ...] = ("original", "swapped")
            for presentation in local_presentations:
                pending = [
                    case for case in cases if (strategy, case.id, presentation) not in existing
                ]
                for start in range(0, len(pending), max(batch_size * 2, 1)):
                    chunk = pending[start : start + max(batch_size * 2, 1)]
                    new_decisions = judge.judge_many(chunk, strategy, presentations=(presentation,))
                    decisions.extend(new_decisions)
                    existing.update(
                        (item.strategy, item.case_id, item.presentation) for item in new_decisions
                    )
                    write_jsonl(decisions_path, _deduplicate(decisions))
                    print(
                        f"{strategy}/{presentation}: "
                        f"{min(start + len(chunk), len(pending))}/{len(pending)} new cases",
                        flush=True,
                    )
        resolved_revision = judge.resolved_revision
        judge.close()

    metadata = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": dataset_path.as_posix(),
        "dataset_sha256": dataset_fingerprint(dataset_path),
        "git_revision": _git_revision(),
        "model": model_name if include_local else None,
        "model_revision": resolved_revision,
        "generation": {
            "temperature": 0,
            "batch_size": batch_size,
            "local_only": True,
        },
        "prompt_versions": {
            strategy: prompt_fingerprint(strategy) for strategy in ("holistic", "rubric")
        },
        "environment": _environment_metadata(),
    }
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    (artifacts_dir / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return _write_results(
        cases,
        decisions,
        dataset_path,
        artifacts_dir,
        dashboard_results,
        metadata,
    )


def rebuild_report(
    *,
    dataset_path: Path,
    artifacts_dir: Path,
    dashboard_results: Path,
) -> dict[str, Any]:
    """Recompute metrics from cached raw decisions without rerunning a model."""

    cases = load_cases(dataset_path)
    decisions = _load_decisions(artifacts_dir / "decisions.jsonl")
    metadata_path = artifacts_dir / "run_metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return _write_results(
        cases,
        decisions,
        dataset_path,
        artifacts_dir,
        dashboard_results,
        metadata,
    )


def repair_cached_decisions(
    *,
    dataset_path: Path,
    artifacts_dir: Path,
    dashboard_results: Path,
) -> tuple[dict[str, Any], int, int]:
    """Reparse invalid raw outputs and rebuild reports without new inference."""

    decisions_path = artifacts_dir / "decisions.jsonl"
    decisions = _load_decisions(decisions_path)
    invalid_before = sum(not decision.valid for decision in decisions)
    repaired = [repair_decision(decision) for decision in decisions]
    invalid_after = sum(not decision.valid for decision in repaired)
    write_jsonl(decisions_path, repaired)
    result = rebuild_report(
        dataset_path=dataset_path,
        artifacts_dir=artifacts_dir,
        dashboard_results=dashboard_results,
    )
    return result, invalid_before - invalid_after, invalid_after

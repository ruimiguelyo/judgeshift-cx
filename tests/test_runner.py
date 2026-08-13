import json
from pathlib import Path

from judgeshift.data import DEFAULT_DATASET
from judgeshift.runner import run_experiment


def test_baseline_run_writes_rebuildable_artifacts(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    dashboard = tmp_path / "public" / "results.json"

    result = run_experiment(
        dataset_path=DEFAULT_DATASET,
        artifacts_dir=artifacts,
        dashboard_results=dashboard,
        include_local=False,
        fresh=True,
    )

    assert (artifacts / "decisions.jsonl").exists()
    assert (artifacts / "run_metadata.json").exists()
    assert dashboard.exists()
    assert result["dataset"]["cases"] == 36
    assert json.loads(dashboard.read_text(encoding="utf-8"))["schema_version"] == "1.0"

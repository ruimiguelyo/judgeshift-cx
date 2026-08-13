from pathlib import Path

from typer.testing import CliRunner

from judgeshift.cli import app
from judgeshift.data import DEFAULT_DATASET

runner = CliRunner()


def test_cli_validate_reports_dataset_contract() -> None:
    result = runner.invoke(app, ["validate", "--dataset", str(DEFAULT_DATASET)])

    assert result.exit_code == 0
    assert "Valid: 36 cases / 18 pairs" in result.stdout
    assert "pt-PT" in result.stdout
    assert "SHA-256" in result.stdout


def test_cli_baseline_run_and_report_are_reproducible(tmp_path: Path) -> None:
    artifacts = tmp_path / "artifacts"
    dashboard = tmp_path / "public" / "results.json"
    shared = [
        "--dataset",
        str(DEFAULT_DATASET),
        "--output",
        str(artifacts),
        "--dashboard-results",
        str(dashboard),
    ]

    run_result = runner.invoke(app, ["run", *shared, "--baseline-only", "--fresh"])
    report_result = runner.invoke(app, ["report", *shared])

    assert run_result.exit_code == 0
    assert "Length baseline" in run_result.stdout
    assert report_result.exit_code == 0
    assert "Rebuilt 1 strategy summaries" in report_result.stdout
    assert dashboard.exists()

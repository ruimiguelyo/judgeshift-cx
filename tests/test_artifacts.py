import json
from collections import Counter
from pathlib import Path

from judgeshift.models import JudgeDecision

ROOT = Path(__file__).parents[1]


def _load_json(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _load_decisions(path: str) -> list[JudgeDecision]:
    return [
        JudgeDecision.model_validate_json(line)
        for line in (ROOT / path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_committed_experiments_have_complete_raw_decision_matrices() -> None:
    for path in (
        "artifacts/decisions.jsonl",
        "artifacts/verbosity_stress/decisions.jsonl",
    ):
        decisions = _load_decisions(path)

        assert len(decisions) == 216
        assert Counter(decision.strategy for decision in decisions) == {
            "length": 72,
            "holistic": 72,
            "rubric": 72,
        }
        assert Counter(decision.presentation for decision in decisions) == {
            "original": 108,
            "swapped": 108,
        }
        assert all(decision.valid for decision in decisions)
        assert (
            len(
                {
                    (decision.strategy, decision.case_id, decision.presentation)
                    for decision in decisions
                }
            )
            == 216
        )


def test_dashboard_artifacts_are_byte_identical_to_generated_reports() -> None:
    assert (ROOT / "artifacts/results.json").read_bytes() == (
        ROOT / "web/public/results.json"
    ).read_bytes()
    assert (ROOT / "artifacts/verbosity_stress/results.json").read_bytes() == (
        ROOT / "web/public/stress_results.json"
    ).read_bytes()


def test_frozen_headline_metrics_match_raw_generated_reports() -> None:
    base = _load_json("artifacts/results.json")
    stress = _load_json("artifacts/verbosity_stress/results.json")
    base_metrics = {item["strategy"]: item for item in base["strategies"]}
    stress_metrics = {item["strategy"]: item for item in stress["strategies"]}

    assert base_metrics["length"]["agreement"] == 1.0
    assert base_metrics["holistic"]["agreement"] == 0.8889
    assert base_metrics["rubric"]["agreement"] == 0.9444
    assert base_metrics["rubric_selective"]["coverage"] == 0.8611
    assert base_metrics["rubric_selective"]["agreement"] == 1.0

    assert stress_metrics["length"]["agreement"] == 0.0
    assert stress_metrics["holistic"]["agreement"] == 0.9444
    assert stress_metrics["rubric"]["agreement"] == 0.9722
    assert stress_metrics["rubric_selective"]["coverage"] == 0.9167
    assert stress_metrics["rubric_selective"]["agreement"] == 1.0

    assert base["metadata"]["model_revision"] == ("cdbee75f17c01a7cc42f958dc650907174af0554")
    assert base["metadata"]["dataset_sha256"] == (
        "2ec0fe5e9803872542fe6c81a4c24753d9711ad763ce820f22af0a7c34945aa2"
    )

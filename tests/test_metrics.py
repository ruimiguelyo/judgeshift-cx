import pytest

from judgeshift.data import load_cases
from judgeshift.metrics import build_results
from judgeshift.models import JudgeDecision


def _decision(
    case_id: str,
    presentation: str,
    displayed: str,
    normalized: str,
) -> JudgeDecision:
    return JudgeDecision(
        case_id=case_id,
        strategy="rubric",
        presentation=presentation,
        displayed_choice=displayed,
        normalized_choice=normalized,
        confidence=0.8,
        rationale="Synthetic test decision.",
        valid=True,
        raw_output="{}",
        duration_ms=1,
        model="test",
    )


def test_selective_strategy_abstains_on_order_flip() -> None:
    cases = [case for case in load_cases() if case.group_id == "c01-duplicate-charge"]
    english, portuguese = sorted(cases, key=lambda case: case.language)
    decisions = [
        _decision(english.id, "original", "B", "B"),
        _decision(english.id, "swapped", "A", "B"),
        _decision(portuguese.id, "original", "B", "B"),
        _decision(portuguese.id, "swapped", "B", "A"),
    ]

    result = build_results(cases, decisions, {"test": True})
    selective = next(
        strategy for strategy in result["strategies"] if strategy["strategy"] == "rubric_selective"
    )

    assert selective["coverage"] == 0.5
    assert selective["agreement"] == 1.0
    pt_case = next(case for case in result["cases"] if case["id"] == portuguese.id)
    assert pt_case["predictions"]["rubric_selective"]["abstained"] is True


def test_wilson_interval_and_language_consistency_are_reported() -> None:
    cases = [case for case in load_cases() if case.group_id == "c01-duplicate-charge"]
    decisions = []
    for case in cases:
        decisions.extend(
            [
                _decision(case.id, "original", "B", "B"),
                _decision(case.id, "swapped", "A", "B"),
            ]
        )

    result = build_results(cases, decisions, {})
    rubric = next(strategy for strategy in result["strategies"] if strategy["strategy"] == "rubric")
    parity = next(row for row in result["language_consistency"] if row["strategy"] == "rubric")

    assert rubric["agreement_ci95"] is not None
    assert rubric["order_flip_rate"] == 0.0
    assert parity["consistency"] == 1.0


def test_report_rejects_decisions_from_a_different_dataset() -> None:
    cases = [case for case in load_cases() if case.group_id == "c01-duplicate-charge"]
    alien = _decision("not-in-this-dataset", "original", "A", "A")

    with pytest.raises(ValueError, match="do not match this dataset"):
        build_results(cases, [alien], {})

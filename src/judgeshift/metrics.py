"""Agreement, robustness, and subgroup metrics for pairwise judges."""

from __future__ import annotations

import math
from collections import defaultdict
from statistics import NormalDist, fmean
from typing import Any

from sklearn.metrics import cohen_kappa_score

from judgeshift.models import Choice, EvalCase, JudgeDecision


def _rounded(value: float | None, digits: int = 4) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(value, digits)


def _wilson(successes: int, total: int, confidence: float = 0.95) -> list[float] | None:
    if total == 0:
        return None
    z = NormalDist().inv_cdf(1 - (1 - confidence) / 2)
    proportion = successes / total
    denominator = 1 + (z**2 / total)
    centre = proportion + z**2 / (2 * total)
    margin = z * math.sqrt((proportion * (1 - proportion) + z**2 / (4 * total)) / total)
    return [round((centre - margin) / denominator, 4), round((centre + margin) / denominator, 4)]


def _safe_kappa(expected: list[Choice], predicted: list[Choice]) -> float | None:
    if len(expected) < 2:
        return None
    if len(set(expected)) == 1 and len(set(predicted)) == 1:
        return 1.0 if expected == predicted else 0.0
    score = float(cohen_kappa_score(expected, predicted, labels=["A", "B"]))
    return _rounded(score)


def _strategy_predictions(
    cases: list[EvalCase], decisions: list[JudgeDecision]
) -> tuple[dict[str, dict[str, Choice | None]], dict[tuple[str, str], JudgeDecision]]:
    indexed = {
        (decision.strategy, decision.case_id, decision.presentation): decision
        for decision in decisions
    }
    direct_strategies = sorted({decision.strategy for decision in decisions})
    predictions: dict[str, dict[str, Choice | None]] = {}
    original_decisions: dict[tuple[str, str], JudgeDecision] = {}

    for strategy in direct_strategies:
        strategy_predictions: dict[str, Choice | None] = {}
        for case in cases:
            decision = indexed.get((strategy, case.id, "original"))
            if decision is not None:
                original_decisions[(strategy, case.id)] = decision
            strategy_predictions[case.id] = (
                decision.normalized_choice if decision is not None and decision.valid else None
            )
        predictions[strategy] = strategy_predictions

    if "rubric" in direct_strategies:
        selective: dict[str, Choice | None] = {}
        for case in cases:
            original = indexed.get(("rubric", case.id, "original"))
            swapped = indexed.get(("rubric", case.id, "swapped"))
            stable = (
                original is not None
                and swapped is not None
                and original.valid
                and swapped.valid
                and original.normalized_choice == swapped.normalized_choice
            )
            selective[case.id] = (
                original.normalized_choice if stable and original is not None else None
            )
        predictions["rubric_selective"] = selective

    return predictions, original_decisions


def _summary(
    strategy: str,
    cases: list[EvalCase],
    predictions: dict[str, Choice | None],
    decisions: list[JudgeDecision],
) -> dict[str, Any]:
    answered = [case for case in cases if predictions.get(case.id) is not None]
    successes = sum(predictions[case.id] == case.preferred for case in answered)
    expected = [case.preferred for case in answered]
    predicted = [predictions[case.id] for case in answered]
    typed_predicted: list[Choice] = [item for item in predicted if item is not None]

    strategy_decisions = [decision for decision in decisions if decision.strategy == strategy]
    by_case: dict[str, dict[str, JudgeDecision]] = defaultdict(dict)
    for decision in strategy_decisions:
        by_case[decision.case_id][decision.presentation] = decision
    comparable = [
        pair
        for pair in by_case.values()
        if pair.get("original") is not None
        and pair.get("swapped") is not None
        and pair["original"].valid
        and pair["swapped"].valid
    ]
    stable = sum(
        pair["original"].normalized_choice == pair["swapped"].normalized_choice
        for pair in comparable
    )
    confidences = [
        decision.confidence
        for decision in strategy_decisions
        if decision.presentation == "original"
        and decision.valid
        and decision.confidence is not None
    ]
    agreement = successes / len(answered) if answered else None
    return {
        "strategy": strategy,
        "label": {
            "length": "Length baseline",
            "holistic": "Holistic judge",
            "rubric": "Rubric judge",
            "rubric_selective": "Selective rubric",
        }.get(strategy, strategy),
        "n_total": len(cases),
        "n_answered": len(answered),
        "coverage": _rounded(len(answered) / len(cases)),
        "agreement": _rounded(agreement),
        "agreement_ci95": _wilson(successes, len(answered)),
        "end_to_end_accuracy": _rounded(successes / len(cases)),
        "cohen_kappa": _safe_kappa(expected, typed_predicted),
        "order_pairs": len(comparable) if strategy != "rubric_selective" else None,
        "order_agreement": _rounded(stable / len(comparable)) if comparable else None,
        "order_flip_rate": _rounded(1 - stable / len(comparable)) if comparable else None,
        "mean_confidence": _rounded(fmean(confidences)) if confidences else None,
        "parser_repairs": sum(decision.parser_repaired for decision in strategy_decisions),
        "model_outputs": len(strategy_decisions),
    }


def _breakdowns(
    cases: list[EvalCase], predictions: dict[str, dict[str, Choice | None]]
) -> list[dict[str, Any]]:
    fields = ("language", "source_kind", "primary_dimension", "risk")
    rows: list[dict[str, Any]] = []
    for strategy, strategy_predictions in predictions.items():
        for field in fields:
            groups: dict[str, list[EvalCase]] = defaultdict(list)
            for case in cases:
                groups[str(getattr(case, field))].append(case)
            for value, subset in sorted(groups.items()):
                answered = [
                    case for case in subset if strategy_predictions.get(case.id) is not None
                ]
                successes = sum(
                    strategy_predictions[case.id] == case.preferred for case in answered
                )
                rows.append(
                    {
                        "strategy": strategy,
                        "dimension": field,
                        "slice": value,
                        "n": len(subset),
                        "answered": len(answered),
                        "coverage": _rounded(len(answered) / len(subset)),
                        "agreement": _rounded(successes / len(answered)) if answered else None,
                        "agreement_ci95": _wilson(successes, len(answered)),
                    }
                )
    return rows


def _language_consistency(
    cases: list[EvalCase], predictions: dict[str, dict[str, Choice | None]]
) -> list[dict[str, Any]]:
    groups: dict[str, list[EvalCase]] = defaultdict(list)
    for case in cases:
        groups[case.group_id].append(case)
    rows: list[dict[str, Any]] = []
    for strategy, strategy_predictions in predictions.items():
        comparable = []
        for group in groups.values():
            choices = [strategy_predictions.get(case.id) for case in group]
            if all(choice is not None for choice in choices):
                comparable.append(choices)
        consistent = sum(pair[0] == pair[1] for pair in comparable)
        rows.append(
            {
                "strategy": strategy,
                "n_groups": len(groups),
                "comparable_groups": len(comparable),
                "consistency": _rounded(consistent / len(comparable)) if comparable else None,
            }
        )
    return rows


def build_results(
    cases: list[EvalCase],
    decisions: list[JudgeDecision],
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Build the stable JSON contract consumed by the dashboard and report."""

    case_ids = {case.id for case in cases}
    unknown_decision_ids = sorted({decision.case_id for decision in decisions} - case_ids)
    if unknown_decision_ids:
        preview = ", ".join(unknown_decision_ids[:3])
        raise ValueError(
            f"Decision artifacts do not match this dataset; unknown case ids: {preview}"
        )

    predictions, original_decisions = _strategy_predictions(cases, decisions)
    indexed_decisions = {
        (decision.strategy, decision.case_id, decision.presentation): decision
        for decision in decisions
    }
    summaries = [
        _summary(strategy, cases, strategy_predictions, decisions)
        for strategy, strategy_predictions in predictions.items()
    ]

    case_rows: list[dict[str, Any]] = []
    for case in cases:
        strategy_rows: dict[str, Any] = {}
        for strategy, strategy_predictions in predictions.items():
            choice = strategy_predictions.get(case.id)
            source_strategy = "rubric" if strategy == "rubric_selective" else strategy
            decision = original_decisions.get((source_strategy, case.id))
            swapped = indexed_decisions.get((source_strategy, case.id, "swapped"))
            order_stable = (
                decision.normalized_choice == swapped.normalized_choice
                if decision is not None and swapped is not None and decision.valid and swapped.valid
                else None
            )
            strategy_rows[strategy] = {
                "choice": choice,
                "correct": choice == case.preferred if choice is not None else None,
                "abstained": choice is None,
                "confidence": decision.confidence if decision is not None else None,
                "swapped_choice": swapped.normalized_choice if swapped is not None else None,
                "order_stable": order_stable,
                "rationale": (
                    "Abstained because the rubric judge changed its answer "
                    "after response order was reversed."
                    if strategy == "rubric_selective" and choice is None
                    else (decision.rationale if decision is not None else "No decision available.")
                ),
            }
        case_rows.append(
            {
                **case.model_dump(mode="json"),
                "predictions": strategy_rows,
            }
        )

    return {
        "schema_version": "1.0",
        "metadata": metadata,
        "dataset": {
            "cases": len(cases),
            "paired_scenarios": len({case.group_id for case in cases}),
            "languages": sorted({case.language for case in cases}),
            "source_counts": {
                kind: sum(case.source_kind == kind for case in cases)
                for kind in sorted({case.source_kind for case in cases})
            },
        },
        "strategies": summaries,
        "language_consistency": _language_consistency(cases, predictions),
        "breakdowns": _breakdowns(cases, predictions),
        "cases": case_rows,
    }

"""Score committed JudgeShift decisions with Braintrust's code-first Eval API.

Run locally without uploading logs:
    braintrust eval evals/eval_judgeshift.py --no-send-logs

With BRAINTRUST_API_KEY set, omit --no-send-logs to publish the experiment privately.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from braintrust import Eval, Score

RESULTS = json.loads(Path("artifacts/results.json").read_text(encoding="utf-8"))
STRATEGIES = [item["strategy"] for item in RESULTS["strategies"]]
OFFLINE = not bool(os.environ.get("BRAINTRUST_API_KEY"))


def reference_agreement(input: dict[str, Any], output: str | None, expected: str) -> Score:
    del input
    return Score(
        name="Reference agreement",
        score=float(output == expected) if output is not None else 0.0,
        metadata={"abstained": output is None},
    )


def coverage(input: dict[str, Any], output: str | None, expected: str) -> Score:
    del input, expected
    return Score(name="Coverage", score=float(output is not None))


def make_cached_task(
    predictions: dict[str, str | None],
) -> Callable[[dict[str, Any]], str | None]:
    """Capture predictions without exposing a second argument that Braintrust treats as hooks."""

    def cached_task(input: dict[str, Any]) -> str | None:
        return predictions[input["case_id"]]

    return cached_task


for strategy in STRATEGIES:
    cases = [
        {
            "input": {
                "case_id": case["id"],
                "language": case["language"],
                "source_kind": case["source_kind"],
            },
            "expected": case["preferred"],
            "metadata": {
                "strategy": strategy,
                "group_id": case["group_id"],
                "risk": case["risk"],
                "primary_dimension": case["primary_dimension"],
            },
        }
        for case in RESULTS["cases"]
    ]
    predictions = {case["id"]: case["predictions"][strategy]["choice"] for case in RESULTS["cases"]}

    Eval(
        "JudgeShift CX",
        data=cases,
        task=make_cached_task(predictions),
        scores=[reference_agreement, coverage],
        experiment_name=f"cached-{strategy}",
        metadata={"source": "committed local experiment", "strategy": strategy},
        no_send_logs=OFFLINE,
    )

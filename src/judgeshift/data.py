"""Golden-dataset loading and integrity checks."""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from judgeshift.models import EvalCase

DEFAULT_DATASET = Path("data/golden_dataset.jsonl")


def load_cases(path: Path = DEFAULT_DATASET) -> list[EvalCase]:
    """Load and validate the JSONL dataset, failing loudly on integrity errors."""

    cases: list[EvalCase] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                cases.append(EvalCase.model_validate_json(line))
            except Exception as error:
                raise ValueError(
                    f"Invalid dataset record at {path}:{line_number}: {error}"
                ) from error

    if not cases:
        raise ValueError(f"Dataset is empty: {path}")

    ids = [case.id for case in cases]
    duplicate_ids = [item for item, count in Counter(ids).items() if count > 1]
    if duplicate_ids:
        raise ValueError(f"Duplicate case ids: {duplicate_ids}")

    by_group: dict[str, list[EvalCase]] = defaultdict(list)
    for case in cases:
        by_group[case.group_id].append(case)

    for group_id, group in by_group.items():
        languages = {case.language for case in group}
        if languages != {"en", "pt-PT"} or len(group) != 2:
            raise ValueError(f"Group {group_id!r} must contain exactly en and pt-PT")
        if len({case.preferred for case in group}) != 1:
            raise ValueError(f"Group {group_id!r} changed its preferred response after translation")

    return cases


def dataset_fingerprint(path: Path = DEFAULT_DATASET) -> str:
    """Return a stable SHA-256 checksum for traceable experiment metadata."""

    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path: Path, records: Sequence[object]) -> None:
    """Write generated records atomically as newline-delimited JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            payload = record.model_dump(mode="json") if isinstance(record, BaseModel) else record
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    temporary.replace(path)

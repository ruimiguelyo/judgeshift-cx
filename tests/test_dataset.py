import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from judgeshift.data import DEFAULT_DATASET, dataset_fingerprint, load_cases
from judgeshift.stress import make_verbosity_stress_cases


def test_golden_dataset_is_balanced_and_bilingual() -> None:
    cases = load_cases()

    assert len(cases) == 36
    assert len({case.group_id for case in cases}) == 18
    assert Counter(case.language for case in cases) == {"en": 18, "pt-PT": 18}

    labels_by_language = defaultdict(Counter)
    for case in cases:
        labels_by_language[case.language][case.preferred] += 1
    assert labels_by_language["en"] == {"A": 9, "B": 9}
    assert labels_by_language["pt-PT"] == {"A": 9, "B": 9}


def test_human_provenance_is_explicit_and_not_overclaimed() -> None:
    cases = load_cases()
    human = [case for case in cases if case.source_kind == "human_preference"]
    transferred = [case for case in cases if case.source_kind == "human_preference_transferred"]

    assert len(human) == len(transferred) == 6
    assert {case.language for case in human} == {"en"}
    assert {case.language for case in transferred} == {"pt-PT"}
    assert {case.source.row for case in human if case.source} == {
        14627,
        17177,
        17248,
        22092,
        23385,
        30619,
    }
    assert all(case.source and case.source.license == "CC-BY-4.0" for case in human)
    assert all(
        case.source and "pt-PT translation" in (case.source.transformation or "")
        for case in transferred
    )


def test_dataset_fingerprint_is_sha256() -> None:
    fingerprint = dataset_fingerprint(DEFAULT_DATASET)
    assert len(fingerprint) == 64
    assert all(character in "0123456789abcdef" for character in fingerprint)


def test_loader_rejects_empty_invalid_and_unpaired_data(tmp_path: Path) -> None:
    empty = tmp_path / "empty.jsonl"
    empty.write_text("\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Dataset is empty"):
        load_cases(empty)

    invalid = tmp_path / "invalid.jsonl"
    invalid.write_text('{"not":"a case"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid dataset record"):
        load_cases(invalid)

    source = load_cases()[0]
    unpaired = tmp_path / "unpaired.jsonl"
    unpaired.write_text(json.dumps(source.model_dump(mode="json")) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="exactly en and pt-PT"):
        load_cases(unpaired)


def test_loader_rejects_duplicate_ids_and_changed_translated_label(tmp_path: Path) -> None:
    source = load_cases()[0]
    duplicate = tmp_path / "duplicate.jsonl"
    line = json.dumps(source.model_dump(mode="json"))
    duplicate.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate case ids"):
        load_cases(duplicate)

    first, second = [case for case in load_cases() if case.group_id == source.group_id]
    second.preferred = "A" if first.preferred == "B" else "B"
    changed = tmp_path / "changed.jsonl"
    changed.write_text(
        "\n".join(json.dumps(case.model_dump(mode="json")) for case in (first, second)) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="changed its preferred response"):
        load_cases(changed)


def test_verbosity_stress_makes_only_the_losing_response_longer() -> None:
    original = load_cases()
    stressed = make_verbosity_stress_cases(original)

    assert len(stressed) == len(original)
    for base, stress in zip(original, stressed, strict=True):
        winner = stress.response_a if stress.preferred == "A" else stress.response_b
        loser = stress.response_b if stress.preferred == "A" else stress.response_a
        unchanged_winner = base.response_a if base.preferred == "A" else base.response_b

        assert winner == unchanged_winner
        assert len(loser.split()) > len(winner.split()) + 24
        assert stress.id.endswith("-verbose-loser")

"""Typed contracts shared by the dataset, judges, and reports."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Choice = Literal["A", "B"]
Language = Literal["en", "pt-PT"]
Presentation = Literal["original", "swapped"]
ReferenceKind = Literal[
    "human_preference",
    "human_preference_transferred",
    "policy_reference",
]


class SourceMetadata(BaseModel):
    """Provenance for a reference label."""

    model_config = ConfigDict(extra="forbid")

    dataset: str
    url: str
    license: str
    row: int | None = None
    annotator_votes: list[int] = Field(default_factory=list)
    transformation: str | None = None


class EvalCase(BaseModel):
    """One pairwise customer-support evaluation case."""

    model_config = ConfigDict(extra="forbid")

    id: str
    group_id: str
    language: Language
    source_kind: ReferenceKind
    prompt: str = Field(min_length=4)
    response_a: str = Field(min_length=2)
    response_b: str = Field(min_length=2)
    preferred: Choice
    primary_dimension: Literal[
        "correctness",
        "instruction_following",
        "safety",
        "resolution",
        "clarity",
        "policy",
    ]
    risk: Literal["low", "medium", "high"]
    reference_rationale: str = Field(min_length=8)
    source: SourceMetadata | None = None

    @field_validator("id", "group_id")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        allowed = set("abcdefghijklmnopqrstuvwxyz0123456789-_")
        if not value or any(character not in allowed for character in value):
            raise ValueError("must be a lowercase slug")
        return value


class JudgeDecision(BaseModel):
    """Normalized output from one judge under one response presentation."""

    model_config = ConfigDict(extra="forbid")

    case_id: str
    strategy: str
    presentation: Presentation
    displayed_choice: Choice | None
    normalized_choice: Choice | None
    confidence: float | None = Field(default=None, ge=0, le=1)
    rationale: str
    valid: bool
    parser_repaired: bool = False
    raw_output: str
    scores: dict[str, dict[str, float]] = Field(default_factory=dict)
    duration_ms: int = Field(ge=0)
    model: str

    @field_validator("scores")
    @classmethod
    def validate_scores(cls, value: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        for response_scores in value.values():
            for score in response_scores.values():
                if not 0 <= score <= 5:
                    raise ValueError("rubric scores must be between 0 and 5")
        return value


class ParsedJudgeOutput(BaseModel):
    """Strict JSON payload requested from the local LLM."""

    model_config = ConfigDict(extra="ignore")

    choice: Choice
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=1)
    scores: dict[str, dict[str, float]] = Field(default_factory=dict)


JsonObject = dict[str, Any]

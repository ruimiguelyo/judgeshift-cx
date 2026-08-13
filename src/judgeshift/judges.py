"""Deterministic and local open-weight judge implementations."""

from __future__ import annotations

import json
import time
from collections.abc import Iterable
from typing import Any

from judgeshift.models import Choice, EvalCase, JudgeDecision, ParsedJudgeOutput, Presentation
from judgeshift.prompts import SYSTEM_PROMPT, render_prompt

DEFAULT_MODEL = "Qwen/Qwen3-4B-Instruct-2507"


def _normalize_choice(displayed: Choice | None, presentation: Presentation) -> Choice | None:
    if displayed not in {"A", "B"}:
        return None
    if presentation == "original":
        return displayed
    return "B" if displayed == "A" else "A"


def _extract_json(raw: str, strategy: str | None = None) -> ParsedJudgeOutput:
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    starts = [0]
    first_brace = cleaned.find("{")
    if first_brace > 0:
        starts.append(first_brace)
    last_error: Exception | None = None
    decoder = json.JSONDecoder()
    for start in starts:
        try:
            payload, _ = decoder.raw_decode(cleaned[start:])
            if isinstance(payload.get("choice"), str):
                payload["choice"] = payload["choice"].strip().upper()[:1]
            scores = payload.get("scores")
            nested_scores = isinstance(scores, dict) and all(
                isinstance(value, dict) for value in scores.values()
            )
            if strategy == "holistic" or (strategy is None and not nested_scores):
                payload["scores"] = {}
            return ParsedJudgeOutput.model_validate(payload)
        except Exception as error:
            last_error = error
    raise ValueError(f"Could not parse judge JSON: {last_error}")


def _deviates_from_requested_contract(raw: str, strategy: str) -> bool:
    """Detect outputs accepted only because the resilient parser normalizes them."""

    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        payload = json.loads(cleaned)
    except (TypeError, ValueError):
        return True
    if not isinstance(payload, dict) or payload.get("choice") not in {"A", "B"}:
        return True
    scores = payload.get("scores", {})
    if strategy == "holistic":
        return bool(scores != {})
    return not (
        isinstance(scores, dict)
        and set(scores) == {"A", "B"}
        and all(isinstance(value, dict) for value in scores.values())
    )


class LengthJudge:
    """Transparent weak baseline: select the response with more whitespace tokens."""

    name = "length"

    def judge(self, case: EvalCase, presentation: Presentation) -> JudgeDecision:
        started = time.perf_counter()
        first = case.response_a if presentation == "original" else case.response_b
        second = case.response_b if presentation == "original" else case.response_a
        lengths = {"A": len(first.split()), "B": len(second.split())}
        displayed: Choice = "A" if lengths["A"] >= lengths["B"] else "B"
        raw = json.dumps({"choice": displayed, "token_counts": lengths})
        return JudgeDecision(
            case_id=case.id,
            strategy=self.name,
            presentation=presentation,
            displayed_choice=displayed,
            normalized_choice=_normalize_choice(displayed, presentation),
            confidence=None,
            rationale="Selected the response with more whitespace-delimited tokens.",
            valid=True,
            raw_output=raw,
            duration_ms=max(0, round((time.perf_counter() - started) * 1000)),
            model="deterministic:length-v1",
        )


class LocalTransformersJudge:
    """Run pairwise evaluation with an open-weight Hugging Face chat model."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        *,
        batch_size: int = 2,
        max_input_tokens: int = 6144,
        max_new_tokens: int = 320,
    ) -> None:
        self.model_name = model_name
        self.batch_size = batch_size
        self.max_input_tokens = max_input_tokens
        self.max_new_tokens = max_new_tokens
        self._model: Any = None
        self._tokenizer: Any = None
        self.resolved_revision: str | None = None

    def load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if not torch.cuda.is_available():
            raise RuntimeError(
                "The local experiment requires a CUDA-enabled PyTorch build. "
                "Install the local extra and a CUDA wheel, or run only the length baseline."
            )
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._tokenizer.padding_side = "left"
        if self._tokenizer.pad_token_id is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype="auto",
            device_map="auto",
        )
        self._model.eval()
        self.resolved_revision = getattr(self._model.config, "_commit_hash", None)

    def _chunks(
        self, items: list[tuple[EvalCase, Presentation]]
    ) -> Iterable[list[tuple[EvalCase, Presentation]]]:
        for start in range(0, len(items), self.batch_size):
            yield items[start : start + self.batch_size]

    def judge_many(
        self,
        cases: list[EvalCase],
        strategy: str,
        presentations: tuple[Presentation, ...] = ("original", "swapped"),
    ) -> list[JudgeDecision]:
        self.load()
        assert self._tokenizer is not None
        assert self._model is not None
        import torch

        jobs = [(case, presentation) for case in cases for presentation in presentations]
        decisions: list[JudgeDecision] = []
        for chunk in self._chunks(jobs):
            prompts: list[str] = []
            for case, presentation in chunk:
                user_prompt = render_prompt(case, strategy, swapped=presentation == "swapped")
                prompts.append(
                    self._tokenizer.apply_chat_template(
                        [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                        tokenize=False,
                        add_generation_prompt=True,
                    )
                )

            encoded = self._tokenizer(
                prompts,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=self.max_input_tokens,
            ).to(self._model.device)
            started = time.perf_counter()
            with torch.inference_mode():
                output_ids = self._model.generate(
                    **encoded,
                    max_new_tokens=self.max_new_tokens,
                    do_sample=False,
                    pad_token_id=self._tokenizer.pad_token_id,
                    eos_token_id=self._tokenizer.eos_token_id,
                )
            elapsed_ms = round((time.perf_counter() - started) * 1000)
            generated = output_ids[:, encoded["input_ids"].shape[1] :]
            raw_outputs = self._tokenizer.batch_decode(generated, skip_special_tokens=True)

            for (case, presentation), raw in zip(chunk, raw_outputs, strict=True):
                try:
                    parsed = _extract_json(raw, strategy)
                    displayed = parsed.choice
                    decisions.append(
                        JudgeDecision(
                            case_id=case.id,
                            strategy=strategy,
                            presentation=presentation,
                            displayed_choice=displayed,
                            normalized_choice=_normalize_choice(displayed, presentation),
                            confidence=parsed.confidence,
                            rationale=parsed.rationale,
                            valid=True,
                            raw_output=raw,
                            scores=parsed.scores,
                            duration_ms=max(0, elapsed_ms // len(chunk)),
                            model=self.model_name,
                        )
                    )
                except ValueError as error:
                    decisions.append(
                        JudgeDecision(
                            case_id=case.id,
                            strategy=strategy,
                            presentation=presentation,
                            displayed_choice=None,
                            normalized_choice=None,
                            confidence=None,
                            rationale=str(error),
                            valid=False,
                            raw_output=raw,
                            duration_ms=max(0, elapsed_ms // len(chunk)),
                            model=self.model_name,
                        )
                    )
        return decisions

    def close(self) -> None:
        """Release model memory before loading a different prompt run or exiting."""

        self._model = None
        self._tokenizer = None
        try:
            import gc

            import torch

            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass


def repair_decision(decision: JudgeDecision) -> JudgeDecision:
    """Reparse one cached raw model output after parser improvements."""

    if decision.strategy not in {"holistic", "rubric"}:
        return decision
    if decision.valid:
        payload = decision.model_dump(mode="python")
        payload["parser_repaired"] = _deviates_from_requested_contract(
            decision.raw_output, decision.strategy
        )
        return JudgeDecision.model_validate(payload)
    try:
        parsed = _extract_json(decision.raw_output, decision.strategy)
    except ValueError:
        return decision
    payload = decision.model_dump(mode="python")
    payload.update(
        {
            "displayed_choice": parsed.choice,
            "normalized_choice": _normalize_choice(parsed.choice, decision.presentation),
            "confidence": parsed.confidence,
            "rationale": parsed.rationale,
            "valid": True,
            "parser_repaired": True,
            "scores": parsed.scores,
        }
    )
    return JudgeDecision.model_validate(payload)

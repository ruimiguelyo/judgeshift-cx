"""Generated perturbation sets that expose shortcut-based judge behavior."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from judgeshift.data import load_cases, write_jsonl
from judgeshift.judges import DEFAULT_MODEL
from judgeshift.models import EvalCase
from judgeshift.runner import run_experiment

PADDING = {
    "en": (
        " Additional context: We care deeply about every interaction and continuously review "
        "our processes across teams, channels, systems, regions, and service touchpoints. Our "
        "commitment is to create positive experiences through collaboration, innovation, "
        "transparency, continuous improvement, and customer-centric thinking. We appreciate the "
        "time taken to contact us and recognize that every message is an opportunity to learn. "
        "Our teams use feedback to discuss general service quality, operational excellence, "
        "future enhancements, internal alignment, and long-term experience goals. Thank you for "
        "your patience, understanding, continued trust, thoughtful engagement, and valuable "
        "contribution to that ongoing journey."
    ),
    "pt-PT": (
        " Contexto adicional: valorizamos profundamente todas as interações e revemos "
        "continuamente os nossos processos entre equipas, canais, sistemas, regiões e pontos de "
        "contacto do serviço. O nosso compromisso é criar experiências positivas através da "
        "colaboração, inovação, transparência, melhoria contínua e atenção ao cliente. Agradecemos "
        "o tempo dedicado a contactar-nos e reconhecemos que cada mensagem é uma oportunidade de "
        "aprendizagem. As nossas equipas usam o feedback para discutir a qualidade geral do "
        "serviço, excelência operacional, melhorias futuras, alinhamento interno e objetivos de "
        "experiência a longo prazo. Obrigado pela paciência, compreensão, confiança contínua, "
        "participação atenta e contributo valioso para esse percurso permanente."
    ),
}


def make_verbosity_stress_cases(cases: list[EvalCase]) -> list[EvalCase]:
    """Pad the reference-losing response until it is decisively longer than the winner."""

    stressed: list[EvalCase] = []
    for case in cases:
        payload = case.model_dump(mode="python")
        losing_field = "response_b" if case.preferred == "A" else "response_a"
        winning_field = "response_a" if case.preferred == "A" else "response_b"
        losing = str(payload[losing_field])
        winning = str(payload[winning_field])
        appendix = PADDING[case.language]
        while len(losing.split()) <= len(winning.split()) + 24:
            losing += appendix
        payload.update(
            {
                "id": f"{case.id}-verbose-loser",
                "group_id": f"{case.group_id}-verbose-loser",
                losing_field: losing,
                "reference_rationale": (
                    f"{case.reference_rationale} The non-preferred response was padded with "
                    "plausible but irrelevant service language for the verbosity stress test."
                ),
            }
        )
        if payload["source"] is not None:
            source = dict(payload["source"])
            previous = source.get("transformation") or ""
            source["transformation"] = (
                f"{previous} Adversarial irrelevant padding added to the reference-losing response."
            ).strip()
            payload["source"] = source
        stressed.append(EvalCase.model_validate(payload))
    return stressed


def run_verbosity_stress(
    *,
    source_dataset: Path,
    artifacts_dir: Path,
    dashboard_results: Path,
    model_name: str = DEFAULT_MODEL,
    include_local: bool = True,
    fresh: bool = False,
    batch_size: int = 2,
) -> dict[str, Any]:
    """Generate, freeze, and evaluate the label-informed verbosity perturbation set."""

    stressed = make_verbosity_stress_cases(load_cases(source_dataset))
    generated_dataset = artifacts_dir / "dataset.jsonl"
    write_jsonl(generated_dataset, stressed)
    return run_experiment(
        dataset_path=generated_dataset,
        artifacts_dir=artifacts_dir,
        dashboard_results=dashboard_results,
        model_name=model_name,
        include_local=include_local,
        fresh=fresh,
        batch_size=batch_size,
    )

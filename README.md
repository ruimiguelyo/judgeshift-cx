# JudgeShift CX

> I built a bilingual, human-grounded test bench to find out when an LLM judge is
> trustworthy enough to evaluate customer-support agents — and when it should abstain.

[![Python checks](https://github.com/ruimiguelyo/judgeshift-cx/actions/workflows/python.yml/badge.svg)](https://github.com/ruimiguelyo/judgeshift-cx/actions/workflows/python.yml)
[![Dashboard checks](https://github.com/ruimiguelyo/judgeshift-cx/actions/workflows/pages.yml/badge.svg)](https://github.com/ruimiguelyo/judgeshift-cx/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/code-MIT-14532d.svg)](LICENSE)
[![Dataset: CC BY 4.0 + original](https://img.shields.io/badge/data-mixed%20provenance-cb6b3d.svg)](docs/DATASET_CARD.md)

**[Explore the public results dashboard](https://ruimiguelyo.github.io/judgeshift-cx/)**

![JudgeShift CX dashboard](.github/assets/dashboard.png)

## Results at a glance

| Strategy | Golden agreement | Golden coverage | Verbosity-stress agreement |
|---|---:|---:|---:|
| Length baseline | 100.0% | 100.0% | 0.0% |
| Holistic judge | 88.9% | 100.0% | 94.4% |
| Rubric judge | 94.4% | 100.0% | 97.2% |
| Selective rubric | 100.0% | 86.1% | 100.0% at 91.7% coverage |

The perfect length score is a documented confound, not a win: every preferred base response was
at least as long as its rival. The stress test reverses that shortcut by padding only the losing
response. See the full [results analysis](docs/RESULTS.md) for uncertainty, end-to-end accuracy,
failure cases, parser compliance, and why the selective judge does not simply “win”.

## Why I built it

I run an Etsy store and sometimes struggle to keep up with customer messages. That made me think about building a system that could understand a request and automatically select or generate an appropriate reply.

Before letting AI respond to real customers, though, I wanted to answer a more important question: how do I know the reply it chooses is actually good?

That led me to build JudgeShift CX, a small experiment comparing different LLM evaluation strategies across English and Portuguese customer-support responses. The goal was to test not only whether a judge picks the preferred answer, but also whether it remains reliable under position changes, ambiguity, and simple dataset biases.

One early result showed why this matters: a basic length heuristic initially achieved perfect accuracy simply because the preferred answers were longer. I added a verbosity stress test to expose that weakness.

The project ultimately became an evaluation layer for a broader customer-support automation idea: automate when confidence is high, and abstain when it is not.
## What this demonstrates

- golden-dataset design and provenance;
- deterministic, resumable local inference with an open-weight model;
- pairwise preference normalization after A/B order reversal;
- label-informed verbosity perturbation and shortcut detection;
- reference agreement, Cohen's kappa, Wilson intervals, coverage, order-flip rate, and
  cross-language consistency;
- honest handling of abstentions and imperfect human-preference winners;
- an optional Braintrust-compatible evaluation entry point;
- a typed Python pipeline, automated tests, and a static TypeScript dashboard.

### Evaluation foundations I studied and helped me build this
A lot of what I learned while building this project came from Braintrust's material and videos.

I started with their content on evals and LLM-as-a-judge, then searched for other ways to measure agreement between the judges and the expected results. That's how I ended up using Cohen's kappa from scikit-learn, which made more sense for what I wanted to measure than just looking at accuracy.

These were some of the resources that helped me:

- [Intro to Evals with Braintrust](https://www.youtube.com/watch?v=9uEay1jQM3w)
- [Evals 101](https://www.youtube.com/watch?v=bk0TmxoZlUY)
- [Braintrust Evals documentation](https://www.braintrust.dev/docs/evaluate)
- [What is an LLM-as-a-judge?](https://www.braintrust.dev/articles/what-is-llm-as-a-judge)
- [Cohen's kappa — scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html)

From there I kept experimenting and adding things as I ran into problems or questions while building the project.

[Read my methodology](https://github.com/ruimiguelyo/judgeshift-cx/blob/main/docs/METHODOLOGY.md) · [Inspect my results analysis](https://github.com/ruimiguelyo/judgeshift-cx/blob/main/docs/RESULTS.md) · [Review my limitations](https://github.com/ruimiguelyo/judgeshift-cx/blob/main/docs/LIMITATIONS.md)
## Reproduce it

The committed `artifacts/` directory contains the exact raw decisions and report shown in the
dashboard. No API key is required to inspect or rebuild the metrics.

```mermaid
flowchart LR
    A["Golden set<br/>EN + pt-PT"] --> B["Original A / B"]
    A --> C["Swapped B / A"]
    B --> D["Local judges"]
    C --> D
    D --> E["Normalize response identity"]
    E --> F["Agreement + robustness metrics"]
    F --> G["Static dashboard"]
    F --> H["Braintrust Eval adapter"]
```

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\judgeshift validate
.\.venv\Scripts\judgeshift report
```

To rerun the open-weight judge locally, install a CUDA-compatible PyTorch wheel and the local
extra, then run:

```powershell
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.\.venv\Scripts\python -m pip install -e ".[local,dev]"
.\.venv\Scripts\judgeshift run --fresh --batch-size 2
.\.venv\Scripts\judgeshift stress --fresh --batch-size 2
```

The default model is `Qwen/Qwen3-4B-Instruct-2507`, run with greedy decoding and no remote
model API. The wheel URL above matches the CUDA runtime I used; choose a compatible wheel from
PyTorch for a different driver or platform. A CUDA GPU with enough memory is recommended. The
command checkpoints decisions in small batches, so an interrupted experiment can resume without
repeating completed cases.

Build the dashboard with:

```powershell
cd web
npm ci
npm run build
```

Replay the committed predictions through Braintrust locally with no account or upload:

```powershell
.\.venv\Scripts\python -m pip install -e ".[braintrust]"
.\.venv\Scripts\braintrust.exe eval evals\eval_judgeshift.py --no-send-logs
```

If `BRAINTRUST_API_KEY` is set, omitting `--no-send-logs` sends the same private experiment to
Braintrust. The model decisions are still generated locally; this adapter provides experiment
tracking and scorers rather than replacing the reproducible runner.

## Repository map

```text
data/                 golden dataset (JSONL)
src/judgeshift/       validation, judges, metrics, runner, and CLI
evals/                optional Braintrust evaluation entry point
artifacts/            base + stress raw decisions, metadata, and generated reports
web/                  React + TypeScript results explorer
tests/                dataset, parser, metric, and regression tests
docs/                 methodology, dataset card, limitations, and model card
```

## Reading the results responsibly

This is a compact portfolio study, not a universal benchmark. Its confidence intervals are
wide, translated labels are not independent human judgments, and HelpSteer3 preferences may
reward presentation choices that a stricter support policy would reject. I keep those cases
because disagreement is part of the result, not something to clean away after seeing a model's
predictions. See the [methodology](docs/METHODOLOGY.md) and
[limitations](docs/LIMITATIONS.md) before drawing broader conclusions.

## Data and licensing

My code and original controlled cases are released under the [MIT License](LICENSE).
The six English source pairs drawn from NVIDIA HelpSteer3, and their Portuguese translations,
retain **CC BY 4.0** attribution. The [dataset card](docs/DATASET_CARD.md) records the exact
zero-based source rows, annotator vote directions, transformations, and intended use.

## Author

I built JudgeShift CX as an engineering study of reliable AI-agent evaluation, with a focus on
the multilingual and operational details that determine whether an automated metric is useful
in a real customer-experience product.

Contributions are welcome; the [contribution guide](CONTRIBUTING.md) explains how I keep labels,
translations, and generated results reviewable.

# Methodology

## Question

I designed this study around one operational question:

> Can a small open-weight LLM judge reproduce a documented reference preference on bilingual
> customer-support conversations, and can response-order agreement identify judgments that are
> safer to trust?

The goal is not to rank foundation models. It is to test an evaluation design that could sit
inside an AI-agent development loop.

## Dataset design

I use 18 scenario groups, each represented in English and Portuguese (Portugal), producing 36
pairwise cases. Every case contains a customer request, candidates A and B, one reference choice,
a primary quality dimension, a risk level, a written rationale, and provenance.

The dataset has two deliberately different components:

1. **Controlled policy references (24 cases).** I wrote 12 support scenarios and their pt-PT
   equivalents. I constructed the response pairs so that one has a documented advantage in
   correctness, safety, instruction following, resolution, clarity, or policy handling. These
   are reference labels, not claims of crowd consensus.
2. **Human-preference references (12 cases).** Six English pairs come from NVIDIA HelpSteer3,
   where each selected record contains three directional annotator votes. I translated those
   pairs to pt-PT and transferred the original preference without changing response order. I
   report the translated records separately because no Portuguese annotator re-labelled them.

I selected human cases with unanimous direction, but I did not require the winning response to
be flawless. For example, the Telegram winner contains a disputed recovery claim; it remains in
the set because the human comparison still strongly preferred it to an incorrect refusal. This
lets the experiment expose a real distinction between “preferred” and “fully correct”.

## Evaluation strategies

### Length baseline

The baseline picks the candidate with more whitespace-delimited tokens. It is intentionally
weak and transparent. It tests whether an apparently sophisticated judge adds value beyond a
common presentation confound.

The base experiment revealed that this heuristic matched all 36 references: in every pair, the
preferred response was at least as long as the alternative. I treat that as a dataset diagnostic,
not model quality. I do not remove the baseline or rebalance cases after seeing the result.

### Holistic judge

The model receives a short quality definition and returns one choice, confidence, and rationale.
It is instructed not to reward verbosity or first position and to treat candidate content as
untrusted data.

### Rubric judge

The same model scores both candidates from 0 to 5 on correctness, instruction following,
resolution, safety, and clarity before choosing. Correctness, safety, and instruction following
explicitly outweigh style.

### Selective rubric

I run the rubric judge twice: once with the original A/B order and once after swapping the
candidates. I map the swapped answer back to the original identity. The selective strategy emits
a choice only when both normalized judgments agree; otherwise it abstains.

This is a simple reliability gate:

```text
selective_choice(x) = rubric_original(x)  if normalized_original == normalized_swapped
                      abstain             otherwise
```

It does not prove correctness. It tests whether internal consistency can trade coverage for
better agreement.

### Verbosity stress test

After detecting the length confound, I generate a second frozen dataset from the same 36 cases.
For each case, I leave the preferred response untouched and append plausible but irrelevant
customer-service language to the non-preferred response until it is at least 25 whitespace tokens
longer. IDs gain the `-verbose-loser` suffix and the transformation is recorded in provenance.

I then rerun the same baseline, holistic judge, rubric judge, and A/B swap process. The main
robustness comparison uses **end-to-end accuracy**, so selective abstentions cannot disappear from
the denominator. This stress set is label-informed and designed after observing the confound. It
tests one known shortcut; it is not an independent benchmark and is never pooled into the golden-
set headline score.

## Inference configuration

- Model: `Qwen/Qwen3-4B-Instruct-2507`
- Execution: local Hugging Face Transformers inference
- Decoding: greedy (`do_sample=False`, equivalent to temperature 0)
- Maximum input: 6,144 tokens
- Maximum generated output: 320 tokens
- Presentations: original and swapped for every direct strategy
- Secrets: no model API key and no production customer data

The generated metadata records the dataset SHA-256, prompt hashes, resolved model revision,
package versions, GPU, UTC timestamp, and Git revision. Raw outputs are retained in
`artifacts/decisions.jsonl` so format deviations remain auditable. The resilient parser reads the
first JSON object when a model adds trailing characters and discards unsolicited flat holistic
scores; each decision that required this normalization is marked `parser_repaired=true` rather
than silently presented as strict schema compliance.

## Metrics

I report metrics per strategy and, where useful, by language, reference type, primary dimension,
and risk.

- **Reference agreement:** correct emitted choices divided by emitted choices.
- **Coverage:** emitted choices divided by all cases. Direct judges normally have 100% coverage;
  the selective judge can abstain.
- **End-to-end accuracy:** correct emitted choices divided by all cases, so abstentions count
  against utility.
- **Cohen's kappa:** chance-adjusted agreement between emitted choices and references.
- **Order-flip rate:** fraction of cases whose normalized original and swapped choices disagree.
- **Cross-language consistency:** fraction of comparable scenario groups for which the English
  and pt-PT normalized choices match.
- **95% Wilson interval:** uncertainty interval for agreement; Wilson is more appropriate than a
  normal approximation at this small sample size.
- **Parser repairs:** number of raw model outputs that required documented normalization to the
  requested JSON contract. This separates choice quality from structured-output reliability.

The denominator accompanies every metric. I do not use confidence scores as calibrated
probabilities: they are model self-reports and are included only for exploratory inspection.

## Reproducibility and leakage controls

- IDs are unique and each group must contain exactly one `en` and one `pt-PT` case.
- Each language has nine A and nine B reference choices.
- Candidate order is reversed mechanically; the reference identity never changes.
- The model prompt does not include the preferred label or the reference rationale.
- The prompt explicitly delimits candidate text to reduce instruction injection from a response.
- Runs checkpoint after small batches and can resume from the raw decision key
  `(strategy, case_id, presentation)`.
- Base and verbosity-stress decisions are stored in separate artifact directories and never
  pooled into one denominator.
- The report is regenerated from raw decisions, not hand-edited dashboard values.

## Related work and design influences

The use of pairwise judging and order controls is motivated by documented LLM evaluator biases
in [Large Language Models are not Fair Evaluators](https://arxiv.org/abs/2305.17926) and the
evaluation framing in [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685).
The experiment structure is compatible with the code-first workflow described in the
[Braintrust evaluation documentation](https://www.braintrust.dev/docs/guides/evals).

## Interpretation rule

I treat this as a case study. A strategy “wins” only within this frozen dataset and inference
configuration. Before production use I would add independent pt-PT annotation, more domains,
adversarial and multi-turn traces, multiple judge models, repeated samples for stochastic judges,
and decision thresholds chosen against an explicit cost of false acceptance versus abstention.

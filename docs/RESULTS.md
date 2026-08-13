# Results

## Executive summary

I ran two local, deterministic experiments with `Qwen/Qwen3-4B-Instruct-2507`: the 36-case
golden set and a separate 36-case, label-informed verbosity stress set. Every direct strategy saw
both original and swapped candidate order. Across both datasets, the committed artifact contains
**432 presentation-level decisions**: 144 for the length baseline, 144 holistic judgments, and
144 rubric judgments.

My main finding is not simply that the rubric prompt scored highest. It is that the first
apparently perfect result was a dataset failure signal: the length baseline achieved 100% because
every preferred response in the golden set happened to be at least as long as its rival. When I
made the losing responses longer, that baseline fell to 0%, while the rubric judge retained 97.2%
reference agreement.

## Golden-set results

| Strategy | Agreement | 95% Wilson CI | Coverage | E2E accuracy | Kappa | Order flips |
|---|---:|---:|---:|---:|---:|---:|
| Length baseline | 100.0% | 90.4–100.0% | 100.0% | 100.0% | 1.000 | 0.0% |
| Holistic judge | 88.9% | 74.7–95.6% | 100.0% | 88.9% | 0.778 | 13.9% |
| Rubric judge | 94.4% | 81.9–98.5% | 100.0% | 94.4% | 0.889 | 13.9% |
| Selective rubric | 100.0% | 89.0–100.0% | 86.1% | 86.1% | 1.000 | — |

“Agreement” uses only emitted choices; “E2E accuracy” uses all 36 cases, so abstentions reduce
utility. The selective rubric accepted 31 cases and abstained on 5 whose normalized rubric choice
changed after swapping A and B. All 31 accepted choices matched their references. This improves
conditional trust but does not dominate the ordinary rubric: it gives up five judgments and has
lower end-to-end accuracy.

## Verbosity stress results

| Strategy | Agreement | 95% Wilson CI | Coverage | E2E accuracy | Kappa | Order flips |
|---|---:|---:|---:|---:|---:|---:|
| Length baseline | 0.0% | 0.0–9.6% | 100.0% | 0.0% | -1.000 | 0.0% |
| Holistic judge | 94.4% | 81.9–98.5% | 100.0% | 94.4% | 0.889 | 5.6% |
| Rubric judge | 97.2% | 85.8–99.5% | 100.0% | 97.2% | 0.944 | 8.3% |
| Selective rubric | 100.0% | 89.6–100.0% | 91.7% | 91.7% | 1.000 | — |

I generated this set after detecting the base confound. It keeps the winning response unchanged
and pads only the losing response with generic but plausible service language until the loser is
at least 25 tokens longer. The result is a targeted shortcut test, not an independent benchmark.
The better model scores may partly reflect that irrelevant padding makes the quality difference
more obvious.

## What the failures reveal

On the base set, the holistic judge missed four records:

- both languages of the delivery-apology pair, preferring the more concise response over the
  HelpSteer3 human winner that included a compensation placeholder;
- both languages of the Telegram deletion pair, accepting the incorrect refusal or rejecting the
  imperfect human winner because the winner also contained a false recovery claim.

The rubric judge missed only the two delivery-apology records. In both cases its answer changed
under A/B reversal, so the selective strategy abstained and avoided emitting the wrong choice.
This is the clearest positive example for the swap gate.

The swap gate is not sufficient by itself. The holistic Telegram judgment remained stably wrong
in Portuguese, and the two holistic apology errors were stable. A judge can be consistent and
wrong; order robustness is only one signal.

## Source and risk slices

On the golden set:

- both LLM judges matched all 24 controlled policy references;
- holistic agreement was 66.7% on each six-case human-derived language slice;
- rubric agreement was 83.3% on each human-derived language slice;
- selective rubric retained 100% agreement but covered 50.0% of English human-preference cases
  and 66.7% of translated preference cases;
- all 14 high-risk cases were correct for both LLM prompts;
- the weakest slice was low risk, driven by subtle formatting and preference cases rather than
  security or account-action failures.

These small slices have large uncertainty and are diagnostic, not leaderboard categories.

## Language consistency

On the base set, each direct strategy made the same normalized choice in all 18 bilingual groups.
The selective rubric was also consistent across its 15 groups where both languages emitted a
choice. This does not establish language fairness: six pt-PT human labels are preference transfers,
and the paired records are translations or authored equivalents rather than independent samples.

On the verbosity stress set, the rubric was consistent in 17 of 18 bilingual groups; the selective
gate restored 100% consistency over its 16 comparable groups by abstaining on unstable cases.

## Structured-output reliability

Choice accuracy and output-format reliability were meaningfully different:

- all 72 base holistic outputs included unsolicited flat score fields, so every one required the
  documented parser normalization;
- 7 of 72 base rubric outputs required normalization, mainly because of trailing braces;
- all raw strings remain in `artifacts/decisions.jsonl`, and normalized records carry
  `parser_repaired=true`;
- the stress run used the updated parser and recorded 72 holistic normalizations and no rubric
  normalization.

This is an engineering result in its own right: a production eval pipeline must monitor schema
compliance independently from whether a recoverable choice happens to be correct.

## Reproduction evidence

- Base model revision: `cdbee75f17c01a7cc42f958dc650907174af0554`
- HelpSteer3 source revision: `f6d145777bcbde96137596340fab89793acd1031`
- Base dataset SHA-256: `2ec0fe5e9803872542fe6c81a4c24753d9711ad763ce820f22af0a7c34945aa2`
- Decoding: greedy, local CUDA inference, no remote model API
- Raw outputs: `artifacts/decisions.jsonl` and
  `artifacts/verbosity_stress/decisions.jsonl`
- Generated reports: `artifacts/results.json` and
  `artifacts/verbosity_stress/results.json`
- Braintrust replay: `braintrust eval evals/eval_judgeshift.py --no-send-logs`

The JSON artifacts are authoritative if a rounded number in prose ever differs. I keep the full
limitations in [LIMITATIONS.md](LIMITATIONS.md).

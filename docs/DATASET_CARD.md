# Dataset Card: JudgeShift CX Golden Set

## Summary

I created this compact dataset to evaluate pairwise LLM judges on customer-support quality in
English and Portuguese as used in Portugal. It contains 36 records arranged as 18 bilingual
scenario pairs.

| Reference kind | English | pt-PT | Meaning |
|---|---:|---:|---|
| `policy_reference` | 12 | 12 | Controlled cases I wrote and justified |
| `human_preference` | 6 | 0 | Original HelpSteer3 pairs with three directional votes |
| `human_preference_transferred` | 0 | 6 | My pt-PT translations with the English preference transferred |

The labels are balanced inside each language: 9 A and 9 B.

## Schema

Each JSONL record contains:

- `id` and `group_id`: unique case and bilingual-pair identifiers;
- `language`: `en` or `pt-PT`;
- `source_kind`: reference provenance class;
- `prompt`, `response_a`, `response_b`: evaluated content;
- `preferred`: reference response identity, `A` or `B`;
- `primary_dimension`: the main reason the pair is informative;
- `risk`: low, medium, or high potential impact;
- `reference_rationale`: a concise, inspectable justification;
- `source`: upstream dataset, URL, licence, zero-based row, vote directions, and transformation.

## Original controlled cases

The 12 controlled groups cover duplicate billing, secure account recovery, end-of-period
cancellation, late delivery, data deletion, return exceptions, social engineering, service
outages, plan downgrades, wrong-item returns, emotional escalation, and prompt injection.

I wrote both languages to preserve scenario intent and response identity rather than creating a
literal machine-translation benchmark. These are transparent policy references, not human
annotations. The rationale is part of the public record, but it is never shown to the judge.

## HelpSteer3-derived cases

The source records come from
[NVIDIA HelpSteer3](https://huggingface.co/datasets/nvidia/HelpSteer3), preference split, train
configuration. Row numbers below are **zero-based indices in the streamed train JSONL snapshot**
used to construct this release. I resolved the upstream dataset at commit
`f6d145777bcbde96137596340fab89793acd1031` (last modified 2025-11-16) when retrieving the source.

| Group | Source row | Votes | Winner | Main comparison |
|---|---:|---:|:---:|---|
| `h01-late-amazon-refund` | 14627 | -1, -1, -1 | A | paragraph readability in near-duplicates |
| `h02-blocked-order-message` | 17177 | +1, +2, +1 | B | structure and completeness, with invented-policy caveats |
| `h03-unauthorized-miles` | 17248 | +1, +1, +2 | B | security and actionable dispute detail |
| `h04-missing-parcel-call` | 23385 | -3, -2, -3 | A | requested phone format versus email format |
| `h05-delivery-apology` | 22092 | -1, -2, -1 | A | completeness and a concrete remedy placeholder |
| `h06-delete-telegram` | 30619 | +3, +3, +3 | B | useful deletion route versus incorrect refusal |

In HelpSteer3, negative values prefer `response1` (A here) and positive values prefer
`response2` (B here); magnitude represents preference strength. I retain only the direction for
the reference choice and preserve individual vote values for auditing.

## Translation protocol

I translated each selected HelpSteer3 prompt and both responses into natural Portuguese from
Portugal. I preserved candidate order, formatting differences, URLs, placeholders, useful
details, and known weaknesses. I then transferred the English reference preference.

These translated labels answer: “does the original preference survive the translated pair?”
They do **not** establish what independent Portuguese annotators would prefer. Every translated
record is therefore labelled `human_preference_transferred` and reported separately.

## Intended uses

- regression tests for pairwise judge logic;
- demonstrations of golden-dataset curation and provenance;
- study of position sensitivity and bilingual consistency;
- prototyping abstention policies before larger human evaluation.

## Generated verbosity stress set

`artifacts/verbosity_stress/dataset.jsonl` is generated from, but is not part of, the golden set.
The generator leaves the reference-winning response unchanged and pads only the losing response
with irrelevant service language until the loser is more than 24 whitespace tokens longer. Each
record carries a suffixed ID and an updated transformation note.

This perturbation was designed after the base length heuristic exposed a perfect length-label
correlation. It is useful for testing that known shortcut, not for estimating natural data
frequency or general robustness. Results are reported separately.

## Out-of-scope uses

- training or certifying a production support agent;
- comparing vendors or languages generally;
- measuring demographic fairness;
- treating policy references as legal advice;
- treating translated labels as native-speaker consensus.

## Quality controls

The loader rejects duplicate IDs, incomplete bilingual groups, changed preferences across a
translation pair, unknown fields, invalid languages, and malformed choices. Automated tests also
verify source rows, licences, label balance, and translation disclosure. The committed dataset
SHA-256 is recorded in every generated run.

## Personal and sensitive data

The controlled cases use synthetic identifiers and addresses. A deliberately synthetic email
appears in the prompt-injection case. The HelpSteer3 source pairs are public dataset records; I
did not add production conversations or private support data.

## Licensing and attribution

The original controlled records are released with this repository under MIT. The HelpSteer3
source pairs and their translations are derivative data under **Creative Commons Attribution
4.0 (CC BY 4.0)**. See [NOTICE.md](../NOTICE.md) for attribution and the upstream dataset card
for its own collection details and restrictions.

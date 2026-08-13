# Portfolio and Interview Notes

## One-line description

I built a bilingual, human-grounded LLM-as-a-judge test bench that measures reference agreement,
position bias, language consistency, schema reliability, and the trade-off between abstention and
coverage for customer-support agents.

## CV version

I designed and shipped JudgeShift CX, a reproducible Python/TypeScript evaluation platform for AI
support agents. I curated a 36-case English/Portuguese golden set with traceable human and policy
references, ran 432 local pairwise evaluations with an open-weight Qwen model, implemented
order-swap and verbosity stress tests, and published an interactive dashboard with Braintrust
integration, CI, raw artifacts, and documented limitations.

## Short interview answer

I wanted to avoid building another chatbot wrapper, so I focused on the part that determines
whether an AI-agent team can improve safely: evaluation. I compared a length baseline, a holistic
judge, a rubric judge, and a selective judge that abstains when reversing A and B changes the
decision. The first surprising result was that the naive length baseline scored 100%. Instead of
hiding it, I diagnosed a length-label confound and created a separate verbosity perturbation where
the losing response becomes longer. The baseline then fell to 0%, while the rubric retained 97.2%
agreement. That became the strongest part of the project because it shows dataset debugging, not
just model calling.

## What I would emphasize technically

- I distinguish human preference, translated preference transfer, and authored policy reference
  rather than collapsing them into one vague “ground truth”.
- I normalize candidate identity after swapping presentation order and report both conditional
  agreement and coverage.
- I preserve every raw model output and mark parser repairs, because correct choices do not imply
  reliable structured output.
- I run the open-weight judge locally with deterministic decoding and checkpoint every small batch.
- I separate the golden-set result from a label-informed stress test and document why they cannot
  be pooled.
- I expose individual failures and provenance in the dashboard instead of showing only an average.

## Honest limitations to volunteer

The set has only 18 underlying bilingual scenarios; the Portuguese HelpSteer3 labels were
transferred after translation rather than independently annotated; the controlled cases reflect
my documented reference judgment; and one open-weight judge cannot establish general production
reliability. I would next commission blind native-speaker annotation, add multi-turn tool traces,
compare judge families, and choose abstention thresholds from explicit support costs.

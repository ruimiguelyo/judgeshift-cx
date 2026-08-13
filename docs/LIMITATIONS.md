# Limitations and Failure Boundaries

I want the limitations to be as visible as the headline score.

## Small, constructed benchmark

Thirty-six cases are enough to demonstrate an evaluation pipeline, not enough to estimate broad
production reliability. The same underlying 18 scenarios appear in two languages, so those 36
observations are not independent. Confidence intervals remain wide and subgroup counts are much
smaller still.

## Reference labels are heterogeneous

The controlled labels encode my documented policy judgment. The HelpSteer3 labels encode human
pairwise preference under that dataset's instructions. Those are different sources of truth.
One can prefer a response that is still factually imperfect; the Telegram case makes this
visible. Aggregate results should therefore always be read alongside source-specific results.

## Portuguese labels were not independently annotated

The six translated human-preference cases inherit an English preference. They measure judge
consistency under a carefully preserved translation, not agreement with Portuguese human
judgment. Native pt-PT annotation, inter-annotator agreement, and adjudication would be required
before using them as a true Portuguese golden set.

## Translation and author bias

I wrote both sides of the controlled cases and translated the derived cases. My word choices may
make a quality difference more or less obvious in one language. A stronger study would blind
multiple translators, independently review equivalence, and keep an adjudication trail.

## The base set has a documented length confound

Every preferred response in the compact golden set is at least as long as the non-preferred
response, so the naive length heuristic achieves perfect base agreement. That score is not
evidence of useful evaluation. I preserve it to make the confound visible and add a separate
verbosity stress test where the losing response is deliberately made longer.

The stress set is also limited: it uses the reference label to decide which response to pad, was
created after observing the base result, and uses repeated generic language. It measures response
to one targeted perturbation, not performance on naturally verbose bad answers.

## One judge model and one deterministic sample

The experiment tests one open-weight model with greedy decoding. It does not establish that the
prompt works for proprietary models, larger open models, or stochastic sampling. Greedy decoding
improves rerun stability but hides within-model variance.

## Order agreement is not correctness

A stable judge can be consistently wrong. Selective judging only filters responses that change
under one simple perturbation; it does not detect shared misconceptions, policy gaps, verbosity
bias, brand familiarity, or systematic language bias.

## Pairwise framing

Choosing the better of A and B does not say whether either is good enough to send to a customer.
A production system also needs absolute acceptance thresholds, policy-specific blockers, tool
execution checks, escalation criteria, and trace-level evaluation of multi-turn behavior.

## Confidence is not calibrated

The model's `confidence` field is a prompted self-report. I show its mean for diagnosis but do
not use it as a probability or an abstention threshold. Calibration would require a larger held-
out set and reliability analysis.

## Prompt-injection control is partial

Candidate responses are delimited and described as untrusted data, but prompt text can still
affect a generative judge. The dataset has one explicit injection scenario; it is not a complete
security red-team suite.

## Upstream and temporal drift

Product-specific details in public source responses can age. The benchmark freezes text and asks
which response was preferred in the recorded pair; it should not be used as current Amazon,
American Airlines, Telegram, billing, privacy, or legal guidance.

## What I would do next

1. commission independent pt-PT and English annotations with blind A/B order;
2. calculate annotator agreement and adjudicate ambiguous labels;
3. add multi-turn agent traces with tool calls and ticket-state assertions;
4. compare multiple judge families and sizes under the same cached cases;
5. add perturbations for verbosity, tone, brand names, dialect, and response order;
6. choose a selective threshold from explicit business costs;
7. monitor drift against fresh human review rather than freezing one judge indefinitely.

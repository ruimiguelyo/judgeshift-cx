# Contributing

Thanks for taking the time to improve JudgeShift CX. I want contributions to make the evidence
stronger without obscuring how a result was produced.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\judgeshift validate
.\.venv\Scripts\pytest

cd web
npm ci
npm run lint
npm run build
```

## Changing the golden set

A dataset change should include:

- a stable lowercase ID and bilingual group ID;
- exactly one English and one Portuguese (Portugal) record per group;
- unchanged response identity across the pair;
- an explicit reference kind and written rationale;
- source URL, licence, row identifier, annotation votes, and transformations when derived;
- a test update if the case count, label balance, or provenance contract changes.

Please do not call translated labels “human annotated” unless independent annotators actually
reviewed the translated text. Do not add private support transcripts, secrets, or personal data.

## Changing prompts or metrics

Prompt changes alter the experiment and its hash. Explain the hypothesis, rerun all original and
swapped presentations, commit the raw decisions, and update the results report. Metric changes
must document the denominator and include a regression test for abstentions or invalid outputs.

## Generated artifacts

`artifacts/decisions.jsonl`, `artifacts/run_metadata.json`, `artifacts/results.json`, and
`web/public/results.json` belong to one reproducible base run. The equivalent files under
`artifacts/verbosity_stress/` and `web/public/stress_results.json` belong to the targeted stress
run. Do not manually edit dashboard numbers. Use `judgeshift report` to rebuild a report from
decisions, or `judgeshift run --fresh` / `judgeshift stress --fresh` when the model, dataset, or
prompt changes.

## Pull requests

Keep changes focused, run all checks, and describe what changed in the evidence rather than only
in the UI. I prefer a small honest result over a larger benchmark whose provenance cannot be
reconstructed.

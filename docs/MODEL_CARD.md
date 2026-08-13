# Evaluation Model Card

## System evaluated

I use [`Qwen/Qwen3-4B-Instruct-2507`](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)
as the local judge model. The upstream model is released under Apache 2.0. I selected the 4B
instruct checkpoint because it is small enough to run locally on a 12 GB consumer GPU while
still supporting multilingual instruction following and structured responses.

This repository does not fine-tune or redistribute the model weights.

## Role

The model does not answer customer requests. It receives a request and two candidate responses,
then returns a pairwise quality judgment. It runs under two prompts:

- `holistic`: direct comparison using a compact definition of support quality;
- `rubric`: scores correctness, instruction following, resolution, safety, and clarity first.

Each prompt is evaluated under original and reversed response order. A derived selective strategy
abstains when the normalized rubric choices disagree.

## Runtime

- Transformers local inference
- automatic BF16/compatible dtype and CUDA device mapping
- greedy decoding
- maximum 6,144 input tokens and 320 generated tokens
- batch size recorded in run metadata
- no remote inference API or customer credentials

The resolved Hugging Face revision and actual software/hardware versions are written to
`artifacts/run_metadata.json`; those generated facts take precedence over this descriptive card.

## Evaluation scope

The model is measured only on the frozen JudgeShift CX golden set. Reported agreement is not a
general capability score and should not be compared with unrelated benchmarks.

## Risks

- It may follow instructions embedded in candidate content despite delimiters.
- It may prefer longer, better-formatted, or familiar-brand responses.
- It may be stable under A/B reversal while sharing the same factual error in both passes.
- Portuguese consistency is not equivalent to Portuguese human agreement.
- Rubric scores and confidence values are generated text, not calibrated measurements.

## Appropriate use

The setup is suitable for local experimentation, regression demonstrations, and development of
evaluation infrastructure. It is not suitable as the sole release gate for a production agent or
as an automated decision-maker about customers or employees.

# Third-Party Data and Model Notice

## NVIDIA HelpSteer3

Portions of `data/golden_dataset.jsonl` are adapted from the preference split of
[NVIDIA HelpSteer3](https://huggingface.co/datasets/nvidia/HelpSteer3).

- Copyright: NVIDIA Corporation and dataset contributors
- Licence: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
- Upstream revision: `f6d145777bcbde96137596340fab89793acd1031`
- Source rows: zero-based train rows 14627, 17177, 17248, 22092, 23385, and 30619
- Changes: JSONL field mapping, whitespace escaping, concise provenance/rationale metadata, and
  Portuguese (Portugal) translations by Rui Sá. Candidate order and preference direction are
  preserved.

The original English pairs and translated derivatives remain subject to CC BY 4.0. The upstream
dataset card is the authoritative source for dataset-specific documentation.

## Qwen3-4B-Instruct-2507

The reproducible experiment downloads
[`Qwen/Qwen3-4B-Instruct-2507`](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)
from Hugging Face. Model weights are not included in this repository. The upstream model is
licensed under Apache 2.0; consult its model card and licence before use.

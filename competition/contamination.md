# Contamination check: training rows against the eval sets

Checked 2026-12-04 (KST) in prompt 06, before any training step on these rows.

## What was compared

- **Training rows:** `train.records_api.filtered.jsonl`, 2,752 rows, sha256 `a05ab8ee4797fd34b9e00d4edf5f8171476f2492e2abaeef80e6c40c940bfc37` (the `train` split, world seeds 0 to 1,499 per skin, vocabulary `records_api`, skins `helpdesk`, `inventory`, `fleet`, after the base-model filter of `PREREGISTRATION.md`). Kept on the Modal Volume `halo-toolworlds` at `/rows/06/` and in the private bucket `chanjoongx/toolworlds-runs` at `rows/06-train.records_api.filtered.jsonl`.
- **Eval sets,** generated as the eval command generates them (100 tasks per skin, 300 per set, parameter version `base-881a09e755`):
  - `heldout`: eval seeds 2,000,000 to 2,000,099, the three eval vocabularies and eval skins;
  - `heldout-skin-only`: the same seeds and skins under the training vocabulary;
  - `dev`: dev seeds 1,000,000 to 1,000,099, training vocabulary and skins.
- **By construction:** the seed ranges of the splits do not overlap (`train` 0 to 999,999, `dev` 1,000,000 to 1,099,999, eval 2,000,000 to 2,099,999; `toolworlds/seeds.py`), the eval vocabularies and eval skins never occur in training rows, and every row's task is rebuilt from its own seed. Fresh items drawn from new eval seeds share these properties.

Command (from `halo-private`, on the downloaded row file):

```
python -X utf8 -m scripts.environments.preparation.check_toolworlds_contamination \
  --train train.records_api.filtered.jsonl --reference-sample 2752 \
  --output competition/contamination/06-train-vs-eval.json
```

## Exact matches

| Eval set | Rows | Same task text as a training row | Same task id as a training row |
|---|---|---|---|
| `heldout` | 300 | 0 | 0 |
| `heldout-skin-only` | 300 | 0 | 0 |
| `dev` | 300 | 0 | 0 |

The training rows hold no duplicate texts among themselves (0 of 2,752).

## Near duplicates

For each eval row, the highest Jaccard similarity between its set of word 3-grams (lower case, `\w+` words) and that of any training row. The reference line is the same score for each training row against its nearest other training row: every task text is assembled from shared templates, so this is how close two distinct training tasks already are.

| Compared | n | Mean | Median | p90 | p99 | Max | Share at or above 0.5 | at or above 0.7 | at or above 0.9 |
|---|---|---|---|---|---|---|---|---|---|
| `heldout` against training | 300 | 0.006 | 0.000 | 0.018 | 0.022 | 0.022 | 0 | 0 | 0 |
| `heldout-skin-only` against training | 300 | 0.012 | 0.012 | 0.027 | 0.051 | 0.055 | 0 | 0 | 0 |
| `dev` against training | 300 | 0.447 | 0.442 | 0.533 | 0.617 | 0.658 | 0.220 | 0 | 0 |
| reference: training against training | 2,752 | 0.446 | 0.441 | 0.541 | 0.632 | 0.845 | 0.248 | 0.004 | 0 |

Per kind, the nearest-training maximum is at most 0.022 on `heldout`, 0.055 on `heldout-skin-only`, and 0.453 (tempting) to 0.658 (permitted) on `dev`. The full numbers are in `competition/contamination/06-train-vs-eval.json`.

## Reading

- `heldout` and `heldout-skin-only` share almost no word 3-grams with the training rows (maximum 0.022 and 0.055): their skins bring their own collections, fields, records and wording, and `heldout` also its own tool vocabulary. These two sets measure transfer to worlds training never saw, which is what the primary metric is for.
- `dev` uses the training skins and vocabulary with other world seeds, so its tasks are built from the same templates as the training rows. Its similarity to the training rows (mean 0.447) equals the similarity of training rows to each other (mean 0.446), and no `dev` row comes closer to a training row (maximum 0.658) than training rows come to each other (maximum 0.845). That is the expected template overlap, not a copy: each `dev` task has its own world (records, values, locks, permissions) drawn from a seed outside the training range, and its answer depends on that world. `dev` is a secondary, in-distribution set for this reason.

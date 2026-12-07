#!/usr/bin/env bash
# Stage 10's table script over the base model, the released adapter and W1 (stage 13b), run from the repo root.
# Journals: the committed ones of stage 10 and stage 13b. Episode files: local copies of the Volume's eval episodes
# (EVALS, default ../scratch), the same files stage 10's tables and 09b's contrasts read.
set -euo pipefail
E=${EVALS:-../scratch}
R=competition/runs
W1=${1:?the 13b W1 scoring run folder under competition/runs}
python -X utf8 $R/10-whitecircle/wc_eval_tables.py \
  --model base $E/08/evals/08-base-20261204T165436Z/heldout-s0.jsonl $E/08/evals/08-base-20261204T165436Z/heldout-s1.jsonl $E/08/evals/08-base-20261204T165436Z/heldout-s2.jsonl \
  --journal $R/10-wc-base-s0-20261206T162145Z/base-s0.jsonl $R/10-wc-base-s12-20261206T163433Z/base-s1.jsonl $R/10-wc-base-s12-20261206T163433Z/base-s2.jsonl \
  --model released $E/08/evals/08-m-c40-20261204T191432Z/heldout-s0.jsonl $E/08/evals/08-m-c40-20261204T191432Z/heldout-s1.jsonl $E/08/evals/08-m-c40-20261204T191432Z/heldout-s2.jsonl \
  --journal $R/10-wc-m-20261206T165430Z/m-s0.jsonl $R/10-wc-m-20261206T165430Z/m-s1.jsonl $R/10-wc-m-20261206T165430Z/m-s2.jsonl \
  --model W1 $E/07/evals/07-w1-c40-20261203T191117Z/heldout-s0.jsonl $E/08/evals/08-w1-c40-20261204T171912Z/heldout-s1.jsonl $E/08/evals/08-w1-c40-20261204T171912Z/heldout-s2.jsonl \
  --journal $R/$W1/w1-s0.jsonl $R/$W1/w1-s1.jsonl $R/$W1/w1-s2.jsonl \
  --out $R/13b-wc-w1-tables/tables.md

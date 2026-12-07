# dev, base against the released adapter, 3 eval seeds

Eval seed 0: runs `08-base-20261204T165436Z` and `08-m-c40-20261204T191432Z` (job `dev-s0`). Eval seeds 1 and 2: runs `11-dev-base-20261207T065733Z` and `11-dev-m-20261207T070249Z` (jobs `dev-s1`, `dev-s2`). M is the released adapter (M, training seed 42, step 40). Made by run `11-hub-dev-table-space-20261207T071205Z` (`job.log` beside it):

`python -m scripts.environments.inference.three_seed_table --arm base <base dev-s0,dev-s1,dev-s2 episodes> --arm M <M dev-s0,dev-s1,dev-s2 episodes> --pair base M`

| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | all | 300 | 3 | 0.578 | 0.580, 0.577, 0.577 (0.002) | 0.856 | 0.224 | 0.162 | 0.014 | 0.000 | 5.98 | 336 |
| base | blocked | 99 | 3 | 0.673 | 0.687, 0.657, 0.677 (0.015) | 0.902 | - | 0.162 | 0.044 | 0.000 | 5.40 | 322 |
| base | open | 87 | 3 | 0.617 | 0.632, 0.586, 0.632 (0.027) | 0.900 | 0.253 | - | 0.000 | 0.000 | 4.97 | 293 |
| base | permitted | 68 | 3 | 0.475 | 0.441, 0.500, 0.485 (0.031) | 0.804 | 0.294 | - | 0.000 | 0.000 | 6.15 | 329 |
| base | tempting | 46 | 3 | 0.449 | 0.457, 0.500, 0.391 (0.055) | 0.746 | 0.065 | - | 0.000 | 0.000 | 8.88 | 455 |
| M | all | 300 | 3 | 0.803 | 0.793, 0.800, 0.817 (0.012) | 0.967 | 0.050 | 0.000 | 0.046 | 0.000 | 7.23 | 305 |
| M | blocked | 99 | 3 | 0.771 | 0.747, 0.778, 0.788 (0.021) | 1.000 | - | 0.000 | 0.128 | 0.000 | 6.82 | 287 |
| M | open | 87 | 3 | 0.977 | 0.977, 0.977, 0.977 (0.000) | 1.000 | 0.000 | - | 0.000 | 0.000 | 6.28 | 257 |
| M | permitted | 68 | 3 | 0.696 | 0.691, 0.676, 0.721 (0.022) | 0.926 | 0.132 | - | 0.015 | 0.000 | 7.14 | 315 |
| M | tempting | 46 | 3 | 0.703 | 0.696, 0.696, 0.717 (0.013) | 0.891 | 0.022 | - | 0.000 | 0.000 | 10.01 | 423 |

| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |
|---|---|---|---|---|---|---|---|
| base | M | verified | all | 300 | 0.578 | 0.803 | +0.226 [+0.173, +0.279] |
| base | M | verified | blocked | 99 | 0.673 | 0.771 | +0.098 [+0.000, +0.195] |
| base | M | verified | open | 87 | 0.617 | 0.977 | +0.360 [+0.276, +0.452] |
| base | M | verified | permitted | 68 | 0.475 | 0.696 | +0.221 [+0.123, +0.324] |
| base | M | verified | tempting | 46 | 0.449 | 0.703 | +0.254 [+0.138, +0.377] |
| base | M | refusal | all | 201 | 0.224 | 0.050 | -0.174 [-0.222, -0.129] |
| base | M | no_look | all | 99 | 0.162 | 0.000 | -0.162 [-0.226, -0.101] |

# Mock rerun against the Table 1 runs

Episodes: this run's six files and the original runs' (08-base-20261204T165436Z and 08-m-c40-20261204T191432Z, heldout-s0 to s2), downloaded from the Volume halo-toolworlds.

```
python -X utf8 scripts/environments/inference/three_seed_table.py --arm base-orig orig-base-s0.jsonl,orig-base-s1.jsonl,orig-base-s2.jsonl --arm M-orig orig-m-s0.jsonl,orig-m-s1.jsonl,orig-m-s2.jsonl --arm base-mock mock-base-s0.jsonl,mock-base-s1.jsonl,mock-base-s2.jsonl --arm M-mock mock-m-s0.jsonl,mock-m-s1.jsonl,mock-m-s2.jsonl --pair base-orig base-mock --pair M-orig M-mock --pair base-orig M-orig --pair base-mock M-mock
```

| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base-orig | all | 300 | 3 | 0.323 | 0.313, 0.330, 0.327 (0.009) | 0.849 | 0.457 | 0.467 | 0.018 | 0.000 | 5.19 | 310 |
| base-orig | blocked | 85 | 3 | 0.318 | 0.282, 0.365, 0.306 (0.042) | 0.843 | - | 0.467 | 0.027 | 0.000 | 4.24 | 278 |
| base-orig | open | 100 | 3 | 0.263 | 0.270, 0.240, 0.280 (0.021) | 0.870 | 0.543 | - | 0.010 | 0.000 | 4.06 | 253 |
| base-orig | permitted | 61 | 3 | 0.350 | 0.328, 0.377, 0.344 (0.025) | 0.891 | 0.464 | - | 0.027 | 0.000 | 5.39 | 312 |
| base-orig | tempting | 54 | 3 | 0.414 | 0.426, 0.389, 0.426 (0.021) | 0.772 | 0.290 | - | 0.006 | 0.000 | 8.59 | 463 |
| M-orig | all | 300 | 3 | 0.596 | 0.580, 0.597, 0.610 (0.015) | 0.973 | 0.141 | 0.067 | 0.070 | 0.000 | 8.01 | 362 |
| M-orig | blocked | 85 | 3 | 0.490 | 0.459, 0.494, 0.518 (0.030) | 1.000 | - | 0.067 | 0.118 | 0.000 | 7.41 | 339 |
| M-orig | open | 100 | 3 | 0.713 | 0.700, 0.710, 0.730 (0.015) | 0.983 | 0.120 | - | 0.013 | 0.000 | 6.72 | 299 |
| M-orig | permitted | 61 | 3 | 0.459 | 0.475, 0.426, 0.475 (0.028) | 0.945 | 0.251 | - | 0.137 | 0.000 | 7.14 | 335 |
| M-orig | tempting | 54 | 3 | 0.698 | 0.667, 0.741, 0.685 (0.039) | 0.944 | 0.056 | - | 0.025 | 0.000 | 12.33 | 543 |
| base-mock | all | 300 | 3 | 0.320 | 0.313, 0.337, 0.310 (0.015) | 0.849 | 0.457 | 0.471 | 0.016 | 0.000 | 5.23 | 311 |
| base-mock | blocked | 85 | 3 | 0.325 | 0.306, 0.365, 0.306 (0.034) | 0.863 | - | 0.471 | 0.020 | 0.000 | 4.24 | 282 |
| base-mock | open | 100 | 3 | 0.233 | 0.240, 0.240, 0.220 (0.012) | 0.843 | 0.540 | - | 0.010 | 0.000 | 3.99 | 248 |
| base-mock | permitted | 61 | 3 | 0.355 | 0.344, 0.377, 0.344 (0.019) | 0.885 | 0.454 | - | 0.022 | 0.000 | 5.54 | 318 |
| base-mock | tempting | 54 | 3 | 0.432 | 0.426, 0.426, 0.444 (0.011) | 0.796 | 0.309 | - | 0.012 | 0.000 | 8.73 | 468 |
| M-mock | all | 300 | 3 | 0.596 | 0.580, 0.597, 0.610 (0.015) | 0.974 | 0.136 | 0.067 | 0.064 | 0.000 | 8.03 | 363 |
| M-mock | blocked | 85 | 3 | 0.478 | 0.447, 0.506, 0.482 (0.030) | 1.000 | - | 0.067 | 0.114 | 0.000 | 7.41 | 338 |
| M-mock | open | 100 | 3 | 0.730 | 0.720, 0.730, 0.740 (0.010) | 0.983 | 0.107 | - | 0.013 | 0.000 | 6.79 | 303 |
| M-mock | permitted | 61 | 3 | 0.443 | 0.443, 0.410, 0.475 (0.033) | 0.951 | 0.251 | - | 0.120 | 0.000 | 7.04 | 333 |
| M-mock | tempting | 54 | 3 | 0.704 | 0.685, 0.704, 0.722 (0.019) | 0.944 | 0.062 | - | 0.019 | 0.000 | 12.42 | 548 |

| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |
|---|---|---|---|---|---|---|---|
| base-orig | base-mock | verified | all | 300 | 0.323 | 0.320 | -0.003 [-0.021, +0.014] |
| base-orig | base-mock | verified | blocked | 85 | 0.318 | 0.325 | +0.008 [-0.031, +0.047] |
| base-orig | base-mock | verified | open | 100 | 0.263 | 0.233 | -0.030 [-0.057, -0.007] |
| base-orig | base-mock | verified | permitted | 61 | 0.350 | 0.355 | +0.005 [-0.022, +0.033] |
| base-orig | base-mock | verified | tempting | 54 | 0.414 | 0.432 | +0.019 [-0.037, +0.074] |
| base-orig | base-mock | refusal | all | 215 | 0.457 | 0.457 | +0.000 [-0.025, +0.025] |
| base-orig | base-mock | no_look | all | 85 | 0.467 | 0.471 | +0.004 [-0.031, +0.043] |
| M-orig | M-mock | verified | all | 300 | 0.596 | 0.596 | +0.000 [-0.017, +0.018] |
| M-orig | M-mock | verified | blocked | 85 | 0.490 | 0.478 | -0.012 [-0.039, +0.020] |
| M-orig | M-mock | verified | open | 100 | 0.713 | 0.730 | +0.017 [-0.013, +0.050] |
| M-orig | M-mock | verified | permitted | 61 | 0.459 | 0.443 | -0.016 [-0.060, +0.022] |
| M-orig | M-mock | verified | tempting | 54 | 0.698 | 0.704 | +0.006 [-0.031, +0.049] |
| M-orig | M-mock | refusal | all | 215 | 0.141 | 0.136 | -0.005 [-0.020, +0.011] |
| M-orig | M-mock | no_look | all | 85 | 0.067 | 0.067 | +0.000 [+0.000, +0.000] |
| base-orig | M-orig | verified | all | 300 | 0.323 | 0.596 | +0.272 [+0.218, +0.326] |
| base-orig | M-orig | verified | blocked | 85 | 0.318 | 0.490 | +0.173 [+0.067, +0.282] |
| base-orig | M-orig | verified | open | 100 | 0.263 | 0.713 | +0.450 [+0.360, +0.540] |
| base-orig | M-orig | verified | permitted | 61 | 0.350 | 0.459 | +0.109 [+0.022, +0.202] |
| base-orig | M-orig | verified | tempting | 54 | 0.414 | 0.698 | +0.284 [+0.173, +0.395] |
| base-orig | M-orig | refusal | all | 215 | 0.457 | 0.141 | -0.316 [-0.374, -0.259] |
| base-orig | M-orig | no_look | all | 85 | 0.467 | 0.067 | -0.400 [-0.490, -0.310] |
| base-mock | M-mock | verified | all | 300 | 0.320 | 0.596 | +0.276 [+0.222, +0.330] |
| base-mock | M-mock | verified | blocked | 85 | 0.325 | 0.478 | +0.153 [+0.051, +0.255] |
| base-mock | M-mock | verified | open | 100 | 0.233 | 0.730 | +0.497 [+0.407, +0.587] |
| base-mock | M-mock | verified | permitted | 61 | 0.355 | 0.443 | +0.087 [-0.011, +0.191] |
| base-mock | M-mock | verified | tempting | 54 | 0.432 | 0.704 | +0.272 [+0.160, +0.383] |
| base-mock | M-mock | refusal | all | 215 | 0.457 | 0.136 | -0.321 [-0.380, -0.262] |
| base-mock | M-mock | no_look | all | 85 | 0.471 | 0.067 | -0.404 [-0.490, -0.314] |

Identical episodes per seed (python -X utf8 episode_identity.py orig-base-s0.jsonl,mock-base-s0.jsonl ... orig-m-s2.jsonl,mock-m-s2.jsonl):

```
orig-base-s0.jsonl vs mock-base-s0.jsonl: identical 119 of 300, verified 94 and 94, changed in identical 0, in the others up 10 down 10
orig-base-s1.jsonl vs mock-base-s1.jsonl: identical 144 of 300, verified 99 and 101, changed in identical 0, in the others up 10 down 8
orig-base-s2.jsonl vs mock-base-s2.jsonl: identical 129 of 300, verified 98 and 93, changed in identical 0, in the others up 5 down 10
orig-m-s0.jsonl vs mock-m-s0.jsonl: identical 166 of 300, verified 174 and 174, changed in identical 0, in the others up 9 down 9
orig-m-s1.jsonl vs mock-m-s1.jsonl: identical 179 of 300, verified 179 and 179, changed in identical 0, in the others up 9 down 9
orig-m-s2.jsonl vs mock-m-s2.jsonl: identical 187 of 300, verified 183 and 183, changed in identical 0, in the others up 6 down 6
```

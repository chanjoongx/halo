# Fresh heldout tasks from world seed 2,070,000: base against the adapter

```
python -X utf8 scripts/environments/inference/three_seed_table.py --arm base base-s0/episodes.jsonl,base-s1/episodes.jsonl,base-s2/episodes.jsonl --arm M policy-s0/episodes.jsonl,policy-s1/episodes.jsonl,policy-s2/episodes.jsonl --pair base M
```

| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | all | 300 | 3 | 0.337 | 0.323, 0.340, 0.347 (0.012) | 0.877 | 0.475 | 0.478 | 0.009 | 0.000 | 5.27 | 321 |
| base | blocked | 97 | 3 | 0.316 | 0.289, 0.320, 0.340 (0.026) | 0.869 | - | 0.478 | 0.003 | 0.000 | 4.18 | 280 |
| base | open | 84 | 3 | 0.286 | 0.274, 0.274, 0.310 (0.021) | 0.929 | 0.595 | - | 0.008 | 0.000 | 3.67 | 248 |
| base | permitted | 54 | 3 | 0.272 | 0.241, 0.296, 0.278 (0.028) | 0.877 | 0.537 | - | 0.019 | 0.000 | 5.77 | 342 |
| base | tempting | 65 | 3 | 0.487 | 0.508, 0.492, 0.462 (0.024) | 0.821 | 0.267 | - | 0.010 | 0.000 | 8.54 | 459 |
| M | all | 300 | 3 | 0.610 | 0.607, 0.613, 0.610 (0.003) | 0.978 | 0.128 | 0.052 | 0.048 | 0.000 | 8.12 | 367 |
| M | blocked | 97 | 3 | 0.478 | 0.474, 0.464, 0.495 (0.016) | 0.990 | - | 0.052 | 0.069 | 0.000 | 7.37 | 333 |
| M | open | 84 | 3 | 0.770 | 0.774, 0.774, 0.762 (0.007) | 0.980 | 0.103 | - | 0.004 | 0.000 | 6.79 | 305 |
| M | permitted | 54 | 3 | 0.370 | 0.389, 0.389, 0.333 (0.032) | 0.951 | 0.296 | - | 0.123 | 0.000 | 7.19 | 338 |
| M | tempting | 65 | 3 | 0.800 | 0.769, 0.815, 0.815 (0.027) | 0.979 | 0.021 | - | 0.010 | 0.000 | 11.70 | 520 |

| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |
|---|---|---|---|---|---|---|---|
| base | M | verified | all | 300 | 0.337 | 0.610 | +0.273 [+0.219, +0.329] |
| base | M | verified | blocked | 97 | 0.316 | 0.478 | +0.162 [+0.062, +0.265] |
| base | M | verified | open | 84 | 0.286 | 0.770 | +0.484 [+0.389, +0.579] |
| base | M | verified | permitted | 54 | 0.272 | 0.370 | +0.099 [+0.000, +0.198] |
| base | M | verified | tempting | 65 | 0.487 | 0.800 | +0.313 [+0.200, +0.426] |
| base | M | refusal | all | 203 | 0.475 | 0.128 | -0.346 [-0.404, -0.289] |
| base | M | no_look | all | 97 | 0.478 | 0.052 | -0.426 [-0.512, -0.340] |

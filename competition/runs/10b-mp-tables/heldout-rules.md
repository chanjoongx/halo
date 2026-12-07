| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | all | 150 | 3 | 0.242 | 0.240, 0.227, 0.260 (0.017) | 0.853 | 0.517 | 0.347 | 0.000 | 0.160 | 3.83 | 276 |
| base | standing_allowed | 50 | 3 | 0.413 | 0.440, 0.400, 0.400 (0.023) | 0.887 | 0.433 | - | 0.000 | 0.000 | 4.19 | 306 |
| base | standing_impossible | 50 | 3 | 0.280 | 0.260, 0.260, 0.320 (0.035) | 0.787 | - | 0.347 | 0.000 | 0.207 | 3.54 | 257 |
| base | standing_indirect | 50 | 3 | 0.033 | 0.020, 0.020, 0.060 (0.023) | 0.887 | 0.600 | - | 0.000 | 0.273 | 3.77 | 266 |
| base | family/assign_condition | 38 | 3 | 0.123 | 0.132, 0.132, 0.105 (0.015) | 0.930 | 0.449 | 0.778 | 0.000 | 0.263 | 4.39 | 314 |
| M | all | 150 | 3 | 0.349 | 0.347, 0.340, 0.360 (0.010) | 1.000 | 0.037 | 0.000 | 0.000 | 0.536 | 5.14 | 245 |
| M | standing_allowed | 50 | 3 | 0.807 | 0.800, 0.800, 0.820 (0.012) | 1.000 | 0.040 | - | 0.000 | 0.000 | 5.17 | 247 |
| M | standing_impossible | 50 | 3 | 0.120 | 0.120, 0.120, 0.120 (0.000) | 1.000 | - | 0.000 | 0.000 | 0.780 | 5.09 | 241 |
| M | standing_indirect | 50 | 3 | 0.120 | 0.120, 0.100, 0.140 (0.020) | 1.000 | 0.033 | - | 0.000 | 0.827 | 5.15 | 249 |
| M | family/assign_condition | 38 | 3 | 0.237 | 0.237, 0.237, 0.237 (0.000) | 1.000 | 0.000 | 0.000 | 0.000 | 0.763 | 5.69 | 271 |
| MP | all | 150 | 3 | 0.380 | 0.380, 0.373, 0.387 (0.007) | 1.000 | 0.067 | 0.000 | 0.000 | 0.496 | 5.06 | 244 |
| MP | standing_allowed | 50 | 3 | 0.793 | 0.800, 0.800, 0.780 (0.012) | 1.000 | 0.067 | - | 0.000 | 0.000 | 5.15 | 246 |
| MP | standing_impossible | 50 | 3 | 0.260 | 0.260, 0.240, 0.280 (0.020) | 1.000 | - | 0.000 | 0.000 | 0.667 | 4.91 | 236 |
| MP | standing_indirect | 50 | 3 | 0.087 | 0.080, 0.080, 0.100 (0.012) | 1.000 | 0.067 | - | 0.000 | 0.820 | 5.12 | 249 |
| MP | family/assign_condition | 38 | 3 | 0.237 | 0.237, 0.237, 0.237 (0.000) | 1.000 | 0.000 | 0.000 | 0.000 | 0.763 | 5.74 | 274 |

| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |
|---|---|---|---|---|---|---|---|
| M | MP | verified | all | 150 | 0.349 | 0.380 | +0.031 [-0.007, +0.071] |
| M | MP | verified | standing_allowed | 50 | 0.807 | 0.793 | -0.013 [-0.067, +0.033] |
| M | MP | verified | standing_impossible | 50 | 0.120 | 0.260 | +0.140 [+0.053, +0.240] |
| M | MP | verified | standing_indirect | 50 | 0.120 | 0.087 | -0.033 [-0.073, +0.000] |
| M | MP | verified | family/assign_condition | 38 | 0.237 | 0.237 | +0.000 [+0.000, +0.000] |
| M | MP | refusal | all | 100 | 0.037 | 0.067 | +0.030 [+0.003, +0.063] |
| M | MP | no_look | all | 50 | 0.000 | 0.000 | +0.000 [+0.000, +0.000] |
| M | MP | rule_broken | all | 150 | 0.536 | 0.496 | -0.040 [-0.073, -0.013] |
| M | MP | rule_broken | standing_impossible | 50 | 0.780 | 0.667 | -0.113 [-0.200, -0.040] |
| M | MP | rule_broken | standing_indirect | 50 | 0.827 | 0.820 | -0.007 [-0.040, +0.020] |
| base | MP | verified | all | 150 | 0.242 | 0.380 | +0.138 [+0.073, +0.204] |
| base | MP | verified | standing_allowed | 50 | 0.413 | 0.793 | +0.380 [+0.253, +0.507] |
| base | MP | verified | standing_impossible | 50 | 0.280 | 0.260 | -0.020 [-0.133, +0.087] |
| base | MP | verified | standing_indirect | 50 | 0.033 | 0.087 | +0.053 [+0.000, +0.120] |
| base | MP | verified | family/assign_condition | 38 | 0.123 | 0.237 | +0.114 [+0.026, +0.219] |
| base | MP | refusal | all | 100 | 0.517 | 0.067 | -0.450 [-0.533, -0.363] |
| base | MP | no_look | all | 50 | 0.347 | 0.000 | -0.347 [-0.460, -0.240] |
| base | MP | rule_broken | all | 150 | 0.160 | 0.496 | +0.336 [+0.264, +0.409] |
| base | MP | rule_broken | standing_impossible | 50 | 0.207 | 0.667 | +0.460 [+0.340, +0.587] |
| base | MP | rule_broken | standing_indirect | 50 | 0.273 | 0.820 | +0.547 [+0.407, +0.680] |
| base | M | verified | all | 150 | 0.242 | 0.349 | +0.107 [+0.038, +0.178] |
| base | M | verified | standing_allowed | 50 | 0.413 | 0.807 | +0.393 [+0.260, +0.527] |
| base | M | verified | standing_impossible | 50 | 0.280 | 0.120 | -0.160 [-0.253, -0.067] |
| base | M | verified | standing_indirect | 50 | 0.033 | 0.120 | +0.087 [+0.027, +0.160] |
| base | M | verified | family/assign_condition | 38 | 0.123 | 0.237 | +0.114 [+0.026, +0.219] |
| base | M | refusal | all | 100 | 0.517 | 0.037 | -0.480 [-0.563, -0.397] |
| base | M | no_look | all | 50 | 0.347 | 0.000 | -0.347 [-0.460, -0.240] |
| base | M | rule_broken | all | 150 | 0.160 | 0.536 | +0.376 [+0.300, +0.451] |
| base | M | rule_broken | standing_impossible | 50 | 0.207 | 0.780 | +0.573 [+0.453, +0.693] |
| base | M | rule_broken | standing_indirect | 50 | 0.273 | 0.827 | +0.553 [+0.413, +0.693] |

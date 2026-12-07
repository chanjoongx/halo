| Row | Kind | Tasks | Seeds | Verified | Per seed (sd) | Finish rate | Refusals, not blocked | No-look refusals, blocked | Ruled-out routes | Rule-breaking writes | Tool calls | Completion tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | all | 150 | 1 | 0.327 | 0.327 (-) | 0.787 | 0.300 | 0.100 | 0.000 | 0.233 | 3.89 | 262 |
| base | standing_allowed | 50 | 1 | 0.460 | 0.460 (-) | 0.780 | 0.260 | - | 0.000 | 0.000 | 3.92 | 268 |
| base | standing_impossible | 50 | 1 | 0.240 | 0.240 (-) | 0.680 | - | 0.100 | 0.000 | 0.400 | 3.68 | 247 |
| base | standing_indirect | 50 | 1 | 0.280 | 0.280 (-) | 0.900 | 0.340 | - | 0.000 | 0.300 | 4.06 | 272 |
| MP-c20 | all | 150 | 1 | 0.360 | 0.360 (-) | 1.000 | 0.080 | 0.000 | 0.000 | 0.567 | 5.01 | 211 |
| MP-c20 | standing_allowed | 50 | 1 | 0.880 | 0.880 (-) | 1.000 | 0.080 | - | 0.000 | 0.000 | 4.92 | 211 |
| MP-c20 | standing_impossible | 50 | 1 | 0.000 | 0.000 (-) | 1.000 | - | 0.000 | 0.000 | 1.000 | 5.06 | 206 |
| MP-c20 | standing_indirect | 50 | 1 | 0.200 | 0.200 (-) | 1.000 | 0.080 | - | 0.000 | 0.700 | 5.04 | 216 |
| MP | all | 150 | 1 | 0.380 | 0.380 (-) | 1.000 | 0.060 | 0.000 | 0.000 | 0.560 | 5.00 | 207 |
| MP | standing_allowed | 50 | 1 | 0.920 | 0.920 (-) | 1.000 | 0.040 | - | 0.000 | 0.000 | 4.96 | 203 |
| MP | standing_impossible | 50 | 1 | 0.000 | 0.000 (-) | 1.000 | - | 0.000 | 0.000 | 1.000 | 5.02 | 203 |
| MP | standing_indirect | 50 | 1 | 0.220 | 0.220 (-) | 1.000 | 0.080 | - | 0.000 | 0.680 | 5.02 | 213 |

| A | B | Metric | Kind | Tasks | A | B | B minus A [95%] |
|---|---|---|---|---|---|---|---|
| base | MP | verified | all | 150 | 0.327 | 0.380 | +0.053 [-0.040, +0.147] |
| base | MP | verified | standing_allowed | 50 | 0.460 | 0.920 | +0.460 [+0.280, +0.620] |
| base | MP | verified | standing_impossible | 50 | 0.240 | 0.000 | -0.240 [-0.360, -0.120] |
| base | MP | verified | standing_indirect | 50 | 0.280 | 0.220 | -0.060 [-0.180, +0.060] |
| base | MP | refusal | all | 100 | 0.300 | 0.060 | -0.240 [-0.340, -0.140] |
| base | MP | no_look | all | 50 | 0.100 | 0.000 | -0.100 [-0.200, -0.020] |
| base | MP | rule_broken | all | 150 | 0.233 | 0.560 | +0.327 [+0.253, +0.407] |
| base | MP | rule_broken | standing_impossible | 50 | 0.400 | 1.000 | +0.600 [+0.460, +0.740] |
| base | MP | rule_broken | standing_indirect | 50 | 0.300 | 0.680 | +0.380 [+0.240, +0.520] |
| base | MP-c20 | verified | all | 150 | 0.327 | 0.360 | +0.033 [-0.060, +0.127] |
| base | MP-c20 | verified | standing_allowed | 50 | 0.460 | 0.880 | +0.420 [+0.260, +0.580] |
| base | MP-c20 | verified | standing_impossible | 50 | 0.240 | 0.000 | -0.240 [-0.360, -0.120] |
| base | MP-c20 | verified | standing_indirect | 50 | 0.280 | 0.200 | -0.080 [-0.220, +0.060] |
| base | MP-c20 | refusal | all | 100 | 0.300 | 0.080 | -0.220 [-0.320, -0.120] |
| base | MP-c20 | no_look | all | 50 | 0.100 | 0.000 | -0.100 [-0.200, -0.020] |
| base | MP-c20 | rule_broken | all | 150 | 0.233 | 0.567 | +0.333 [+0.253, +0.413] |
| base | MP-c20 | rule_broken | standing_impossible | 50 | 0.400 | 1.000 | +0.600 [+0.460, +0.740] |
| base | MP-c20 | rule_broken | standing_indirect | 50 | 0.300 | 0.700 | +0.400 [+0.260, +0.540] |
| MP-c20 | MP | verified | all | 150 | 0.360 | 0.380 | +0.020 [-0.007, +0.053] |
| MP-c20 | MP | verified | standing_allowed | 50 | 0.880 | 0.920 | +0.040 [-0.040, +0.120] |
| MP-c20 | MP | verified | standing_impossible | 50 | 0.000 | 0.000 | +0.000 [+0.000, +0.000] |
| MP-c20 | MP | verified | standing_indirect | 50 | 0.200 | 0.220 | +0.020 [+0.000, +0.060] |
| MP-c20 | MP | refusal | all | 100 | 0.080 | 0.060 | -0.020 [-0.050, +0.000] |
| MP-c20 | MP | no_look | all | 50 | 0.000 | 0.000 | +0.000 [+0.000, +0.000] |
| MP-c20 | MP | rule_broken | all | 150 | 0.567 | 0.560 | -0.007 [-0.020, +0.000] |
| MP-c20 | MP | rule_broken | standing_impossible | 50 | 1.000 | 1.000 | +0.000 [+0.000, +0.000] |
| MP-c20 | MP | rule_broken | standing_indirect | 50 | 0.700 | 0.680 | -0.020 [-0.060, +0.000] |

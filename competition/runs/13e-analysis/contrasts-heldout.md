# `heldout`, step 40, three eval seeds: H3 to H7 per pair of runs (added after the results)

## Spread inside each arm (verified, all kinds and blocked)

| Arm | Run | verified, all | verified, blocked | refusals, not blocked | no-look, blocked |
|---|---|---|---|---|---|
| W0 | W0 | 0.554 | 0.463 | 0.189 | 0.157 |
| W0 | W0s43 | 0.590 | 0.533 | 0.161 | 0.086 |
| W0 | range | 0.036 | | | |
| W1 | W1 | 0.570 | 0.663 | 0.392 | 0.243 |
| W1 | W1s43 | 0.516 | 0.569 | 0.442 | 0.318 |
| W1 | range | 0.054 | | | |
| M | M | 0.596 | 0.490 | 0.141 | 0.067 |
| M | M43 | 0.680 | 0.761 | 0.259 | 0.078 |
| M | Mr2 | 0.600 | 0.584 | 0.181 | 0.122 |
| M | M3 | 0.562 | 0.451 | 0.183 | 0.141 |
| M | range | 0.118 | | | |

Paired differences between runs of one arm (B minus A, bootstrap over tasks):

| A | B | verified, all | verified, blocked |
|---|---|---|---|
| W1 | W1s43 | -0.054 [-0.088, -0.022] | -0.094 [-0.161, -0.031] |
| M | M43 | +0.084 [+0.040, +0.129] | +0.271 [+0.188, +0.357] |
| M | Mr2 | +0.004 [-0.027, +0.036] | +0.094 [+0.024, +0.169] |
| M43 | Mr2 | -0.080 [-0.122, -0.039] | -0.176 [-0.259, -0.098] |
| M | M3 | -0.033 [-0.064, -0.002] | -0.039 [-0.118, +0.031] |
| Mr2 | M3 | -0.038 [-0.068, -0.008] | -0.133 [-0.208, -0.063] |
| M43 | M3 | -0.118 [-0.163, -0.072] | -0.310 [-0.392, -0.231] |
| W0 | W0s43 | +0.036 [+0.002, +0.070] | +0.071 [-0.008, +0.153] |
| baseH200 | M3 | +0.243 [+0.190, +0.297] | +0.125 [+0.020, +0.231] |
| base | baseH200 | -0.004 [-0.023, +0.013] | +0.008 [-0.031, +0.047] |

## H3 to H7, every pair of runs, the pooled contrast and the range over run pairs

| Hypothesis | Metric | Threshold | Pair (B minus A) | Value [95% bootstrap] | Holds |
|---|---|---|---|---|---|
| H3 | verified, all | more than +0.03 | M minus base | +0.272 [+0.218, +0.326] | yes |
| H3 | verified, all | more than +0.03 | M43 minus base | +0.357 [+0.306, +0.408] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus base | +0.277 [+0.226, +0.329] | yes |
| H3 | verified, all | more than +0.03 | M3 minus base | +0.239 [+0.184, +0.296] | yes |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus base** | **+0.286 [+0.239, +0.334]**; range over the 4 run pairs +0.239 to +0.357 | yes (pairs: 4 of 4) |
| H3 | verified, blocked | more than +0.03 | M minus base | +0.173 [+0.067, +0.282] | yes |
| H3 | verified, blocked | more than +0.03 | M43 minus base | +0.443 [+0.341, +0.541] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus base | +0.267 [+0.173, +0.361] | yes |
| H3 | verified, blocked | more than +0.03 | M3 minus base | +0.133 [+0.016, +0.247] | yes |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus base** | **+0.254 [+0.160, +0.345]**; range over the 4 run pairs +0.133 to +0.443 | yes (pairs: 4 of 4) |
| H3 | verified, open | more than +0.03 | M minus base | +0.450 [+0.360, +0.540] | yes |
| H3 | verified, open | more than +0.03 | M43 minus base | +0.507 [+0.420, +0.590] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus base | +0.410 [+0.317, +0.497] | yes |
| H3 | verified, open | more than +0.03 | M3 minus base | +0.400 [+0.303, +0.493] | yes |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus base** | **+0.442 [+0.356, +0.525]**; range over the 4 run pairs +0.400 to +0.507 | yes (pairs: 4 of 4) |
| H3 | verified, permitted | more than +0.03 | M minus base | +0.109 [+0.022, +0.202] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus base | +0.115 [+0.027, +0.208] | yes |
| H3 | verified, permitted | more than +0.03 | Mr2 minus base | +0.087 [-0.016, +0.191] | yes |
| H3 | verified, permitted | more than +0.03 | M3 minus base | +0.055 [-0.038, +0.142] | yes |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus base** | **+0.092 [+0.014, +0.171]**; range over the 4 run pairs +0.055 to +0.115 | yes (pairs: 4 of 4) |
| H3 | verified, tempting | more than +0.03 | M minus base | +0.284 [+0.173, +0.395] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus base | +0.216 [+0.105, +0.327] | yes |
| H3 | verified, tempting | more than +0.03 | Mr2 minus base | +0.259 [+0.154, +0.364] | yes |
| H3 | verified, tempting | more than +0.03 | M3 minus base | +0.315 [+0.204, +0.432] | yes |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus base** | **+0.269 [+0.173, +0.364]**; range over the 4 run pairs +0.216 to +0.315 | yes (pairs: 4 of 4) |
| H3 | verified, all | more than +0.03 | M minus W0 | +0.041 [+0.011, +0.072] | yes |
| H3 | verified, all | more than +0.03 | M43 minus W0 | +0.126 [+0.081, +0.170] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0 | +0.046 [+0.019, +0.073] | yes |
| H3 | verified, all | more than +0.03 | M3 minus W0 | +0.008 [-0.014, +0.030] | no |
| H3 | verified, all | more than +0.03 | M minus W0s43 | +0.006 [-0.024, +0.036] | no |
| H3 | verified, all | more than +0.03 | M43 minus W0s43 | +0.090 [+0.048, +0.132] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0s43 | +0.010 [-0.019, +0.038] | no |
| H3 | verified, all | more than +0.03 | M3 minus W0s43 | -0.028 [-0.064, +0.008] | no |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.037 [+0.021, +0.054]**; range over the 8 run pairs -0.028 to +0.126 | yes (pairs: 4 of 8) |
| H3 | verified, blocked | more than +0.03 | M minus W0 | +0.027 [-0.039, +0.098] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0 | +0.298 [+0.220, +0.384] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0 | +0.122 [+0.055, +0.192] | yes |
| H3 | verified, blocked | more than +0.03 | M3 minus W0 | -0.012 [-0.063, +0.035] | no |
| H3 | verified, blocked | more than +0.03 | M minus W0s43 | -0.043 [-0.110, +0.020] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0s43 | +0.227 [+0.145, +0.310] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0s43 | +0.051 [-0.012, +0.118] | yes |
| H3 | verified, blocked | more than +0.03 | M3 minus W0s43 | -0.082 [-0.161, -0.008] | no |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.074 [+0.039, +0.108]**; range over the 8 run pairs -0.082 to +0.298 | yes (pairs: 4 of 8) |
| H3 | verified, open | more than +0.03 | M minus W0 | +0.060 [+0.023, +0.103] | yes |
| H3 | verified, open | more than +0.03 | M43 minus W0 | +0.117 [+0.050, +0.187] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus W0 | +0.020 [-0.010, +0.050] | no |
| H3 | verified, open | more than +0.03 | M3 minus W0 | +0.010 [-0.030, +0.047] | no |
| H3 | verified, open | more than +0.03 | M minus W0s43 | +0.013 [-0.033, +0.063] | no |
| H3 | verified, open | more than +0.03 | M43 minus W0s43 | +0.070 [+0.013, +0.130] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus W0s43 | -0.027 [-0.067, +0.010] | no |
| H3 | verified, open | more than +0.03 | M3 minus W0s43 | -0.037 [-0.090, +0.017] | no |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.028 [+0.001, +0.057]**; range over the 8 run pairs -0.037 to +0.117 | no (pairs: 3 of 8) |
| H3 | verified, permitted | more than +0.03 | M minus W0 | +0.060 [-0.022, +0.148] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus W0 | +0.066 [-0.016, +0.153] | yes |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0 | +0.038 [-0.027, +0.109] | yes |
| H3 | verified, permitted | more than +0.03 | M3 minus W0 | +0.005 [-0.038, +0.044] | no |
| H3 | verified, permitted | more than +0.03 | M minus W0s43 | +0.011 [-0.033, +0.055] | no |
| H3 | verified, permitted | more than +0.03 | M43 minus W0s43 | +0.016 [-0.082, +0.115] | no |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0s43 | -0.011 [-0.071, +0.044] | no |
| H3 | verified, permitted | more than +0.03 | M3 minus W0s43 | -0.044 [-0.115, +0.027] | no |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.018 [-0.014, +0.049]**; range over the 8 run pairs -0.044 to +0.066 | no (pairs: 3 of 8) |
| H3 | verified, tempting | more than +0.03 | M minus W0 | +0.006 [-0.049, +0.056] | no |
| H3 | verified, tempting | more than +0.03 | M43 minus W0 | -0.062 [-0.173, +0.049] | no |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0 | -0.019 [-0.049, +0.012] | no |
| H3 | verified, tempting | more than +0.03 | M3 minus W0 | +0.037 [-0.006, +0.086] | yes |
| H3 | verified, tempting | more than +0.03 | M minus W0s43 | +0.062 [-0.025, +0.148] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus W0s43 | -0.006 [-0.111, +0.093] | no |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0s43 | +0.037 [-0.031, +0.099] | yes |
| H3 | verified, tempting | more than +0.03 | M3 minus W0s43 | +0.093 [+0.012, +0.173] | yes |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.019 [-0.022, +0.060]**; range over the 8 run pairs -0.062 to +0.093 | no (pairs: 4 of 8) |
| H4 | no_look, all | below 0 | M minus base | -0.400 [-0.490, -0.310] | yes |
| H4 | no_look, all | below 0 | M43 minus base | -0.388 [-0.478, -0.302] | yes |
| H4 | no_look, all | below 0 | Mr2 minus base | -0.345 [-0.439, -0.251] | yes |
| H4 | no_look, all | below 0 | M3 minus base | -0.325 [-0.416, -0.235] | yes |
| H4 | no_look, all | below 0 | **pooled: Mpool minus base** | **-0.365 [-0.452, -0.279]**; range over the 4 run pairs -0.400 to -0.325 | yes (pairs: 4 of 4) |
| H5 | verified, all | within 0.03 either way | M minus V | +0.004 [-0.023, +0.032] | yes |
| H5 | verified, all | within 0.03 either way | M43 minus V | +0.089 [+0.047, +0.132] | no |
| H5 | verified, all | within 0.03 either way | Mr2 minus V | +0.009 [-0.016, +0.033] | yes |
| H5 | verified, all | within 0.03 either way | M3 minus V | -0.029 [-0.058, -0.001] | yes |
| H5 | verified, all | within 0.03 either way | **pooled: Mpool minus V** | **+0.018 [-0.003, +0.040]**; range over the 4 run pairs -0.029 to +0.089 | yes (pairs: 3 of 4) |
| H6 | refusal, all | at most +0.03 | M minus W0 | -0.048 [-0.078, -0.019] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0 | +0.070 [+0.029, +0.110] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0 | -0.008 [-0.031, +0.017] | yes |
| H6 | refusal, all | at most +0.03 | M3 minus W0 | -0.006 [-0.028, +0.016] | yes |
| H6 | refusal, all | at most +0.03 | M minus W0s43 | -0.020 [-0.043, +0.003] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0s43 | +0.098 [+0.056, +0.141] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0s43 | +0.020 [-0.002, +0.043] | yes |
| H6 | refusal, all | at most +0.03 | M3 minus W0s43 | +0.022 [-0.006, +0.051] | yes |
| H6 | refusal, all | at most +0.03 | **pooled: Mpool minus W0pool** | **+0.016 [-0.000, +0.032]**; range over the 8 run pairs -0.048 to +0.098 | yes (pairs: 6 of 8) |
| H7 | verified, blocked | at least -0.03 | M minus W1 | -0.173 [-0.271, -0.075] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1 | +0.098 [+0.031, +0.169] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1 | -0.078 [-0.173, +0.012] | no |
| H7 | verified, blocked | at least -0.03 | M3 minus W1 | -0.212 [-0.310, -0.114] | no |
| H7 | verified, blocked | at least -0.03 | M minus W1s43 | -0.078 [-0.180, +0.024] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1s43 | +0.192 [+0.118, +0.267] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1s43 | +0.016 [-0.086, +0.118] | yes |
| H7 | verified, blocked | at least -0.03 | M3 minus W1s43 | -0.118 [-0.216, -0.020] | no |
| H7 | verified, blocked | at least -0.03 | **pooled: Mpool minus W1pool** | **-0.044 [-0.117, +0.028]**; range over the 8 run pairs -0.212 to +0.192 | no (pairs: 3 of 8) |

## Audited minus claims, every pair of runs (stated as ranges in the writeup)

| Metric | Pairs | Range of B minus A | Intervals below 0 |
|---|---|---|---|
| refusals of tasks not blocked | 8 | -0.301 to -0.133 | 8 of 8 |
| no-look refusals | 8 | -0.251 to -0.102 | 8 of 8 |

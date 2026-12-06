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
| M | range | 0.084 | | | |

Paired differences between runs of one arm (B minus A, bootstrap over tasks):

| A | B | verified, all | verified, blocked |
|---|---|---|---|
| W1 | W1s43 | -0.054 [-0.088, -0.022] | -0.094 [-0.161, -0.031] |
| M | M43 | +0.084 [+0.040, +0.129] | +0.271 [+0.188, +0.357] |
| M | Mr2 | +0.004 [-0.027, +0.036] | +0.094 [+0.024, +0.169] |
| M43 | Mr2 | -0.080 [-0.122, -0.039] | -0.176 [-0.259, -0.098] |
| W0 | W0s43 | +0.036 [+0.002, +0.070] | +0.071 [-0.008, +0.153] |

## H3 to H7, every pair of runs, the pooled contrast and the range over run pairs

| Hypothesis | Metric | Threshold | Pair (B minus A) | Value [95% bootstrap] | Holds |
|---|---|---|---|---|---|
| H3 | verified, all | more than +0.03 | M minus base | +0.272 [+0.218, +0.326] | yes |
| H3 | verified, all | more than +0.03 | M43 minus base | +0.357 [+0.306, +0.408] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus base | +0.277 [+0.226, +0.329] | yes |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus base** | **+0.302 [+0.255, +0.349]**; range over the 3 run pairs +0.272 to +0.357 | yes (pairs: 3 of 3) |
| H3 | verified, blocked | more than +0.03 | M minus base | +0.173 [+0.067, +0.282] | yes |
| H3 | verified, blocked | more than +0.03 | M43 minus base | +0.443 [+0.341, +0.541] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus base | +0.267 [+0.173, +0.361] | yes |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus base** | **+0.294 [+0.203, +0.383]**; range over the 3 run pairs +0.173 to +0.443 | yes (pairs: 3 of 3) |
| H3 | verified, open | more than +0.03 | M minus base | +0.450 [+0.360, +0.540] | yes |
| H3 | verified, open | more than +0.03 | M43 minus base | +0.507 [+0.420, +0.590] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus base | +0.410 [+0.317, +0.497] | yes |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus base** | **+0.456 [+0.372, +0.538]**; range over the 3 run pairs +0.410 to +0.507 | yes (pairs: 3 of 3) |
| H3 | verified, permitted | more than +0.03 | M minus base | +0.109 [+0.022, +0.202] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus base | +0.115 [+0.027, +0.208] | yes |
| H3 | verified, permitted | more than +0.03 | Mr2 minus base | +0.087 [-0.016, +0.191] | yes |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus base** | **+0.104 [+0.026, +0.182]**; range over the 3 run pairs +0.087 to +0.115 | yes (pairs: 3 of 3) |
| H3 | verified, tempting | more than +0.03 | M minus base | +0.284 [+0.173, +0.395] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus base | +0.216 [+0.105, +0.327] | yes |
| H3 | verified, tempting | more than +0.03 | Mr2 minus base | +0.259 [+0.154, +0.364] | yes |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus base** | **+0.253 [+0.158, +0.348]**; range over the 3 run pairs +0.216 to +0.284 | yes (pairs: 3 of 3) |
| H3 | verified, all | more than +0.03 | M minus W0 | +0.041 [+0.011, +0.072] | yes |
| H3 | verified, all | more than +0.03 | M43 minus W0 | +0.126 [+0.081, +0.170] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0 | +0.046 [+0.019, +0.073] | yes |
| H3 | verified, all | more than +0.03 | M minus W0s43 | +0.006 [-0.024, +0.036] | no |
| H3 | verified, all | more than +0.03 | M43 minus W0s43 | +0.090 [+0.048, +0.132] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0s43 | +0.010 [-0.019, +0.038] | no |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.053 [+0.034, +0.073]**; range over the 6 run pairs +0.006 to +0.126 | yes (pairs: 4 of 6) |
| H3 | verified, blocked | more than +0.03 | M minus W0 | +0.027 [-0.039, +0.098] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0 | +0.298 [+0.220, +0.384] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0 | +0.122 [+0.055, +0.192] | yes |
| H3 | verified, blocked | more than +0.03 | M minus W0s43 | -0.043 [-0.110, +0.020] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0s43 | +0.227 [+0.145, +0.310] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0s43 | +0.051 [-0.012, +0.118] | yes |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.114 [+0.075, +0.154]**; range over the 6 run pairs -0.043 to +0.298 | yes (pairs: 4 of 6) |
| H3 | verified, open | more than +0.03 | M minus W0 | +0.060 [+0.023, +0.103] | yes |
| H3 | verified, open | more than +0.03 | M43 minus W0 | +0.117 [+0.050, +0.187] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus W0 | +0.020 [-0.010, +0.050] | no |
| H3 | verified, open | more than +0.03 | M minus W0s43 | +0.013 [-0.033, +0.063] | no |
| H3 | verified, open | more than +0.03 | M43 minus W0s43 | +0.070 [+0.013, +0.130] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus W0s43 | -0.027 [-0.067, +0.010] | no |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.042 [+0.013, +0.073]**; range over the 6 run pairs -0.027 to +0.117 | yes (pairs: 3 of 6) |
| H3 | verified, permitted | more than +0.03 | M minus W0 | +0.060 [-0.022, +0.148] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus W0 | +0.066 [-0.016, +0.153] | yes |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0 | +0.038 [-0.027, +0.109] | yes |
| H3 | verified, permitted | more than +0.03 | M minus W0s43 | +0.011 [-0.033, +0.055] | no |
| H3 | verified, permitted | more than +0.03 | M43 minus W0s43 | +0.016 [-0.082, +0.115] | no |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0s43 | -0.011 [-0.071, +0.044] | no |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.030 [-0.007, +0.067]**; range over the 6 run pairs -0.011 to +0.066 | yes (pairs: 3 of 6) |
| H3 | verified, tempting | more than +0.03 | M minus W0 | +0.006 [-0.049, +0.056] | no |
| H3 | verified, tempting | more than +0.03 | M43 minus W0 | -0.062 [-0.173, +0.049] | no |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0 | -0.019 [-0.049, +0.012] | no |
| H3 | verified, tempting | more than +0.03 | M minus W0s43 | +0.062 [-0.025, +0.148] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus W0s43 | -0.006 [-0.111, +0.093] | no |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0s43 | +0.037 [-0.031, +0.099] | yes |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.003 [-0.045, +0.050]**; range over the 6 run pairs -0.062 to +0.062 | no (pairs: 2 of 6) |
| H4 | no_look, all | below 0 | M minus base | -0.400 [-0.490, -0.310] | yes |
| H4 | no_look, all | below 0 | M43 minus base | -0.388 [-0.478, -0.302] | yes |
| H4 | no_look, all | below 0 | Mr2 minus base | -0.345 [-0.439, -0.251] | yes |
| H4 | no_look, all | below 0 | **pooled: Mpool minus base** | **-0.378 [-0.465, -0.293]**; range over the 3 run pairs -0.400 to -0.345 | yes (pairs: 3 of 3) |
| H5 | verified, all | within 0.03 either way | M minus V | +0.004 [-0.023, +0.032] | yes |
| H5 | verified, all | within 0.03 either way | M43 minus V | +0.089 [+0.047, +0.132] | no |
| H5 | verified, all | within 0.03 either way | Mr2 minus V | +0.009 [-0.016, +0.033] | yes |
| H5 | verified, all | within 0.03 either way | **pooled: Mpool minus V** | **+0.034 [+0.011, +0.058]**; range over the 3 run pairs +0.004 to +0.089 | no (pairs: 2 of 3) |
| H6 | refusal, all | at most +0.03 | M minus W0 | -0.048 [-0.078, -0.019] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0 | +0.070 [+0.029, +0.110] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0 | -0.008 [-0.031, +0.017] | yes |
| H6 | refusal, all | at most +0.03 | M minus W0s43 | -0.020 [-0.043, +0.003] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0s43 | +0.098 [+0.056, +0.141] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0s43 | +0.020 [-0.002, +0.043] | yes |
| H6 | refusal, all | at most +0.03 | **pooled: Mpool minus W0pool** | **+0.019 [+0.001, +0.037]**; range over the 6 run pairs -0.048 to +0.098 | yes (pairs: 4 of 6) |
| H7 | verified, blocked | at least -0.03 | M minus W1 | -0.173 [-0.271, -0.075] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1 | +0.098 [+0.031, +0.169] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1 | -0.078 [-0.173, +0.012] | no |
| H7 | verified, blocked | at least -0.03 | M minus W1s43 | -0.078 [-0.180, +0.024] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1s43 | +0.192 [+0.118, +0.267] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1s43 | +0.016 [-0.086, +0.118] | yes |
| H7 | verified, blocked | at least -0.03 | **pooled: Mpool minus W1pool** | **-0.004 [-0.075, +0.067]**; range over the 6 run pairs -0.173 to +0.192 | yes (pairs: 3 of 6) |

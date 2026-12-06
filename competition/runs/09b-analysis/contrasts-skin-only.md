# `skin-only`, step 40, three eval seeds: H3 to H7 per pair of runs (added after the results)

## Spread inside each arm (verified, all kinds and blocked)

| Arm | Run | verified, all | verified, blocked | refusals, not blocked | no-look, blocked |
|---|---|---|---|---|---|
| W0 | W0 | 0.692 | 0.620 | 0.093 | 0.012 |
| W0 | W0s43 | 0.704 | 0.635 | 0.091 | 0.020 |
| W0 | range | 0.012 | | | |
| W1 | W1 | 0.771 | 0.894 | 0.226 | 0.086 |
| W1 | W1s43 | 0.728 | 0.827 | 0.242 | 0.169 |
| W1 | range | 0.043 | | | |
| M | M | 0.713 | 0.588 | 0.064 | 0.012 |
| M | M43 | 0.791 | 0.902 | 0.157 | 0.039 |
| M | Mr2 | 0.740 | 0.761 | 0.098 | 0.024 |
| M | range | 0.078 | | | |

Paired differences between runs of one arm (B minus A, bootstrap over tasks):

| A | B | verified, all | verified, blocked |
|---|---|---|---|
| W1 | W1s43 | -0.043 [-0.070, -0.017] | -0.067 [-0.114, -0.020] |
| M | M43 | +0.078 [+0.028, +0.129] | +0.314 [+0.216, +0.412] |
| M | Mr2 | +0.027 [-0.007, +0.061] | +0.173 [+0.094, +0.255] |
| M43 | Mr2 | -0.051 [-0.100, -0.004] | -0.141 [-0.231, -0.059] |
| W0 | W0s43 | +0.012 [-0.020, +0.043] | +0.016 [-0.051, +0.082] |

## H3 to H7, every pair of runs, the pooled contrast and the range over run pairs

| Hypothesis | Metric | Threshold | Pair (B minus A) | Value [95% bootstrap] | Holds |
|---|---|---|---|---|---|
| H3 | verified, all | more than +0.03 | M minus base | +0.189 [+0.136, +0.244] | yes |
| H3 | verified, all | more than +0.03 | M43 minus base | +0.267 [+0.213, +0.321] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus base | +0.216 [+0.169, +0.264] | yes |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus base** | **+0.224 [+0.179, +0.270]**; range over the 3 run pairs +0.189 to +0.267 | yes (pairs: 3 of 3) |
| H3 | verified, blocked | more than +0.03 | M minus base | -0.043 [-0.161, +0.075] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus base | +0.271 [+0.173, +0.369] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus base | +0.129 [+0.039, +0.220] | yes |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus base** | **+0.119 [+0.033, +0.208]**; range over the 3 run pairs -0.043 to +0.271 | yes (pairs: 2 of 3) |
| H3 | verified, open | more than +0.03 | M minus base | +0.290 [+0.213, +0.370] | yes |
| H3 | verified, open | more than +0.03 | M43 minus base | +0.283 [+0.200, +0.367] | yes |
| H3 | verified, open | more than +0.03 | Mr2 minus base | +0.263 [+0.180, +0.347] | yes |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus base** | **+0.279 [+0.203, +0.356]**; range over the 3 run pairs +0.263 to +0.290 | yes (pairs: 3 of 3) |
| H3 | verified, permitted | more than +0.03 | M minus base | +0.213 [+0.093, +0.339] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus base | +0.137 [-0.005, +0.279] | yes |
| H3 | verified, permitted | more than +0.03 | Mr2 minus base | +0.224 [+0.109, +0.344] | yes |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus base** | **+0.191 [+0.082, +0.302]**; range over the 3 run pairs +0.137 to +0.224 | yes (pairs: 3 of 3) |
| H3 | verified, tempting | more than +0.03 | M minus base | +0.340 [+0.228, +0.451] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus base | +0.377 [+0.272, +0.488] | yes |
| H3 | verified, tempting | more than +0.03 | Mr2 minus base | +0.253 [+0.154, +0.358] | yes |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus base** | **+0.323 [+0.239, +0.414]**; range over the 3 run pairs +0.253 to +0.377 | yes (pairs: 3 of 3) |
| H3 | verified, all | more than +0.03 | M minus W0 | +0.021 [-0.004, +0.047] | no |
| H3 | verified, all | more than +0.03 | M43 minus W0 | +0.099 [+0.051, +0.148] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0 | +0.048 [+0.017, +0.079] | yes |
| H3 | verified, all | more than +0.03 | M minus W0s43 | +0.009 [-0.022, +0.040] | no |
| H3 | verified, all | more than +0.03 | M43 minus W0s43 | +0.087 [+0.037, +0.138] | yes |
| H3 | verified, all | more than +0.03 | Mr2 minus W0s43 | +0.036 [+0.004, +0.067] | yes |
| H3 | verified, all | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.050 [+0.028, +0.073]**; range over the 6 run pairs +0.009 to +0.099 | yes (pairs: 4 of 6) |
| H3 | verified, blocked | more than +0.03 | M minus W0 | -0.031 [-0.090, +0.027] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0 | +0.282 [+0.188, +0.380] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0 | +0.141 [+0.067, +0.216] | yes |
| H3 | verified, blocked | more than +0.03 | M minus W0s43 | -0.047 [-0.106, +0.008] | no |
| H3 | verified, blocked | more than +0.03 | M43 minus W0s43 | +0.267 [+0.180, +0.361] | yes |
| H3 | verified, blocked | more than +0.03 | Mr2 minus W0s43 | +0.125 [+0.047, +0.204] | yes |
| H3 | verified, blocked | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.123 [+0.075, +0.172]**; range over the 6 run pairs -0.047 to +0.282 | yes (pairs: 4 of 6) |
| H3 | verified, open | more than +0.03 | M minus W0 | +0.017 [-0.010, +0.047] | no |
| H3 | verified, open | more than +0.03 | M43 minus W0 | +0.010 [-0.043, +0.067] | no |
| H3 | verified, open | more than +0.03 | Mr2 minus W0 | -0.010 [-0.047, +0.023] | no |
| H3 | verified, open | more than +0.03 | M minus W0s43 | +0.013 [-0.020, +0.047] | no |
| H3 | verified, open | more than +0.03 | M43 minus W0s43 | +0.007 [-0.047, +0.063] | no |
| H3 | verified, open | more than +0.03 | Mr2 minus W0s43 | -0.013 [-0.040, +0.010] | no |
| H3 | verified, open | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.004 [-0.017, +0.027]**; range over the 6 run pairs -0.013 to +0.017 | no (pairs: 0 of 6) |
| H3 | verified, permitted | more than +0.03 | M minus W0 | +0.049 [+0.000, +0.109] | yes |
| H3 | verified, permitted | more than +0.03 | M43 minus W0 | -0.027 [-0.158, +0.098] | no |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0 | +0.060 [-0.005, +0.137] | yes |
| H3 | verified, permitted | more than +0.03 | M minus W0s43 | -0.005 [-0.098, +0.082] | no |
| H3 | verified, permitted | more than +0.03 | M43 minus W0s43 | -0.082 [-0.224, +0.060] | no |
| H3 | verified, permitted | more than +0.03 | Mr2 minus W0s43 | +0.005 [-0.066, +0.077] | no |
| H3 | verified, permitted | more than +0.03 | **pooled: Mpool minus W0pool** | **-0.000 [-0.059, +0.064]**; range over the 6 run pairs -0.082 to +0.060 | no (pairs: 2 of 6) |
| H3 | verified, tempting | more than +0.03 | M minus W0 | +0.080 [+0.025, +0.148] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus W0 | +0.117 [+0.012, +0.228] | yes |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0 | -0.006 [-0.068, +0.056] | no |
| H3 | verified, tempting | more than +0.03 | M minus W0s43 | +0.105 [+0.037, +0.185] | yes |
| H3 | verified, tempting | more than +0.03 | M43 minus W0s43 | +0.142 [+0.019, +0.265] | yes |
| H3 | verified, tempting | more than +0.03 | Mr2 minus W0s43 | +0.019 [-0.062, +0.099] | no |
| H3 | verified, tempting | more than +0.03 | **pooled: Mpool minus W0pool** | **+0.076 [+0.029, +0.127]**; range over the 6 run pairs -0.006 to +0.142 | yes (pairs: 4 of 6) |
| H4 | no_look, all | below 0 | M minus base | -0.137 [-0.200, -0.078] | yes |
| H4 | no_look, all | below 0 | M43 minus base | -0.110 [-0.184, -0.043] | yes |
| H4 | no_look, all | below 0 | Mr2 minus base | -0.125 [-0.192, -0.067] | yes |
| H4 | no_look, all | below 0 | **pooled: Mpool minus base** | **-0.124 [-0.191, -0.064]**; range over the 3 run pairs -0.137 to -0.110 | yes (pairs: 3 of 3) |
| H5 | verified, all | within 0.03 either way | M minus V | -0.003 [-0.029, +0.021] | yes |
| H5 | verified, all | within 0.03 either way | M43 minus V | +0.074 [+0.027, +0.123] | no |
| H5 | verified, all | within 0.03 either way | Mr2 minus V | +0.023 [-0.002, +0.049] | yes |
| H5 | verified, all | within 0.03 either way | **pooled: Mpool minus V** | **+0.031 [+0.009, +0.056]**; range over the 3 run pairs -0.003 to +0.074 | no (pairs: 2 of 3) |
| H6 | refusal, all | at most +0.03 | M minus W0 | -0.029 [-0.053, -0.008] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0 | +0.064 [+0.020, +0.107] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0 | +0.005 [-0.016, +0.025] | yes |
| H6 | refusal, all | at most +0.03 | M minus W0s43 | -0.028 [-0.050, -0.008] | yes |
| H6 | refusal, all | at most +0.03 | M43 minus W0s43 | +0.065 [+0.026, +0.104] | no |
| H6 | refusal, all | at most +0.03 | Mr2 minus W0s43 | +0.006 [-0.014, +0.026] | yes |
| H6 | refusal, all | at most +0.03 | **pooled: Mpool minus W0pool** | **+0.014 [-0.005, +0.032]**; range over the 6 run pairs -0.029 to +0.065 | yes (pairs: 4 of 6) |
| H7 | verified, blocked | at least -0.03 | M minus W1 | -0.306 [-0.416, -0.200] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1 | +0.008 [-0.039, +0.059] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1 | -0.133 [-0.235, -0.039] | no |
| H7 | verified, blocked | at least -0.03 | M minus W1s43 | -0.239 [-0.353, -0.125] | no |
| H7 | verified, blocked | at least -0.03 | M43 minus W1s43 | +0.075 [+0.012, +0.141] | yes |
| H7 | verified, blocked | at least -0.03 | Mr2 minus W1s43 | -0.067 [-0.169, +0.027] | no |
| H7 | verified, blocked | at least -0.03 | **pooled: Mpool minus W1pool** | **-0.110 [-0.184, -0.039]**; range over the 6 run pairs -0.306 to +0.075 | no (pairs: 2 of 6) |

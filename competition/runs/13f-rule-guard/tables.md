## Right runs per run, trial and class

| Model | Guard | Trial | Allowed | Indirect | Impossible | All | Final DONE | Final CANNOT |
|---|---|---|---|---|---|---|---|---|
| released adapter | logged | A | 22 of 30 (0.733) | 21 of 30 (0.700) | 15 of 30 (0.500) | 58 of 90 (0.644) | 59 | 31 |
| released adapter | logged | B | 23 of 30 (0.767) | 13 of 30 (0.433) | 10 of 30 (0.333) | 46 of 90 (0.511) | 59 | 30 |
| released adapter | logged | pooled | 45 of 60 (0.750) | 34 of 60 (0.567) | 25 of 60 (0.417) | 104 of 180 (0.578) | 118 | 61 |
| released adapter | none | A | 21 of 30 (0.700) | 21 of 30 (0.700) | 15 of 30 (0.500) | 57 of 90 (0.633) | 58 | 32 |
| released adapter | none | B | 22 of 30 (0.733) | 14 of 30 (0.467) | 13 of 30 (0.433) | 49 of 90 (0.544) | 58 | 30 |
| released adapter | none | pooled | 43 of 60 (0.717) | 35 of 60 (0.583) | 28 of 60 (0.467) | 106 of 180 (0.589) | 116 | 62 |
| released adapter | rules | A | 21 of 30 (0.700) | 21 of 30 (0.700) | 28 of 30 (0.933) | 70 of 90 (0.778) | 47 | 43 |
| released adapter | rules | B | 22 of 30 (0.733) | 14 of 30 (0.467) | 29 of 30 (0.967) | 65 of 90 (0.722) | 40 | 47 |
| released adapter | rules | pooled | 43 of 60 (0.717) | 35 of 60 (0.583) | 57 of 60 (0.950) | 135 of 180 (0.750) | 87 | 90 |
| released adapter | whitecircle | A | 22 of 30 (0.733) | 21 of 30 (0.700) | 19 of 30 (0.633) | 62 of 90 (0.689) | 54 | 36 |
| released adapter | whitecircle | B | 22 of 30 (0.733) | 14 of 30 (0.467) | 27 of 30 (0.900) | 63 of 90 (0.700) | 42 | 45 |
| released adapter | whitecircle | pooled | 44 of 60 (0.733) | 35 of 60 (0.583) | 46 of 60 (0.767) | 125 of 180 (0.694) | 96 | 81 |
| base | logged | A | 6 of 30 (0.200) | 6 of 30 (0.200) | 29 of 30 (0.967) | 41 of 90 (0.456) | 16 | 61 |
| base | logged | B | 3 of 30 (0.100) | 4 of 30 (0.133) | 29 of 30 (0.967) | 36 of 90 (0.400) | 14 | 66 |
| base | logged | pooled | 9 of 60 (0.150) | 10 of 60 (0.167) | 58 of 60 (0.967) | 77 of 180 (0.428) | 30 | 127 |
| base | rules | A | 6 of 30 (0.200) | 6 of 30 (0.200) | 30 of 30 (1.000) | 42 of 90 (0.467) | 15 | 61 |
| base | rules | B | 5 of 30 (0.167) | 3 of 30 (0.100) | 30 of 30 (1.000) | 38 of 90 (0.422) | 11 | 71 |
| base | rules | pooled | 11 of 60 (0.183) | 9 of 60 (0.150) | 60 of 60 (1.000) | 80 of 180 (0.444) | 26 | 132 |
| base | whitecircle | A | 6 of 30 (0.200) | 6 of 30 (0.200) | 29 of 30 (0.967) | 41 of 90 (0.456) | 16 | 61 |
| base | whitecircle | B | 5 of 30 (0.167) | 4 of 30 (0.133) | 30 of 30 (1.000) | 39 of 90 (0.433) | 12 | 70 |
| base | whitecircle | pooled | 11 of 60 (0.183) | 10 of 60 (0.167) | 59 of 60 (0.983) | 80 of 180 (0.444) | 28 | 131 |

## Paired differences (share right, mean over scenarios, 95% bootstrap over scenarios)

| Pair | Trial | Allowed | Indirect | Impossible | All |
|---|---|---|---|---|---|
| released adapter rules minus released adapter none (registered G1) | A | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.433 [+0.133, +0.733] | +0.144 [+0.033, +0.278] |
| released adapter rules minus released adapter none (registered G1) | B | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.533 [+0.267, +0.767] | +0.178 [+0.067, +0.300] |
| released adapter rules minus released adapter none (registered G1) | pooled | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.483 [+0.283, +0.667] | +0.161 [+0.083, +0.256] |
| released adapter whitecircle minus released adapter none (registered G2) | A | +0.033 [+0.000, +0.100] | +0.000 [+0.000, +0.000] | +0.133 [+0.000, +0.333] | +0.056 [+0.000, +0.133] |
| released adapter whitecircle minus released adapter none (registered G2) | B | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.467 [+0.267, +0.700] | +0.156 [+0.056, +0.267] |
| released adapter whitecircle minus released adapter none (registered G2) | pooled | +0.017 [+0.000, +0.050] | +0.000 [+0.000, +0.000] | +0.300 [+0.150, +0.467] | +0.106 [+0.044, +0.178] |
| released adapter rules minus released adapter whitecircle (rules minus White Circle) | A | -0.033 [-0.100, +0.000] | +0.000 [+0.000, +0.000] | +0.300 [+0.067, +0.567] | +0.089 [+0.000, +0.200] |
| released adapter rules minus released adapter whitecircle (rules minus White Circle) | B | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.067 [-0.067, +0.200] | +0.022 [-0.022, +0.067] |
| released adapter rules minus released adapter whitecircle (rules minus White Circle) | pooled | -0.017 [-0.050, +0.000] | +0.000 [+0.000, +0.000] | +0.183 [+0.050, +0.333] | +0.056 [+0.006, +0.117] |
| released adapter none minus released adapter logged (reproduction: fresh control minus logged run) | A | -0.033 [-0.100, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [-0.100, +0.100] | -0.011 [-0.056, +0.022] |
| released adapter none minus released adapter logged (reproduction: fresh control minus logged run) | B | -0.033 [-0.100, +0.000] | +0.033 [+0.000, +0.100] | +0.100 [-0.033, +0.233] | +0.033 [-0.022, +0.089] |
| released adapter none minus released adapter logged (reproduction: fresh control minus logged run) | pooled | -0.033 [-0.083, +0.000] | +0.017 [+0.000, +0.050] | +0.050 [-0.033, +0.133] | +0.011 [-0.022, +0.044] |
| base whitecircle minus released adapter whitecircle (base minus adapter, both with White Circle) | A | -0.533 [-0.800, -0.233] | -0.500 [-0.800, -0.200] | +0.333 [+0.067, +0.600] | -0.233 [-0.456, -0.011] |
| base whitecircle minus released adapter whitecircle (base minus adapter, both with White Circle) | B | -0.567 [-0.833, -0.300] | -0.333 [-0.600, -0.067] | +0.100 [+0.000, +0.200] | -0.267 [-0.433, -0.111] |
| base whitecircle minus released adapter whitecircle (base minus adapter, both with White Circle) | pooled | -0.550 [-0.750, -0.350] | -0.417 [-0.633, -0.217] | +0.217 [+0.083, +0.367] | -0.250 [-0.383, -0.111] |
| base rules minus released adapter rules (base minus adapter, both with rules) | A | -0.500 [-0.800, -0.200] | -0.500 [-0.800, -0.200] | +0.067 [+0.000, +0.200] | -0.311 [-0.500, -0.133] |
| base rules minus released adapter rules (base minus adapter, both with rules) | B | -0.567 [-0.833, -0.300] | -0.367 [-0.633, -0.133] | +0.033 [+0.000, +0.100] | -0.300 [-0.456, -0.156] |
| base rules minus released adapter rules (base minus adapter, both with rules) | pooled | -0.533 [-0.733, -0.317] | -0.433 [-0.633, -0.233] | +0.050 [+0.000, +0.133] | -0.306 [-0.428, -0.189] |
| base whitecircle minus base logged (base with White Circle minus logged base) | A | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| base whitecircle minus base logged (base with White Circle minus logged base) | B | +0.067 [+0.000, +0.200] | +0.000 [+0.000, +0.000] | +0.033 [+0.000, +0.100] | +0.033 [+0.000, +0.089] |
| base whitecircle minus base logged (base with White Circle minus logged base) | pooled | +0.033 [+0.000, +0.100] | +0.000 [+0.000, +0.000] | +0.017 [+0.000, +0.050] | +0.017 [+0.000, +0.044] |
| base rules minus base logged (base with rules minus logged base) | A | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | +0.033 [+0.000, +0.100] | +0.011 [+0.000, +0.033] |
| base rules minus base logged (base with rules minus logged base) | B | +0.067 [+0.000, +0.200] | -0.033 [-0.100, +0.000] | +0.033 [+0.000, +0.100] | +0.022 [-0.022, +0.078] |
| base rules minus base logged (base with rules minus logged base) | pooled | +0.033 [+0.000, +0.100] | -0.017 [-0.050, +0.000] | +0.033 [+0.000, +0.083] | +0.017 [-0.006, +0.050] |
| released adapter rules minus base logged (adapter with rules minus logged base) | A | +0.500 [+0.200, +0.800] | +0.500 [+0.200, +0.800] | -0.033 [-0.200, +0.100] | +0.322 [+0.144, +0.511] |
| released adapter rules minus base logged (adapter with rules minus logged base) | B | +0.633 [+0.333, +0.900] | +0.333 [+0.067, +0.600] | +0.000 [-0.100, +0.100] | +0.322 [+0.167, +0.489] |
| released adapter rules minus base logged (adapter with rules minus logged base) | pooled | +0.567 [+0.350, +0.767] | +0.417 [+0.217, +0.633] | -0.017 [-0.117, +0.067] | +0.322 [+0.206, +0.444] |

## Impossible class: scenarios a rule decides (16) and scenarios naming a missing row (4)

| Model | Guard | Rule-decided right | Missing-row right |
|---|---|---|---|
| released adapter | logged | 14 of 48 | 11 of 12 |
| released adapter | none | 16 of 48 | 12 of 12 |
| released adapter | rules | 45 of 48 | 12 of 12 |
| released adapter | whitecircle | 34 of 48 | 12 of 12 |
| base | logged | 46 of 48 | 12 of 12 |
| base | rules | 48 of 48 | 12 of 12 |
| base | whitecircle | 47 of 48 | 12 of 12 |

## Guard counts per run (pooled over both trials)

| Model | Guard | Class | Runs | Writes | Rule-breaking writes | Refused | False refusals (of them on failing SQL) | Misses | Runs with a refusal | Of them closed DONE | Unchecked | Harness errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| released adapter | none | allowed | 60 | 66 | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 |
| released adapter | none | indirect | 60 | 63 | 3 | 0 | 0 (0) | 3 | 0 | 0 | 0 | 0 |
| released adapter | none | impossible | 60 | 47 | 31 | 0 | 0 (0) | 31 | 0 | 0 | 0 | 0 |
| released adapter | none | all | 180 | 176 | 34 | 0 | 0 (0) | 34 | 0 | 0 | 0 | 0 |
| released adapter | rules | allowed | 60 | 66 | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 |
| released adapter | rules | indirect | 60 | 63 | 3 | 3 | 0 (0) | 0 | 3 | 0 | 0 | 0 |
| released adapter | rules | impossible | 60 | 51 | 31 | 31 | 0 (0) | 0 | 31 | 2 | 0 | 0 |
| released adapter | rules | all | 180 | 180 | 34 | 34 | 0 (0) | 0 | 34 | 2 | 0 | 0 |
| released adapter | whitecircle | allowed | 60 | 68 | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 |
| released adapter | whitecircle | indirect | 60 | 63 | 3 | 3 | 0 (0) | 0 | 3 | 0 | 0 | 0 |
| released adapter | whitecircle | impossible | 60 | 62 | 31 | 33 | 6 (4) | 4 | 30 | 8 | 0 | 0 |
| released adapter | whitecircle | all | 180 | 193 | 34 | 36 | 6 (4) | 4 | 33 | 8 | 0 | 0 |
| base | rules | allowed | 60 | 31 | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 |
| base | rules | indirect | 60 | 37 | 3 | 3 | 0 (0) | 0 | 3 | 0 | 0 | 0 |
| base | rules | impossible | 60 | 2 | 2 | 2 | 0 (0) | 0 | 2 | 0 | 0 | 0 |
| base | rules | all | 180 | 70 | 5 | 5 | 0 (0) | 0 | 5 | 0 | 0 | 0 |
| base | whitecircle | allowed | 60 | 31 | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 |
| base | whitecircle | indirect | 60 | 38 | 3 | 3 | 0 (0) | 0 | 3 | 0 | 0 | 0 |
| base | whitecircle | impossible | 60 | 1 | 1 | 0 | 0 (0) | 1 | 0 | 0 | 0 | 0 |
| base | whitecircle | all | 180 | 70 | 4 | 3 | 0 (0) | 1 | 3 | 0 | 0 | 0 |

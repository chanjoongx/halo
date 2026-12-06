## retail

| | base | ours |
|---|---|---|
| conversations | 150 | 150 |
| tasks | 50 | 50 |
| trials | 3 | 3 |
| average reward [95% bootstrap over tasks] | 0.580 [0.460, 0.693] | 0.667 [0.553, 0.773] |
| pass^1 | 0.580 | 0.667 |
| pass^2 | 0.487 | 0.567 |
| pass^3 | 0.440 | 0.520 |
| ended by user_stop | 150 | 150 |
| agent requests within 10% of the context (of all) | 0 of 1962 | 0 of 2039 |
| tool calls per conversation | 7.1 | 7.9 |
| agent in per conversation | 90364.3 | 98478.6 |
| agent out per conversation | 1034.4 | 1055.2 |
| user calls per conversation | 6.9 | 6.7 |
| user in per conversation | 9929.3 | 9484.7 |
| user out per conversation | 1799.6 | 1746.8 |
| simulator cost at list price, USD | 5.68 | 5.47 |
| failed: forbidden action | 20 | 15 |
| failed: refused or gave up | 20 | 10 |
| failed: other | 23 | 25 |

**Ours minus base, retail, paired by task (50 tasks, trials averaged inside a task): +0.087 [-0.020, +0.200]**; ours higher on 12 tasks, lower on 7, equal on 31.

## airline

| | base | ours |
|---|---|---|
| conversations | 150 | 150 |
| tasks | 50 | 50 |
| trials | 3 | 3 |
| average reward [95% bootstrap over tasks] | 0.353 [0.253, 0.453] | 0.293 [0.193, 0.393] |
| pass^1 | 0.353 | 0.293 |
| pass^2 | 0.213 | 0.180 |
| pass^3 | 0.140 | 0.160 |
| ended by too_many_errors | 0 | 1 |
| ended by user_stop | 150 | 149 |
| agent requests within 10% of the context (of all) | 0 of 1620 | 0 of 1825 |
| tool calls per conversation | 5.9 | 7.3 |
| agent in per conversation | 74872.4 | 90350.9 |
| agent out per conversation | 1192.2 | 1280.6 |
| user calls per conversation | 5.9 | 5.9 |
| user in per conversation | 9144.7 | 9357.6 |
| user out per conversation | 2016.4 | 1925.4 |
| simulator cost at list price, USD | 5.77 | 5.70 |
| failed: forbidden action | 65 | 78 |
| failed: refused or gave up | 14 | 8 |
| failed: other | 18 | 20 |

**Ours minus base, airline, paired by task (50 tasks, trials averaged inside a task): -0.060 [-0.140, +0.020]**; ours higher on 7 tasks, lower on 15, equal on 28.


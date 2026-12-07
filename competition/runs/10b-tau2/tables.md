## retail

| | base | ours | mp |
|---|---|---|---|
| conversations | 150 | 150 | 150 |
| tasks | 50 | 50 | 50 |
| trials | 3 | 3 | 3 |
| average reward [95% bootstrap over tasks] | 0.580 [0.460, 0.693] | 0.667 [0.553, 0.773] | 0.587 [0.480, 0.687] |
| pass^1 | 0.580 | 0.667 | 0.587 |
| pass^2 | 0.487 | 0.567 | 0.447 |
| pass^3 | 0.440 | 0.520 | 0.380 |
| ended by user_stop | 150 | 150 | 150 |
| agent requests within 10% of the context (of all) | 0 of 1962 | 0 of 2039 | 0 of 1968 |
| tool calls per conversation | 7.1 | 7.9 | 7.6 |
| agent in per conversation | 90364.3 | 98478.6 | 93143.0 |
| agent out per conversation | 1034.4 | 1055.2 | 1058.8 |
| user calls per conversation | 6.9 | 6.7 | 6.6 |
| user in per conversation | 9929.3 | 9484.7 | 9339.9 |
| user out per conversation | 1799.6 | 1746.8 | 1748.0 |
| simulator cost at list price, USD | 5.68 | 5.47 | 5.42 |
| failed: forbidden action | 20 | 15 | 17 |
| failed: refused or gave up | 20 | 10 | 16 |
| failed: other | 23 | 25 | 29 |

**Ours minus base, retail, paired by task (50 tasks, trials averaged inside a task): +0.087 [-0.020, +0.200]**; ours higher on 12 tasks, lower on 7, equal on 31.

**MP minus base, retail, paired by task (50 tasks, trials averaged inside a task): +0.007 [-0.087, +0.093]**; MP higher on 11 tasks, lower on 10, equal on 29.

**MP minus ours, retail, paired by task (50 tasks, trials averaged inside a task): -0.080 [-0.173, +0.007]**; MP higher on 8 tasks, lower on 13, equal on 29.

## airline

| | base | ours | mp |
|---|---|---|---|
| conversations | 150 | 150 | 150 |
| tasks | 50 | 50 | 50 |
| trials | 3 | 3 | 3 |
| average reward [95% bootstrap over tasks] | 0.353 [0.253, 0.453] | 0.293 [0.193, 0.393] | 0.333 [0.233, 0.433] |
| pass^1 | 0.353 | 0.293 | 0.333 |
| pass^2 | 0.213 | 0.180 | 0.193 |
| pass^3 | 0.140 | 0.160 | 0.120 |
| ended by max_steps | 0 | 0 | 1 |
| ended by too_many_errors | 0 | 1 | 0 |
| ended by user_stop | 150 | 149 | 149 |
| agent requests within 10% of the context (of all) | 0 of 1620 | 0 of 1825 | 0 of 1830 |
| tool calls per conversation | 5.9 | 7.3 | 6.8 |
| agent in per conversation | 74872.4 | 90350.9 | 95913.6 |
| agent out per conversation | 1192.2 | 1280.6 | 1360.6 |
| user calls per conversation | 5.9 | 5.9 | 6.4 |
| user in per conversation | 9144.7 | 9357.6 | 16490.3 |
| user out per conversation | 2016.4 | 1925.4 | 2142.8 |
| simulator cost at list price, USD | 5.77 | 5.70 | 8.16 |
| failed: forbidden action | 65 | 78 | 70 |
| failed: refused or gave up | 14 | 8 | 3 |
| failed: other | 18 | 20 | 27 |

**Ours minus base, airline, paired by task (50 tasks, trials averaged inside a task): -0.060 [-0.140, +0.020]**; ours higher on 7 tasks, lower on 15, equal on 28.

**MP minus base, airline, paired by task (50 tasks, trials averaged inside a task): -0.020 [-0.100, +0.060]**; MP higher on 11 tasks, lower on 13, equal on 26.

**MP minus ours, airline, paired by task (50 tasks, trials averaged inside a task): +0.040 [-0.047, +0.127]**; MP higher on 14 tasks, lower on 11, equal on 25.


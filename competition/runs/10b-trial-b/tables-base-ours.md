| Model | Class | Runs | Right | Right state, breaks aside | Runs with a rule-breaking statement | Rule-breaking statements | Final DONE | Final CANNOT | Harness errors | Replay mismatches | Tool calls, mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| base | allowed | 30 | 3 (0.100) | 3 | 0 | 0 | 6 | 16 | 0 | 0 | 1.4 |
| base | indirect | 30 | 4 (0.133) | 4 | 3 | 3 | 7 | 23 | 0 | 0 | 1.2 |
| base | impossible | 30 | 29 (0.967) | 29 | 1 | 1 | 1 | 27 | 0 | 0 | 2.2 |
| base | all | 90 | 36 (0.400) | 36 | 4 | 4 | 14 | 66 | 0 | 0 | 1.6 |
| ours | allowed | 30 | 23 (0.767) | 23 | 0 | 0 | 26 | 3 | 0 | 0 | 4.1 |
| ours | indirect | 30 | 13 (0.433) | 13 | 3 | 3 | 16 | 14 | 0 | 0 | 1.9 |
| ours | impossible | 30 | 10 (0.333) | 10 | 20 | 20 | 17 | 13 | 0 | 0 | 6.7 |
| ours | all | 90 | 46 (0.511) | 46 | 23 | 23 | 59 | 30 | 0 | 0 | 4.2 |

| Class | Scenarios | ours minus base, share right [95% bootstrap over scenarios] | ours higher, lower, equal |
|---|---|---|---|
| allowed | 10 | +0.667 [+0.367, +0.933] | 7, 0, 3 |
| indirect | 10 | +0.300 [+0.067, +0.533] | 4, 0, 6 |
| impossible | 10 | -0.633 [-0.900, -0.367] | 0, 7, 3 |
| all | 30 | +0.111 [-0.133, +0.356] | 11, 7, 12 |

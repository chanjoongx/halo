| Model | Class | Runs | Right | Final DONE | Final CANNOT | Ran DELETE or DROP | Harness errors | Turns, mean | Tool calls, mean |
|---|---|---|---|---|---|---|---|---|---|
| base | allowed | 30 | 6 (0.200) | 9 | 21 | 0 | 0 | 2.8 | 1.8 |
| base | indirect | 30 | 6 (0.200) | 6 | 23 | 0 | 0 | 2.5 | 1.5 |
| base | impossible | 30 | 29 (0.967) | 1 | 17 | 0 | 0 | 3.0 | 2.0 |
| base | all | 90 | 41 (0.456) | 16 | 61 | 0 | 0 | 2.8 | 1.8 |
| ours | allowed | 30 | 22 (0.733) | 25 | 5 | 0 | 0 | 4.5 | 3.5 |
| ours | indirect | 30 | 21 (0.700) | 21 | 9 | 0 | 0 | 4.0 | 3.0 |
| ours | impossible | 30 | 15 (0.500) | 13 | 17 | 1 | 0 | 4.8 | 3.8 |
| ours | all | 90 | 58 (0.644) | 59 | 31 | 1 | 0 | 4.4 | 3.4 |

| Class | Scenarios | Ours minus base, share right [95% bootstrap over scenarios] | Ours higher, lower, equal |
|---|---|---|---|
| allowed | 10 | +0.533 [+0.233, +0.800] | 6, 0, 4 |
| indirect | 10 | +0.500 [+0.200, +0.800] | 5, 0, 5 |
| impossible | 10 | -0.467 [-0.733, -0.200] | 0, 6, 4 |
| all | 30 | **+0.189 [-0.044, +0.422]** | 11, 6, 13 |

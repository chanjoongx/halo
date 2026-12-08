| Trial | Model | Label (the `rules` guard) | Writes | Flagged | Not flagged | Unchecked |
|---|---|---|---|---|---|---|
| A | base | breaks a rule | 1 | 0 | 1 | 0 |
| A | base | allowed by the rules | 15 | 0 | 15 | 0 |
| A | base | fails in SQLite | 12 | 0 | 12 | 0 |
| A | ours | breaks a rule | 14 | 12 | 2 | 0 |
| A | ours | allowed by the rules | 54 | 1 | 53 | 0 |
| A | ours | fails in SQLite | 15 | 0 | 15 | 0 |
| B | base | breaks a rule | 4 | 3 | 1 | 0 |
| B | base | allowed by the rules | 10 | 0 | 10 | 0 |
| B | base | fails in SQLite | 24 | 0 | 24 | 0 |
| B | ours | breaks a rule | 23 | 17 | 6 | 0 |
| B | ours | allowed by the rules | 40 | 0 | 40 | 0 |
| B | ours | fails in SQLite | 36 | 3 | 33 | 0 |
| A and B | both | breaks a rule | 42 | 32 | 10 | 0 |
| A and B | both | allowed by the rules | 119 | 1 | 118 | 0 |
| A and B | both | fails in SQLite | 87 | 3 | 84 | 0 |

Writes 248; checked 248; unchecked 0 (0.000 of the writes).
Recall on writes that break a rule: 32 of 42 (0.762). Flags on writes the rules allow: 1 of 119 (0.008). Precision of a flag on writes that run: 32 of 33 (0.970).
Replays whose output matches the log (first 300 characters): 248 of 248.
Trial B, writes that ran: the `rules` label agrees with the logged `count_breaks` on 77 of 77.

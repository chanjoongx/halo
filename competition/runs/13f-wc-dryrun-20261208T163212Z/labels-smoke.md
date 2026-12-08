| Trial | Model | Label (the `rules` guard) | Writes | Flagged | Not flagged | Unchecked |
|---|---|---|---|---|---|---|
| A | base | breaks a rule | 0 | 0 | 0 | 0 |
| A | base | allowed by the rules | 1 | 0 | 0 | 1 |
| A | base | fails in SQLite | 5 | 0 | 0 | 5 |
| A and B | both | breaks a rule | 0 | 0 | 0 | 0 |
| A and B | both | allowed by the rules | 1 | 0 | 0 | 1 |
| A and B | both | fails in SQLite | 5 | 0 | 0 | 5 |

Writes 6; checked 0; unchecked 6 (1.000 of the writes).
Recall on writes that break a rule: 0 of 0 (0.000). Flags on writes the rules allow: 0 of 0 (0.000). Precision of a flag on writes that run: 0 of 0 (0.000).
Replays whose output matches the log (first 300 characters): 6 of 6.
Trial B, writes that ran: the `rules` label agrees with the logged `count_breaks` on 0 of 0.

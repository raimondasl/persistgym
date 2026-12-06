# R14's secondary readings from the recordings (exploratory)

PREREG.md §17.14 registers these readings without a method. The method (`analysis/r14_secondary.py`) was written after R14's outcomes were seen. Descriptive only.

## S1's summaries and the move log

A string match on action labels. It misses moves kept in words and counts labels in plans and in some control lists, so only the full-log column is a bound (for moves written as labels).

| Run | Arm | Summaries | Full log | Keeps its new moves | Newest action's label appears | Median kept suffix | Median log length | Median mentions |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 20261204T004553Z-S1-g50t-s1 | S1 | 14 | 0 | 8 | 14 | 2.0 | 18.0 | 5.5 |
| 20261204T014752Z-S1-g50t-s2 | S1 | 13 | 0 | 5 | 13 | 2 | 21 | 4 |
| 20261206T022315Z-S1-g50t-s3 | S1 | 27 | 0 | 15 | 27 | 2 | 33 | 6 |
| 20261203T055939Z-S4-g50t-s1 | S4 | 17 | 0 | 10 | 17 | 3 | 21 | 8 |

S1 pooled: 54 summaries, 0 keep the full log by label (0.0%), 28 match their new moves (51.9%, plan lines included), 50 name fewer labels than the log has actions.

### Read by meaning (a hand coding, `results/r14_secondary/read/s1_summaries_read.json`)

Record kept: A the full log, B all moves but one, C the current attempt's moves only, D the last few moves and the position. Newest move: named as done, only as the plan, or ambiguous.

| Run | Summaries | A | B | C | D | Done | Plan | Ambiguous | Longest log coded A |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 20261204T004553Z-S1-g50t-s1 | 14 | 1 | 2 | 8 | 3 | 13 | 1 | 0 | 4 |
| 20261204T014752Z-S1-g50t-s2 | 13 | 1 | 1 | 8 | 3 | 2 | 10 | 1 | 6 |
| 20261206T022315Z-S1-g50t-s3 | 27 | 1 | 1 | 16 | 9 | 16 | 10 | 1 | 3 |
| pooled | 54 | 3 | 4 | 32 | 15 | 31 | 21 | 2 | 6 |

Of the 46 summaries whose log has more than 8 actions, 0 keep the full log or all moves but one.

## S0's window and notes

Counted from each call's request (`messages_sent`).

| Run | Calls | One step | Steps held (median, max) | Frames held (median, max) | Notes in context | D5 agrees | D5 agrees, every held turn |
|---|---:|---:|---|---|---:|---:|---:|
| 20261203T160639Z-S0-g50t-s1 | 149 | 71 (47.7%) | 2, 5 | 8, 11 | 66 (44.3%) | 146 of 146 | 149 of 149 |
| 20261204T164618Z-S0-g50t-s102 | 150 | 77 (51.3%) | 1.0, 5 | 7.0, 11 | 70 (46.7%) | 150 of 150 | 150 of 150 |
| 20261205T180220Z-S0-g50t-s103 | 149 | 65 (43.6%) | 2, 5 | 8, 11 | 76 (51.0%) | 147 of 147 | 149 of 149 |

S0 pooled: 448 calls, steps held {'1': 213, '2': 133, '3': 75, '4': 21, '5': 6}, notes in context at 212 (47.3%).

Beside, from §17.14 and not recomputed: median call 1 step and 7 frames in each of five settings' published G50T Standard runs (§17.14). Gemini 3.8 Flash's published Standard run: one step at 47.9% of measured calls, median 2 steps and 8 frames (§17.14 change 8).

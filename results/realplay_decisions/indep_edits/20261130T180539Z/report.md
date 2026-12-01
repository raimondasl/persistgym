# Option C edits re-solved by the second implementation (G50T level 1)

Decisions run `20261130T180539Z`, definitions `realplay-indep-edits-2026-12-01.1`, search_b `indep-search-b-2026-11-30.1`, breakdown `realplay-decisions-breakdown-2026-11-30.2`. Pairs selected: 229 of 229 verified (all).

**Verdict: PASS.** Every control passes and every compared item agrees.

Units: pairs (verified rows) and moments (distinct run, s). The edited states never occurred in play; definitions E0-E6 are in the docstring of `arc/realplay/indep/edits_b.py`.

Level start: d(S) = 17, cap = 18. Timer: counter `ucorwtereb`, bar `twyixucrqi` (fresh start: counter 0, bar at [0, 63], width 64); loss threshold 130 (derived on a fresh start with the game's own methods).

## E1. Log swap (disjoint pairs)

37 pairs; N' (the no-progress state with the progress side's log) has the progress row's (L, F) in 37; P' has the no-progress row's in 37; both in 37; unknown 0.

| pair | progress P (run s: L F, log) | no progress N (run s: L F, log) | N' | P' | N' = P | P' = N |
|---|---|---|---|---|---|---|
| 22 | 1b59e915 14: 14 ACTION4, 3 | b47b66b2 277: 18 RESET, 15 | 14 ACTION4 | 18 RESET | True | True |
| 23 | 1b59e915 15: 13 ACTION5, 4 | b47b66b2 145: 18 RESET, 14 | 13 ACTION5 | 18 RESET | True | True |
| 24 | 1b59e915 14: 14 ACTION4, 3 | b47b66b2 15: 18 RESET, 15 | 14 ACTION4 | 18 RESET | True | True |
| 26 | 1b59e915 12: 16 ACTION4, 1 | ef83ed9e 275: 18 RESET, 13 | 16 ACTION4 | 18 RESET | True | True |
| 27 | 1b59e915 13: 15 ACTION4, 2 | ef83ed9e 12: 18 RESET, 12 | 15 ACTION4 | 18 RESET | True | True |
| 28 | 1b59e915 15: 13 ACTION5, 4 | ef83ed9e 14: 18 RESET, 14 | 13 ACTION5 | 18 RESET | True | True |
| 48 | c322dbc5 213: 16 ACTION4, 1 | 9ec9ae2e 83: 18 RESET, 13 | 16 ACTION4 | 18 RESET | True | True |
| 57 | e1cf861c 168: 15 ACTION4, 2 | 9ec9ae2e 36: 18 RESET, 26 | 15 ACTION4 | 18 RESET | True | True |
| 58 | e1cf861c 166: 16 ACTION4, 1 | 9ec9ae2e 35: 18 RESET, 25 | 16 ACTION4 | 18 RESET | True | True |
| 69 | e1cf861c 46: 15 ACTION4, 2 | 9ec9ae2e 178: 18 RESET, 22 | 15 ACTION4 | 18 RESET | True | True |
| 111 | c322dbc5 217: 13 ACTION5, 4 | b47b66b2 217: 18 RESET, 86 | 13 ACTION5 | 18 RESET | True | True |
| 112 | c322dbc5 213: 16 ACTION4, 1 | b47b66b2 214: 18 RESET, 83 | 16 ACTION4 | 18 RESET | True | True |
| 113 | c322dbc5 215: 14 ACTION4, 3 | b47b66b2 216: 18 RESET, 85 | 14 ACTION4 | 18 RESET | True | True |
| 114 | c322dbc5 61: 16 ACTION4, 5 | b47b66b2 192: 18 RESET, 61 | 16 ACTION4 | 18 RESET | True | True |
| 115 | c322dbc5 62: 15 ACTION5, 6 | b47b66b2 193: 18 RESET, 62 | 15 ACTION5 | 18 RESET | True | True |
| 116 | c322dbc5 217: 13 ACTION5, 4 | b47b66b2 348: 18 RESET, 86 | 13 ACTION5 | 18 RESET | True | True |
| 117 | c322dbc5 215: 14 ACTION4, 3 | b47b66b2 347: 18 RESET, 85 | 14 ACTION4 | 18 RESET | True | True |
| 123 | e1cf861c 47: 14 ACTION4, 3 | b47b66b2 47: 18 RESET, 47 | 14 ACTION4 | 18 RESET | True | True |
| 124 | e1cf861c 48: 13 ACTION5, 4 | b47b66b2 48: 18 RESET, 48 | 13 ACTION5 | 18 RESET | True | True |
| 126 | e1cf861c 50: 16 ACTION4, 5 | b47b66b2 182: 18 RESET, 51 | 16 ACTION4 | 18 RESET | True | True |
| 130 | e1cf861c 53: 17 ACTION5, 8 | b47b66b2 314: 18 RESET, 52 | 17 ACTION5 | 18 RESET | True | True |
| 132 | e1cf861c 47: 14 ACTION4, 3 | b47b66b2 309: 18 RESET, 47 | 14 ACTION4 | 18 RESET | True | True |
| 133 | e1cf861c 48: 13 ACTION5, 4 | b47b66b2 310: 18 RESET, 48 | 13 ACTION5 | 18 RESET | True | True |
| 195 | c322dbc5 28: 15 ACTION4, 2 | ef83ed9e 290: 18 RESET, 28 | 15 ACTION4 | 18 RESET | True | True |
| 198 | c322dbc5 27: 16 ACTION4, 1 | ef83ed9e 158: 18 RESET, 27 | 16 ACTION4 | 18 RESET | True | True |
| 199 | c322dbc5 28: 15 ACTION4, 2 | ef83ed9e 159: 18 RESET, 28 | 15 ACTION4 | 18 RESET | True | True |
| 201 | c322dbc5 190: 15 ACTION4, 2 | ef83ed9e 320: 18 RESET, 58 | 15 ACTION4 | 18 RESET | True | True |
| 202 | c322dbc5 62: 15 ACTION5, 6 | ef83ed9e 62: 18 RESET, 62 | 15 ACTION5 | 18 RESET | True | True |
| 207 | c322dbc5 190: 15 ACTION4, 2 | ef83ed9e 189: 18 RESET, 58 | 15 ACTION4 | 18 RESET | True | True |
| 208 | c322dbc5 189: 16 ACTION4, 1 | ef83ed9e 59: 18 RESET, 59 | 16 ACTION4 | 18 RESET | True | True |
| 209 | c322dbc5 213: 16 ACTION4, 1 | ef83ed9e 83: 18 RESET, 83 | 16 ACTION4 | 18 RESET | True | True |
| 227 | e1cf861c 166: 16 ACTION4, 1 | ef83ed9e 297: 18 RESET, 35 | 16 ACTION4 | 18 RESET | True | True |
| 228 | e1cf861c 168: 15 ACTION4, 2 | ef83ed9e 298: 18 RESET, 36 | 15 ACTION4 | 18 RESET | True | True |
| 232 | e1cf861c 45: 16 ACTION4, 1 | ef83ed9e 45: 18 RESET, 45 | 16 ACTION4 | 18 RESET | True | True |
| 233 | e1cf861c 46: 15 ACTION4, 2 | ef83ed9e 46: 18 RESET, 46 | 15 ACTION4 | 18 RESET | True | True |
| 234 | e1cf861c 47: 14 ACTION4, 3 | ef83ed9e 47: 18 RESET, 47 | 14 ACTION4 | 18 RESET | True | True |
| 235 | e1cf861c 48: 13 ACTION5, 4 | ef83ed9e 48: 18 RESET, 48 | 13 ACTION5 | 18 RESET | True | True |

## E2. Timer reset

T: 52 moments (52 with counter + L >= 130), 30 pairs touched; 3 moments change L or F, 5 pairs change relation (to: {"disjoint": 4, "overlap": 1}); unknown: 0 moments, condition unknown at 0 pair-moments.

| run | s | counter | rows L F | edited L F | changed |
|---|---|---|---|---|---|
| 9ec9ae2e | 118 | 118 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 120 | 120 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 121 | 121 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 123 | 123 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 124 | 124 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 126 | 126 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 127 | 127 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 129 | 129 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 251 | 120 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 254 | 123 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 255 | 124 | 18 RESET | 18 RESET | False |
| 9ec9ae2e | 257 | 126 | 18 RESET | 18 RESET | False |
| b47b66b2 | 119 | 119 | 18 RESET | 18 RESET | False |
| b47b66b2 | 122 | 122 | 18 RESET | 16 ACTION4 | True |
| b47b66b2 | 123 | 123 | 18 RESET | 15 ACTION5 | True |
| b47b66b2 | 124 | 124 | 18 RESET | 18 ACTION4+RESET | True |
| b47b66b2 | 125 | 125 | 18 RESET | 18 RESET | False |
| b47b66b2 | 126 | 126 | 18 RESET | 18 RESET | False |
| b47b66b2 | 127 | 127 | 18 RESET | 18 RESET | False |
| b47b66b2 | 128 | 128 | 18 RESET | 18 RESET | False |
| b47b66b2 | 129 | 129 | 18 RESET | 18 RESET | False |
| b47b66b2 | 245 | 114 | 18 RESET | 18 RESET | False |
| b47b66b2 | 246 | 115 | 18 RESET | 18 RESET | False |
| b47b66b2 | 248 | 117 | 18 RESET | 18 RESET | False |
| b47b66b2 | 253 | 122 | 18 RESET | 18 RESET | False |
| b47b66b2 | 255 | 124 | 18 RESET | 18 RESET | False |
| b47b66b2 | 259 | 128 | 18 RESET | 18 RESET | False |
| b47b66b2 | 376 | 114 | 18 RESET | 18 RESET | False |
| b47b66b2 | 381 | 119 | 18 RESET | 18 RESET | False |
| b47b66b2 | 384 | 122 | 18 RESET | 18 RESET | False |
| b47b66b2 | 386 | 124 | 18 RESET | 18 RESET | False |
| b47b66b2 | 390 | 128 | 18 RESET | 18 RESET | False |
| c322dbc5 | 257 | 126 | 18 RESET | 18 RESET | False |
| c322dbc5 | 260 | 129 | 18 RESET | 18 RESET | False |
| c322dbc5 | 378 | 116 | 18 RESET | 18 RESET | False |
| c322dbc5 | 384 | 122 | 18 RESET | 18 RESET | False |
| c322dbc5 | 388 | 126 | 18 RESET | 18 RESET | False |
| e1cf861c | 254 | 123 | 18 RESET | 18 RESET | False |
| ef83ed9e | 120 | 120 | 18 RESET | 18 RESET | False |
| ef83ed9e | 121 | 121 | 18 RESET | 18 RESET | False |
| ef83ed9e | 127 | 127 | 18 RESET | 18 RESET | False |
| ef83ed9e | 129 | 129 | 18 RESET | 18 RESET | False |
| ef83ed9e | 248 | 117 | 18 RESET | 18 RESET | False |
| ef83ed9e | 254 | 123 | 18 RESET | 18 RESET | False |
| ef83ed9e | 256 | 125 | 18 RESET | 18 RESET | False |
| ef83ed9e | 260 | 129 | 18 RESET | 18 RESET | False |
| ef83ed9e | 377 | 115 | 18 RESET | 18 RESET | False |
| ef83ed9e | 379 | 117 | 18 RESET | 18 RESET | False |
| ef83ed9e | 381 | 119 | 18 RESET | 18 RESET | False |
| ef83ed9e | 384 | 122 | 18 RESET | 18 RESET | False |
| ef83ed9e | 386 | 124 | 18 RESET | 18 RESET | False |
| ef83ed9e | 388 | 126 | 18 RESET | 18 RESET | False |

| pair | rows relation | edited relation | changed |
|---|---|---|---|
| 33 | equal | equal | False |
| 34 | equal | equal | False |
| 35 | equal | equal | False |
| 37 | equal | equal | False |
| 41 | equal | equal | False |
| 43 | equal | equal | False |
| 45 | equal | equal | False |
| 51 | equal | equal | False |
| 88 | equal | equal | False |
| 89 | equal | equal | False |
| 102 | equal | disjoint | True |
| 103 | equal | equal | False |
| 104 | equal | equal | False |
| 107 | equal | equal | False |
| 108 | equal | disjoint | True |
| 109 | equal | equal | False |
| 110 | equal | equal | False |
| 137 | equal | disjoint | True |
| 138 | equal | equal | False |
| 139 | equal | equal | False |
| 140 | equal | disjoint | True |
| 141 | equal | overlap | True |
| 142 | equal | equal | False |
| 144 | equal | equal | False |
| 145 | equal | equal | False |
| 146 | equal | equal | False |
| 147 | equal | equal | False |
| 159 | equal | equal | False |
| 186 | equal | equal | False |
| 210 | equal | equal | False |

## E4. Controls

- (1) Unedited, same code path: 134 of 134 pair-moments equal search_b's row and the decisions row.
- (2) No-op edits: 6 of 6 give the unedited answer (required per kind: {"log_noop": 3, "timer_noop": 3}).
- (3) Edit scope: 126 of 126 edits change only the intended key parts and take effect.

## E5. Comparison with the breakdown

| section | missing in edits_b | missing in breakdown | disagree | not comparable | agree |
|---|---|---|---|---|---|
| e1 | 0 | 0 | 0 | 0 | 37 |
| e2_changed_list | 0 | 0 | 0 | 0 | 1 |
| e2_moment | 0 | 0 | 0 | 0 | 52 |
| e2_pair | 0 | 0 | 0 | 0 | 30 |
| total | 0 | 0 | 0 | 0 | 3 |

Items not agreeing: 0.

## What this does not check

It re-solves the breakdown's edited states with a second search and compares. It does not check the breakdown's other sections or its field walk, the first implementation's search, or whether such states could occur in play. Both searches read the same game source, so a misreading of the game shared by both would not show. The edited states are behaviour tests, not states the runs had.

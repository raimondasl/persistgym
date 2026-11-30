# Option C: does the hidden state change the best move? (G50T level 1)

Definitions `realplay-decisions-2026-11-30.2`, solver `realplay-solver-2026-11-30.1`. Pairs selected: 21-249. Budget per search: {'max_nodes': 200000, 'max_layer': 20000, 'max_seconds': None}.

Level-1 start: 17 actions, optimal first actions ['ACTION4']; cap on any remaining length 18.

## Pairs

| selected | in_cache | replayed_exactly | counted | shown | verified | decided |
|---|---|---|---|---|---|---|
| 229 | 229 | 229 | 229 | 229 | 229 | 229 |

## Relation of the two optimal first-action sets (verified pairs)

| harnesses | equal | overlap | disjoint | unknown |
|---|---|---|---|---|
| all | 183 | 9 | 37 | 0 |
| provider adapter+standard | 7 | 0 | 6 | 0 |
| standard+standard | 176 | 9 | 31 | 0 |

Disjoint: no move is optimal in both states (decision-relevant aliasing).

Optimal first-action sets over the verified pairs' moments: ACTION1+RESET: 4, ACTION4: 27, ACTION4+RESET: 5, ACTION5: 10, ACTION5+RESET: 18, RESET: 394.

## What memory could buy

At the 418 matched moments (occurrences): (a) the extra length, in the true state, of the best move that is optimal in the other state: 0: 356, 1: 37, 2: 9, 3: 8, 4: 5, 5: 3; (b) the regret of the best move safe in both, by sign: positive: 62, zero: 356.

Per verified pair, (b): 0: 192, 1: 37.

## The runs' own next actions (reported separately)

| asked | optimal | not_optimal | unknown | not_asked | extra |
|---|---|---|---|---|---|
| 417 | 15 | 402 | 0 | 1 | {'0': 15, '1': 397, '2': 1, '4': 4} |

## Matched steps, each (game, run, s) once (SPEC D13)

336 steps in 5 runs (418 occurrences). Lengths: {'13': 1, '14': 2, '15': 4, '16': 6, '17': 1, '18': 322}. Optimal sets: {'ACTION1+RESET': 4, 'ACTION4': 11, 'ACTION4+RESET': 3, 'ACTION5': 3, 'ACTION5+RESET': 17, 'RESET': 298}.

- Disjoint sets in at least one pair: 50; sets differ in at least one pair: 65; relation unknown in some pair: 0.
- (a) positive in at least one pair: 50; zero in every pair: 286; unknown: 0. Largest (a) per step: {'0': 286, '1': 37, '2': 6, '3': 4, '4': 2, '5': 1}.
- (b) positive in at least one pair: 50; zero in every pair: 286; unknown: 0.
- Next action: {'asked': 335, 'optimal': 10, 'not_optimal': 325, 'unknown': 0, 'not_asked': 1, 'extra': {'0': 10, '1': 322, '2': 1, '4': 2}}.
- Steps whose own values differ between occurrences: 0.

## Timeouts

0 searches stopped by a budget (0 roots, 0 moves), by reason {}. Values they touch are `unknown` above.

## Per pair

| pair | harnesses | relation | (b) | s | matched | L | optimal | (a) | next | next extra |
|---|---|---|---|---|---|---|---|---|---|---|
| 21 | provider adapter+standard | equal | 0 | 2 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 21 | provider adapter+standard | equal | 0 | 3 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 22 | provider adapter+standard | disjoint | 1 | 14 | False | 14 | ACTION4 | 4 | ACTION4 | 0 |
| 22 | provider adapter+standard | disjoint | 1 | 277 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 23 | provider adapter+standard | disjoint | 1 | 15 | False | 13 | ACTION5 | 5 | ACTION5 | 0 |
| 23 | provider adapter+standard | disjoint | 1 | 145 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 24 | provider adapter+standard | disjoint | 1 | 14 | False | 14 | ACTION4 | 4 | ACTION4 | 0 |
| 24 | provider adapter+standard | disjoint | 1 | 15 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 25 | standard+provider adapter | equal | 0 | 6 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 25 | standard+provider adapter | equal | 0 | 7 | False | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 26 | provider adapter+standard | disjoint | 1 | 12 | False | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 26 | provider adapter+standard | disjoint | 1 | 275 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 27 | standard+provider adapter | disjoint | 1 | 12 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 27 | standard+provider adapter | disjoint | 1 | 13 | False | 15 | ACTION4 | 3 | ACTION4 | 0 |
| 28 | standard+provider adapter | disjoint | 1 | 14 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 28 | standard+provider adapter | disjoint | 1 | 15 | False | 13 | ACTION5 | 5 | ACTION5 | 0 |
| 29 | provider adapter+standard | equal | 0 | 6 | False | 18 | RESET | 0 | RESET | 0 |
| 29 | provider adapter+standard | equal | 0 | 269 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 30 | standard+standard | equal | 0 | 49 | True | 18 | ACTION5+RESET | 0 | ACTION1 | 1 |
| 30 | standard+standard | equal | 0 | 311 | True | 18 | ACTION5+RESET | 0 | ACTION1 | 1 |
| 31 | standard+standard | equal | 0 | 50 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 31 | standard+standard | equal | 0 | 312 | True | 18 | ACTION5+RESET | 0 | ACTION1 | 1 |
| 32 | standard+standard | equal | 0 | 32 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 32 | standard+standard | equal | 0 | 164 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 33 | standard+standard | equal | 0 | 123 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 33 | standard+standard | equal | 0 | 254 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 34 | standard+standard | equal | 0 | 124 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 34 | standard+standard | equal | 0 | 255 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 35 | standard+standard | equal | 0 | 126 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 35 | standard+standard | equal | 0 | 257 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 36 | standard+standard | equal | 0 | 97 | False | 18 | RESET | 0 | ACTION4 | 1 |
| 36 | standard+standard | equal | 0 | 227 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 37 | standard+standard | equal | 0 | 121 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 37 | standard+standard | equal | 0 | 251 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 38 | standard+standard | equal | 0 | 156 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 38 | standard+standard | equal | 0 | 286 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 39 | provider adapter+standard | equal | 0 | 14 | False | 18 | RESET | 0 | RESET | 0 |
| 39 | provider adapter+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 40 | standard+standard | equal | 0 | 83 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 40 | standard+standard | equal | 0 | 214 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 41 | standard+standard | equal | 0 | 118 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 41 | standard+standard | equal | 0 | 119 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 42 | standard+standard | equal | 0 | 4 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 42 | standard+standard | equal | 0 | 5 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 43 | standard+standard | equal | 0 | 127 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 43 | standard+standard | equal | 0 | 388 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 44 | standard+standard | equal | 0 | 205 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 44 | standard+standard | equal | 0 | 337 | False | 18 | RESET | 0 | ACTION4 | 1 |
| 45 | standard+standard | equal | 0 | 129 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 45 | standard+standard | equal | 0 | 260 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 46 | standard+standard | equal | 0 | 165 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 46 | standard+standard | equal | 0 | 296 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 47 | standard+standard | equal | 0 | 204 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 47 | standard+standard | equal | 0 | 335 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 48 | standard+standard | disjoint | 1 | 83 | True | 18 | RESET | 1 | ACTION1 | 1 |
| 48 | standard+standard | disjoint | 1 | 213 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 49 | standard+standard | equal | 0 | 230 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 49 | standard+standard | equal | 0 | 360 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 50 | standard+standard | overlap | 0 | 90 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 50 | standard+standard | overlap | 0 | 91 | True | 18 | ACTION1+RESET | 0 | ACTION2 | 1 |
| 51 | standard+standard | equal | 0 | 257 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 51 | standard+standard | equal | 0 | 257 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 52 | standard+standard | equal | 0 | 161 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 52 | standard+standard | equal | 0 | 162 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 53 | standard+standard | equal | 0 | 75 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 53 | standard+standard | equal | 0 | 205 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 54 | standard+standard | equal | 0 | 15 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 54 | standard+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 55 | standard+standard | equal | 0 | 16 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 55 | standard+standard | equal | 0 | 278 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 56 | standard+standard | overlap | 0 | 71 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 56 | standard+standard | overlap | 0 | 333 | True | 18 | ACTION4+RESET | 0 | ACTION4 | 0 |
| 57 | standard+standard | disjoint | 1 | 36 | True | 18 | RESET | 1 | ACTION1 | 1 |
| 57 | standard+standard | disjoint | 1 | 168 | False | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 58 | standard+standard | disjoint | 1 | 35 | False | 18 | RESET | 1 | ACTION4 | 1 |
| 58 | standard+standard | disjoint | 1 | 166 | True | 16 | ACTION4 | 2 | ACTION2 | 1 |
| 59 | standard+standard | equal | 0 | 139 | True | 18 | ACTION5+RESET | 0 | ACTION1 | 1 |
| 59 | standard+standard | equal | 0 | 270 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 60 | standard+standard | equal | 0 | 170 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 60 | standard+standard | equal | 0 | 301 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 61 | standard+standard | equal | 0 | 19 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 61 | standard+standard | equal | 0 | 149 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 62 | standard+standard | equal | 0 | 202 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 62 | standard+standard | equal | 0 | 332 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 63 | standard+standard | equal | 0 | 281 | False | 18 | RESET | 0 | ACTION3 | 1 |
| 63 | standard+standard | equal | 0 | 371 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 64 | standard+standard | equal | 0 | 284 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 64 | standard+standard | equal | 0 | 374 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 65 | standard+standard | equal | 0 | 19 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 65 | standard+standard | equal | 0 | 19 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 66 | standard+standard | equal | 0 | 20 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 66 | standard+standard | equal | 0 | 20 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 67 | standard+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 67 | standard+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 68 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 68 | standard+standard | equal | 0 | 165 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 69 | standard+standard | disjoint | 1 | 46 | True | 15 | ACTION4 | 3 | ACTION4 | 0 |
| 69 | standard+standard | disjoint | 1 | 178 | True | 18 | RESET | 1 | ACTION2 | 1 |
| 70 | standard+standard | equal | 0 | 145 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 70 | standard+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 71 | standard+standard | equal | 0 | 13 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 71 | standard+standard | equal | 0 | 275 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 72 | standard+standard | equal | 0 | 98 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 72 | standard+standard | equal | 0 | 361 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 73 | standard+standard | equal | 0 | 35 | False | 18 | RESET | 0 | ACTION4 | 1 |
| 73 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 74 | standard+standard | equal | 0 | 36 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 74 | standard+standard | equal | 0 | 298 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 75 | standard+standard | equal | 0 | 110 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 75 | standard+standard | equal | 0 | 372 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 76 | standard+standard | equal | 0 | 19 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 76 | standard+standard | equal | 0 | 280 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 77 | standard+standard | equal | 0 | 39 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 77 | standard+standard | equal | 0 | 300 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 78 | standard+standard | equal | 0 | 12 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 78 | standard+standard | equal | 0 | 144 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 79 | standard+standard | equal | 0 | 171 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 79 | standard+standard | equal | 0 | 303 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 80 | standard+standard | equal | 0 | 173 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 80 | standard+standard | equal | 0 | 305 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 81 | standard+standard | equal | 0 | 67 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 81 | standard+standard | equal | 0 | 198 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 82 | standard+standard | equal | 0 | 15 | False | 18 | RESET | 0 | ACTION4 | 1 |
| 82 | standard+standard | equal | 0 | 145 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 83 | standard+standard | equal | 0 | 152 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 83 | standard+standard | equal | 0 | 282 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 84 | standard+standard | equal | 0 | 171 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 84 | standard+standard | equal | 0 | 172 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 85 | standard+standard | equal | 0 | 173 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 85 | standard+standard | equal | 0 | 174 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 86 | standard+standard | equal | 0 | 179 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 86 | standard+standard | equal | 0 | 180 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 87 | standard+standard | equal | 0 | 83 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 87 | standard+standard | equal | 0 | 83 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 88 | standard+standard | equal | 0 | 120 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 88 | standard+standard | equal | 0 | 120 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 89 | standard+standard | equal | 0 | 121 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 89 | standard+standard | equal | 0 | 121 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 90 | standard+standard | equal | 0 | 157 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 90 | standard+standard | equal | 0 | 157 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 91 | standard+standard | equal | 0 | 53 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 91 | standard+standard | equal | 0 | 183 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 92 | standard+standard | equal | 0 | 99 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 92 | standard+standard | equal | 0 | 229 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 93 | standard+standard | equal | 0 | 146 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 93 | standard+standard | equal | 0 | 276 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 94 | standard+standard | equal | 0 | 46 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 94 | standard+standard | equal | 0 | 178 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 95 | standard+standard | equal | 0 | 147 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 95 | standard+standard | equal | 0 | 279 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 96 | provider adapter+standard | equal | 0 | 14 | False | 18 | RESET | 0 | RESET | 0 |
| 96 | provider adapter+standard | equal | 0 | 15 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 97 | provider adapter+standard | equal | 0 | 14 | False | 18 | RESET | 0 | RESET | 0 |
| 97 | provider adapter+standard | equal | 0 | 277 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 98 | standard+provider adapter | equal | 0 | 12 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 98 | standard+provider adapter | equal | 0 | 13 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 99 | standard+standard | equal | 0 | 17 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 99 | standard+standard | equal | 0 | 279 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 100 | standard+standard | equal | 0 | 38 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 100 | standard+standard | equal | 0 | 300 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 101 | standard+standard | equal | 0 | 41 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 101 | standard+standard | equal | 0 | 303 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 102 | standard+standard | equal | 0 | 123 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 102 | standard+standard | equal | 0 | 384 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 103 | standard+standard | equal | 0 | 125 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 103 | standard+standard | equal | 0 | 386 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 104 | standard+standard | equal | 0 | 129 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 104 | standard+standard | equal | 0 | 390 | True | 18 | RESET | 0 | None | None |
| 105 | standard+standard | equal | 0 | 216 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 105 | standard+standard | equal | 0 | 347 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 106 | standard+standard | equal | 0 | 232 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 106 | standard+standard | equal | 0 | 363 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 107 | standard+standard | equal | 0 | 245 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 107 | standard+standard | equal | 0 | 376 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 108 | standard+standard | equal | 0 | 123 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 108 | standard+standard | equal | 0 | 253 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 109 | standard+standard | equal | 0 | 125 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 109 | standard+standard | equal | 0 | 255 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 110 | standard+standard | equal | 0 | 129 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 110 | standard+standard | equal | 0 | 259 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 111 | standard+standard | disjoint | 1 | 217 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 111 | standard+standard | disjoint | 1 | 217 | False | 13 | ACTION5 | 5 | ACTION2 | 1 |
| 112 | standard+standard | disjoint | 1 | 213 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 112 | standard+standard | disjoint | 1 | 214 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 113 | standard+standard | disjoint | 1 | 215 | True | 14 | ACTION4 | 4 | ACTION2 | 1 |
| 113 | standard+standard | disjoint | 1 | 216 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 114 | standard+standard | disjoint | 1 | 61 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 114 | standard+standard | disjoint | 1 | 192 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 115 | standard+standard | disjoint | 1 | 62 | True | 15 | ACTION5 | 3 | ACTION2 | 1 |
| 115 | standard+standard | disjoint | 1 | 193 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 116 | standard+standard | disjoint | 1 | 217 | False | 13 | ACTION5 | 5 | ACTION2 | 1 |
| 116 | standard+standard | disjoint | 1 | 348 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 117 | standard+standard | disjoint | 1 | 215 | True | 14 | ACTION4 | 4 | ACTION2 | 1 |
| 117 | standard+standard | disjoint | 1 | 347 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 118 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 118 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 119 | standard+standard | overlap | 0 | 35 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 119 | standard+standard | overlap | 0 | 296 | True | 18 | ACTION4+RESET | 0 | ACTION3 | 1 |
| 120 | standard+standard | equal | 0 | 54 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 120 | standard+standard | equal | 0 | 55 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 121 | standard+standard | equal | 0 | 56 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 121 | standard+standard | equal | 0 | 57 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 122 | standard+standard | equal | 0 | 296 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 122 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 123 | standard+standard | disjoint | 1 | 47 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 123 | standard+standard | disjoint | 1 | 47 | True | 14 | ACTION4 | 4 | ACTION4 | 0 |
| 124 | standard+standard | disjoint | 1 | 48 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 124 | standard+standard | disjoint | 1 | 48 | True | 13 | ACTION5 | 5 | ACTION2 | 1 |
| 125 | standard+standard | overlap | 0 | 296 | True | 18 | ACTION4+RESET | 0 | ACTION3 | 1 |
| 125 | standard+standard | overlap | 0 | 297 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 126 | standard+standard | disjoint | 1 | 50 | False | 16 | ACTION4 | 2 | ACTION3 | 3 |
| 126 | standard+standard | disjoint | 1 | 182 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 127 | standard+standard | overlap | 0 | 52 | True | 18 | ACTION4+RESET | 0 | ACTION4 | 0 |
| 127 | standard+standard | overlap | 0 | 184 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 128 | standard+standard | equal | 0 | 54 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 128 | standard+standard | equal | 0 | 186 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 129 | standard+standard | equal | 0 | 51 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 129 | standard+standard | equal | 0 | 312 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 130 | standard+standard | disjoint | 1 | 53 | True | 17 | ACTION5 | 1 | ACTION3 | 2 |
| 130 | standard+standard | disjoint | 1 | 314 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 131 | standard+standard | equal | 0 | 57 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 131 | standard+standard | equal | 0 | 318 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 132 | standard+standard | disjoint | 1 | 47 | True | 14 | ACTION4 | 4 | ACTION4 | 0 |
| 132 | standard+standard | disjoint | 1 | 309 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 133 | standard+standard | disjoint | 1 | 48 | True | 13 | ACTION5 | 5 | ACTION2 | 1 |
| 133 | standard+standard | disjoint | 1 | 310 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 134 | standard+standard | equal | 0 | 24 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 134 | standard+standard | equal | 0 | 286 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 135 | standard+standard | equal | 0 | 75 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 135 | standard+standard | equal | 0 | 337 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 136 | standard+standard | equal | 0 | 78 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 136 | standard+standard | equal | 0 | 340 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 137 | standard+standard | equal | 0 | 123 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 137 | standard+standard | equal | 0 | 384 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 138 | standard+standard | equal | 0 | 125 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 138 | standard+standard | equal | 0 | 386 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 139 | standard+standard | equal | 0 | 127 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 139 | standard+standard | equal | 0 | 388 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 140 | standard+standard | equal | 0 | 122 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 140 | standard+standard | equal | 0 | 254 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 141 | standard+standard | equal | 0 | 124 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 141 | standard+standard | equal | 0 | 256 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 142 | standard+standard | equal | 0 | 128 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 142 | standard+standard | equal | 0 | 260 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 143 | standard+standard | equal | 0 | 32 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 143 | standard+standard | equal | 0 | 163 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 144 | standard+standard | equal | 0 | 246 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 144 | standard+standard | equal | 0 | 377 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 145 | standard+standard | equal | 0 | 248 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 145 | standard+standard | equal | 0 | 379 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 146 | standard+standard | equal | 0 | 126 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 146 | standard+standard | equal | 0 | 127 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 147 | standard+standard | equal | 0 | 128 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 147 | standard+standard | equal | 0 | 129 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 148 | standard+standard | equal | 0 | 32 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 148 | standard+standard | equal | 0 | 32 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 149 | standard+standard | equal | 0 | 33 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 149 | standard+standard | equal | 0 | 33 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 150 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 150 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 151 | standard+standard | equal | 0 | 35 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 151 | standard+standard | equal | 0 | 35 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 152 | standard+standard | equal | 0 | 36 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 152 | standard+standard | equal | 0 | 36 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 153 | standard+standard | equal | 0 | 37 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 153 | standard+standard | equal | 0 | 37 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 154 | standard+standard | equal | 0 | 38 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 154 | standard+standard | equal | 0 | 38 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 155 | standard+standard | equal | 0 | 48 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 155 | standard+standard | equal | 0 | 48 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 156 | standard+standard | equal | 0 | 49 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 156 | standard+standard | equal | 0 | 49 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 157 | standard+standard | equal | 0 | 50 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 157 | standard+standard | equal | 0 | 50 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 158 | standard+standard | equal | 0 | 204 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 158 | standard+standard | equal | 0 | 204 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 159 | standard+standard | equal | 0 | 381 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 159 | standard+standard | equal | 0 | 381 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 160 | standard+standard | equal | 0 | 70 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 160 | standard+standard | equal | 0 | 201 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 161 | standard+standard | equal | 0 | 76 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 161 | standard+standard | equal | 0 | 207 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 162 | standard+standard | equal | 0 | 93 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 162 | standard+standard | equal | 0 | 224 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 163 | standard+standard | equal | 0 | 31 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 163 | standard+standard | equal | 0 | 293 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 164 | standard+standard | equal | 0 | 48 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 164 | standard+standard | equal | 0 | 310 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 165 | standard+standard | equal | 0 | 50 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 165 | standard+standard | equal | 0 | 312 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 166 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 166 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 167 | standard+standard | equal | 0 | 78 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 167 | standard+standard | equal | 0 | 341 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 168 | standard+standard | equal | 0 | 229 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 168 | standard+standard | equal | 0 | 361 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 169 | standard+standard | equal | 0 | 145 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 169 | standard+standard | equal | 0 | 276 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 170 | standard+standard | equal | 0 | 146 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 170 | standard+standard | equal | 0 | 277 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 171 | standard+standard | equal | 0 | 172 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 171 | standard+standard | equal | 0 | 302 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 172 | standard+standard | equal | 0 | 77 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 172 | standard+standard | equal | 0 | 339 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 173 | standard+standard | equal | 0 | 139 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 173 | standard+standard | equal | 0 | 361 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 174 | standard+standard | equal | 0 | 141 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 174 | standard+standard | equal | 0 | 363 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 175 | standard+standard | equal | 0 | 163 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 175 | standard+standard | equal | 0 | 384 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 176 | standard+standard | equal | 0 | 164 | True | 18 | ACTION5+RESET | 0 | ACTION5 | 0 |
| 176 | standard+standard | equal | 0 | 385 | True | 18 | ACTION5+RESET | 0 | ACTION4 | 1 |
| 177 | standard+standard | equal | 0 | 171 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 177 | standard+standard | equal | 0 | 302 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 178 | standard+standard | equal | 0 | 172 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 178 | standard+standard | equal | 0 | 303 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 179 | standard+standard | equal | 0 | 15 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 179 | standard+standard | equal | 0 | 145 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 180 | standard+standard | equal | 0 | 271 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 180 | standard+standard | equal | 0 | 360 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 181 | standard+standard | equal | 0 | 273 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 181 | standard+standard | equal | 0 | 362 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 182 | standard+standard | equal | 0 | 302 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 182 | standard+standard | equal | 0 | 303 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 183 | standard+standard | equal | 0 | 4 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 183 | standard+standard | equal | 0 | 5 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 184 | standard+standard | equal | 0 | 231 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 184 | standard+standard | equal | 0 | 232 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 185 | standard+standard | equal | 0 | 340 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 185 | standard+standard | equal | 0 | 341 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 186 | standard+standard | equal | 0 | 254 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 186 | standard+standard | equal | 0 | 384 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 187 | standard+standard | equal | 0 | 220 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 187 | standard+standard | equal | 0 | 351 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 188 | standard+standard | equal | 0 | 221 | False | 18 | RESET | 0 | ACTION5 | 1 |
| 188 | standard+standard | equal | 0 | 352 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 189 | standard+standard | equal | 0 | 179 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 189 | standard+standard | equal | 0 | 311 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 190 | standard+standard | equal | 0 | 183 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 190 | standard+standard | equal | 0 | 315 | True | 18 | RESET | 0 | ACTION5 | 1 |
| 191 | standard+standard | equal | 0 | 229 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 191 | standard+standard | equal | 0 | 361 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 192 | standard+standard | equal | 0 | 33 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 192 | standard+standard | equal | 0 | 294 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 193 | standard+standard | equal | 0 | 85 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 193 | standard+standard | equal | 0 | 346 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 194 | standard+standard | overlap | 0 | 58 | True | 18 | ACTION1+RESET | 0 | ACTION3 | 1 |
| 194 | standard+standard | overlap | 0 | 321 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 195 | standard+standard | disjoint | 1 | 28 | True | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 195 | standard+standard | disjoint | 1 | 290 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 196 | standard+standard | overlap | 0 | 105 | True | 18 | ACTION1+RESET | 0 | ACTION3 | 1 |
| 196 | standard+standard | overlap | 0 | 367 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 197 | standard+standard | equal | 0 | 107 | False | 18 | RESET | 0 | ACTION3 | 1 |
| 197 | standard+standard | equal | 0 | 368 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 198 | standard+standard | disjoint | 1 | 27 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 198 | standard+standard | disjoint | 1 | 158 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 199 | standard+standard | disjoint | 1 | 28 | True | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 199 | standard+standard | disjoint | 1 | 159 | True | 18 | RESET | 1 | ACTION2 | 1 |
| 200 | standard+standard | overlap | 0 | 29 | True | 18 | ACTION1+RESET | 0 | ACTION3 | 1 |
| 200 | standard+standard | overlap | 0 | 160 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 201 | standard+standard | disjoint | 1 | 190 | True | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 201 | standard+standard | disjoint | 1 | 320 | True | 18 | RESET | 1 | ACTION2 | 1 |
| 202 | standard+standard | disjoint | 1 | 62 | True | 15 | ACTION5 | 3 | ACTION2 | 1 |
| 202 | standard+standard | disjoint | 1 | 62 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 203 | standard+standard | equal | 0 | 271 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 203 | standard+standard | equal | 0 | 271 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 204 | standard+standard | equal | 0 | 272 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 204 | standard+standard | equal | 0 | 272 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 205 | standard+standard | equal | 0 | 359 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 205 | standard+standard | equal | 0 | 359 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 206 | standard+standard | equal | 0 | 169 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 206 | standard+standard | equal | 0 | 170 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 207 | standard+standard | disjoint | 1 | 189 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 207 | standard+standard | disjoint | 1 | 190 | True | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 208 | standard+standard | disjoint | 1 | 59 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 208 | standard+standard | disjoint | 1 | 189 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 209 | standard+standard | disjoint | 1 | 83 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 209 | standard+standard | disjoint | 1 | 213 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 210 | standard+standard | equal | 0 | 248 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 210 | standard+standard | equal | 0 | 378 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 211 | standard+standard | equal | 0 | 170 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 211 | standard+standard | equal | 0 | 301 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 212 | standard+standard | equal | 0 | 213 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 212 | standard+standard | equal | 0 | 344 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 213 | standard+standard | equal | 0 | 214 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 213 | standard+standard | equal | 0 | 345 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 214 | standard+standard | equal | 0 | 19 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 214 | standard+standard | equal | 0 | 280 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 215 | standard+standard | equal | 0 | 25 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 215 | standard+standard | equal | 0 | 286 | True | 18 | ACTION5+RESET | 0 | ACTION2 | 1 |
| 216 | standard+standard | equal | 0 | 12 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 216 | standard+standard | equal | 0 | 144 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 217 | standard+standard | equal | 0 | 14 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 217 | standard+standard | equal | 0 | 146 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 218 | standard+standard | equal | 0 | 86 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 218 | standard+standard | equal | 0 | 218 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 219 | standard+standard | equal | 0 | 150 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 219 | standard+standard | equal | 0 | 281 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 220 | standard+standard | equal | 0 | 151 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 220 | standard+standard | equal | 0 | 282 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 221 | standard+standard | equal | 0 | 19 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 221 | standard+standard | equal | 0 | 149 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 222 | standard+standard | equal | 0 | 71 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 222 | standard+standard | equal | 0 | 201 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 223 | standard+standard | equal | 0 | 17 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 223 | standard+standard | equal | 0 | 278 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 224 | standard+standard | equal | 0 | 19 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 224 | standard+standard | equal | 0 | 280 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 225 | standard+standard | equal | 0 | 148 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 225 | standard+standard | equal | 0 | 279 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 226 | standard+standard | equal | 0 | 149 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 226 | standard+standard | equal | 0 | 280 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 227 | standard+standard | disjoint | 1 | 166 | True | 16 | ACTION4 | 2 | ACTION2 | 1 |
| 227 | standard+standard | disjoint | 1 | 297 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 228 | standard+standard | disjoint | 1 | 168 | False | 15 | ACTION4 | 3 | ACTION2 | 4 |
| 228 | standard+standard | disjoint | 1 | 298 | True | 18 | RESET | 1 | ACTION2 | 1 |
| 229 | standard+standard | equal | 0 | 170 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 229 | standard+standard | equal | 0 | 300 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 230 | standard+standard | equal | 0 | 172 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 230 | standard+standard | equal | 0 | 302 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 231 | standard+standard | equal | 0 | 183 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 231 | standard+standard | equal | 0 | 184 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 232 | standard+standard | disjoint | 1 | 45 | True | 16 | ACTION4 | 2 | ACTION4 | 0 |
| 232 | standard+standard | disjoint | 1 | 45 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 233 | standard+standard | disjoint | 1 | 46 | True | 15 | ACTION4 | 3 | ACTION4 | 0 |
| 233 | standard+standard | disjoint | 1 | 46 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 234 | standard+standard | disjoint | 1 | 47 | True | 14 | ACTION4 | 4 | ACTION4 | 0 |
| 234 | standard+standard | disjoint | 1 | 47 | True | 18 | RESET | 1 | ACTION4 | 1 |
| 235 | standard+standard | disjoint | 1 | 48 | True | 13 | ACTION5 | 5 | ACTION2 | 1 |
| 235 | standard+standard | disjoint | 1 | 48 | True | 18 | RESET | 1 | ACTION3 | 1 |
| 236 | standard+standard | equal | 0 | 280 | False | 18 | RESET | 0 | ACTION2 | 1 |
| 236 | standard+standard | equal | 0 | 280 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 237 | standard+standard | equal | 0 | 50 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 237 | standard+standard | equal | 0 | 51 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 238 | standard+standard | equal | 0 | 229 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 238 | standard+standard | equal | 0 | 230 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 239 | standard+standard | equal | 0 | 271 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 239 | standard+standard | equal | 0 | 360 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 240 | standard+standard | equal | 0 | 165 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 240 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 241 | standard+standard | equal | 0 | 154 | True | 18 | RESET | 0 | ACTION1 | 1 |
| 241 | standard+standard | equal | 0 | 374 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 242 | standard+standard | overlap | 0 | 35 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 242 | standard+standard | overlap | 0 | 296 | True | 18 | ACTION4+RESET | 0 | ACTION3 | 1 |
| 243 | standard+standard | equal | 0 | 34 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 243 | standard+standard | equal | 0 | 297 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 244 | standard+standard | equal | 0 | 86 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 244 | standard+standard | equal | 0 | 348 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 245 | standard+standard | equal | 0 | 87 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 245 | standard+standard | equal | 0 | 349 | True | 18 | RESET | 0 | ACTION3 | 1 |
| 246 | standard+standard | equal | 0 | 92 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 246 | standard+standard | equal | 0 | 354 | True | 18 | RESET | 0 | ACTION2 | 1 |
| 247 | standard+standard | equal | 0 | 69 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 247 | standard+standard | equal | 0 | 200 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 248 | standard+standard | equal | 0 | 72 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 248 | standard+standard | equal | 0 | 203 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 249 | standard+standard | equal | 0 | 111 | True | 18 | RESET | 0 | ACTION4 | 1 |
| 249 | standard+standard | equal | 0 | 242 | True | 18 | RESET | 0 | ACTION4 | 1 |

Skipped: 0 entries in 0 pairs ({}). Witnesses the engine failed on: 0 (in 0 verified pairs, verified by another witness). Network attempts blocked: 0.

## What this does not show

What the models would have done with the memory, or whether it would raise their score; the role of history in learning the game's rules; other histories that share the same window; later levels; a result free of selection (G50T was chosen after the real-play counts were seen). The bound comes from reading the game code and is checked by tests, but a second, independent implementation is needed before any number goes public.

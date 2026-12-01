# Option C breakdown (G50T level 1)

Decisions run `20261130T180539Z` (definitions `realplay-decisions-2026-11-30.2`, solver `realplay-solver-2026-11-30.1`), second implementation `indep-search-b-2026-11-30.1`, breakdown `realplay-decisions-breakdown-2026-11-30.2`. Pairs 21-249. Code files that differ from the decisions run's (BD0; solver_check.py not compared): none.

**Every count here is exploratory.** Step counts (sections 4, 5, 6, 7a, 8, 9 and the last line of 4b) come from 5 Standard runs that never cleared level 1. Pair counts (sections 0-3, 4b, 7b and 7c) come from 229 verified pairs in 8 recordings; 13 of those pairs (6 of them disjoint) have one moment from a Provider Adapter run (3 recordings); 40 pairs have a moment that is not a matched moment (13 with a moment from another harness, 27 with only Standard moments). The game was chosen after the real-play counts were seen, and the pairs were found by a search for aliasing. Units: pairs (and episodes) for relations, D13 matched steps for the runs' decisions, never occurrences.

## Definitions

- **Progress** (BD2): a moment's shortest length L is below the cap 18 (RESET, then the start's 17 actions); **no progress**: L = 18.
- **Moment** (BD1): a distinct (run, s) state. **Pair-moment**: one of the two moments of a verified pair (2 per pair, so a moment in several pairs counts once per pair).
- **Matched step** (C7, D13): a distinct (game, run, s) among the matched moments of verified pairs.
- **Episode** (BD5): the rows' `episode` field `[guid_a, guid_b, offset]`, a pair of runs at a fixed step offset.
- **Move log** (BD6): the successful moves since the last rewind or RESET, the script a rewind would give the next ghost (`areahjypvy`).
- **Field walk** (BD7): lists, tuples and dicts of equal size are compared position by position; one of another size is one difference and is not walked (not even its common prefix); sets are compared by size only; a `_sprites` list holding the same sprites (by name, x, y and layer) in another order is one item, `(drawing order)`, and its sprites are then compared by key.
- **Timer** (BD11): the level is lost when the counter reaches 130; it can bind only when counter + L >= 130.
- **History-proof no progress** (BD12): the solver's bound (S5 in `solver.py`) is 1 + H0 = 18 (H0 = db(start) + 1 + ds = 4 + 1 + 12) for every move log the player could carry at its cell: a GAME_OVER state, or the bound's no-ghost case (every layout check passes, level 1, the player neither on the goal side nor on a door cell, one button cell, no ghost, no slot used, nothing but the player in the button's entity set) with db(pos) + 1 + ds >= 1 + H0, i.e. the button at least 5 moves from the player's cell (db(pos): the player's distance to the button).
- **RESET lines** (BD10): a RESET line after line 0 is *issued by the harness after GAME_OVER* when the previous line's state is GAME_OVER and the line carries no harness metadata (no model call); *chosen by the model* when it carries metadata and the previous state is not GAME_OVER; *unclear* otherwise.
- **Level budget** (BD13): 390 actions after the opening RESET (`arc.public.sessions.level_budget`: ceil(baseline x 5.0); forced RESETs count, the opening RESET does not). A run *spent the budget* when it has 391 lines (the opening RESET and 390 actions); in such a run that cleared no level, 390 - s actions are left after line s.
- The full definitions BD0-BD14 are in the docstring of `arc/realplay/decisions_breakdown.py`.

Replay (BD6): 366 moments in 8 recordings (458 pair-moments), 0 replay mismatches; the solver's bound (S5) differs from the row's `h_root` at 0 moments; timer counters agree with search_b's `count` at 458 pair-moments (366 moments) and differ at 0 (0 moments).

## 0. Agreement with the second implementation

| value | agree | disagree | not pinned | not comparable |
|---|---|---|---|---|
| moment_length | 458 | 0 | - | 0 |
| moment_set | 458 | 0 | - | 0 |
| pair_relation | 229 | 0 | - | 0 |
| pair_relation_field | 229 | 0 | - | 0 |
| moment_a | 458 | 0 | 0 | 0 |
| pair_b | 229 | 0 | 0 | 0 |

Rows: `moment_length`, `moment_set` and `moment_a` count pair-moments (458: 2 per verified pair), the `pair_*` rows pairs. `moment_length`/`moment_set`: L and F; `pair_relation` from search_b's two sets and `pair_relation_field` its own `sets` field; `moment_a` (a); `pair_b` (b) (BD3; search_b's action lengths, unsearched actions as intervals up to 19 - L).
search_b statuses (pair-moments): solved: 458; its own checks: second_verified: 458, second_copy_check_equal: 458, second_cross_errors: 0.
(a) not pinned by search_b: 0 pair-moments; (b) not pinned: 0 pairs.
Disagreements: 0.

## 1. Relation by progress pattern (pairs)

| relation | no progress + no progress | progress + no progress | progress + progress | unknown |
|---|---|---|---|---|
| equal | 183 | 0 | 0 | 0 |
| overlap | 9 | 0 | 0 | 0 |
| disjoint | 0 | 37 | 0 | 0 |
| unknown | 0 | 0 | 0 | 0 |
| non-disjoint | 192 | 0 | 0 | 0 |

Disjoint pairs that are not progress against no progress: 0.
Non-disjoint pairs where a second move ties RESET at some moment: 18 of 192 (at both moments: 9; tying sets: ACTION1+RESET: 4, ACTION4+RESET: 5, ACTION5+RESET: 9).

## 2. Episodes

113 episodes (over 23 run pairs) hold a verified pair; 26 hold a disjoint pair and 32 a pair whose sets differ. Disjoint pairs per such episode: 1: 18, 2: 6, 3: 1, 4: 1. Pairs per episode: 1: 47, 2: 29, 3: 33, 4: 2, 5: 1, 12: 1.

## 3. The hidden difference at disjoint pairs (replayed states; pairs)

37 disjoint pairs, each progress against no progress (0 are not), with 21 distinct progress-side and 37 distinct no-progress-side states; 6 progress sides come from another harness. The player cell is equal in 37 pairs, the slots used in 37, the number of ghosts in 37. The no-progress side's move log is the longer in 37. The timer counter is equal in 18 pairs. Its difference, no-progress side minus progress side, by pairs: 0: 18, 1: 11, -1: 8. The timer bar stands in the same place in 37 pairs. Over both sides, the counter plus L is at most 104 (the level is lost at 130).
**Log swap** (BD7, a behaviour test): with the progress side's move log put into the no-progress state, L and F become the progress side's in 37 of 37 pairs; with the no-progress side's log put into the progress state, they become the no-progress side's in 37 of 37; both in 37. The counter, the sprite list and every other field are left as they are.
- Other fields that differ (BD7; pairs per field, from a field walk that names fields and does not say whether one can change any future): level._sprites (drawing order): 35, vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl: 8, vgwycxsxjz.uocsatwnyt: 37. A `(drawing order)` item is the same sprites in another order (a field in which matched sprites differ would be listed as `..._sprites[].<field>`). `uocsatwnyt` (the copy of the log a rewind takes when it starts, `g50t.py` L2721, read only when that rewind makes a ghost, L2771) and a button connector's `flzkzvlsvl` (set at L2160, just before its only read there) are written before they are read.
- Move-log length (pairs), progress side: 1: 9, 2: 9, 3: 7, 4: 7, 5: 2, 6: 2, 8: 1.
- Move-log length (pairs), no-progress side: 12: 1, 13: 2, 14: 2, 15: 2, 22: 1, 25: 1, 26: 1, 27: 1, 28: 2, 35: 1, 36: 1, 45: 1, 46: 1, 47: 3, 48: 3, 51: 1, 52: 1, 58: 2, 59: 1, 61: 1, 62: 2, 83: 2, 85: 2, 86: 2.
- Ghosts (pairs): progress side 0: 37; no-progress side 0: 37.

| pair | progress side (run s: L, log, ghosts, slots, counter) | no-progress side | cell equal | log swap (no-progress, progress) | other fields |
|---|---|---|---|---|---|
| 22 | 1b59e915 14: 14, 3, 0, 0, 14 | b47b66b2 277: 18, 15, 0, 0, 15 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 23 | 1b59e915 15: 13, 4, 0, 0, 15 | b47b66b2 145: 18, 14, 0, 0, 14 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 24 | 1b59e915 14: 14, 3, 0, 0, 14 | b47b66b2 15: 18, 15, 0, 0, 15 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 26 | 1b59e915 12: 16, 1, 0, 0, 12 | ef83ed9e 275: 18, 13, 0, 0, 13 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 27 | 1b59e915 13: 15, 2, 0, 0, 13 | ef83ed9e 12: 18, 12, 0, 0, 12 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 28 | 1b59e915 15: 13, 4, 0, 0, 15 | ef83ed9e 14: 18, 14, 0, 0, 14 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 48 | c322dbc5 213: 16, 1, 0, 0, 82 | 9ec9ae2e 83: 18, 13, 0, 0, 83 | True | yes / yes | vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 57 | e1cf861c 168: 15, 2, 0, 0, 37 | 9ec9ae2e 36: 18, 26, 0, 0, 36 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 58 | e1cf861c 166: 16, 1, 0, 0, 35 | 9ec9ae2e 35: 18, 25, 0, 0, 35 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 69 | e1cf861c 46: 15, 2, 0, 0, 46 | 9ec9ae2e 178: 18, 22, 0, 0, 47 | True | yes / yes | vgwycxsxjz.uocsatwnyt |
| 111 | c322dbc5 217: 13, 4, 0, 0, 86 | b47b66b2 217: 18, 86, 0, 0, 86 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 112 | c322dbc5 213: 16, 1, 0, 0, 82 | b47b66b2 214: 18, 83, 0, 0, 83 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 113 | c322dbc5 215: 14, 3, 0, 0, 84 | b47b66b2 216: 18, 85, 0, 0, 85 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 114 | c322dbc5 61: 16, 5, 0, 0, 61 | b47b66b2 192: 18, 61, 0, 0, 61 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 115 | c322dbc5 62: 15, 6, 0, 0, 62 | b47b66b2 193: 18, 62, 0, 0, 62 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 116 | c322dbc5 217: 13, 4, 0, 0, 86 | b47b66b2 348: 18, 86, 0, 0, 86 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 117 | c322dbc5 215: 14, 3, 0, 0, 84 | b47b66b2 347: 18, 85, 0, 0, 85 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 123 | e1cf861c 47: 14, 3, 0, 0, 47 | b47b66b2 47: 18, 47, 0, 0, 47 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 124 | e1cf861c 48: 13, 4, 0, 0, 48 | b47b66b2 48: 18, 48, 0, 0, 48 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 126 | e1cf861c 50: 16, 5, 0, 0, 50 | b47b66b2 182: 18, 51, 0, 0, 51 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 130 | e1cf861c 53: 17, 8, 0, 0, 53 | b47b66b2 314: 18, 52, 0, 0, 52 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 132 | e1cf861c 47: 14, 3, 0, 0, 47 | b47b66b2 309: 18, 47, 0, 0, 47 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 133 | e1cf861c 48: 13, 4, 0, 0, 48 | b47b66b2 310: 18, 48, 0, 0, 48 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 195 | c322dbc5 28: 15, 2, 0, 0, 28 | ef83ed9e 290: 18, 28, 0, 0, 28 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 198 | c322dbc5 27: 16, 1, 0, 0, 27 | ef83ed9e 158: 18, 27, 0, 0, 27 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 199 | c322dbc5 28: 15, 2, 0, 0, 28 | ef83ed9e 159: 18, 28, 0, 0, 28 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 201 | c322dbc5 190: 15, 2, 0, 0, 59 | ef83ed9e 320: 18, 58, 0, 0, 58 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 202 | c322dbc5 62: 15, 6, 0, 0, 62 | ef83ed9e 62: 18, 62, 0, 0, 62 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 207 | c322dbc5 190: 15, 2, 0, 0, 59 | ef83ed9e 189: 18, 58, 0, 0, 58 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 208 | c322dbc5 189: 16, 1, 0, 0, 58 | ef83ed9e 59: 18, 59, 0, 0, 59 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 209 | c322dbc5 213: 16, 1, 0, 0, 82 | ef83ed9e 83: 18, 83, 0, 0, 83 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.hamayflsib[].nexhtmlmxh.flzkzvlsvl; vgwycxsxjz.uocsatwnyt |
| 227 | e1cf861c 166: 16, 1, 0, 0, 35 | ef83ed9e 297: 18, 35, 0, 0, 35 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 228 | e1cf861c 168: 15, 2, 0, 0, 37 | ef83ed9e 298: 18, 36, 0, 0, 36 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 232 | e1cf861c 45: 16, 1, 0, 0, 45 | ef83ed9e 45: 18, 45, 0, 0, 45 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 233 | e1cf861c 46: 15, 2, 0, 0, 46 | ef83ed9e 46: 18, 46, 0, 0, 46 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 234 | e1cf861c 47: 14, 3, 0, 0, 47 | ef83ed9e 47: 18, 47, 0, 0, 47 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |
| 235 | e1cf861c 48: 13, 4, 0, 0, 48 | ef83ed9e 48: 18, 48, 0, 0, 48 | True | yes / yes | level._sprites (drawing order); vgwycxsxjz.uocsatwnyt |

## 4. Matched steps (D13)

336 steps in 5 runs: no progress 322, progress 14, unknown 0.
Disjoint in some pair: 50 steps (no progress 36, progress 14); disjoint in every pair: 37. (a) > 0 in some pair: 50; in every pair: 37 (their size: 4b). Steps in more than one pair: 63.

| run | config | steps | no progress | progress | disjoint (some pair) | of which no progress | of which progress | disjoint (every pair) |
|---|---|---|---|---|---|---|---|---|
| 9ec9ae2e | anthropic-claude-opus-5-high | 52 | 52 | 0 | 3 | 3 | 0 | 0 |
| b47b66b2 | openai-gpt-6-astra-high | 69 | 69 | 0 | 16 | 16 | 0 | 11 |
| c322dbc5 | openai-gpt-6-1-sol-low | 53 | 45 | 8 | 8 | 0 | 8 | 8 |
| e1cf861c | openai-gpt-6-1-sol-medium | 65 | 59 | 6 | 6 | 0 | 6 | 6 |
| ef83ed9e | openai-gpt-6-astra-low | 97 | 97 | 0 | 17 | 17 | 0 | 12 |

## 4b. Size of (a) and (b)

At the 421 pair-moments with L = 18 (345 distinct moments), the values of the non-optimal first moves by (`how`, extra length), over pair-moments: cap, extra 1: 2078; over distinct moments: cap, extra 1: 1700. `solver.move_value` gives any non-optimal move at a state with L = 18 the remaining length 18 with no search (`how` = cap), so its extra length is exactly 1 + 18 - 18 = 1: a no-progress state's non-optimal moves are valued at exactly 1 by the cap.
Disjoint pairs (37): F on the no-progress side: RESET: 37; (a) on the no-progress side (value and the `how` of the moves that attain it): 1 (cap): 37; on the progress side (a) = 18 - L (RESET, then the start's 17 actions) in 37 of 37. The moves that attain (b) include a move optimal in neither state in 37 of 37 disjoint pairs with those moves known.
(b) per pair, by relation: equal 0: 183; overlap 0: 9; disjoint 1: 37; unknown none.
Largest (a) per matched step: no progress, disjoint in some pair: 1: 36; no progress, disjoint in no pair: 0: 286; progress, disjoint in some pair: 1: 1, 2: 6, 3: 4, 4: 2, 5: 1.

## 5. The runs' next action at matched steps

- No-progress steps (322; asked 321, not asked 1): the next action is RESET at 0 and optimal at 3. Next actions: ACTION1: 56, ACTION2: 71, ACTION3: 79, ACTION4: 109, ACTION5: 6. Optimal sets: ACTION1+RESET: 4, ACTION4+RESET: 3, ACTION5+RESET: 17, RESET: 298.
- Progress steps (14; asked 14, not asked 0): the next action is optimal at 7. Optimal sets: ACTION4: 11, ACTION5: 3. Set -> next action: ACTION4 -> ACTION2: 4, ACTION4 -> ACTION4: 7, ACTION5 -> ACTION2: 2, ACTION5 -> ACTION3: 1.

## 6. RESET in the Standard runs

5 runs hold matched steps (all Standard: True). RESET lines after the opening one: 11; chosen by the model: 1; issued by the harness after GAME_OVER: 10; unclear: 0. Matched steps whose next line is a RESET: chosen by the model: 0, issued by the harness after GAME_OVER: 0, unclear: 0.

| run | config | lines | spent the budget | levels cleared | GAME_OVER lines | RESETs | by the model | by the harness | unclear |
|---|---|---|---|---|---|---|---|---|---|
| 9ec9ae2e | anthropic-claude-opus-5-high | 391 | True | 0 | 2 | 2 | 0 | 2 | 0 |
| b47b66b2 | openai-gpt-6-astra-high | 391 | True | 0 | 2 | 2 | 0 | 2 | 0 |
| c322dbc5 | openai-gpt-6-1-sol-low | 391 | True | 0 | 2 | 2 | 0 | 2 | 0 |
| e1cf861c | openai-gpt-6-1-sol-medium | 391 | True | 0 | 2 | 3 | 1 | 2 | 0 |
| ef83ed9e | openai-gpt-6-astra-low | 391 | True | 0 | 2 | 2 | 0 | 2 | 0 |

## 7. The level timer

(a) Matched steps where the timer can bind (counter + L >= 130): 52 (no progress: 52; per run 9ec9ae2e: 12, b47b66b2: 20, c322dbc5: 5, e1cf861c: 1, ef83ed9e: 14).

(b) **Sensitivity, not a reading.** With the counter and bar set as at the level-1 start, 52 moments re-solved (the control re-solve gives the row's L and F at 52); 3 change L or F, 3 of them matched steps (the row's optimal set -> L and optimal set with the timer set back): b47b66b2 s=122 (counter 122: RESET -> 16 ACTION4), b47b66b2 s=123 (counter 123: RESET -> 15 ACTION5), b47b66b2 s=124 (counter 124: RESET -> 18 ACTION4+RESET). Of 30 pairs touched, 5 would change relation (disjoint: 4, overlap: 1): 102 (equal -> disjoint), 108 (equal -> disjoint), 137 (equal -> disjoint), 140 (equal -> disjoint), 141 (equal -> overlap).

(c) Pairs whose two states differ only in the timer counter: 5 (equal: 5, overlap: 0, disjoint: 0, unknown: 0): 21 (counters 2, 3), 25 (counters 6, 7), 29 (counters 6, 7), 42 (counters 4, 5), 183 (counters 4, 5). Pairs with equal fingerprints and equal counters: 0.

## 8. History-proof no-progress steps

Of 322 no-progress matched steps, 125 are history-proof with no ghost and the button at least 5 moves from the player's cell, 0 at GAME_OVER, and 197 are not history-proof (their `h_root`: 13: 30, 14: 56, 15: 38, 16: 30, 17: 25, 18: 18; ghosts: 0: 179, 1: 18).
Of the 286 steps disjoint in no pair, 125 are history-proof; 143 have `h_root` = 18. History-proof steps among those disjoint in some pair: 0. Steps with `h_root` = 18 overall: 143. History-proof steps whose `h_root` or L is not 18: 0.

## 9. Steps that cannot clear level 1 within the run's budget

Matched steps with fewer than L actions left of the 390: 17 (no progress: 17, progress: 0; per run b47b66b2: 5, c322dbc5: 3, e1cf861c: 3, ef83ed9e: 6; disjoint in some pair: 0). Runs not counted because they do not have exactly 391 lines or cleared a level: none (0 steps).

## What this does not show

Everything above is exploratory and descriptive. The step counts come from 5 Standard runs that never cleared level 1; the pair counts come from 229 verified pairs in 8 recordings, 13 of them (6 disjoint) with a moment from a Provider Adapter run. The game was chosen after the real-play counts, and the pairs were found by a search for aliasing. It does not show what the models would have done with the hidden state or whether it would raise their score, other histories that share the same window, the role of history in learning the rules, later levels, or other games. The timer sensitivity (7b) and the log swap (3) describe states the runs never had. The search_b agreement checks the two implementations against each other, not against the game's intent.

# Real-play verifier summary

Definitions: `realplay-spec-2026-11-29.3`. Pairs selected: 0-282 (283). Numbers come from `summary.json`; nothing here is compared with the source's counts.

## Pairs

| game | listed | in_cache | replayed_exactly | counted | shown | verified |
|---|---|---|---|---|---|---|
| bp35-0a0ad940 | 14 | 14 | 14 | 14 | 14 | 14 |
| dc22-fdcac232 | 7 | 7 | 7 | 7 | 7 | 7 |
| g50t-5849a774 | 229 | 229 | 229 | 229 | 229 | 229 |
| re86-8af5384d | 9 | 9 | 9 | 9 | 9 | 9 |
| sb26-7fbdac44 | 11 | 9 | 9 | 9 | 9 | 9 |
| sc25-635fd71a | 8 | 8 | 8 | 8 | 8 | 8 |
| sp80-589a99af | 2 | 2 | 2 | 2 | 2 | 2 |
| su15-1944f8ab | 2 | 2 | 2 | 2 | 2 | 2 |
| tn36-ef4dde99 | 1 | 1 | 1 | 1 | 1 | 1 |
| **all** | 283 | 281 | 281 | 281 | 281 | 281 |

## Episodes with a verified pair

| game | listed | with verified pair | faithful variant |
|---|---|---|---|
| bp35-0a0ad940 | 8 | 8 | 8 |
| dc22-fdcac232 | 4 | 4 | 4 |
| g50t-5849a774 | 113 | 113 | 113 |
| re86-8af5384d | 5 | 5 | 5 |
| sb26-7fbdac44 | 5 | 4 | 4 |
| sc25-635fd71a | 7 | 7 | 7 |
| sp80-589a99af | 2 | 2 | 2 |
| su15-1944f8ab | 1 | 1 | 1 |
| tn36-ef4dde99 | 1 | 1 | 1 |
| **all** | 146 | 145 | 145 |

Games listed: 9; games with a verified pair: 9.

## Matched moments

Total 493 (pair-moment occurrences), 404 distinct; faithful variant 504.

| game | matched moments |
|---|---|
| bp35-0a0ad940 | 21 |
| dc22-fdcac232 | 7 |
| g50t-5849a774 | 418 |
| re86-8af5384d | 18 |
| sb26-7fbdac44 | 12 |
| sc25-635fd71a | 10 |
| sp80-589a99af | 3 |
| su15-1944f8ab | 3 |
| tn36-ef4dde99 | 1 |

| configuration | matched moments |
|---|---|
| anthropic-claude-opus-5-high | 70 |
| openai-gpt-6-1-sol-low | 70 |
| openai-gpt-6-1-sol-medium | 105 |
| openai-gpt-6-astra-high | 131 |
| openai-gpt-6-astra-low | 117 |

| harness | matched moments | matched and lost, any harness |
|---|---|---|
| provider adapter | 0 | 33 |
| standard | 493 | 493 |

## Notes in context at matched moments

| game | moments | has notes | measured k | D5 window | median notes length |
|---|---|---|---|---|---|
| bp35-0a0ad940 | 21 | 14 | 21 | 0 | 140.5 |
| dc22-fdcac232 | 7 | 7 | 7 | 0 | 330 |
| g50t-5849a774 | 418 | 3 | 417 | 1 | 148.0 |
| re86-8af5384d | 18 | 0 | 18 | 0 |  |
| sb26-7fbdac44 | 12 | 8 | 12 | 0 | 75 |
| sc25-635fd71a | 10 | 10 | 10 | 0 | 224.0 |
| sp80-589a99af | 3 | 0 | 3 | 0 |  |
| su15-1944f8ab | 3 | 3 | 3 | 0 | 85 |
| tn36-ef4dde99 | 1 | 0 | 1 | 0 |  |

## Next-action classes at matched moments

| game | classes |
|---|---|
| bp35-0a0ad940 | none: 21 |
| dc22-fdcac232 | edge rows only, one cell: 1, none: 6 |
| g50t-5849a774 | edge rows only, one cell: 207, elsewhere: 7, game status differs: 7, none: 196, not asked: 1 |
| re86-8af5384d | edge rows only, one cell: 6, none: 12 |
| sb26-7fbdac44 | none: 12 |
| sc25-635fd71a | none: 10 |
| sp80-589a99af | edge rows only, one cell: 3 |
| su15-1944f8ab | none: 3 |
| tn36-ef4dde99 | edge rows only, one cell: 1 |

## Distinct matched steps, runs and episodes (D13)

Matched steps of verified pairs, each (game, run, s) once: 404 (G50T 336, other games 68), in 23 runs (G50T 5, other games 18).

| game | matched steps | runs with a matched step | episodes with a play-area difference |
|---|---|---|---|
| bp35-0a0ad940 | 18 | 4 | 7 |
| dc22-fdcac232 | 6 | 2 | 0 |
| g50t-5849a774 | 336 | 5 | 40 |
| re86-8af5384d | 17 | 2 | 0 |
| sb26-7fbdac44 | 11 | 4 | 4 |
| sc25-635fd71a | 9 | 1 | 7 |
| sp80-589a99af | 3 | 2 | 0 |
| su15-1944f8ab | 3 | 2 | 1 |
| tn36-ef4dde99 | 1 | 1 | 0 |
| **G50T** | 336 | 5 | 40 |
| **other games** | 68 | 18 | 19 |
| **all** | 404 | 23 | 59 |

| configuration | matched steps | runs with a matched step |
|---|---|---|
| anthropic-claude-opus-5-high | 57 | 4 |
| openai-gpt-6-1-sol-low | 57 | 3 |
| openai-gpt-6-1-sol-medium | 78 | 6 |
| openai-gpt-6-astra-high | 110 | 6 |
| openai-gpt-6-astra-low | 102 | 4 |

Notes in context at matched steps (D11, one value per step):

| game | steps | has_notes | inconsistent |
|---|---|---|---|
| bp35-0a0ad940 | 18 | 14 | 0 |
| dc22-fdcac232 | 6 | 6 | 0 |
| g50t-5849a774 | 336 | 3 | 0 |
| re86-8af5384d | 17 | 0 | 0 |
| sb26-7fbdac44 | 11 | 8 | 0 |
| sc25-635fd71a | 9 | 9 | 0 |
| sp80-589a99af | 3 | 0 | 0 |
| su15-1944f8ab | 3 | 3 | 0 |
| tn36-ef4dde99 | 1 | 0 | 0 |
| **G50T** | 336 | 3 | 0 |
| **other games** | 68 | 40 | 0 |

Steps whose occurrences disagree on notes: 0.

Next action at matched steps (a step counts once):

| game | steps | with_next_action | play_area | ends_game_one_state | edge_cell_only | no_difference |
|---|---|---|---|---|---|---|
| bp35-0a0ad940 | 18 | 18 | 0 | 0 | 0 | 18 |
| dc22-fdcac232 | 6 | 6 | 0 | 0 | 1 | 5 |
| g50t-5849a774 | 336 | 335 | 11 | 5 | 174 | 150 |
| re86-8af5384d | 17 | 17 | 0 | 0 | 5 | 12 |
| sb26-7fbdac44 | 11 | 11 | 0 | 0 | 0 | 11 |
| sc25-635fd71a | 9 | 9 | 0 | 0 | 0 | 9 |
| sp80-589a99af | 3 | 3 | 0 | 0 | 3 | 0 |
| su15-1944f8ab | 3 | 3 | 0 | 0 | 0 | 3 |
| tn36-ef4dde99 | 1 | 1 | 0 | 0 | 1 | 0 |
| **G50T** | 336 | 335 | 11 | 5 | 174 | 150 |
| **other games** | 68 | 68 | 0 | 0 | 10 | 58 |

play_area: the play area (rows 2-61) differs in at least one of the step's pairs; ends_game_one_state: exactly one state is GAME_OVER in at least one; edge_cell_only: it differs only in one cell of rows 0, 1, 62 or 63 wherever it differs; no_difference: no difference in any pair.

More counts at matched steps (D13 addition, a step counts once):

| game | steps | witness_play_area | measured | measured_equals_window |
|---|---|---|---|---|
| bp35-0a0ad940 | 18 | 16 | 18 | 18 |
| dc22-fdcac232 | 6 | 0 | 6 | 6 |
| g50t-5849a774 | 336 | 181 | 335 | 335 |
| re86-8af5384d | 17 | 0 | 17 | 17 |
| sb26-7fbdac44 | 11 | 11 | 11 | 11 |
| sc25-635fd71a | 9 | 9 | 9 | 9 |
| sp80-589a99af | 3 | 0 | 3 | 3 |
| su15-1944f8ab | 3 | 3 | 3 | 3 |
| tn36-ef4dde99 | 1 | 0 | 1 | 1 |
| **G50T** | 336 | 181 | 335 | 335 |
| **other games** | 68 | 39 | 68 | 68 |

witness_play_area: a matched moment of a verified pair with a shown witness whose first differing step differs in the play area; measured: the notes context (D11) was measured in every occurrence; measured_equals_window: measured, and the measured k equals the D5 window's step count in every occurrence.

## Witness classes per pair

Probe pairs:

| game | classes |
|---|---|
| bp35-0a0ad940 | elsewhere: 13, frame count only: 1 |
| dc22-fdcac232 | edge rows only, one cell: 7 |
| g50t-5849a774 | edge rows only, one cell: 119, elsewhere: 106, game status differs: 4 |
| re86-8af5384d | edge rows only, one cell: 9 |
| sb26-7fbdac44 | elsewhere: 9, not run: 2 |
| sc25-635fd71a | elsewhere: 1 |
| sp80-589a99af | edge rows only, one cell: 2 |
| su15-1944f8ab | elsewhere: 2 |
| tn36-ef4dde99 | edge rows only, one cell: 1 |

Proposed-sequence pairs (reported separately):

| game | classes |
|---|---|
| sc25-635fd71a | elsewhere: 7 |

| pair | witness | steps | shown | first class |
|---|---|---|---|---|
| 270 | 0 | 3 | True | elsewhere |
| 270 | 1 | 4 | True | elsewhere |
| 270 | 2 | 5 | True | elsewhere |
| 271 | 0 | 3 | True | elsewhere |
| 271 | 1 | 4 | True | elsewhere |
| 271 | 2 | 3 | True | elsewhere |
| 273 | 0 | 3 | True | elsewhere |
| 273 | 1 | 4 | True | elsewhere |
| 273 | 2 | 3 | True | elsewhere |
| 274 | 0 | 3 | True | elsewhere |
| 274 | 1 | 4 | True | elsewhere |
| 274 | 2 | 4 | True | elsewhere |
| 275 | 0 | 4 | True | elsewhere |
| 275 | 1 | 7 | True | elsewhere |
| 275 | 2 | 3 | False | none |
| 276 | 0 | 3 | True | elsewhere |
| 276 | 1 | 4 | True | elsewhere |
| 276 | 2 | 4 | True | elsewhere |
| 277 | 0 | 4 | True | elsewhere |
| 277 | 1 | 7 | True | elsewhere |
| 277 | 2 | 3 | True | elsewhere |

## Extra counts (not the primary definition)

- Harness-faithful D5: counted 281, verified 281.
- Status lines equal: 281 of the pairs in cache, 281 of the counted, 281 of the verified.

## Measured context (D10)

Scope: every Standard recording in the cache.

| configuration | unit | calls | measured | not measured | frames held med/p90/max | steps held med/p90/max |
|---|---|---|---|---|---|---|
| anthropic-claude-opus-5-high | chars | 10500 | 10500 | 0 | 12.0/13/13 | 9.0/12/13 |
| google-gemini-3-8-flash-high | chars | 1869 | 1582 | 287 | 13.0/13/39 | 7.0/13/38 |
| openai-gpt-6-1-sol-low | visible_tokens | 10556 | 10555 | 1 | 13/13/39 | 12/13/32 |
| openai-gpt-6-1-sol-medium | visible_tokens | 15797 | 15797 | 0 | 12/13/13 | 10/13/13 |
| openai-gpt-6-astra-high | visible_tokens | 14034 | 14033 | 1 | 13/13/26 | 8/13/18 |
| openai-gpt-6-astra-low | visible_tokens | 20599 | 20599 | 0 | 13/13/13 | 9/13/13 |

| G50T run | configuration | measured | not measured | frames held med/p90/max | steps held med/p90/max |
|---|---|---|---|---|---|
| 9ec9ae2e | anthropic-claude-opus-5-high | 388 | 0 | 7.0/9/12 | 1.0/3/5 |
| b47b66b2 | openai-gpt-6-astra-high | 388 | 0 | 7.0/7/8 | 1.0/1/2 |
| c322dbc5 | openai-gpt-6-1-sol-low | 388 | 0 | 7.0/8/11 | 1.0/2/5 |
| e1cf861c | openai-gpt-6-1-sol-medium | 388 | 0 | 7.0/9/12 | 1.0/3/6 |
| ef83ed9e | openai-gpt-6-astra-low | 388 | 0 | 7.0/7/8 | 1.0/1/2 |

## G50T scores (D12, copied from the session records)

Every G50T recording in the cache (9), whether or not the pair list has it (D13).

Field `environments[0].runs[0].score`: per-game RHAE score, 0-100 (docs/background.md §1 'Scoring', §4 'Score = per-game RHAE'): cleared level = min((baseline/actions)^2 x 100, 115), uncleared = 0; game score = mean weighted by 1-indexed level number, capped at the weighted share of cleared levels x 100; copied from the record, not recomputed.

| run | configuration | harness | score | state |
|---|---|---|---|---|
| 9ec9ae2e | anthropic-claude-opus-5-high | standard | 0 | GAME_OVER |
| a7d461a8 | openai-gpt-6-1-sol-low-provider-adapter | provider_adapter | 95.8148871392386 | WIN |
| c322dbc5 | openai-gpt-6-1-sol-low | standard | 0 | GAME_OVER |
| 1b59e915 | openai-gpt-6-1-sol-medium-provider-adapter | provider_adapter | 100 | WIN |
| e1cf861c | openai-gpt-6-1-sol-medium | standard | 0 | GAME_OVER |
| 9ab081d6 | openai-gpt-6-astra-high-provider-adapter | provider_adapter | 100 | WIN |
| b47b66b2 | openai-gpt-6-astra-high | standard | 0 | GAME_OVER |
| 2e430d6b | openai-gpt-6-astra-low-provider-adapter | provider_adapter | 100 | WIN |
| ef83ed9e | openai-gpt-6-astra-low | standard | 0 | GAME_OVER |

## Skipped (3)

| reason | count |
|---|---|
| next action: not asked (no line s+1) | 1 |
| not_in_cache | 2 |

| pair | moment | reason |
|---|---|---|
| 104 | 1 | next action: not asked (no line s+1) |
| 268 | 0 | not_in_cache |
| 269 | 0 | not_in_cache |

Network connections blocked: 0.

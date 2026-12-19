# Repeated moves at the edge of the Standard window: definitions

Written 2026-12-18, before the committed count. Three readings were then made explicit, after a
blind count from this file reported which way it had read them, and before the committed script
ran: the bootstrap's games (H2), H4's random numbers, and which tries H5 counts. Exploratory: the question and the test come from a
look at the same recordings by scratch scripts (2026-12-16), so the numbers below were seen in
rough form before these definitions were fixed. `arc/realplay/repeats.py` implements this file, and
a second count that shares none of its code implements it again. $0: no model, engine or network.

## Question
When a run of ARC's Standard harness comes back to a screen where it has already tried a move that
did nothing, does it try that move again more often once that try has left its context window?

## Inputs
- The cached public recordings: `results/raw/arc_public/recordings/<game>/<guid>.ndjson` (one JSON
  object per line), with their session records under `results/raw/arc_public/sessions/`, read with
  `arc/realplay/io.py` and `arc/realplay/sessions.py`.
- A run is **Standard** if its configuration does not end in `-provider-adapter`
  (`context.is_standard`). Only Standard runs are counted. 
- The window of each Standard call: route A's measured context (`arc/realplay/context.py`, SPEC
  D10), fitted per configuration over all Standard recordings in the cache (`fit_config`,
  `measured_steps`). A call that D10 does not measure is left out (R1).

## Definitions
- **Line, call.** Line `i` of a recording (0-based, line 0 is the start) is the state after the
  `i`-th action. Line `i >= 1` is a **call** when its metadata is not null (the model chose its
  action), its action is not `RESET`, and the state of line `i - 1` is neither `GAME_OVER` nor
  `WIN`. The call on line `i` was made on the observation of line `i - 1`.
- **Screen.** The last frame of a line without its top 2 and bottom 2 rows (rows 2 to 61 of 64),
  compared exactly. **Level** is the line's `levels_completed`.
- **Action.** The full action label, with a click's coordinates: `ACTION6 40 33` and `ACTION6 40
  34` are different actions.
- **No-op try.** A call on line `t` whose line `t - 1` and line `t` have the same level and the
  same screen, and whose line `t` state is not `GAME_OVER` or `WIN`. An animation that ends on the
  same screen counts as a no-op try. Its key is (level, screen of line `t - 1`, action).
- **Return.** A call on line `i` of the same run whose line `i - 1` has a level and screen for which
  at least one no-op try exists on an earlier line `t < i` of that run, at any attempt of the level
  (a reset does not clear them). Its **known actions** are the actions with such a no-op try. For
  each known action `a`, `t_a` is the line of its latest no-op try before `i`.
- **Repeat.** The return's action equals the known action `a`.
- **Distance.** `i - t_a`. Only distances of 2 or more count (R2).
- **Window.** For the call on line `i`, D10 measures `k`, the number of newest whole steps its
  context held: the observations of lines `i - k .. i - 1` and the replies between them. So
  `o = i - k` is the oldest observation in view.
- **Margin** of known action `a` at the call on line `i`: `m = (t_a - 1) - o`, where `t_a - 1` is
  the line whose observation the latest try was made on. `m >= 0`: that observation is in view.
  `m < 0`: it was dropped. A try whose observation was dropped but whose resulting line is still
  in view (`m = -1`) counts as dropped, since the harness drops a step's observation and the reply
  that answered it together.

## The count (one row per return and known action)
- **Rows.** For every return on a measured call and every known action `a` at distance 2 or more:
  game, run (guid), configuration, level, screen, action `a`, distance, margin, and whether the
  return repeated `a`.
- **Just in view:** rows with margin 0, 1 or 2 (the latest try is among the three oldest steps in
  view). **Just dropped:** rows with margin -1, -2 or -3 (it is among the three steps dropped most
  recently).
- **H1, rates.** Repeats over rows, for just in view and for just dropped.
- **H2, the paired difference.** Strata are (game, run, level, screen, action). Over the strata
  that have rows on both sides, the Mantel-Haenszel risk difference (just dropped minus just in
  view) with weights `w = n1 * n0 / (n1 + n0)`. Within a game, the stratum terms `w * (p1 - p0)`
  and the weights are summed. The estimate is the sum of all games' terms over the sum of all
  games' weights, in percentage points. Its 95% interval: 10,000 bootstrap resamples of the games
  with replacement (numpy `default_rng(20261218)`), percentiles 2.5 and 97.5 of the resampled
  estimates. The games resampled are those with strata on both sides. Also their number.
- **H3, per game.** For each such game its own estimate (its terms over its weights): how many are
  above 0, below 0 and exactly 0.
- **H4, without the heaviest games.** H1 and H2 again without the 5 games with the most repeats
  among the just-dropped rows (ties broken by game name), and the names of those 5. Its bootstrap
  starts a new generator with the same seed.
- **H5, share of calls.** Over all Standard calls (measured or not), the calls whose action is a
  known action of that call's screen and level whose latest no-op try's observation was dropped
  (margin below 0 at that call, any distance). Then every earlier try of that action was dropped
  too, since the harness drops the oldest steps first. Calls that D10 does not measure are not in the
  numerator and are counted apart.
- **H6, per configuration.** H1's two rates per configuration. Not a comparison of models: the
  configurations reached different screens.
- **Coverage.** Recordings read, Standard runs, calls, measured calls, no-op tries, returns, rows,
  games.

## Rules
- **R1.** A call D10 does not measure is left out of H1 to H4 and counted apart.
- **R2.** Distance 1 is left out, because the try is then always the newest step in view.
- **R3.** No frames, replies or per-row data are written to committed files. The rows may go
  under `results/raw/`. Committed outputs hold counts, rates and game-level estimates only (the
  decision of 2026-11-29, "Go with counts").

## What it does not show
- That these repeats cost levels, or that they explain any part of the gap between harnesses.
- That a run did not remember the try in some other way, such as in its notes.
- What happens in hidden state: "nothing happened" is read from the visible screen.
- A result free of selection: the test was chosen after the data had been looked at.
- Anything about the Provider Adapter, whose context is not measured here.

## Outputs
`uv run python -m arc.realplay.repeats` writes `results/realplay_repeats/<UTC>/summary.json`,
`summary.md` and `meta.json`, and the rows to `results/raw/realplay_repeats/<UTC>/rows.csv`.

## Added on 2026-12-18 after the first committed run
A review of the text pointed out that, at one window size, the just-dropped rows come one to five
steps later after their try than the just-in-view rows, so H1 and H2 alone do not separate the
window's edge from the time since the try. Two readings were added to the script before its
second run, and they do not change H1 to H6:
- **The rate at each margin** from -6 to 6. Margins 0 and -1 are one step apart in time.
- **The same distance.** Rows 2 to 13 steps after their try, with the try's step in view (margin 0
  or more) against dropped (below 0). Strata are (game, distance), so the two sides differ in the
  window's size, not in the time since the try. The estimate and its interval are as H2's.

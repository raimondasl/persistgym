# Real-play verifier: specification (route A, decisions entry of 2026-11-28)

## Purpose
A separate, unpublished analysis of ARC's public recordings listed 283 pairs of moments from published runs. In each pair, ARC's Standard harness would have shown the same recent frames and action labels after two different histories, while the true game states differed. This verifier checks every listed pair with new code, on this repository's own cached recordings and game files. Its counts are the numbers preprint v2 may use, once they have been compared with the source's committed counts.

**Independence rule.** This code must share nothing with the source analysis. Its authors must not read the source's code, scripts, raw files or result files. They work only from this specification, `arc/realplay/data/pairs_v1.json`, this repository's own code (`arc/public`, `common`), the pinned harness (`arc/upstream`, commit 4ca00e6, read only), and the installed `arc_agi` 0.9.8 and `arcengine` 0.9.3 packages. The source's numbers are deliberately not given here, and the code must never be tuned toward any expected number.

## Inputs
- **The pair list:** `arc/realplay/data/pairs_v1.json`, read with `arc.realplay.io.load_pairs()`. Each pair has `game_id`, `found_by` (`probes` or `proposed sequence`), `episode` `[guid_a, guid_b, offset]`, two `moments` (`guid`, `config`, `harness`, `s`, `in_public_cache`), `witnesses` (one or more action sequences) and `source_key` (tracing only; never used).
- **Recordings:** `arc.realplay.io.recording_path(game_id, guid)` under `PERSISTGYM_RAW_DIR` (`arc_public/recordings/<game_id>/<guid>.ndjson`). The schema is in `arc/public/recordings.py`'s docstring. A moment whose `in_public_cache` is false is not in the cache. Report it as `not_in_cache` and never fetch it.
- **Session records:** `arc_public/sessions/<guid>.json` (see `arc/public/sessions.py`).
- **Game files:** `arc.realplay.io.games_dir()`, used as `ENVIRONMENTS_DIR` in offline mode.
- **No network.** Every engine call runs with `arc_agi.Arcade(operation_mode="offline", environments_dir=...)`. A test must show that the verifier makes no socket connection to a non-loopback address. `arc/offline_smoke_inner.py` shows a socket guard.

## Definitions
Cite the pinned harness by file and line wherever a definition comes from it.

**D1. Lines, steps and moments.** A recording's line `i` (0 = the opening RESET) holds `data.action_input` (the action taken) and `data.frame` (the list of animation frames after it, each a 64×64 grid). Step `t` of a history is line `t`. Moment `s` of a recording is the state after line `s`. Its history is steps `0..s`.

**D2. Labels.** `arc.realplay.io.label(line)`: `RESET`, `ACTION1`..`ACTION7`, or `ACTION6(x,y)` for a click.

**D3. Shown frames.** The frames of a step that the harness shows: `MultimodalAgent.interpolate_frames` with `MAX_ANIMATION_FRAMES = 7` (`arc/upstream/benchmarking/agent.py:346-356`). If a step has n ≤ 7 frames, all of them. Otherwise the 7 frames at indices `round(i * (n - 1) / 6)`, i = 0..6, using Python's `round`.

**D4. History items and depth.** The history of moment `s` is a flat sequence of items, oldest first. For each step `t = 0..s`, there is one item per shown frame of step `t`, in order, and each item is the pair `(label of step t, frame)`. The **depth** between two moments is the number of newest items that are equal in both histories, compared newest first and stopping at the first difference. Frames are compared exactly, cell by cell. Also compute `depth_frames`, the same count with labels ignored.

**D5. Window, matched and lost.** For W = 13 frames, a moment's window is its newest whole steps whose shown frames total at most W. The newest step always counts, since one step shows at most 7 frames. `window_items` is the number of items in those steps. A moment is **matched** when `depth >= window_items`. Its window is **lost** when `window_items` is less than the item count of its whole history, so the harness had dropped part of it. A pair **counts** when at least one of its moments is from a Standard-harness run (`harness == "standard"`), matched and lost. Such a moment is a **matched moment**.
- Also report a harness-faithful variant. In it, the label of the window's oldest step does not count, because in the harness the reply that chose that step's action has already been trimmed with the observation before it (`agent.py:1105-1124`). Report it beside the primary definition, never in place of it.
- Also report, for each pair, whether the two moments' status lines are equal at the moment: `State`, `Levels completed` and the available-actions list, as `agent.py:358-386` builds them. They are not part of D4. Report them as a separate check.

**D6. Replay.** Make the game offline with the toolkit. Call `reset()`, then apply each line's action (`GameAction` by name, with the line's `data` for ACTION6) for lines 1..s. Before stepping on, check that the frames the engine returns equal the recording's `data.frame` at every line. A moment is **replayed exactly** when every line 0..s matches. A branch (a witness or a next action) starts from a moment that replayed exactly. Each branch must start from its own state, by replaying from scratch, or by a deep copy that a test proves equal to replaying from scratch. Branches must never share mutable state.

**D7. Comparing two outcomes.** Apply the same action sequence to both moments' states. After each action, take the outcome the harness would show: the shown frames (D3), and the game status (`state` and `levels_completed`). Two outcomes are equal when the status is equal and the shown-frame lists are equal. Classify the first differing step as follows:
1. `game status differs`: the status differs (for example, one outcome is a GAME_OVER).
2. `frame count only`: the numbers of shown frames differ, and every frame they have in common is equal.
3. `edge rows only, one cell`: compare all shown frames in common, position by position. The set of differing (row, column) positions has exactly one member, and its row is 0, 1, 62 or 63.
4. `elsewhere`: any other difference (the play area).

Use `none` when no step differs. Record the step index of the first difference and the class there. Also record the class at the sequence's last step.

**D8. Witness.** A pair's difference is **shown** when, from both moments' exactly replayed states, at least one of its `witnesses` gives a difference under D7. A pair is **verified** when it counts (D5) and its difference is shown. For `proposed sequence` pairs, try every listed witness and record which ones show the difference.

**D9. Next action.** For each matched moment, its run's next action is the label of line `s + 1` in its own recording, if that line exists. Apply it to both moments' states and classify the result under D7. A moment with no line `s + 1` gets `not asked`.

**D10. Measured context.** Each Standard-harness call that a recording records (lines `i >= 1` whose metadata is not null) has `usage.input_tokens`. That is the context of moment `i - 1`, but `usage` sums every attempt of a step, so some steps report about twice the input (`arc/public/recordings.py` docstring). The context holds the system prompt, the newest k observations (user turns of steps `i-k..i-1`, built as `agent.py:358-386` does), and the replies between them (the `output` text of lines `i-k+1..i-1`). Fit a token model per model configuration:
- the parameters are the tokens per shown frame, the tokens per reply character (or per visible output token, whichever fits better, stated in the output), and a fixed overhead;
- fit on calls whose context still holds the whole history (early calls before the first trim);
- then, for every call, k is the number of newest whole steps whose predicted tokens equal the recorded input within a quarter of one frame's tokens;
- a call with no such k is **not measured**.

Report the measured context per configuration: the median, 90th percentile and maximum of shown frames held and of steps held, and the counts of calls measured and not measured. Report the same for each G50T Standard run.

**D11. Notes in context.** At a matched moment `s`, the replies in its context are the `output` texts of lines `s-k+2..s`, where k is the call's measured steps (D10, for the call on line `s + 1`). If that call is not measured, or there is no line `s + 1`, use the window of D5 and say so per moment. A reply's **notes** are its text with the action it names removed: drop each line that consists only of an action label (for example `ACTION3` or `ACTION6 40 33`, with optional surrounding whitespace or punctuation), then strip. A matched moment **has notes in context** when some reply in its context has at least 40 characters of notes. Also report the median notes length per game.

**D12. G50T scores.** For the G50T recordings in the cache, read each session record's configuration, harness and score fields with `arc/public/sessions.py`. Report what the record's score field is (per-game score, scale), quoting the field name. Do not compute any new score.

**D7, addition (definitions version `realplay-spec-2026-11-28.2`).** At the first differing step, also record:
- the two statuses, `first_status` = `[[state_a, levels_a], [state_b, levels_b]]`;
- `first_n_positions_play`, the number of differing (row, column) positions outside rows 0, 1, 62 and 63 (the **play area**: the screen without its top two and bottom two rows), counted over the shown frames the two outcomes have in common, as for `n_positions`.

Record the same two fields for each next action (D9). An outcome **ends the game in one state only** when the two statuses' states differ and exactly one of them is `GAME_OVER`.

**D13. Distinct steps, runs and episodes.** A matched moment (D5) belongs to a pair, so one recorded step can be a matched moment of several pairs. Also count without repeats:
- **Matched steps:** the distinct `(game_id, guid, s)` of the matched moments of verified pairs. Report them per game, per configuration, and for G50T against the other games.
- **Runs with a matched step:** the distinct `(game_id, guid)` of the matched steps, reported the same way.
- **Notes at matched steps:** a step's notes in context (D11) depend only on the step. Check that every occurrence of a step gives the same `has_notes`, and report any step where they differ. Count the matched steps with notes in context.
- **Next action at matched steps:** a step has a next action when its recording has line `s + 1`. Count:
  - the steps whose next action gives a **play-area difference** in at least one of their pairs (`n_positions_play > 0` at the first differing step);
  - the steps whose next action **ends the game in one state only** in at least one of their pairs;
  - the steps whose next action differs only in one cell of rows 0, 1, 62 or 63 in every pair where it differs;
  - the steps with no difference in any pair.
- **Episodes with a play-area difference:** episodes with at least one verified pair, some shown witness of which has `first_n_positions_play > 0` at its first differing step.
- **G50T scores (D12):** every G50T recording in the cache, whether or not it is in the pair list.

**D13, addition (definitions version `realplay-spec-2026-11-29.3`).** Two more counts at matched steps, in a summary section `matched_steps_extra` = `{"per_game": {game_id: {...}}, "g50t": {...}, "other_games": {...}}`. Each value has these keys:
- `steps`: the matched steps, as in `matched_steps`;
- `witness_play_area`: the matched steps that are a matched moment of at least one verified pair with a shown witness whose `first_n_positions_play > 0`;
- `measured`: the matched steps whose notes context (D11) was measured (`k_source == "measured"`) in every occurrence;
- `measured_equals_window`: those of the `measured` steps whose measured k equals the moment's D5 window step count (`window_steps`) in every occurrence.

## Counts the verifier reports (`summary.json`)
- pairs listed, in cache, replayed exactly (both moments), counted (D5), shown (D8) and verified, overall and per game;
- episodes with at least one verified pair, overall and per game, and the number of games;
- matched moments: total, per game, per configuration, and per harness;
- notes in context at matched moments, per game, with how many moments used a measured context and how many the D5 window;
- the next-action classes at matched moments, per game;
- the witness classes per pair, per game, with proposed-sequence pairs reported separately;
- the harness-faithful variant of D5 and the status-line check, as extra counts;
- the measured context per configuration and per G50T run (D10);
- the G50T scores (D12);
- every pair or moment that was skipped, and why (`not_in_cache`, replay mismatch, no line `s + 1`, and so on). Never skip silently.

## Code layout and interfaces
Each module has its own tests in `arc/realplay/tests/`. The module docstrings carry the definitions they implement, with the D-number.

| Module | What it does |
|---|---|
| `io.py` (given) | Paths, pair list, recordings, labels, metadata |
| `observe.py` | `shown_frames(frames) -> list`, the D3 thinning; `status(frame_data)`; `compare_outcomes(a, b) -> dict`, the D7 class and details |
| `replay.py` | `make_env(game_id)`; `replay_to(game_id, guid, s) -> Replayed`, holding the D6 exactness record and the live env at moment s; `branch(game_id, guid, s, actions) -> list[outcome]`, a fresh replay per call |
| `history.py` | `items(lines, s)`, D4; `depth(lines_a, s_a, lines_b, s_b) -> (depth, depth_frames)`; `window_items(lines, s, W=13, faithful=False)`; `matched_and_lost(...)`, D5 |
| `context.py` | `fit_config(recordings) -> Fit`, D10; `measured_steps(fit, lines, i) -> int or None`; `context_table(...)`; `notes_in_context(lines, s, k) -> dict`, D11 |
| `sessions.py` | the D12 G50T scores |
| `verify.py` | the CLI. It runs every pair, appends one row per finished pair to `results/raw/realplay_verify/<run_id>/per_pair.jsonl`, skips finished pairs on restart, and writes `results/realplay_verify/<run_id>/meta.json`, `summary.json` and `summary.md` |

`meta.json` follows CLAUDE.md: git commit and dirty flag, the package versions, the sha256 of the pair list and of every cached input read, the definitions' version, start and end timestamps and the exit reason. It has no token or cost fields, since nothing is paid. Per-pair rows hold identifiers, booleans, counts and classes only, with no frames and no reply text, and they stay in `results/raw/` (gitignored). The command refuses to write committed outputs from a dirty tree unless `--allow-dirty` is given, and records the flag.

The CLI:

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I arc/realplay/verify.py --run-id <UTC stamp> [--pairs 0-9] [--workers 4] [--allow-dirty]

(Corrected 2026-11-28 after the build. The first version gave `python -I -m arc.realplay.verify`. That cannot work, because `-I` drops the working directory from `sys.path` and the project is not installed. The script form adds the repository root itself, as `arc/run_path.py` does.)

`--workers` runs pairs in separate processes (at most 4). Every output must be the same for any worker count.

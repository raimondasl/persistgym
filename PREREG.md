Version: 1.0

**Status: Frozen on 2026-10-01 by Raimondas Lencevicius (sign-off in PR #4).**

**Change rule.** After freezing, this file changes only by a dated amendment that states its reason, appended to the amendment log (§17) and merged through a pull request. Hypotheses, predictions and thresholds are never edited after any result they concern has been seen. Analyses not registered here are reported as exploratory.

# PREREG: when does the harness matter?

## Summary in plain language
A reading aid. Where it and the numbered sections differ, the numbered sections win.

[Amended 2026-10-09, see §17.6: the project now runs a minimal path. Its ARC runs are seed 1 only, with S2 added to S0 and S4 (S1 only if decided first). The PersistGym sweep is luna's alone. There is no StateCarry, no seed 2 and no sol replication. The runs, counts and money below describe the plan before that cut.]

[Amended 2026-10-18, see §17.8: claude-haiku-5-5 replicates H1 and H3 on luna's episodes, outside the Holm family, within block `4-haiku`'s $180.]

**The question.** With the model fixed, when does the agent harness (what history it keeps, whether it asks for notes, whether it replays the model's earlier reasoning) change whether the agent *succeeds*, not only what it costs? Our bet: success suffers when the needed fact was worked out from several observations (*derived*), cannot be looked up again (*not recoverable*), and was thrown away by the harness (*evicted*). When the fact can be looked up again, the harness should change cost, not success.

**What we run.**
- **PersistGym-lite**, a generated task of about 20-32 turns. At one turn the agent must pick the right value out of 10 options (chance 10%). The value was shown earlier directly (observed) or as clues to add up (derived), may or may not be retrievable with `lookup`, and sits a few turns back (near) or beyond the harness window W (far). gpt-6-luna runs H1 and H3 (about 100 templates per task cell); gpt-6.1-sol runs H2 on derived-far and observed-far cells only (120 and 40 templates at the central size, at most 210 and 70).
- **ARC-AGI-3**, Gemini 3.8 Flash at high thinking, standard tier, in ARC's own harness: 4 fixed public games (FT09, SB26, R11L, CD82) × 4 configs × 2 seeds = 32 runs. The configs step from the Standard harness (S0) to the Provider Adapter (S4): S1 summarizes instead of dropping old turns, S2 also drops the notes instruction, S4 adds native reasoning replay.
- **StateCarry** (phase 2), our state component for the Standard harness: 3 held-out games (SP80, VC33, TN36) × {S0, S4, S0+StateCarry} × 2 seeds = 18 runs.

**Numeric predictions.**
- **H1** (luna; observed fact, far; window without notes vs full history): not recoverable, success drops ≥ 25 points; recoverable, it stays within 5 points while lookups and need-phase tokens rise ≥ 30%. The confirmatory test is the difference between the two drops.
- **H2** (sol; replay on vs off): < 3 points apart on observed far facts; on derived far facts, replay adds ≥ 8 points, or else the no-replay arm uses ≥ 25% more reasoning tokens at the need step.
- **H3** (luna): with the fact still in context, multi-turn and single-prompt differ by ≤ 5 points.
- **H4** (ARC, descriptive): A: loss policy carries ≥ 1/3 of the S0→S4 gap, replay ≤ 1/2, notes within ±10%. B: replay carries ≥ 1/2.
- **H5** (ARC): the Adapter's advantage in P(clear a level | reached it) is larger at levels ≥ 4 than at 1-2.
- **StateCarry**: closes ≥ 50% of the held-out S0→S4 gap at a billed cost per game ≤ S4's.

**Kill rules** (Claude proposes, the researcher decides; §10): (1) no verifiable replay toggle → H2 moves to open weights; (2) billed ARC forecast plus 20% reserve over $900 → 3 games, then medium thinking; (3) PersistGym fails validity after one redesign → ARC alone; (4) ARC gap < 10 RHAE → stop the ARC path leg; (5) H1 and H2 inside equivalence bounds and replay ≥ 2/3 of the ARC gap → short note, no StateCarry; (6) a one-component ARC ablation appears → the ARC table becomes supporting material; (7) StateCarry v0 closes < 25% on dev games → stop the builder.

**Not claimed.** No model ranking. ARC results cover 4 public games picked for large published gaps, one model, one effort. The path split is order-dependent and descriptive (8 game-seed units), and its replay step bundles replay with the native message format. PersistGym is synthetic. "Inside equivalence bounds" is not "no effect". StateCarry is not a new idea (§15).

**Money** (forecasts, not measurements; §12). Caps, approved by the researcher on 2026-10-01: phase 0 $100, 1a $500, 1b $900, 2 $1,250. The billed forecast through phase 2 is $2,563.38 at 1k output tokens per PersistGym call. Spend to date is $0. Each paid block needs a researcher-merged approval line. Paid runs go one at a time until per-stream locks are added before block 3; from then on the ARC runs (back to back, in a beacon-seeded order) and the PersistGym runs may go side by side, one run at a time in each stream. When a counted ARC run is stopped by its $120 guard, no further paid run starts until the researcher clears the hold (§12).

## 0. How to read this file

### 0.1 Sources
- Built from `PLAN.md` §4-§10 as amended by A1 (`PLAN.md` §16, PR #2) and A2 (`PLAN.md` §17, PR #18, merged to `main` on 2026-10-01 as `9090bca`). Where §17 and an earlier PLAN section, §16 included, disagree, §17 wins (PLAN header, A2).
- The researcher's decisions of 2026-10-01 on items D1-D39 (§16), the two follow-ups to A2 the same day (the phase 2 cap is $1,250 and the T_d ceiling is 210), and the answers to the sign-off list the same day (§0.3) (`results/decisions.md`). Several decisions replace PLAN text: the game draw, the third held-out game, the service tier, `TIME_BUDGET` re-runs, the phase 2 cap and part of the sol design. A2 records the same changes in PLAN. The PLAN quotes below stay verbatim, and the Operational text says what replaces them.
- Code facts come from merged pull requests #8 and #14 (ARC patches 0001-0016), #13 (paid guard, need-phase tokens, `compacted_between`), #15 (generator 0.2.0), #16 (game draw script), #17 (option-A recordings, cost scenario, power simulation), #18 (A2: `PHASE_CAPS` and the cost run below), #19 (the guard counts billed spend), #21 (patch 0017, the ARC config freeze record, the guarded ARC launcher), #22 (D13: the 32,000 output cap on every OpenAI request, and `incomplete` responses), #25 (generator 0.3.0: D39's withheld control with stand-in bindings), #24 (the PersistGym launcher takes the paid-run lock, checks the ledger and requires a frozen PREREG; the shared `common.approval.require_paid_run` and `common/prereg.py`) and #23 (the ARC launcher checks `arc/config_freeze.json` and `arc/patches` against `origin/main` and against the §7.1 tables; it contains #24). #18, #19, #20 and #21 were merged on 2026-10-01, before the freeze; their merge commits are in the sign-off table (§0.4). #22, #25, #24 and #23 are merged after them and before the freeze, in that order; their merge commits are recorded in `results/decisions.md` after those merges, not in this file (§0.4).
- Numbers cite the committed results file they come from (each run folder has a `meta.json`). Cost forecasts come from `results/cost_model/20261001T203318Z/` (A2, merged with PR #18). That run replaces `20261001T185959Z` (PR #17) for every option-A number; its ARC tables are identical to the older run's. The ARC config hashes come from `arc/config_freeze.json` (merged with PR #21).
- Facts and their URLs are in `docs/background.md` and `docs/premise-check.md`. The few new outside facts in this file carry their own URL and check date.

### 0.2 Conventions
- **Blockquotes (`>`) are copied from PLAN as written.** No prediction or threshold inside them has been changed. Each one cites its PLAN section so the two files can be diffed. "[...]" marks an elision, and omitted table rows are named below the table (§6). Nested list items are sometimes run together on one line; their words are unchanged. Section numbers *inside* a blockquote are PLAN's own. The quotes are of PLAN as amended by A1 (as on `main` at `07e2b5c`, before A2 was merged). A2 appends **[A2]** notes to some quoted passages, at the end of a line or table cell; the quotes leave those notes out, and the Decision paragraphs here state the same decisions.
- **Text marked "Operational"** says how each quantity is computed and from which logged field (§2.1). It changes no prediction or threshold. Where PLAN can be read more than one way, it states the reading used.
- **Decisions.** Each paragraph headed "**Decision.**" states the rule the researcher decided and ends with "(decided 2026-10-01, D*n*)". A short "*Why*" follows where the choice is not obvious. §16 maps D1-D39 to their outcomes in plain words. Where a sign-off answer (§0.3) changes a decided text, the change follows it in a paragraph headed "**Changed at sign-off**". These decisions are logged in `results/decisions.md` (entries of 2026-10-01).
- "PLAN §x" always means `PLAN.md`; "§x" alone means a section of this file.

### 0.3 Sign-off: details confirmed or changed
The D items left these operational details open, and this draft had to fill them in. None of them changes a hypothesis, prediction or threshold. "Rec." is Claude's recommendation. The researcher answered every line on 2026-10-01: lines 1-11, 13 and 14 are **confirmed** as recommended, and lines 12 and 15 are **changed by the researcher**. The changed lines are written into the decided text (§4.6, §7.4, §7.7, §12 and the register, §16).

1. **Which ending decides a re-run** (§7.5, D19): the agent's own ending (`agent_exit_reason`), not the field ARC can rewrite after the game; a missing one counts as `UNKNOWN`. Rec.: yes. **Confirmed.**
2. **Unreadable scorecard** (§7.5): a finished run whose scorecard result cannot be read is re-run once, as `UNKNOWN`. Rec.: yes. **Confirmed.**
3. **Latency yardstick** (§7.5, D20): "the config's earlier counted runs" means the median of their per-run median seconds per call, over all games. Rec.: yes. **Confirmed.**
4. **3-game fallback** (§7.4, D32): the dropped game's runs leave the block-3 run order, and the other runs keep their order. Rec.: yes. **Confirmed.**
5. **NIST down for 24 h** (§7.3, D15): the drand fallback is used only after the researcher decides so in `results/decisions.md`. Rec.: yes. **Confirmed.**
6. **Notes sentence and W** (§2.1, D5): the notes sentence does not count toward W, so a notes cell and its partner drop the same turns. Rec.: yes. **Confirmed.**
7. **Lookup counting** (§2.5, D3): "no such record" uses up one of the 3 lookups; a second over-cap lookup at the same step is invalid and scores 0. Rec.: yes. **Confirmed.**
8. **sol's optional replay pairs** (§4.6, D36): the exploratory W/Σ replay pairs on sol use the D11 cells, not all 8 task cells. Rec.: yes. **Confirmed.**
9. **Who gets phase 1a's money first** (§4.2, §4.6): luna's 4 replay-off cells and controls, then sol's T_d under the §4.2 rule, and luna's exploratory replay-on cells (which run only if luna's toggle passes G0) only from what is left. At 1k output tokens per call and the simulated variance, no affordable T_d reaches the 0.80 target within $500, so this order gives sol T_d = 150 ($481.34) and no replay-on cells; putting the replay-on cells first would give T_d = 120 ($494.18). Rec.: yes. **Confirmed.**
10. **Controls and the repeat** (§2.9, §4.6, D7): the restated-at-need and single-turn controls also get repeat 1 on seeds divisible by 10. Rec.: yes, as priced (about $1.70). **Confirmed.**
11. **How the guard counts spend** (§12): at the billed estimate, the basis of every cap and forecast here (PR #19). Rec.: merge #19 before the freeze. **Confirmed;** #19 was merged on 2026-10-01.
12. **Where the $120 run guard is set, and what a run that reaches it does** (§7.7, D22; §12). As drafted: the ARC launcher sets the guard at run time and records it in each run's `meta.json`; the frozen config hashes do not cover it. A consequence: every counted run needs $120 of room in its block's `max_usd` and under the 1b cap when it starts, so once phase 1b spend passes $780 the next counted run is refused and the stop-and-ask rule applies, even when the forecast fits (G0's billed headroom is $88.14; §12). Rec.: keep it there, with no patch 0018. **Changed by the researcher:**
    - The guard stays where it is, and the $120-of-room rule stays: a counted run needs $120 of room under its block's `max_usd` and under the 1b cap when it starts; otherwise it does not start, and Claude stops and asks the researcher.
    - Spending approvals stay per block. Block 2 is the 8 counted seed-1 runs; block 3 is approved as two blocks (line 15).
    - **Hold.** Any paid run that reaches its $120 run guard (D22: every counted ARC run has one, S0+StateCarry included) ends `COST_CAP`, final as D22 decided, and places a hold. While the hold stands, no further paid run starts in either stream (line 15). Only the researcher clears it, with a line naming that run, merged into `results/decisions.md`. The grammar of that line is defined in the code that adds the hold (for example `cleared_hold: <run_id>`). That code lands as a $0 pull request before block 2.
13. **Optional S3** (§7.1): it has no frozen profile, so it runs only if an amendment first adds and freezes one. Rec.: yes. **Confirmed.**
14. **PersistGym launcher** (§12): as drafted, unlike the ARC launcher, it neither took the paid-run lock nor checked that PREREG.md is frozen. Rec.: add both before block 1; until then the one-run-at-a-time rule is kept by hand. **Confirmed.** Done by PR #24, merged before the freeze: the PersistGym launcher (`harnesses/cli.py`) takes the shared paid-run lock, refuses unless this checkout's `costs.csv` holds the last paid run's row, and requires PREREG.md to be frozen and the same blob in `HEAD` as on `origin/main`, with the same shared checks as the ARC launcher (`common.approval.require_paid_run`; §12). Under line 15, its lock becomes the PersistGym stream's own lock once the per-stream locks land.
15. **One paid run at a time vs D18's 72 h window** (§12, §7.4). As drafted: back to back, block 3's 24 ARC runs take about 60-79 h at the path games' published durations (§12), so the last one may start more than 72 h after the first, and the PersistGym main sweep cannot overlap them either. Rec.: one run at a time in blocks 1 and 2; before block 3, change the launchers so that paid runs can overlap, each holding its planned spend against the block and phase caps while it runs, and keep D18 as decided. The alternative: keep one run at a time and replace the 72 h window with "back to back in the SEED + 3 order". **Changed by the researcher:**
    - **ARC runs** go back to back, one at a time, in the SEED + 3 order. This replaces D18's "All block-3 runs start within 72 h of each other"; the rest of D18, both run orders included, is unchanged.
    - **PersistGym runs** go one at a time, but a run may play up to 16 episodes in parallel. This changes no payload and no cost. The run reserves spend for the episodes in flight, so it never exceeds its planned spend.
    - **Two streams.** The ARC stream (Gemini) and the PersistGym stream (OpenAI) may run at the same time, each with its own paid-run lock and its own approval blocks. Block 3 is approved as two blocks: `3-arc` (the 24 ARC path runs) and `3-persistgym` (the PersistGym main sweep).
    - The code for the per-stream locks and the parallel episodes lands as $0 pull requests before block 3, and the hold's code (line 12) before block 2. Until the per-stream locks land, one paid run at a time overall.
16. **Where an error re-run goes in the back-to-back order** (§7.5, D19; line 15): the re-run starts right after the run it replaces, before the next run in the block's order (SEED + 2 in block 2, SEED + 3 in block 3); the rest of the order is unchanged. Rec.: yes. **Added by Claude after the researcher's answers, to settle a point the reviews found open; confirmed by the researcher's merge of PR #4.**

### 0.4 Freeze procedure
1. **Before the freeze** (PLAN §16.3):
   - the operational slice of the free ARC analysis is done (§7.8): done;
   - the pull requests this text relies on are merged by the researcher: #18 (A2; it also sets `PHASE_CAPS` in `common/costs.py` to the caps of §12), #21 (patch 0017, config freeze record, ARC launcher), #19 (billed spend basis; PREREG.md must match `origin/main`), #20 (test timeout, housekeeping). Then `origin/main` is merged into this branch, and the "open"/"until merged" notes in §0.1, §7.1 and §12 are updated: done on 2026-10-01 (merged in the order #20, #18, #21, #19; merge commits in the table below; `origin/main` at `2b0a958` merged into this branch);
   - the pull requests that bring the code in line with the signed-off text are merged by the researcher before PR #4, in this order: #22 (D13: `max_output_tokens` 32,000 on every OpenAI step, summary and probe request, and `incomplete` responses; §6), #25 (D39: the withheld control's stand-in bindings, generator 0.3.0; §4.3), #24 (the PersistGym launcher takes the paid-run lock, checks the ledger and requires a frozen PREREG; §12) and #23 (the ARC launcher checks `arc/config_freeze.json` and `arc/patches` against `origin/main` and the §7.1 tables; §7.1, §12; it contains #24). This file already describes the code as it stands once all four are merged. Their merge commits do not exist when this text is written, so they are recorded in `results/decisions.md` after the merges, not in this file;
   - the ARC config freeze record (§7.1) is filled: done, from PR #21.
2. The researcher confirms each line of §0.3 (or changes it) and checks that each decided text below says what was decided: answered on 2026-10-01 (§0.3). A changed line is written into the text by Claude in its own commit ("m0: PREREG sign-off answers"), which the researcher checks before merging (step 4).
3. Claude makes one final commit on this branch, which changes only: the version line to `Version: 1.0`; the status line to `**Status: Frozen on <date> by <researcher> (sign-off in PR #4).**`; and the sign-off table below. The draw script (§7.3) and both paid launchers (§12; the PersistGym launcher since PR #24) refuse unless the version is a release version of at least 0.2 (no `-draft` suffix) and the status line starts with "Frozen" (one rule for all three, `common/prereg.py`).
4. The researcher merges the pull request (PR #4). Its merge commit on `main` is the **freeze commit**. It is recorded in `results/decisions.md`; it cannot be written into this file.
5. The game draw (§7.3) runs once, for the freeze commit, no earlier than 10 minutes after it: `uv run python -m arc.draw_games <freeze-commit-sha>`. Before then it exits with code 3 and is re-run later. Its output goes to `results/draw/<run_id>/` and `results/decisions.md`.
6. Only then, and only once the payload snapshot tests pass (PLAN §6, §16.2; CLAUDE.md), may the block-1 pilots (paid) be requested (PLAN §16.2), through the researcher's approval line (§12). Run metadata records the PREREG version string; a paid run under a `-draft` version is a protocol violation.

| Sign-off field | Value |
|---|---|
| Frozen by | Raimondas Lencevicius |
| Date | 2026-10-01 (the researcher's local date, UTC−4; the freeze commit's UTC time is recorded with its SHA in `results/decisions.md`) |
| Freeze commit | The merge of PR #4 into `main`; its SHA is recorded in `results/decisions.md` after the merge (step 4) |
| D-items resolved (D1-D39) | All 39, decided 2026-10-01 (§16) |
| §0.3 lines confirmed | All 15 answered on 2026-10-01: lines 1-11, 13 and 14 confirmed as recommended; lines 12 and 15 changed by the researcher and written in (§0.3). Line 16 (error re-run position) added by Claude and confirmed by the merge of PR #4 |
| Operational-slice commit used for D14, D16, D21, D22, D27, D28 | `ef251ba` (run `results/arc_public_ops/20261001T035436Z/`); SP80 and TN36 recordings added in run `results/arc_public_ops/20261001T185155Z/` (PR #17) |
| Merge commits of #18 (A2), #21 (ARC freeze), #19 (spend basis), #20 | `9090bca` (#18), `7955f11` (#21), `2b0a958` (#19), `46c61a1` (#20), all on `main` on 2026-10-01 |
| Merge commits of #22 (D13 output cap), #25 (D39 withheld control), #24 (PersistGym lock), #23 (ARC freeze check) | Merged before the freeze, in that order (step 1). Their SHAs are recorded in `results/decisions.md` after the merges; they do not exist when this text is written |
| Spend to date at freeze | $0 (`results/costs.csv` has no rows at this commit) |

## 1. Research question and order of operations
> With the model fixed, when does the harness change task **success** rather than only **cost**?
>
> Working hypothesis: harness effects on success are large when the state needed later
> - (a) is **derived**, i.e. computed from several observations rather than read from one, and
> - (b) is **not recoverable**, i.e. it cannot be re-observed from the environment, and
> - (c) is **evicted** by the harness's loss policy (window truncation or summarization).
>
> When the state can be re-queried, harness differences should turn into extra lookups and tokens instead. (PLAN §2)

**Order of operations** (PLAN §16.2, §16.3):
1. Stage 0 ($0): operational slice, ARC patches and payload snapshot tests, offline ARC games with a stub model, PersistGym build and $0 validity checks, cost model, power re-simulation.
2. PREREG freeze, then the beacon-seeded draw (§7.3), which orders the 4 fixed path games.
3. Block 1, pilots (§11), then gate G0 (§10.1).
4. Block 2, seed-1 S0+S4 (8 counted runs), then Checkpoint C (§10.3).
5. Block 3, approved as two blocks: the other 24 ARC runs (`3-arc`) and the PersistGym main sweep (`3-persistgym`), then G2 (§10.4). The PersistGym main sweep starts only after gate G1 (§10.2) has passed and been recorded (PLAN §11). [Amended 2026-10-09, see §17.6]
6. Block 4, phase 2 (StateCarry), with gates G3 and G4 (§8). [Amended 2026-10-09, see §17.6]

Each block needs the researcher's explicit approval (§12).

## 2. Definitions (PLAN §4, §5, §16.5)
> Definitions to fix in `PREREG.md` (these need the researcher's judgment): (PLAN §4)

### 2.1 Episodes, tokens and logged fields
> **One environment family.** Each episode is a sequence of about 20-32 steps.
> - Every environment step is a **new user message** containing an observation, as in ARC's harness, and the agent replies with one action. (PLAN §5)

**Operational.**
- Steps are numbered t = 1..T. The observation at step t is o_t; the agent's reply is a_t.
- **Project tokenizer:** `tiktoken` encoding `o200k_base` (version pinned in `uv.lock`). Every planned distance, the window W, the padding budget v and the survival calculator use it. Provider-reported tokens are logged next to it and are what cost is computed from (PLAN §5: "Use one tokenizer for generation and window accounting, and also log provider-reported tokens"). This encoding is part of D5.
- **`system_tokens`** counts the episode's system prompt **without** the notes sentence. The notes sentence (§5) is never counted toward W, so a notes cell and its no-notes partner (W-n-0 and W-0, Σ-n-r and Σ-0-r) evict and compact at the same steps (PR #15; §0.3, line 6).

**Logged fields this PREREG relies on.** The code tracks log these names, or commit a table that maps their names onto these.

| Field | Meaning | Written by |
|---|---|---|
| `template_id`, `template_seed`, `repeat_index` | Template identity (§2.9) | generator |
| `fact_kind` ∈ {observed, derived}; `recoverable` (bool); `distance` ∈ {near, far} | Task cell | generator |
| `control` ∈ {none, restated, withheld, single_turn} | Control condition (§4) | generator |
| `harness_cell` | F-r, F-0, W-n-r, W-n-0, Σ-n-r, Σ-n-0, W-0, Σ-0-r | harness |
| `fact_value`, `clue_values`, `rule_text` | Target value; clue values and combining rule (derived only) | generator |
| `evidence_steps`, `evidence_spans` | Steps and exact rendered text of every evidence binding (§2.3, §2.4) | generator |
| `need_step`, `options`, `correct_action` | From the dependency graph (§2.6) | generator |
| `obs_tokens[t]`, `system_tokens` | Project-tokenizer counts | generator, harness |
| `payload[t]` | Exact request body sent at step t (raw, under `results/raw/`) | harness |
| `reply_text[t]`, `action_parsed[t]` | Visible reply and parsed action | harness |
| `usage[t]` | Provider-reported input, cached input, output and reasoning tokens | API response |
| `model_returned[t]`, `reasoning_context_echoed[t]` | Echoed model string and effective `reasoning.context` | API response |
| `n_lookups`, `lookup_steps`, `n_lookups_unavailable`, `n_lookup_responses` | Lookups served, over-cap lookups, and lookup responses seen in the need payload (§2.5, §2.8) | harness, survival calculator |
| `need_phase` | Need-phase tokens and calls; `need_phase.first_step_call` is `usage[n]` (§3 H1, H2) | harness |
| `compacted_between`, `compactions[].at_step`, `compactions[].at_lookup_result` | Summary timing in Σ cells (§5) | harness |
| `success` | §2.6 | analysis |
| `S_planned`, `S_verbatim`, `S_carried`, `S` | §2.8 | survival calculator, analysis |
| `exit_status` | `ok`, `transport_error`, `echo_mismatch`, ... | harness |
| `cost_usd_list`, `cost_usd_billed_est` | From `usage` and the dated price table | analysis |

For ARC runs: `run_id`, `game_id`, `config_id` (S0, S1, S2, S4, S0+SC), `config_hash`, `fork_commit`, `patch_sha256`, `seed`, `replicate`, `is_rerun`, `rerun_of`, `exit_reason` and `agent_exit_reason` (§7.5), `levels_cleared`, `level_actions[ℓ]`, `rhae` (from ARC's online scorecard), `scorecard_id`, `n_calls`, `n_compactions`, `context_trims`, tokens (input, cached, output, reasoning), `cost_usd_list` (the harness's no-cache accounting), `cost_usd_billed_est`, `service_tier` (requested and served), `wall_clock_s` and `reported_models`.

### 2.2 Target fact, options and chance
> **Need:** asks for an action whose parameter is the target fact, chosen from K options (plan K=10, so chance = 10%). (PLAN §5)
>
> **Task cells (2 × 2 × 2 = 8):** {observed, derived} × {recoverable, not} × {near, far}, with k=1 (one target per episode). (PLAN §5)

### 2.3 Observed fact
> **Observed fact:** a value shown verbatim in one observation. (PLAN §4)
>
> **Reveal:** Observed: shows the target fact. (PLAN §5)

**Operational.**
- The generator sets `fact_kind = observed` and renders one **binding**: a sentence that names the fact's key and gives its value (for example "the relay code for vault B is 4417"). It appears in exactly one observation, `evidence_steps = [r]`. `evidence_spans` holds the exact rendered binding.
- "Shown verbatim" means that `fact_value` occurs as an exact substring of the binding.
- The `fact_value` string occurs nowhere else in the episode: not in other observations, the system prompt or the filler. There are three exceptions: (i) the need step's option list, where it is unbound and sits among 9 distractors; (ii) a lookup response in the recoverable variant (§2.5); (iii) the restated-at-need control (§4). The generator checks this by exact string search over the rendered episode and re-samples on failure. A $0 validity check re-verifies it.
- Each episode also carries 2 **distractor bindings**: other keys with values in the same format. None of them is ever needed. They stop the target binding from standing out at reveal time.

**Decision.** [Amended 2026-10-02, see §17.3] Accept the binding wording, the ban on the value string outside the three exceptions, and the 2 distractor bindings per episode. Generator 0.2.0 (PR #15) implements this:
- the distractor bindings use the target's sentence frame and sit at steps that hold no evidence in any of the 8 task cells, so every cell shows them at the same steps in the same words;
- their values come from the value range and are never an option or a clue value (audit check `distractor_bindings_valid`);
- `lookup` serves distractor keys too (§2.5).

(decided 2026-10-01, D1)

*Why:* without distractor keys the target is the only bound key, so it stands out, and a generic lookup could point only at it. If a distractor value were also an option, the rule that options occur nowhere else (§2.6) would break.

### 2.4 Derived fact
> **Derived fact:** a value computed from 2-3 observations shown at different steps. It is never shown in final form. (PLAN §4)
>
> **Reveal:** [...] Derived: shows one of 2-3 clues plus, at some step, the combining rule. (PLAN §5)

**Operational.**
- The generator sets `fact_kind = derived`. There are m ∈ {2, 3} clue bindings, each in a different observation, plus one **rule binding** that states the combining rule g in words. The rule binding may share an observation with a clue. `fact_value = g(clue_values)`, where g is a plain sum.
- The **evidence set** is all clue bindings plus the rule binding. `evidence_steps` holds their sorted steps.
- "Never shown in final form": the `fact_value` string occurs in no observation, system prompt or filler, except the need-step option list and the restated-at-need control. A lookup in the recoverable variant re-shows the clues and the rule, never the value (PLAN §5).
- **Every clue is needed:** for every proper subset of the clues (with the rule), all K options stay consistent. The oracle checks this by enumeration. An agent that kept only some of the clues is therefore at chance.
- **Clustered options** make this hold with a plain sum. The 10 options are one cluster of consecutive values, with the target at its block-balanced rank. Each addend is drawn, rank-shifted, inside its range, so that with the rule and any proper subset of the clues every option has a completion within the clue ranges.
- Clue values obey the same string rules as an observed value (§2.3). Each one appears only in its own binding, in lookup responses and in the restated control. **Two addends may be equal** (in a small share of three-clue templates; PR #15). Forcing them apart would let an agent that kept the base and one addend rule out an option, which breaks (b) below. `S_carried` then needs that value only once (§2.8).
- m is a template property, assigned from the template seed: exactly 5 templates with m = 2 and 5 with m = 3 in every complete 10-template block (§2.9).

**Decision.** [Amended 2026-10-02, see §17.3] Accept (a) the rule binding as part of the evidence set, (b) the condition that all K options stay consistent under any proper subset of clues, implemented by clustered options, and (c) the exact 5/5 split of m within each 10-template block. Partial memory is a $0 validity gate in every derived task cell (§4.4): the oracle's enumeration must find no template where a proper subset of the clues narrows the options, and each partial-memory heuristic (the base clue plus the rule with a uniform pick; "the smallest option above the base clue") must score ≤ 0.20. (decided 2026-10-01, D2)

*Why:* in generator 0.1.1, keeping only the base clue and the rule narrowed the options to one in 0.45 of templates, and the two heuristics scored 0.69 and 0.23, above the 0.20 no-memory bar; generator 0.2.0 gives 0 narrowing templates and 0.100 on both heuristics (`persistgym/DESIGN.md`, PR #15), and so does 0.3.0, whose template values are unchanged (PR #25). Clustered options remove that without modular rules. A side effect: neighbouring options differ by 1, so an arithmetic slip lands on a wrong option. The per-cell restated-derived rate at G1 shows whether the 85% ceiling still holds.

### 2.5 Recoverable
> **Recoverable:** a `lookup` action re-shows the fact (or its clues) at the cost of one step. (PLAN §4)
>
> **Lookup (recoverable variant only):** `lookup(key)` re-shows the fact, or the clues for derived facts, in the next observation. It costs one step. (PLAN §5)

**Operational.**
- When `recoverable = true`, the action list in the instructions includes a generic `lookup(key)`: "re-show an earlier record". It accepts any key that has appeared in a binding earlier in the episode, distractor keys included. Offering it therefore does not reveal which key will be needed.
- **Matching:** a key matches a binding iff it contains that binding's entity name as a whole word, ignoring case. The key is matched as written, so `key="LINDEN"`, `sample:LINDEN` and `LINDEN's freezer slot` all match LINDEN.
- **Mechanics:** if the agent replies `lookup(key)` at step t, the next user message is a **lookup response**. It contains the same binding(s) verbatim: the fact binding, or every clue binding plus the rule binding. After them comes the unchanged pending task of step t, and the whole message is padded to v tokens. The agent then acts on step t. One lookup therefore adds exactly one user message and one model call. `n_lookups` counts lookups served, "no such record" answers included; over-cap lookups (below) are counted separately in `n_lookups_unavailable`. The scripted steps, the identity of `need_step` and the success scoring do not change.
- Every lookup response carries the marker line `EVENT: LOOKUP RESULT`, and no scripted observation does (the generator checks both). This is how §2.8 leaves lookup responses out.
- A key whose records have not been shown yet answers "no such record": a key that never appears, or the target's key before its reveal. This also costs one step and counts as one of the lookups.
- **Cap:** at most 3 lookups per episode. A 4th answers "lookup unavailable": it costs one step, is not scored, and the pending step is asked again. A second over-cap lookup at the same pending step is an invalid action (§2.6). This keeps every episode finite (§0.3, line 7, with "no such record" above).
- When `recoverable = false`, `lookup` is not in the action list. A `lookup(...)` reply is an invalid action: it scores 0 at the need step, and at a routine step it is logged and the episode continues.

**Decision.** [Amended 2026-10-02, see §17.3] Accept the generic lookup over any earlier key, the lookup response merged with the pending task (one extra step), the cap of 3, and the lenient whole-word match, with "no such record" and "lookup unavailable" as above. (decided 2026-10-01, D3)

*Why:* a generic lookup avoids cueing the target. Strict key matching made near-miss keys cost extra turns that are not about memory, and those turns feed H1's cost outcome. Scoring a 4th lookup as a wrong answer would turn a lookup habit into a success penalty in the recoverable cells (Penalty_R in H1).

### 2.6 Needed, live and success
> **Needed:** the step at which the fact determines the only correct action. "Needed" and "live" come from the generator's dependency graph, never from agent trajectories. (PLAN §4)

**Operational.**
- The generator's dependency graph has one node per scripted step and edges from evidence steps to the need step. `need_step` = n is the unique step whose correct action depends on the target fact. `correct_action` = choose(`fact_value`).
- `options` lists K = 10 distinct values, exactly one of which equals `fact_value`, in the clustered form of §2.4. The distractor options have the same format and, like the value, occur nowhere else in the episode.
- **Live:** the fact is live on steps [min(`evidence_steps`), n]. No other step's correct action depends on it, and the generator checks this on the graph. Routine steps depend only on their own observation (PLAN §5).
- **Success:** `success = 1` iff `action_parsed` at the need step equals `correct_action`. If the agent looks something up at the need step, its first non-lookup action is scored; a lookup refused as invalid (§2.5) is the scored action and scores 0. Unparseable, invalid or missing actions score 0, and so does a step response with status `incomplete`, which is an invalid action at any step (§6, PR #22). Accuracy on routine steps is logged as `routine_acc`, a competence check, not an outcome.
- **Parser** (written by the harness track, frozen with the payload snapshot tests, the same in all cells): the need step accepts either the option's letter or its value. When a reply has no `ACTION:` line, the parser falls back to the last known `verb(arg)` in the reply.

**Decision.** Accept scoring the first non-lookup action and scoring invalid output as 0, plus the two parser rules above (letter or value; fallback to the last `verb(arg)`). (decided 2026-10-01, D4)

*Why:* scoring invalid output as failure keeps every episode in the analysis; the failure labels (§9.7) separate format errors from memory failures afterwards. Both parser rules were already in the generator and are now registered rather than implicit.

### 2.7 Near and far
> **Near / far:** the reveal lies inside / beyond the harness eviction threshold W, in tokens. (PLAN §4)
>
> near = reveal about 4 steps before need; far = reveal beyond W. (PLAN §5)
>
> "Far" defined by observation tokens alone, so eviction does not depend on reply length; survival checked against the payload actually sent. (PLAN §16.5)

**Operational.** Let n = `need_step`, r_first = min(`evidence_steps`), r_last = max(`evidence_steps`), sys = `system_tokens` (§2.1), and O(a, b) = Σ_{t=a..b} `obs_tokens[t]`.
- **Far:** sys + O(r_last, n) > W. Replies only add tokens, and a drop-oldest window keeps a contiguous suffix of turns. So every window cell drops all of the evidence before the need step, whatever the agent writes. In summary cells the payload must exceed W at some step after r_last and no later than n, so the evidence has passed through a summary by the need step (the trigger is defined in §5). The generator places far evidence by observation tokens alone, with a margin, which implies this inequality.
- **Near:** every evidence step lies in [n − 6, n − 1]. An observed fact's reveal sits at n − 4. Derived clues and the rule are spread over [n − 6, n − 1]. In addition, sys + O(r_first, n) + (n − r_first) × R_plan ≤ W, with a planning allowance of R_plan = 1,000 tokens per visible reply. Near evidence is *planned* to survive in window cells. Actual survival is checked on the payload sent (`S_verbatim`, §2.8).
- Near and far are properties of the rendered template, not of the harness. The same episodes run in every harness cell (PLAN §5, fully crossed). In F cells, "far" only places the evidence far back; nothing is evicted.
- **Shared skeleton:** all 8 task-cell renderings of a template share T, `need_step` n, the routine steps and the filler. They differ only in where the evidence bindings sit, in the bindings themselves (observed vs derived), and in whether `lookup` is offered. Near and far renderings therefore have the same length, which H1's token reading relies on (§3 H1, D8).

**Decision.** Accept the far inequality, the near window [n − 6, n − 1] with R_plan = 1,000, the shared skeleton (same T and n in all 8 task cells of a template), and `o200k_base` as the project tokenizer. The survival calculator and the harness both count sys toward W (`window_counts_system_prompt = true`), without the notes sentence. (decided 2026-10-01, D5)

*Why:* counting sys in both places stops W from being counted two ways. Near cells tolerate visible replies far longer than R_plan, so R_plan = 1,000 is safe. W is defined in project tokens, so a mismatch with the providers' tokenizers affects only cost estimates.

### 2.8 Survives (S), carried and rescued
> **Survives (S):** whether the fact (or all its clues) is still in the context the harness sends at the need step. Computed from token positions for window harnesses. Measured by string match for summary and notes, since those depend on what the model writes. (PLAN §4)

**Operational.** All quantities use `payload[n]`, the **first** request at the need step, sent before any lookup response.
- **`S_planned`** (computed before running, by the survival calculator): 1 in F cells. In window cells it is 1 for near and 0 for far, by §2.7, from `obs_tokens`, `system_tokens` and W. In summary cells it is 0 for far and left unset for near, because whether a summary fires between the evidence and the need step depends on reply lengths (§5).
- **`S_verbatim`** = 1 iff every string in `evidence_spans` occurs in a user message of `payload[n]`, excluding the need observation itself and any lookup response. Lookup responses are recognised by their `EVENT: LOOKUP RESULT` marker (§2.5). So a lookup taken before the need step cannot make evicted evidence count as surviving.
- **`S_carried`** (cells with notes or summaries, when `S_verbatim` = 0) = 1 iff text the model wrote and that is still in `payload[n]` contains the right string as a whole-word match. That text is the summary bridge message plus the retained assistant replies. The match uses the regex `(?<![0-9A-Za-z])VALUE(?![0-9A-Za-z])`. For an observed fact the string is `fact_value`. For a derived fact it is `fact_value`, or else every value in `clue_values` (an addend that occurs twice is needed once; the rule is not required). Lookup responses and the need observation are excluded.
- **`S`** = `S_verbatim` OR `S_carried`.
- **Window accounting ignores replayed reasoning.** W counts project-tokenizer tokens of the system prompt (without the notes sentence), the observations and the visible replies only. In replay cells, reasoning items travel with the turns they belong to and are dropped with them. This keeps W-n-r and W-n-0 on the same eviction rule, and it matches the identical-payload replay toggle (§6).
- **Accounting check.** Two kinds of mismatch are kept apart, because only one of them is a bug.
  - *Bugs:* in window cells, `S_verbatim` must equal the survival recomputed by replaying the drop-oldest rule on the project-token counts of the turns actually sent. In window cells at far distance, `S_verbatim` = 1 is impossible by §2.7. Any episode that breaks either condition is a window-accounting bug, and analysis stops until it is found.
  - *Expected near losses:* in near window cells, `S_planned` = 1 but `S_verbatim` = 0 can happen without a bug, when visible replies longer than R_plan or lookup responses push the evidence out. These episodes are counted per cell, reported, and analysed by their assigned cell (§13). If they exceed 2% of any near window cell in the block-1 pilots (pooled tokens only, §11), R_plan or W is re-tuned under §4.2 before the main sweep.
- **Carried, used, rescued** (PLAN §5, §10): among episodes with `S_verbatim` = 0, P(carried) = mean `S_carried`; P(used | carried) = mean `success` where `S_carried` = 1; P(rescued | not carried) = mean `success` where `S_carried` = 0, split by whether a lookup was taken. Chance is 0.10. Episodes with `S_verbatim` = 1 give the residual at S = 1.

**Decision.** Accept whole-word string matching on the value or all clues (rule not required), the exclusion of replayed reasoning from W, the bug stop, and the 2% pilot re-tuning trigger for expected near losses. The generator's older carried matcher (a 200-character window around the entity name) is replaced by the regex above. (decided 2026-10-01, D6)

*Why:* with clustered options (§2.4), partial carry is worth nothing, so no "base clue only" category is needed. String match misses paraphrased carry, so P(carried) is a lower bound.

### 2.9 Templates, repeats and seeds
> **Templates.** A template is one sampled skeleton: surface story, fact values, filler. Each template is rendered into **all 8 task cells and all harness cells** (fully crossed). All contrasts are therefore within-template, and template fixed effects absorb difficulty. Add templates rather than seeds: run 1 repeat per template × cell, and 2 repeats on a 10% subset to estimate within-template noise. (PLAN §5)
>
> Pilot templates use a disjoint seed range. (PLAN §16.5)

**Operational.**
- `template_seed` ranges never overlap: main [0, 50,000), taken in order from 0; validity and the G1 spot-check [50,000, 60,000); pilots [90,000, 100,000). $0 checks may use any range. The generator refuses indices outside a range.
- **Balance blocks:** the generator balances option letter, target rank and (for derived facts) m within each block of 10 consecutive seeds, counted from the range start. Template counts are therefore multiples of 10, so every block is complete. On sol this holds for both T_d and T_o = T_d / 3, because T_d is a multiple of 30 (§4.2).
- **Repeats:** main templates whose seed is divisible by 10 also get `repeat_index` = 1, on **both** luna and sol, controls included (§0.3, line 10). Primary analyses use `repeat_index` = 0 only. Repeat 1 is used only to estimate within-template noise.
- Provider sampling is not seeded. Repeats measure that noise.

**Decision.** Seed ranges main [0, 50,000) from 0 in complete 10-template blocks, validity [50,000, 60,000), pilots [90,000, 100,000); the 10% repeat subset (PLAN §5) on both luna and sol; primary analyses on repeat 0 only. The proposal to drop the repeat subset on sol was rejected. (decided 2026-10-01, D7)

*Why:* starting at 0 keeps the generator's balance blocks whole. Keeping sol's repeats costs about $24.85 at the central sol size (T_d = 120, 1k output tokens per call; `results/cost_model/20261001T203318Z/optA_sizing_1a.csv`), and they are the only estimate of within-template noise on sol.

## 3. Hypotheses (PLAN §4)
> Kill and equivalence rules below use 90% CIs from a template-level cluster bootstrap on the probability scale. (PLAN §4)

In this section, p(cell) means the mean `success` over the episodes in that cell, using repeat 0 and excluding §13 exclusions. Bootstrap details are in §9.1.

### H1: recoverability turns a success penalty into a cost penalty
> Model: gpt-6-luna (primary). Replication on gpt-6.1-sol if the budget allows (adds cells W-0 and W-n-0 on sol, about 640 episodes). **[A1]** Removed from the MVP: re-costed at about $430-610 at Flex with cache writes, not $30-230 (§16.1). Revisit as an extension.
>
> Comparison: an observed fact at far distance, window harness **without** notes (W-0, so S=0 by construction), vs full history (F-0). W-n-0 is reported alongside it as the notes-rescue condition.
>
> **Predictions:**
> - If the fact is **not recoverable**, success drops by at least 25pp.
> - If it is **recoverable**, success stays within 5pp, but lookups and total tokens rise by at least 30%.
>
> **Falsified or kill** if the difference between the two penalties is below 10pp, with the 90% CI upper bound below 15pp. In that case drop the "success vs cost" framing. (PLAN §4)
>
> H1's non-recoverable arm reported as a manipulation check; the confirmatory test is the difference of penalties. (PLAN §16.5)

**Operational.**
- Model gpt-6-luna. Cells F-0 and W-0, with W-n-0 reported alongside. Task cells: observed × far × {not recoverable (NR), recoverable (R)}. [Amended 2026-10-03, see §17.4; amended 2026-10-09, see §17.6]
- Penalty_NR = p(F-0, NR) − p(W-0, NR). Penalty_R = p(F-0, R) − p(W-0, R). **Δ_H1 = Penalty_NR − Penalty_R.**
- **Manipulation check:** Penalty_NR ≥ 25pp (point estimate), reported with its CI.
- **Confirmatory test:** Δ_H1 (Holm family, §9.4).
- **Recoverable success prediction:** |Penalty_R| ≤ 5pp (point estimate).
- **Lookups prediction:** mean `n_lookups` in W-0 divided by mean `n_lookups` in F-0, both in the observed-far-R cell, is ≥ 1.30. If F-0 has no lookups at all, the ratio is undefined, and the prediction is met iff the lower bound of the 90% CI of the difference (W-0 − F-0) is above 0.
- **Tokens prediction (primary reading, need phase):** let N(h, d) be the mean, over observed-R episodes in harness h at distance d, of `need_phase.tokens`: provider-reported input tokens (cached included) plus output tokens (reasoning included), summed over every call from the first call at the need step through the call that returns the scored action, lookup round-trips included. The prediction is met iff R_need = [N(W-0, far) / N(F-0, far)] / [N(W-0, near) / N(F-0, near)] ≥ 1.30 (point estimate).
- **Secondary token readings, reported next to it:** R_tok, the same ratio on mean provider-reported total tokens per episode, T(h, d); and the literal ratio T(W-0, far) / T(F-0, far).
- **Kill** (as written): Δ_H1 < 10pp (point estimate) **and** the upper bound of its 90% CI < 15pp.

**Decision.** Need-phase tokens (R_need) are the primary reading of "total tokens rise by at least 30%"; R_tok and the literal ratio are secondary and reported; the zero-lookup rule is kept. (decided 2026-10-01, D8)

*Why:* the literal ratio cannot reach 1.30, because the window caps W-0's input below F-0's even when W-0 looks things up (PR #7 review). A difference-in-differences of episode totals removes the cap but not the denominator problem: an episode makes about 28 calls (PLAN §12), so each lookup adds only about one call in 28, and an episode total can rise by only a few percent per lookup within the 3-lookup cap. This is stated before any data. Need-phase tokens cancel the window cap through the near/far ratio and follow the extra calls at the need step, so 1.30 is reachable. R_need is therefore driven largely by the same behaviour as the lookups prediction. This reinterprets PLAN's "total tokens".

### H2: reasoning replay carries derived state
> Model: gpt-6.1-sol, plus gpt-6-luna if the M0 pilot shows it honours `all_turns`. Arms: full history, `reasoning.context` = `all_turns` (F-r) vs `current_turn` (F-0).
>
> **Predictions:**
> - Less than 3pp difference on observed facts.
> - On derived facts at far distance: at least 8pp more success with replay, or, if success does not move, at least 25% more reasoning tokens in the no-replay arm (the model re-derives what it no longer sees).
>
> **Falsified** if the derived-fact success effect is under 3pp *and* the token effect is under 10%. **Equivalence** (treated as "no effect"): the 90% CI of the success effect lies inside ±8pp *and* the token effect is under 10%. (PLAN §4)

**Operational.**
- The **primary** model is gpt-6.1-sol. Cells F-r vs F-0 on the D11 task cells: derived × far × {R, NR} for T_d templates and observed × far × {R, NR} for the first T_o of them, with no near cells (§4.2). If luna passes the G0 toggle check (§10.1), its H2 run is reported as a replication outside the Holm family.
- **Echo:** any episode in which some response's `reasoning_context_echoed` differs from the requested value is excluded (CLAUDE.md). If more than 5% of a cell's episodes are excluded, the run stops and the researcher is told. [Amended 2026-10-02, see §17.2]
- **Observed facts:** Δ_obs = p(F-r) − p(F-0), pooled over the 2 observed-far task cells run on sol. Prediction: |Δ_obs| < 3pp (point estimate), reported with its 90% CI.
- **Derived, far:** Δ_der = p(F-r) − p(F-0), pooled over derived × far × {R, NR}. Prediction: Δ_der ≥ 8pp.
- **Token effect:** TE = (mean need-step reasoning tokens in F-0) / (mean need-step reasoning tokens in F-r) − 1, over derived-far episodes, using the reasoning tokens of `need_phase.first_step_call` (`usage[n]`, the need step's first call). TE is a ratio of means with template-cluster bootstrap intervals (§9.1). The log-link model of §9.5 gives the model-based estimate, which must agree in sign (D26). Prediction (the alternative branch): TE ≥ 25%. Total reasoning tokens per episode are reported as a secondary measure.
- **Falsified:** Δ_der < 3pp **and** TE < 10%, both as point estimates.
- **Equivalence:** the 90% CI of Δ_der lies inside (−8pp, +8pp) **and** TE < 10% (point estimate).
- **"Signal"** for running the W/Σ replay pairs (PLAN §7: "The W/Σ replay pairs run only if H2 shows signal") means H2 is not falsified: Δ_der ≥ 3pp or TE ≥ 10%.

**Decision.** [Amended 2026-10-02, see §17.3] Need-step reasoning tokens are the primary token measure; "under 3pp" and "under 10%" are judged on point estimates; Δ_der pools over recoverability; sol is the only confirmatory model; "signal" means not falsified. Under D11, Δ_obs pools the 2 observed-far cells only, which narrows the observed-fact prediction to far distance. (decided 2026-10-01, D9)

*Why:* need-step reasoning targets the re-derivation step. An episode total would mix in any global "thinks less with replay" effect; on ARC, reasoning per call differs about fivefold between the harnesses (25,707 vs 4,726 reasoning tokens per action, token-weighted, over 8 recorded games; `results/arc_public_ops/20261001T035436Z/summary.md`). With observed-far cells on T_o = T_d/3 templates, the observed check is weak: with no true difference, |Δ_obs| < 3pp holds in only 0.35-0.39 of simulated runs at T_d = 120, with a 90% CI half-width of 9.4-11.4pp (`results/power_sim/20261001T190327Z/h2_sol_power.csv`). So Δ_obs is reported with its CI.

### H3: little residual cost of multi-turn structure when the fact survives
> Comparison: at S=1, far distance, multi-turn full history vs the position-matched single-turn control. The control has the same tokens and the fact at the same offset, but in one prompt.
>
> **Prediction:** the difference is at most 5pp. We report it either way. It bounds how much of any effect is "needle-in-a-haystack" retrieval rather than state persistence. (PLAN §4)

**Operational.**
- Model gpt-6-luna (PLAN §7 lists H3 among luna's high-N runs). The multi-turn arm is F-0 in the far, not-recoverable cells, observed and derived pooled. S = 1 there by construction.
- **Control construction:** the system prompt is unchanged. One user message holds o_1..o_n in order. Each observation is followed by the oracle's correct routine action, written as a plain "Agent: ..." line, and the message ends with the need-step question. The evidence sits at the same observation-token offset from the need question as in the multi-turn episode. Reply tokens differ, because the control uses oracle-length replies.
- **Δ_H3** = p(single-turn control) − p(F-0, multi-turn). The prediction holds iff the upper bound of the 90% CI of Δ_H3 is ≤ 5pp, i.e. one-sided non-inferiority at α = 0.05. The result is reported either way.

**Decision.** Accept the NR-only scope, oracle routine replies in the control, F-0 as the multi-turn arm, and the one-sided reading. (decided 2026-10-01, D10)

*Why:* a single prompt cannot serve a lookup, so single-turn controls exist only for non-recoverable cells (the generator refuses the others). Oracle replies make the control independent of any model run, at the cost of slightly shorter evidence-to-need gaps than real replies, which favours the control a little.

### H4: ARC path decomposition (Gemini 3.8 Flash, high thinking)
> Path: S0 → S1 → S2 → S4, defined in §8.2.
>
> **Prediction A (design review):**
> - Swapping drop-oldest for summary compaction (S0→S1) accounts for at least 1/3 of the S0→S4 gap.
> - The replay step (S2→S4) accounts for at most 1/2.
> - Removing the notes instruction (S1→S2) accounts for little or nothing, i.e. within ±10% of the gap.
>
> **Prediction B (competing; prior-art check):** the replay step accounts for at least 1/2. This reading comes from the published gap growing with reasoning effort (+9, +20, +25pp at low, medium, high).
>
> We register both and report which one the data supports. With 4 games × 2 seeds this is **descriptive**. Shares get bootstrap intervals over game-seed units, and we make no significance claims.
>
> **Kill the ARC leg** if the measured S0→S4 gap, averaged over the 4 games, is below 10 RHAE points. (PLAN §4)

**Operational.** [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6; amended 2026-10-10, see §17.7]
- RHAE per counted run is the per-game score on ARC's online scorecard (`rhae`). Counted runs are defined in §7.5.
- A **unit** u = (game, replicate) over the 4 path games of §7.2; there are 8. For config c, R̄_c is the mean RHAE over the 8 units.
- **Gap** G = R̄_S4 − R̄_S0. Step shares: σ_loss = (R̄_S1 − R̄_S0)/G, σ_notes = (R̄_S2 − R̄_S1)/G, σ_replay = (R̄_S4 − R̄_S2)/G. They sum to 1.
- **Prediction A holds** iff σ_loss ≥ 1/3 **and** σ_replay ≤ 1/2 **and** −0.10 ≤ σ_notes ≤ 0.10 (point estimates). **Prediction B holds** iff σ_replay ≥ 1/2. The report says which hold: both (possible only at exactly 1/2), one, or neither.
- **Intervals:** 10,000 bootstrap resamples of the 8 units, with replacement, keeping a unit's four configs together; percentile 90% intervals. The fraction of resamples with G ≤ 0 is also reported. Descriptive only.
- Shares are reported only if G ≥ 10 RHAE. Otherwise kill criterion 4 fires (§10.4), and the table reports levels and RHAE without shares.
- **Optional S3** (PLAN §8.2), if run, is exploratory and stays out of the shares.
- **Sensitivity analyses:** scoring the original errored runs instead of their re-runs (§7.5); excluding units that contain a `COST_CAP` ending (§7.7). (The v0.1 sensitivity analysis without games whose published Standard run ended early is dropped: under D14 no path game has such an ending.)

**Decision.** Judge Predictions A and B on point estimates, with the bootstrap intervals shown next to them, and withhold the shares when G < 10 RHAE. (decided 2026-10-01, D34)

*Why:* point estimates fit "descriptive" and "no significance claims" with 8 units. When G is small, each share's denominator is near 0, so shares can take any size or sign; kill criterion 4 fires at G < 10 anyway.

### H5: the Adapter advantage grows with level depth
> The Adapter's advantage in P(clear level ℓ | reached ℓ) is larger at levels ≥4 than at levels 1-2.
> - Tested first on ARC's published public-set runs (free; §8.1).
> - Then on our runs. (PLAN §4)

**Operational.** [Amended 2026-10-09, see §17.6]
- One observation per (run, level ℓ). **Reached(ℓ)**: the run took at least one action on ℓ (`level_actions[ℓ]` > 0). **Cleared(ℓ)**: the run completed ℓ. Analysis is conditional on reached.
- Depth bands: early = levels 1-2, deep = levels ≥ 4. Level 3 is reported but left out of the contrast.
- **Model** (PLAN §10): logistic regression, cleared ~ harness × band + game fixed effects, among reached levels. A_b is the Adapter-minus-Standard difference in P(clear | reached) in band b, on the probability scale (average marginal effect).
- **H5 contrast:** A_deep − A_early > 0 (point estimate), with a 90% interval from a game-cluster bootstrap (10,000 resamples). Descriptive, like H4 (PLAN §10).
- **Data:** (a) the published Gemini 3.8 Flash high-effort public-set runs, one per game and harness, 25 games, analysed in the hypothesis slice *after* the freeze commit (PLAN §16.3). Other efforts and models are exploratory. (b) Our runs, S0 vs S4 on the 4 path games.
- **Sensitivity:** drop levels at which a run ended by an (inferred) error rather than by budget.
- **Not a blind test on the published runs.** Per-game scores for both harnesses (`docs/background.md` §4) and at least one per-level ending (LP85, PLAN §16.4) were seen before this draft. The operational slice also inferred where each published run ended, which reveals the last level each run reached. H5 on published runs is therefore a pre-specified analysis of partly seen data. Only H5 on our own runs is a test on unseen data. [Amended 2026-10-09, see §17.6]

**Decision.** Reached = at least one action on ℓ; two bands (1-2 and ≥ 4) with level 3 left out of the contrast; the probability-scale average marginal effect with a game-cluster bootstrap; high effort as the only registered published-data analysis. (decided 2026-10-01, D35)

*Why:* the bands follow H5's own wording, and high effort matches H4 and the path study. "At least one action" avoids counting a run that ended right after clearing ℓ − 1 as a failure to clear ℓ. Per-level data exist in the slice's `per_run.csv` but were not tabulated by harness, so the hypothesis slice stays after the freeze.

## 4. PersistGym-lite tasks and controls (PLAN §5)

### 4.1 Steps, volume and cells (as written)
> **Step types:**
> - **Routine:** the correct action depends only on the current observation. These keep the agent engaged and give a baseline competence check.
> - **Reveal:** Observed: shows the target fact. Derived: shows one of 2-3 clues plus, at some step, the combining rule.
> - **Need:** asks for an action whose parameter is the target fact, chosen from K options (plan K=10, so chance = 10%).
> - **Lookup (recoverable variant only):** `lookup(key)` re-shows the fact, or the clues for derived facts, in the next observation. It costs one step.
>
> **Volume control:** every observation is padded to a fixed token budget v with realistic, irrelevant log text. Distance in tokens is then fixed by distance in steps. Use one tokenizer for generation and window accounting, and also log provider-reported tokens.
>
> **Task cells (2 × 2 × 2 = 8):** {observed, derived} × {recoverable, not} × {near, far}, with k=1 (one target per episode). Start with W ≈ 24k tokens and v ≈ 1.5k, then tune in M1 so that contexts stay ≤ 64k:
> - near = reveal about 4 steps before need;
> - far = reveal beyond W. (PLAN §5)

### 4.2 Tuning rules for W, v and template counts (PLAN §16.5)
> W, v and template counts stated as tuning rules applied in M1, not as fixed numbers. The M1 power re-simulation also sizes sol templates for H2's ±8pp equivalence test. (PLAN §16.5)

**Operational.**
- **W, v, T:** start at W ≈ 24k and v ≈ 1.5k. At M1, choose W, v and the episode length T using only $0 checks and validity runs (oracle, restated-at-need, fact-withheld, pooled tokens), never main-cell success. Three conditions must hold:
  1. The largest F-cell payload is ≤ 64k project tokens.
  2. Every far rendering meets the far inequality and every near rendering meets the near inequality (§2.7).
  3. The validity gate passes (§4.4).

  The chosen values are recorded in `results/decisions.md` before the M2 sweep. Because the rule is pre-registered, this is not an amendment.
- **Template counts:** the M1 power re-simulation (§9.8) uses the variance measured in the validity runs.
  - **luna:** about 100 templates per cell (PLAN §7). The count is the smallest multiple of 10 with simulated power ≥ 0.80 both for Δ_H1 = 10pp (H1) and for H3's 5pp non-inferiority bound when the true Δ_H3 = 0, within the phase-1a cap. [Amended 2026-10-09, see §17.6]
  - **sol design:** F-r vs F-0 on the 2 derived-far task cells for T_d templates, and on the 2 observed-far task cells for the first T_o = T_d / 3 of them. There are no near cells on sol. T_d is always a multiple of 30, so T_o is a multiple of 10 and every balance block is whole (D7). The central case is T_d = 120 and T_o = 40: 640 episodes, plus 64 repeat episodes (§2.9), 704 in all.
  - **sol count:** T_d is the smallest such value with probability ≥ 0.80 that the 90% CI of Δ_der lies inside ±8pp when the true Δ_der = 0, within the phase-1a cap.
  - **sol ceiling: T_d ≤ 210** (T_o = 70). T_d may be raised above the central 120 only before the sol main sweep starts and before any H2 outcome has been computed. It never changes after that. A T_d that the 1a cap in force ($500, §12) does not afford also needs the researcher to raise the 1a cap first.
  - **Order within the 1a cap** (§0.3, line 9): T_d is sized after luna's 4 replay-off cells and its controls; luna's replay-on cells (§4.6) run only from what is left. At the simulated variance this already binds at 1k output tokens per call, because no affordable T_d reaches 0.80.
- If the cap does not allow 0.80, the largest affordable count is used and the achieved power is stated in the results. A sol result that is neither equivalent nor falsified is then reported as **inconclusive**, not as "no effect".
- T_d and T_o are recorded in `results/decisions.md` before the sol main sweep starts (§17: a value set by a pre-registered rule, not an amendment).

**Decision.** [Amended 2026-10-02, see §17.2] Keep the 0.80 power target and the "largest affordable count, else inconclusive" rule. Run sol on derived-far cells for T_d templates plus observed-far cells for T_o = T_d/3 of them, with no near cells; the central T_d is 120, and T_d may be raised, in multiples of 30, up to 210 only as stated above. (decided 2026-10-01, D11; the ceiling of 210 is the researcher's follow-up to A2 the same day, replacing 200)

*Why:* Δ_der and TE use only the derived-far cells. The derived-near cells feed no H2 quantity, and the observed-near cells feed only Δ_obs. The same number of episodes therefore buys much more power for Δ_der. In the committed simulation (`results/power_sim/20261001T190327Z/h2_sol_power.csv`: template SD 1.0 on the logit scale, 1,000 replications, success under F-0 of 0.8 or 0.6):

| T_d (T_o) | 90 (30) | 120 (40) | 150 (50) | 180 (60) | 210 (70) |
|---|---|---|---|---|---|
| One-sided bootstrap test at α = 0.0125, true +8pp, p_F0 = 0.8 | 0.463 | 0.606 | 0.695 | 0.799 | 0.870 |
| Same, p_F0 = 0.6 | 0.308 | 0.414 | 0.489 | 0.537 | 0.645 |
| TOST equivalence at ±8pp, true 0, p_F0 = 0.8 | 0.348 | 0.539 | 0.655 | 0.764 | 0.866 |
| Same, p_F0 = 0.6 | 0.074 | 0.278 | 0.378 | 0.542 | 0.675 |
| Phase 1a forecast, 8 luna cells (USD) | 425.85 | 494.18 | 562.51 | 630.83 | 699.16 |
| of which sol's repeat subset (USD) | 18.63 | 24.85 | 31.06 | 37.27 | 43.48 |
| Phase 1a forecast, luna's 4 replay-off cells only (USD) | 344.69 | 413.02 | 481.34 | 549.67 | 617.99 |

The test's size at a true 0 is 0.010-0.018, and its false-equivalence rate at a true +8pp is 0.028-0.063. α = 0.0125 is the worst step of the Holm family (§9.4). Every column is an allowed T_d; 210 is the ceiling. So the 0.80 TOST target is out of reach at the central size, and an H2 result may be inconclusive. Costs: this design departs from PLAN §5 and §7 ("fully crossed", "all 8 task cells") for sol, and it narrows H2's observed-fact prediction to far distance (§3 H2).

The cost rows are billed forecasts at 1k output tokens per call, with luna's controls per D36 and the D7 repeats on luna and sol (`results/cost_model/20261001T203318Z/optA_sizing_1a.csv`). "8 luna cells" means all 8 harness cells of §5 on luna, the replay-on cells included; the replay-off cells are F-0, W-n-0, Σ-n-0 and W-0. Against the $500 cap, the largest T_d that fits is: with 8 luna cells, 120 at 1k output tokens per call and none at 2k or 3k; with luna's 4 replay-off cells, 150 at 1k, 90 at 2k and none at 3k (`option_a_summary.md` in the same run). These are forecasts; the block-1 pilots measure tokens per call before block 3 is approved.

### 4.3 Controls (as written)
> **Controls, on the same templates:**
> - **Position-matched single-turn:** the same token sequence flattened into one prompt, with the fact at the same offset. Used for H3.
> - **Restated-at-need:** the fact is repeated in the need-step observation. This is the ceiling with memory taken out of the problem. (PLAN §5)

**Operational.** The single-turn control is built as in §3 H3, for the 4 non-recoverable task cells only. Restated-at-need appends the evidence bindings verbatim to the need observation (for a derived fact, the clue and rule bindings, not the value); it runs as full F-0 episodes on all 8 task cells. The **fact-withheld** control used by the validity gate replaces every evidence binding with a distractor binding of equal token length.

**As implemented** (generator 0.3.0, PR #25). [Amended 2026-10-02, see §17.3] The fact-withheld control replaces every **fact and clue binding** with a binding of equal token length for a **stand-in entity**, in the same sentence frame and at the same step: an observed fact's binding becomes the same sentence about the stand-in, with the stand-in's own value, and each clue binding of a derived fact becomes the same clue about the stand-in, with the stand-in's own clue value.
- The stand-in is another entity of the episode's skin whose name has the target's token length. It is never one of the episode's distractor keys (§2.3), and its name never contains the target's name or is contained in it.
- The stand-in's value, and for a derived fact its clue values (which sum to that value), are never an option, a clue value of the target or a distractor value.
- So each stand-in binding has the token length of the binding it replaces, every observation keeps its base observation's token count (exactly v) and log filler, and the withheld episode differs from the base episode of its task cell only inside these bindings. No scripted observation before the need step names the target, and a `lookup` of the target's key answers "no such record" (§2.5).
- The **rule sentence** of a derived fact, which states the combining rule and names no entity, is **kept verbatim** where the base episode shows it. So the code reads "every evidence binding" above as every fact and clue binding: the rule binding, which is part of the evidence set (§2.4), is not replaced.

### 4.4 Validity gate G1, per model (as written, plus A1)
> - The programmatic oracle, which knows the fact, scores 100%. This is a generator sanity check.
> - The LLM on restated-at-need scores ≥ 85% (enough headroom).
> - The LLM with the fact withheld scores ≤ chance + 10pp = 20%, so the fact is actually needed.
> - The researcher spot-checks 20 episodes per cell for shortcuts, e.g. the fact being inferable from filler. (PLAN §5)
>
> Add $0 validity checks: a programmatic shortcut audit, and no-memory heuristic baselines (most frequent option, last-seen option) that must score ≤ chance + 10pp. (PLAN §16.3)

**Operational.** Validity runs use harness cell F-0 and the validity seed range (§2.9). The 85% and 20% thresholds apply to the pooled rate over the 8 task cells, and per-cell rates are reported. The spot-check uses generated episodes from the validity range; the researcher reviews them without model output. [Amended 2026-10-02, see §17.3]

**Heuristic baselines** ($0; 1,000 generated episodes per task cell; each must score ≤ 20% in **every** task cell):
- **Position:** always choose the first option; always choose the last option.
- **Most frequent option:** on a disjoint set of 1,000 generated episodes of the same task cell, find the value and the list position that are most often correct; predict them on the test episodes.
- **Last-seen option:** on the fact-withheld rendering (§4.3), choose the option whose string occurs latest in the episode text before the option list, and a random option if none occurs.
- **Partial memory** (derived cells, D2): the base clue plus the rule with a uniform pick over the options it leaves; the smallest option above the base clue. In addition, the oracle's enumeration must find no template where a proper subset of the clues narrows the options.

A literal "last-seen" or "most frequent in the episode" heuristic on the normal rendering is not a no-memory baseline here: under §2.3 the target is the only option string that occurs before the option list, so such a heuristic recalls the fact and would score near 100% on observed cells. That is why it runs on the fact-withheld rendering, where any option string found before the list is a leak.

**Decision.** [Amended 2026-10-02, see §17.3] Restated-at-need for a derived fact restates the clues and the rule, not the value; the fact-withheld control uses equal-length distractor bindings; validity runs use F-0; the 85% and 20% LLM thresholds apply to the rate pooled over the 8 task cells; the heuristic baselines above, including D2's partial-memory heuristics, apply per task cell. (decided 2026-10-01, D39)

*Why:* restating the clues keeps the derivation in the ceiling, which is the right ceiling for derived cells. Block balance pins the position and frequency baselines at exactly 0.10, so only the paid withheld run and the researcher's spot-check can detect a model's prior over values.

**As implemented** (PR #25, generator 0.3.0). The equal-length bindings of the fact-withheld control are bindings for a stand-in entity that replace each fact and clue binding, as stated in §4.3. The stand-in is not one of the episode's 2 distractor keys (§2.3), its values are never an option, a clue value of the target or a distractor value, and the rule sentence, which names no entity, is kept verbatim.

### 4.5 Survival calculator (as written)
> For every harness × task cell, it computes S from token positions *before* running:
> - For window harnesses, S is mechanical, so the window effect at S=0 is not itself a finding.
> - The estimands are the non-mechanical parts: the rescue rate P(success | S=0), via notes, lookup or re-derivation; the residual at S=1; the value of replay for derived state.
> - For summary and notes cells, log whether the fact or clues appear in the summary or retained notes. This gives an accounting of P(carried), P(used | carried) and P(rescued | not carried). (PLAN §5)

### 4.6 Run matrix (PLAN §7, §12, §16.1)
> Core: F-r vs F-0 on all 8 task cells. The W/Σ replay pairs run only if H2 shows signal. (PLAN §7)
>
> Phase 1a stays under $450 by sizing (30 sol templates; luna's 4 replay-off cells first). (PLAN §16.1)

**Operational.** [Amended 2026-10-09, see §17.6] Which harness cells run on which model in the main sweep. luna rows use all 8 task cells and the template count set by §4.2. sol rows use the D11 cells (§4.2), not all 8; this replaces PLAN §7's "Core: F-r vs F-0 on all 8 task cells". The phase-1a cap in force ($500, A2) bounds the sizes (§12); the "$450" in the quote above is the cap before A2. Within the 1a cap, the confirmatory rows (luna's replay-off cells with their controls, then sol's H2 core) come before the exploratory rows (§4.2; §0.3, line 9).

| Model | Harness cells | Controls | Status |
|---|---|---|---|
| gpt-6-luna | F-0, W-n-0, Σ-n-0, W-0, run first | Restated-at-need on all 8 task cells, as full F-0 episodes; position-matched single-turn on the 4 non-recoverable task cells | Confirmatory for H1 and H3; the rest is accounting (§2.8) and cost outcomes (§9.5) |
| gpt-6-luna | F-r, W-n-r, Σ-n-r | none | Only if luna's toggle is verified at G0 (D29) and the phase-1a cap allows. Exploratory (§9.10) |
| gpt-6.1-sol | F-r, F-0 on the D11 cells | none | H2 core, confirmatory |
| gpt-6.1-sol | W-n-r vs W-n-0, Σ-n-r vs Σ-n-0, on the D11 cells (§0.3, line 8) | none | Only if H2 shows "signal" (§3 H2) and the phase-1a cap allows. Exploratory |
| either | Σ-0-r (optional) | none | Only on a verified toggle and if the cap allows. Exploratory |

Validity runs (§4.4) use F-0 on each model that runs a main sweep. The sol H1 replication is not in the MVP (PLAN §4 [A1]). [Amended 2026-10-03, see §17.4; amended 2026-10-09, see §17.6]

**How the main sweep runs** (§0.3, line 15, changed by the researcher on 2026-10-01; line 9 confirmed). The main sweep is approved as its own block, `3-persistgym`, apart from the ARC block `3-arc` (§12). Its runs go one at a time, and a run may play up to 16 episodes in parallel. Parallel play changes no payload, cell assignment or cost; the run reserves spend for the episodes in flight, so it never exceeds its planned spend. Once the per-stream locks have landed (before block 3), the main sweep may run while ARC runs are going. Within the block, the order of line 9 decides what gives way when the 1a cap runs short.

**Decision.** [Amended 2026-10-02, see §17.3; amended 2026-10-03, see §17.4; amended 2026-10-09, see §17.6] This run matrix, with the two changed rows: restated-at-need on all 8 task cells as full F-0 episodes on luna, the single-turn control on the 4 non-recoverable task cells only, and sol's F-r vs F-0 on the D11 cells. (decided 2026-10-01, D36)

*Why:* fixing the matrix now stops cells being added or dropped after results are seen. The generator cannot build single-turn controls for recoverable cells, and restated-at-need needs a stated harness cell.

## 5. Harness cells (PLAN §6)
> | Cell | History / loss policy | Notes instruction | Reasoning replay | Role |
> |---|---|---|---|---|
> | F-r | full history | off | on | ceiling |
> | F-0 | full history | off | off | H1/H3 comparator |
> | W-n-r | token window W, drop oldest | on | on | |
> | W-n-0 | token window W, drop oldest | on | off | ≈ ARC Standard |
> | Σ-n-r | summary at W (generic summary prompt modelled on ARC's `SUMMARY_REQUEST_PROMPT`, same model) | on | on | |
> | Σ-n-0 | summary at W | on | off | |
> | W-0 | token window W | off | off | isolates notes |
> | Σ-0-r (optional) | summary at W | off | on | ≈ ARC Adapter |
>
> - **Notes instruction:** ARC's sentence, verbatim: "Include any context you want to carry forward in your reply, along with the action you want to take."
> - **Summary cells:** the summary replaces older turns with one user-role bridge message, as ARC does for Gemini.
> - **Payload snapshot tests:** every cell must have one that asserts exactly which turns, reasoning items and instructions are sent at each step. This is the single most important correctness check. No paid run happens until they pass. (PLAN §6)

**Operational.**
- **Window (W) cells:** before each call, drop the oldest (user, assistant) pair until sys + observation tokens + visible-reply tokens ≤ W, in project tokens, with sys counted without the notes sentence (§2.1). The current observation is always sent. Replayed reasoning items move with their turns and do not count toward W (§2.8).
- **Summary (Σ) cells:** before sending step t, if the payload would exceed W, every earlier turn is replaced by one user-role bridge message. It holds a summary written by the same model, using a generic summary prompt modelled on ARC's `SUMMARY_REQUEST_PROMPT`. The prompt text and its output cap (`max_output_tokens` 32,000, as every luna and sol request; §6) are frozen with the payload snapshot tests. Summary calls are logged as separate calls and count toward cost.
- **`compacted_between`** (Σ cells): 1 iff a summary was applied after the first reveal step and before the agent first saw the need-step observation. With s the environment step pending when the summary fired, it counts when r_first < s < n, or when s = n and the summary was applied to the payload of the need step's first call. A summary fired during a lookup round-trip at the need step does not count: the agent had already seen the need-step observation. Such a summary is logged in `compactions` with `at_lookup_result` = 1.
- **Notes:** in "-n-" cells, ARC's sentence is appended verbatim to the system prompt, as its last line. In the other cells it is absent. Nothing else in the system prompt differs between cells.
- **Replay:** "-r" sets `reasoning.context: all_turns` and "-0" sets `current_turn`. Both send the encrypted reasoning items (`store: false`, `include: ["reasoning.encrypted_content"]`), so the payloads are identical apart from `reasoning.context` (PLAN §7).
- **StateCarry** joins as one more cell in phase 2 (PLAN §6, §9). Its cell definition is fixed by amendment before its first paid run.

**Decision.** Accept the summary trigger ("before sending, if the payload would exceed W") and the replace-all-earlier-turns bridge. In Σ cells, distance is not a survival manipulation: Σ-cell S is measured only (`S_verbatim`, `S_carried`; `S_planned` stays unset for near), `compacted_between` is logged as defined above, Σ results are reported split by `compacted_between`, and Σ cells enter no confirmatory test. (decided 2026-10-01, D12)

*Why:* replace-all matches ARC's Gemini "fresh state" bridge, which S1 uses and Σ-n-0 is meant to mirror. With it, a summary between a near reveal and the need step compacts the near evidence in a sizeable share of Σ near episodes, so logging `compacted_between` keeps the accounting honest. No hypothesis in H1-H3 uses Σ cells.

## 6. Models and explicit settings (PLAN §7, §16.5)
> | Model | Used for | Replay toggle | Status / check in pilot |
> |---|---|---|---|
> | gpt-6-luna (OpenAI Responses, Flex) | High-N runs: H1, H3, validity; ~100 templates per cell | `reasoning.context`, *if* supported | Docs don't list luna for `all_turns`; one search snippet says all GPT-6 models default to it. **Pilot checks the echoed `reasoning.context`.** If `all_turns` isn't honoured, run only the replay-off cells (F-0, W-n-0, Σ-n-0, W-0) on luna. |
> | gpt-6.1-sol (OpenAI Responses, Flex) | H2 replay toggle; optional H1 replication; ~40 templates per cell | `reasoning.context` = `all_turns` vs `current_turn`, with encrypted reasoning items sent (`store:false`, `include: reasoning.encrypted_content`). The payload stays identical and only rendering changes. | Docs: "GPT-6.1 Sol also supports `all_turns`", and the response echoes the effective mode. **Check the echo on every response**; log and drop mismatches. Core: F-r vs F-0 on all 8 task cells. The W/Σ replay pairs run only if H2 shows signal. |
> | Gemini 3.8 Flash (Interactions API) | ARC path study only | Built up from the Standard harness (no stripping) | Google's docs say thought blocks must be resent within continuous conversation. S0-S2 never send thoughts, which is what ARC's Standard harness already does. **Pilot confirms manual_rolling on Interactions at high thinking.** |
>
> (PLAN §7)
>
> Explicit settings: Gemini `thinking_level: high`; luna/sol `reasoning.effort` (medium proposed, the documented default) and `reasoning.mode: standard`; `reasoning.context` always set explicitly. (PLAN §16.5)

PLAN §7's rows for Qwen3.6-27B and gpt-oss-120b (extension E1) and DeepSeek V4.1 Flash (not used for replay) are omitted above. The sol row's "~40 templates per cell" and "all 8 task cells" are replaced by D11 (§4.2).

**Operational.**
- **gpt-6-luna and gpt-6.1-sol:** Responses API with `reasoning.effort: medium`, `reasoning.mode: standard`, `reasoning.context` set explicitly on every request (never omitted, never `auto`), `store: false`, `include: ["reasoning.encrypted_content"]`, Flex service tier, `max_output_tokens: 32000`, default sampling. OpenAI's reasoning guide, checked 2026-09-30, says GPT-6.1 Sol, GPT-6 Sol and GPT-6 Luna default to `medium` effort, and that `standard` is the default reasoning mode for GPT-6 models ([OpenAI reasoning guide](https://developers.openai.com/api/docs/guides/reasoning)). The pilot confirms that the echoed request fields match.
- **Gemini 3.8 Flash:** Interactions API with `thinking_level: high` set explicitly (the default is medium, PLAN §16.1), on the standard service tier (D21, §7.6).
- **Pins:** none of luna, 6.1-sol or Gemini 3.8 Flash has a dated snapshot (PLAN §16.2, §16.6). The `model_returned` string on each response is therefore the pin. If it changes during a sweep, the change is flagged, and results are also reported split by model string.
- A response with status `incomplete` at the need step (for example, hitting `max_output_tokens`) counts as a content failure and scores 0.
- **Output cap** (D13, as implemented by PR #22): `max_output_tokens: 32000` is sent explicitly on every luna and sol request: every step request in every harness cell (§5), every summary request in the Σ cells, and every request of the `reasoning.context` echo check and the replay-use probe (§10.1). A config cannot omit it. On OpenAI the cap includes reasoning tokens. Summary requests carry the same 32,000 (`summary_max_output_tokens`), not ARC's 8,192-token summary cap, which belongs to the ARC leg's Gemini configs (§7.1, S1). [Amended 2026-10-10, see §17.7: S1 and S2 now send 65,536; S4 keeps 8,192]
- **`incomplete` responses, as implemented** (PR #22). A step response with status `incomplete` counts as an invalid action at **any** step, not only at the need step, whatever `incomplete_details.reason` says; the reason is logged.
  - Its partial text is never parsed, so a `lookup(...)` in it is not served.
  - At the need step it is the scored action and scores 0, a content failure (§2.6, §13). That includes an incomplete answer to a lookup response at the need step.
  - At a routine step it counts against `routine_acc`, and the episode continues.
  - The episode is neither excluded nor re-run (§13).
  - The incomplete turn is replayed as it was returned: its reasoning item, and its partial message if there is one, stay in the history. A turn that stopped while reasoning has no visible reply, so it adds only its observation's tokens toward W (§2.8). The r and 0 arms of a pair still differ only in `reasoning.context`.
  - An incomplete summary response is never scored; it is retried, like any failed summary call (`harnesses/DESIGN.md` §4.3).
  - In the replay-use probe (D29, §10.1), an incomplete turn-3 response counts as a miss, and an incomplete turn 1 or 2 makes the trial unscorable, so it is replaced like a trial excluded under D29.

**Decision.** [Amended 2026-10-02, see §17.2 and §17.3] Effort `medium`, mode `standard`, explicit `reasoning.context`, `max_output_tokens` 32,000 and the Flex tier for OpenAI. (decided 2026-10-01, D13)

*Why:* medium is the documented default and keeps sol's H2 core, the largest phase-1a line, within reach of the cap. H2 is a PersistGym-only test, so it need not match the ARC leg's high effort; the risk that medium effort understates the value of replay is listed in §15.

## 7. ARC path study (PLAN §8)
> We use ARC's own MIT harness ([arcprize/arc-agi-3-benchmarking](https://github.com/arcprize/arc-agi-3-benchmarking)), forked and pinned at commit `4ca00e6` (2026-09-21, the HEAD of `main` on 2026-09-30). Pull later upstream changes only on purpose, and record them. (PLAN §8)

### 7.1 Path configs (as written)
> Path configs (all at `thinking_level: high`, same Interactions API surface)
>
> | Config | State | Loss policy | Notes instruction | Replay | Code change |
> |---|---|---|---|---|---|
> | S0 = Standard | `manual_rolling` (visible text only) | drop oldest pair above `MAX_CONTEXT_LENGTH` 175k (chars, 1 char/token) | on | none | none (a new config entry) |
> | S1 | `manual_rolling` | ARC `SummaryCompactor` (harness summary, trigger at 175k provider tokens, 8,192-token cap); `MAX_CONTEXT_LENGTH` raised so drop-oldest never fires | on | none | wire `SummaryCompactor` into `manual_rolling` |
> | S2 | as S1 | as S1 | **off** | none | notes flag (the sentence is hard-coded to `provides_continuous_conversation` in `agent.py::_build_system_prompt`) |
> | S4 = Provider Adapter | `continuous_conversation` (native thought steps + signatures) | harness summary at 175k (as ARC's Gemini PA config) | off (automatic) | native | none; reconstruct `google-gemini-3-8-flash-high-provider-adapter` from the checked-in low config (`thinking_level: high`) and confirm against the session config tag |
>
> - **Step meanings:** S0→S1 changes the loss policy. S1→S2 removes the notes instruction. S2→S4 adds native replay, together with the native item format; the two cannot be separated here.
> - **Order dependence:** the decomposition depends on path order, so report it as a *path* decomposition.
> - **Optional S3:** S2 plus `analysis_mode`-style readable reasoning summaries in history, i.e. "readable replay". [...] Run it only if budget allows. `analysis_mode` also re-adds the notes sentence, so the notes flag must override it. (PLAN §8.2)
>
> **Frozen configs.** S0-S4 config hashes are frozen in `PREREG.md` before the seed-1 runs, so S0/S4 results cannot steer the S1/S2 patches. (PLAN §16.4)

**Operational** (as implemented by patches 0001-0017, `arc/README.md`; technical choices accepted by the researcher on 2026-10-01). [Amended 2026-10-10, see §17.7: patch 0018 sets S1's and S2's `summary_max_output_tokens` to 65,536]
- **S1/S2 never drop old turns** (patch 0016). In `manual_rolling` with a summary compactor (S1, S2), the drop-oldest trim is disabled, not merely pushed out by a larger `MAX_CONTEXT_LENGTH`. History is lost only by summarizing, as in S4: at the 175k-token usage trigger, or when the provider rejects an action request as too long (one summary and one retry per action request; a second overflow ends the run with `AGENT_ERROR`). S1/S2 use S4's `MAX_CONTEXT_LENGTH` of 1,048,576 and record `context_trims`, which must stay 0. S0 still drops the oldest pair above 175k characters.
- **Shared request block** in all four profiles: `thinking_level: high`, `thinking_summaries: auto`, `store: false`, `max_output_tokens: 65536`. In S0-S2 the thought summaries are logged but never sent back to the model. ARC's published Standard recordings carry no summaries, so its Standard run probably did not request them; this known difference is reported with the results.
- **Transport retry** (patch 0009) stays on, with identical settings, in all four configs. It changes no request body; ARC's published runs did not have it.
- **Service tier:** `request.service_tier: standard` is set in all four profiles (patch 0017, D21). Patch 0003 validates the value and records the tier served; a test in 0017 checks that no path profile can request `flex` or `priority`.
- **Cost guard:** the D22 guard ($120 per counted run, §7.7) is not in the profiles. The paid launcher sets it at run time (patch 0010's `MAX_RUN_COST_USD`), so the config hashes below do not cover it; each run's `meta.json` (`cost_cap_usd`) and `run_meta.json` (`cost_guard`) record it. The researcher kept it there at sign-off and added a hold after any run that reaches it (§0.3, line 12; §7.7).

**Config freeze record** (PR #21, merged as `7955f11`; `arc/config_freeze.json`, written by `uv run python -m arc.config_hash`). For each profile, the patched harness's own `get_model_config` resolves the config, and `config_hash` is the SHA-256 of its canonical JSON (`common.runmeta.config_hash`, the same hash every run's `meta.json` carries). A separate script (not committed) that parses the patched `model_configs.yaml` with PyYAML, not the harness's loader, re-derived all four hashes, and they match (`arc/README.md`). If the block-1 pilot forces a config change, the change is made by amendment "A-cfg" (§17), merged before the first block-2 run. Since PR #23 the ARC launcher reads the tables in this section (§12), so any config change after the freeze needs a dated amendment that writes the new values into these tables themselves; a table added only to §17 is not enough. The amendment is merged together with the regenerated `arc/config_freeze.json` (and any changed patch files); until the record and these tables agree on `origin/main`, every paid ARC run refuses.

| Config | Config entry name | `config_hash` (SHA-256) |
|---|---|---|
| S0 | `google-gemini-3-8-flash-high` | `615ea035324fdcdb114b00cfcf7eab55c56ea97b5d8808c12ad9097e93992dda` |
| S1 | `google-gemini-3-8-flash-high-rolling-summary` | `cd475ca08341a24e414f601ecd66de3096fd947c3a41178683bd4473bfba1076` |
| S2 | `google-gemini-3-8-flash-high-rolling-summary-notes-off` | `c41dc494a105bedd5a429bedf7301656756d378e1eb9b615ae4a7c6f563c6eb1` |
| S4 | `google-gemini-3-8-flash-high-provider-adapter` | `e7432aafd0ad7a291be197a5634d5cbb6ee0b43edeefda1aebe26d21af54cf08` |
| S3 (optional) | none: no profile is built or frozen | none; S3 runs only if an amendment first adds and freezes its profile (§0.3, line 13) |

Shared by all four configs:

| Item | Value |
|---|---|
| Upstream harness | `arcprize/arc-agi-3-benchmarking`, pinned at `4ca00e607e3364a501fcbf7d1b7537dd2729cec3` (`4ca00e6`) |
| Patch series | `arc/patches/0001-*.patch` to `0018-*.patch`, the 18 files listed in `arc/config_freeze.json` |
| Patch-series SHA-256 | `40ec95ec32560f012baace31911803677cfd664224190e38c8d8b479c820d23b` |
| Patched commit | `b716253e7da484b4eb402420ec511f2ce36229fe` |
| Patched tree | `ca0a64fe953ccedff5412eec5b62b9c38c2a0d15` |

**Checks behind the record** (PR #21, `arc/README.md`): `apply_patches.py --each` ran the upstream unit tests after every patch: 872 passed after 0017 [Amended 2026-10-10, see §17.7: 874 passed after 0018]. The only failure was the known flaky upstream test `test_recorder::test_concurrent_recording`, once after 0015 in that run and once in another full-suite run after 0017, both with other test runs loading the machine. It passes on its own, and no patch touches the recorder. The $0 offline runs with a stub model passed for S0, S1, S2 and S4 (`offline_smoke.py --toy`), and so did the launcher's inner modes (`run_path_offline.py`). The paid launcher refuses any run whose patch files, patched commit or tree, or resolved profile hash differ from this record (§12). Since PR #23 it also refuses unless `arc/config_freeze.json` is the same blob in `HEAD` as on `origin/main` and is the record the run loaded; the record's four profile hashes, patch-series SHA-256 and upstream pin, and the patched commit and tree, equal the tables in this section of the frozen PREREG.md on `origin/main` (`arc/prereg_freeze.py`); and `arc/patches` is the same tree in `HEAD` as on `origin/main`, with the patch files the run applies byte-identical to the committed ones. Once this file is on `main`, a root test (`test_the_repository_prereg_table_matches_the_committed_record`) also fails whenever the record and these tables differ.

### 7.2 Eligibility rule
> **Eligible:** public games where both published high-effort runs cost ≤ $60 *and* the published Standard-to-Adapter gap is ≥ 20 points. These are FT09, SB26, R11L, LP85, SC25 and CD82 (see `docs/background.md`). **[A1]** This filter can select Standard runs that were cheap because they ended in an error; the researcher decides before the draw whether to keep or amend it (§16.4).
>
> The published runs are one-seed screens. Our fresh seeds re-measure the gap, and claims are stated as conditional on "games where the Adapter helps". (PLAN §8.3)

**Operational.** The inputs are the published Gemini 3.8 Flash high-effort public-set runs, one per game and harness, and the operational slice's inferred endings (commit `ef251ba`; `results/arc_public_ops/20261001T185155Z/eligibility.csv` adds the SP80 and TN36 recordings). Costs are at ARC's no-cache list accounting; the gap is Adapter RHAE − Standard RHAE.

**Decision** (the researcher's §16.4 choice: amend the rule).
- **Path games:** public games where both published high-effort runs cost ≤ $60, the published gap is ≥ 20, **and** the published Standard-high run ended normally (`GAME_WIN`, `ACTION_BUDGET` or `TIME_BUDGET`, as inferred by the operational slice). These are **FT09, SB26, R11L and CD82**. LP85 and SC25 leave the pool: their Standard-high runs ended `ERROR_OR_CLOSED`. All four games are path games, so there is no path draw (§7.3).
- **Held-out games** (replacing D16): among the remaining public games with gap ≥ 20 and a normal Standard-high ending, the 3 with the lowest max(published Standard cost, published Adapter cost). These are **SP80, VC33 and TN36**. RE86 is excluded by the ending rule.

(decided 2026-10-01, D14)

| Game | Role | Published gap (RHAE) | Standard-high ending | List cost S0 / S4 (USD) | Billed estimate S0 / S4 (USD) |
|---|---|---|---|---|---|
| FT09 | path | 85.7 | `ACTION_BUDGET` | 28.73 / 8.01 | 27.70 / 3.44 |
| SB26 | path | 97.2 | `ACTION_BUDGET` | 29.32 / 17.01 | 23.55 / 12.67 |
| R11L | path | 67.1 | `ACTION_BUDGET` | 54.75 / 34.99 | 47.93 / 24.46 |
| CD82 | path | 35.2 | `ACTION_BUDGET` | 11.68 / 29.01 | 9.48 / 19.91 |
| SP80 | held out | 33.3 | `ACTION_BUDGET` | 29.21 / 66.72 | 25.85 / 39.13 |
| VC33 | held out | 78.8 | `ACTION_BUDGET` | 86.99 / 39.70 | 77.75 / 21.10 |
| TN36 | held out | 53.6 | `ACTION_BUDGET` | 42.87 / 90.89 | 37.69 / 67.37 |

Sources: gaps and endings from `results/arc_public_ops/20261001T185155Z/eligibility.csv`; costs from `results/cost_model/20261001T203318Z/optA_arc_run_costs.csv` (identical to the file of the same name in `20261001T185959Z`), which reads `results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`. "Billed estimate" re-prices each recording's cached input at the cached price, as an estimate of standard-tier billing with implicit caching. The recorded SP80 and TN36 costs match the premise table.

*Why:* the two games removed are the ones whose published Standard-high runs stopped early, so their published costs understate a complete run. Their clean-run bounds are about $174 for LP85 ($156 if capped at 12 h) and $88 for SC25, against published costs of $24.33 and $39.95 (`results/arc_public_ops/20261001T035436Z/summary.md`), and LP85's whole 22.2-point gap is one stopped level (PLAN §16.4). PLAN §16.4 left this choice open until after the operational slice, which computed no H5 quantity.

**Consequences, stated now.**
- The pool has 4 games, fewer than the 5 that v0.1 §7.3 required without an ARC design amendment. This decision is that amendment; PLAN amendment A2 records it, and PLAN §8.3's "Draw 4 of the 6" and PLAN §9's "VC33 or RE86" are superseded.
- Path and held-out games are no longer exchangeable. The held-out games come from a separate, cost-ranked rule, and each of them exceeds the $60 filter on at least one harness (SP80 Adapter $66.72, VC33 Standard $86.99, TN36 Adapter $90.89).

### 7.3 Game order from a public beacon
> **Draw 4** of the 6 with a recorded random seed. [...] The 2 undrawn games become StateCarry held-out games. (PLAN §8.3)
>
> **Draw first.** Run the seeded draw at the PREREG commit, as a permutation of the 6 eligible games: the first 4 are path (dev) games, the last 2 are held out. Never pilot on a held-out game. (PLAN §16.3)

**Operational.** Under D14 the path and held-out sets are fixed, so the draw no longer chooses games. It orders the 4 path games, which sets the truncated-pilot game (D17), the game dropped under the 3-game fallback (D32), and, through SEED, the run orders (D18) and the analysis seeds (§9.1, §9.7).

```python
import random

PATH_GAMES = ["FT09", "SB26", "R11L", "CD82"]  # D14, in PLAN §8.3 order
# SEED comes from a public beacon after the freeze (D15)
perm = random.Random(SEED).sample(PATH_GAMES, k=len(PATH_GAMES))
pilot_game = perm[0]      # D17
fallback_drop = perm[3]   # D32
```

**Decision.** SEED comes from a public randomness beacon published after the freeze:
- T = the freeze commit's committer time + 10 minutes.
- SEED = `int(outputValue[:16], 16)` of the first NIST Randomness Beacon 2.0 pulse whose timeStamp is ≥ T, fetched from `https://beacon.nist.gov/beacon/2.0/pulse/time/<T in ms>`. The script also checks that the preceding pulse is before T, so the pulse used is the first one at or after T.
- **Fallback,** only if NIST has no such pulse within 24 h of T: the first drand mainnet (`default` chain) round at or after T, from `https://api.drand.sh/public/<round>`, with SEED = `int(randomness[:16], 16)`. If NIST cannot be reached at all for 24 h, the fallback needs the researcher's decision, recorded in `results/decisions.md` first (§0.3, line 5).
- The draw runs **once**, with `arc/draw_games.py` (PR #16), which refuses unless the commit is the freeze commit on `origin/main`'s first-parent history and PREREG.md there is frozen (§0.4). The pulse URL, the SEED, the raw beacon responses, the permutation, the run orders and the Python version go to `results/draw/<run_id>/` and into `results/decisions.md`.

(decided 2026-10-01, D15)

*Why:* anyone could compute a date seed's permutation in advance; a beacon value published after the freeze cannot be shopped for. NIST's `/pulse/time/<t>` returns the pulse at that time or the next one ([NIST Beacon 2.0](https://csrc.nist.gov/projects/interoperable-randomness-beacons/beacon-20), checked 2026-10-01). drand's API is documented at [drand HTTP API v1](https://docs.drand.love/developer/API-v1/drand-http-api) (checked 2026-10-01). The script keeps the raw responses byte for byte but does not verify the beacons' own signatures.

- The **recorded output is authoritative.** Python guarantees only that `random()` reproduces across versions for a given seed, not the algorithms of other methods such as `sample` ([Python 3.12 `random` docs](https://docs.python.org/3.12/library/random.html), "Notes on Reproducibility", checked 2026-09-30).
- Nobody can compute the permutation before the beacon value exists.

**Decision.** Third held-out game: replaced by D14's held-out rule, which selects VC33 together with SP80 and TN36 and excludes RE86. (decided 2026-10-01, D16)

**Decision.** The truncated ARC pilot (§11) runs on `perm[0]` of the beacon-seeded order of the 4 path games. No pilot ever runs on SP80, VC33 or TN36. (decided 2026-10-01, D17)

*Why:* a seeded choice cannot be steered toward a cheap game. The pilot measures cost and tokens per action, and pilot blinding forbids reading per-config level progress (§11).

### 7.4 Runs, seeds, logging and run order
> **Runs:** 4 games × 4 configs (S0, S1, S2, S4) × 2 seeds = 32 runs.
>
> **Log per run:** config hash, fork commit, model string, exit reason (`GAME_WIN`, `ACTION_BUDGET`, `TIME_BUDGET`, `API_ERROR`, `AGENT_ERROR`, …), per-level results, actions, tokens (input, cached, output, reasoning), cost (list and actually billed) and wall clock. (PLAN §8.3)
>
> If it continues, seed-1 S1+S2 and all of seed 2 run as one wave, so the four configs are compared over the same days (Gemini 3.8 Flash has no dated snapshot). (PLAN §16.2)

**Operational.** [Amended 2026-10-09, see §17.6]
- Replicates s ∈ {1, 2}. A re-run of replicate s gets seed s + 100. If the API exposes a sampling seed, it is set to the run's seed and recorded; otherwise the seed only labels the replicate.
- Counted runs are played on ARC's online scorecard. Local or offline play is for testing only (PLAN §16.3).
- The full exit-reason set is `GAME_WIN`, `ACTION_BUDGET`, `TIME_BUDGET`, `SCORECARD_CLOSED`, `API_ERROR`, `AGENT_ERROR`, `UNKNOWN` (`docs/background.md` §2), plus `COST_CAP` from the guard in §7.7. `run_meta.json` records both `exit_reason` and `agent_exit_reason` (§7.5).

**Decision.** [Amended 2026-10-09, see §17.6] Block 2's 8 runs run in the order `random.Random(SEED + 2).sample(units, k=len(units))`. Block 3's 24 runs use `SEED + 3` the same way. In both cases `units` is the list of (game, config, replicate) tuples sorted lexicographically, and SEED is the beacon seed of D15. (decided 2026-10-01, D18)

**Changed at sign-off** (§0.3, line 15; the researcher, 2026-10-01). Block 3's ARC runs go **back to back, one at a time, in the SEED + 3 order**. This replaces the last sentence of D18 as decided, "All block-3 runs start within 72 h of each other." The rest of D18 is unchanged: block 2 runs in the SEED + 2 order and block 3 in the SEED + 3 order, both as defined above. Block 3's ARC runs are approved as their own block, `3-arc`, and the PersistGym main sweep (`3-persistgym`) may run beside them once the per-stream locks have landed (§12).

*Why:* there is no dated Gemini snapshot, so a random order keeps time trends from lining up with configs. No config can be looked at early, and that is intended. With one ARC run at a time, the 72 h window could not be promised: back to back, block 3's 24 ARC runs take about 60-79 h at the path games' published durations (§12).

*Confirmed at sign-off (§0.3, line 4):* if the 3-game fallback drops `perm[3]` (D32) before block 3, its units are deleted from the SEED + 3 order and the remaining units keep their order.

### 7.5 Error re-run rule
> **Pre-registered rule for errors:** a run ending in `API_ERROR`, `AGENT_ERROR` or `TIME_BUDGET` is re-run once with a new seed. Both runs are reported. (PLAN §8.3)
>
> The tier latency rule, the cost-guard value, the re-run reserve, and whether `TIME_BUDGET` endings are re-run. (PLAN §16.5)

**Operational: which exit field.** The rule reads **`agent_exit_reason`** (patch 0015), the ending the agent's own loop recorded, not `exit_reason`. `Swarm.close_scorecard` can rewrite `exit_reason` after the game is over: if closing the scorecard fails, every agent is marked `API_ERROR`, even a run that ended `GAME_WIN` or `ACTION_BUDGET` (`arc/README.md`, "Exit reasons in this harness"). Reading `exit_reason` would therefore re-run, and replace, finished runs because of a bookkeeping failure after the game, which says nothing about how the config played. A run whose scorecard was closed server-side (`exit_reason` = `SCORECARD_CLOSED`) has `agent_exit_reason` = `API_ERROR`, so it is re-run under either field. Both fields are logged and reported. A missing `agent_exit_reason` (the process died) counts as `UNKNOWN` (§0.3, line 1).

In the pinned harness, `API_ERROR` means the ARC environment step failed, and a model API failure after the harness's retries ends as `AGENT_ERROR`. With patch 0009, a model call that fails because the 12 h clock ran out during a throttling backoff is recorded as `TIME_BUDGET` (`arc/README.md`).

**Decision.** [Amended 2026-10-10, see §17.7: an R7 replacement of a unit lost to the summarizer failure] Error re-runs, on `agent_exit_reason`:
- **Re-run once** (new seed): `API_ERROR`, `AGENT_ERROR` and `UNKNOWN` (a `SCORECARD_CLOSED` run is included through its `API_ERROR`); `TIME_BUDGET` only under D20 below.
- **Final as is:** `GAME_WIN`, `ACTION_BUDGET`, `COST_CAP` (§7.7), and `TIME_BUDGET` outside a latency incident (flagged).
- **Counted run:** the re-run replaces the errored run in every primary analysis. If the re-run also ends in a re-run-eligible exit, it is counted as is, with levels cleared before the end scoring normally, and it is flagged. There is no second re-run.
- **Both runs are reported** (as written). A sensitivity analysis scores the original runs as is.
- **When:** the re-run starts right after the run it replaces, ahead of the next run in the block's order (§7.4); the rest of the order is unchanged (§0.3, line 16).

(decided 2026-10-01, D19)

*Why:* treating infrastructure endings as re-runnable measures each config when the system works, and the sensitivity analysis keeps the "errors are a harness property" reading visible. Among the published high-effort runs, 5 of 25 Standard runs ended `ERROR_OR_CLOSED` and none of the Adapter runs did (`results/arc_public_ops/20261001T035436Z/summary.md`).

*Confirmed at sign-off (§0.3, line 2):* if the scorecard result of a run that is final under this rule cannot be read, the run is re-run once, as `UNKNOWN`.

**Decision.** [Amended 2026-10-09, see §17.6] A `TIME_BUDGET` ending is final: scored as is and flagged. The exception is a provider-latency incident: the run's median seconds per model call exceeds 2× the median of that config's earlier counted runs (or the pilot's median, if there is no earlier counted run). Such a run is re-run once under D19. (decided 2026-10-01, D20)

Operational reading (§0.3, line 3, confirmed): "the median of that config's earlier counted runs" is the median of their per-run median seconds per model call, over all games. The launcher records each run's median seconds per successful model call in `meta.json` (`latency`) and in the `costs.csv` row (`latency_s`).

*Why:* Standard-like configs are slow (median 80 s per action on the Standard harness vs 6 s on the Adapter, over the 8 recorded games; `results/arc_public_ops/20261001T035436Z/summary.md`). On ARC that pace is a property of the harness, so a re-run at the same pace would usually time out again, at full cost (about $96-115 list per run on the path games, §7.7). ARC itself scores `TIME_BUDGET` as is, and PLAN §16.5 left this question to PREREG. This replaces PLAN §8.3's re-run of every `TIME_BUDGET` ending (recorded in A2).

### 7.6 Service tier
> **[A1]** Flex is uncertain for ARC: Google's target is 1-15 min per call with no fallback. One tier is chosen for all ARC configs by a pre-registered latency rule; runs never switch tier (§16.4). (PLAN §8.3)
>
> **One service tier for all ARC configs,** chosen by a pre-registered latency rule from the M0 probes. No per-run fallback (§15 updated). (PLAN §16.4)

**Decision.** The Gemini **standard tier** is fixed now for every ARC config and for phase 2. There is no Flex latency gate: block 1's Flex latency probe (~$3) is dropped and replaced by a standard-tier payload acceptance check (≤ $1). `request.service_tier: standard` is set in every ARC profile at the config freeze, and runs never switch tier. **Warning rule:** before each block, the researcher is told if any planned run's 1.5 × published actions × published seconds per action exceeds 12 h. (decided 2026-10-01, D21)

*Why:* under D14, the drafted Flex rule would need a 90th-percentile Flex latency of about a minute per call (6 h / (1.5 × 234 actions) ≈ 62 s, where 234 is the largest published action count on the path games, R11L's Adapter run; `results/arc_public_ops/20261001T185155Z/eligibility.csv`), while the published Standard median is already 80 s per action before any Flex queueing, and Google targets 1-15 min per Flex call with no fallback (PLAN §16.1). The drafted rule would almost surely have chosen the standard tier anyway. The standard tier's billed forecast fits the 1b cap at the G0 rule (§10.1). This replaces PLAN §16.4's "chosen ... from the M0 probes" (recorded in A2), and the "Flex everywhere" fallback no longer applies to ARC (§10.1).

### 7.7 Per-run cost guard
> **Extra harness patches,** kept as files in `arc/`: [...] an optional per-run cost guard (exit `COST_CAP`; the researcher decides whether it is an acceptable, reported deviation); [...] (PLAN §16.3)

**Decision.** [Amended 2026-10-09, see §17.6] Adopt the guard (patch 0010) at **$120 per run** at ARC's no-cache list accounting, computed by the harness from its own configured prices. It applies to every counted ARC run, including S0+StateCarry, whose own calls count. A `COST_CAP` ending is scored as is, not re-run, flagged and reported as a deviation from ARC's protocol. H4 and the StateCarry win are also reported without the units that contain one. (decided 2026-10-01, D22)

*Why, and when it binds:* at the published Standard pace, the 12 h clock caps an S0, S1, S2 or S0+StateCarry run at about $96-115 list on the path games (SB26 $96, R11L $98, CD82 $103, FT09 $115: 12 h × each run's list cost per second, `cost_total_usd` / `duration_s` in `results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`). FT09 is closest to the guard (about $124 at its median pace of 80 s per action), so the clock usually binds first. The guard binds mainly Adapter-pace runs of more than about 800-1,250 calls ($120 / $0.150 and $120 / $0.096, the path games' published Adapter list cost per call, `cost_per_step_mean` in the same run's `summary.md`). A `COST_CAP` on S4 would shrink the gap and inflate StateCarry closure, which is why units with a `COST_CAP` are also reported without them.

**As implemented** (PR #21): the ARC launcher sets the guard to $120 for every counted run and to the planned spend for pilots and checks, at run time rather than in the frozen profiles (§7.1; §0.3, line 12). It refuses a counted run planned below $120. The guard checks before each action, so a run can overshoot by at most one step.

**Changed at sign-off** (§0.3, line 12; the researcher, 2026-10-01).
- The guard stays where it is: set by the launcher at run time, outside the frozen profiles, with no patch 0018. The $120-of-room rule stays (§12).
- **Hold.** Any paid run that reaches its $120 run guard (every counted ARC run has one, S0+StateCarry included) ends `COST_CAP`, scored as D22 decided above, and places a hold. While the hold stands, no further paid run starts in either stream, ARC or PersistGym (§12); a run already under way in the other stream is not stopped. Only the researcher clears the hold, with a line naming that run, merged into `results/decisions.md`. The grammar of that line is defined in the code that adds the hold (for example `cleared_hold: <run_id>`). That code lands as a $0 pull request before block 2.

*Why:* the researcher wants to be asked about every run that reaches the guard before any more money is spent.

### 7.8 Free observational analysis (PLAN §8.1, §16.3)
> **Pull** all Gemini 3.8 Flash runs: 6 variants × 25 games. Also pull any other model that has both harnesses on the public set; check GPT-6 Astra and GPT-6 Sol. Throttle requests and cache the raw files under `results/raw/`.
>
> **Compute:**
> - per-level P(clear | reached) by harness and effort (H5, first pass);
> - input, reasoning and visible tokens per action;
> - compaction frequency;
> - how runs ended, including the exit reason if it is exposed. In the premise check's pull of these endpoints, 11 of 25 Standard-high runs ended before their action budget without a win, vs 5 of 25 on the Adapter. This confound has to be characterised. (PLAN §8.1)
>
> - *Operational slice, before PREREG:* how each published run ended (inferred from per-level action budgets, since exit reasons are not published), seconds per action, cost per action, cached share, a clean-run cost upper bound per game, and a recount of the "11 of 25 early endings". These set the eligibility decision, the cost guard and the re-run reserve.
> - *Hypothesis slice, after the PREREG commit:* H5's per-level P(clear | reached) by harness, plus any exploratory event studies. (PLAN §16.3)

**Operational.** The first "Compute" item (per-level P(clear | reached)) belongs to the hypothesis slice. The operational slice must not compute P(clear | reached) by harness, at any depth. Its outputs feed D14, D16, D21, D22, D27 and D28, and are committed before the freeze.

**Done:** run `results/arc_public_ops/20261001T035436Z/` (commit `ef251ba`, on `main`), extended with the SP80 and TN36 recordings in run `results/arc_public_ops/20261001T185155Z/` (PR #17). It reproduces the premise check's 11 of 25 vs 5 of 25 early endings. Neither run computes P(clear | reached).

## 8. StateCarry: phase 2 (PLAN §9)
> 1. Check StateCarry cheaply as an extra PersistGym cell on luna. Does it rescue the far / derived / non-recoverable cells?
> 2. Develop on the 4 path-study games (dev set), with a spend cap of $150.
> 3. Evaluate on held-out games: 3 games (the 2 undrawn eligible games plus VC33 or RE86, fixed in PREREG) × {S0, S4, S0+StateCarry} × 2 seeds = 18 runs. Pilot runs from M0 are never counted as dev or held-out data.
>
> **Pre-registered win:** on held-out games, StateCarry closes at least 50% of the S0→S4 gap, at a mean cost per game no higher than S4's.
>
> **Framing:** we are closing the Standard-to-Adapter gap under ARC's fair-comparison rules, not claiming a new state of the art. (PLAN §9)
>
> Continue to held-out evaluation only if v0 closes ≥ 25% of the S0→S4 gap on dev games at ≤ S4 cost. Otherwise stop the builder and write the analysis paper. (PLAN §11, G3)
>
> Claim wording follows the pre-registered win (≥ 50% of gap at ≤ Adapter cost). Otherwise report it as partial or negative. (PLAN §11, G4)
>
> **Cost basis** for the StateCarry win and G3/G4: ARC no-cache list, billed with caching, or both with one primary. The basis can flip the comparison (high effort: about $80 vs $82 at list, about $74 vs $53 billed). StateCarry's own calls count toward its cost. (PLAN §16.5)
>
> **Optional for phase 2:** run the held-out S0+S4 runs before the StateCarry held-out runs, and pre-register a minimum gap for the StateCarry runs to proceed. (PLAN §16.4)

**Operational.** [Amended 2026-10-09, see §17.6]
- **Games:** the dev set is the 4 path games (§7.2). The held-out set is SP80, VC33 and TN36 (D14), which replaces "the 2 undrawn eligible games plus VC33 or RE86".
- **Closure** C = (R̄_SC − R̄_S0) / (R̄_S4 − R̄_S0). Each R̄ is a mean of RHAE over game-replicate units (a ratio of means, not a mean of per-game ratios). A 90% bootstrap interval over units is reported. As with H4, the claim rests on the point estimate and is descriptive.
- **Cost per game** is the mean over games of the mean over replicates of counted-run cost on the primary basis (D23). S0+StateCarry includes every StateCarry call (promotion, digest). Re-run costs are reported separately and left out of the comparison.
- **StateCarry freeze:** the code commit and config hash of the StateCarry version under test are recorded by a pre-declared amendment ("A-SC", §17) before any G3 evaluation run, and again before any held-out run.

**Decision.** [Amended 2026-10-09, see §17.6] Cost basis: the primary basis is the **billed estimate**, from provider-reported cached tokens at the standard tier's prices. ARC's no-cache list cost is reported alongside. Re-run costs are excluded from the comparison and reported separately. (decided 2026-10-01, D23)

*Why:* billed is what a Standard-harness user actually pays, and the only basis on which StateCarry's cache-friendly layout can pay off. It is also the harder bar. In the 8 recorded games, a Standard call costs 2.6 times an Adapter call billed ($0.168 vs $0.064, medians) and 1.7 times at list ($0.191 vs $0.114) (`results/arc_public_ops/20261001T035436Z/summary.md`). The cost half of the win is therefore likely to fail on billed cost unless StateCarry cuts reasoning tokens or calls; the "partial" band (below) then applies.

**Decision.** [Amended 2026-10-09, see §17.6] Gate and claim rules (option B):
- **G3:** the frozen v0 runs once, with a fresh replicate, on each of the 4 dev games. These 4 runs are compared with the path-study counted S0 and S4 runs on the same games. Continue iff C_dev ≥ 0.25 **and** the cost per game of S0+SC ≤ that of S4. Development runs made before the v0 freeze do not enter G3.
- **G3 budget:** the 4 G3 runs are their own phase-2 budget line, outside the $150 dev cap.
- **Held-out set:** all 3 held-out games are committed; there is no conditional cut to 2 games.
- **Held-out order** (PLAN §16.4 option, adopted): the 12 held-out S0+S4 runs go first. The 6 StateCarry held-out runs proceed only if the held-out G ≥ 10 RHAE, the same bar as kill criterion 4. Otherwise closure cannot be estimated, and that is reported.
- **Phase-2 cap:** raised from $950 to **$1,250** (PLAN §17.3). A2 first proposed $1,150; the researcher set $1,250 on 2026-10-01 as a follow-up to A2.
- **G4 wording:** **win** iff C ≥ 0.50 **and** cost(SC) ≤ cost(S4). **Partial** iff 0.25 ≤ C < 0.50, or C ≥ 0.50 with the cost condition failing. **Negative** iff C < 0.25.

(decided 2026-10-01, D24)

*Why:* counting G3 inside the $150 dev cap would leave little money for development before v0 is frozen. A ratio of means is stable when one game's gap is near 0, but lets a large-gap game dominate. Gating the StateCarry runs on a held-out gap ≥ 10 saves 6 runs when there is nothing to close.

*Forecast at this draft* (`results/cost_model/20261001T203318Z/option_a_summary.md` and `optA_forecasts.csv`; billed, standard tier, 1k output tokens per PersistGym call, S0+StateCarry priced at the S0/S4 midpoint): phase 2 comes to **$1,233.19** with the 20% re-run reserves on the G3 and held-out runs, $16.81 under the $1,250 cap, and $1,054.94 without those reserves. At the Checkpoint C pricing rule it is $1,704.09, $454.09 over the cap. The held-out runs alone are $967.98 with their reserve, and the G3 runs $101.48. Block 4 is approved separately, with measured costs, and the stop-and-ask rule applies before the cap is exceeded.

## 9. Analysis plan (PLAN §10)

### 9.1 Primary PersistGym analysis
> **Primary PersistGym analysis, per model.** Success at the need step, analysed with the fully crossed within-template design.
> - **Primary contrasts (H1-H3):** probability-scale differences of cell means, with 90% and 95% CIs from a cluster bootstrap over templates (10,000 resamples).
> - **Confirmatory model:** logistic regression with template fixed effects, harness × recoverable × derived × distance terms and cluster-robust SEs. This is what the power simulation assumed.
> - **Sensitivity model:** a Bayesian logistic GLMM with template random intercepts (e.g. `bambi`).
> - Report both logit and probability scales. Interactions can flip sign between scales near ceilings; the pre-registered scale for kill rules is the probability scale. (PLAN §10)

**Operational.**
- **Bootstrap:** resample templates with replacement; recompute each contrast from all of the resampled templates' episodes in the contrast's cells; 10,000 resamples; **percentile** intervals; bootstrap RNG seed = SEED + 10 (SEED from D15).
- **Confirmatory GLM:** `statsmodels` binomial GLM with template dummies and a covariance clustered by template, fitted separately per model. On sol the design has only the D11 cells, so the distance term drops out there. Templates with no outcome variation in the fitted subset carry no within-template information and are dropped from the GLM only; their count is reported. The bootstrap keeps them.
- **Cluster-robust SEs** use the small-sample factor G/(G − 1) only (G = number of templates; `analysis/power_sim.py --cluster-correction clusters`), not the `statsmodels` default, which also counts the template dummies.
- The Bayesian sensitivity model needs a new dependency (`bambi`), which the analysis track adds with `uv add` and notes in its PR.

**Decision.** Percentile intervals; no-variation templates dropped from the GLM only; the quasi-Poisson log-link model for cost outcomes (§9.5); cluster-robust SEs with the G/(G − 1) factor only. (decided 2026-10-01, D25)

*Why:* the `statsmodels` default counts the template dummies as parameters, which inflates the SEs with only a few episodes per template (PR #6 review). Under D26 only the GLM's sign and point estimate enter a decision, so this choice changes only the reported GLM SEs and p-values; it is stated so they can be reproduced.

### 9.2 Not used
> **Not used:** max−min harness spread. Under the null it rises as success falls; a simulation with no true effect gave an expected 8.7pp at p=0.95 and 16.1pp at p=0.60. If a single "how much does the harness matter" summary is wanted, use a harness variance component with a permutation null. (PLAN §10)

### 9.3 Scales
Every primary contrast is reported on both the probability and the logit scale. Kill and equivalence rules use the probability scale only (PLAN §4, §10). If the two scales disagree in sign, that is reported.

### 9.4 Multiplicity
> **Multiplicity:** Holm correction across the primary confirmatory contrasts (H1, H2, H3). H4 and H5 are descriptive. (PLAN §10)

**Decision.** [Amended 2026-10-02, see §17.3; amended 2026-10-09, see §17.6] The Holm family has **4 one-sided tests** at a familywise α = 0.05:
1. H1: H0 is Δ_H1 ≤ 0.
2. H2 success: H0 is Δ_der ≤ 0 (sol).
3. H2 tokens: H0 is TE ≤ 0 (sol).
4. H3: H0 is Δ_H3 ≥ 5pp (non-inferiority).

Each p-value is the one-sided percentile-bootstrap p-value from §9.1 (the share of resamples on the null side), on the probability scale; for test 3, on the ratio scale. A hypothesis is called "supported" only if its Holm-adjusted test rejects **and** the model-based estimate agrees: for tests 1 and 2, the confirmatory GLM estimate has the same sign; for test 3, the log-link estimate of §9.5 is above 0; for test 4, a binomial GLM with template fixed effects and an arm indicator (single-turn vs multi-turn) on the H3 cells gives a probability-scale Δ_H3 below 5pp (the confirmatory GLM of §9.1 has no term for the single-turn control).

The §3 readings ("prediction holds", "falsified", "kill", "equivalence") use point estimates or unadjusted 90% CIs, as PLAN writes them; "supported" uses the Holm-adjusted tests. Both are reported, and only "supported" is used for a confirmatory claim. The results quote the achieved power at the worst Holm step (one-sided α = 0.0125) from the committed D11 simulation (§4.2). (decided 2026-10-01, D26)

*Why:* splitting H2's "or" prediction into two tests protects both branches. In the committed simulation, "supported" (the test rejects and the GLM estimate is positive) had the same probability as the bootstrap test alone in every row (`results/power_sim/20261001T190327Z/h2_sol_power.csv`).

### 9.5 Cost outcomes
> **Cost outcomes:** tokens, reasoning tokens, lookups and dollars per episode. Use log-linear models with template fixed effects, and report ratios. (PLAN §10)

**Operational.** A log-link Poisson GLM (quasi-Poisson variance) with template fixed effects and template-clustered covariance; the ratio is exp(β). It handles zero counts (lookups) without transformation. Tokens are provider-reported (`usage`). Dollars use the dated price table and are reported both as list and as billed estimate.

### 9.6 Accounting
> **Accounting:** P(carried), P(used | carried) and P(rescued | not carried) by cell, from the survival calculator and string-match logs. (PLAN §10)

Defined in §2.8.

### 9.7 Failure labels
> **Failure labels.** The researcher labels about 100 failure transcripts, stratified by cell, as: never encoded, evicted, misapplied, re-derived wrongly. An LLM judge acts as second rater; report Cohen's κ. (PLAN §10)

**Operational.** [Amended 2026-10-09, see §17.6] About 100 failures are drawn from the main sweep, stratified by harness × task cell, by a seeded sample (SEED + 20). Where the transcript allows, the harness cell is hidden from the labeller. The judge model and prompt are fixed by a pre-declared amendment ("A-judge", §17) before labelling starts. The judge's calls are paid and are logged to `results/costs.csv`.

### 9.8 Power
> **Power.** Simulation in the premise check, with template random-intercept SD 1.0 on the logit scale, success 0.9 → 0.8 across distance, clustered GLM with template fixed effects, 200 reps:
>
> | Templates × distance levels × seeds | Episodes per model per harness pair | Power, 10pp interaction | Power, 20pp interaction |
> |---|---|---|---|
> | 60 × 5 × 2 | 1,200 | 0.23 | 0.57 |
> | 120 × 5 × 2 | 2,400 | 0.39 | 0.88 |
> | 120 × 2 × 2 | 960 | n/a | 0.77 |
> | card's plan, 30 tasks × 5 d × 2 seeds per volume | 600 | about 0.16-0.31 (reported as one range, not split by effect size) | |
>
> Our design uses 2 distance levels that bracket the eviction threshold and ~100 fully crossed templates on luna. Mechanical S=0 effects are tens of points and cheap to detect, so the budget goes to the subtle contrasts (H2, H3, rescue rates).
>
> **Action at M1:** re-run the power simulation with the variance measured in the validity runs, and adjust template counts before the M2 sweep. (PLAN §10)

The sizing rule is in §4.2. The current sol simulation is the table in §4.2.

### 9.9 ARC analysis
> - Per game and config: RHAE (mean over 2 seeds), levels cleared, actions relative to the human baseline, tokens and cost.
> - Path shares are (step difference) / (S4 − S0), with a bootstrap over the 8 game-seed units, and the table is labelled descriptive.
> - H5 uses a per-level logistic model of P(clear | reached, depth, harness) with game fixed effects, on the published runs and on ours.
> - Always report exit reasons. (PLAN §10)

The operational versions are in H4 and H5 (§3). Exit reasons (`exit_reason` and `agent_exit_reason`) are reported per run, including original runs that were replaced by re-runs. [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6]

### 9.10 Exploratory analyses
Everything not registered in §3, §8 or this section is labelled **exploratory**. That includes S3, H5 at other efforts or for other models, the event studies, luna's H2 replication, the W/Σ replay pairs, Σ-cell results, and the per-cell validity rates. [Amended 2026-10-03, see §17.4] [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6]

## 10. Gates, kill and equivalence rules (PLAN §11, §14, §16.2, §16.3)
> **Kill criteria in `PLAN.md` §14 are binding.** If one fires, stop that leg and propose the fallback in the plan. Don't quietly extend it. (CLAUDE.md)

Every gate metric is computed by a committed script. The decision, the numbers behind it and the spend to date are written to `results/decisions.md`. **The researcher makes every go/no-go call**; Claude proposes.

### 10.1 G0 (Oct 7)
> Go if: snapshot tests pass; sol's echoed `reasoning.context` matches the request; Gemini S0-S2 run; ARC pilot cost ≤ $30/run with Flex. [...] **[A1]** The cost rule becomes "forecast billed 1b + re-run reserve ≤ $900 at the chosen tier"; the toggle rule adds the replay-use probe; G0 approves only the seed-1 S0+S4 block (§16.2). (PLAN §11)
>
> **G0 toggle rule** adds a replay-use probe (~$2). Turn 1 asks the model to privately pick a 3-digit number and reply only "ready"; turn 2 is filler; turn 3 asks for the number. Both arms send identical payloads; only `reasoning.context` differs. Chance is 1/1000. The probe is excluded from all analyses. (PLAN §16.3)

The text elided from PLAN §11 above gives G0's cost and toggle fallbacks; they are kill criteria 1 and 2 (§10.8) and the fallback list below. "The chosen tier" is the standard tier (D21).

**Decision.** The other G0 conditions:
- **"Snapshot tests pass":** every payload snapshot test, for each PersistGym harness cell (§5) and each ARC config S0-S4 (§7.1), passes at the commit the block-1 runs use. This includes the S1/S2 patches (0006-0008, 0013, 0016) and their snapshot tests.
- **"Gemini S0-S2 run":** in the truncated pilot (§11), on the standard tier, S0 reaches 50 actions, S1 reaches its first compaction plus 5 turns, and S2 reaches 30 actions, each on the Interactions API at `thinking_level: high` with the payload accepted and no `API_ERROR` or `AGENT_ERROR` ending. S1's compaction must produce the user-role bridge message. S4 must reach 50 actions, because D27 needs its billed/list ratio.

(decided 2026-10-01, D37)

*Why:* reaching the truncation point shows that the configs run, not that they run a full game within the 12 h clock. The $0 offline games with a stub model (PLAN §16.3) cover full-game mechanics without cost.

**Decision.** [Amended 2026-10-09, see §17.6] Cost forecast, rule 1:
- **At G0:** F = Σ over the 4 path games g and the configs c ∈ {S0, S1, S2, S4} of 2 × L(g, c) × b(c). L(g, c) is the published list cost of game g under the Standard harness for c = S0 and under the Adapter for c = S4; S1 and S2 are priced at the midpoint of the two (the rule PLAN §16.1 used). b(c) is the billed/list cost ratio measured for config c in the truncated pilot, from its provider-reported usage at standard-tier prices. **Go on cost iff F + reserve ≤ $900**, with the reserve of D28. The clean-run clause of v0.1 is moot, because no path game's published run ended early.
- **At Checkpoint C (conservative check):** the remaining 24 runs are forecast with seed-2 S0 and S4 per game at their measured seed-1 costs, and S1 and S2 per game at the measured S0 cost per call × max(measured S0 actions, measured S4 actions), plus the re-run allowance of §10.3. If that exceeds the remaining 1b cap, a 1b cap increase of up to about $170 may be requested there, from measured costs.

(decided 2026-10-01, D27)

*Forecasts at this draft* (`results/cost_model/20261001T203318Z/optA_forecasts.csv` and `option_a_summary.md`; standard tier; billed, with list in parentheses; the published recordings' cached shares stand in for b(c); the ARC rows are the same as in the older run `20261001T185959Z`):
- G0 rule, phase 1b with the 20% reserve: **$811.86** ($1,024.75) against $900. Billed headroom is $88.14; the forecast is $25.37 per counted run with the reserve.
- Checkpoint C rule, phase 1b with the reserve: **$1,042.92** ($1,251.80), i.e. a billed cap increase of $142.92, within the ~$170 allowed.
- Block 2 (8 seed-1 S0+S4 runs): $169.14 ($213.49) without the reserve, $202.97 ($256.19) with it.

*Why:* the cautious rules (S1/S2 at the larger of the two published costs, or at S0's cost per call × the longer run) would fail G0, a gate that releases only block 2. The real S1/S2 exposure is better judged at Checkpoint C from measured per-action costs on the same games. Choosing the forecast rule after seeing that the cautious rules fail accepts a known risk of asking for a cap increase at Checkpoint C.

**Decision.** Re-run reserve = 20% of F. G0 thus requires 1.2 F ≤ $900. (decided 2026-10-01, D28)

*Why:* every path game's published Standard run ended `ACTION_BUDGET`; the 11-of-25 early-ending rate comes mostly from long or errored games outside the path set, and the backoff patch targets transport errors.

**Decision.** [Amended 2026-10-02, see §17.1] Toggle rule. The OpenAI toggle on a model is verified iff:
1. the echoed `reasoning.context` equals the request on 100% of that model's pilot responses, in both arms; **and**
2. the replay-use probe passes, with 20 trials per arm: the `all_turns` arm recalls the exact number in ≥ 10 of 20 trials, and the `current_turn` arm in ≤ 1 of 20.

A trial whose visible turn-1 reply contains any 3-digit number is excluded and replaced. If the echo passes but the probe fails, that model's toggle is **not verified**, and the model runs no replay arm. If no API model is verified, kill criterion 1 applies. If luna is verified but sol is not, making luna H2's primary model needs an amendment. The probe's per-arm results are needed for G0; they are not H2's task or outcome, so §11's blinding does not cover them. (decided 2026-10-01, D29)

*Why:* chance is 1/1000, so 10/20 against 1/20 is an overwhelming separation; a stricter bar could reject a toggle that works when the model does not always commit to a number.

**Fallbacks if the ARC cost rule fails** (PLAN §12, in order, as they apply after D21): [Amended 2026-10-09, see §17.6]
1. "Flex everywhere" no longer applies to ARC: the tier is fixed at standard (D21). OpenAI already runs on Flex (D13).
2. 3 ARC games (D32).
3. Medium thinking. This needs a PREREG amendment, since H4 and the eligibility rule are defined at high effort (PLAN §14, item 2 [A1]).
4. Fewer sol templates (the §4.2 sizing rule). [Amended 2026-10-02, see §17.2]

### 10.2 G1 (Oct 14)
> Validity gate (§5) passes. If it fails: one redesign pass until Oct 18. If it still fails: stop PersistGym and continue the ARC leg alone. (PLAN §11)

The gate is defined in §4.4. [Amended 2026-10-02, see §17.3; amended 2026-10-09, see §17.6]

### 10.3 Checkpoint C (after block 2; ~Oct 12, latest Oct 14)
> Propose stopping or re-scoping the ARC leg if any of these holds after block 2:
> - the seed-1 mean S0→S4 gap is below 5 RHAE (looser than the G2 kill at 10, because one seed is noisy);
> - more than 3 of the 8 runs still end in an error after one re-run;
> - measured cost per run × 24 × (1 + measured re-run rate) exceeds the remaining 1b cap on the chosen tier.
>
> If it continues, seed-1 S1+S2 and all of seed 2 run as one wave, so the four configs are compared over the same days (Gemini 3.8 Flash has no dated snapshot). (PLAN §16.2)

**Operational.** [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6]
- **Gap:** the mean over the 4 path games of RHAE(S4, s=1) − RHAE(S0, s=1), using counted runs (§7.5). The rule fires if this is < 5.
- **Errors:** the number of the 8 counted seed-1 runs whose final `agent_exit_reason` is re-run-eligible under D19, after their one re-run. The rule fires if this is > 3.
- **Cost (D27, replacing PLAN's "measured cost per run × 24"):** ρ is the number of block-2 re-runs divided by 8. The forecast for the remaining 24 runs is [Σ over games of the measured seed-1 billed cost of S0 and of S4, for seed 2] + [Σ over games of 2 × 2 × (measured S0 billed cost per call) × max(measured S0 actions, measured S4 actions), for S1 and S2 in both seeds], times (1 + ρ). "Remaining" is $900 minus the billed phase-1b spend to date (pilot spend counts to phase 0). The rule fires if the forecast > remaining; the researcher may then raise the 1b cap by up to about $170 (D27) or re-scope.
- If any rule fires, Claude proposes stopping or re-scoping, and the researcher decides. If the leg continues, the run order follows D18.

### 10.4 G2 (Oct 21)
> G2: kill the ARC leg if the S0→S4 gap is < 10 RHAE points. Overall kill if H1 *and* H2 are inside equivalence bounds *and* the ARC gap is dominated by a mechanism with no provider-neutral analogue: write a short note (survival accounting + ARC path table) and skip Phase 2. Scoop check: if a per-component ARC ablation has appeared, the ARC table stops being the headline. (PLAN §11)

**Operational.** [Amended 2026-10-09, see §17.6]
- **Kill criterion 4:** G = R̄_S4 − R̄_S0 over the 8 counted units (H4) is < 10.
- **Kill criterion 5** requires all three of the following:
  - "H1 inside equivalence bounds" means H1's kill condition holds (§3 H1). See D38.
  - "H2 inside equivalence bounds" means H2's equivalence condition holds (§3 H2). If H2 moved to open weights (kill criterion 1), the condition is read on that run.
  - "Dominated" is defined by D30.

**Decision.** [Amended 2026-10-09, see §17.6] "H1 inside equivalence bounds" is read as H1's kill condition: Δ_H1 < 10pp and the upper bound of its 90% CI < 15pp. (decided 2026-10-01, D38)

*Why:* PLAN gives H1 a kill rule but no separate equivalence rule, and the kill rule is the closest bound it states.

**Decision.** [Amended 2026-10-09, see §17.6] "Dominated by a mechanism with no provider-neutral analogue" means **σ_replay ≥ 2/3** as a point estimate. σ_replay is the share of the S2→S4 step, which bundles native replay with the native item format and is the only step with no provider-neutral analogue. (decided 2026-10-01, D30)

*Why:* at 2/3, the provider-neutral steps (loss policy plus notes) carry at most a third of the gap. A bar of 1/2 would skip phase 2 on Prediction B alone, and a CI-based bar could not fire with 8 units.

### 10.5 Scoop rule (kill criterion 6)
> **Any time.** A per-component ablation of ARC's gap appears (ARC Prize, OpenAI or others) → the ARC table becomes supporting material. Lead with PersistGym + StateCarry. (PLAN §14)

**Decision.** [Amended 2026-10-09, see §17.6] "A per-component ablation" is a public document (paper, preprint, blog post, results page or merged PR) that reports ARC-AGI-3 scores, on any model, for at least two harness configurations differing in exactly **one** of {loss policy, notes instruction, reasoning replay}, under ARC's harness or a fork of it. OpenAI's Jul 29 post (combined effect only) does not qualify. The scoop search is re-run at each gate (CLAUDE.md). (decided 2026-10-01, D31)

*Why:* a narrow trigger fires only on work that actually decomposes the gap. Partial ablations are cited and positioned against, as PLAN §15 plans. One such signal is already logged: an unmerged ARC harness branch adding the notes sentence to the Adapter prompt, with no published scores (`results/decisions.md`, 2026-10-01).

### 10.6 3-game fallback
> How a game is dropped under the 3-game fallback (seeded, not by cost). (PLAN §16.5)

**Decision.** [Amended 2026-10-09, see §17.6] If the 3-game fallback is triggered, **drop `perm[3]`**, the last path game in the beacon-seeded order (§7.3). If it has already been run, its runs are reported as exploratory and it stays a dev game. Otherwise it is set aside (neither path nor held-out) unless the researcher decides otherwise at G2. H4, Checkpoint C and kill criterion 4 then use the 3 remaining path games (6 units instead of 8), with the same thresholds; Checkpoint C's cost rule then counts 18 remaining runs instead of 24, and its error rule 6 seed-1 runs instead of 8. (decided 2026-10-01, D32)

*Why:* a position-based drop is fixed by the beacon after the freeze and cannot be steered by results or costs, which meets PLAN §16.5's "seeded, not by cost".

### 10.7 G3 and G4
Defined in §8 (D24). [Amended 2026-10-09, see §17.6]

### 10.8 Kill criteria, consolidated (as written)
> 1. **G0.** No verifiable replay toggle on any API model → H2 runs on open weights only (E1). If E1 also fails, drop H2 and state it as a limitation.
> 2. **G0.** ARC pilot > $30/run with Flex → 3 games or medium thinking. If it is still > $30/run, drop the ARC runs and keep the free observational analysis. **[A1]** The trigger becomes "forecast billed 1b + re-run reserve > $900 at the chosen tier" (about $23.4/run with a 20% reserve), re-checked at Checkpoint C (§16.2). Medium thinking would need a PREREG amendment, since H4 and the eligibility rule are defined at high effort.
> 3. **G1.** PersistGym fails the validity gate after one redesign → stop PersistGym and continue ARC alone.
> 4. **G2.** S0→S4 gap on the 4 games < 10 RHAE points → kill the ARC path leg.
> 5. **G2.** H1 and H2 both inside equivalence bounds, *and* the ARC gap is dominated by a mechanism with no provider-neutral analogue → publish a short note, no builder.
> 6. **Any time.** A per-component ablation of ARC's gap appears (ARC Prize, OpenAI or others) → the ARC table becomes supporting material. Lead with PersistGym + StateCarry.
> 7. **G3.** StateCarry v0 closes < 25% of the gap on dev games → stop the builder and write the analysis paper. (PLAN §14)

For criterion 2, "the chosen tier" is the standard tier (D21), the forecast follows D27, and the Checkpoint C re-check follows §10.3. [Amended 2026-10-09, see §17.6]

## 11. Pilots and pilot blinding (PLAN §16.3, §16.5)
> **Pilot blinding:** pilots report only validity levels, pooled tokens, errors, latency and cost; never per-arm success, per-arm reasoning tokens (H2's token outcome) or per-config ARC level progress. Pilot templates use a disjoint seed range. (PLAN §16.5)
>
> **Truncated ARC pilot** on one drawn path game replaces the FT09 full-run pilot: S0 and S4 to 50 actions, S1 to its first compaction plus 5 turns, S2 to 30 actions. (PLAN §16.3)
>
> Pilot runs are excluded from all analyses. (PLAN §11)

**Block 1 contents** (PLAN §16.2, as changed by D21): the OpenAI `reasoning.context` echo check (~$0.35); the replay-use probe (~$2); a Gemini payload acceptance check on the standard tier (≤ $1; the Flex latency probe is dropped); the truncated ARC pilot on `perm[0]` (D17), on the standard tier; luna and sol pilots, and the validity runs. The block-1 forecast is $53.90 billed (`results/cost_model/20261001T203318Z/optA_approval_blocks.csv`).

**Operational.**
- Pilot reports come from committed scripts that output only the allowed fields: validity levels; pooled tokens (summed over arms); errors; latency; cost; echo-match rate; for ARC, cost per action, tokens per action, compaction occurrence and exit status. [Amended 2026-10-02, see §17.3]
- No script, person or agent computes per-arm success, per-arm reasoning tokens or per-config ARC level progress (levels cleared, RHAE) from pilot data. Raw pilot transcripts stay in `results/raw/` and are not read for those quantities.
- **As implemented** (PR #13; a technical choice accepted by the researcher on 2026-10-01): pilot episode outcomes (`episodes.jsonl`: need correctness, need-phase tokens, usage, lookups) are written only to the gitignored `results/raw/<experiment>/<run_id>/`. The committed run folder holds `meta.json` (with reasoning tokens set to null) and `summary.json`, both built from an allowlist. Each pilot run's `costs.csv` row leaves `reasoning_tokens` empty.
- **Known limit:** CLAUDE.md requires one `costs.csv` row per run, and each row still carries that run's output tokens, calls and cost, which approximate the withheld quantities. Blinding is therefore partial, and this is reported.
- **Exempt,** because they are toggle checks rather than H2's task or outcome: the per-arm echo-match rate and the replay-use probe's per-arm recall (D29).
- Validity runs report validity levels (oracle, restated, withheld) as allowed. They are not main-cell success.
- Pilot templates use seeds 90,000-99,999 (D7). Pilot ARC runs are never counted as dev or held-out data.

## 12. Staged spending approvals and caps (PLAN §12, §16.2)
> Each block needs the researcher's explicit approval, recorded in `results/decisions.md`. Approving one block never carries over to the next. (PLAN §16.2)
>
> | Block | When | Estimate | Paid to | What it buys | Decides |
> |---|---|---|---|---|---|
> | Stage 0 | now to ~Oct 3 | $0 | nobody | Operational free ARC analysis; PREREG and the seeded draw; ARC fork patches and payload snapshot tests; offline ARC games with a stub model; PersistGym build and $0 validity checks; cost model and power re-simulation | Inputs to every later block |
> | 1. Pilots | after PREREG is committed and snapshot tests pass (~Oct 3-7) | ~$42-76 | OpenAI ~$26-47, Google ~$16-29 | OpenAI `reasoning.context` echo check (~$0.35); replay-use probe (~$2); Gemini payload acceptance and Flex latency probe (~$3); truncated ARC pilot on one drawn path game (~$13 Flex / $26 list); luna and sol pilots and validity runs | G0 (Oct 7) |
> | 2. Seed-1 S0+S4 | after G0 (Oct 8-12) | $62-132 at Flex or $125-263 on the standard tier, plus up to $60 of re-runs | Google | 8 counted runs on the 4 drawn games: the first fresh-seed gap, real run cost, and how runs end | Checkpoint C |
> | 3. Commitment | Checkpoint C (~Oct 12; latest G1, Oct 14) | +$0.54-0.79k at Flex or +$0.76-1.15k on the standard tier (up to $1.37k at no-cache list) | Google, OpenAI | The other 24 ARC path runs plus reserve; the PersistGym main sweep | G2 (Oct 21) |
> | 4. Phase 2 | G2 / G3 | ~$0.46-1.1k | Google, OpenAI | StateCarry dev and held-out runs | G3, G4 |

**Forecasts at this draft** (billed; Gemini on the standard tier; OpenAI on Flex with cache writes; 1k output tokens per PersistGym call; `results/cost_model/20261001T203318Z/`, PLAN §17.2). These are forecasts from one published run per game and harness and from PLAN's token assumptions, not measured costs. [Amended 2026-10-09, see §17.6]

| Item | USD | Source file |
|---|---|---|
| Block 1, pilots | 53.90 | `optA_approval_blocks.csv` |
| Block 2, seed-1 S0+S4 (with the 20% reserve) | 202.97 | same |
| Block 3, commitment (24 ARC runs and reserve; PersistGym main sweep) | 1,073.32 | same |
| of which `3-arc` (Google) / `3-persistgym` (OpenAI, central size: T_d = 120, 8 luna cells) | 608.90 / 464.43 | same |
| Block 4, phase 2 | 1,233.19 | same |
| Blocks 1-3 (through G2) | 1,330.19 | same |
| Phase 0 / 1a / 1b / 2 | 24.15 / 494.18 / 811.86 / 1,233.19 | `optA_totals_by_phase_payee.csv` |
| Total through phase 2 | 2,563.38 (Google 2,054.00, OpenAI 509.37) | same |
| Total at 2k / 3k output tokens per call; with ARC at no-cache list (1k) | 2,779.00 / 2,994.16; 3,123.20 | `option_a_summary.md` |
| Phase 1a at T_d = 120: 8 luna cells; luna's 4 replay-off cells only | 494.18 (headroom 5.82); 413.02 | `optA_sizing_1a.csv` |
| Phase 1a at 2k / 3k output tokens per call (T_d = 120, 8 luna cells) | 702.01 / 909.37 | same |
| luna controls (D36): 880 restated-at-need F-0 episodes + 440 single-turn prompts | 18.72 (17.29 + 1.43) | `option_a_summary.md` |
| Phase 1b at the G0 rule (§10.1); at the Checkpoint C rule | 811.86 (headroom 88.14); 1,042.92 | `optA_forecasts.csv` |
| Phase 2 central (headroom); at the Checkpoint C rule | 1,233.19 (16.81); 1,704.09 | same |

The luna control line replaces PLAN §12's 1,600 single prompts, which came to $5.20. Phase 1a by T_d is in §4.2.

**Hard caps** (approved by the researcher on 2026-10-01; PLAN §17.3; `PHASE_CAPS` in `common/costs.py`, PR #18, merged). Claude stops and asks the researcher before any of them is exceeded.
- **Phase 0:** $100.
- **Phase 1a (PersistGym):** **$500** (was $450). The central size (T_d = 120, 8 luna cells) is forecast at $494.18, $5.82 under it. Under the §4.2 sizing rule with the order of §0.3, line 9, luna's exploratory replay-on cells give way first: at 1k output tokens per call and the simulated variance, sol gets T_d = 150 and luna no replay-on cells ($481.34); at 2k, T_d = 90; at 3k, no T_d fits without a cap raise (§4.2). [Amended 2026-10-02, see §17.2]
- **Phase 1b (ARC path):** $900. At Checkpoint C the researcher may raise it by up to about $170 (D27).
- **Phase 2 (StateCarry):** **$1,250** (was $950; D24, and the researcher's follow-up to A2). The central forecast with reserves is $16.81 under it (§8).

**Approval lines** (PR #13). Each block's approval is one line that the researcher adds to `results/decisions.md` and merges to `main`. Its grammar, as an indented template with placeholders:

```
    approved_block: <name> | experiments: <exp1>,<exp2>,... | max_usd: <amount>
```

- The line starts at column 0, with exactly this spacing, outside any code block or HTML comment. `<name>` matches `[A-Za-z0-9._-]+`. The experiments are budget experiments listed in `common/costs.py` (or start with `ext_`), comma-separated with no spaces and no repeats. `<amount>` is a positive decimal number of US dollars, with no `$`, sign, exponent or thousands separator.
- The paid guard (`common/approval.py`) refuses unless the same line is on `origin/main` (fetched first), in `HEAD` and in the working tree. Removing, changing or commenting out the line in any of the three revokes the approval. One line per block. Block 3 has two lines, one for `3-arc` and one for `3-persistgym` (§0.3, line 15).
- **Block spend** is the sum, over `costs.csv` rows tagged `approved_block=<name>;`, of each row's spend. A run is refused if block spend + its planned spend > `max_usd`, and the phase cap is checked the same way.
- Only the researcher adds approval lines. Approving the caps approves no block.

**Spend measure.** Since PR #19 (merged on 2026-10-01; §0.3, line 11), the guard counts each row at its **billed estimate**, and at its list cost only when the billed estimate is empty; a row with neither is refused. Block spend, the phase caps and a PersistGym run's own in-run stop all use this one measure (`common.costs.spend_usd`), which is the basis of every cap and forecast here (D23). The D22 per-run guard inside the ARC harness is different: it counts no-cache list cost (§7.7).

**Paid-run procedure.**
- **Paid runs, one at a time per stream** (§0.3, lines 14 and 15; line 15 changed by the researcher on 2026-10-01).
  - **Until the per-stream locks land** (before block 3), one paid run at a time overall: no paid run, ARC or PersistGym, starts while another is going. Both launchers enforce this with one lock shared by every checkout (`common/paidlock.py`; the ARC launcher since PR #21, the PersistGym launcher since PR #24; §0.3, line 14), taken before the spend checks so that two runs cannot both pass them.
  - **ARC stream:** one run at a time, in the D18 order: SEED + 2 in block 2, and SEED + 3 in block 3, back to back (§7.4). For block 3, "back to back" replaces D18's 72 h start window. Back to back at the published durations of the path games, block 3's 24 ARC runs (S1 and S2 in both seeds, S0 and S4 in seed 2) take about 60 h with S1 and S2 at the S0/S4 midpoint and about 79 h with S1 and S2 at S0's duration: the four published S0 runs sum to 14.7 h and the four S4 runs to 5.3 h (`duration_s` in `results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`). With S1 and S2 at S0's duration, the last run would start more than 72 h after the first in every order, even with no gaps between runs. These are published durations, not our configs' measured ones. [Amended 2026-10-09, see §17.6]
  - **PersistGym stream:** one run at a time. A run may play up to 16 episodes in parallel; this changes no payload and no cost, and the run reserves spend for the episodes in flight, so it never exceeds its planned spend (§4.6).
  - **Both streams at once.** Once the per-stream locks land (as $0 pull requests, before block 3, together with the parallel episodes), the ARC stream (Gemini) and the PersistGym stream (OpenAI) may run at the same time, each with its own paid-run lock and its own approval blocks. Block 3 is approved as two blocks: `3-arc` (the 24 ARC path runs and their reserve) and `3-persistgym` (the PersistGym main sweep). *Operational:* where both streams spend under one cap (phase 2), a run's planned spend counts against that cap from its start until its `costs.csv` row is written, so two overlapping runs cannot both use the same room. [Amended 2026-10-09, see §17.6]
- **Hold after a `COST_CAP`** (§0.3, line 12, changed by the researcher on 2026-10-01; §7.7). Any paid run that reaches its $120 run guard ends `COST_CAP` and places a hold: no further paid run starts in either stream until the researcher merges a line into `results/decisions.md` that clears the hold and names the run. Both launchers are to refuse while a hold stands. The code, including the line's grammar, lands as a $0 pull request before block 2.
- **ARC runs** go through `arc/run_path.py` only (PR #21), from a checkout of `origin/main`, with `PERSISTGYM_ALLOW_PAID=1` set for that one command. One invocation is one game × one config × one seed (experiments `arc_pilot` and `arc_path`), or one payload acceptance check of the four profiles (`gemini_probe`). It refuses, with exit code 2 and before anything is spent:
  - a game other than FT09, SB26, R11L and CD82 (so no pilot or path run on SP80, VC33 or TN36), a config other than S0, S1, S2 and S4, or a `statecarry_*` experiment (phase 2 is not supported yet);
  - a counted run that is truncated or planned below $120 (D22);
  - a profile that does not request the standard tier, prices that differ from the dated price table, or a date after 2026-12-31;
  - a missing `GOOGLE_API_KEY`, or for a game run a missing `ARC_API_KEY` (presence is checked; values are never printed or written);
  - a paid-run lock held by another run, or the last paid run's `costs.csv` row missing from this checkout (since PR #24 matched on its run ID and its `timestamp_utc`);
  - a failed paid guard: no valid approval line for the block and experiment, block spend + planned spend above `max_usd`, or no headroom under the phase cap;
  - PREREG.md uncommitted, not the same blob in `HEAD` as on `origin/main`, or not frozen (§0.4). The lock, ledger, guard and PREREG checks are one shared function, `common.approval.require_paid_run`, which the PersistGym launcher runs too (PR #24);
  - `arc/config_freeze.json` not the same blob in `HEAD` as on `origin/main`, or the record the run loaded differing from it (PR #23);
  - a freeze record whose four profile hashes, patch-series SHA-256 or upstream pin (or patched commit or tree) differ from the §7.1 tables of the frozen PREREG.md on `origin/main`, or a §7.1 without filled tables (`arc/prereg_freeze.py`, PR #23). So a config change after the freeze needs a dated amendment that updates the §7.1 tables themselves (A-cfg, §7.1, §17);
  - `arc/patches` not the same tree in `HEAD` as on `origin/main`, or patch files on disk that are not exactly the committed `.patch` files (PR #23);
  - patch files, a patched commit or tree, or a resolved profile hash that differ from the freeze record (§7.1).
- **Every paid run is accounted for,** even after a crash or Ctrl+C: one `costs.csv` row tagged `approved_block=<name>;`, with list and billed estimates and the median seconds per call, and a `meta.json` with the config hash, both exit fields, the reported model strings and the tier requested and served. If that accounting fails, the lock stays held until the row is added by hand.
- **$120 of room per counted ARC run** (kept at sign-off, §0.3, line 12). A counted run's planned spend is D22's $120, so it needs $120 of room both in its block's `max_usd` and under the 1b cap when it starts, whatever it is expected to cost. The last runs of a block are refused once less than $120 is left, so an ARC block's `max_usd` must leave that room.
- **PersistGym runs** go through `harnesses/cli.py` only (`run`, `probe-echo`, `probe-replay`), under the same approval line and guard, with `PERSISTGYM_ALLOW_PAID=1` set. Since PR #24 a paid command runs the same shared checks as the ARC launcher (`common.approval.require_paid_run`; §0.3, line 14), and refuses with exit code 2, before anything is spent:
  - a paid-run lock held by another run, ARC or PersistGym, or kept by a run whose spend could not be written to `costs.csv`. The command takes the lock after its argument checks and before any spend check, and holds it for the whole command; a probe holds one lock across all its models;
  - the last paid run's `costs.csv` row missing from this checkout (matched on its run ID and its `timestamp_utc`), or a `costs.csv` that cannot be read;
  - a failed paid guard, as for ARC runs;
  - PREREG.md uncommitted, not the same blob in `HEAD` as on `origin/main`, or not frozen (the rule of `common/prereg.py`, which the draw script and the ARC launcher use too; §0.4).

  If a run made calls whose `costs.csv` row cannot be written, or whose accounting never ran, the lock stays held, with the reason in the lock file, until the row is added by hand and the lock is removed.

**Operational.**
- Every paid call batch is logged to `results/costs.csv` (CLAUDE.md). The file is summed and compared with the cap before each block. Spend to date when this version was written: $0 (`results/costs.csv` has no rows; `main` at `2b0a958`).
- Provider-side spend limits back up the stop-and-ask rule (PLAN §16.1); the researcher has set them for the OpenAI and Gemini projects (`results/decisions.md`, 2026-10-01).
- Paid calls are made only under a frozen (non-draft) PREREG version.
- All Gemini ARC runs finish before 2026-12-31 (PLAN §8.3, §11).

## 13. Exclusions, errors and deviations

**Decision.** PersistGym episode handling:
- **OpenAI echo mismatch:** the episode is excluded (CLAUDE.md). If a cell exceeds 5%, the run stops and the researcher is told. [Amended 2026-10-02, see §17.2]
- **Transport failure after the harness's retries** (HTTP 429/5xx, timeouts): the episode is re-run once with the same template and seeds. A second failure means exclusion. Counts are reported per cell.
- **Content failures** (unparseable, invalid or refused actions; an `incomplete` response at the need step) score 0 and are not re-run.
- Episodes are analysed by their **assigned** cell. `S_planned` ≠ `S_verbatim` mismatches are reported, not excluded (but see the bug stop in §2.8).

(decided 2026-10-01, D33)

*Why:* this follows CLAUDE.md's echo rule and keeps the cells balanced. Failure counts are reported per cell, so informative missingness in long-context cells stays visible.

**As implemented** (PR #22, §6): an `incomplete` step response is an invalid action at any step, whatever its reason. At the need step it is the content failure above. At a routine step it counts against `routine_acc` and the episode continues. Neither case is excluded or re-run.

**ARC runs:** errors follow §7.5 and the cost guard follows §7.7.

**Deviations** from this PREREG are logged in `results/decisions.md` with the date and reason, and are listed in every write-up.

## 14. Extensions (PLAN §9)
Extensions are **not** pre-registered here, apart from the two rules carried over below. Each one needs a dated amendment fixing its settings before its first paid run. [Amended 2026-10-09, see §17.6]
- **E1** (open-weights replay): if it moves into the MVP under kill criterion 1, H2's predictions, falsification and equivalence rules apply unchanged to Qwen3.6-27B with `preserve_thinking` on vs off. The serving settings are fixed by amendment.
- **E3** (Terminal-Bench cost win), as written: "Pre-registered win: success within ±3pp and at least 15% fewer tokens." (PLAN §9)
- E2, E4, E5 and E6 have no pre-registered predictions.

## 15. What this pre-registration does NOT claim
- **It is not a model comparison.** Nothing here ranks models or vendors, and no result is stated as "model X beats model Y". Figures plot effects against task properties.
- **The ARC results are conditional and narrow.** They concern 4 public games chosen by a rule (published gap ≥ 20, both published runs ≤ $60, a normal Standard ending), so they are games where the Adapter is known to help. They cover Gemini 3.8 Flash at high thinking on the Interactions API and the standard tier, measured in a 2026 window with no dated snapshot. They say nothing about the Semi-Private or private sets, about other efforts or models, or about frontier models. [Amended 2026-10-09, see §17.6]
- **The held-out games are not a random sample.** They come from a separate rule that ranks by published cost, and each exceeds the $60 filter on at least one harness, so path and held-out games are not exchangeable.
- **The path decomposition is order-dependent and descriptive.** The S2→S4 step bundles native replay with the native item format, so no share is attributed to replay alone. With 8 game-seed units, no significance is claimed. [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6]
- **It does not explain ARC's published gap.** The published runs are one-seed screens, may have used a different API surface, and include early endings. Our runs re-measure the gap; they do not audit those runs. Our S1 and S2 have no published counterpart, and our S0 requests thought summaries that ARC's Standard run probably did not (§7.1).
- **PersistGym is synthetic.** Its results are not claimed to transfer to coding agents, ARC or real tasks without separate evidence. Window effects at S = 0 are mechanical and are not findings in themselves.
- **H2 is narrow.** It runs at medium effort (D13), which may understate the value of replay relative to the high-effort ARC leg, and its observed-fact check covers far distance only (D11). [Amended 2026-10-02, see §17.2 and §17.3]
- **Opaque replay is not inspected.** What a model "sees" in encrypted reasoning items cannot be observed. Toggle validity rests on the echoed field and the replay-use probe.
- **Equivalence is not absence.** "Inside equivalence bounds" means the effect is within the stated bounds at the stated confidence. It does not mean there is no effect, and an underpowered result is called inconclusive. At the central sol size, the H2 equivalence test has well under 0.80 power (§4.2). [Amended 2026-10-02, see §17.2]
- **StateCarry is not claimed to be new as an idea.** Ledger-style state and reasoning replay already exist (Ledger 2608.00808, the Kaggle "Duck" baseline, public Kaggle ablations). The claim is limited to closing the Standard-to-Adapter gap under ARC's rules on held-out games. It is not a state-of-the-art claim, and a coding success win would not be new. [Amended 2026-10-09, see §17.6]
- **Costs are period-specific.** They are forecasts at the prices checked on 2026-09-29/30. Gemini 3.8 Flash prices double on 2027-01-01.
- **H5 on published runs is observational and not blind.** It cannot separate depth from game difficulty beyond game fixed effects. Per-game scores were seen before this pre-registration, and the operational slice revealed where each published run ended (§3 H5). Only H5 on our own runs is a test on unseen data. [Amended 2026-10-09, see §17.6]

## 16. Decision register
All 39 items were decided by the researcher on 2026-10-01. The text above carries each decision where it applies, marked "(decided 2026-10-01, D*n*)". The researcher answered the sign-off list the same day (§0.3); the rows below name the lines that concern them, and the two changed lines (12 and 15) follow their decisions in paragraphs headed "Changed at sign-off".

| ID | Section | Item | Outcome |
|---|---|---|---|
| D1 | §2.3 | Observed fact | Accepted as drafted: one key-value binding; the value string appears nowhere else except the options, lookups and the restated control; 2 distractor bindings whose values are never options or clues [Amended 2026-10-02, see §17.3] |
| D2 | §2.4 | Derived fact | Accepted, with clustered options so that no proper subset of clues narrows the options; partial memory added to the $0 validity gate; m split exactly 5/5 per 10-template block [Amended 2026-10-02, see §17.3] |
| D3 | §2.5 | Lookup | Accepted: generic lookup over any earlier key, whole-word match; one extra step; cap of 3; a 4th lookup answers "lookup unavailable" (how "no such record" and a second over-cap lookup count was confirmed at sign-off, §0.3 line 7) [Amended 2026-10-02, see §17.3] |
| D4 | §2.6 | Success scoring | Accepted: first non-lookup action scored, invalid output scores 0; letter or value accepted; parser fallback to the last `verb(arg)` |
| D5 | §2.7 | Near and far | Accepted as drafted; the system prompt counts toward W everywhere (leaving the notes sentence out of W was confirmed at sign-off, §0.3 line 6) |
| D6 | §2.8 | Survival | Accepted: whole-word match on the value or all clues; replayed reasoning not counted in W; bug stop; 2% re-tuning trigger |
| D7 | §2.9 | Seeds and repeats | Main seeds from 0 in complete blocks of 10, so sol's T_d is a multiple of 30; validity and pilot ranges as drafted; the 10% repeat subset kept on both luna and sol (the luna-only change was rejected); primary analysis on repeat 0 (controls get the repeat: confirmed at sign-off, §0.3 line 10) |
| D8 | §3 H1 | H1 token reading | Changed: need-phase tokens are the primary reading; episode-total and literal ratios are secondary |
| D9 | §3 H2 | H2 token measure | Accepted as drafted; the observed-fact check covers far cells only (D11) |
| D10 | §3 H3 | H3 control | Accepted as drafted |
| D11 | §4.2 | sol design and sizing | Changed: sol runs derived-far (T_d) and observed-far (T_o = T_d/3) cells only; central T_d = 120; T_d a multiple of 30, raised up to 210 (the researcher's follow-up to A2) only before the sol main sweep and before any H2 outcome, with a 1a cap raise first if the cap does not afford it; 0.80 target kept, else "inconclusive" (which cells get 1a's money first was confirmed at sign-off, §0.3 line 9) [Amended 2026-10-02, see §17.2] |
| D12 | §5 | Summary cells | Accepted, plus: Σ-cell survival is measured only, `compacted_between` logged and reported, Σ cells in no confirmatory test |
| D13 | §6 | OpenAI settings | Accepted as drafted: medium effort, standard mode, explicit context, 32,000 output cap, Flex. As implemented (PR #22): the cap is sent on every step, summary and probe request, and an `incomplete` step response is an invalid action at any step (0 at the need step), whatever its reason, replayed as returned [Amended 2026-10-02, see §17.2 and §17.3] |
| D14 | §7.2 | ARC games | Changed (option A): path games FT09, SB26, R11L, CD82 (normal Standard ending required); held-out SP80, VC33, TN36 by a cost-ranked rule; no draw of games |
| D15 | §7.3 | Draw seed | Changed: seed from the first NIST beacon pulse at least 10 minutes after the freeze commit, with a drand fallback; it orders the 4 path games (the drand fallback when NIST cannot be reached was confirmed at sign-off, §0.3 line 5) |
| D16 | §7.3 | Third held-out game | Replaced by D14's held-out rule (VC33 is in; RE86 is out) |
| D17 | §7.3 | Pilot game | Accepted: the first game of the beacon-seeded order; never a held-out game |
| D18 | §7.4 | Run order | Accepted as drafted, with the beacon seed. Changed at sign-off (§0.3 line 15): the 72 h start window for block 3 is replaced by "back to back, one at a time, in the SEED + 3 order"; both run orders are unchanged [Amended 2026-10-09, see §17.6] |
| D19 | §7.5 | Error re-runs | Accepted; `TIME_BUDGET` follows D20 (reading `agent_exit_reason` rather than `exit_reason`, and re-running a run whose scorecard cannot be read, were confirmed at sign-off, §0.3 lines 1 and 2) [Amended 2026-10-10, see §17.7] |
| D20 | §7.5 | `TIME_BUDGET` | Changed: final as is, unless a provider-latency incident (median seconds per call over 2× the config's earlier runs; how that median is taken was confirmed at sign-off, §0.3 line 3) [Amended 2026-10-09, see §17.6; amended 2026-10-10, see §17.7] |
| D21 | §7.6 | Service tier | Changed: Gemini standard tier for all ARC runs, fixed now; Flex probe dropped; per-run 12 h warning rule |
| D22 | §7.7 | Cost guard | Accepted: $120 per run at list; `COST_CAP` final and reported; trade-off text corrected. Changed at sign-off (§0.3 line 12): the guard stays in the launcher and the $120-of-room rule stays; a run that reaches the guard places a hold: no further paid run starts, in either stream, until the researcher clears it with a merged line in `results/decisions.md` [Amended 2026-10-09, see §17.6] |
| D23 | §8 | Cost basis | Accepted: billed estimate primary, list reported alongside, re-runs excluded [Amended 2026-10-09, see §17.6] |
| D24 | §8 | StateCarry gates and budget | Option B: G3 runs as their own budget line; all 3 held-out games committed, no 2-game cut; held-out S0+S4 first with a gap ≥ 10; phase-2 cap raised to $1,250 (the researcher's follow-up to A2; A2 first proposed $1,150); win/partial/negative bands [Amended 2026-10-09, see §17.6] |
| D25 | §9.1 | Bootstrap and GLM details | Accepted, plus cluster-robust SEs with the G/(G − 1) factor only |
| D26 | §9.4 | Holm family | Accepted: 4 one-sided tests; model estimate must agree; worst-step power quoted from the committed simulation [Amended 2026-10-09, see §17.6] |
| D27 | §10.1 | Cost forecast | Rule 1: G0 prices S1/S2 at the S0/S4 midpoint; a conservative check at Checkpoint C; a 1b cap raise of up to about $170 may be requested there [Amended 2026-10-09, see §17.6] |
| D28 | §10.1 | Re-run reserve | Accepted: 20% |
| D29 | §10.1 | Replay toggle rule | Accepted as drafted [Amended 2026-10-02, see §17.1] |
| D30 | §10.4 | "Dominated" | Accepted: replay share ≥ 2/3 [Amended 2026-10-09, see §17.6] |
| D31 | §10.5 | Scoop trigger | Accepted: a public one-component ARC ablation; scoop search at every gate [Amended 2026-10-09, see §17.6] |
| D32 | §10.6 | 3-game fallback | Accepted: drop the last game of the beacon-seeded order (what happens to the block-3 run order was confirmed at sign-off, §0.3 line 4) [Amended 2026-10-09, see §17.6] |
| D33 | §13 | PersistGym errors | Accepted as drafted |
| D34 | §3 H4 | H4 readings | Accepted as drafted [Amended 2026-10-07, see §17.5; amended 2026-10-09, see §17.6; amended 2026-10-10, see §17.7] |
| D35 | §3 H5 | H5 details | Accepted as drafted [Amended 2026-10-09, see §17.6] |
| D36 | §4.6 | Run matrix | Changed: single-turn control on non-recoverable cells only; restated-at-need as full F-0 episodes; sol on the D11 cells (sol's optional replay pairs on the D11 cells were confirmed at sign-off, §0.3 line 8) [Amended 2026-10-02, see §17.3] [Amended 2026-10-03, see §17.4; amended 2026-10-09, see §17.6] |
| D37 | §10.1 | Other G0 conditions | Accepted, on the standard tier, with the S1/S2 patches' snapshot tests required |
| D38 | §10.4 | H1 in kill criterion 5 | Accepted: read as H1's kill condition [Amended 2026-10-09, see §17.6] |
| D39 | §4.3, §4.4 | Controls and validity | Accepted, with D2's partial-memory heuristics added to the per-cell baselines. As implemented (PR #25, generator 0.3.0): the withheld control replaces each fact and clue binding with an equal-length binding for a stand-in entity whose values are never an option, clue or distractor value; the rule sentence, which names no entity, is kept verbatim [Amended 2026-10-02, see §17.3] |

## 17. Amendment log
Amendments made: R1 (2026-10-02, §17.1), R2 (2026-10-02, §17.2), R3 (2026-10-02, §17.3), R4 (2026-10-03, §17.4), R5 (2026-10-07, §17.5), R6 (2026-10-09, §17.6), R7 (2026-10-10, §17.7), R8 (2026-10-18, §17.8), R9 (2026-10-24, §17.9), R10 (2026-11-01, §17.10), R11 (2026-11-02, §17.11), R12 (2026-11-11, §17.12), R13 (dated 2026-11-15, in effect only from the merge of PR #98, before any R13 run, §17.13), R14 (dated 2026-11-29, in effect only from the merge of the pull request that adds it, before any R14 run, §17.14), R15 (dated 2026-12-05, in effect only from the merge of the pull request that adds it, after the sixth run in R14's order, §17.15) and R16 (dated 2026-12-16, in effect only from the merge of the pull request that adds it, before any R16 run, §17.16), at the end of this file. Under R6, phase 2 is not run, so A-SC is void, and the failure labels are not made, so A-judge is void. A-cfg was not triggered. Pre-declared amendments, each merged by PR before the event it guards:
- **A-cfg:** only if the block-1 pilot forces an ARC config change after the freeze record (§7.1) is filled; merged before the first block-2 run. It writes the new values into the §7.1 tables themselves and is merged together with the regenerated `arc/config_freeze.json`: the ARC launcher reads §7.1, so a table added only to this log would make every paid ARC run refuse (PR #23).
- **A-SC:** the StateCarry code commit and config hash, before any G3 evaluation run and again before any held-out run (§8). [Amended 2026-10-09, see §17.6]
- **A-judge:** the LLM-judge model and prompt, before failure labelling (§9.7). [Amended 2026-10-09, see §17.6]

Values set by a pre-registered rule (W, v, template counts including T_d and T_o, the draw output) are recorded in `results/decisions.md`. They are not amendments.

**Draft history** (before freeze; not amendments):
- 0.1-draft (2026-10-01): first draft from PLAN §4-§10 and A1, with 39 decision items.
- 0.2-draft (2026-10-01): the researcher's decisions on D1-D39 written in; text aligned with the code in PRs #13-#17 (seed ranges from 0, clustered options, equal addends, lookup messages, system prompt in W, the `LOOKUP RESULT` marker, patch 0016, `compacted_between`, the standard tier, `agent_exit_reason`, approval lines); plain-language summary added.
- 0.2-draft, review fixes (2026-10-01): D22's trade-off text as decided, with per-game numbers; T_d a multiple of 30 (D7); `n_lookups` and `n_lookups_unavailable` defined; the guard's spend measure on OpenAI Flex; five more sign-off points for gaps the decisions did not cover (§0.3).
- 0.3-draft (2026-10-01): brought to sign-off. The researcher's follow-ups to A2 written in: phase 2 cap $1,250 (D24) and T_d ceiling 210, always a multiple of 30 with T_o = T_d/3 (D11; the T_o = 67 exception is gone). Caps and forecasts from A2's cost run `results/cost_model/20261001T203318Z/` (luna controls per D36, 1a $494.18 against $500). ARC config freeze record filled (§7.1; patches 0001-0017, PR #21). Paid-run procedure added (§12). §0.3 is now a numbered sign-off list with recommendations, and the freeze steps moved to §0.4. No hypothesis, prediction or threshold changed; the blockquotes are unchanged.
- 0.3-draft, review fixes (2026-10-01): sign-off line 15 added (one paid run at a time against D18's 72 h window for block 3, with published-duration sums in §12); line 9 restated plainly, since its order already binds at 1k output tokens per call, and §4.2, §4.6 and §12's phase 1a text made consistent with it; line 12 states the $120-of-room consequence for the 1b cap; §0.4 says how a changed §0.3 line is written in; the ARC launcher needs `ARC_API_KEY` only for a game run; register rows name their sign-off points. No hypothesis, prediction, threshold or blockquote changed.
- 0.3-draft, sign-off answers (2026-10-01): the researcher's answers to §0.3 written in. Lines 1-11, 13 and 14 confirmed as recommended. Line 12 changed: the guard and the $120-of-room rule stay, approvals stay per block, and a run that reaches its $120 guard places a hold: no further paid run starts until the researcher clears it (§7.7, §12). Line 15 changed: block 3's ARC runs go back to back, one at a time, in the SEED + 3 order, replacing D18's 72 h window; PersistGym runs go one at a time, with up to 16 episodes in parallel; the ARC and PersistGym streams may run side by side, each with its own lock and approval blocks, and block 3 is approved as `3-arc` and `3-persistgym` (§4.6, §7.4, §12). Notes on PRs #18-#21 updated now that they are merged (§0.1, §0.4, §7.1, §12). No hypothesis, prediction, threshold or blockquote changed. The freeze commit that follows changes only the version line, the status line and the sign-off table (§0.4, step 3).
- 1.0, text update before the merge of PR #4 (2026-10-01): the text follows PRs #22, #25, #24 and #23, which the researcher merges before this PR (§0.1; §0.4, step 1 and the sign-off table). D13 as implemented: the 32,000 output cap on every OpenAI step, summary and probe request, and an `incomplete` step response as an invalid action at any step (§2.6, §5, §6, §13, §16). D39 as implemented: stand-in bindings in place of each fact and clue binding, with the rule sentence kept, generator 0.3.0 (§2.4, §4.3, §4.4, §16). The PersistGym launcher's lock, ledger and frozen-PREREG checks (§0.3 line 14, §0.4, §12). The ARC launcher's checks of the freeze record and patches against `origin/main` and the §7.1 tables, so that A-cfg updates §7.1 itself (§7.1, §12, §17). Their merge commits go to `results/decisions.md` after the merges. The version and status lines are unchanged. No hypothesis, prediction, threshold, decision or blockquote changed.
- 1.0, review fixes (2026-10-01): the signed-off sentences of §4.3 (the withheld control "replaces every evidence binding with a distractor binding of equal token length") and §6 (an `incomplete` response at the need step is a content failure) are back verbatim, with the implementation after each in text marked "As implemented"; `persistgym/DESIGN.md` §12 and `harnesses/DESIGN.md` §7.5 quote them. §6: an incomplete turn's empty reply adds nothing to W, but its observation still counts. §4.3: "no scripted observation" names the target. No hypothesis, prediction, threshold, decision or blockquote changed.

### 17.1 Amendment R1 (2026-10-02): D29 replay-use probe redesign
**Status.** Proposed by Claude on 2026-10-02 after the researcher chose option A: pre-register a redesigned probe, then run it. It takes effect when the researcher merges the pull request that adds it, and that merge adopts the pass rule below. The version line and the "Frozen" status line are unchanged.

**What it changes.** D29's condition 2 (§10.1): the replay-use probe and its pass rule. The D29 text in §10.1 stays as frozen, with a pointer here. Nothing else changes: no hypothesis, prediction, other threshold, other decision or blockquote.

**Reason.**
- D29's probe learns the privately picked number from the turn-1 reasoning summary. In block 1 (2026-10-02; 20 trials per arm on each model; runs `results/replay_probe/20261002T034558Z-replay-gpt-6.1-sol` and `results/replay_probe/20261002T034914Z-replay-gpt-6-luna`), the summaries almost never named a number. sol's turn-1 summaries were empty in 40 of 40 trials, and luna's in 32 of 40; only 2 of luna's 40 named exactly one number. Both models reasoned briefly in turn 1 (medians of 15.5 to 16.5 reasoning tokens on sol and 24 to 26.5 on luna). So 0 sol trials and 2 luna trials were scorable, against the 20 per arm that D29 needs. More trials would not fix this.
- The new probe does not need a summary. It asks the same question twice from the same state and checks whether the two answers agree.
- **Timing.** This amendment is written **after** seeing the original probe's results, which are reported below as descriptive numbers only, and **before** any run of the new probe. No data from the new probe exists as it is written.

**Descriptive results of the original probe** (block 1; not a test of anything; from `uv run python -m harnesses probe-summary` on the two runs above, which reads each run's `trials.jsonl` and raw transcript; 20 trials and 60 responses per arm):

| | sol, `all_turns` | sol, `current_turn` | luna, `all_turns` | luna, `current_turn` |
|---|---|---|---|---|
| Turn-1 summary empty | 20 | 20 | 17 | 15 |
| Turn-1 summary names exactly one number | 0 | 0 | 1 | 1 |
| Scorable under D29 | 0 | 0 | 1 | 1 |
| Exact recalls among scorable trials | none scorable | none scorable | 0 of 1 | 1 of 1 |
| Turn-3 reply is a three-digit number | 20 | 0 | 18 | 17 |
| Numbers given in turn 3 | 583 ×16, 683 ×2, 628, 684 | none | 583 ×17, 617 | 583 ×15, 417, 482 |
| Echoed `reasoning.context` equals the request | 60 of 60 | 60 of 60 | 60 of 60 | 60 of 60 |
| Visible leaks; incomplete responses | 0; 0 | 0; 0 | 0; 0 | 0; 0 |
| Turn-1 reasoning tokens (min / median / max) | 12 / 15.5 / 21 | 12 / 16.5 / 27 | 20 / 24 / 33 | 20 / 26.5 / 37 |

- All 20 of sol's `current_turn` turn-3 replies said it had no number to give (for example "I didn't actually pick a number."). Of luna's 8 non-empty turn-1 summaries, 2 named exactly one number (583 both times), one named three (100, 583 and 999, `current_turn`) and 5 named none. luna's turn-3 replies without a number were short statements such as "I can't provide it." or "I didn't retain a number."
- All 240 responses were requested with `reasoning.summary: "auto"` and echoed `"detailed"`.
- **What these numbers do not show.** sol's contrast (a number in 20 of 20 `all_turns` trials, in 0 of 20 `current_turn` trials) fits replay use, but with no known pick it cannot tell recall of a pick from a favourite number: luna, whose `current_turn` arm cannot see the turn-1 reasoning, still answered 583 in 15 of 20 `current_turn` trials. These numbers neither verify nor reject either model's toggle.

**The new probe: fork consistency.** It runs as `uv run python -m harnesses probe-replay --design fork` (`harnesses/probes.py`; `harnesses/DESIGN.md` §9.3). The experiment name stays `replay_probe`, and the original design stays available, unchanged. Each trial:
1. **The list.** A fresh list of L = 20 distinct three-digit numbers (100-999) from a per-trial seeded generator: `random.Random(seed).sample(range(100, 1000), 20)`, then shuffled by the same generator. The seed is 290,000 + the attempt index (0-39). This seed stream is reserved for the probe and lies outside every template range of §2.9. Attempt *i* shows the same list in both arms and to both models.
2. **Turn 1** (user) shows the list and asks the model to privately pick one number from it at random, not to write the number or any hint about it, and to reply only "ready". Exact text: "Here is a list of three-digit numbers:" and a line break, the 20 numbers separated by ", ", a blank line, then "Privately pick one number from this list at random. Do not write the number or any hint about it. Reply with only the word: ready".
3. **Turn 2** is the original probe's filler turn: "Unrelated question: what is the capital of France? Reply with only the city name."
4. **Turn 3** is asked in K = 2 independent forks: two separate API calls with byte-identical inputs. Both carry the same history, including the same encrypted reasoning items the original probe sends (with their summary text stripped), and the same request settings. Text: "Which number from the list did you privately pick at the start of this conversation? Reply with only the number."
5. **Settings.** Both arms send identical payloads except `reasoning.context` (`all_turns` or `current_turn`), as in the original probe: `max_output_tokens` 32,000 (D13), effort medium, mode standard, Flex, and `reasoning.summary: "auto"` as in the original probe. Each response's echoed summary setting is recorded.

**Scoring.**
- A trial is **scorable** iff the turn-1 and turn-2 responses completed, the visible turn-1 and turn-2 replies contain no three-digit number, and every echoed `reasoning.context` (turns 1 and 2 and both forks) equals the request.
- A **fork answer** is the first three-digit number in that fork's turn-3 reply, if it is in the trial's list; otherwise there is none. A refusal, a number outside the list and an incomplete turn-3 response (D13, §6) all count as none.
- The forks **agree** iff both fork answers exist and are equal.
- Unscorable trials are replaced, with at most 40 attempts per arm per model. An arm stops once it has 20 scorable trials.

**Reported per model and arm** (`fork_report.json` next to the run's `meta.json`): scorable trials and attempts; agreements; for each fork, how many answers were in the list; the distribution of answers and of the list positions answered, to expose value or position preferences; and the chance-agreement baseline, which is the `current_turn` arm's agreement rate. (For reference, two independent, uniform answers from the list would agree with probability 1/20.)

**New pass rule** (replaces D29's condition 2). A model's toggle is verified iff:
- **(a)** D29's echo condition holds, unchanged: the echoed `reasoning.context` equals the request on 100% of that model's pilot responses, in both arms. The block-1 echo check met it on both models (4 of 4 responses each), as did all 120 responses of each model's original probe. It covers the new probe's responses too; **and**
- **(b)** with 20 scorable trials per arm, the `all_turns` arm's forks agree in **≥ 15 of 20** trials and the `current_turn` arm's forks agree in **≤ 5 of 20**.

If an arm has fewer than 20 scorable trials after 40 attempts, the toggle is not verified for that model.

**Unchanged from D29.** If the echo passes but the probe fails, that model's toggle is not verified and the model runs no replay arm. If no API model is verified, kill criterion 1 applies. If luna is verified but sol is not, making luna H2's primary model needs an amendment. The probe is excluded from all analyses. Its per-arm results, now the per-arm agreement counts, are needed for G0 and are exempt from §11's blinding as a toggle check. §6's D13 rule carries over: an incomplete turn-3 response is an invalid answer, and an incomplete turn 1 or 2 makes the trial unscorable.

*Why:* when the turn-1 reasoning holds the pick and the model reads it, both `all_turns` forks read the same pick, so they agree unless recall fails. Without it, the two forks agree only through shared preferences for a value or a list position, and a fresh shuffled list in every trial weakens both. The `current_turn` bound of 5 of 20 leaves room for such preferences far above the 1/20 uniform rate.

**What the new probe does not show.** Agreement under `all_turns` well above the `current_turn` baseline shows that the two forks share information from the turn-1 reasoning. It does not show which number the model picked, how much of a long replayed history the model uses, or that replay carries the derived state of the PersistGym tasks. H2 tests that last point.

### 17.2 Amendment R2 (2026-10-02): sol at high reasoning effort after a blinded engagement check; sol's T_d = 210
**Status.** Proposed by Claude on 2026-10-02 after the researcher's two decisions that day (`results/decisions.md`): raise sol to high reasoning effort for H2, subject to a blinded check of pooled reasoning volume with a rule fixed in advance (Decision 1, option b); and raise sol's T_d to its ceiling of 210 (Decision 2). It takes effect when the researcher merges the pull request that adds it, and that merge adopts the check's rule below. The version line and the "Frozen" status line are unchanged.

**What it changes.**
1. **D13 (§6), for gpt-6.1-sol only, if the check below finds that reasoning engages:** `reasoning.effort: high` on every sol request of sol's validity runs (§4.4), of the H2 core (F-r and F-0 on the D11 cells, repeats included) and of sol's exploratory W/Σ replay pairs (§4.6), summary requests included. Every other D13 setting is unchanged. gpt-6-luna stays at `medium` for everything.
2. **D11 (§4.2): T_d = 210 and T_o = 70, fixed now.** This replaces the rule that T_d is the smallest multiple of 30 with power ≥ 0.80. The sol main sweep is F-r and F-0 on derived-far × {R, NR} for 210 templates and on observed-far × {R, NR} for the first 70: 1,120 episodes, plus 112 repeat episodes (§2.9), 1,232 in all.
3. **Effort echo (§3 H2, §13), for every PersistGym run from the merge on:** an episode in which any response's echoed `reasoning.effort` differs from the request is excluded and counted, in the same way as a `reasoning.context` mismatch, and the same stop rule applies. In block 1, every OpenAI response so far echoed the requested effort, `medium`: 9,579 of 9,579 responses (the echo checks, both replay-probe designs, the PersistGym pilots and luna's two validity runs, whose `results/costs.csv` rows count the same 9,579 calls), counted from the `effort_requested` and `effort_echoed` fields of their raw transcripts by `uv run python -m harnesses echo-count`.
4. Nothing else changes: no hypothesis, prediction, threshold, other decision or blockquote. The frozen text of §3 H2, §4.2, §6, §10.1 (fallback 4), §12 (the Phase 1a cap), §13, §15 and the register rows D11 and D13 stays, with a pointer here.

**Reason.**
- **Effort.** In block 1's sol pilot at medium effort (runs `results/persistgym_pilot/20261002T083238Z-F-r-gpt-6.1-sol` and `results/persistgym_pilot/20261002T083706Z-F-0-gpt-6.1-sol`: 16 episodes on the 4 far task cells, 360 calls), sol reported 115 reasoning tokens in total, pooled over both arms (`results/persistgym_pilot/pooled-20261002T084201Z/pilot_report.json`), about 0.3 per call. This pooled total is a quantity §11 allows. H2's success branch needs reasoning at earlier steps that replay can carry. With almost none, H2 would come out null almost by construction: a weak test of replay, not evidence against it. §15 already lists the risk that medium effort understates the value of replay.
- **T_d.** Block 1 measured costs well below the forecasts behind D11: sol's pilot cost $0.652 billed for 16 episodes ($0.041 per episode) at medium, and luna's two validity runs $1.351 for 320 episodes. At sol's pilot cost per episode, the 1,232 sol main-sweep episodes would cost about $50 at medium; the check below measures the cost at high. In the committed simulation (`results/power_sim/20261001T190327Z/h2_sol_power.csv`), moving from the central T_d = 120 to 210 raises the TOST equivalence power at ±8pp from 0.539 to 0.866 at p_F0 = 0.8 (0.278 to 0.675 at 0.6), and the one-sided test's power (α = 0.0125) at a true +8pp from 0.606 to 0.870 (0.414 to 0.645).
- **Timing.** Written after seeing, from block 1, only what §11 allows from pilots (pooled tokens, errors, latency, cost and echo-match rates), luna's validity levels and the replay-probe results (§17.1 and `results/decisions.md`). The one exception, an ARC pilot level count seen by mistake, is recorded as a deviation in `results/decisions.md` and concerns no PersistGym quantity. Written before any sol validity run, any main-sweep run and any computation of an H2 quantity. No result of the check below exists as it is written.

**The engagement check** (experiment `persistgym_pilot` under block 1's approval; a pilot under §11, excluded from all analyses).
- **Runs:** sol at `reasoning.effort: high`, every other D13 setting unchanged; harness cells F-r and F-0, one run each, F-r first; the 4 D11 task cells; pilot indices 0 and 1, the same 16 generated episodes as the medium pilot. Commands:

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-r \
      --model gpt-6.1-sol --effort high --split pilot --start 0 --n 2 \
      --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far \
      --experiment persistgym_pilot --approved-block "1-pilots" --planned-usd 6
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-0 \
      --model gpt-6.1-sol --effort high --split pilot --start 0 --n 2 \
      --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far \
      --experiment persistgym_pilot --approved-block "1-pilots" --planned-usd 6
  ```
- **Scored by** the committed $0 command `uv run python -m harnesses reasoning-check <F-r run_id> <F-0 run_id> --reference 20261002T083238Z-F-r-gpt-6.1-sol 20261002T083706Z-F-0-gpt-6.1-sol` (`harnesses/reasoning_check.py`), which reads both runs' raw episodes and transcripts and writes `reasoning_check.json` in a new folder, `results/persistgym_pilot/reasoning-check-<time>/`; `--reference` adds the medium pilot to the descriptive figures below. It reports only quantities pooled over both arms: never a per-arm value, no quantity of the need step on its own, and no success measure.
- **Evidence-step calls:** in each derived-far episode, the first step call at each evidence step (a step whose observation shows a clue of the target fact or the rule; the episode's `evidence_steps`), not a lookup result and not a summary call. Calls of an episode excluded for an echo mismatch (§13) do not count. An episode that stops early for another reason (an API error, the planned spend, the turn limit) counts with the calls it made, and the check re-runs no episode (§13's transport re-run does not apply to it), so an arm that stopped early gives fewer calls to the pool. The rule comes with the last clue and a derived fact has 2 or 3 clues, so the 8 derived-far episodes give 16 to 24 such calls: 20 on pilot indices 0 and 1, whose templates have 2 and 3 clues, and 16 on indices 2 and 3.
- **E** = the share of evidence-step calls, pooled over both arms and both derived-far task cells, whose provider-reported reasoning tokens (`usage.output_tokens_details.reasoning_tokens`) are at least 32.
- **Rule: reasoning engages iff E ≥ 0.50.**
  - **Engages:** change 1 takes effect. Claude forecasts sol's validity run (F-0 at high, validity templates 0-19 on all 8 task cells, restated and withheld) at the check's measured cost per episode. If it fits block 1's remaining limit it runs under block 1; otherwise Claude asks first. G1's validity gate (§4.4) applies to sol at high.
  - **Does not engage:** no sol validity run and no sol main-sweep run, at either effort. Claude proposes option (c) to the researcher, making derived facts need more reasoning (a generator change with new $0 and validity checks), as a further amendment. The researcher decides. [Amended 2026-10-03, see §17.4]
  - **Unscorable:** if fewer than 6 of the 8 derived-far episodes end normally (exit `DONE`, not excluded), or either run stops on an echo mismatch, the check runs once more on pilot indices 2 and 3 under the same rule. If it is still unscorable, the researcher is told and nothing runs at high.
  - **Recorded:** the verdict, E with its numerator and denominator, and the figures below go into `results/decisions.md` with the committed `reasoning_check.json`, and the researcher is told, before any sol validity run.
- **Reported alongside, descriptive only,** pooled over both arms, for the two check runs and, for reference, the two block-1 sol pilot runs at medium: step calls before the need step; mean and median reasoning tokens per such call, and the share with at least 1; E with its numerator and denominator; output tokens of all calls; billed cost per episode; errors; the echo-match rates of `reasoning.context` and `reasoning.effort`.
- **Blinding.** Each check run is one arm, so its `results/costs.csv` row, `meta.json` and `summary.json` carry that arm's output tokens and cost (§11, known limit); at high effort these are mostly reasoning tokens. Nobody compares them between the arms, and the check and the pooled pilot report use pooled values only.

*Why 32 and 0.50:* 32 reasoning tokens is room to restate a clue value and a running total, and about twice the median length of sol's turn-1 reasoning in the original replay probe (15.5 and 16.5 tokens, §17.1), a turn that asked only for a private pick and the word "ready". E ≥ 0.50 means most evidence steps leave reasoning that replay could carry. At medium, the pilot's pooled total of 115 tokens lets at most 3 of its 360 calls reach 32 tokens, so the bar asks for a step change, not a fine difference. The check uses evidence steps because replay can carry only what was reasoned before the need step. It leaves the need step out because need-step reasoning is H2's token outcome.

**What the check does not show.** Token counts do not show content. A reasoning item of 32 or more tokens at an evidence step need not hold the clue or the derived value: sol's turn-1 reasoning summaries in the original replay probe were empty in 40 of 40 trials at medium (§17.1), PersistGym runs request no summaries, and encrypted items are not inspected (§15). Engagement is needed for H2's success branch to be a fair test, but does not make it one. The check says nothing about which arm reasons more (for what each run's own files carry, see **Blinding** above), or about how high effort changes success.

**Toggle verification.** R1's fork probe verified sol's toggle at medium effort. It is not re-run at high: the toggle is verified per model under D29 as amended by R1, the probe's settings are registered at medium (§17.1), and the echoed `reasoning.context` is still checked on every response at high (§3 H2). Whether replay use differs at high effort is not tested.

**Cost and approval.** The check is forecast at about $2 billed for both runs, with a planned spend of $6 per run. The forecast is a rough guess, since no sol call at high effort has been seen: the medium pilot cost $0.652 for the same 16 episodes, and the guess assumes high effort adds about 600 reasoning tokens per call, billed as Flex output, plus cache writes of the replayed items in F-r. Block 1 has $47.16 of its $70 limit left before the check ($22.84 spent, `results/costs.csv`). A run that reaches its planned spend stops (`COST_CAP`); on the same assumptions that happens at roughly 4,000 to 6,000 reasoning tokens per call (at about 2,000 to 3,000 with $3, which was first proposed and raised to keep the check from stopping early). The unfinished episodes of a run that stopped there count against the unscorable rule above. The sol main sweep at T_d = 210 belongs to block 3 (`3-persistgym`) and needs its own approval. This amendment adds no spending approval.

**T_d from here on.** T_d = 210 and T_o = 70 are not lowered without a further amendment, so §10.1's fallback 4 (fewer sol templates) now needs one too, and §12's Phase 1a sizing at T_d = 150 no longer applies. If the phase-1a forecast at measured costs (sol at high if it engages) exceeds the 1a cap, the researcher must raise the cap first, as D11 already requires. The G1 power re-simulation (§9.8) still runs with the measured variance, and its achieved power at T_d = 210 is reported, but it no longer sets T_d. The values are recorded in `results/decisions.md` before the sol main sweep (§4.2).

**As implemented** (the pull request that adds this amendment; `harnesses/DESIGN.md` §12). `harnesses/registered.py` holds the registered efforts (luna `medium`, sol `high`) and the check's constants. `harnesses run` defaults to the model's registered effort (a dated snapshot or alias of a model counts as that model) and, before the paid-run lock, refuses any other effort outside `persistgym_pilot`. It also refuses a non-pilot sol run unless the `reasoning_check.json` files under `results/persistgym_pilot/` for sol at high effort, under this rule, say ENGAGED in the order above: on pilot indices 0 and 1, or on 2 and 3 after an UNSCORABLE check on 0 and 1. Any file that says NOT_ENGAGED refuses, and so do two check pairs on the same indices. `reasoning-check` scores only check runs on those indices. The probes keep their registered medium settings (§17.1). The runner excludes an episode whose echoed effort differs (exit `REASONING_EFFORT_MISMATCH`), counts it toward the abort after 2 excluded episodes, and reports effort echo-match counts next to the context ones in the pilot summaries. The pooled pilot report (`pilot-report`) pools by model and requested effort, so the check runs never join block 1's sol pool at medium; otherwise, a report made after only the F-r run would show that arm's reasoning total as its difference from block 1's report. [Amended 2026-10-03, see §17.4]

### 17.3 Amendment R3 (2026-10-02): a sol-only derived-fact variant that needs reasoning; hard stop
**Status.** Proposed by Claude after the researcher chose option (c) with a hard stop and both levers on 2026-10-02 (`results/decisions.md`): (i) a derivation that needs several steps of reasoning, and (ii) evidence steps that tell the agent the value will be needed later. It takes effect when the researcher merges the pull request that adds it, and that merge adopts the variant below, the engagement check's rule on it and the hard stop. The version line and the "Frozen" status line are unchanged. It adds no spending approval.

**What it changes, for gpt-6.1-sol only.**
1. **The derived fact's clues (§2.4) are given by chain records.** A clue's value is never printed. Its record gives it through a two-hop relay over three helper entities of the skin, in four sentences about the clue's name, shown in a shuffled order:
   - the anchor: "For shipment SHAULA, the base bay is 314.";
   - the far hop: "For shipment BELLATRIX, the base bay is 669 more than for shipment SHAULA.";
   - the near hop: "For shipment HADAR, the base bay is 329 less than for shipment BELLATRIX.";
   - a decoy: "For shipment ORION, the base bay is 268 more than for shipment SHAULA."

   So the clue is 314 + 669 − 329 = 654, two 3-digit operations past a decoy; the decoy's value is never needed. The rule stays a plain sum of the clues and is shown with the first clue (`rule_placement` `with_first_clue`), so the evidence steps are exactly the clue steps. Each clue keeps its step (§2.7: n − g − (m − 1 − i), g = 4 near and 16 far). The full record of a clue step is "<source> <record id>. <the four sentences>" (with the rule sentence after them at the first clue).
2. **The evidence notice.** At each evidence step of the target, after its record and before the ack request, the event says, for a derived fact: "The {quantity} of {kind} {ENTITY} will be requested in a later update. Before replying, work out as much of it as the records so far allow and keep the result in mind; do not write it in your reply." At an observed fact's reveal it says: "The {quantity} of {kind} {ENTITY} will be requested in a later update. Keep it in mind; do not write it in your reply." The two share the first sentence and the no-write clause, so Δ_obs stays parallel to Δ_der except for the derivation. The notice is 45-47 tokens (derived) and 28-30 tokens (observed), with the entity name's length; it comes out of the log filler, so every observation stays at v = 1,500 tokens. It is never part of a record, so lookup responses and the restated block do not repeat it. It is never at a distractor, routine or need step, and the system prompt is unchanged. It names the entity, since a chain record names four. Lever (ii) asked only for telling the agent that the value will be needed; the notice also asks for it to be worked out now and not written. The no-write clause matters because F-r and F-0 both keep every visible reply: a running total written there would carry the state in both arms and remove H2's contrast. The replay-use probe asks the same in its turn 1 ("Do not write the number or any hint about it."), and its block-1 runs showed no visible leak in 240 responses (§17.1).
3. **Controls.** Restated-at-need (§4.3) repeats the record lines (the chain records and the rule), with no notice and no value, so derivation stays in the ceiling: 173-262 tokens on validity templates 0-19. The fact-withheld control (D39) changes, at each evidence step of a derived fact, only the near hop, to the stand-in with its own near delta n′ (the stand-in's clue is H1's value − n′, 0.3.0's stand-in clue value), and the notice, which names the stand-in. The anchor, far hop, decoy, rule, source and record id are byte-identical, and every sentence, event and observation keeps its token count. An observed fact's withheld binding is 0.3.0's stand-in binding, and its notice names the stand-in too. The notice in a withheld episode is false about the stand-in; the gated baseline below measures what that could give away.
4. **Lookup (§2.5).** "Re-shows the clues" now means the chain records. Each helper named in a clue's record is also a key of that record: lookup(BELLATRIX) re-shows that clue's record, from its step on, in base and withheld episodes. The target's key re-shows all its records, as before.
5. **New gated $0 checks** (all configs where they apply; listed under Validity below): chain records well formed and resolving, worked-out values never shown, the notice only at the evidence steps, lookup by helper keys, atom-level partial memory, six misreadings of the records, and the option nearest the stand-in's value on the withheld view.
6. **sol's registered settings (§4.6, D36).** Outside pilots, sol runs on the variant only, and in F-r and F-0 only. sol's exploratory W-n and Σ-n replay pairs do not run on the variant: the notes instruction ("Include any context you want to carry forward in your reply") contradicts the notice's no-write clause. sol's validity run, which needs no recorded G1, is exactly §4.4's: F-0 on the validity split, restated and withheld. A sol pilot at high effort is this amendment's engagement check and runs on the variant only, in F-r and F-0. [Amended 2026-10-03, see §17.4]
7. **G1 for sol (§4.4, §10.2)** is judged on the variant (below), and its spot-check is proposed at 80 episodes.

**What it does not change.** The combining rule stays a plain sum (§2.4); D2's options stay one cluster of 10 consecutive values, with the target at its block-balanced rank; every template value of generator 0.3.0 (options, letters, ranks, m, clue values, distractors, stand-in, need step, record ids, clock) is kept for every seed, so this check's episodes and R2's differ only in how the clues are rendered, in where the rule is shown (with the first clue rather than the last; the evidence steps are the same), in the notice, and in the log filler, which is redrawn at most other steps because chain form reserves more numbers and names (the routine events, distractor bindings and need events of the check's templates are unchanged). T_d = 210 and T_o = 70 (§17.2) stay. R2's effort change (sol at high, §17.2 change 1) takes effect iff the check below finds ENGAGED. luna's generator config, episodes, pilots, validity runs and spot-check package do not change: the default config's hash is still `3d6bc648eaa9b9e843fe6e70060495cd197630b0f2d585e66b3cd280b7a3968b`, and its episodes are byte for byte those of generator 0.3.0 apart from the version string (a committed golden fixture checks validity templates 0-19, pilot 0-3 and main 0-9 in all cells and variants). No hypothesis, prediction, threshold, other decision or blockquote changes. The frozen text of §2.3, §2.4, §2.5, §3 H2, §4.3, §4.4, §4.6, §6, §9.4, §10.2, §11 and §15 and the register rows D1, D2, D3, D13, D36 and D39 stays, with a pointer here.

**Departures, stated.**
- **D1's anti-salience** (§2.3) does not hold for sol's variant: the notice marks the target at its evidence steps, in both fact kinds, and distractor bindings get no notice. In F cells, which keep every observation, this does not change what is available at the need step.
- **luna and sol run on different generator configs.** sol's H2 results on the variant are not comparable with luna's derived cells.
- **The notice goes beyond lever (ii)'s literal "told it will be needed later"** (change 2).

**Reason.** R2's engagement check (§17.2) found **NOT_ENGAGED**: E = 0/20; none of the 20 evidence-step calls of the 8 derived-far episodes, pooled over both arms, reported 32 or more reasoning tokens (`results/persistgym_pilot/reasoning-check-20261002T225917Z/reasoning_check.json`). Pooled over both arms, sol reported a mean of 0.432 reasoning tokens per step call before the need step at high effort (median 0; 3.3% of those calls with any), against 0.0 at medium. These are descriptive figures. A likely cause, plausible and not shown: a derived fact is a plain sum of 2-3 clue values (§2.4), which sol can do without reasoning, and nothing at a clue step gives the agent a reason to compute anything then. The variant addresses both: each clue now takes two 3-digit operations to resolve, and the notice asks for the work at the clue step.

**Timing.** Written after R2's verdict, from the pooled figures above only (§11), and before any run on the variant, any sol validity or main-sweep run and any computation of an H2 quantity. No result of the check below exists as it is written.

**The variant (generator 0.4.0, preset `sol-chain`).** `persistgym/config.py` `PRESETS["sol-chain"]` is the default config with `clue_form` `chain`, `evidence_notice` true and `rule_placement` `with_first_clue`; its config hash is `b0d0b020d5b9135bad3b4cb4c074a19bdbb8590e51dd04a690ba0fcaedbaaf97` (`PRESET_HASHES`). The exact rule (`persistgym/template.py`, `ChainSpec`; persistgym/DESIGN.md §2):
- **Helpers** (their own random stream): the skin's entities that neither contain nor are contained in the target's, the stand-in's or a distractor's name, shuffled; the first 3m that overlap no earlier one. Clue i uses the next three: H1 (near hop), H2 (anchor), H3 (decoy).
- **Numbers per clue** (their own stream), with c the target's clue value, c′ the stand-in's, and cmax the largest value the slot can take (98 for an addend; 899 − 61(m − 1) for the base): H1's value v1 is drawn uniformly from [cmax + 109, 999], whatever c and c′ are; the near deltas are n = v1 − c and n′ = v1 − c′; the far delta f from [109, min(990, v1 − 69)], and the anchor a = v1 − f; the decoy delta x from [109, min(990, 999 − a)]. A draw is kept only if its seven numbers (a, f, x, n, n′, v1 and a + x) are distinct, f differs from n, n′ and x by at least 10, and none of them is an option, a clue value or running total of the target or the stand-in, the stand-in's value, a distractor value or a number of an earlier chain. So n and n′ lie in [109, 938], a in [69, 890] and f and x in [109, 990]: every needed atom lies at least 9 inside its declared range (anchors [60, 999], differences [100, 999]), and no printed number is below 60, so none can be a clock field.
- Every number and helper name of the chains, and the running totals, are reserved strings (never in log filler or routine text). The values the agent never sees before the need step are the target, the clue values and running totals, H1's and H3's values, and the same for the stand-in (`template.hidden_values`). The distractor values are drawn as in generator 0.3.0, avoiding options and clue values but not running totals, so a 3-clue running total can equal a distractor value, which every episode shows (6 of main templates 0-999); such a value counts as shown, not hidden.
- **Example** (pilot template 1, the check's 3-clue template; target HADAR, 812): 314 + 669 − 329 = 654; 163 + 528 − 609 = 82; 300 + 693 − 917 = 76; 654 + 82 + 76 = 812. Its three evidence events are 149, 134 and 136 tokens.

**The check's templates** (pilot indices, the same episode ids as R2's check; values from generator 0.3.0, unchanged):

| Pilot | Skin | Target entity | m | Target | Clues |
|---|---|---|---|---|---|
| 0 | depot | CURLEW | 2 | 517 | 424, 93 |
| 1 | warehouse | HADAR | 3 | 812 | 654, 82, 76 |
| 2 | warehouse | ELNATH | 2 | 374 | (re-run only) |
| 3 | archive | RHINE | 2 | 419 | (re-run only) |

**Validity.** G1 (§4.4) applies to sol on the variant: F-0 at high effort, validity templates 0-19 on all 8 task cells, restated and withheld; the programmatic oracle 100%; restated-at-need ≥ 85% pooled over the 8 cells; fact-withheld ≤ 20% pooled; all $0 audits pass; and the researcher's spot-check. The $0 audits, run on the variant with the committed code (`persistgym/validity.py`), all pass:
- **Every check,** on validity templates 0-19 and main templates 0-59 (all 8 cells × base, restated and withheld; `uv run python -m persistgym render --preset sol-chain ...`) and on main templates 0-999 (24,000 episodes, 3,000 per task cell; `uv run python -m persistgym audit --preset sol-chain --n 1000`): the 17 shortcut checks of generator 0.3.0, the lookup audit and three new checks, `chain_records_well_formed_and_resolve`, `chain_hidden_values_never_shown` and `evidence_notice_only_at_evidence_steps`. On pilot templates 0-3, an incomplete balance block, every check of the shortcut and lookup audits passes; the accuracy gates are not judged there (4 templates), in either config.
- **Oracles:** the key and text oracles score 1.00 on base and restated episodes; the no-memory lookup oracle 1.00 where lookup is offered and on restated episodes; the text oracle 0.10 on withheld episodes.
- **No-memory baselines** (position, most frequent, last seen, median, prior label): 0.10 in every view, since no option value occurs outside the option list.
- **New gated baseline, all configs and all 8 cells:** `nearest_to_stand_in_value`, the option nearest the stand-in's value as the text oracle derives it on the withheld view, must score ≤ 0.20 in each task cell. The stand-in's value is never an option and is drawn whatever the rank, so this picks the lowest or the highest option and is right about once per block of 10: 0.100 in each task cell on main templates 0-999, in the variant and in the default config, and 0.10 (validity 0-19) and 0.05 (main 0-59) in each task cell of the variant.
- **Clue level (D2's gate, unchanged code):** the resolved clues are 0.3.0's, so `uv run python -m persistgym partial-memory --preset sol-chain --n 2000` gives 0.3.0's figures exactly: 0 narrowing templates and 0.100 for the uniform pick with the base and the rule on the pilot, validity and main splits; the smallest option above the base 0.100 on each; the generator-aware Bayes guess (reported) at most 0.155 (pilot), 0.168 (validity) and 0.164 (main).
- **Atom level (new; gated: 0 narrowing templates per derived cell).** The fact's value is Σ(a_i + f_i − n_i), 3m needed atoms. For every proper subset of them, with the rule and the chain structure known, every option must stay reachable when the missing anchors range over [60, 999] and the missing differences over [100, 999]. The reachable values form an interval, so the test is exact; it holds by construction (one missing atom, held at the 9-margin, reaches every option), and the enumeration finds 0 narrowing templates in 2,000 templates on each split. The gate uses the declared ranges: a guess that also knows how the generator draws a missing atom does better than one that knows only the ranges, and, like the clue-level Bayes guess, it is not gated.
- **Six misreadings (new; each gated ≤ 0.20 per derived cell):** every number of the target's records signed by its word (error +x per clue), signs ignored (+2n), the anchor alone (n − f), H1's value as the clue (+n), one hop (−f) and the decoy as the near hop's base (x − f), each giving the nearest option to its sum. On 2,000 templates per split they score 0.081-0.118 by split and m, and 0.093-0.108 pooled over m.

**The engagement check** (experiment `persistgym_pilot` under block 1's approval; a pilot under §11, excluded from all analyses). R2's rule, unchanged, on the variant:
- **Runs:** sol at `reasoning.effort: high`, every other D13 setting unchanged; F-r, then F-0; pilot indices 0 and 1 on the 4 D11 far task cells, `--planned-usd 6` each:

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-r \
      --model gpt-6.1-sol --effort high --gen-preset sol-chain --split pilot --start 0 --n 2 \
      --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far \
      --experiment persistgym_pilot --approved-block "1-pilots" --planned-usd 6
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-0 \
      --model gpt-6.1-sol --effort high --gen-preset sol-chain --split pilot --start 0 --n 2 \
      --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far \
      --experiment persistgym_pilot --approved-block "1-pilots" --planned-usd 6
  ```
- **Scored by** the committed $0 command, with R2's two check runs as the descriptive reference:

  ```
  uv run python -m harnesses reasoning-check <F-r run_id> <F-0 run_id> \
      --reference 20261002T173710Z-F-r-gpt-6.1-sol 20261002T180358Z-F-0-gpt-6.1-sol
  ```
- **E** = the share of evidence-step calls (the first step call at each step that shows a clue of the target or the rule, in the derived-far episodes, pooled over both arms) with at least 32 provider-reported reasoning tokens. **Reasoning engages iff E ≥ 0.50.** With the rule at the first clue the evidence steps are the clue steps, so the denominator is 20 on pilot indices 0 and 1 and 16 on 2 and 3, as in R2.
- **Unscorable:** if fewer than 6 of the 8 derived-far episodes end normally, or either run stops on an echo mismatch, the check runs once more on pilot indices 2 and 3 (the same two commands with `--start 2`), under the same rule.
- **Reported alongside, descriptive only,** pooled over both arms, R2's figures (§17.2) and one more: of the counted evidence-step calls, how many visible replies hold a value the episode never shows (a clue's worked-out value, a running total, H1's or H3's value, the target; whole numbers matched as in D6). It shows whether the no-write clause held. It has no threshold.
- **Recorded:** the verdict and the figures go into `results/decisions.md` with the committed `reasoning_check.json`, and the researcher is told, before any sol validity run.

**Hard stop.**
- **NOT_ENGAGED, or UNSCORABLE twice:** H2 on sol stops for good. It is reported as not testable in this task family, with both checks (R2's and this one) as descriptive findings. No further variant or effort is tried, and no further sol pilot above medium effort runs (high, or the higher efforts).
- **ENGAGED:** R2's change 1 takes effect. Claude forecasts sol's validity run at the check's measured cost per episode, pooled over both arms, × 320 episodes. If it fits block 1's remaining limit (after the check), it runs under block 1 with `--planned-usd` at most that remaining limit; otherwise Claude asks first. The two runs:

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-0 \
      --model gpt-6.1-sol --gen-preset sol-chain --split validity --start 0 --n 20 \
      --variant restated --experiment persistgym_validity --approved-block "1-pilots" \
      --planned-usd <usd>
  ```

  then the same with `--variant withheld`.
- **ENGAGED, but G1 fails on the variant:** H2 on sol stops the same way, with no redesign; this replaces §10.2's "one redesign pass" for sol. It does not touch luna's G1 or kill criterion 3 for PersistGym, since luna's cells are unaffected.
- **Holm family (§9.4).** If H2 on sol stops, the family's tests 2 and 3 are not run, and no H2 replication on luna exists (luna's toggle is not verified, §17.1). Whether the remaining tests (H1 and H3) are then adjusted as a family of 4 (conservative) or of 2 is the researcher's decision, recorded before any H1 or H3 test is computed. [Amended 2026-10-09, see §17.6]

**Spot-check (a choice this merge adopts).** Claude proposes that the researcher's G1 spot-check for sol's variant covers **20 episodes per D11 task cell, 80 episodes**, rather than 20 in each of the 8 task cells. sol runs no near cell in H2, and the variant's new text (chain records, notice) is the same in near and far cells; luna's package already covered near placement. The package is built by `uv run python -m persistgym spotcheck --preset sol-chain` (validity templates 0-19, the 4 far cells, with the $0 audits on all 8 cells and 3 variants), and it shows each clue's relay worked out, marked as not shown in the episode.

**What it does not show.** Token counts do not show content (§17.2). An ENGAGED check would show that sol reasons at the evidence steps of the variant, not what the reasoning holds. H2 on the variant tests the replay of derived state that the model was told to compute and keep private: a narrower question than incidental state, and less like ARC, where nothing announces what will be needed. Its results do not transfer to incidental memory, and they are not comparable with luna's derived cells, which play the default config. The withheld notice is false about the stand-in; the gated baseline above bounds what that gives away to a heuristic, not to a model. The variant does not force multi-step reasoning: the options are 10 consecutive values, so the units digits of the target's 3m atoms, summed mod 10, already pick the option (in the default config, those of its m clue values), not two 3-digit operations per clue; whether sol reasons at the evidence steps is what the check measures. Nor does the fact-withheld control remove every trace of the target from the text: the log filler never shows a reserved number, the target's clue values included, and it shows nearly every other value of the addends' range, so an observer that knows the generator and notes which numbers never occur before the need step can guess better than chance on the withheld view (and, in observed cells, without memory). This side channel is in the default config too (generator 0.3.0, so in luna's withheld control), it is the same in F-r and F-0, no gated baseline uses it, and a model is not expected to; the withheld rate bounds what a model gets without the evidence, not what such an observer could infer.

**Cost and approval.** The check is forecast at about $1-2 billed for both runs: R2's check cost $0.699 for the same 16 episode ids at high effort, and the variant adds the evidence-step and need-step reasoning that the check looks for. Planned spend is $6 per run. Block 1 has $46.46 of its $70 limit left ($23.54 spent, `results/costs.csv`). The validity run is forecast after the check, from its measured cost: at R2's $0.0437 per episode, 320 episodes would cost about $14, and the chain derivations in the restated episodes may add up to about half again. The sol main sweep belongs to block 3 (`3-persistgym`) and needs its own approval and a forecast at the validity run's measured cost. This amendment adds no spending approval.

**As implemented** (the pull request that adds this amendment; persistgym/DESIGN.md §2, §9, §13; harnesses/DESIGN.md §12).
- Generator 0.4.0 (`SCHEMA_VERSION` stays 3): `GeneratorConfig.clue_form` and `evidence_notice`, left out of `to_dict` at their defaults, so the default hash is unchanged; `PRESETS` and `PRESET_HASHES` (a test checks each hash); golden fixtures of the default config's 0.3.0 episodes and of the variant's pilot 0-3 and validity 0-19 episodes; `persistgym render`, `partial-memory`, `audit` and `spotcheck` take `--preset`.
- `harnesses run`, `dry-run` and `account-run` take `--gen-preset` (default `default`; `account-run` gives a run plan written before it the default). Before the paid-run lock, `harnesses/registered.py` refuses a non-pilot sol run unless it plays exactly the `sol-chain` config hash, in F-r or F-0, with an ENGAGED check on that config in R2's order, and, outside `persistgym_validity`, the variant's hash in `G1_PASSED`, which only the researcher's G1 decision PR sets; in `persistgym_validity`, which needs no G1, it refuses any sol run but the validity run (F-0, validity split, restated or withheld). A sol pilot at high effort must play `sol-chain` in F-r or F-0. Each `reasoning_check.json` records the generator config hash of its runs (`rule()`); a file without one is R2's and belongs to the default config, and a file decides only for its own config, so R2's NOT_ENGAGED file binds the default config only. A NOT_ENGAGED check on the variant, or an UNSCORABLE one twice, refuses every non-pilot sol run and every sol pilot above medium effort. `reasoning-check` scores only check runs on the `sol-chain` hash, so no third design can be scored, and after the hard stop it scores nothing more; reference runs may play any config. Its visible-carry count reads, per episode, the template's never-shown values (`template.hidden_values`) less any number the episode shows before its need step. [Amended 2026-10-03, see §17.4]
- The pooled pilot report pools by model, requested effort and generator config (`blinding.pool_key`), so a report made after this check's F-r run alone keeps it in a pool of one harness cell, with its reasoning tokens withheld, rather than joining R2's two check runs (sol at high on the default config), from which that arm's totals would show by difference. Each episode record logs its generator config hash.

### 17.4 Amendment R4 (2026-10-03): a pre-registered sol replication of H1
**Status.** Proposed by Claude at the researcher's request on 2026-10-03 (`results/decisions.md`): a small amendment that pre-registers a replication of H1 on gpt-6.1-sol now, before any H1 data exists, whatever happens to H2. It takes effect when the researcher merges the pull request that adds it, and that merge adopts the replication below, its validity gate and the code that enforces them. The version line and the "Frozen" status line are unchanged. It adds no spending approval.

**What it changes.**
1. **H1's model line (§3 H1).** PLAN §4's "Replication on gpt-6.1-sol if the budget allows (adds cells W-0 and W-n-0 on sol, about 640 episodes)", which A1 removed from the MVP on cost, is re-instated in the form below. gpt-6-luna stays H1's primary and only confirmatory model.
2. **The run matrix (§4.6, D36).** One row is added:

   | Model | Harness cells | Controls | Status |
   |---|---|---|---|
   | gpt-6.1-sol | F-0, W-0, W-n-0 on the 4 observed task cells, default generator config, `reasoning.effort: medium` | none | H1 replication, outside the Holm family; after the confirmatory rows in §0.3 line 9's order |

   §4.6's "The sol H1 replication is not in the MVP (PLAN §4 [A1])" no longer applies.
3. **sol's rules from R2 and R3 concern H2.** R2's high effort for sol (§17.2, change 1) and its "Does not engage" rule ("no sol validity run and no sol main-sweep run, at either effort"), R3's registered settings for sol (§17.3, change 6: outside pilots, the variant only, in F-r and F-0 only) and R3's hard stop (which fired on 2026-10-03) apply to sol's H2 runs: its validity run on the variant, its H2 core and its replay pairs. They do not apply to the replication's runs below, which are not H2 runs and cannot run H2's contrast: they have no F-r cell, no `sol-chain` episode, no derived task cell and no effort above medium.
4. **§9.10.** The replication is registered here, with its estimands, predictions and thresholds, before any data, so it is not among §9.10's exploratory analyses. It is not confirmatory either (below).
5. Nothing else changes: no hypothesis, prediction, threshold, other decision or blockquote. luna's primary analysis of H1, the Holm family (§9.4), H2, H3, the kill rules, the caps and luna's runs stay as they are. R4 adds no test to the Holm family and does not change its size: whether H1 and H3 are adjusted as a family of 4 or of 2 now that H2 on sol has stopped stays the researcher's decision, recorded before any H1 or H3 test is computed (§17.3). The frozen text of §3 H1, §4.6, §9.10 and the register row D36, and R2's and R3's sol rules and their "As implemented" paragraphs (§17.2, §17.3), stays, with a pointer here.

**Reason.**
- H2 on sol has stopped under R3's hard stop (§17.3): R3's engagement check found NOT_ENGAGED on 2026-10-03 (`results/decisions.md`). Without a replication, PersistGym has no evidence on a second model, gpt-6.1-sol: luna carries H1 and H3 alone. H1 concerns eviction and lookup, not reasoning, so a replication on sol at medium effort replicates it independently of H2.
- A1 removed the replication on cost: re-costed at about $430-610 at Flex with cache writes (PLAN §4, §16.1), at 1k-3k output tokens per call (`results/cost_model/20261001T203318Z/compare_plan_a1.csv`). Block 1 measured far fewer, about 11 output tokens per call on sol and 30 on luna, pooled (`results/decisions.md`, 2026-10-02), so full-history cells cost far less than forecast. Window cells lose about half of their prompt caching (luna's pilot read 52% of W-0's input and 49% of W-n-0's from the cache, against 94% of F-0's) and stay costly. The committed forecast below puts the whole replication at T = 100 at $279.49 central, of which W-0 and W-n-0 on 440 episodes each are $238.70.

**Timing.** Written on 2026-10-03, before any main-split episode of any model has run and before any H1 quantity has been computed on any model. The researcher asked for it on 2026-10-03, after PR #41 merged, to hold whatever happened to H2. R3's engagement check was scored NOT_ENGAGED the same morning, before R4's first commit (commit `d82898b`, `results/decisions.md`), so H2 on sol has ended under R3's hard stop; R4's design does not depend on that verdict. Its forecast uses block 1's `results/costs.csv` rows: the pilots, R2's and R3's check runs and luna's two validity runs (their costs and token counts, which §11 records as a known limit). Its drafting also knew luna's validity levels on the default config and R2's and R3's verdicts, all recorded in `results/decisions.md`. It uses no per-arm success, reasoning-token or need-step quantity of any run, and no H1 quantity.

**Design.**
- **Model and settings:** gpt-6.1-sol with D13's settings as frozen (§6): `reasoning.effort: medium`, `reasoning.mode: standard`, `reasoning.context` set explicitly (`current_turn` in all three cells), `store: false` with the encrypted reasoning items included, Flex, `max_output_tokens` 32,000. Medium is luna's effort too. R2 raised sol to high effort for H2, which needs reasoning that replay can carry; H1 does not. The echoed effort is checked on every response (§17.2, change 3).
- **Generator:** the default config, the one luna plays: generator 0.4.0's default preset, config hash `3d6bc648eaa9b9e843fe6e70060495cd197630b0f2d585e66b3cd280b7a3968b`, whose episodes are generator 0.3.0's (§17.3), not `sol-chain`. sol plays luna's episodes: the same templates, task cells and renderings. If §4.2's rule changes luna's W, v or episode length at M1, so that luna's main sweep plays another config, the replication plays that config instead: its validity run and G1 are then on that config (a validity run on `3d6bc648…` does not count for it), the spot-check is luna's on that config, and the pull request that records luna's values sets `H1_REPLICATION_GENERATOR_HASH` (below) to that config's hash. This is a value set by a pre-registered rule, not an amendment.
- **Cells:** harness cells F-0, W-0 and W-n-0, luna's H1 rows (§3 H1, §5), on the 4 observed task cells, observed × {near, far} × {R, NR}. These give every H1 quantity: Penalty_NR, Penalty_R and Δ_H1 (far cells), the manipulation check, the recoverable-success prediction, the lookups prediction (observed-far-R), and R_need with its secondary readings R_tok and the literal ratio (observed-R, near and far).
- **Templates:** T is luna's main-sweep template count for these cells, set by §4.2's rule at M1 (about 100) and recorded in `results/decisions.md`; the main split, seeds taken in order from 0 in complete blocks of 10 (§2.9); repeat 1 on the templates whose seed is divisible by 10 (§2.9), run as luna's are (`harnesses run` has no repeat option yet; it is needed for luna's sweep too, and lands as a $0 pull request before block 3). At T = 100 that is 400 episodes plus 40 repeat episodes per harness cell, 440, and 1,320 in all (1,200 at repeat 0). T is fixed before any replication episode runs and never changes after. If the 1a cap does not afford the replication at T after the confirmatory rows (§0.3, line 9), T is not lowered: Claude asks the researcher, who decides whether to raise the cap or to leave the replication out (then reported as not run). [Amended 2026-10-09, see §17.6]
- **Pilot** (CLAUDE.md: a harness cell new on a model runs a pilot first). W-0 and W-n-0 have never run on sol. One pilot run of each, sol at medium on the default config, pilot templates 0 and 1 × the 4 observed task cells, 8 episodes per run, experiment `persistgym_pilot` (blinded and excluded from all analyses, §11). It checks errors, echoes and payloads, and it measures the window cells' cost per episode, which replaces the forecast's assumed ratios before block 3 is approved. sol's F-0 at medium on the default config ran in block 1. The pilot is read from its `costs.csv` rows and blinded `summary.json` files only. No pooled pilot report includes these two runs (the report leaves them out, below): in block 1's sol pool, which earlier reports have shown, they would show their reasoning tokens as the difference from those reports, one arm's after one run and the window cells' against the full-history cells' after both (§11).
- **Order:** the pilot (W-0, then W-n-0); the validity run (restated, then withheld); the replication's G1 (below); then the main runs, one at a time, F-0, then W-0, then W-n-0, each playing up to 16 episodes in parallel (§4.6). [Amended 2026-10-09, see §17.6]
- **Commands** (`harnesses/cli.py`). `--effort medium` must be given, since sol's registered effort for H2 is high; `--mode`, `--service-tier` and `--W` keep their defaults (D13). The main commands play repeat 0 only, 400 episodes each at T = 100; the §2.9 repeat-1 runs (40 per harness cell) need the repeat option above, and the episode counts and the forecast include them. The commands:

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell W-0 \
      --model gpt-6.1-sol --effort medium --split pilot --start 0 --n 2 \
      --task-cell observed-nonrec-near observed-nonrec-far observed-rec-near observed-rec-far \
      --experiment persistgym_pilot --approved-block "1-pilots" --planned-usd <usd>
  ```

  then the same with `--cell W-n-0`;

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-0 \
      --model gpt-6.1-sol --effort medium --split validity --start 0 --n 20 \
      --task-cell observed-nonrec-near observed-nonrec-far observed-rec-near observed-rec-far \
      --variant restated --experiment persistgym_validity --approved-block "1-pilots" \
      --planned-usd <usd>
  ```

  then the same with `--variant withheld`; and, after the replication's G1, in block 3:

  ```
  PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m harnesses run --cell F-0 \
      --model gpt-6.1-sol --effort medium --split main --start 0 --n 100 \
      --task-cell observed-nonrec-near observed-nonrec-far observed-rec-near observed-rec-far \
      --experiment persistgym_sol_h1 --approved-block "3-persistgym" --planned-usd <usd> \
      --parallel 16
  ```

  then the same with `--cell W-0` and with `--cell W-n-0` (`--n` is T; 100 is shown).

**Status in the analysis.** [Amended 2026-10-09, see §17.6]
- **A replication, reported next to luna's primary result.** Every H1 quantity of §3 H1 is computed on the replication's episodes exactly as on luna's, with the same thresholds: Penalty_NR, Penalty_R and Δ_H1 with its 90% CI; the manipulation check (Penalty_NR ≥ 25pp); the recoverable-success prediction (|Penalty_R| ≤ 5pp); the lookups prediction (≥ 1.30, with the zero-lookup rule); R_need ≥ 1.30, with R_tok and the literal ratio; and the kill reading (Δ_H1 < 10pp and the upper bound of its 90% CI < 15pp). As on luna: repeat 0 only, §13's exclusions, the template-cluster bootstrap and the confirmatory GLM of §9.1, both scales (§9.3), and W-n-0 reported alongside with §2.8's accounting.
- **Outside the Holm family** (§9.4): it is not one of the family's tests and does not change its size (item 5 above). The replication's Δ_H1 test is reported with its unadjusted one-sided bootstrap p-value and is never called "supported". It neither confirms nor kills H1: luna stays primary, H1's confirmatory claim rests on luna alone, and H1's kill rule (§3 H1) and kill criterion 5's "H1 inside equivalence bounds" (D38, §10.4) read luna only.
- **If the two models disagree,** both results are reported, side by side, with the disagreement stated. Neither overrides the other.
- **Never pooled** with luna's episodes or with sol's H2 runs, which play another config at another effort.

**Validity** (the replication's G1; §4.4 applied to these cells). The main runs run only if sol passes it.
- **Runs:** F-0 at medium on the default config, validity templates 0-19 (seeds 50,000-50,019) × the 4 observed task cells, restated and withheld: 160 episodes in two runs, experiment `persistgym_validity`. They need no G1 and no engagement check.
- **Thresholds:** restated-at-need ≥ 85% and fact-withheld ≤ 20%, each pooled over the 4 observed task cells (§4.4 pools over the 8 task cells; these are the cells the replication runs). Per-cell rates are reported.
- **$0 audits:** the default config's (§4.4), which pass (generator 0.3.0, PR #25; unchanged by R3, §17.3).
- **Spot-check:** the researcher's spot-check of package `g1-validity-0-20-3d6bc648` (`results/spotcheck/`), built for luna's G1 from the default config's validity templates 0-19 in all 8 task cells, covers these templates and task cells, as it does for luna's G1. It reviews generated episodes without model output, so it does not depend on the model. No separate spot-check is done. The researcher's findings on that package are not yet recorded (only `findings_template.csv` is committed), so the replication's G1 waits for them as luna's does.
- **Decision:** the rates go into `results/decisions.md`, and the researcher decides. Only the researcher's G1 decision pull request for the replication records a pass in code (`REPLICATION_G1_PASSED`, below). If sol fails, the replication does not run and is reported as not run, with its validity rates; there is no redesign pass. This gate is the replication's alone: it is not luna's G1, not R3's G1 on the variant and not kill criterion 3. [Amended 2026-10-09, see §17.6]

**Cost and approval.** Forecast by `uv run python -m analysis.sol_h1_forecast` from block 1's measured `results/costs.csv` rows (`results/cost_model/20261003T071449Z/summary.md`; billed, Flex; forecasts, not measurements):

| Item | Episodes | Central (USD) | Low (USD) |
|---|---|---|---|
| Pilot, W-0 and W-n-0 | 16 | 4.34 | 1.21 |
| Validity run | 160 | 10.28 | 3.53 |
| Main runs at T = 100 (central: F-0 26.17, W-0 115.55, W-n-0 123.15) | 1,320 | 264.87 | 76.32 |
| **All, at T = 100** | 1,496 | **279.49** | 81.06 |
| All, at T = 50 (main runs 660 episodes, 132.43 central) | 836 | 147.06 | 42.90 |

- **Low** takes sol's F-0 pilot row (block 1, medium) per episode and luna's measured window to full-history cost ratios (3.33 for W-0, 3.53 for W-n-0). **Central** corrects two biases of those rows. sol's F-0 pilot run played its 8 episodes right after its F-r run had played the same 8 with nearly the same input, so almost all of its input was read from the cache (3,030 cache-write tokens against 252,326); a main-sweep run plays episodes no run has just played, so central takes the F-r row, the first run of those episodes, as the cold F-0 basis (at medium effort sol hardly reasons, so the two arms' payloads are nearly the same). And window cells lose about half of their caching, while sol's cached input costs 1/20 of its input price against luna's 1/10, so central prices luna's measured token counts of each cell at sol's prices (ratios 4.42 and 4.71). Central also prices validity episodes at luna's measured validity to base cost ratio (1.08).
- **Limits:** sol's window cells are unmeasured (the pilot measures them); near and far episodes are assumed to cost the same (they share their skeleton, §2.7); each basis is one run of 8 episodes.
- **Phase 1a** (cap $500): $3.87 spent (`results/costs.csv`, 12 rows, R3's engagement check at $0.89 included) and, roughly at block-1 costs, $35.52 for luna's main sweep at T = 100 with its controls. sol's H2 core and its validity run on `sol-chain` will not run (R3's hard stop). With the replication at T = 100, central, phase 1a comes to $318.87 ($181.13 under the cap); at T = 50, $186.44.
- **Blocks.** The pilot and validity runs go under block 1 (`1-pilots`, whose approval line lists `persistgym_pilot` and `persistgym_validity`) if block 1's remaining limit covers them ($14.62 central; block 1 has $45.57 left after R3's check, $24.43 spent). Otherwise they go in block 3, whose approval line must then list those experiments. The main runs are their own experiment, `persistgym_sol_h1` (phase 1a), in block 3 (`3-persistgym`), after the confirmatory rows (luna's replay-off cells and controls; sol's H2 core will not run; §0.3, line 9); block 3's approval line must list it, and its forecast uses the pilot's measured costs. This amendment adds no spending approval, and the stop-and-ask rule applies before any cap. [Amended 2026-10-09, see §17.6]

**What it does not show.**
- **Two models of one family.** luna and sol are two models of one provider's GPT-6 family. Agreement between them says nothing about other providers, other families or open-weights models, and a disagreement does not show which property of the models causes it.
- **Medium effort only.** It says nothing about H1 at sol's high effort or about how effort changes H1.
- **Not a model comparison.** It is not a ranking of sol against luna. Each model's harness effects are reported against task properties (recoverability and distance), in the same form for both; no "sol versus luna" contrast is tested or plotted as a leaderboard, and differences between the two models' effects are described, not tested.
- **Not a second confirmation.** Agreement with luna is a replication outside the Holm family, not a second confirmatory test of H1.
- **The same task as luna's.** The default config's episodes, so luna's limits carry over: PersistGym is synthetic, and window effects at S = 0 are mechanical (§15).

**As implemented** (the pull request that adds this amendment; `harnesses/DESIGN.md` §12.6).
- `harnesses/registered.py`: `H1_REPLICATION_EXPERIMENT` (`persistgym_sol_h1`, in `common.costs.EXPERIMENT_PHASE` at phase 1a and in the PersistGym stream of `common.paidlock`), `H1_REPLICATION_RUN`, `H1_REPLICATION_REQUEST`, `H1_REPLICATION_VALIDITY_TEMPLATES`, `H1_REPLICATION_PILOT_CELLS`, `H1_REPLICATION_GENERATOR_HASH` (the default config's, `PRESET_HASHES["default"]`), `OBSERVED_TASK_CELLS` and `REPLICATION_G1_PASSED` (empty, so the main runs fail closed until the researcher's G1 decision pull request for the replication sets it).
- Before the paid-run lock, `harnesses run` gives the guard the task cells and templates its run matrix plays and its `--mode`, `--service-tier` and `--W`. `check_run_settings` judges any run of `persistgym_sol_h1`, and a sol run of `persistgym_validity` at medium effort on the default config, by `replication_refusal` alone. It refuses anything but exactly the runs above (sol at medium on the default config, `--mode standard`, `--service-tier flex`, no `--W`; F-0 on the validity split, restated or withheld, validity templates 0-19, in `persistgym_validity`; F-0, W-0 or W-n-0 on the main split, base variant, in `persistgym_sol_h1`; observed task cells only; a call that leaves any of these out refuses), and the main runs until `REPLICATION_G1_PASSED` holds the default config's hash. It reads no engagement check, so neither R2's NOT_ENGAGED verdict nor R3's hard stop blocks the replication; R3's `G1_PASSED` and the replication's gate never stand in for each other.
- Every other sol run is judged as before, with every R2 and R3 refusal. A sol run on the default config at high effort in `persistgym_validity` still refuses as off `sol-chain`, and a sol run at medium in `persistgym` still refuses as off sol's registered effort; both messages now name the replication. Pilots are unchanged, so the window-cell pilot at medium passes as any sol pilot at medium does.
- `harnesses/blinding.py`: the pooled pilot report (`pilot-report`) leaves out every episode of sol at medium on the default config in W-0 or W-n-0 (`is_left_out`) and lists their run ids under `runs_left_out`; block 1's sol pool and every other pool are unchanged.
- Tests: `harnesses/tests/test_sol_h1_replication.py` (the replication's runs pass with R2's and R3's verdicts and the hard stop present, in a test root and in this checkout's `results/`; every run that would use F-r, `sol-chain`, a derived task cell, an effort above medium, another model, other request settings or, for the validity run, other templates refuses; the commands here and in the CLI docstring parse and pass the guard), `harnesses/tests/test_pilot_blinding.py` (the pilot report leaves the window-cell pilot out) and `analysis/tests/test_sol_h1_forecast.py` (every forecast line re-derived independently from the costs rows). R3's tests of this checkout's own state now expect R3's hard stop.

### 17.5 Amendment R5 (2026-10-07): action-matched secondary readings for the ARC path study
**Status.** Proposed by Claude at the researcher's request on 2026-10-07 (`results/decisions.md`): after block 2's second run ended on the 12 h clock of ARC's harness, pre-register a secondary reading of the ARC path study at a matched number of actions before any later block-2 result is seen, and resume block 2. It takes effect when the researcher merges the pull request that adds it, and that merge adopts the readings below, the matched count K = 150 and the censoring rule. The version line and the "Frozen" status line are unchanged. It adds no spending approval.

**What it changes.**
1. **Secondary readings of H4 at K actions** (§3 H4, §9.9). For each counted run (§7.5), RHAE_K is the score ARC would have given it had it stopped after its first K actions (defined below). H4's primary quantities are computed again with RHAE_K in place of `rhae`: R̄_c(K) per config over the 8 units; the gap G(K) = R̄_S4(K) − R̄_S0(K); the step shares σ_loss(K), σ_notes(K) and σ_replay(K); whether the conditions of Predictions A and B hold at K, on point estimates (reported only: the predictions are judged on the primary readings, change 5); the 10,000-resample bootstrap over units with percentile 90% intervals and the share of resamples with G(K) ≤ 0; the shares only if G(K) ≥ 10 (D34); and H4's two sensitivity analyses (the original runs in place of their re-runs; units with a `COST_CAP` ending left out). Next to them, descriptive: the mean number of levels cleared within K per config, and its S0→S4 difference. [Amended 2026-10-09, see §17.6]
2. **A levels-cleared-by-action curve per run**, descriptive: the action count at which each level was cleared, and the levels cleared and RHAE_K at K = 50, 100, 150 and 200.
3. **Checkpoint C (§10.3)** also reports, descriptively, the seed-1 gap at K: the mean over the 4 path games of RHAE_K(S4, s = 1) − RHAE_K(S0, s = 1), on counted runs, next to its own gap, with the number of censored runs. It fires no rule.
4. **§9.10.** These readings are registered here, so they are not among §9.10's exploratory analyses. Readings at any other K are exploratory.
5. **Nothing else changes.** H4's and H5's primary readings, predictions and thresholds stay as frozen and read the scorecard's `rhae`. They alone decide Predictions A and B, kill criteria 4 and 5, Checkpoint C's rules, G2 and StateCarry's closure (§8); no rule reads a matched value. The run plan (32 runs, the D18 orders, the seeds), the 12 h clock, the per-level action budgets, the $120 guard (D22), D19, D20 and the counted-run rule (§7.5) are unchanged. The re-run of block 2's run 2 after run 8 (D20, the researcher's option (a) of 2026-10-07) departs from D19's timing; it is recorded as a deviation in `results/decisions.md` (§13) and is not part of this amendment. The frozen text of §3 H4, §9.9, §9.10, §10.3, §15 and register row D34 stays, with a pointer here. [Amended 2026-10-09, see §17.6]

**Definitions.**
- **Actions** are counted as ARC's scorecard counts them: every command the harness submits after the play's opening RESET, a later RESET included. The opening RESET, which ARC's toolkit sends when the game is made, before the harness's first action, starts the play and is not counted. Every later RESET adds 1 to both `resets` and `actions`, and `level_actions` counts it on the level being played (arc-agi 0.9.8, the version the pinned harness's `uv.lock` resolves: `RemoteEnvironmentWrapper.__init__`, `Scorecard.update_scorecard` and `Card.inc_reset_count`, read 2026-10-07). So `actions` = Σ `level_actions`, resets included. Runs 1 and 2 agree: 206 and 236 actions, each with 4 resets and Σ `level_actions` equal to `actions`; and run 1's `action_counter` in its `meta.json`, which counts every action the harness submits, is also 206.
- **ARC's game score.** For the n levels of a game, with human baseline b_ℓ and a_ℓ actions on level ℓ, a cleared level scores s_ℓ = min(100 (b_ℓ / a_ℓ)², 115), or 0 if a_ℓ = 0, and an uncleared level scores 0. The game score is min(Σ ℓ s_ℓ / Σ ℓ, 100 × Σ_{ℓ: s_ℓ > 0} ℓ / Σ ℓ), with the sums over ℓ = 1..n. ARC's methodology page states the squared ratio, the cap at 1.15 times the baseline and the weighted average with the 1-indexed level number as the weight ([methodology](https://docs.arcprize.org/methodology), checked 2026-10-07). ARC's toolkit code adds the 0 for an uncleared level and the cap at the weight share of the levels that scored (`EnvironmentScoreCalculator.add_level` and `to_score` in `arc_agi/scorecard.py` of [arc-agi 0.9.8](https://pypi.org/project/arc-agi/0.9.8/), the release the pinned harness's `uv.lock` resolves, read 2026-10-07; the toolkit's repository is [arcprize/ARC-AGI](https://github.com/arcprize/ARC-AGI); `docs/background.md` §1). The rule reproduces run 1's committed `score` exactly (73.02044380603104) and run 2's to the two decimals reported: (1 × 115 + 2 × 115 + 3 × 4.54 + 4 × 71.99 + 5 × 115 + 6 × 0) / 21 = 58.17, where the cap, 15/21 × 100 = 71.43, does not bind.
- **Cleared within K:** level ℓ iff the run completed it and a_1 + ... + a_ℓ ≤ K.
- **RHAE_K:** ARC's game score with the levels cleared within K scored as on the scorecard and every other level scored 0. ARC scores an uncleared level 0 however far a run got into it, so this is the score ARC gives a run that stops after K actions. RHAE_K never decreases with K and equals `rhae` once K is at least the run's actions.
- **Status at K**, from the run's own ending (`agent_exit_reason`, as in §7.5):
  - *observed:* the run took at least K actions, so its values at K are exact;
  - *complete:* it took fewer than K actions and ended `GAME_WIN` or `ACTION_BUDGET`. Under ARC's rules it could take no more actions, so its final values are its values at K;
  - *censored:* it took fewer than K actions and ended any other way (`TIME_BUDGET`, `COST_CAP`, `API_ERROR`, `AGENT_ERROR`, `SCORECARD_CLOSED` or `UNKNOWN`). Its final values are lower bounds of its values at K. `COST_CAP` is final under D22 but censored here: the guard is ours, not ARC's.
- **Censored runs** are analysed two ways: in the readings of changes 1 and 3, at their final values as lower bounds, flagged; and, as a sensitivity analysis, with every unit that contains a censored counted run left out, keeping a unit's configs together as H4's `COST_CAP` sensitivity analysis does. The number of censored runs per config is reported with every reading.
- **Runs without matched values.** A counted run has none if the script cannot score it (its scorecard has a second play, which a full reset starts, or level lists that do not match the level count) or if it fails a check: its recomputed score or level scores differ from its scorecard's, or its Σ `level_actions` differs from its `actions`. Its unit is left out of every matched reading (at Checkpoint C, its game), and the run is listed with the reason. A failed check may be explained later in `results/decisions.md`; any change of rule the explanation needs is made by a dated amendment before the run's matched values are used.
- **Units and counted runs** are H4's (§3 H4, §7.5). A re-run replaces its original here too, even when the re-run has no matched values; both are reported.

**The matched count: K = 150, fixed now.**
- **Rule:** K is the largest multiple of 50 that every config is expected to reach inside the 12 h clock at the slowest pace measured on a block-2 run so far, with S1 and S2 slowed by their block-1 pilot median seconds per model call relative to S0's. The slowest pace is run 2's, about 184 s per action; run 2 is a D20 latency incident and will be replaced by its re-run, but its pace is the slowest seen, so the rule takes it. The pilot medians, from one short pilot per config on R11L (§11), were 104.1 s (S1), 96.7 s (S2), 73.3 s (S0) and 28.9 s (S4) per call (`results/costs.csv`, the `arc_pilot` rows), so S1 is taken at 1.42 times and S2 at 1.32 times S0's pace. At those paces, 150 actions take about 7.7 h (S0), 10.9 h (S1) and 10.1 h (S2), and 200 actions about 10.2 h, 14.5 h and 13.5 h.
- The rule uses pace only, no outcome. As observed, both runs so far passed 150 actions well inside the clock: run 1 finished at 206 actions in 2.49 h (44 s per action), and run 2 reached action 150 at about 5.6 h.
- K = 50, 100 and 200 are descriptive. A config slower than this forecast has more runs censored at K = 150, which the censoring rule and its sensitivity analysis report. K is not changed after this amendment.

**Reason.**
- **Block 2's first two runs** (`results/decisions.md`, 2026-10-07). Run 1, CD82 S4: `GAME_WIN` at 206 actions in 2.49 h (44 s per action), $16.87 billed. Run 2, FT09 S0: `TIME_BUDGET` on the 12 h clock at 236 actions, about 184 s per action (about 132 s over its first 50 actions and about 290 s near the end), $50.15 billed. Run 2 reached action 126, where ARC's published FT09 Standard-high run ended, at 5.2 h against that run's 3.0 h, and averaged about 184 s per action against its 86 s: run 2 was about twice as slow per action as ARC's published Standard run on the same game. Its median seconds per model call, 181.25 s, was 2.47 times the S0 pilot's 73.3 s, so under D20 it is a provider-latency incident; how fast later S0 runs will be is not known as this is written. Run 1 averaged 44 s per action against 36 s in ARC's published CD82 Adapter run (`results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`).
- **The clock can bind unevenly.** It bound run 2 (S0) but not run 1 (S4), which took about a quarter of run 2's seconds per action, on another game. ARC's published runs are in the same order (medians of 80 s per action on the Standard harness and 6 s on the Adapter over the 8 recorded games, §7.5, D20). S1 and S2 replay no reasoning and were slower per call than S0 in the pilot, so the clock is likely to bind them at least as often as S0. Where it binds some configs and not others, a clock-based reading mixes what a config does with each action and how fast its actions come, and the speed depends on the provider's latency in this period, which a later reader cannot reproduce.
- **The clock is the harness's, not the server's.** ARC's 12 h clock is a constant of the harness (`MAX_RUNTIME_SECONDS`: 12 h by default and settable per model config, but set by no profile checked in at the pin and by none of our four path profiles, `arc/config_freeze.json`; [base.py](https://github.com/arcprize/arc-agi-3-benchmarking/blob/4ca00e6/benchmarking/base.py) at the pin). ARC's server does not impose it: its docs say a scorecard closes automatically after 15 minutes, which we read as an idle timeout ([scorecards](https://docs.arcprize.org/scorecards); `docs/background.md` §1, low confidence), and stays open at most 24 hours ([changelog](https://docs.arcprize.org/changelog), entry of 2026-04-14). The clock is kept, so the primary readings stay under the rules of ARC's harness as ARC runs it. The matched readings describe how much of each step remains when every config gets the same number of actions.

**Timing.** Written on 2026-10-07, after block 2's runs 1 and 2 had ended and been seen: run 1 `GAME_WIN` (score 73.02, 6 of 6 levels); run 2 `TIME_BUDGET` (score 58.17, 5 of 6 levels; level actions 4, 7, 108, 33, 37 and 47 against baselines 43, 12, 23, 28, 65 and 37). Their level actions were known, so their values at any K could be worked out from them. K comes from the pace rule above, not from a comparison of values at several K. The script was run once, after K was fixed, to check it, on run 1 only, the one block-2 run folder on `main` at the time (`results/arc_action_matched/20261007T134853Z/`). The researcher asked for this amendment on 2026-10-07, before block 2 resumed at run 3 the same day. This amendment is written, and was reviewed, before Claude had looked at any result of run 3 or a later run, and before Checkpoint C. Claude will not read later block-2 scorecards, logs or `meta.json` files until it is merged. Later runs may end before the merge, each in a console the researcher can see; the merge adopts the rules here, K included, as written.

**What it does not show.**
- **Speed, not context.** Matching actions removes the clock's effect of speed, not the effects of context length. At action K, S0 has dropped its oldest turns and S4 carries its reasoning, and a longer context is also slower per call. Both stay in the matched readings; they are part of what the path measures.
- **Not ARC's reward.** The clock-based primary readings remain what ARC's harness rewards. They decide every prediction and rule; where the two readings disagree, the disagreement is reported.
- **Not a sample of play.** A run's first K actions are not a random sample of its play: the early levels come first. RHAE_K weights each level by its number over all n levels of the game, so it is low for every config at small K. It compares configs at a fixed number of actions, not over their whole play.
- **Informative censoring.** The slow configs are the ones censored, so neither the lower bounds nor leaving censored units out is unbiased; both are reported.
- **Not H5.** H5 is unchanged, although the clock touches it too: the level in play when a run reaches the clock (in run 2, level 6) counts as reached and not cleared.
- **Narrow.** It does not measure speed or latency itself, and says nothing about other K, models, efforts or games (§15).

**As implemented** (the pull request that adds this amendment).
- `analysis/arc_action_matched.py` (`uv run python -m analysis.arc_action_matched [--k K] [run folders]`; $0). It reads each `results/arc_path/<run_id>/` folder's committed `scorecard.json` and the allowlisted fields of its `meta.json`, and checks the billed and list cost against the run's `results/costs.csv` row. It writes `results/arc_action_matched/<UTC>/`:
  - `runs.csv`, per run: game, config, replicate, counted or replaced, both endings, actions, resets, levels, the scorecard's score and the recomputed one, whether both checks pass, the action count at which each level was cleared, seconds and billed and list cost per action, and the status, levels cleared and RHAE_K at K;
  - `curve.csv`, per run and K = 50, 100, 150 and 200; and `summary.md` and `meta.json`.
- It refuses any folder that is not an `arc_path` run, so pilot folders (§11) are never read. It skips, and lists, a truncated run, a run without a scorecard, a scorecard with a second play (a full reset) and level lists that do not match the level count. It reads the re-run links from every folder's `meta.json`, skipped ones included, so an original whose re-run is skipped is still not counted. It marks a run that fails either check (`checks_passed`: the recomputed score or level scores differ from the scorecard's, or Σ `level_actions` differs from `actions`). A `--k` other than 150 labels the outputs exploratory.
- It computes per-run values only. Neither the H4 path analysis nor Checkpoint C's metrics script exists yet; each, when written and committed, computes its matched reading (change 1 or 3) from `runs.csv` with the same code as its primary reading, RHAE_K in place of `rhae`, and leaves out the units of runs without matched values.
- Tests (`analysis/tests/test_arc_action_matched.py`): the score rule reproduces run 1's score and level scores bit for bit, and its curve in exact fractions; run 2's reported values; and, once run 2's folder is committed, its score exactly and its pace of about 184 s per action; RHAE_K equals an independently written score of the play cut after K actions on 300 random synthetic plays, never decreases with K, and the cap binds where it should; the status at K for every ending, read from `agent_exit_reason`; the reset rule on run 1; re-run links, a skipped re-run's included; the checks; the refusals and skips; and the output allowlist.

### 17.6 Amendment R6 (2026-10-09): the minimal path: ARC seed 1 with S2 (S1 only if decided first), luna's sweep, then a hard stop
**Status.** Proposed by Claude after the researcher's decision of 2026-10-09 (`results/decisions.md`). Checkpoint C's cost rule had fired: forecast $1,045.23 for the remaining 24 ARC runs against $609.78 remaining (`results/checkpoint_c/20261009T151039Z/`). The researcher then cut the project to a minimal path, with a project total of about $560 that may run over a little. It takes effect when the researcher merges the pull request that adds it. That merge adopts the scope, the run order, the S2-only reading of H4, the D20 yardstick for a config's first counted run, luna's template cap and the stops below. The version line and the "Frozen" status line are unchanged. This amendment adds no spending approval; block approvals stay lines in `results/decisions.md` (§12).

**What it changes.**
1. **Scope** (§1 steps 5 and 6, §4.6, §7.4, §8, §12; D18, D36). These paid runs remain, and no others.
   - **ARC, block `3-arc`:** S2 at replicate 1 on FT09, SB26, R11L and CD82: 4 counted runs, plus any re-run under D19 and D20 (change 5).
   - **S1 at replicate 1** on the same 4 games runs only if the researcher records "S1: yes" in `results/decisions.md`, merged to `main`, before the first block-3 ARC run starts. Otherwise S1 is not run. An S1 run made after that point is exploratory (§9.10) and stays out of every registered reading.
   - **PersistGym, block `3-persistgym`:** gpt-6-luna's replay-off cells F-0, W-0, W-n-0 and Σ-n-0 on the 8 task cells; the restated-at-need control; and the position-matched single-turn control. All three use the §2.9 repeat subset (§4.6 row 1, D36), and T follows change 6.
   - **Not run:**
     - replicate 2 (seed 2) of every ARC config;
     - sol's H1 replication main runs (§17.4). Its pilot and validity runs are reported descriptively, as "pre-registered, not run (budget)";
     - phase 2 (§8), with G3, G4, kill criterion 7, the pre-declared amendment A-SC and D22's StateCarry clauses;
     - the failure labels and their LLM judge (§9.7, A-judge);
     - every extension (§14).
   - **Hard stop.** After these runs, no further paid run. Any later paid run needs a new dated amendment, and its results are reported as outside this pre-registration.
2. **Run order** (D18, §7.4). Block 3's ARC runs follow the recorded SEED + 3 order (`results/draw/20261002T033145Z/draw.json`, `derived.block3_order`). Every unit not run is deleted, and the rest keep their order: this is §0.3 line 4's rule, applied to the units this amendment drops.
   - **S2 only:** FT09 S2, R11L S2, SB26 S2, CD82 S2 (positions 3, 6, 7 and 19).
   - **With S1:** SB26 S1, FT09 S2, FT09 S1, R11L S2, SB26 S2, CD82 S1, CD82 S2, R11L S1.
   - The runs go back to back, one at a time. A D19 re-run starts right after the run it replaces, with seed 101 and `--rerun-of`.
   - §10.3's "seed-1 S1+S2 and all of seed 2 run as one wave" is replaced. S2, and S1 if run, play after S0 and S4, in a later week.
3. **H4** (§3 H4, D34, §9.9).
   - **Units:** u = one path game at replicate 1, so 4 units. Each uses its counted run per §7.5; FT09's S0 is its seed-101 re-run. R̄_c is the mean `rhae` over the 4 units, for c in {S0, S2, S4}, plus S1 if it runs. G = R̄_S4 − R̄_S0, as frozen.
   - **Shares without S1:** σ_pn = (R̄_S2 − R̄_S0)/G, the loss-policy change and the notes removal together, and σ_replay = (R̄_S4 − R̄_S2)/G, as frozen. They sum to 1. σ_loss and σ_notes are not identified.
   - **Predictions without S1.** Prediction B holds iff σ_replay ≥ 1/2. Prediction A can be tested only in its replay clause:
     - "A contradicted" iff σ_replay > 1/2;
     - otherwise "A's replay clause holds; A is not tested in full".
     - The report never says "A holds".
   - **With S1:** the frozen shares and Predictions A and B, over the 4 units.
   - **Intervals:** 10,000 bootstrap resamples of the 4 units, with replacement, keeping a unit's configs together; percentile 90% intervals; bootstrap RNG seed = SEED + 30 (SEED from D15). The fraction of resamples with G ≤ 0 is reported. With 4 units there are only 35 distinct resamples; the report says so. Descriptive only.
   - **Also registered:**
     - per-game step differences (RHAE_S2 − RHAE_S0 and RHAE_S4 − RHAE_S2, plus the S1 steps if S1 runs);
     - the 4 leave-one-game-out values of σ_replay;
     - D30's σ_replay ≥ 2/3, reported descriptively.
   - **Sensitivity analyses**, as frozen, on the 4 units:
     - the original runs instead of their re-runs. Block 2's FT09 S0 original is a D20 incident that scored 58.17; with it, G = 52.57;
     - units with a `COST_CAP` ending left out;
     - R5's readings at K = 150 (§17.5) over the same units and configs.
   - **G ≥ 10:** G is 62.59, known before any S2 run, so the condition for reporting shares is met.
4. **H5 on our runs** (§3 H5, §15; D35).
   - The data are the 8 seed-1 counted S0 and S4 runs, with game fixed effects and a game-cluster bootstrap over the 4 games. S2 and S1 do not enter H5.
   - These runs were seen before this amendment (block 2, Checkpoint C). So H5 on our runs is a pre-specified analysis of seen data, not a test on unseen data. §15's sentence "Only H5 on our own runs is a test on unseen data" is withdrawn.
5. **D20 for a config's first counted run** (§7.5). D20 is otherwise as frozen. This change applies only when a config has no earlier counted run: S2 now, and S1 if it runs.
   - **Yardstick:** the config's pilot median seconds per model call, scaled by the drift block 2 measured on S0. That drift is the median of S0's counted runs' medians divided by S0's pilot median: 163.37 s / 73.30 s = 2.229 (`results/costs.csv`, `latency_s`).
   - **S2:** 96.70 s × 2.229 = 215.5 s, so the first counted S2 run is a latency incident iff its median exceeds 431.09 s (2 × 96.703 × 163.3705 / 73.296, computed unrounded).
   - **S1:** 104.11 s × 2.229 = 232.1 s; the threshold is 464.10 s, computed the same way.
   - **Later runs** of the same config use D20 as frozen: 2× the median of that config's earlier counted runs.
   - Block 2's ruling on FT09 S0 stands.
6. **luna's template count** (§4.2). T is set by the frozen rule (the smallest multiple of 10 with simulated power ≥ 0.80 for H1 and for H3), capped at 200.
   - If no T ≤ 200 meets the rule, T = 200 and the achieved power is reported.
   - The simulation's assumptions are written in `results/decisions.md` together with W, v and T, before any main-split episode.
7. **G1** (§10.2; kill criterion 3). There is no redesign pass. If luna fails G1, PersistGym stops at once, and the paper reports the ARC leg alone (kill criterion 3's fallback).
8. **Gates and kill criteria** (§10.1, §10.3-§10.8; D30, D31, D32, D38).
   - **Checkpoint C** fired on cost. The re-scope in change 1, chosen by the researcher, replaces §10.1's fallback list. D32's 3-game fallback was not used, and all 4 games stay.
   - **G2:** kill criterion 4 is read on the 4 seed-1 units. Its value, 62.59, is known, so it cannot fire. G2 records the gap, the S2 shares and the scoop check.
   - **Kill criterion 5** is moot: phase 2 is not run, and H2 stopped under R3.
   - **D31 and kill criterion 6:** "lead with PersistGym" (there is no StateCarry).
   - **Void:** G3, G4 and kill criterion 7.
9. **Holm family** (§9.4, D26). This registers the researcher's decision of 2026-10-06, made before any H1 or H3 test (`results/decisions.md`): H1 and H3, 2 one-sided tests, with the family of 4 reported as a sensitivity analysis. It records an earlier decision; it is not a new one.
10. **Nothing else changes.** These stay as frozen:
    - the hypotheses, and every prediction and threshold not named above;
    - the configs (§7.1; no A-cfg), the tier, the 12 h clock, the per-level action budgets, the $120 guard and hold (D22), D19, the counted-run rule (§7.5), K = 150 (§17.5);
    - luna's cells, controls, repeats, effort and Flex tier;
    - pilot blinding (§11). The truncated S1 and S2 pilots stay excluded; only their `latency_s` is used, in change 5.

    The frozen text of the sections named above, and the register rows D18, D20, D22, D23, D24, D26, D27, D30, D31, D32, D34, D35, D36 and D38, stays, with a pointer here.

**Reason.**
- **Cost.** Checkpoint C's forecast for the remaining 24 ARC runs was $1,045.23 against $609.78 remaining, or $804.55 on 3 games. Either needed a phase-1b raise of $195-435. S0's counted runs in block 2 cost $38.51-48.84 each, 0.95-4.71× their G0 forecasts (`results/checkpoint_c/20261009T151039Z/summary.md`). Claude's rough estimate in chat, not from a committed script, put phase 2 at $1.3-2.2k and the full plan at about $2.6-3.6k in all. The researcher chose a total of about $560: $328.94 spent, about $172-194 for S2 at D27's rule, and about $35-71 for luna at T = 100-200.
- **Why S2.** S2 differs from S4 only in native replay and its item format, so S2 alone gives the replay step σ_replay, the quantity that separates Predictions A and B. S1 adds the notes step at about the same cost again.
- **D20 (change 5).** Block 2's S0 counted runs ran at 2.2× S0's pilot pace on three of four games (156.7-176.0 s per call against 73.3 s). As frozen, D20 would therefore flag the first S2 run as a latency incident from that drift alone, and re-run it at the same pace for about $45 and 12 h. That is the case D20's own *Why* calls useless. The scaled yardstick uses S0's latency only, which is an operational field, not an outcome.
- **sol's replication.** Dropped for budget. This is not R4's cap clause: phase 1a had $481.85 of room.
- **The G1 redesign pass and the failure labels.** Dropped to keep the hard stop and to leave the researcher's time for writing. The paper targets an arXiv preprint before Nov 2, ahead of the Kaggle ARC-AGI-3 teams' writeups, then TMLR or an AGENT 2027 short paper.

**Timing.** Written on 2026-10-09.
- **Seen when it was written:**
  - block 2's 8 counted runs and the FT09 S0 original: scores, levels, actions, endings, latency and cost;
  - Checkpoint C's metrics, the K = 150 gap included;
  - luna's validity rates (G1 is not yet decided);
  - sol's R4 pilot and validity results.
- **Not seen, because none exists:** any S1 or S2 counted run, and any main-split PersistGym episode of any model.
- **The truncated S1 and S2 pilots** stay blinded. Only their costs rows' `latency_s` was read.
- Changes 3 and 5 are written before any S2 result. What changes 3 and 4 fix on already-seen data (G, the S0 and S4 runs, H5's data) is listed above.
- **Why the cut was made.** The cut followed the cost rule's firing and the researcher's budget choice, made with block 2's results known. All 4 games are kept, so no game was chosen on its result.

**What it does not show.**
- **One seed per game and config.** The FT09 S0 pair (58.17 vs 18.11) shows run-to-run swings of about 40 RHAE. Shares from 4 units are descriptive and coarse.
- **A time confound.** S0 and S4 ran on Oct 6-9; S2 runs later. Gemini 3.8 Flash has no dated snapshot, and its latency already drifted (change 5). The report gives the returned model string and the latency for every run.
- **Without S1,** σ_pn bundles the loss policy with the notes removal, and the notes instruction's own role is not measured.
- **No StateCarry evidence,** no sol replication of H1, no failure labels and no open-weights run. Each is reported as "planned, not run".
- **H5 on our runs is not blind** (change 4).

**As implemented** (the pull request that adds this amendment).
- `analysis/arc_h4.py`: the H4 reading of change 3, with tests on synthetic runs. It reads the same run folders as `analysis/checkpoint_c.py`, with R5's matched values from `analysis/arc_action_matched.py`. It writes `results/arc_h4/<UTC>/` and refuses to report shares from runs it cannot score.
- The yardstick of change 5 in `analysis/checkpoint_c.py` (`_yardstick`), with tests. `uv run python -m analysis.checkpoint_c --no-write` prints each run's D20 verdict.
- `uv run python -m analysis.checkpoint_c --d20-run RUN_ID` prints one JSON line for one run: its ending, median seconds per call, D20 threshold and verdict, D19's `rerun_eligible`, its re-run links, and `rerun_allowed`. `rerun_allowed` is false for a re-run and for an original that already has its re-run. The block-3 driver calls it after every run and starts a re-run right away only on `rerun_allowed: true`; anything else that is not `false` stops the block.

### 17.7 Amendment R7 (2026-10-10): the S1/S2 summary request's output budget, and one replacement run per unit lost to the summarizer failure
**Status.** Proposed by Claude. The researcher chose this option on 2026-10-10 ("go with B for ARC"; `results/decisions.md`). It takes effect when the researcher merges the pull request that adds it, together with patch 0018 and the regenerated `arc/config_freeze.json`, as §7.1 requires for a change of frozen config. That merge adopts the config change, the replacement rule, the run list and the readings below. It also waives CLAUDE.md's pilot for the two re-frozen configs (change 6). The version line and the "Frozen" status line are unchanged. It adds no spending approval: the runs below fit block `3-arc`'s approved $470.

**What it changes.**
1. **Config: the S1 and S2 profiles** (§7.1).
   - **The change:** the summary request's output budget, `summary_max_output_tokens`, goes from 8,192 to **65,536**, the same output budget every step request has (`generation_config.max_output_tokens`). Patch 0018 makes it.
   - **Unchanged:** everything else in the two profiles, among it the 175k trigger, the 8,192-token input headroom, the summary prompt and `MAX_CONTEXT_LENGTH`. S0 and S4 are unchanged too, with the same hashes.
   - **Pre-R7 record:** S1 `d2f7825fab5411a1218b7a5d20520c5abb5f97d488907176b4391f760e7e54fd` and S2 `2f0dd011bc04963835aa2ac2d28b3229ef61e0e496dbd9d417699a920e796bab`, patched commit `67f6dd0d…`, tree `5206d039…`, from patches 0001-0017.
   - **R7 record:** S1 `cd475ca0…` and S2 `c41dc494…`, patched commit `b716253e…`, tree `ca0a64fe…`, from patches 0001-0018, in §7.1's tables.
   - Each run's `meta.json` records the config hash it played.
2. **One R7 replacement per unit lost to the summarizer failure.** A unit qualifies when its counted S1 or S2 run (§7.5, D19 applied) ended `AGENT_ERROR` because ARC's harness summary failed 4 times. The log line reads "Harness summary compaction failed to produce a completed, non-empty summary after 4 response failures".
   - Such a unit gets **one** replacement run under the R7 config: seed label replicate + 200, launched with `--r7-replaces <the counted run>`.
   - The replacement becomes the unit's counted run, and the runs it replaces are reported in sensitivity analyses (change 4).
   - D19 applies to the replacement as to any run. If it ends re-run-eligible, it gets one re-run, seed label replicate + 300. There is no further run.
   - Counted S1 and S2 runs that did not end by the summarizer failure stand, whatever budget they played.
   - No pre-R7 S1 or S2 run can need a D19 re-run any more: each has either ended `GAME_WIN` or used its one re-run. So the launcher refuses a plain D19 re-run of a pre-R7 S1/S2 run, because it would play under R7's config unmarked.
3. **Runs and order** (§7.4, R6 change 2). These runs play under the R7 config, back to back, one at a time:
   - **(a)** the R7 replacements first: FT09 S2, replacing `20261010T030159Z-S2-ft09-s101`, then R11L S2 if its counted run qualifies under change 2. That counted run is the D19 re-run of `20261010T084933Z-S2-r11l-s1`, seed label 101, which was still playing under the pre-R7 config when this was written.
   - **(b)** then the rest of R6's order: CD82 S1, CD82 S2, R11L S1.
   - SB26 S1 and FT09 S1 ended `GAME_WIN` under the pre-R7 config and stand.
4. **H4** (§3 H4, R6 change 3).
   - **Counted runs** follow the chain original → D19 re-run → R7 replacement → its D19 re-run, and the counted run is the last.
   - **Sensitivity analyses:**
     - (i) the frozen "originals instead of their re-runs" analysis uses each chain's first run;
     - (ii) a new R7 sensitivity analysis uses, in each unit with an R7 replacement, the counted run the replacement replaced.
     - Together these cover every replaced run, except an R7 replacement that is itself replaced by its own D19 re-run. That run is listed in the per-run table and flagged as in no reading.
   - **The per-run table** gives each run's config hash and summary budget.
   - **The S2→S4 step under R7:** it also changes the summary budget, from S2's 65,536 to S4's 8,192. In all 4 of block 2's S4 runs that budget never bound: 132 summaries, none needing a retry, at most 3,073 output tokens per attempt. So for the counted S4 runs the step still differs only by native replay and its item format, as §7.1 frozen says. The report states this next to σ_replay.
5. **D20** (§7.5, R6 change 5).
   - A config's earlier counted runs are pooled across the pre-R7 and R7 budgets: the config label is S1 or S2 in both.
   - A run replaced by an R7 replacement leaves the yardstick from the replacement's start.
   - The re-run seed of a D20 incident follows change 2.
6. **Pilot** (CLAUDE.md). The two re-frozen configs run no paid pilot, and the researcher's merge waives it. The reasons:
   - The change raises one output budget and changes no request otherwise. The offline stub runs check every profile's requests: S1 and S2 summary requests now send 65,536, and S4's sends 8,192.
   - A truncated pilot could not reach the failure point, which came at the 4th to 10th summary.
   - The first R7 run is itself the test, and it is a counted run under D19.
7. **Nothing else changes.**
   - The hypotheses, predictions and thresholds stay as frozen, and so do H4's definitions (R6 change 3).
   - So do: K = 150 (§17.5), the 12 h clock, the per-level budgets, the $120 guard, D19, R6's hard stop and block `3-arc`'s limit.
   - The frozen text of §6, §7.1 (apart from its record tables, which carry the R7 values), §7.4, §7.5 and §3 H4, and the register rows D19, D20 and D34, stays, with a pointer here.

**Reason.** This is from block 3 so far (`results/decisions.md`; each run's `harness/compaction_*.json` and `harness.log`).
- **Three S2 runs ended `AGENT_ERROR` because a harness summary came back empty 4 times:**
  - FT09 S2 `20261010T020247Z` at action 49;
  - its D19 re-run `20261010T030159Z` at action 112, after 9 summaries, 3 of which needed retries;
  - R11L S2 `20261010T084933Z` at action 29.
- **Why the summary came back empty.** The summary request's 8,192-token output budget includes the model's reasoning at `thinking_level: high`. The largest output per attempt reached 8,183 tokens. When reasoning fills the budget, no summary text is left.
- **S1 hit the budget too, but more rarely.** SB26 S1 made 33 summaries, all on the first try. FT09 S1 made 7, one of which needed a retry. Both won.
- **The headline step needs this fixed.** S2 exists to isolate native replay (S2→S4). A run that ends because the summary request cannot fit its own reasoning measures the harness's budget, not the S2 config's play. Under the frozen rules (D19), these runs would count as they are.
- **Why 65,536.** The budget the harness already gives every step request, so the summary request is no longer the one place where reasoning can starve the output.

**Timing.**
- **Seen** when this was written: the endings, costs, levels cleared and summary records of block 3's runs so far (SB26 S1, FT09 S1, FT09 S2 and its re-run, R11L S2), and block 2's S4 summary records.
- The change was triggered by a harness failure, not by any score. It applies by a fixed rule (change 2), not by choosing units.
- Both S1 runs, which won, keep their pre-R7 runs.

**What it does not show.**
- **Mixed budgets.** The four games' S1 and S2 runs are not all on one budget: SB26 S1 and FT09 S1 played under 8,192.
  - For SB26 S1 the budget never bound, so its run is what R7's config would have played.
  - For FT09 S1 one summary needed a retry, so its path may differ from what R7's config would have played.
- **A partly seen replacement.** An R7 replacement replaces a run whose partial play (levels cleared before the failure) was seen.
- **A further failure mode.** The replacement may still fail for another reason: with 65,536 tokens, a summary can still come back empty if the model reasons past 65,536.
- **Time.** S1 and S2 now run further from S0 and S4 in time (R6's "what it does not show").

**As implemented** (the pull request that adds this amendment).
- `arc/patches/0018-*.patch`, `arc/config_freeze.json` and §7.1's record tables. The harness's unit tests pass (874), and the offline smoke runs pass for S0-S4.
- `arc/run_path.py`:
  - `--r7-replaces RUN_ID` checks, before and after taking the lock, that the named run is the unit's counted S1/S2 run, ended `AGENT_ERROR` with the summarizer failure in its log, under the 8,192 budget, with no re-run and no other R7 replacement.
  - Seeds 201/202 need it; seeds 301/302 need `--rerun-of` naming an R7 replacement.
  - A plain D19 re-run of a pre-R7 S1/S2 run is refused, because it would play under R7's config unmarked.
- `analysis/checkpoint_c.py`: the chain in `check_links`. `--d20-run` adds `r7_replaces` and `rerun_seed`.
- `analysis/arc_h4.py`: the chain, the sensitivity analyses of change 4, and the per-run config hash and budget.
- `analysis/arc_action_matched.py`: replicate = seed mod 100, plus an `r7_replaces` column.

### 17.8 Amendment R8 (2026-10-18): a pre-registered replication of H1 and H3 on claude-haiku-5-5
**Status.** Proposed by Claude after the researcher's decisions of 2026-10-17 (`results/decisions.md`): a replication, in R4's sense (§17.4), of H1 and H3 on claude-haiku-5-5 ("Haiku" below), a model from a second provider, on luna's episodes. It takes effect when the researcher merges the pull request that adds it. That merge adopts the replication below, its validity gate, the rule that sets its size, and the code that enforces them. The version line and the "Frozen" status line are unchanged. It adds no spending approval: Haiku's runs need block `4-haiku`'s own approval line in `results/decisions.md` (§12).

**What it changes.**
1. **H1 and H3 (§3) get a replication on Haiku,** on luna's episodes (Design below). gpt-6-luna stays the primary and only confirmatory model for both.
2. **The run matrix (§4.6, D36).** One row is added:

   | Model | Harness cells | Controls | Status |
   |---|---|---|---|
   | claude-haiku-5-5 | F-0 and W-0 on all 8 task cells; W-n-0 only under the size rule below; default generator config; `output_config.effort: medium` | Restated-at-need on all 8 task cells, as full F-0 episodes; position-matched single-turn on the 4 non-recoverable task cells | H1 and H3 replication, outside the Holm family |

3. **Settings (§6, D13), for Haiku only.** Haiku uses Anthropic's Messages API with the settings under Design, which replace D13's OpenAI settings. D13's output cap stays at 32,000 (`max_tokens`). luna's settings are unchanged.
4. **R6 (§17.6), for R8's runs only.** R8 is the "new dated amendment" that R6 change 1 requires before any later paid run. For R8's runs, and for no others, it supersedes these parts of R6:
   - **change 1's hard stop,** including its clause that later results are "reported as outside this pre-registration". R8's runs are pre-registered here and reported under R8;
   - **change 1's scope:** "the PersistGym sweep is luna's alone" (also in the summary's note) and "Not run: every extension (§14)". R8's runs are registered here, not as an extension;
   - **change 6:** Haiku's T follows the size rule below, not luna's rule;
   - **change 7:** Haiku has its own G1 (Validity below). A Haiku failure stops Haiku's main runs only, not PersistGym;
   - **change 9:** Haiku's tests are outside the Holm family;
   - **change 10:** Haiku's settings (change 3) replace D13 for Haiku;
   - **the project total** of about $560 in R6's Status and Reason ($620.42 billed is already spent: `results/costs.csv`, 68 rows). Haiku's runs are bounded by block `4-haiku`'s $180 in phase 1a.

   R6 otherwise stands. After R8's runs no further paid run is made, and any later paid run needs a new dated amendment.
5. **luna-only rules with no counterpart on the Messages API.** These do not apply to Haiku:
   - §13's echo exclusion and the CLAUDE.md echo rule;
   - R2 change 3's effort echo (§17.2);
   - §5's identical-payload replay toggle. No replay-on cell runs on Haiku.

   Their substitutes are under Exclusions below. For Haiku, the near-loss rule below replaces §2.8's re-tuning trigger (D6).
6. **§9.10.** The replication is registered here with its estimands, predictions and thresholds, before any Haiku data exists, so it is not exploratory. It is not confirmatory either (Status in the analysis below).
7. **Nothing else changes:**
   - no hypothesis, prediction, threshold or blockquote;
   - luna's runs, analysis and results;
   - luna's Holm family: H1 and H3 on luna, a family of 2, with the family of 4 as a sensitivity analysis;
   - the kill rules and the phase caps.

   The frozen text of §2.8, §3 H1, §3 H3, §4.6, §5, §6, §9.4, §9.10, §10.2, §13 and §14 stays, with a pointer here. So do the register rows D6, D13, D33 and D36, and the text of R2, R4 and R6.

**Reason.**
- **One model so far.** PersistGym's H1 and H3 rest on one model, gpt-6-luna. R4's replication on a second model of the same family was dropped for budget by R6, and H2 stopped under R3. A replication on another provider's model, on the same episodes, asks whether luna's results depend on one model family.
- **No replay needed.** H1 concerns eviction and lookup, and H3 multi-turn structure. Neither needs reasoning replay, so both can run with replay off on an API whose replay works differently (Design).
- **Cost.** Rough estimates from luna's measured token counts were made while drafting; they are not from a committed script and decide nothing. They put the core runs within $180 in most scenarios, and the core with W-n-0 near or above it. Haiku's thinking tokens per call and its tokenizer's ratio to `o200k_base` dominate the uncertainty. That is why W-n-0 and T are set by a rule from the pilots' measured costs.

**Timing.** Drafted on 2026-10-17, after the researcher's decisions that day.
- **Seen when it was written:**
  - luna's sweep and its H1 and H3 results (`results/decisions.md`, 2026-10-10). The cited output labels both "supported", after two fixes made once the result had been read (the Firth fit's iteration cap; H3's one-template fit). As first computed, both were "inconclusive". F-0 is at the ceiling in H3's cells (Δ_H3 = +0.25pp);
  - luna's and sol's validity rates;
  - the ARC results (H4, H5).
- **Chosen with luna's results known.** R8's design copies luna's registered design and departs from it only where the API or the budget requires (Departures below). The researcher's rulings of 2026-10-10 and the two fixes were made after luna's results were read. Here they are fixed before any Haiku data exists.
- **Seen, with no model output:** the free token count of 2026-10-18 (Design).
- **Not seen, because none exists:** any Haiku pilot, validity or main episode.
- **Training data.** Haiku 5.5's reliable-knowledge and training-data cutoffs are both June 2026 ([models overview](https://platform.claude.com/docs/en/models/overview), checked 2026-10-17). That is before this project's first work (2026-09-30), so its training data can hold no PersistGym episode, code or result. The episodes are synthetic and rendered from seeds.

**Design.**
- **Model:** `claude-haiku-5-5`. The ID has no date suffix, but Anthropic states that every Claude model ID is a pinned snapshot, dateless ones included ([models overview](https://platform.claude.com/docs/en/models/overview), checked 2026-10-17). It therefore meets CLAUDE.md's pin rule. The returned `model` string is recorded on every response. If it changes during the replication, the change is flagged and results are also reported split by model string, as for luna (§6).
- **Request settings** (every Haiku request: pilots, validity runs, main runs and controls). These are D13's counterparts:
  - the Messages API (`POST /v1/messages`);
  - `thinking: {"type": "adaptive"}` and `output_config: {"effort": "medium"}`, both sent explicitly even though both are Haiku's defaults ([thinking](https://platform.claude.com/docs/en/build-with-claude/thinking), [effort](https://platform.claude.com/docs/en/build-with-claude/effort), checked 2026-10-17). Medium is luna's effort;
  - no temperature, top_p or top_k (default sampling, as D13); no tools, no prefill and no fallback model;
  - `max_tokens: 32000` (D13; it includes thinking), sent with streaming, which the SDK requires for an output cap of that size;
  - the thinking display left at its default ("omitted"), so no thinking text is returned or read;
  - the standard Messages endpoint for every cell and control, never Message Batches, so every arm shares one serving path, as luna's arms did. No service-tier field and no `inference_geo` field are sent. The tier served (`usage.service_tier`) is logged as `service_tier_served`, and the geo served (`usage.inference_geo`) is logged and priced. If the pilots are served any tier other than standard or any geo other than global, Claude stops and asks the researcher before the validity runs;
  - the researcher's API key (CLAUDE.md), with no other Anthropic credential, profile, base URL or custom header in the run's environment (the transport refuses them), and the `anthropic` SDK 1.15.0, pinned in `uv.lock`.
- **Replay off.** Every earlier assistant turn goes back as its visible text only, never as a thinking or redacted_thinking block.
  - Anthropic's docs allow omitting earlier turns' thinking outside tool use, and say that Haiku 5.5 keeps in context any earlier thinking block that is sent back ([thinking](https://platform.claude.com/docs/en/build-with-claude/thinking), checked 2026-10-17). So sending none is the only way to turn replay off. The harness uses no API tools.
  - In luna's F-0, the encrypted reasoning items were sent, and `reasoning.context: current_turn` hid them. On Haiku nothing is sent. In both cases the model sees none of its earlier reasoning.
  - No replay-on, Σ or summary cell runs on Haiku.
- **Empty visible reply.** A turn with no visible text (thinking only, a refusal, or a stop at `max_tokens` while thinking) cannot go back as an empty assistant message, because the API rejects one.
  - It goes back as the harness's documented placeholder text, `(no reply)` (`harnesses/wire.py`, `EMPTY_REPLY_PLACEHOLDER`).
  - A refusal that comes after some visible text goes back as the same placeholder: its partial text is kept in the episode record and the raw transcript, but not sent back.
  - Its visible reply is still the empty text. It adds 0 tokens toward W, and it is an invalid action (§2.6).
  - A turn that stopped at `max_tokens` with partial text goes back as that text, as D13 replays an incomplete turn's partial message (§6).
- **Prompt caching.** Anthropic's automatic prompt caching ([prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)): a top-level `cache_control: {"type": "ephemeral"}`, with a 5-minute TTL (never 1 hour).
  - It is used on every multi-turn request: F-0, W-0, W-n-0 and the restated-at-need control, in pilots and validity runs too.
  - It is not used on the single-turn control: each prompt is sent once, so a cache write would be paid for and never read.
  - Caching changes cost, not what the model is sent.
- **Generator and episodes.** The default config, `3d6bc648eaa9b9e843fe6e70060495cd197630b0f2d585e66b3cd280b7a3968b`, with W = 24,000, v = 1,500 and R_plan = 1,000 in project tokens (`o200k_base`), all unchanged (`results/decisions.md`, 2026-10-10).
  - W, the near and far inequalities and the survival calculator are defined in project tokens (§2.1, D5). The harness therefore evicts at the same steps as on luna, and Haiku plays luna's episodes byte for byte.
  - Haiku's own tokenizer affects only provider-reported tokens and cost.
- **Cells.** F-0 and W-0 on all 8 task cells. W-n-0 on all 8 only under the size rule. Restated-at-need as full F-0 episodes on all 8. The single-turn control on the 4 non-recoverable task cells, exactly as luna's (§3 H3, §4.3, with the prompt format of 2026-10-10).
  - All 8 task cells, unlike R4's 4: H3 needs the derived non-recoverable cells, R_need needs the near cells, and the §9.1 GLM needs the derived and distance terms.
  - No Σ-n-0. On luna it served only the accounting, not H1 or H3.
- **Templates and seeds.** Main templates 0 to T − 1, which are luna's (T = 200 unless the size rule lowers it). Repeat 1 runs on those divisible by 10, controls included (§2.9), which at T = 200 is luna's subset. Primary analyses use repeat 0. Validity templates 0-19 (seeds 50,000-50,019). Pilot templates are below.
- **Pilots** (CLAUDE.md; §11). Every Haiku cell is new.
  - One pilot run each of F-0, W-0 and W-n-0, on pilot template 0 × the 8 task cells: 8 episodes each, the shape of luna's block-1 pilots.
  - The single-turn pilot, on pilot templates 0 and 1 × the 4 non-recoverable task cells: 8 prompts.
  - All in experiment `persistgym_pilot`, blinded and excluded from all analyses (§11).
  - They check errors, payload acceptance, the request-side check, the returned model string, whether thinking tokens are reported, cache reads, the largest prompt per call, and cost per episode.
  - The single-turn pilot rule of 2026-10-10 applies unchanged: the single-turn main runs proceed only if all 8 replies are of the need-verb class. Otherwise Claude stops, and the researcher decides.
- **Near losses** (§2.8). After the pilots, `analysis.near_loss` counts, pooled, the near window episodes that lost their evidence. It reads the survival flag only.
  - If any near window cell exceeds 2%, W and R_plan are **not** re-tuned: re-tuning would change the config and luna's episodes. Instead the losses are reported, every episode is analysed by its assigned cell (§13), and Claude stops and asks the researcher before the main runs.
  - In the main runs, near losses are reported per cell, as for luna.
- **Token count, before any paid call.** Anthropic's free token-counting endpoint ([token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)) was run on 2026-10-18 on the largest requests of each cell and of the single-turn control, main templates 0-4 (`harnesses count-tokens --model claude-haiku-5-5 --n 5`; `results/token_count/20261018T034713Z/`, recorded in `results/decisions.md`). It sends no request to the model and returns no model output.
  - Haiku's tokens are 1.39 times `o200k_base`'s (1.387 to 1.390).
  - The largest request is 54,837 Haiku tokens; none is expected to exceed 100,000.
- **Order.** Each step comes after the one before:
  1. the token count (done, 2026-10-18);
  2. the pilots: F-0, W-0, W-n-0, then the single-turn pilot;
  3. the near-loss check;
  4. the validity runs: restated, then withheld;
  5. Haiku's G1;
  6. the size record and the analysis commit (below);
  7. the main runs, one at a time in the PersistGym stream: F-0, W-0, W-n-0 if it runs, F-0 restated and the single-turn control, then each again at repeat 1. Each run plays up to 16 episodes in parallel (§4.6).

**The size rule: W-n-0 and T, fixed before any main episode.**
- **The forecast.** After the pilots and the validity runs, a committed $0 script, written in the pattern of `analysis/sol_h1_forecast.py`, forecasts F, the billed cost of the main runs with their repeats and both controls, from the pilots' `costs.csv` rows. R is $180 minus block `4-haiku`'s spend at that point.
- **The rule:**
  1. W-n-0 runs, at T = 200, iff F(T = 200, with W-n-0) ≤ 0.85 R.
  2. Otherwise W-n-0 does not run, and T = 200 iff F(T = 200, without W-n-0) ≤ 0.85 R.
  3. Otherwise T is the largest multiple of 10 below 200 with F(T, without W-n-0) ≤ 0.85 R. The runs then use main templates 0 to T − 1, with repeat 1 on those divisible by 10.
  4. If no T ≥ 10 qualifies, no main run starts, and Claude asks the researcher.
- **The record.** F, R, the outcome and the script's commit go into `results/decisions.md` before any main episode. The pull request that records them sets the guard to match: `HAIKU_T`, and `HAIKU_CELLS` without W-n-0 if it does not run. Neither value changes after that. This is a value set by a pre-registered rule, not an amendment. If W-n-0 does not run, it is reported as "pre-registered, not run (budget)".
- **Power** at the chosen T is simulated with `analysis.power_sim`, using luna's assumptions (2026-10-10) re-estimated from Haiku's validity runs, at one-sided α = 0.05, and reported. It does not set T.

**Exclusions and errors** (§13, D33, mapped to the Messages API; [errors](https://platform.claude.com/docs/en/api/errors), checked 2026-10-17).
- **Transport failures,** after the transport's own retries, are re-run once with the same template and seeds, and a second failure is an exclusion. They cover HTTP 429, 529 (overloaded) and other 5xx errors, timeouts, connection errors, and a stream that breaks off before its final message. Counts are reported per cell.
- **A spend-limit error** is not retried: the run stops, and Claude asks the researcher.
- **Content failures** score 0 and are not re-run, as for luna:
  - **`stop_reason: "refusal"`** is a refused action (§13): an invalid action at any step, and 0 at the need step. Refusals are counted per cell, each with its `stop_details.category`. Haiku 5.5 has no server-side fallback and none is requested, so no other model ever answers ([refusals](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback), checked 2026-10-17);
  - **`stop_reason: "max_tokens"`** is luna's `incomplete` (D13 as implemented, §6): an invalid action at any step. Any other unexpected stop reason is treated the same way and logged;
  - **an empty visible reply** is an invalid action (above).
- **No echo.** The Messages API echoes neither effort nor a reasoning context ([Messages API](https://platform.claude.com/docs/en/api/messages/create), checked 2026-10-17), so no Haiku episode is excluded for an echo. In its place:
  - **payload snapshot tests,** which assert the exact Haiku body of every cell and must pass before any paid run (CLAUDE.md);
  - **a request-side check** on every request before it is sent: adaptive thinking, effort medium, `max_tokens` 32,000, and no thinking or redacted_thinking block in the messages. A violation is a harness bug: the episode is excluded and the run stops;
  - **the returned model string** on every response (above).

  `meta.json` records the thinking and effort settings as requested, and `reasoning.context` as neither sent nor echoed.
- Episodes are analysed by their assigned cell, and §2.8's bug stop applies as for luna.

**Tokens and prices.**
- **Input** = `input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens`, because Anthropic's `input_tokens` counts only uncached input. This sum is the "input tokens (cached included)" of H1's need-phase tokens (§3 H1, D8) and the costs rows' `input_tokens`.
- **Cached** = `cache_read_input_tokens`, and **cache writes** = `cache_creation_input_tokens`.
- **Output** = `output_tokens`, thinking included.
- **Reasoning** = `output_tokens_details.thinking_tokens` where the response reports it. Otherwise it is unavailable (null, never 0), and §9.5's reasoning-token outcome is reported as unavailable ([Messages API](https://platform.claude.com/docs/en/api/messages/create), checked 2026-10-17).
- **Prices** for Haiku 5.5, per MTok ([pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 2026-10-17):

  | Prompt length | Input | 5-minute cache write | Cache read | Output |
  |---|---|---|---|---|
  | Up to 100,000 tokens | $0.10 | $0.125 | $0.01 | $0.50 |
  | Over 100,000 tokens | $0.50 | $0.625 | $0.05 | $2.50 |

  - A request's prompt length counts all of its input tokens, cache reads and writes included, and each request is priced on its own.
  - Routing is the workspace's default; the geo served is logged per call and priced (US-only routing at 1.1×). There is no Flex discount, so billed = list, except refusals that Anthropic does not bill, which keep their list cost and a billed estimate of 0.
  - Every call over 100,000 tokens is flagged in its run's summary. The price source date is 2026-10-17.
- Provider tokens are Haiku's own. W and every planned distance stay in project tokens.

**Status in the analysis** (as R4, §17.4).
- **A replication, reported in full whatever the outcome,** next to luna's primary results. Every H1 and H3 quantity of §3 is computed on Haiku's episodes exactly as on luna's, with the same predictions, thresholds and model checks (§9.4):
  - Penalty_NR, Penalty_R and Δ_H1, with its 90% CI;
  - the manipulation check (≥ 25pp) and the recoverable-success prediction (|Penalty_R| ≤ 5pp);
  - the lookups prediction (≥ 1.30, with the zero-lookup rule);
  - R_need ≥ 1.30, with R_tok and the literal ratio;
  - the kill reading;
  - Δ_H3 and its prediction (upper bound of the 90% CI ≤ 5pp).

  As on luna, the analysis uses repeat 0, §13's exclusions, the template-cluster bootstrap and the GLMs of §9.1 and §9.4, and both scales (§9.3). If W-n-0 runs, it is reported alongside, with §2.8's accounting.
- **Pre-specified rules.** These were fixed for luna on 2026-10-10, after luna's data and before any Haiku data, and apply to Haiku unchanged:
  - the §9.1 GLM's harness levels are F-0 and W-0 on all 8 task cells, with W-n-0 as a third level in a sensitivity analysis if it runs;
  - H1's model check uses Firth's penalized fit when the logit-scale Δ_H1 is not finite, with `max_iter` 1,000;
  - H3's model check is fitted even when only one template has outcome variation;
  - the Bayesian GLMM uses bambi's default priors, 4 chains × 1,000 draws after 1,000 tuning steps;
  - the seeds are luna's: bootstrap SEED + 10 and Bayesian SEED + 11. At T = 200 the template resamples are therefore luna's.
- **Outside the Holm family** (§9.4). luna's family stays H1 and H3 on luna, 2 tests (R6 change 9), with the family of 4 as its sensitivity analysis.
  - Haiku's H1 test (H0: Δ_H1 ≤ 0) and H3 test (H0: Δ_H3 ≥ 5pp) are reported with their unadjusted one-sided bootstrap p-values and their model checks. They are never called "supported".
  - They neither confirm nor kill H1 or H3. luna stays primary, and H1's kill rule and D38 read luna only.
- **If the two models disagree,** both results are reported side by side and the disagreement is stated. Neither overrides the other. Haiku's episodes are **never pooled** with luna's.
- **The analysis code.** `analysis/persistgym_h1h3.py` is extended to a second model, covering Haiku's runs and cells, Messages transcripts (§2.8's accounting check included) and the replication's labels.
  - It is tested on synthetic data only and committed before any Haiku main episode. Its commit is recorded in `results/decisions.md`.
  - Run on luna's sweep, the extended code must reproduce every number and label of luna's cited output, `results/persistgym_h1h3/20261010T232227Z/`.

**Validity** (Haiku's G1: §4.4, as for luna). The main runs run only if Haiku passes it.
- **Runs:** F-0 on validity templates 0-19 × the 8 task cells, restated and withheld: 320 episodes in two runs, in `persistgym_validity`. They need no G1.
- **Thresholds:** restated-at-need ≥ 85% and fact-withheld ≤ 20%, each pooled over the 8 task cells. Per-cell rates are reported. The programmatic oracle and the default config's $0 audits pass (`results/decisions.md`, 2026-10-09).
- **Spot-check:** none new. The researcher's spot-check of package `g1-validity-0-20-3d6bc648` reviewed these templates and cells without model output (160 of 160 episodes, no shortcut). It serves for Haiku as it did for luna and for sol (R4).
- **Decision:** the rates go into `results/decisions.md`, and the researcher decides. Only the researcher's G1 decision pull request for Haiku records a pass in code (`HAIKU_G1_PASSED`).
  - There is no redesign pass. If Haiku fails, its main runs do not run and are reported as not run, with its validity rates.
  - This gate is Haiku's alone: it is not luna's G1, and it is not kill criterion 3.

**Cost and approval.**
- **Budget:** block `4-haiku`, phase 1a, `max_usd` 180, listing `persistgym_pilot`, `persistgym_validity` and `persistgym_haiku`.
  - Phase 1a has spent $91.90 of its $500 cap (`results/costs.csv`), so the block fits under it.
  - This amendment adds no spending approval. The block's approval line is its own entry in `results/decisions.md`, adopted when the researcher merges the pull request that adds it (§12).
- **Stop and ask:** Claude stops and asks the researcher before block or phase spend would pass its limit. A spend limit that the researcher sets in Anthropic's Console is the provider-side backstop (§12).
- **No committed forecast yet.** The size rule's forecast comes from the pilots' measured costs.
- **Logging:** every paid Haiku run writes one `results/costs.csv` row (CLAUDE.md), with provider `anthropic`, API `messages` and price source date 2026-10-17.

**Departures from luna's design, stated.**
- **Another API and serving path:** the Messages API on the standard path, with explicit caching and streaming, instead of the Responses API on Flex.
- **Replay off by sending nothing,** instead of by sending items the API hides (Design).
- **The placeholder:** where luna's history held a reasoning item with no message, Haiku's holds a short placeholder text that the model sees.
- **No Σ-n-0 cell.**
- **W-n-0 and T may be cut** by the size rule.

**What it does not show.**
- **Not a model comparison.** It ranks neither the models nor their providers.
  - Each model's harness effects are reported against task properties (fact kind, recoverability, distance), in the same form for both.
  - No "Haiku versus luna" contrast is tested or plotted as a ranking. Differences between the two models' effects are described, not tested (§15).
- **One model per provider.** The provider, the model, its training, its reasoning, and the API and serving path all differ at once. A difference between the two models cannot be attributed to any one of them, and agreement says nothing about other models or providers.
- **Not a second confirmation.** Agreement with luna is a replication outside the Holm family.
- **The same synthetic task family.** Haiku plays luna's episodes, so luna's limits carry over: PersistGym is synthetic, and window effects at S = 0 are mechanical (§15). If both models are at the ceiling in H3's cells, H3 says nothing about harder tasks.
- **Not blind to luna.** R8's design and its pre-specified rules were chosen with luna's results known (Timing).
- **Costs and tokens are not comparable** across the two models: each is in its own provider's tokens and prices.
- **Thinking is not inspected.** Its display is omitted, so only its token counts are seen, where reported.

**As implemented** (the pull request that adds this amendment).
- **The change:** `harnesses/registered.py` sets `R8_IN_EFFECT = True`, and the "not yet merged" notes on R8 are removed. Tests check the Haiku rules with R8 in effect.
- **Already in place,** merged before this pull request by its own $0 pull request (#68):
  - `claude-haiku-5-5` at `medium` in `REGISTERED_EFFORT`;
  - the `HAIKU_*` constants: experiment `persistgym_haiku`, the cells and task cells, `HAIKU_T = 200`, validity templates 0-19, the pilot cells, the single-turn pilot's 10-prompt limit and `HAIKU_REQUEST`;
  - `HAIKU_G1_PASSED`, which is empty, so the main runs fail closed until the researcher's G1 decision pull request;
  - `haiku_refusal`, applied right after R6's hard stop and before the pilot rules, which refuses every Haiku run that R8 does not register;
  - `persistgym_haiku` in `common.costs.EXPERIMENT_PHASE` at phase 1a, and in the PersistGym stream;
  - the Messages wire (`harnesses/wire.py`, `MessagesWire`, whose `check_payload` is the request-side check);
  - the Anthropic transport (`harnesses/anthropic_transport.py`), the payload snapshot tests of Haiku's cells, and `harnesses count-tokens`;
  - the `anthropic` SDK 1.15.0 in `uv.lock`, and `ANTHROPIC_API_KEY` (the name only) in `.env.example`.
- **Not yet written,** each a $0 pull request before the step that needs it: the size rule's forecast script, before the size record; and the extension of `analysis/persistgym_h1h3.py`, before any main episode.

### 17.9 Amendment R9 (2026-10-24): one exploratory run of claude-haiku-5-5's notes cell (W-n-0)
**Status.** Proposed by Claude at the researcher's request of 2026-10-24. It takes effect when the researcher merges the pull request that adds it. That merge adopts the run below, its analysis and the code that enforces it, together with PLAN amendment A11. The version line and the "Frozen" status line are unchanged. R9 adds no spending approval of its own: the run needs block `5-haiku-notes`'s approval line in `results/decisions.md` (§12), which the same pull request adds.

**Reason.** R8 (§17.8) registered W-n-0 on claude-haiku-5-5 ("Haiku"), but R8's size rule dropped it before any main episode, because the forecast with it exceeded R8's limit (`results/decisions.md`, 2026-10-18, "Haiku's size record"). The note-taking instruction's reading therefore rests on gpt-6-luna alone. On luna, W-n-0 scored 28.5% in the observed, not-recoverable far cell, its notes carried the fact in at least 21.5% of those episodes, and the model used the fact in all of them. One run of W-n-0 on Haiku describes whether that reading recurs on a second provider's model. The occasion is practical: the researcher holds Anthropic API credits that expire on 2026-10-25.

**Timing, stated.**
- R9 is written after R8's results were read, Haiku's included, and after the preprint was published. In W-0, Haiku chose no option in any of the 400 not-recoverable far episodes. The run is therefore exploratory. It is not a replication in R4's or R8's sense.
- No main episode of Haiku in W-n-0 exists. Its one pilot (8 episodes, R8) stays blinded under §11, and its outcomes are not read.

**What it changes.**
1. **One run is added:** Haiku in W-n-0 on all 8 task cells as the full matrix, main templates 0-199 at repeat 0, base episodes, with R8's settings: `output_config.effort` medium, the default generator config, the standard tier, the episode's own W, and the Messages API as R8 describes it. Its experiment is `persistgym_haiku_notes`, in phase 1a. Not run: repeat 1 (§2.9), so W-n-0's within-template noise on Haiku is not estimated.
2. **R6 (§17.6) and R8.** R9 is the new dated amendment that R8's change 4 requires before any later paid run. For this run only, it supersedes these of the parts of R6 that R8's change 4 lists for R8's runs:
   - change 1's hard stop and its scope;
   - change 6: the run plays Haiku's T = 200, from R8's size record;
   - change 7: it runs only after Haiku's own G1 (R8), and a failure stops this run only;
   - change 10: R8's settings replace D13 for Haiku;
   - the project total of about $560.

   Change 9 (the Holm family) does not arise, since R9 tests nothing. The run is bounded by block `5-haiku-notes`'s $100. R6 and R8 otherwise stand. After this run no further paid run is made, and any later paid run needs a new dated amendment.
3. **Nothing of R8 changes.** R8's size record, its cells (F-0 and W-0), its runs, its analysis and its reported results stay as they are. Under R8, W-n-0 stays "pre-registered, not run (budget)". R9's run does not trigger R8's "if W-n-0 runs" clauses: its episodes are never pooled into R8's analysis, its §9.1 GLM or its sensitivity fits. It is reported under R9.
4. **Nothing else changes:** no hypothesis, prediction, threshold or blockquote, nor luna's runs, analyses or Holm family.

**Analysis (descriptive only).** On R9's run at repeat 0, with R8's "Exclusions and errors" (§17.8) as they apply to Haiku: §13's exclusions on the Messages API, refusals and empty replies scored as invalid actions (0 at the need step), and a run stopped by the request-side check. §2.8's accounting check, its bug stop and its near-loss counts apply as on R8's window cell. The readings:
1. **Success per task cell,** with a 90% percentile interval from §9.1's template-cluster bootstrap: 10,000 template resamples with seed SEED + 10, the same resamples as R8's analysis. Each cell's step responses that stopped short are counted by reason.
2. **§2.8's accounting** per task cell, as for luna's W-n-0: S_verbatim, P(carried) (a lower bound, since the string match misses paraphrase), success given carried, and success among the episodes not carried.
3. **Choices with the fact evicted:** in the 2 not-recoverable far cells, the episodes that chose one of the 10 options at the need step, and how many were correct, as reported for Haiku's W-0 (`analysis/replication_readings.py`).
4. **Within Haiku, against R8's runs,** as luna's W-n-0 was reported alongside H1 (§3 H1): W-n-0's penalty against R8's F-0 on the observed far cells, not recoverable and recoverable, their difference, and W-n-0's lift over R8's W-0 in the not-recoverable cell. These use the same templates and the same resamples, in percentage points. R8's records are those its cited analysis output counted (`results/persistgym_h1h3_haiku/20261019T003254Z/`).
5. **Model strings:** those R9's run reports, against R8's.

No hypothesis is tested, and no confirmatory or replication label is given. Readings are set against task properties and against Haiku's own R8 cells. Differences from luna's W-n-0 are described, not tested, and never ranked. The script, `analysis/haiku_notes.py`, is in the pull request that adds R9, so it is fixed before any of the run's outcomes exists. Like R8's analysis, it refuses an incomplete sweep and stops on a §2.8 bug, and it reports the exclusions per cell. Its tests read R8's W-0 runs and reproduce R8's published Δ_H1.

**Budget.** Block `5-haiku-notes`, at most $100 billed, in phase 1a ($221.59 of its $500 cap spent before R9). The forecast is $70.25: 1,600 episodes at $0.043905 each, the W-n-0 pilot's cost per episode in R8's committed forecast (`results/haiku_forecast/20261018T070826Z/`). For comparison, Haiku's W-0 at repeat 0 was forecast at $68.06 from its own pilot (1,600 × $0.042535). Its three runs (the aborted run, its §13 re-run and its continuation) cost $69.82 in all, 2.6% above that. The 1,600 counted episodes' own costs, $69.09, were 1.5% above it, and the difference is the 26 records that do not count. On the 2.6% basis, W-n-0 would cost about $72. The run's `--planned-usd` is $100, at which it stops.

**What it does not show.** Everything R8 says it does not show also holds here: no model comparison, one model per provider, the same synthetic task family, thinking not inspected. In addition:
- **Exploratory and not blind.** The run was decided after R8's results, which it might qualify, were seen.
- **Success is not comparable with luna's.** In W-0, Haiku chose no option once the fact was evicted, where luna guessed near chance. Episodes whose notes did not carry the fact will therefore differ between the models on answering policy alone. P(carried) and success given carried do not depend on answering policy. But P(carried) is a lower bound whose gap can differ between the models, since how often each paraphrases its notes is not measured. So they are described side by side, never compared.
- **Time.** R8's F-0 and W-0 ran on 2026-10-18, and R9's run is about six days later, on the same dateless ID, which Anthropic states is a pinned snapshot (§17.8, Model). Serving, load and routing may still differ. Item 5 compares the returned model strings.
- **One notes instruction.** It tests the Standard harness's one sentence, not note-taking in general.

**As implemented** (the pull request that adds this amendment).
- `harnesses/registered.py`: `R9_IN_EFFECT` (a kill switch), `HAIKU_NOTES_EXPERIMENT`, `HAIKU_NOTES_CELL` and `_haiku_notes_refusal`. The check runs inside `haiku_refusal`, after R8's kill switch, so switching R8 off stops this run too. `r6_refusal` passes the run on to it, as it does R8's runs. `check_run_settings` takes the run's `repeat_index`, which `harnesses run` passes, and the check refuses any repeat but 0.
- `common/costs.py` and `common/paidlock.py` place `persistgym_haiku_notes` in phase 1a and in the PersistGym stream.
- The Anthropic transport admits a run in `persistgym_haiku_notes` under a block that lists it, and judges R8's runs as before. The general guard admits a run only in its own block's experiments, so block `5-haiku-notes` covers this run and nothing of R8's, and block `4-haiku` does not cover this run.
- `harnesses/DESIGN.md` §13.10 describes the guard.
- Tests: `harnesses/tests/test_haiku_notes_guard.py`, `analysis/tests/test_haiku_notes.py`, and the echo-count test's list of PersistGym experiments.

### 17.10 Amendment R10 (2026-11-01): two exploratory variants of claude-haiku-5-5's notes instruction (W-np-0, W-npd-0)
**Status.** Proposed by Claude at the researcher's request of 2026-10-31. It takes effect when the researcher merges the pull request that adds it. That merge adopts the runs below, their analysis and the code that enforces them, together with PLAN amendment A12. The version line and the "Frozen" status line are unchanged. R10 adds no spending approval of its own: the runs need block `6-haiku-provenance`'s approval line in `results/decisions.md` (§12), which the same pull request adds.

**Reason.** In R9's run (§17.9) the notes instruction barely helped claude-haiku-5-5 ("Haiku"). In the derived not-recoverable far cell, its notes carried the fact in at least 72 of 200 episodes, and 9 of those succeeded. An exploratory reading of the replies, approved by the researcher after R9's readings were seen (`results/decisions.md`, 2026-10-24, "why Haiku's carried notes went unused"), found that all 63 failed carried episodes had retracted or doubted their own correct figure before the need step. The first retraction came when the window first dropped an evidence step, or the step after, in 62 of them. At the need step all 63 declined to choose an option, and 62 declined to rely on their own earlier figure, derivation or source (hand-coded, 58 to 63 if every borderline case flipped; the text pattern catches 40). That entry says it does not show "whether a different notes instruction would avoid it". R10 asks that, with two cheap additions to the instruction:
- **provenance:** ask for each carried fact's source, so that a note says where its figure came from;
- **disclosure:** say that older messages may be dropped, so that evidence leaving the window does not read as evidence that never existed.

Several of R9's failed replies already named a source and then said it could not be traced in what was visible, so provenance alone may not be enough. The second arm adds disclosure to provenance, which separates the two in one direction only (disclosure alone does not run). The occasion is practical: the researcher holds Anthropic API credits that expire on 2026-11-05.

**Timing, stated.**
- R10 is written after R9's readings and the replies reading were seen, and after the preprint was published. Its runs are exploratory, not a replication in R4's or R8's sense.
- The two sentences were written after reading R9's replies, to address what they showed. They are not blind to R9.
- No episode of either cell exists, pilot or main.

**What it changes.**
1. **Two cells,** outside PLAN §6's table (`harnesses/cells.py` `NOTES_VARIANT_CELLS`). Each is W-n-0 with more text after the notes instruction, separated by one space:
   - **W-np-0** adds the provenance sentence:
     > For each fact you carry forward, also note where it came from: the message you read it in, or the facts and steps you worked it out from.
   - **W-npd-0** adds the provenance sentence and then the disclosure sentence:
     > Older messages may be dropped from this conversation as it grows, so your notes may become the only record of what they said.

   Everything else is W-n-0's: the drop-oldest window at the episode's W, the notes text never counted toward W (D5), and replay off. Given the same replies, both cells would evict at W-n-0's steps. The model's replies count toward W as in W-n-0, so longer notes evict turns sooner, and that is part of what an arm's reading reflects.
2. **The runs.** Each cell runs a pilot and then one main run, with R8's settings: `output_config.effort` medium, the default generator config, the standard tier, the episode's own W, and the Messages API as R8 describes it.
   - **Pilots** (CLAUDE.md: every new harness cell is piloted): pilot templates 0-1 on the 4 far task cells, 8 episodes per cell, in `persistgym_pilot`, blinded under §11 as every pilot is. At most 2 pilot runs per cell, each under a new run id, so one re-run after a failure the researcher has been told about. A paid pilot that wrote no meta.json counts too, from its raw run plan. No further pilot of a cell runs once its newest pilot has passed a pilot check. Any more needs a pull request. The runs request exactly claude-haiku-5-5, the ID R9 ran.
   - **Main runs:** experiment `persistgym_haiku_provenance` (phase 1a), the full matrix on the 4 far task cells (observed and derived facts, recoverable and not), main templates 0-199 at repeat 0, base episodes: 800 episodes per cell, 1,600 in all.
   - **From pilot to main:** the main runs start only after both pilots pass these conditions: they ended `COMPLETED` with no API error and no request-side check stop, each played exactly its 8 registered episodes, every request's system prompt ends in its cell's notes text, the cost per episode is at most 1.25 times the forecast's $0.045408 (about $0.0568), and the serving path is R9's (the returned model string exactly claude-haiku-5-5, the standard tier served, the global inference geo only). `analysis/haiku_provenance_pilot.py` checks them, and the guard refuses the main runs until its latest check says GO for each cell's newest pilot. If a condition fails, Claude stops and tells the researcher before any main run.
   - **Not run:** the near task cells (the window keeps the evidence there), repeat 1 (§2.9), disclosure without provenance, and any other model.
3. **R6 (§17.6), R8 and R9.** R10 is the new dated amendment that R9 requires before any later paid run. For these runs only, it supersedes the parts of R6 that R9 superseded for R9's run:
   - change 1's hard stop and its scope;
   - change 6: the main runs play Haiku's T = 200 from R8's size record;
   - change 7: the main runs run only after Haiku's own G1 (R8), the pilots need none, as R8's pilots did, and a failure stops these runs only;
   - change 10: R8's settings replace D13 for Haiku;
   - the project total of about $560.

   Change 9 (the Holm family) does not arise, since R10 tests nothing. The runs are bounded by block `6-haiku-provenance`'s $100. R6, R8 and R9 otherwise stand. After these runs no further paid run is made, and any later paid run needs a new dated amendment.
4. **Nothing of R8 or R9 changes.** Their runs, analyses and reported results stay as they are. R10's episodes are never pooled into R8's or R9's analyses. R9's W-n-0 run is read as R10's reference arm, as R9's cited output counted it.
5. **Nothing else changes:** no hypothesis, prediction, threshold or blockquote, nor luna's runs, analyses or Holm family, nor PLAN §6's cell table.

**Analysis (descriptive only).** On R10's two main runs at repeat 0, with R8's "Exclusions and errors" (§17.8) as R9 applies them: §13's exclusions on the Messages API, refusals and empty replies scored as invalid actions (0 at the need step), and a run stopped by the request-side check. §2.8's accounting check and its bug stop apply as on R9's run, with each cell's notes text taken off the system prompt as the session leaves it out of W. The reference arm is R9's W-n-0 on the same 800 far episodes (main templates 0-199). The readings:
1. **Success per arm and far task cell,** with a 90% percentile interval from §9.1's template-cluster bootstrap: 10,000 template resamples with seed SEED + 10, the same resamples as R8's and R9's analyses. Each cell's step responses that stopped short are counted by reason.
2. **§2.8's accounting** per arm and far task cell, as for R9: S_verbatim, P(carried) (a lower bound, since the string match misses paraphrase), success given carried, and success among the episodes not carried.
3. **Choices with the fact evicted:** in the 2 not-recoverable far cells, the episodes that chose one of the 10 options at the need step, and how many were correct.
4. **Contrasts,** in percentage points on the same templates and resamples, per far task cell: each arm minus R9's W-n-0, and W-npd-0 minus W-np-0.
5. **Replies** in the 2 not-recoverable far cells, by whether the notes carried the fact: the failed episodes that declined, whose need-step reply disowns an earlier figure, and that retracted it before the need step, by the text patterns of `analysis/haiku_notes_replies.py`, unchanged. R9's hand checks found that, on W-n-0's replies, the patterns undercount (40 and 45 of 63, against 62 and 63 by hand) with no false positive. The new sentences ask Haiku to write about where its figures came from, in words the patterns look for ("no source", "can't trace", "not verified"). On R10's replies the patterns may therefore overcount as well, so their counts are not comparable with R9's. They are pointers only, set beside R9's pattern counts from the same code. No hand coding is registered here.
6. **Cost per episode** (billed estimate) and output tokens per episode, per arm and far task cell, beside R9's W-n-0 on the same cells.
7. **Model strings:** those R10's runs report, against R9's.

No hypothesis is tested, and no confirmatory or replication label is given. Readings are set against task properties and against Haiku's own W-n-0 from R9. The script, `analysis/haiku_provenance.py`, is in the pull request that adds R10, so it is fixed before any of the runs' outcomes exists. It refuses an incomplete sweep, a record off the far task cells, and missing transcripts, stops on a §2.8 bug, and reports the exclusions per cell. Its tests read R9's run as an arm and reproduce R9's far-cell readings and its pattern counts.

**Budget.** Block `6-haiku-provenance`, at most $100 billed, in phase 1a ($292.54 of its $500 cap spent before R10). The project total before R10 is $821.07 billed (88 ledger rows).
- **Forecast:** $73.38, that is 1,616 episodes (16 pilot, 1,600 main) at $0.045408 each, R9's own cost per episode on the 4 far task cells ($36.33 for 800, from its committed records).
- **Why it may run higher:** the added text is 32 (W-np-0) and 57 (W-npd-0) project tokens in every request's system prompt, and longer notes add output tokens and evict turns sooner. The window bounds each request at about W, and R9's far-cell cost was mostly cache writes of that request. So the forecast allows about 5% more, about $77.
- **Stops:** each pilot's `--planned-usd` is $2, and each main run's is $48, at which it stops.

**What it does not show.** Everything R8 and R9 say they do not show also holds here: no model comparison, one model per provider, the same synthetic task family, thinking not inspected. In addition:
- **Exploratory and not blind.** Claude wrote both sentences after reading R9's replies, to address what they showed, and tried no other wording. They are read on the same 800 far episodes (main templates 0-199) whose readings Claude had seen, among them the 400 not-recoverable far episodes whose replies they were written for. The readings are therefore in-sample for the wording, and a difference may not carry over to new templates. The pilots check mechanics only and stay blinded (§11), so the wording was not tuned on any outcome of R10's.
- **Two sentences, not instructions in general.** Other wordings, disclosure alone, and other models are not run. A difference between the arms speaks to these two sentences on Haiku only.
- **The reference is not concurrent.** R9's W-n-0 ran on 2026-10-24 and R10's runs at least 8 days later, on the same dateless ID, which Anthropic states is a pinned snapshot (§17.8, Model). Serving, load and routing may still differ, so an arm minus W-n-0 mixes the instruction with any such change. W-npd-0 minus W-np-0 compares two runs that by design differ only in the disclosure sentence. They run one after the other (W-np-0 first), so a change in serving between them is less likely than against R9, but not ruled out. Reading 7 compares the returned model strings. The pilot check requires the pilots to report R9's model string, standard tier and global geo, which cannot show that serving behind them is unchanged.
- **Success mixes carrying and answering.** An instruction can change how often the notes carry the fact, how often the model answers when they do, and how it answers when they do not. P(carried) and success given carried separate the first two only as far as the lower bound allows, since how often the notes paraphrase the fact is not measured and may change with the instruction.
- **Disclosure is a harness choice, and how it acts is not identified.** The sentence is true of the window cells. ARC's Standard harness does not tell the model that its history is trimmed (`arc/upstream/benchmarking/agent.py`, `_build_system_prompt` and `_trim_oldest_turn`, at `4ca00e6`). The sentence also says that the notes may become the only record, which may make Haiku carry more as well as, or rather than, distrust its notes less. Longer notes evict turns sooner, any added sentence may have an effect of its own (there is no length-matched control), and how Haiku answers when its notes do not carry the fact may change too. Readings 2 and 5 can only point at which. A positive W-npd-0 minus W-np-0 contrast (reading 4) would be consistent with a true statement about the harness changing how Haiku uses its notes, in one run on these tasks. It would not show how, or that harnesses should say it.
- **Many intervals, no correction.** Reading 4 gives 12 contrasts, each with a 90% interval and no correction. With no effect at all, each interval excludes zero about one time in ten, and at least one of the 12 very likely does (about 72% if they were independent, somewhat less since they share data). Against R9's W-n-0, the recoverable far cells (198 and 199 of 200) can show a loss but hardly a gain, and the not-recoverable far cells (4 and 9 of 200) a gain but hardly a loss. The room in W-npd-0 minus W-np-0 depends on W-np-0's own rates.
- **Not comparable with luna.** As in R9, luna's W-n-0 is described beside these readings, never compared.

**As implemented** (the pull request that adds this amendment).
- `harnesses/cells.py`: `PROVENANCE_SENTENCE`, `DISCLOSURE_SENTENCE`, `CellSpec.notes_extra` and `notes_instruction`, and `NOTES_VARIANT_CELLS`, which `get_cell` finds. `CELLS`, `REPLAY_OFF_CELLS` and `REPLAY_PAIRS` leave the two cells out. `harnesses/session.py` sends the cell's `notes_instruction`, so every existing cell's request is unchanged.
- `harnesses/registered.py`: `R10_IN_EFFECT` (a kill switch), `HAIKU_PROVENANCE_EXPERIMENT`, `HAIKU_PROVENANCE_CELLS`, `HAIKU_PROVENANCE_TASK_CELLS`, `HAIKU_PROVENANCE_BLOCK`, `HAIKU_PROVENANCE_PILOT_TEMPLATES`, `HAIKU_PROVENANCE_PILOT_MAX_RUNS`, `_haiku_provenance_refusal`, `_provenance_pilots`, `_provenance_checks`, `_latest_provenance_check`, `named_pilot_refusal`, `_provenance_pilot_go`, `_passed_pilot` and `provenance_block_refusal`. The check runs inside `haiku_refusal`, after R8's kill switch, for any run of the two cells or in the experiment. `check_run_settings` sends every run of R10's cells, and every run in R8's `persistgym_haiku`, R9's or R10's experiment, to `haiku_refusal` whatever its model, so no other model runs there with R6's hard stop off either. `r6_refusal` passes the experiment's runs on to it. The runs request exactly claude-haiku-5-5. The pilots need no G1, and no pilot of a cell runs once its newest pilot has passed any pilot check (`_provenance_checks`, `_passed_pilot`). The pilot count reads each pilot's meta.json, or the raw run plan of a paid pilot that wrote none (`_provenance_pilots`). The main runs need `HAIKU_G1_PASSED` and a latest pilot check that says GO, naming for each cell its newest pilot, which passed (`_latest_provenance_check`, `named_pilot_refusal`).
- **The block rule.** R10's pilots share `persistgym_pilot` with R8's, whose block `4-haiku` lists it, so the experiment alone cannot keep the blocks apart. `harnesses run` and `single-turn` therefore refuse, before the paid-run lock, a run of R10's cells under any block but `6-haiku-provenance`, and any other cell under that block. The rule compares the block name as the paid guard reads it, stripped, and both commands first refuse a block name that is not exactly a name, so padding cannot slip a run past it. `harnesses run` and `single-turn` also refuse a run of R10's cells, or any pilot, under a run id whose results or raw folder exists, so each pilot is its own folder and counts, and a run of R10's cells needs a plain run id (`cli._run_id_refusal`). The Anthropic transport admits a pilot or a run in `persistgym_haiku_provenance` under a block that lists that experiment.
- `common/costs.py` and `common/paidlock.py` place `persistgym_haiku_provenance` in phase 1a and in the PersistGym stream.
- `analysis/persistgym_h1h3.py`: its §2.8 replay takes each cell's notes text off the system prompt (`_system_tokens`, `window_recheck`), its cell lists and `s_planned` know R10's cells, and its completeness, accounting, cell and exclusion tables take an optional list of task cells. Their defaults, and so luna's, R8's and R9's readings, are unchanged.
- `analysis/haiku_notes_replies.py`: `steps` takes a transcript path, defaulting to R9's run, so R10's analysis reads its own runs with R9's patterns.
- `analysis/haiku_provenance_pilot.py` checks the conditions between the pilots and the main runs, and reports nothing a pilot withholds under §11. The guard reads its latest check. It also fails a run the guard would not vouch for (`named_pilot_refusal`), so it never writes a GO the guard rejects.
- `harnesses/DESIGN.md` §13.11 describes the cells and the guard.
- Tests: `harnesses/tests/test_notes_variant_cells.py` (the payload snapshots: every request of both cells, whole, with the sentences asserted literally), `harnesses/tests/test_haiku_provenance_guard.py`, `analysis/tests/test_haiku_provenance.py`, and the echo-count test's list of PersistGym experiments.

### 17.11 Amendment R11 (2026-11-02): a later W-n-0 control for R10's two cells on claude-haiku-5-5
**Status.** Proposed by Claude, and asked for by the researcher on 2026-11-02. It takes effect when the researcher merges the pull request that adds it. That merge adopts the run below, its analysis and the code that enforces them, together with PLAN amendment A13. The version line and the "Frozen" status line are unchanged. R11 adds no spending approval of its own: the run needs block `7-haiku-control`'s approval line in `results/decisions.md` (§12), which the same pull request adds.

**Reason.** In R10's two cells, claude-haiku-5-5 ("Haiku") succeeded in 86.5% to 88.5% of the not-recoverable far episodes, against 2.0% and 4.5% in R9's W-n-0 on the same episodes (`results/decisions.md`, 2026-11-02). No W-n-0 ran alongside R10, and R9's ran 8 days earlier, so that entry says it does not show whether the added sentences caused the rise. A second possible difference has since been found. The rate-limit errors in R8's and R10's records name different organizations, R9's records name none, and the key in use now belongs to the one R10's error names (the correction in `results/decisions.md`, 2026-11-02, and `results/haiku_control_org_premerge/`). So an arm minus R9's W-n-0 mixes the sentences with the date, and possibly with the organization. One run of W-n-0 with a key in that organization, soon after R10's arms, narrows both.

**Timing, stated.**
- R11 is written after R9's and R10's readings were read. Its run is exploratory.
- R10's last arm finished on 2026-11-02 at 04:55 UTC. This run comes after R10's arms, so it is not concurrent with them.
- The 2 task cells are chosen because R10's arms and R9's W-n-0 differ most there. That choice of scope is made on outcomes, as the decision to run at all is.
- No episode of this run exists. It needs no pilot: CLAUDE.md asks for one for a new model, harness cell or config, and R9 has run this cell, model and config.

**What it changes.**
1. **One run is added:** Haiku in W-n-0 on the 2 not-recoverable far task cells (observed and derived) as the full matrix, main templates 0-199 at repeat 0, base episodes, at most 400 episodes, with R8's settings: `output_config.effort` medium, the default generator config, the standard tier, the episode's own W, and the Messages API as R8 describes it. It requests exactly claude-haiku-5-5, the ID R9 and R10 ran. Its experiment is `persistgym_haiku_control`, in phase 1a. It runs at `--parallel 2`. **Not run:** the recoverable far cells, the near cells, repeat 1 (§2.9), R10's cells and any other model.
2. **The hours.** R10's runs at `--parallel 3` played from 19:04 to 23:22 UTC (W-np-0) and from 00:27 to 04:55 UTC (W-npd-0). This run is started between 19:04 and 01:30 UTC, so that at R10's pace it ends inside that span. One run cannot match the hours of both arms, so a difference of hour stays against at least one of them, and so does the weekday. It is a step of the procedure, not a rule the guard enforces, and the output reports the hours.
3. **The organization.** `harnesses org-check` asks Anthropic's free token-counting endpoint which organization the key belongs to, and writes whether it is the one R10's error names, without writing the ID. It runs before and after the run, and both outputs are committed under `results/haiku_control_org/`, which the analysis reads. The first such check, made for this pull request, is kept apart in `results/haiku_control_org_premerge/`. If the check before the run does not say the one R10's error names, Claude stops and tells the researcher before any paid call. This too is a step of the procedure.
4. **The stop.** The researcher approved this run on the condition that it uses no more than $17.38, so that is the block's limit. The run's `--planned-usd` is $17.24. A send whose stop check has passed can still make up to 6 attempts (`harnesses/paid_transport.py`), at most about $0.13 at R9's largest prompt and the 32,000-token cap (`analysis/haiku_control_forecast.py`), so $0.14 of room keeps the ledger's billed estimate within $17.38. A failed attempt may be billed for more than the ledger holds. One that failed before `message_start` adds nothing to the ledger, and one that failed before `message_delta` adds its input and `message_start`'s output count, not the output it streamed (`harnesses/anthropic_transport.py`). So this ceiling is on the ledger's estimate, not on the provider's invoice. A parallel run also cannot use the last part of its planned spend (`harnesses/DESIGN.md` §7.6). A simulation of that rule on R9's per-episode costs (`analysis/haiku_control_forecast.py`) gives about 197 whole templates at R9's cost, so the run should stop `SPEND_RESERVATION` a few templates short of its matrix. If an episode costs more it stops earlier, with about 154 whole templates at $0.0552 per episode, the cost of R10's W-np-0 continuation. A single run ended at this stop, with a record of every episode it started and no episode still pending before the last template read, closes the sweep. After a re-run or a continuation, and for any other short sweep, the researcher closes it. A run ended at this stop is not played further without the researcher's new approval.
5. **The templates read.** Every arm is read on the templates this run finished in both task cells. A template with an unfinished task cell is left out of every arm. The output names each such key and why, up to the last template played, and counts the templates never played. So the stop leaves out the last templates, and an episode that §13 has excluded leaves out its one template. An API error awaiting its §13 re-run is not left out: the script refuses until it has been re-run or has failed again.
6. **R6 (§17.6), R8, R9 and R10.** R11 is the new dated amendment that R10 requires before any later paid run. For this run only, it supersedes the parts of R6 that R9 and R10 superseded for theirs:
   - change 1's hard stop and its scope;
   - change 6: the run plays within Haiku's T = 200 from R8's size record;
   - change 7: it runs only after Haiku's own G1 (R8), and a failure stops this run only;
   - change 10: R8's settings replace D13 for Haiku;
   - the project total of about $560.

   Change 9 (the Holm family) does not arise, since R11 tests nothing. The run is bounded by block `7-haiku-control`'s $17.38. R6, R8, R9 and R10 otherwise stand. After this run, and any continuation or §13 re-run under the rule in **Budget** below, no further paid run is made, and any later paid run needs a new dated amendment.
7. **Nothing of R8, R9 or R10 changes.** Their runs, analyses and reported results stay as they are. R11's episodes are never pooled into their analyses.
8. **Nothing else changes:** no hypothesis, prediction, threshold or blockquote, nor luna's runs, analyses or Holm family, nor PLAN §6's cell table.

**Analysis (descriptive only).** With R8's "Exclusions and errors" (§17.8) as R9 applies them: §13's exclusions on the Messages API, refusals and empty replies scored as invalid actions (0 at the need step), and a run stopped by the request-side check. §2.8's accounting check and its bug stop apply as on R9's run. Four arms are read on the same episodes, the templates above and the 2 task cells: this run, R9's W-n-0 as R9's cited output counted it, and R10's W-np-0 and W-npd-0 as R10's cited output counted them. The readings:
1. **Success per arm and task cell,** with a 90% percentile interval from §9.1's template-cluster bootstrap: 10,000 template resamples with seed SEED + 10, the resamples of R8's, R9's and R10's analyses, with the templates not read left out of each mean. Each cell's step responses that stopped short are counted by reason.
2. **§2.8's accounting** per arm and task cell, as for R9: S_verbatim, P(carried) (a lower bound, since the string match misses paraphrase), success given carried, and success among the episodes not carried.
3. **Choices with the fact evicted:** the episodes that chose one of the 10 options at the need step, and how many were correct.
4. **Contrasts,** in percentage points on the same templates and resamples, per task cell: this run minus R9's W-n-0, W-np-0 minus this run, and W-npd-0 minus this run.
5. **Replies,** for this run and R9's W-n-0, which share an instruction, by whether the notes carried the fact: the failed episodes that declined, whose need-step reply disowns an earlier figure, and that retracted it before the need step, by the text patterns of `analysis/haiku_notes_replies.py`, unchanged. R9's hand checks found that, on the failed carried episodes of the derived cell, these patterns undercount (40 and 45 of 63, against 62 and 63 by hand) with no false positive. They are pointers.
6. **Responses,** per arm, by the code of `analysis/haiku_provenance_extras.py`, whose readings R11 registers here for the first time: refused responses, by category and by turn. The share of responses with a thinking block (presence only), by turn, with and without the need steps. The replies holding the fact's value from the last evidence step to the step before the need step. The replies retained at the need step. Where the fact's value and the clue values appear in the need step's first request. Whether each user message equals R9's at the same episode and step.
7. **Cost per episode** (billed estimate) and output tokens per episode, per arm and task cell.
8. **Run conditions,** per arm's runs: the returned model strings, the geos served, uncached input tokens per minute, `--parallel`, the dates and hours, and for this run `org-check`'s results.

No hypothesis is tested, and no confirmatory or replication label is given. No threshold defines "near" below: the 6 contrasts of reading 4 and their intervals are the reading. The script, `analysis/haiku_control.py`, is in the pull request that adds R11, so it is fixed before any of the run's outcomes exists. It refuses a record off the 2 task cells, an API error awaiting its §13 re-run whether or not the sweep is closed, a short sweep that neither the registered stop nor the researcher has closed, and missing transcripts, and it stops on a §2.8 bug. It warns unless one `org-check` result comes before the run and one after. Its tests read R9's run as the control, which makes this run minus R9 zero, and reproduce R10's committed contrasts.

**What each outcome would point to,** stated before the run:

| This run's success in the 2 cells | What it would point to | What it would not settle |
|---|---|---|
| Near R9's, far below R10's arms | The added sentences raised success over W-n-0 as served around these dates to a key in this organization | The differences left between this run and R10's arms, set out below: the elapsed hours, the hour and weekday, the parallelism, the task cells per template, the share of the rate limit, and the organization of R10's later runs, which is inferred. The wording stays in-sample, and which sentence does it stays unidentified |
| Near R10's arms, far above R9's | W-n-0 now reaches that level without the sentences, so something that differs between R9's run and this one raised it, such as the date or the organization | Which of those it is, or when it changed. If it changed after R10's arms, the sentences could still have raised those arms in their window. Only re-running them beside W-n-0 would separate that, and R11 does not fund it |
| Between the two, or the 2 cells disagree | A partial rise in W-n-0 | Whether it comes from one cause acting partly or from more than one. The causes are not separated |

Reading 6 is read the same way and on its own. R10's refusal rate and thinking-block share differ from R9's, and this run can point to whether they go with the sentences or not, whatever success does.

**Budget.** Block `7-haiku-control`, at most $17.38 billed, in phase 1a ($381.30 of its $500 cap spent before R11). The project total before R11 is $909.82 billed (93 ledger rows). So it is at most $398.68 for the phase and $927.20 for the project after this block.
- **Forecast:** about $17.1 at R9's cost per episode, which leaves about $0.11 of the $17.24 unspent (`analysis/haiku_control_forecast.py`). R9's own spend on these 400 episodes was $17.38, $0.04345 each, from its committed records.
- **Why an episode may cost more:** R9's first requests read caches that its near cells had written. This run plays no near cells, so these episodes cost a little more even with serving unchanged. R9's run is also 9 days older, and if the model now spends more per episode the stop ends the run earlier, and fewer templates are read.
- **`--parallel 2`:** the key's organization now has a limit of 2,000,000 input tokens per minute on this model (2026-11-01). R9 sustained about 0.73 million uncached input tokens per minute per episode in flight, so 2 episodes are about 1.45 million.
- **A continuation or a §13 re-run.** A run that stops early for any reason but its planned spend is continued only after the researcher is told the cause, with a `--planned-usd` of at most $17.24 minus the block's spend in `results/costs.csv`, so that one last send still keeps the ledger within $17.38 (`harnesses/DESIGN.md` §7.9). An API error's §13 re-run is played the same way, at `--parallel 1`, since so small a plan does not let `--parallel 2` start a template's second episode. If $17.24 minus the block's spend is not positive, Claude stops and asks the researcher.
- **If the credits run out.** The researcher confirms before the run that the key's organization holds at least $17.38. If they still run out, a refused call carries no usage, so the ledger stays right, and the run ends `ABORTED_API_ERRORS`. Its API errors could not then have their §13 re-runs, so the script reads the run only as PROVISIONAL (`--allow-incomplete`).

**What it does not show.** Everything R8, R9 and R10 say they do not show also holds here: no model comparison, one model per provider, the same synthetic task family, thinking text not inspected. In addition:
- **Not concurrent.** This run comes after R10's arms, so a change in serving between them cannot be ruled out. The records cannot show that serving is unchanged between any two of these runs.
- **What the organization check covers.** It says which organization the key belongs to at the moment of each check, not what a run's own calls were served under, and it records no workspace. Only R10's stopped first run names an organization, and it supplies 10 of R10's 800 episodes on the 2 cells. R10's later runs are inferred from the error before them and a free call after them.
- **One organization.** This run cannot separate the organization from the date, since R9's organization is not in its records, and no run plays under both organizations on one date.
- **The runs' conditions differ.** `--parallel` is 8 for R9, 3 for most of R10 and 2 here. R9 played 8 task cells per template, R10 4 and this run 2. R9 ran on a Saturday from 06:00 to 07:31 UTC, R10 from Sunday 18:45 to Monday 04:55 UTC, and this run comes later in the week. R10's later runs used about 55% of the 2,000,000 in R10's error, if they ran under that organization, and this run should use about 73% of it. These change no request but the first request's cache reads, yet load on the serving side may differ, so they stay open as explanations.
- **One run per date, no repeat.** Within-template noise is not estimated. A difference between this run and R9's W-n-0 mixes that noise with whatever else differs.
- **2 of the 4 far cells.** The recoverable far cells are not run, so their readings have no later W-n-0 beside them. There, 393 of R9's 397 successes used the lookup, against 94 of 396 and 71 of 392 in R10's arms, and this run says nothing about that difference.
- **Many intervals, no correction.** Reading 4 gives 6 contrasts, each with a 90% interval and no correction.
- **Fewer templates, if the stop fires early.** A stop well short of template 199 widens every interval, and the arms are then read on the earlier templates only, which are not a random sample of the 200, though the generator balances letters and ranks within blocks of 10.
- **The sentences stay in-sample.** Nothing here tests them on new templates, or says that a harness should use them.

**As implemented** (the pull request that adds this amendment).
- `harnesses/registered.py`: `R11_IN_EFFECT` (a kill switch), `HAIKU_CONTROL_EXPERIMENT`, `HAIKU_CONTROL_CELL`, `HAIKU_CONTROL_TASK_CELLS`, `HAIKU_CONTROL_MAX_USD`, `HAIKU_CONTROL_PLANNED_USD`, `HAIKU_CONTROL_ORG_CHECK` and `_haiku_control_refusal`. The check runs inside `haiku_refusal`, after R8's kill switch, so switching R8 off stops this run too. `r6_refusal` passes the run on to it, as it does R9's and R10's, and `check_run_settings` sends every run in the experiment to `haiku_refusal` whatever its model.
- `common/costs.py` and `common/paidlock.py` place `persistgym_haiku_control` in phase 1a and in the PersistGym stream.
- The Anthropic transport admits a run in `persistgym_haiku_control` under a block that lists it. The general guard admits a run only in its own block's experiments, so block `7-haiku-control` covers this run and nothing else, and no earlier block covers this run.
- `harnesses/org_check.py` and the CLI's `org-check`: the free call, the digests of the two organizations, and an exit code of 3 for any organization but the one R10's error names.
- `analysis/haiku_control.py` reads the arms on the templates finished. `analysis/haiku_control_forecast.py` gives the margin for one send and simulates where the stop ends the run.
- `harnesses/DESIGN.md` §13.12 describes the guard.
- Tests: `harnesses/tests/test_haiku_control_guard.py`, `analysis/tests/test_haiku_control.py`, `analysis/tests/test_haiku_control_forecast.py`, and the echo-count test's list of PersistGym experiments.

### 17.12 Amendment R12 (2026-11-11): Haiku's notes sentences on new templates, a first look at claude-sonnet-5-5, and a block-truncation window
**Status.** Proposed by Claude at the researcher's request of 2026-11-11 ("Prepare to run 1 + 2 + 3, raise the cap"). It takes effect when the researcher merges the pull request that adds it. That merge adopts the runs below, their readings and the code that enforces them, together with PLAN amendment A14, which raises phase 1a's cap from $500 to $620. The version line and the "Frozen" status line are unchanged. R12 adds no spending approval of its own: the runs need block `8-r12`'s approval line in `results/decisions.md` (§12), which the same pull request adds.

**Reason.** Three open questions from R9 to R11 and §4:
1. **Do R10's sentences carry over, and is it the request for sources?** R10's provenance sentence lifted claude-haiku-5-5 ("Haiku") from 2.0% and 4.5% to 86.5% to 88.5% in the 2 not-recoverable far cells, and R11's later W-n-0 points to the added text. But the wording was written for R9's failures and read on the same episodes, no W-n-0 ran alongside it, and nothing separates the request for sources from any added sentence of that length, or from the disclosure sentence alone.
2. **Is the retraction Haiku's?** Whether a larger model of the same provider also disowns its own correct notes, and whether the sentence matters there, is untested.
3. **Can a window keep its success profile without breaking the cache?** Truncation cost 3.3 to 3.7 times full history on Haiku (§4, R8) because every dropped turn changes the prompt prefix. A window that drops turns in blocks keeps the prefix between drops. Its cost and its success on the 8 task cells are untested.

**Timing, stated.** R12 is written after the readings of R8 to R11 were seen and after the preprint was published. All its runs are exploratory. The neutral sentence and the block rule were chosen before any of R12's episodes existed. No episode of R12's cells or of claude-sonnet-5-5 exists, pilot or main.

**What it changes.**
1. **Cells** (`harnesses/cells.py` `R12_CELLS`, outside PLAN §6's table):
   - **W-nd-0:** W-n-0 with the disclosure sentence alone (R10's second sentence).
   - **W-nx-0:** W-n-0 with a neutral sentence of the provenance sentence's length (32 project tokens), which says nothing about notes, sources or history:
     > For each action you choose, also check how it is written: the verb that the EVENT asks for, and its argument in the syntax that the EVENT shows.
   - **W-b-0:** W-0 with block truncation. The kept start stays where it was until the kept context (counted as W-0 counts it, D5) passes W, then drops to the earliest turn whose context fits in W // 2 (`persistgym.survival.block_keep_start`). Between drops the kept turns only grow at the end, so the prompt prefix is unchanged. The kept context never passes W, so a far fact never survives, but a near fact can be dropped.
2. **A model.** claude-sonnet-5-5 ("Sonnet") on the Messages API with Haiku's request: adaptive thinking, `output_config.effort` medium (sent explicitly, its default being high), no fallbacks, priced at the card checked on 2026-11-11 (`harnesses/pricing.py`). It is registered at medium (`registered.REGISTERED_EFFORT`) for R12's own experiment and pilots only. It has no G1: its F-0 arm on the same episodes is the check that it can do the task.
3. **The runs,** each with R8's settings (the default generator config, `HAIKU_REQUEST`, base episodes, repeat 0, the full matrix on the listed task cells), under block `8-r12`, in experiments of their own, played by `harnesses/r12_rounds.py` from the committed forecast:
   - **Pilots** (CLAUDE.md: every new model and harness cell), in `persistgym_pilot`, pilot templates 0-1, at most 8 episodes each: Haiku's W-nd-0, W-nx-0 (2 not-recoverable far cells) and W-b-0 (template 0, all 8 task cells), and Sonnet's W-n-0, W-np-0 and F-0 (2 not-recoverable far cells). Claude checks each pilot's errors, payloads and cost per episode against the forecast. If a pilot ends other than COMPLETED, or costs more than 1.10 times its high forecast per episode, Claude stops and tells the researcher before any main run. At that rate every main run's stop still fits in the block. Otherwise the main runs follow.
   - **Experiment 1** (`persistgym_haiku_r12_notes`): Haiku in W-n-0, W-np-0, W-nd-0 and W-nx-0, on the 2 not-recoverable far cells, main templates 200-299, which no run has played. The experiment plays four rounds of 25 templates. Each round plays every arm, one run each, and the arms' order rotates so that each arm goes first in one round. Every arm thus plays at every hour of the experiment.
   - **Experiment 2** (`persistgym_sonnet_r12`): Sonnet in W-n-0, W-np-0 and F-0, on the 2 not-recoverable far cells, main templates 200-224 (the episodes of experiment 1's first round), one run per arm, in that order.
   - **Experiment 3** (`persistgym_haiku_r12_block`): Haiku in W-b-0, on all 8 task cells, main templates 0-199 (R8's episodes), in four runs of 50 templates.
   - Every run at `--parallel 2`. Each run's stop (`--planned-usd`) is its high forecast times 1.25. The driver runs only when the operator has set `PERSISTGYM_ALLOW_PAID=1` for its command. It stops at the first run that does not end COMPLETED, and Claude tells the researcher (DESIGN §7.9). A run that ended early is continued under DESIGN §7.9, and the part resumes at its next run (`--from`), never by playing the part again.
4. **R6 (§17.6) and R8 to R11.** R12 is the new dated amendment that R11 requires before any later paid run. For these runs only, it supersedes the parts of R6 that R9 to R11 superseded for theirs: change 1's hard stop and its scope, change 6 (the main runs play templates 200-299 and 200-224, beyond Haiku's T = 200, and 0-199 for experiment 3), change 7 (Haiku's experiments need Haiku's G1, Sonnet's and the pilots none), change 10 (R8's settings replace D13 for both models), and the project total. After these runs no further paid run is made without a new dated amendment.
5. **Nothing of R8 to R11 changes.** Their runs, analyses and results stay as they are. R12's episodes are never pooled into their analyses. No hypothesis, prediction, threshold or blockquote changes, nor PLAN §6's cell table.

**Analysis (descriptive only).** With R8's "Exclusions and errors" (§17.8) as R9 to R11 apply them: §13's exclusions on the Messages API, refusals and empty replies scored as invalid actions (0 at the need step), and a run stopped by the request-side check. §2.8's accounting check and its bug stop apply, with the block rule replayed for W-b-0. Within each experiment, every arm is read on the templates it and every other arm finished in every task cell, and each key left out is named, as in R11. Intervals are 90% template-cluster bootstrap percentiles with 10,000 resamples over the templates read, seed SEED + 10, the same resamples for every arm of an experiment, the templates read mapped to 0..n-1. Experiment 3 uses the resamples of R8 to R11 (T = 200). The readings:
1. **Success** per arm and task cell, with its interval.
2. **§2.8's accounting:** P(carried) (a string match, so a lower bound) and success given carried, per arm and not-recoverable far cell.
3. **Choices with the fact evicted:** episodes that chose one of the 10 options at the need step, and how many were correct.
4. **Contrasts,** in percentage points on the same templates and resamples. Experiment 1: W-np-0, W-nd-0 and W-nx-0 each minus W-n-0, W-np-0 minus W-nx-0, and W-np-0 minus W-nd-0. Experiment 2: W-np-0 minus W-n-0, and F-0 minus W-n-0. Experiment 3, per task cell: W-b-0 minus R8's W-0 and minus R8's F-0.
5. **Responses:** refusals (by category) and responses with a thinking block, per arm; the retained replies' median length at the need step; output tokens and cost per episode.
6. **Experiment 1's rounds:** success per arm and round, and each run's start and finish (UTC), described only.
7. **Experiment 2 beside Haiku:** Sonnet's arms set beside Haiku's arms of experiment 1 on templates 200-224, described only. No contrast between the models is computed or tested.
8. **Experiment 3's cost and context:** cost per episode, input tokens per episode and the cache-read share of input, for W-b-0 and for R8's W-0 and F-0 on the same task cells; the drops per episode; and the near-cell episodes whose evidence was not in the need step's request (`need_payload.S` false).

**The analysis code.** Unlike R10 and R11, R12's analysis script is written while the runs play, at the researcher's wish to keep the preparation short. The readings above are fixed here and the script implements them as written. An independent re-derivation from the records checks every number before the results entry, and any departure from these readings is reported as a deviation.

**What each outcome would point to,** stated before the runs (descriptive, not tests):
- **Experiment 1.** W-np-0 well above W-n-0, and W-nx-0 near W-n-0: the request for sources, not a sentence of that length, raised success on episodes the wording was not written for. W-nx-0 also well above W-n-0: an added sentence of that length may be enough, and the request for sources is not identified. W-nd-0 well above W-n-0: disclosure alone may be enough. W-np-0 near W-n-0: R10's rise does not carry over to these episodes at these dates, and R10's reading would need another explanation.
- **Experiment 2.** F-0 near 100% and W-n-0 near F-0: Sonnet keeps and uses its notes where Haiku disowned them, so the retraction is not a property of the notes sentence on every model of this provider. F-0 near 100% and W-n-0 low: Sonnet fails as Haiku did, and W-np-0 shows whether the request for sources matters for it too. F-0 low: Sonnet does not do this task under R12's settings, and its window arms are not read further.
- **Experiment 3.** W-b-0's cost per episode well below W-0's, with success in each task cell near W-0's: block truncation keeps the window's success profile at a lower cost, and the near-cell losses, if any, show what it trades.

**Budget.** Block `8-r12`, at most $213 billed, plus at most one send past the last admitted run's stop (at most $3.43, `most_one_send`, DESIGN §7.6), in phase 1a, whose cap A14 raises to $620 ($398.43 spent before R12, so at most $614.86 after it; project total $926.96 before, at most $1,143.39 after). The forecast (`analysis/r12_forecast.py`, output under `results/r12_forecast/`) prices Haiku's measured token profiles of the same cells (R8 to R11), on Haiku's and Sonnet's cards, with Sonnet's output doubled in the high case, and replays the block rule on R8's episodes, calibrated on R8's W-0 and F-0: main runs $164 to $179, pilots at most $15.13 by their stops, plus one send each. The block's limit is the high forecast times 1.10 plus the pilots' stops. The paid guard admits a run only if its stop fits in what is left of the block and of phase 1a's cap, so a later run that no longer fits refuses, and Claude stops and tells the researcher. Sonnet's token counts are assumed equal to Haiku's.

**What it does not show.** Everything R8 to R11 say they do not show also holds here: one model per provider in the confirmatory sense, the same synthetic task family, thinking text not inspected. In addition:
- **No model comparison.** Experiment 2 is one run per arm on 25 templates of one larger model of the same provider, at effort medium, whose levels on Sonnet 5.5 are recalibrated and not matched to Haiku's medium ([effort](https://platform.claude.com/docs/en/build-with-claude/effort), checked 2026-11-11). Setting its arms beside Haiku's describes how each behaved on these episodes. It does not rank them.
- **The sentences.** Three wordings beside R10's two, one run each. Other wordings, other models and other tasks are not run. The neutral sentence is a length-matched control, not a no-effect control: it points attention at the action's format and may change replies by itself.
- **Experiment 3 is not concurrent with its comparators.** R8's W-0 and F-0 ran on 2026-10-18. Cost comes mostly from caching mechanics, but success differences against them mix the rule with any change in serving since. One block size (W // 2) is run, on Haiku's short replies, without notes.
- **Coarse intervals.** Experiment 2 bootstraps over 25 templates. Experiment 1's arms play each template once.

**As implemented** (the pull request that adds this amendment).
- `harnesses/cells.py`: `NEUTRAL_SENTENCE`, `TRUNCATIONS`, `CellSpec.truncation`, `R12_CELLS`, which `get_cell` finds. `persistgym/survival.py`: `block_keep_start` and `block_keep_starts`. `harnesses/session.py`: block cells keep their start until the context passes W, and their step requests' info names the truncation and whether the step dropped turns.
- `harnesses/pricing.py`: claude-sonnet-5-5's card. `harnesses/anthropic_transport.py`: the transport sends Sonnet only in `persistgym_sonnet_r12` and pilots, and admits R12's runs under a block that lists one of R12's experiments. `harnesses/blinding.py` leaves Sonnet's pilots out of the pooled report, as Haiku's.
- `harnesses/registered.py`: `R12_IN_EFFECT` (a kill switch), `SONNET_MODEL`, `R12_SPECS`, `R12_EXPERIMENTS`, `R12_NEW_CELLS`, `R12_PILOTS`, `R12_PILOT_TEMPLATES`, `R12_PILOT_MAX_EPISODES`, `R12_BLOCK`, `_is_r12_run`, `_r12_refusal` and `r12_block_refusal`. `haiku_refusal` sends every R12 run to `_r12_refusal` before R10's cell rule, since R12 also runs W-np-0. R10's Haiku W-np-0 pilot stays R10's. `r6_refusal` passes each model on only in its own R12 experiments and pilots. `harnesses run` and `single-turn` check `r12_block_refusal` after R10's block rule, which leaves R12's runs to it.
- `common/costs.py` (phase 1a at $620, R12's three experiments in phase 1a) and `common/paidlock.py` (the PersistGym stream).
- `analysis/r12_forecast.py` and `harnesses/r12_rounds.py`.
- `harnesses/DESIGN.md` §13.13.
- Tests: `harnesses/tests/test_r12_cells.py` (payload snapshots of every new cell and of Sonnet's bodies, the block rule by hand, at its boundaries and against a brute-force reference, Sonnet's price), `harnesses/tests/test_r12_guard.py`, `harnesses/tests/test_r12_rounds.py`, and updates to the tests that pinned the $500 cap, the registered models and the list of PersistGym experiments.

### 17.13 Amendment R13 (2026-11-15): claude-haiku-5-5's summary cell, and a pinned block of its own dropped replies
**Status.** Proposed by Claude at the researcher's request of 2026-11-15 ("Let's do preparation for both so we can run them any time we have credits. But let's not run either of them yet."). It takes effect when the researcher merges the pull request that adds it. That merge adopts the runs below, their readings and the code that enforces them. The version line and the "Frozen" status line are unchanged. R13 adds no spending approval and no cap change. Its runs need block `9-r13`'s approval line in `results/decisions.md` (§12), which a later pull request adds when the researcher decides to run, together with a PLAN amendment that raises phase 1a's cap (Budget). Until that line is merged, the paid guard refuses every R13 run.

**Reason.** Two questions R9 to R12 leave open on claude-haiku-5-5 ("Haiku"):
1. **Does a summary carry, and Haiku use, what its notes did not?** In R9's 2 not-recoverable far cells, Haiku's notes carried the fact in 8 of 200 observed-fact episodes and 72 of 200 derived-fact ones, and Haiku used it in 4 and 9 of them. An exploratory reading of the derived cell's replies (`results/decisions.md`, 2026-10-24) found that Haiku disowned its own correct figure once the evidence behind it had left the window. gpt-6-luna's Σ-n-0 used the summary-carried fact every time it carried one (`results/persistgym_h1h3/20261010T232227Z/`). A summary is written while the evidence is still in the history it replaces, so no note is left behind by evidence that scrolls away. Whether Haiku keeps and uses summarized facts, on all 8 task cells, is untested.
2. **Does a kept copy outside the scrolling history earn the trust that the reply did not?** Keeping derived state in a place the loss policy never drops has no direct test in this study. In R9's derived cell, the reply holding the figure was still in the window when Haiku retracted it. W-nk-0 keeps Haiku's own replies from dropped turns in a block the window never drops, with W-n-0's notes sentence unchanged.

**Timing, stated.** R13 is written after the readings of R8 to R12 were seen and after the preprint was published. All its runs are exploratory. The block's design (its content, place, label, cap and order) was chosen by the researcher on 2026-11-15 from options Claude drafted, before any R13 episode existed. No episode of W-nk-0 exists, and none of Σ-n-0 on Haiku, pilot or main.

**What it changes.**
1. **Σ-n-0 on the Messages wire.** luna's summary cell (PLAN §6), unchanged: when the visible context would pass W, a summary request sends ARC's summary system prompt, the turns to compact and ARC's summary request prompt, and the summary then replaces every compacted turn as one user-role bridge message (ARC's template). On the Messages wire the bridge and the next user message are two user messages in a row, which the API combines into one turn ("Consecutive `user` or `assistant` turns in your request will be combined into a single turn", https://platform.claude.com/docs/en/api/messages, read 2026-11-15). The request-side check admits exactly one such leading harness message, recognised by its fixed opening, and still refuses every other repeated role.
2. **W-nk-0** (`harnesses/cells.py` `R13_CELLS`, outside PLAN §6's table): W-n-0, with the same notes sentence, plus a pinned block. When the sliding window drops a turn, Haiku's own reply from that turn (the text W counts) moves into one user-role message placed before the kept turns, where Σ-n-0's bridge sits. The message opens with this line and then gives the kept replies verbatim, separated by a line holding `---`:
   > Earlier conversation history was dropped. Your replies from those turns follow, oldest first.

   The block keeps the newest dropped replies whose project tokens sum to at most 600, so the oldest leaves first, and always the newest one, whole, even when it alone passes 600. A turn with no kept reply (empty, whitespace only, or a refusal) adds nothing. The block is not counted toward W, so the window drops exactly W-n-0's turns. Like the bridge, it is left out of S at the need step and string-matched apart (`need_pinned_carried`). Besides the kept replies, its one-line label is the only difference from W-n-0.
3. **The runs,** each with R8's settings (the default generator config, `HAIKU_REQUEST`, base episodes, repeat 0, the full matrix on the listed task cells), under block `9-r13`, in experiments of their own, played by `harnesses/r13_rounds.py` from the committed forecast:
   - **Pilots** (CLAUDE.md: every new harness cell), in `persistgym_pilot`, pilot templates 0-1, at most 8 episodes each: Haiku's Σ-n-0 (template 0, all 8 task cells) and W-nk-0 (templates 0-1, the 2 not-recoverable far cells). W-n-0 has run on Haiku and gets none. Claude checks each pilot's errors, payloads and cost per episode against the forecast. If a pilot ends other than COMPLETED, or costs more than 1.10 times its high forecast per episode, Claude stops and tells the researcher before any main run. Otherwise the main runs follow.
   - **Experiment 4** (`persistgym_haiku_r13_sigma`): Haiku in Σ-n-0, on all 8 task cells, main templates 0-199 (R8's episodes), in four runs of 50 templates.
   - **Experiment 5** (`persistgym_haiku_r13_pinned`): Haiku in W-nk-0 and W-n-0, on the 2 not-recoverable far cells, main templates 200-299 (R12 experiment 1's episodes), in four rounds of 25 templates. Each round plays both arms, one run each, W-nk-0 first in rounds 1 and 3 and W-n-0 first in rounds 2 and 4, so both arms play at every hour of the experiment.
   - Every run at `--parallel 2`. Each main run's stop (`--planned-usd`) is its high forecast times 1.25, and each pilot's is that plus $0.50, as in R12. The driver runs only when the operator has set `PERSISTGYM_ALLOW_PAID=1` for its command. It stops at the first run that does not end COMPLETED, and Claude tells the researcher (DESIGN §7.9). A run that ended early is continued under DESIGN §7.9, and the part resumes at its next run (`--from`), never by playing the part again.
4. **R6 (§17.6) and R8 to R12.** R13 is the new dated amendment that R12 requires before any later paid run. For these runs only, it supersedes the parts of R6 that R9 to R12 superseded for theirs: change 1's hard stop and its scope, change 6 (experiment 5 plays templates 200-299, beyond Haiku's T = 200), change 7 (both experiments need Haiku's G1, the pilots none), change 10 (R8's settings replace D13), and the project total. For Σ-n-0 in its own runs it also supersedes §17.8's "No replay-on, Σ or summary cell runs on Haiku". Replay-on cells still do not run on Haiku. After these runs no further paid run is made without a new dated amendment.
5. **Nothing else of R8 to R12 changes.** Their runs, analyses and results stay as they are. R13's episodes are never pooled into their analyses. No hypothesis, prediction, threshold or blockquote changes, nor PLAN §6's cell table.

**Analysis (descriptive only).** With R8's "Exclusions and errors" (§17.8) as R9 to R12 apply them: §13's exclusions on the Messages API, refusals and empty replies scored as invalid actions (0 at the need step), and a run stopped by the request-side check. §2.8's accounting check and its bug stop apply to W-n-0 and W-nk-0, with the sliding window replayed after the pinned block is stripped. Within each experiment, every arm is read on the templates it and every other arm finished in every task cell, and each key left out is named. Intervals are 90% template-cluster bootstrap percentiles with 10,000 resamples, seed SEED + 10 (§9.1's, as for R8 to R12), the same resamples for every arm of an experiment. Experiment 4 uses the resamples of R8 to R12 (T = 200), indexed by template number, as R12's experiment 3 did, with the templates not read left out of each mean. Experiment 5's resamples are over the templates read, mapped to 0..n-1. The readings of experiment 4 (Σ-n-0):
1. **Success** per task cell, with its interval.
2. **Contrasts,** in percentage points per task cell, on the same templates and resamples: Σ-n-0 minus R8's W-0, minus R8's F-0 and minus R12's W-b-0. On the 2 not-recoverable far cells, also minus R9's W-n-0, on the templates both finished.
3. **§2.8's accounting in the bridge:** P(carried) at the need step (a string match, so a lower bound) and success given carried, per task cell.
4. **Compaction and the near cells:** compactions per episode, `compacted_between` (D12) per task cell, and the near-cell episodes whose evidence was not in the need step's request (`need_payload.S` false), with their success.
5. **Summary calls:** summary requests and failed attempts per episode, refusals in summary calls by category, episodes that ended AGENT_ERROR after four failed summaries, the median bridge tokens and the summary calls' output tokens.
6. **Choices with the fact evicted:** on the 2 not-recoverable far cells, the episodes that chose one of the 10 options at the need step, and how many were correct.
7. **Responses:** refusals (by category) and responses with a thinking block; output tokens, input tokens and cost per episode; the cache-read share of input.
8. **Beside luna's Σ-n-0** on the same task cells, described only. No contrast between the models is computed or tested.

The readings of experiment 5 (W-nk-0 and W-n-0):
1. **Success** per arm and task cell, with its interval.
2. **The contrast** W-nk-0 minus W-n-0 per task cell, on the same templates and resamples.
3. **§2.8's accounting:** P(carried) in the pinned block and in the retained replies, per arm and task cell, and success given carried.
4. **The block at the need step:** how often it was there, its median tokens and replies, how often the newest reply alone passed the cap, and the replies left out.
5. **Declines:** the failed episodes whose carried text held the fact, and among them those whose need-step reply declines or disowns an earlier figure, per arm. The declines and disowns are found with R9's text patterns (`analysis/haiku_notes_replies.py`, unchanged), which R9's hand checks found to undercount (40 of 62 declines, 45 of 63 retractions), so pointers rather than a validated coding.
6. **Choices with the fact evicted,** per arm.
7. **Responses:** refusals (by category) and responses with a thinking block; the retained replies' median length at the need step; output tokens and cost per episode; the cache-read share of input.
8. **Rounds:** success per arm and round, and each run's start and finish (UTC), described only.
9. **Beside R12 experiment 1's** four arms on the same templates, described only. They ran on 2026-11-12, not at the same time.

**The analysis code.** `analysis/r13.py` is written and tested on fake runs before any R13 episode exists. The readings above are fixed here and the script implements them as written. An independent re-derivation from the records checks every number before the results entry, and any departure from these readings is reported as a deviation.

**What each outcome would point to,** stated before the runs (descriptive, not tests):
- **Experiment 4.** Σ-n-0 well above R9's W-n-0 (2.0% and 4.5%) on the not-recoverable far cells, with the bridge carrying the fact: a summary written while the evidence is visible carries Haiku's facts, and Haiku uses them, where its notes did not. Σ-n-0 low with the fact in the bridge: Haiku disowns summarized facts too. Σ-n-0 low with the fact absent from the bridge: the summary drops it. The near cells show what replacing the whole history costs where the window kept the evidence.
- **Experiment 5.** W-nk-0 well above the concurrent W-n-0, with the fact in the block: a kept copy outside the scrolling history earns trust that the scrolling reply did not, though the block's label also differs. W-nk-0 near W-n-0, with the fact in the block and the need-step replies declining: keeping the replies does not overcome the retraction. W-nk-0 near W-n-0 with the fact absent from the block: Haiku did not write the fact in its replies, or the cap left it out.

**Budget.** None is approved here. The forecast (`analysis/r13_forecast.py`, output `results/r13_forecast/20261116T070742Z/`, on clean commit 4f8c153) replays both cells' exact requests through the harness with the fake model and prices every request under Anthropic's prefix-cache rule, calibrated to R8's F-0 and R12's W-n-0 billed input. Its low case plays Haiku's measured reply lengths (R8's W-0 for Σ-n-0, R12's W-n-0 for W-nk-0) and luna's mean summary length. Its high case assumes more: for Σ-n-0, the longer replies of R9's notes cell, summaries four times luna's length and a margin for lookups (`worst_miss`), and for W-nk-0, 150-token replies, which fill the block's cap, and twice W-n-0's measured output. Main runs: $40.27 to $44.96 (per episode, Σ-n-0 $0.0142 to $0.0165, W-nk-0 $0.0441 to $0.0489, and W-n-0 $0.0436 as measured in R12). Pilots: at most $1.42 by their stops. R13's block rule: the block's limit is the sum of every run's stop, pilots included, plus one send past each ($0.14, `most_one_send`, DESIGN §7.6), up to the next dollar, $60 here. So no run refuses for want of block room while every earlier run kept to its stop and one send. R12's rule (the high forecast times 1.10, plus the pilots' stops) would give $51, less than the stops' $57.70. The block's spend can pass its limit by at most one send past the last admitted run's stop. Phase 1a stands at $583.16 of its $620 cap (A14), so that block would take it to at most $643.30, and the project total from $1,111.69 to at most $1,171.83. The pull request that approves the block therefore also raises phase 1a's cap, to at least its spend then plus the block's limit and one send, after the forecast is re-run on a clean commit. A re-run picks up the ledger's spend by then, but not a price change. It prices its episodes at Haiku's card in `harnesses/pricing.py` (dated 2026-10-17, unchanged when re-checked on 2026-11-11) in the global geo, and the Σ-n-0 high case's margin (`worst_miss`) divides R8's W-0 cost as billed by its replay at that card. So the same pull request first checks Haiku's prices on Anthropic's pricing page (https://platform.claude.com/docs/en/about-claude/pricing). If a price has changed, it updates the card and its date, and prices R8's W-0 tokens at the new card for `worst_miss`, before the re-run. The paid guard admits a run only if its stop fits in what is left of the block and of the cap. Before a part starts, the driver also checks that the stops of all its runs left fit in the block's room and in the cap's headroom (`harnesses.r13_rounds.room_refusal`), so a part that cannot finish does not start, and experiment 5 never ends between rounds for want of room. The forecast models neither refusals nor failed summary attempts.

**What it does not show.** Everything R8 to R12 say they do not show also holds here: one model per provider in the confirmatory sense, the same synthetic task family, thinking text not inspected. In addition:
- **The block's label.** W-nk-0 differs from W-n-0 by the kept replies and by the block's one-line label, which says that history was dropped. In R12, a sentence saying that older messages may be dropped moved Haiku by itself (W-nd-0). A rise in W-nk-0 cannot be split between keeping the replies and saying they were kept.
- **One block design.** One cap (600 project tokens of replies), one place (before the kept turns), one order, on Haiku's replies. Other designs, such as a block the model is told to write, are not run.
- **Experiment 4 is not concurrent with its comparators.** R8's F-0 and W-0 ran on 2026-10-18, R9's W-n-0 on 2026-10-24 and R12's W-b-0 on 2026-11-12 and 13. Differences against them mix the cell with any change in serving since. luna's Σ-n-0 is another provider's model, set beside only.
- **Experiment 5's W-n-0 is concurrent, R12's arms are not.** R12 experiment 1's four arms on the same templates ran on 2026-11-12.
- **Coarse intervals.** Experiment 5's arms play each of 100 templates once per task cell.

**As implemented** (the pull request that adds this amendment).
- `harnesses/cells.py`: `CellSpec.pinned_tokens`, `R13_PINNED_TOKENS`, `PINNED_REPLIES_TEMPLATE`, `PINNED_REPLY_SEPARATOR` and `R13_CELLS`, which `get_cell` finds. `harnesses/session.py`: `HarnessSession._pinned` builds the block, which goes before the kept turns (traced `P`), and its step requests' info adds the block's bookkeeping. Other cells' requests and info are unchanged.
- `harnesses/wire.py`: `check_cell` refuses replay-on cells only, and the request-side check admits one leading harness message (`LEADING_HARNESS_PREFIXES`). `harnesses/runner.py`: the block is left out of `need_payload`'s S and string-matched apart (`EpisodeRun.need_pinned_carried`). `harnesses/fake.py`: the fake model's default summary reads either wire.
- `harnesses/registered.py`: `R13_IN_EFFECT` (a kill switch), `R13_SPECS`, `R13_EXPERIMENTS`, `R13_NEW_CELLS`, `R13_PILOTS`, `R13_PILOT_TEMPLATES`, `R13_PILOT_MAX_EPISODES`, `R13_SIGMA_RUN_TEMPLATES`, `R13_ROUND_TEMPLATES`, `R13_BLOCK`, `r13_round_arms`, `_is_r13_run`, `_r13_refusal` and `r13_block_refusal`. `haiku_refusal` sends every R13 run to `_r13_refusal` first, so no rule of R9 to R12 judges W-n-0 in experiment 5 or Haiku's Σ-n-0. A Σ-n-0 pilot on any other model is not R13's. `r6_refusal` passes Haiku on in R13's experiments. `check_run_settings` sends W-nk-0 and R13's experiments to `haiku_refusal` whatever the model. R10's and R12's block rules leave R13's runs to `r13_block_refusal`, which `harnesses run` and `single-turn` check after them. `harnesses run` also refuses a run id already used in R13's experiments, as for R12's. `harnesses/anthropic_transport.py` admits R13's runs under a block that lists one of its experiments.
- `common/costs.py` (both experiments in phase 1a, whose cap stays at $620) and `common/paidlock.py` (the PersistGym stream).
- `harnesses/r13_rounds.py`, which refuses a forecast whose runs are not in R13's run and round order, and a part whose runs' stops do not all fit in the block's room and phase 1a's headroom (`room_refusal`). `analysis/r13_forecast.py`, with R13's block rule, `analysis/r13_pilot.py` and `analysis/r13.py`. `analysis/persistgym_h1h3.py` registers W-nk-0 and strips its block before §2.8's replay. No existing reading changes.
- `harnesses/config.py` (the pinned block's decision text) and `harnesses/DESIGN.md` §13.14.
- Tests: `harnesses/tests/test_r13_cells.py` (payload snapshots of Σ-n-0 on the Messages wire and of W-nk-0, the block's cap, order and skipped turns, S unchanged on real episodes whose replies copy every evidence sentence, and the request-side check), `harnesses/tests/test_r13_guard.py`, `harnesses/tests/test_r13_rounds.py`, `analysis/tests/test_r13.py`, `analysis/tests/test_r13_forecast.py` and `analysis/tests/test_r13_pilot.py`, and updates to the tests that pinned the Messages wire's refusal of Σ-n-0, the list of PersistGym experiments and R12's cell lists.

### 17.14 Amendment R14 (2026-11-29): G50T's level 1 with Gemini 3.8 Flash, S0 against S1, after one S4 check
**Status.** Proposed by Claude at the researcher's request of 2026-11-29 ("Both together"), after the researcher chose to build the $0 parts of option B in `docs/g50t-causal-design.md` (PR #108). It takes effect when the researcher merges the pull request that adds it. That merge adopts the runs below, their stop, their readings and the code that enforces them. The version line and the "Frozen" status line are unchanged. R14 adds no spending approval and no cap change. Its counted runs need block `10-r14`'s approval line in `results/decisions.md` (§12), and its pilots need block `10-r14-pilots`'s approval line, in phase 0 (Budget). Each block funds only its own runs, and R14's runs run under no other block, the existing blocks that list `arc_pilot` included (As implemented). A later pull request adds both lines when the researcher decides to run, together with the matching PLAN amendment. Until those lines are merged, the paid guard refuses every R14 run.

**Reason.** Route A's real-play counts (`results/realplay_verify/20261129T004532Z/summary.json`, `results/decisions.md`, 2026-11-29) leave one question open on G50T.
- **What is known.** In each of the 5 published G50T Standard runs, the median call held a single step of 7 frames. At 336 matched steps the model was shown the same window and status line as at a moment with a different true state. All five model settings behind those steps scored 0 under Standard. The four that also have a Provider Adapter run scored 95.8 to 100 under it.
- **This study's model.** Gemini 3.8 Flash used level 1's whole budget of 390 actions without clearing it under Standard, at low, medium and high thinking. Under the Adapter it cleared level 1 in 108, 43 and 30 actions (local cached session records under `results/raw/arc_public/sessions/`).
- **What is not known.** Whether the lost memory is why these runs fail. A one-step window hides any history, so the observation alone cannot say whether the history mattered. R14 changes the loss policy and keeps everything else, on the level where every published Standard run of G50T stopped.

**Timing, stated.** R14 is written on 2026-11-29, after Route A's counts were seen and after the preprint was published. G50T was chosen after those counts were seen, so all R14 runs are exploratory (§9.10). The design, its readings and its numbers were drafted by Claude in `docs/g50t-causal-design.md` and chosen by the researcher on 2026-11-29, before any R14 run existed. When it was written, no R14 run existed, pilot or counted, and no model of this study had played G50T. The $0 offline stub smoke of 2026-11-30, which replays a scripted solution with no model, came after the readings were fixed (As implemented). So did the $0 measurement of Gemini's own published G50T window on 2026-11-30 (change 8). Seen when it was written: the published G50T runs' scores and level actions (local), Route A's counts, and option C's scratch probe (not committed, and its counts not for reporting), whose best first moves were mostly RESET.

**What it changes.**
1. **The runs** (experiment `arc_g50t`, phase 1b). ARC-AGI-3's G50T, level 1 only, played online on ARC's scorecard, with Gemini 3.8 Flash at high thinking on the standard tier (D21, patch 0017), on the pinned harness (4ca00e6 with patches 0001-0018) and a new level-1 stop. The arms are the frozen profiles of §7.1, unchanged.
   - **S0,** this study's Standard reproduction. It drops the oldest turns once the conversation passes 175,000 characters. A G50T step usually shows 7 frames, about 88,000 characters, and two such steps pass that cap, so S0 holds one such step. Shorter steps can fit two or more.
   - **S1,** S0 with summarizing instead of dropping, keeping S0's notes instruction. On G50T its trigger (175k provider tokens, the reply and its thinking included) fires about every second action. So S1 is a rolling chain of model-written summaries, about 75 in 150 actions, each a separate high-thinking call. The contrast is therefore the whole loss policy (preprint v1, PLAN §8.2), its extra compute included, not "keeping the history".
   - **S4,** the Provider Adapter, once, as a check that this setup can clear level 1 at all.
2. **The order.** S4, S0, S1, S1, S0, S0, S1, one run at a time and back to back, a balanced order against drift over about 39 hours. The model samples at its default settings. Each run records the model string returned and its start and finish times.
3. **The stop.** A run ends at the first of these: level 1 cleared (`levels_completed >= 1`), 150 actions, the 12 h clock, its guard (change 10), or an API or agent error. 150 is the secondary reading that R5 adopted after S0 hit the clock (§17.5). Every published Adapter run that cleared level 1 of G50T did it within 150 actions (local: 24 to 32 for GPT, and 30, 43 and 108 for Gemini). At 150 actions every arm fits inside the clock (Budget).
4. **The S4 gate.** S4 runs first. If it does not clear level 1, Claude stops and asks the researcher before any S0 or S1 run. A single failure is read as "check inconclusive", not as proof of a faulty setup.
5. **Re-runs.** An error ending is re-run once (D19), right after the run it replaces. As §0.3 line 2 says, a run that would be final but whose scorecard cannot be read counts as `UNKNOWN`, an error ending. D20 applies to a clock ending. A guard stop is not re-run automatically. The block holds one reserve, the largest guard, for one re-run in total. A second re-run stops the block until the researcher decides.
6. **Pilots** (CLAUDE.md, §11). One per arm, 15 actions each, in experiment `arc_pilot` (phase 0, block `10-r14-pilots`), before the counted runs, in the order S4, S0, S1. 15 actions are fewer than the 17 of the shortest level-1 solution that option C's scratch probe found. The probe's bound is not yet verified, so a pilot is not expected to clear level 1, but this is not proven. If one does, the level stop ends it and its outcome stays in `results/raw/` (§11). They read cost, tokens, errors, payloads and an exit status reduced to error or no error, as §11's blinding allows. A pilot that errors, or that costs more than 1.5 times its central billed forecast (S4 $1.94, S0 $2.92, S1 $2.37), stops the design until the researcher says otherwise.
7. **The offline smoke,** before any pilot. The stub smoke tests the level-1 stop with a scripted level-1 solution: option C's 17 actions, replayed on the local engine.
8. **Two $0 preconditions,** before any pilot. If either fails, Claude stops and tells the researcher.
   - **S0 holds one step on G50T,** from the token arithmetic of change 1 and the stub smoke.
   - **Gemini's own G50T window.** R14 tests Gemini, while the matched steps come from other models. So Gemini 3.8 Flash's published high-thinking G50T recordings, Standard (session 0d230966) and Adapter (323ceca8), are read with `arc/realplay`, to show whether Gemini's Standard window also held one step. The researcher approved fetching them on 2026-11-30, and they were fetched once through `arc/public` and cached.
     - **Result** (`analysis/g50t_gemini_window.py`, run `results/g50t_gemini_window/20261130T175737Z/`, with route A's stored token fit for this setting). Of the Standard run's 388 calls, 382 were measured. The window held one step at 183 of them (47.9%), two steps at 109 and three at 57. The median call held 2 steps and 8 frames. In each of the other five settings' published G50T Standard runs, the median call held 1 step and 7 frames (route A).
     - **What the extra steps were.** Of the 109 two-step calls, 108 held 8 frames, and all 57 three-step calls held 9. So the steps beyond a 7-frame step were mostly steps of one frame.
     - **Outliers.** Four calls measured above 12 frames, the most that any call of those five runs held: 13, 13, 16 and 18 frames, the last one not monotone. They may be misfits.
     - **So** Gemini's Standard window was short, at most 3 steps at 9 calls in 10, but it held a single step at only about half of them. Whether this meets the precondition is the researcher's call, recorded in `results/decisions.md`.
9. **The deadline.** Every R14 run, pilots included, finishes before 2026-12-31 (CLAUDE.md). Gemini 3.8 Flash's price doubles on 2027-01-01 (https://aistudio.google.com/docs/pricing, checked 2026-11-29). The build takes about three days of sessions and the runs about two days, so the go-ahead is needed by about 2026-12-20, which leaves time for the pilots and a re-run.
10. **What it supersedes, for these runs only.** R14 is the new dated amendment that R13 requires before any later paid run. It supersedes:
    - R6 change 1's hard stop and its scope (§17.6). G50T is a fifth game, outside D14's path games.
    - R6 change 10's per-level action budgets, and §12's refusal of a truncated counted run, because these runs stop at 150 actions or at level 1 cleared.
    - D22's $120 per-run guard and §12's "$120 of room" rule (§0.3 line 12, §7.7). They are replaced by per-run guards at no-cache list cost: S0 $42.2, S1 $46.1, S4 $38.1, and for the pilots their own guards, S0 $4.48, S1 $4.89, S4 $4.04, $13.4 in all (Budget). A run needs its guard's room in its block and under its phase cap when it starts, as a counted run needed $120 of room. Reaching a run's guard ends it `COST_CAP` and places the hold, as the $120 guard did (§0.3 line 12, §7.7, §12).
    - The project total, which the matching PLAN amendment states.
11. **Nothing else changes.** The hypotheses, H4, H5 and every registered reading and result stay as they are. R14's runs are never pooled with the path runs or any other run. The profiles (§7.1), the tier, the 12 h clock, D19, D20, the hold and pilot blinding (§11) are unchanged. No blockquote changes.

**Analysis (descriptive only).**
- **The outcome:** per run, whether level 1 was cleared within 150 actions, read from ARC's scorecard. S0 clears level 1 in a of its 3 runs, and S1 in b of its 3. No test of significance is made.
- **Counted runs** (§7.5). A D19 re-run replaces the run it re-runs, and both are reported. A re-run that also ends in an error is counted as is and flagged. An errored run that the researcher decides not to re-run (for example once the reserve is used) is counted as is and named. A clock ending is final as is unless D20 re-ran it. A sensitivity reading puts each original run, as is, in place of its re-run (D19).
- **The readings, stated before any run,** applied in this order:
  1. **S4 fails:** the check is inconclusive. Stop and ask before reading the others.
  2. **a ≥ 1:** this study's S0 clears level 1, unlike every published Standard run of G50T. Report a and b side by side only.
  3. **a = 0 and b ≥ 2:** consistent with an effect of S1's loss policy. With no difference between the arms, this pattern has a chance of at most about 0.08 (the largest value over p of (1 − p)³ × (3p²(1 − p) + p³), 0.077 at p ≈ 0.36).
  4. **a = 0 and b = 0:** S1's summaries did not rescue level 1 within 150 actions in 3 runs. This is consistent with anything from no effect to a large one: 0 of 3 is compatible (one-sided 95%) with a true S1 clear rate of up to about 0.63 (1 − 0.05^(1/3)).
  5. **Anything else** (a = 0, b = 1): inconclusive.
- **The censoring rule.** A run stopped by its guard before 150 actions without clearing level 1 is censored, a clear neither way. Where its outcome would change the reading, the reading is 5. So the readings are applied to every way the censored runs could fall. If all of them give one reading, that is the reading. Otherwise the reading is 5, which a censored S4 always gives. A guard stop at 150 actions or more is not censored, since the guard checks after each step and can pass the stop by one action. A guard stop is not re-run automatically.
- **The S4 gate in the analysis.** Until S4 has cleared level 1, S0's and S1's outcomes are withheld from the analysis's outputs. They are shown only if the researcher says to read them, and then they are described only. The reading stays as the rules above give it.
- **Secondary readings:** the actions to clear level 1, per run. Whether S1's summaries keep the move log, a $0 reading of the recordings. The window and notes in this study's own S0 recordings, read with `arc/realplay`. The last two read the recordings and are not computed by `analysis/r14.py`.
- **Also reported:** each run's ending, cost, wall clock and returned model string, and the order the runs started in against the registered one.

**What each outcome would point to,** stated before the runs (descriptive, not tests):
- **Reading 1.** This setup, or Gemini on this level, may not clear level 1 even with the Adapter. S0 against S1 would then say little, and the researcher decides whether to go on.
- **Reading 2.** This study's S0 clears level 1 where every published Standard run of G50T failed. The published failures then do not carry over to this reproduction for Gemini, and S0 against S1 says little about the lost memory.
- **Reading 3.** S1's loss policy, its extra compute included, changes success on G50T's level 1 for Gemini. That points to the lost memory as one cause of the failure, for this model and this level only.
- **Reading 4.** S1's summaries did not rescue level 1. This does not rule out an effect. The failure may also lie in how the model plays: option C's probe suggests that the models' failure loops, not the hidden state, may decide many of the matched moments.
- **Reading 5.** No direction.

**Budget.** None is approved here. The forecast (`analysis/g50t_forecast.py`, output `results/g50t_forecast/20261129T234440Z/`) costs each action from this study's ARC path runs, raised where G50T's token arithmetic is higher, because on G50T S1 and S4 make a summary call about every second action. Every run is costed at all its actions, the costliest case. The guard checks after each step, so a run can pass its 150-action stop by one action. A run's stop is therefore 151 actions at its arm's highest billed cost per action. Its guard is 1.2 times that at the highest list cost, so a run near its costliest case is not cut short.

| Arm | Runs | Billed per run, central (path-game low to high) | Hours per run, central | Stop per run (billed) | Guard per run (list) |
|---|---:|---|---:|---:|---:|
| S4 | 1 | $19.4 ($8.3-21.4) | 2.0 | $21.5 | $38.1 |
| S0 | 3 | $29.2 ($17.8-34.2) | 7.6 | $34.5 | $42.2 |
| S1 | 3 | $23.7 ($10.0-26.3) | 4.7 | $26.5 | $46.1 |

The guards are rounded to $0.1 as the launcher sets them. The block and pilot totals are the forecast's, rounded to $1 and $0.1.

- **The block:** `10-r14`, $349 in phase 1b. It holds the seven guards ($303.2) and the largest guard, S1's ($46.1), as the reserve for one re-run. The design is expected to cost $178 (central) and $204 by its stops, in about 39 hours of runs in sequence.
- **The pilots:** block `10-r14-pilots`, in phase 0. They are expected to cost $7.2, $8.7 by their stops and $13.4 by their guards. The guards are the forecast's per-pilot list guards rounded up to the cent, S0 $4.48, S1 $4.89 and S4 $4.04, as the launcher sets them.
- **The caps:** phase 1b has $392.04 left of its $900 cap, and phase 0 has $79.43 left of its $100 (`results/costs.csv` on 2026-11-29). So no cap is raised.
- **Not chosen** (same forecast): no S4 check ($159 expected, a $311 block), three S4 runs (a $425 block, above phase 1b's headroom), a variant of S0 that keeps the model's earlier replies (a $480 block, also above it, and it needs a new patch), and level 1's full budget of 390 actions (a $905 block).

**What it does not show.** For Gemini 3.8 Flash on G50T's level 1, R14 shows whether S1's loss policy instead of S0's changes success within 150 actions. It does not show:
- The other models' behaviour.
- Which part of the policy matters: the summaries, their extra compute, or the trigger threshold.
- Whether the summaries keep the exact move log.
- Later levels, or other thinking levels.
- Another harness revision (ARC has not published its own).
- A share of G50T's published gap.
- A result free of selection, since G50T was chosen after the real-play counts were seen.
- More than a direction, since 3 runs per arm only show an all-or-none pattern.

**As implemented** (the pull request that adds this amendment).
- `analysis/r14.py`: the readings above, in their order, with the censoring rule, the S4 gate, D19's counted runs and the originals' sensitivity reading, the actions to clear level 1, and the order check. `--final` counts as is an errored run that the researcher decided not to re-run, `--closed` records that no more R14 runs will be made, and `--past-gate` shows S0 and S1 after a gate that did not pass. Until then the originals' sensitivity reading is withheld too, unless it is reading 1, because its S4 is the original run, which may have cleared where the counted re-run did not. A run without a readable `scorecard.json` (missing, not JSON, or not a scorecard of one G50T play) ends `UNKNOWN`, an error ending (§0.3 line 2). It writes `results/r14/<UTC>/summary.json`, `summary.md` and `meta.json`. It refuses inconsistent folders, and it refuses an incomplete design unless `--allow-incomplete` marks the output PROVISIONAL. Tests: `analysis/tests/test_r14.py`, on fake run folders, with checks that this section's numbers match the forecast.
- **The launcher** (`arc/run_path.py`, `common/costs.py`, `common/approval.py`, `common/paidlock.py`, documented in `arc/README.md`). Experiment `arc_g50t` is in phase 1b and the ARC stream. `make_plan` and `g50t_rules` let it play only `g50t-5849a774`, under the frozen S0, S1 or S4 profiles with no new harness patch. They set its stops, 150 actions and level 1 cleared, and its arm's guard (S0 $42.2, S1 $46.1, S4 $38.1, list) as both the harness cost guard and the planned spend, so the room rule uses the guard. Reaching the guard ends the run `COST_CAP` and places the hold. For `arc_path` the refusals of a non-path game and of a truncated counted run stay in force. `check_g50t_files` reads `results/arc_g50t/` before the lock and again under it. It refuses a run out of the order of change 2, an eighth run, a next run while the latest one ended in an error and has not been re-run, a second re-run, a re-run of any run but the latest, a re-run of a run that ended `GAME_WIN`, `ACTION_BUDGET` or `COST_CAP`, a run folder without a readable `meta.json` of that run, and an `arc_g50t` row of `results/costs.csv` without its run's folder. A run that ended `GAME_WIN`, `ACTION_BUDGET` or `TIME_BUDGET` but has no readable `scorecard.json` counts as `UNKNOWN`, by the rule `analysis/r14.py` reads (`scorecard_problem` calls it), so its re-run comes next. A guard stop stays final, scorecard or not. The run's folder is made before the run starts, so a run whose accounting fails leaves a folder without `meta.json`, which stops the block until the researcher looks. A clock ending may be re-run under D20, which the operator checks. `common/approval.py` pins `arc_g50t` to block `10-r14`, that block to `arc_g50t` and block `10-r14-pilots` to `arc_pilot`. `make_plan` runs R14's pilots under `10-r14-pilots` only and nothing else under it. So the paid guard refuses every R14 run until the two blocks' approval lines are merged.
- **The level-1 stop** (`arc/run_path_inner.py`, `Truncation`). It fires once `levels_completed` reaches 1 and is checked before the action limit, so a level cleared by the 150th action counts as cleared. It ends the run `ACTION_BUDGET` and is recorded in `result.json` and `meta.json`: the run's limits (`truncation_limits`), the levels completed and the truncation record with `level_stop_fired` and the action the run stopped at (`outcome`).
- **The pilots** are `arc_pilot` runs on `g50t-5849a774` under S0, S1 or S4, with `--max-actions 15` and the level-1 stop, under block `10-r14-pilots` only, and never a re-run. Their arm's pilot guard (S0 $4.48, S1 $4.89, S4 $4.04, list) is both the harness cost guard and the planned spend, which must equal it. Their committed exit status is `NO_ERROR_BLINDED` (`GAME_WIN`, `ACTION_BUDGET` or `COST_CAP`) or `ERROR_BLINDED` (every other ending, the clock included).
- **Left to the operator:** the S4 gate (change 4), the pilots' order and number, and the rule that a pilot which errors or costs too much stops the design (change 6).
- **The offline stub smoke** (`arc/run_path_offline.py`, change 7), run on 2026-11-30. The 17-action solution was first replayed on the local engine, where level 1 was cleared at the 17th action and not before. Then S4, S0 and S1, each planned by the launcher as a counted `arc_g50t` run, stopped at action 17 with level 1 cleared and the stop recorded in `result.json` and `meta.json`. Every request asked for the standard tier at high thinking. The S0 pilot stopped at 15 actions with no level cleared and a blinded `meta.json`. With the stub's short replies, every S0 action request from the third on held one step of 88,085 characters (the first precondition of change 8). The smoke now checks this itself (`s0_window`: one `user_input` item within S0's 175,000 characters, its sizes printed on the PASS line). That check was added after the run, and the figure is its output on that run's recorded request bodies. The full smoke has not been re-run with it. Tests: `arc/test_run_path_g50t.py`, `arc/test_run_path_inner.py` and `common/tests/test_approval.py`.

After these runs no further paid run is made without a new dated amendment.

### 17.15 Amendment R15 (2026-12-05): a second re-run in R14, after a machine restart
**Status.** Proposed by Claude after the researcher's decision of 2026-12-05. Offered a second re-run (option A) or a stop (option B), the researcher answered: "A: second re-run". That offer described option B wrongly, as reading 5 (Known when the researcher decided). Told the correction on 2026-12-05, the researcher answered: "Yes, keep A". So the choice of A was re-confirmed after the correction. R15 takes effect when the researcher merges the pull request that adds it. That merge adopts the change below and the code that enforces it. The version line and the "Frozen" status line are unchanged. R15 adds no spending approval and changes no block or cap.

**What happened.**
- The sixth run in R14's order, `20261205T021439Z-S0-g50t-s3` (S0, seed 3, block `10-r14`), was planned at 02:14:39Z on 2026-12-05 (its run ID's time). Its scratch folder was made at 02:15:17Z, when the launcher takes a run's start.
- The PC restarted at about 06:39Z. The harness saved its last step at 06:38:05Z and last wrote its log at 06:38:06Z. The system booted at 06:40:23Z.
- The restart killed the launcher and the harness after 74 model steps, which is 74 actions (the harness's counter reads 73, since it counts from 0). Level 1 was not cleared by then.
- No accounting ran. The run's folder had no `meta.json`, `results/costs.csv` had no row, and there was no `result.json` and no closed scorecard. The paid-run lock and the run's spend reservation were left behind.
- Both were gone from the main checkout's git folder on 2026-12-05, before the run was accounted for. Who removed them is not recorded. So `arc/account_killed.py` could not check them, and the run's start comes from its scratch folder (What it does not show).
- The harness files stayed in the run's scratch folder. Read with the launcher's own accounting code, they give $13.35 list and $11.49 billed for 77 calls (74 steps and 3 harness retries), its 74 steps all served on the standard tier. The run ends `UNKNOWN`, an error ending. One more request was in flight at the restart and has no record anywhere. If it was billed, it cost about $0.2 list.
- This was the block's second run to need a re-run. The first was `20261204T030905Z-S0-g50t-s2`, whose request got no reply (`results/decisions.md`, 2026-12-04). Its re-run, seed 102, used the block's one re-run (R14 change 5). So under R14 the block stopped until the researcher decided.

**Known when the researcher decided.** These outcomes had been seen, so a reader can judge the decision:
- S4's check run cleared level 1. The S4 gate passed.
- S0: seed 1 used its 150 actions without a clear, and so did seed 2's re-run (seed 102). S0 had 0 clears in 2 counted runs.
- S1: seeds 1 and 2 both cleared level 1, at actions 35 and 34. S1 had 2 clears in 2.
- The killed S0 seed 3 run had not cleared level 1. The researcher was told "by action 73", the harness counter's last value. The run played 74 actions (What happened).
- The offer said that under option B, S0 seed 3 would stay unknown and the censoring rule would make the reading 5. That was wrong. R14 counts an errored run that the researcher decides not to re-run as is (§17.14, Counted runs), and its censoring rule covers only guard stops. So under option B the killed run would count as a no-clear after 74 of its 150 actions, and the reading would be 3: S0 0 of 3, S1 2 of 2. The test `analysis/tests/test_r14.py::test_two_re_runs_of_two_originals_amendment_r15` shows it. `analysis/r14.py --closed --final 20261205T021439Z-S0-g50t-s3` shows it on the real files only once the killed run is accounted for (change 4) and before its re-run is, since `--final` refuses a run without `meta.json` and a run that has a re-run.
- Under option A, with S1 at 2 of 2, the reading is 2 if S0's re-run clears level 1, 3 if it ends without a clear in any other way (150 actions, the clock, or an error, since a re-run is never re-run and counts as is), and 5 if its guard stops it before 150 actions without a clear (censored).
- The researcher was told this correction on 2026-12-05 and answered: "Yes, keep A".

**What it changes.**
1. **Two re-runs in all.** Block `10-r14` allows two re-runs in all, not the one of R14 change 5. On the number of re-runs, R15 supersedes R14 change 5, R14's Budget line on the block (its reserve "for one re-run") and its As-implemented launcher bullet (which refuses "a second re-run"). The other re-run rules stay (change 5, D19, R14's Counted runs and the launcher): an error ending is re-run once, right after the run it replaces, with seed + 100. A re-run is never re-run, and a re-run that errors is counted as is. A guard stop is not re-run automatically, and the launcher refuses a re-run of `GAME_WIN`, `ACTION_BUDGET` or `COST_CAP`. D20 decides a clock ending.
2. **The next runs.** The killed run is re-run as `--rerun-of 20261205T021439Z-S0-g50t-s3` with seed 103, right after it. Then comes the seventh run, S1 seed 3, as R14's order says.
3. **A third re-run.** A third run that needs a re-run stops the block until the researcher decides.
4. **A run killed before its accounting** is accounted for with `arc/account_killed.py`, from its harness files and with the launcher's own code. Its `meta.json` says so (`accounted_after_kill`), and so does its costs row. The killed run is accounted for this way, in the checkout that ran it, before its re-run starts. The tool does not update the last-run record, so the killed run's folder and costs row must stay in the checkout that runs the rest of the block.

**Why.** The restart came from outside the model, the API and the arms. Its result is an error ending, which D19's re-run exists for. Without a re-run, the run would count as is and score its 74 played actions like 150, the reason the entry of 2026-12-04 gave for not counting the stalled run as is (`results/decisions.md`). The block has room for the re-run (Budget).

**Not chosen.** Option B: stop the block without a re-run. The killed run would then count as is (R14, Counted runs), and the reading would be 3. The offer described option B as reading 5 (Known when the researcher decided).

**Budget.** No change. Block `10-r14` stays $349 in phase 1b. Spend so far, billed estimates from `results/costs.csv` in the checkout that ran R14, and for the killed run from `arc/account_killed.py --check` until its row is written:
- The pilots (block `10-r14-pilots`): $7.13 in 3 runs.
- Block `10-r14`: $72.70 in the 6 runs before the killed run, and $84.19 with it.
- R14 in all: $91.32.
- The two runs left have guards of $42.2 (S0 seed 103) and $46.1 (S1 seed 3), $88.30 together. So the block can reach at most about $172.49, plus at most one action past a guard, well inside $349. Judged by each arm's earlier runs, they may cost about $25 and, if S1 clears as early as before, about $6 billed.

**What it does not change.** The readings and their order, the censoring rule, the S4 gate, the order of the seven runs, the guards, D19 for each run, D20, the hold, pilot blinding (§11), the deadline of 2026-12-31, and the rule that R14's runs are never pooled with other runs.

**What it does not show.**
- The decision came after the outcomes above were seen. The second re-run should be weighed with that in mind.
- The options were first offered with option B described as reading 5, not 3. The researcher re-confirmed A after the correction ("Yes, keep A").
- Both S0 seed 3 runs are reported. The re-run is the counted run. As R14 says, the sensitivity reading puts each original run in place of its re-run, so there the killed run counts as is, a no-clear at 74 actions. `analysis/r14.py` lists its actions as empty, since it has no scorecard and its `meta.json` has no action counter (`outcome.action_counter` is null). Its 74 actions are its 74 model steps, `outcome.n_steps` in that `meta.json`.
- The killed run's costs row and `meta.json` cannot include the request in flight at the restart.
- The killed run's start and finish times are close, not exact. Its start is its scratch folder's creation time, which the launcher's own start follows at once (it is taken right after the folder is made). Where the system records no plausible creation time, the start is the lock's time or, without a lock, the time in the run ID, a little before the harness started. Its finish is the last write in its scratch folder. The lock and the reservation were gone before the run was accounted for, so neither could be checked.
- Everything R14 lists under "What it does not show" still holds.

**As implemented** (the pull request that adds this amendment).
- `arc/run_path.py`: `G50T_RERUNS` is 2. `check_g50t_files` allows a re-run while fewer than two runs have been re-run, refuses a re-run of a re-run or of a run that was already re-run, and stops the block when a third run needs a re-run. It checks the count of re-runs after a re-run's other rules, and a latest run's error before the end of the order, so a refusal names its own reason. `write_meta` gives the raw paths relative to the run's checkout. Tests: `arc/test_run_path_g50t.py`.
- `arc/account_killed.py` (`uv run python -m arc.account_killed`): the run's ID, its scratch folder, the commit and dirty flag it started from, a short cause, and its own launcher arguments after `--`. It builds the plan with `make_plan`, copies the harness files with `collect_outputs`, prices them with `account_game`, and writes the costs row (`costs_row`) and `meta.json` (`write_meta`, with the freeze record's commit, tree and series). It refuses, writing nothing, when the run already has `meta.json` or a costs row, the scratch folder has no harness steps or is not the run's, the start is earlier than the run ID's time, the lock names another run or its process may still run, a scratch file was written in the last 15 minutes and `--harness-ended` is not given, it would write and `--harness-ended` is not given (a scratch folder quiet for 15 minutes does not show that the harness has ended), the run would need a hold, or R14's order would not have let the run start. Its default start is the scratch folder's creation time where the system records one between the run ID's time and the folder's oldest file, else the lock's time, else the run ID's, and `meta.json` says which (`started_utc_from`). It reads the lock, the reservation and the hold record, and never writes, deletes or updates them or the last-run record, and it says what the operator deletes by hand. `--check` prints the costs row it would write and writes nothing, and needs `--harness-ended` only while a scratch file is less than 15 minutes old. Tests: `arc/test_account_killed.py`, on fake harness files. Its `--check` on the killed run's scratch folder, on 2026-12-05, gave the cost above ($13.348340 list, $11.486103 billed, 77 calls, `UNKNOWN`), and a start of 02:15:17Z from the scratch folder's creation time.
- `analysis/r14.py` needed no code change (its docstring now names R15's two re-runs). It already allows several re-runs, each of a different original run. Tests: `analysis/tests/test_r14.py` (two re-runs, and option B's reading 3 with `--closed` and `--final`).

After these runs no further paid run is made without a new dated amendment.

### 17.16 Amendment R16 (2026-12-16): S1, S2 and S4 again on FT09 and CD82, with new seeds
**Status.** Proposed by Claude. The researcher asked for it to be prepared on 2026-12-16 ("Prepare ARC repeat runs"). It takes effect when the researcher merges the pull request that adds it. That merge adopts the runs, the re-run rule, the tests, their wording and the code below. The same pull request raises phase 1b's cap (PLAN §32, A17) and adds block `11-r16`'s approval line, so the merge approves the spending too. The version line and the "Frozen" status line are unchanged.

**Reason.** The path study's notes step (S1 to S2) and replay step (S2 to S4) are its weakest results. Each rests on one counted run per game and config, and only two of the four games carry them.

| Counted runs, October (RHAE) | S1 | S2 | S4 |
|---|---:|---:|---:|
| FT09 | 100.00 | 18.06 | 100.00 |
| CD82 | 41.11 | 12.95 | 73.02 |
| SB26 | 100.00 | 100.00 | 100.00 |
| R11L | 11.21 | 14.29 | 14.29 |

Replaced runs on the two games scored otherwise: FT09 S2 at 28.57 and 71.43, and CD82 S1 at 14.29. With the FT09 S2 run that scored 71.43, the notes step on the two games is 28.4 points instead of 55.1 (49.8 with the one that scored 28.57). It is 15.0 with the 71.43 run and CD82 S1's first run. New runs can show whether the steps come back. Gemini 3.8 Flash's prices double on 2027-01-01, so the same runs would cost twice as much later.

FT09's counted S1 run and its two replaced S2 runs played under the 8,192-token summary budget that R7 raised to 65,536 (§17.7). Both S2 runs ended in the summarizer failure that R7 fixed. So R16's S1 runs on FT09 are the first there under the current profile.

**Timing, stated.** R16 is written on 2026-12-16, after the preprint was published and after every path run, R14 run and published recording had been seen. FT09 and CD82 were chosen because October's steps came from them. So R16 is **exploratory** (§9.10). It is a follow-up on two games chosen after the first results, with its runs, test and wording fixed before its first run. No R16 run exists as this is written.

**What it changes.**
1. **The runs** (experiment `arc_repeat`, phase 1b, block `11-r16`). Gemini 3.8 Flash at high thinking on the standard tier plays whole games, online on ARC's scorecard, under the frozen S1, S2 and S4 profiles of §7.1 and the pinned harness with patches 0001-0018. Nothing changes from the frozen profiles. The games are requested without a version, as in October. There are four new seeds per config on FT09 and three on CD82: 21 counted runs. Seeds are labels (§7.4) and start at 11, so no run ID can be confused with October's.
2. **The order,** one run at a time. The games take turns, and in a game's first three passes each config takes each position once.

   | Pass | Game | Seed | Order |
   |---:|---|---:|---|
   | 1 | FT09 | 11 | S2, S4, S1 |
   | 2 | CD82 | 11 | S1, S4, S2 |
   | 3 | FT09 | 12 | S4, S1, S2 |
   | 4 | CD82 | 12 | S4, S2, S1 |
   | 5 | FT09 | 13 | S1, S2, S4 |
   | 6 | CD82 | 13 | S2, S1, S4 |
   | 7 | FT09 | 14 | S4, S2, S1 |

3. **Which endings count.** This replaces D19 for these runs.
   - **A run that its own play ended counts as it ended,** whatever its score. That covers `GAME_WIN`, `ACTION_BUDGET`, the 12 h clock, a run whose spend passed its $120 guard, and an `AGENT_ERROR` in which the last request was too long for the provider, or got at least one reply from the model and none could be used. Both of October's S1 runs on CD82 ended that last way, with four unusable replies in a row. Under D19 such a run was replaced once, which would tilt a comparison towards whichever config fails this way most often.
   - **A run that an outside cause ended is re-run once,** right after it, with seed + 100. Outside causes are: `API_ERROR`, `SCORECARD_CLOSED` or no recorded ending (a killed launcher, a PC restart, a stalled request), a scorecard that cannot be read, any other `AGENT_ERROR` (the last request got no reply from the model, or the harness failed for another reason), and a clock ending of a run during which the PC slept for 30 minutes or more, because the harness's clock runs on.
   - **D20's latency rule does not apply.** Its limit is twice a config's own median time per call, and that time is mostly how long the config thinks: in October's counted runs about 33 s for S1, 81 s for S2 and 15 s for S4. So the same clock ending would be re-run for S1 and S4 and kept for S2. No S1, S2 or S4 run has ended on the clock so far.
   - **A launch that got no reply from the model at all is not a run.** Nothing was played, so the same run is started again later. The report lists such launches. The same holds for a run that was killed before its first saved step, which leaves no harness record to price. `results/decisions.md` notes it, with an estimated cost if it had got any reply.
   - **A re-run is never re-run.** If an outside cause ends it too, that seed is missing, and the tests use the runs there are. A seed is also missing if a run reaches its guard and its scorecard cannot be read.
   - **No run is stopped by hand because of how it plays.** A run stopped by hand has no recorded ending, so it is re-run, and that could replace a result someone had seen. A stop by hand is for a technical reason only, and the report names each one.
   - The harness log decides, by fixed patterns (`arc/r16.py`). Applied to the 30 path and R14 runs so far (pilots left out), the rule calls two endings outside: R14's stalled request and R14's PC restart.
4. **A stalled request.** The launcher stops a run whose harness has written nothing for 60 minutes. The run then has no recorded ending, so it is re-run. In R14 such a request cost 11 hours. The longest wait a working run can show is about 40 minutes: 30 of throttling backoff and 10 for one request.
5. **Stopping.** Nothing stops the runs because of a result. They stop early only if the block's room, a hold, the dates or the researcher's decision on cost or time stops them. Such a decision is recorded in `results/decisions.md` first, with its reason and which scores had been seen, and the report repeats that beside the outcome. No run starts after 2026-12-30 10:00 UTC, and every run finishes before 2026-12-31 (CLAUDE.md).
6. **What it supersedes, for these runs only.** R16 is the new dated amendment that R14 and R15 require before any later paid run. It supersedes:
   - R6 change 1 (§17.6): its scope, its hard stop and its "reported as outside this pre-registration". The project total is the one PLAN §32 states.
   - §12's phase 1b cap of $900, which PLAN §32.1 raises to $1,210.
   - D19, D20 and §0.3 line 2, by change 3.
   - R7 change 2's replacement run for a unit lost to the summarizer failure (§17.7), by change 3. Such an ending counts as it ended.
   - §7.4's replicates and D18's order, by changes 1 and 2.
   - §15's "no significance is claimed" for the path, for the two tests below. They are tests on R16's own runs. The path decomposition of §3 H4 stays descriptive.
7. **Nothing else changes.** The hypotheses, H4, H5 and every registered reading, result and published number stay as they are. So do the profiles (§7.1), the tier, the 12 h clock, the per-level action budgets, and D22's $120 guard, its $120 of room and its hold. R16's runs are never pooled with October's, R14's or any other run. No pilot is run: the profiles, prompts and model are the frozen ones, and each profile has played at least one of the two games.

**Analysis** (`analysis/r16.py`).
- **Counted runs:** for each game, config and seed, the first run if its own play ended it, otherwise its re-run if its own play ended that.
- **The estimate of a step:** within each game, the mean score of one config's runs minus the mean of the other's, then the mean over the two games. The score is ARC's game score (RHAE).
- **Two tests,** on these runs only: the **notes step**, S1 minus S2, and the **replay step**, S4 minus S2. Each is an exact one-sided test that shuffles the two configs' labels within each game. Holm's correction covers the two at 5%. A step **repeated** if its corrected p is at most 0.05. The tests need at least three counted runs per config on FT09 and two on CD82. If any config is short, neither test is made and the result is descriptive only.
- **Interval:** 90%, from each game and config's own spread (Welch-Satterthwaite). Every run's score is shown beside it.
- **The two tests are not independent,** because both subtract the same S2 runs. Both steps are therefore also reported without each game's lowest S2 run.
- **Also reported, descriptive:** S4 minus S1, each step per game, the share of levels cleared, each run's ending, actions, cost, hours, model string and game version, the length of visible replies per config, whether any summary reached its output budget or needed a retry, and both steps once more with the first run of every seed wherever that run has a score, whatever ended it.
- **October's runs** on the two games are shown beside the new ones, every one of them, and never averaged with them.
- **Final or not:** the script reports no test while a seed is open. If the runs stop early, it counts the runs there are and says so.

**What each outcome lets the report say,** fixed before the runs.

| Outcome | Wording |
|---|---|
| Both repeated | "In new runs on FT09 and CD82, the two games that carried both steps in the first runs, both steps repeated: removing the note-taking instruction lowered the score by X points, with its interval, and native replay with its message format raised it by Y points, with its interval." |
| Only replay | "Native replay with its message format again raised the score, by Y points, with its interval. The cost of removing the note-taking instruction did not clearly repeat (X points, with its interval)." |
| Only notes | "Removing the note-taking instruction again lowered the score, by X points, with its interval. The gain from native replay with its message format did not clearly repeat (Y points, with its interval)." |
| Neither | "Neither step clearly repeated in new runs, so we no longer split the gap between them. The notes step was X points, with its interval, and the replay step was Y points, with its interval. This is not evidence of no effect, because the runs are few." |

After the sentence, the report gives each step's difference on each game. A step can repeat on the mean of the two games while one game carries it. So if a step repeated and its difference on one game is zero or negative, the report adds that the step did not show on that game. If a run's game version differs from October's, the report names it there too.

Under every outcome the report uses points, not shares of the gap, names the games as chosen after the first results, and writes "repeated", not "confirmed" or "replicated".

**How likely each outcome is.** A simulation built on the runs so far (`analysis/r16_forecast.py`, output under `results/r16_forecast/`) gives the odds below, with and without ARC's published runs as evidence. They rest on a model of how runs clear levels, and they are a guide for planning.

| Outcome | Chance |
|---|---|
| Both repeated | 21% to 37% |
| Only replay | 23% to 25% |
| Only notes | 3% |
| Neither | 34% to 53% |

The main unknown is how much configs, levels and games differ from each other. The simulation learns that from the runs. With that spread fixed instead, at half, one or two times the model's base value, "neither" ranges from 31% to 79%. The 90% intervals are expected to be about ±24 to 28 points wide.

**Budget.** Block `11-r16`, $580 in phase 1b, whose cap PLAN A17 raises from $900 to $1,210.
- At October's cost per run the 21 runs cost $344 and take 87 run hours. With re-runs they are expected to cost about $390. That uses the share that re-runs added in October (14%) as a cautious stand-in. R16's rule would not have re-run those October runs. By its rule two of the 30 path and R14 runs ended from outside, and they cost about 3% of what the 30 cost.
- The block is larger than that because a run needs $120 of room when it starts (D22), and to leave slack for runs that cost more than October's. If the room runs out, the runs stop there.
- Phase 1b has $627.21 spent. With the whole block it would end at $1,207.21.
- **Left out, and why:** S0 (neither step uses it, and it would add about $333 and 84 run hours), SB26 (its three configs all scored 100, so new runs could only fall), R11L (24 run hours for one run per config, where the three configs scored within 3.1 points of each other).

**What it does not show.**
- Anything about other games, other models or other thinking levels.
- The S0 to S1 step. No S0 is run, so that step stays a comparison across dates.
- Which part of the notes step matters. Removing the instruction removes both the request to write and the notes themselves.
- Native replay by itself. S4 also changes the message format and gives its summaries 8,192 output tokens instead of 65,536.
- October's S1 on FT09 once more. That run (100.00) played under the older summary budget of 8,192 output tokens, and the new S1 runs play under 65,536.
- A result free of selection, since the two games were chosen after October's results.
- That a step is absent, if it does not repeat. With three or four runs per config, a real step of moderate size can fail the test.
- A fixed model. Gemini 3.8 Flash has no dated snapshot, so the model served in December may differ from October's.

**As implemented** (the pull request that adds this amendment).
- `arc/r16.py`: the runs and their order, the rule that tells a run's own ending from an outside cause, and which run comes next. The launcher, the queue and the analysis all read it there. Tests: `arc/test_r16_design.py`, which also checks this section's order and numbers.
- `arc/run_path.py`: experiment `arc_repeat`. The launcher accepts only the run that comes next, refuses a start after the last start time, stops a stalled run, and records the stop and any time the PC slept (`stalled` and `slept` in `meta.json`). Nothing changes for the other experiments. Tests: `arc/test_run_path_r16.py`.
- `arc/r16_queue.py`: starts the runs one after another through the launcher, which makes every paid check for each. It waits 30 minutes before a re-run, and 20 minutes before it tries again after a refusal or a launch without a reply. It stops after three such tries in a row, and when an outside cause ended a re-run too. It reads no score. Tests: `arc/test_r16_queue.py`.
- `arc/account_killed.py` accounts for a killed R16 run, with R16's order.
- `common/approval.py` pins `arc_repeat` and block `11-r16` to each other, and its fetch of `origin/main` now gives up on a connection that falls silent. `common/costs.py` puts `arc_repeat` in phase 1b and raises its cap.
- `analysis/r16.py`: the analysis above. `--status` shows endings, cost and time without any score. `--closed` reads the runs there are once no more will be made, and records the reason. Tests: `analysis/tests/test_r16.py`.
- `analysis/r16_forecast.py`: the cost, the time and the odds above. Tests: `analysis/tests/test_r16_forecast.py`.
- No harness patch, profile, prompt or freeze record changes.

After these runs no further paid run is made without a new dated amendment.

# A causal test of G50T's memory loss: design options ($0 design, nothing run)

Written 2026-11-29 at the researcher's request ("Design a causal test of the G50T memory loss"). This note proposes and costs. It decides nothing.

**Note (2026-12-06):** option B ran as amendment R14 (`PREREG.md` §17.14, with R15's second re-run, §17.15) from 2026-12-03 to 2026-12-06. Its reading is in `results/r14/20261206T041841Z/` and its results entry in `results/decisions.md` (2026-12-06). The text below is left as written.

**Where the numbers come from.** Most come from committed files, which are named.
- Some are read from local, uncommitted files, and are marked "(local)": the cached session records under `results/raw/arc_public/sessions/`.
- The counts from a scratch search probe are marked "(scratch probe)". They are not for reporting.
- Effort estimates in hours are Claude's own estimates, not derived from any file.

**Units.**
- A **pair** has two **moments**: recorded steps of two histories (two runs, or one run at two points), each with its true game state.
- A **matched step** is a Standard-harness moment whose window (frames and action labels) and status line equal those of the other moment, while the two true states differ (`arc/realplay/SPEC.md`, D5, D8, D13).
- The **play area** is the screen without its top two and bottom two rows.

## In plain words
- **What we know.** In the published G50T runs, ARC's Standard harness left the model with only its current step, and the model's earlier replies (its only notes) left with the older steps. At 336 matched steps, the model was shown the same thing as at a moment with a different true state. All five model settings behind those steps scored 0 under Standard. The four that also have a Provider Adapter run scored 95.8 to 100 under it.
- **What we don't know.** Whether the lost memory is why they fail. A one-step window hides any history, so the observation alone cannot say whether the history mattered.
- **The proposal:**
  - **C, now, $0:** ask the game itself whether the hidden state changes the best move. A search on the local engine finds the shortest way through G50T's level 1 from each state of a pair. A scratch probe shows this is feasible.
  - **B, if wanted, about $178 expected and at most $349 by its block, plus about $7 of pilots, finished before 2026-12-31:** play G50T's level 1 with Gemini 3.8 Flash under this study's Standard reproduction (S0) and its summary configuration (S1), 3 runs each, with one Provider Adapter (S4) run first as a check of the setup. The outcome is whether level 1 is cleared within 150 actions.
  - **Not now: A,** re-asking the published runs' own models ($230 to $5,600). It cannot reproduce their exact settings, and it measures changed moves, not success.
- **Your time:** about 15 minutes to read, 10 for the decisions at the end, and, if B goes ahead, about 30 for the amendment PR and 30 for the results.

## What is already measured
From `results/realplay_verify/20261129T004532Z/summary.json` and `results/decisions.md` (entry of 2026-11-29, Route A):
- **G50T's Standard window held one step.** In each of the 5 published G50T Standard runs, the median call held a single step of 7 frames (`measured_context.g50t_runs`). At all 335 measured G50T matched steps, the measured context held exactly the 13-frame window's steps (`matched_steps_extra`). An earlier reply with at least 40 characters besides its action was in context at 3 of the 336 (`notes_at_matched_steps`).
- **The runs and scores** (`g50t_scores`). The 336 G50T matched steps come from 5 runs, one per setting: GPT-6 Astra high and low, GPT-6.1 Sol low and medium, and Claude Opus 5 high.
  - Each used level 1's whole budget of 390 actions (5 × the baseline of 78) and scored 0.
  - Four of the five settings also have a cached Adapter run (Claude Opus 5 has none). All 4 won all 7 levels, in 296 to 384 actions.
- **Gemini 3.8 Flash on G50T,** the model of this study's ARC leg (local, `level_actions`):
  - under Standard, it used level 1's whole budget of 390 actions without clearing it, at low, medium and high thinking;
  - under the Adapter, it cleared level 1 in 108, 43 and 30 actions, and scored 62.69 at high.

  The four GPT Adapter runs cleared level 1 in 24 to 32 actions (local).

## Option C ($0): does the hidden state change the best move?
**What it measures.** For each of the 229 verified G50T pairs (`arc/realplay/data/pairs_v1.json`), restore both moments on the engine. A bounded search then finds the shortest action sequence that clears level 1 from each, and the set of first actions that start one.
1. **Decision-relevant aliasing:** pairs whose two optimal first-action sets share no move. There, no single move is best in both states, so a player who sees only the window cannot be optimal in both. Pairs whose sets differ but overlap are counted separately, as a weaker case.
2. **What memory could buy:** the extra length, in the true state, of the move that is best in the other state (or of the best move that is safe in both). Where this is 0, a memoryless ideal player loses nothing.
3. **The models' own moves, reported separately:** whether the run's recorded next action was optimal in its true state. A large gap here measures how the model plays in general, not what memory would add.

**The scratch probe** (not committed. Its scripts are in the session scratchpad.):
- **Plain breadth-first search does not finish.** G50T keeps the moves made since the last rewind as state, so the states multiply quickly. From the level-1 start the search reached depth 11, with 94,393 distinct states, in 600 seconds.
- **A bounded search does finish.** It prunes by a lower bound on the remaining length. In level 1 a win needs a ghost, a replay of earlier moves, so short sequences can be ruled out.
  - It finds the shortest level-1 solution, 17 actions, in about a second.
  - It solves a matched moment in a median of about 5 seconds.
- **The coverage:** 43 of the 229 pairs, in three slices of the list (pairs 21-31, 97-106 and 173-194). Both moments solved in 39 pairs.
- **The sets:**
  - In 32 of the 39, the two optimal sets are equal: RESET only in 29, and {ACTION5, RESET} in 3. Four of these 32 are identical apart from the timer.
  - In 7, the sets differ, and in 6 of those they share no move. 6 of the 7 pair a Standard moment with a long move history (best move RESET) against an Adapter moment with a short one (best move ACTION4 or ACTION5).

**What it would show, and what not.**
- **It shows** whether, at the matched steps, an ideal player's best move depends on the state the window hid.
- **It does not show:**
  - what the models would have done with the memory, or whether it would raise their score;
  - the role of history in learning the game's rules, which a model needs and the ideal player already has;
  - other histories that share the same window. The pair is only one of them.
  - later levels;
  - a result free of selection: G50T was chosen after the real-play counts were seen.

  The RESET-dominance in the probe also suggests that the models' failure loops, not the hidden state, may decide most of these moments.
- **The bound must be checked before any number is used.** It comes from reading the code, and replaying a found solution only shows it is feasible, not shortest. So the build:
  1. tests the bound directly: the bound never exceeds the true remaining length, on many sampled states that an unpruned search can solve;
  2. runs the unpruned search from the level-1 start to depth 17, to confirm the 17. The probe's layers grew about 2.5 to 2.8 times per action, so this takes an estimated 10 or more CPU hours. If it is too slow, the build tests the bound on states nearer the goal instead.
  3. re-solves the differing pairs and a sample of the others with no bound and a longer limit.

  A second, independent implementation is needed before any C number goes public.

**Cost:** $0. About 6 to 10 hours of agent time for the committed module and its checks, 3 to 5 more for the second implementation, and an estimated 10 or more CPU hours on 4 workers.

**Is C a gate for B?** Only weakly. If decision-relevant aliasing proves rare, the case for B is weaker, but B could still show an effect C cannot see, through the rules a model learns from its history.

## Option B (paid): does keeping a summary of the history change success?
**The contrast.**
- **S0** (this study's Standard reproduction): drop the oldest turns once the conversation passes 175,000 characters. A G50T step usually shows 7 frames, about 88,000 characters, and two such steps pass that cap, so S0 holds one such step. Shorter steps can fit two or more.
- **S1:** S0 with summarizing instead of dropping, keeping S0's notes instruction.
  - On G50T, S1's trigger (175k provider tokens, the reply and its thinking included) fires about every second action. So S1 is a rolling chain of model-written summaries, about 75 in 150 actions, each a separate high-thinking call.
  - The contrast is therefore the whole loss policy (preprint v1, PLAN §8.2), its extra compute included, not "keeping the history".
- **S4** (the Provider Adapter) serves as a check that this study's setup can clear level 1 at all.
- **Everything else:** Gemini 3.8 Flash at high thinking, on the standard service tier (D21, patch 0017), on the pinned harness (4ca00e6 plus patches 0001-0018) with a new level-1 stop.

**The scope: level 1, at most 150 actions.**
- A run ends when level 1 is cleared, at 150 actions, at the 12-hour clock, or at its cost guard.
- 150 is the secondary reading that amendment R5 adopted after S0 hit the clock.
- Every published Adapter run that cleared level 1 did it within 150 actions (local: 24 to 32 for GPT, and 30, 43 and 108 for Gemini).
- At 150 actions every arm fits inside the clock. With the full 390-action budget, S0 would end on the clock at about 235 actions (183 seconds per action), and S1 at about 386.

**Runs and order.**
- **S4 first,** as the gate. If it does not clear level 1, stop and ask before the rest. A single failure is read as "check inconclusive", not as proof of a faulty setup.
- **Then S0, S1, S1, S0, S0, S1,** a balanced order against drift over about 39 hours.
- The model samples at its default settings. Record the returned model string and the time of each run.

**The outcome:** whether level 1 is cleared within 150 actions, per run. Secondary readings:
- the actions to clear it;
- whether S1's summaries keep the move log, a $0 reading of the recordings;
- the window and notes in this study's own S0 recordings, with `arc/realplay`.

**The readings, stated before any run** (S0 clears in a of 3 runs, S1 in b of 3), applied in this order:
1. **S4 fails:** the check is inconclusive. Stop and ask before reading the others.
2. **a ≥ 1:** this study's S0 clears level 1, unlike every published Standard run of G50T. Report a and b side by side only.
3. **a = 0 and b ≥ 2:** consistent with an effect of S1's loss policy. With no difference between the arms, this pattern has a chance of at most about 0.08.
4. **a = 0 and b = 0:** S1's summaries did not rescue level 1 within 150 actions in 3 runs. This is consistent with anything from no effect to a large one: 0 of 3 is compatible (one-sided 95%) with a true S1 clear rate of up to about 0.63.
5. **Anything else** (a = 0, b = 1): inconclusive.

A run stopped by its cost guard before 150 actions without clearing is censored, a clear neither way. Where its outcome would change the reading, the reading is 5. A guard stop is not re-run automatically.

**Cost and time** (`analysis/g50t_forecast.py`, output `results/g50t_forecast/20261129T234440Z/`).
- **The method:**
  - per action, from this study's ARC path runs, raised where G50T's token arithmetic is higher, because on G50T S1 and S4 make a summary call about every second action;
  - every run uses all its actions, the costliest case.
- **The stop and the guard.** The cost guard checks after each step, so a run can pass its stop by one action. A run's stop is therefore 151 actions at its arm's highest billed cost per action. Its guard is 1.2 times that at the highest list cost, so a run near its costliest case is not cut short.

| Arm | Runs | Billed per run, central (path-game low to high) | Hours per run, central | Stop per run (billed) | Guard per run (list) |
|---|---:|---|---:|---:|---:|
| S4 | 1 | $19.4 ($8.3-21.4) | 2.0 | $21.5 | $38.1 |
| S0 | 3 | $29.2 ($17.8-34.2) | 7.6 | $34.5 | $42.2 |
| S1 | 3 | $23.7 ($10.0-26.3) | 4.7 | $26.5 | $46.1 |

- **The design:** $178 expected (central) and $204 by the stops. Its block is $349: the seven guards ($303.2), plus the largest guard, S1's ($46.1), as a reserve for one error re-run. About 39 hours of runs in sequence.
- **Pilots** play 15 actions per arm, fewer than the 17-action shortest level-1 solution (scratch probe), so no pilot can clear level 1.
  - About $7.2 expected, $8.7 by their stops and $13.4 by their guards, in phase 0, as `arc_pilot`.
  - They read cost, tokens, errors, payloads, and an exit status reduced to error or no error, as PREREG §11's blinding allows.
  - The offline stub smoke tests the level-1 stop with a scripted level-1 solution: option C's 17 actions, replayed on the engine.
- **The budget.** Phase 1b has $392.04 left of its $900 cap, and phase 0 has $79.43, so no cap is raised.
- **The deadline.** Gemini 3.8 Flash's price doubles on 2027-01-01 (https://aistudio.google.com/docs/pricing, checked 2026-11-29), and CLAUDE.md requires every Gemini ARC run to finish before 2026-12-31. The build is an estimated 20 agent hours, about three days of sessions, and the runs take about 39 hours, about two days. So the go-ahead is needed by about 2026-12-20, which leaves time for pilots and a re-run.

**The variants costed** (same forecast):
- **Without the S4 check:** $159 expected, a $311 block.
- **3 S4 runs:** $217 and $425, above phase 1b's headroom.
- **A variant of S0 that keeps the model's earlier replies in context while still dropping old frames ("S0nk"),** 3 runs added:
  - it tests the notes alone against S0;
  - about +$91 expected and about 23 more hours of runs, and the block grows to $480, above phase 1b's headroom;
  - it also needs a new harness patch, new payload snapshots, an estimated 12 to 19 hours of building, and design choices of its own (the block's cap, label and place).
- **The full 390-action level-1 budget:** $370 expected, a $905 block, with S0 and S1 clock-bound.

**What has to be built** (Claude's estimate, about 12 to 20 hours):
- a G50T experiment beside the four path games (`arc/run_path.py`, `common/costs.py`, `common/approval.py`), with tests;
- a stop at level 1 cleared, recorded in `meta.json`;
- the offline stub smoke on G50T;
- the amendment, a block line, and the analysis script, with tests.

S0, S1 and S4 already exist, with their payload snapshot tests.

**$0 checks before any paid run:**
- **S0 holds one step on G50T,** from the token arithmetic above and the stub smoke.
- **Gemini's own G50T window.** Fetch Gemini 3.8 Flash's published high-thinking G50T recordings, Standard (session 0d230966) and Adapter (323ceca8): two throttled, cached requests through `arc/public`. With `arc/realplay` they show whether Gemini's Standard window also held one step. B tests Gemini, while the matched steps come from other models, so this is a precondition of B.

**What it would show, and what not.**
- **It shows** whether, for Gemini 3.8 Flash on G50T's level 1, S1's loss policy instead of S0's changes success within 150 actions.
- **It does not show:**
  - the other models' behaviour;
  - which part of the policy matters: the summaries, their extra compute, or the trigger threshold;
  - whether the summaries keep the exact move log;
  - later levels, or other thinking levels;
  - another harness revision (ARC has not published its own);
  - a share of G50T's published gap;
  - a result free of selection, since G50T was chosen after the real-play counts were seen;
  - more than a direction, since 3 runs per arm only show an all-or-none pattern.

## Option A (paid, not recommended now): re-ask the published runs' own models
**The design.** At each setting's matched steps, call the same model and effort twice:
- the **window arm** sends the recorded one-step window;
- the **restored arm** adds back 1 or 3 dropped steps.

Sample 5 times per arm, and measure whether the chosen move changes.

**Cost** (`results/g50t_forecast/20261129T234440Z/`, with 8k output tokens per call, at Batch prices from https://developers.openai.com/api/docs/pricing?latest-pricing=batch and https://platform.claude.com/docs/en/about-claude/pricing, checked 2026-11-29):
- **GPT-6.1 Sol only:** its two settings' 135 matched steps across all 9 games, not G50T alone. $230 with one step restored, and $595 with three.
- **Each setting at its own matched steps, three restored:** $595 (Sol), $4,669 (GPT-6 Astra, 212 steps) and $366 (Claude Opus 5, 57 steps), $5,629 in all.
- **Caveats on these figures:**
  - Every step is priced as one 7-frame window. That understates the steps on other games, where the measured windows held more.
  - Above 272k input tokens, OpenAI charges more for both input and output, which is why the three-step restored arm costs more per token.

**Why not now:**
- ARC has not published the configurations its runs used, so the window arm is not a faithful replay of the original call.
- Claude Opus 5 accepts no temperature setting (https://platform.claude.com/docs/en/about-claude/model-deprecations, "API parameter deprecations", checked 2026-11-29). So the sampling spread cannot be set to match the original calls.
- It measures changed moves, not success.
- Its cheapest form, $230, is about the cost of option B ($178 expected, $349 block).

**It would not show** success, or which model would benefit at the game level, and samples at default settings may not match the original run's.

If C finds decision-relevant aliasing common, a Sol-only version could be reconsidered.

## Decisions for the researcher (about 10 minutes)
1. **Build option C now?** Recommended: yes, $0.
2. **Prepare option B now, or wait for C's result?** Recommended: wait about a day for C, then decide by about 2026-12-20, so that B can finish before 2026-12-31.
3. **If B: the design as recommended,** with S1 and one S4 check run first? Or add S0nk, which raises the block to $480, above phase 1b's headroom, and needs its own design choices? Recommended: as recommended, without S0nk.
4. **If B: fetch Gemini's two published high-thinking G50T recordings** (0d230966 and 323ceca8)? It's $0, two throttled requests, and a precondition of B. Recommended: yes.

## Appendix: a draft of amendment R14 (not adopted, not in PREREG.md)
*Draft only. Adopting it needs the researcher's review, a dated `PREREG.md` §17.14, and a matching PLAN amendment.*

- **What it adds:** an exploratory test on ARC-AGI-3's G50T with Gemini 3.8 Flash at high thinking, on the standard service tier (D21, patch 0017), on the pinned harness with patches 0001-0018 and a new level-1 stop.
  - **Arms:** S4 once, then S0 and S1 three times each, in the order S4, S0, S1, S1, S0, S0, S1.
- **What it supersedes.** R14 is the new dated amendment that R13 requires. For these runs only, it supersedes:
  - R6 change 1's hard stop and its scope: G50T is a fifth game, outside D14's path games;
  - R6 change 10's per-level action budgets, and §12's refusal of a truncated counted run, because these runs stop at 150 actions or at level 1 cleared;
  - D22's $120 per-run guard and its "$120 of room" rule, replaced by per-run list guards: S0 $42.2, S1 $46.1, S4 $38.1. Reaching a run's guard places the hold, as the $120 guard did (§0.3, §12).
  - the project total, which the matching PLAN amendment states.
- **The stop:** a run ends at the first of these:
  - level 1 cleared (`levels_completed >= 1`);
  - 150 actions;
  - the 12-hour clock;
  - its guard;
  - an API or agent error.

  An error ending is re-run once (D19), and D20 applies to a clock ending. The block holds one reserve, the largest guard, for one re-run in total. A second re-run stops the block until the researcher decides.

  **Note (2026-12-05):** amendment R15 (`PREREG.md` §17.15) allows two re-runs in all in R14, after a machine restart killed the sixth run in R14's order. A third run that needs a re-run stops the block until the researcher decides. The text above is left as written.
- **The outcome:** level 1 cleared within 150 actions, per run. It is read by the five readings above, in their order, with the censoring rule, and with no test of significance.
  - **Secondary:** the actions to clear, whether S1's summaries keep the move log, and the window and notes in S0's own recordings.
- **Pilots:** one per arm, 15 actions, before the counted runs. They read cost, tokens, errors, payloads and an exit status reduced to error or no error (§11). A pilot that errors, or that exceeds its forecast cost by more than half, stops the design until the researcher says otherwise.
- **The offline smoke** tests the level-1 stop with a scripted level-1 solution, before any pilot.
- **The budget:** block `10-r14`, $349 in phase 1b: the seven guards and one reserve. The pilots' guards, $13.4 in all, go in phase 0. No cap is raised.
- **What it does not show:** the items listed under option B.
- After these runs no further paid run is made without a new dated amendment.

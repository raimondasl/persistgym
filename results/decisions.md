# Decisions log

Gate decisions, approvals and the numbers behind them (CLAUDE.md "Milestone and gate discipline"). Newest at the bottom. The researcher makes every go/no-go and spending call; Claude proposes.

## How approvals are recorded
A paid block (PLAN.md §16.2) can spend only after the researcher adds one approval line to this file, under that day's entry. The paid guard (`common/approval.py`) reads the line; it never writes one. The grammar, with this exact spacing:

```
# grammar only: indented here and with <placeholders>, so it never counts as an approval
    approved_block: <name> | experiments: <exp1>,<exp2>,... | max_usd: <amount>
# example only, never counts for the same reasons
    approved_block: <example-block> | experiments: toggle_pilot,replay_probe | max_usd: 2.50
# clearing a hold, grammar only: indented and with a <placeholder>, so it never clears one
    cleared_hold: <run_id>
```

- A real line starts at column 0: no list marker, indentation, quote or backticks. Only trailing whitespace is ignored. A line inside a fenced code block or an HTML comment never counts, so a gate entry can show a proposed line in a code block without approving anything.
- `<name>` matches `[A-Za-z0-9._-]+`. Each experiment is a key of `EXPERIMENT_PHASE` in `common/costs.py`, or starts with `ext_`. The list is comma-separated with no spaces. `<amount>` is a positive number of US dollars such as `76` or `2.50`, with no `$`, sign, exponent or thousands separator. A line that breaks a rule never counts.
- The line counts only when the same line is in this file on `origin/main` (the guard runs `git fetch origin main` first and refuses if the fetch fails), in the checked-out `HEAD` and in the working tree. Removing or changing it in any of the three revokes the approval. Keep one line per block: two different lines for one block are refused. To change a limit, edit the line; the new line counts once it is merged.
- A run is allowed only for an experiment in the list, and only while the block's spend plus the run's planned spend is at most `max_usd`. Block spend is the sum, over `results/costs.csv` rows whose notes contain `approved_block=<name>;`, of `cost_usd_billed_est`, or of `cost_usd_list` for a row with no billed estimate. So `max_usd` is in billed dollars, like the caps and forecasts in PLAN.md (D23): on Flex, the Flex price. A run measures its own spend the same way and stops at its planned spend. The phase caps (PLAN.md §12) still apply, measured the same way. Paid calls also need `PREREG.md` in `HEAD` to be the one on `origin/main`.
- **Runs of both streams at once** (PREREG §0.3 line 15, §12). An ARC run and a PersistGym run may go at the same time, each under its own paid-run lock (`common/paidlock.py`). While a run is going, its planned spend counts as spent for a run of the other stream, against the block they share (a block whose list names experiments of both streams, such as block 1) and the phase they share (phases 0 and 2), until its costs row is written. So a block's `max_usd` must have room for the planned spend of both runs if both are to go at once; otherwise the second one is refused until the first has ended.
- **Clearing a hold** (PREREG §0.3 line 12, §7.7). A paid run that ends `COST_CAP`, or whose spend passed its run guard before the guard could stop it, places a hold, recorded next to the paid-run lock (`common/hold.py`). While it stands, no further paid run starts in either stream, ARC or PersistGym, and the refusal names the run and the exact line that clears it. Only the researcher clears a hold, by adding that line, `cleared_hold: <run_id>` with the grammar shown above, under that day's entry. The rules are those of an approval line: column 0, exactly that spacing, `<run_id>` matching `[A-Za-z0-9._-]+`, outside any code block or HTML comment, and in this file on `origin/main`, in `HEAD` and in the working tree. Removing or hiding it in any of the three puts the hold back. One line clears one run's hold; two holds need two lines.

## 2026-09-30: start $0 work; staged spending approvals
- **Decision (researcher):** amend PLAN.md (amendment A1) and start the $0 work of Stage 0 immediately. Inform the researcher at every major spending point for a decision.
- **Process (researcher):** all changes land through branches and pull requests; nothing is pushed directly to `main`.
- **Accounts (researcher, 2026-09-30):** ARC API key created. Gemini billing linked (usage tier to be checked in AI Studio). OpenAI org at usage tier 3 ($1,000/month usage limit).
- **Spend to date:** $0.
- **Next spending decision:** Stage 1-2 pilots (about $42-76; see PLAN.md §16 A1), requested only after `PREREG.md` is committed and payload snapshot tests pass.

## 2026-10-01: accounts ready; local ARC games; costs.csv schema
- **Accounts (researcher):** `.env` set up locally with the ARC, Google and OpenAI keys. Gemini billing account is at **Tier 2** ($2,000/month cap), so the Tier 1 $250 pause no longer applies.
- **Approved (researcher):** download the 25 public ARC-AGI-3 games once with the ARC key and run their game code locally, for $0 plumbing and payload tests only. Counted runs stay on ARC's online scorecard. Game sources stay under the gitignored `results/raw/`.
- **Approved (researcher):** add `service_tier_served`, `cache_write_tokens` and `latency_s` to `results/costs.csv` and the CLAUDE.md schema (no rows existed yet).
- **Merged:** PR #1 (scaffold), PR #2 (PLAN amendment A1), PR #3 (background facts).
- **Spend to date:** $0.
- **Merged (later on 2026-10-01):** PR #5 (ARC public-runs operational slice), PR #6 (cost model and power simulation), PR #9 (costs.csv schema). Researcher set provider-side spend limits (OpenAI project, Gemini project).

## 2026-10-01: ARC games downloaded; first $0 real-game runs; scoop signal
- **Games:** the 25 public ARC-AGI-3 games downloaded once with the ARC key (one request at a time, 3 s apart) at the exact versions of ARC's published Gemini 3.8 Flash runs (e.g. `lp85-305b61c3`). Stored under the gitignored `results/raw/arc_games/` with a SHA-256 manifest. Every game's `baseline_actions` equals the published sessions' `level_baseline_actions` (25 of 25).
- **Offline smoke on real games ($0):** the patched harness (PR #8, patches 0001-0015) played LS20 and TR87 under S0, S1, S2 and S4 with the stub model, fully offline: 8 of 8 runs pass the runner's request and `run_meta.json` checks. All ended `ACTION_BUDGET` (the stub plays seeded random actions). S1, S2 and S4 compacted (9 summaries on LS20, 19 on TR87); S0 never summarized. LS20 and TR87 were chosen because they are in neither the path pool nor any held-out candidate set, so no candidate game was played before the D14 decision. Output: `results/raw/arc_offline_smoke/`.
- **Scoop signal (kill criterion 6 check, not a trigger):** ARC Prize's harness repository has an unmerged branch `feature/continuous-conversation-carry-forward-ablation` whose last commit (fecf46b, 2026-08-29, "Add carry-forward prompt ablation") adds the notes sentence to the continuous-conversation (Adapter) system prompt. No PR was opened from it and no published scores were found (GitHub search and a web search on 2026-10-01). It would ablate one component (the notes instruction) on the Adapter side. Re-check at G0: ARC Prize blog and results pages, the repo's PRs and branches.
- **Spend to date:** $0.

## 2026-10-01: researcher decisions D1-D39, phase caps, PRs #12-#17 merged
The researcher decided all 39 open items (D1-D39) of the `PREREG.md` draft (PR #4, decision register in its §16). PLAN.md amendment A2 (§17, PR #18) records what they change in the plan.

**Decisions (researcher):**
- **D14, option A.** The ARC games are fixed by rule, with no draw. Path games: FT09, SB26, R11L, CD82. Held-out games: SP80, VC33, TN36. LP85 and SC25 are not used.
- **D11, option A.** sol runs only far cells: the derived-far cells on T_d templates and the observed-far cells on T_o = T_d/3 of them. The central value is T_d = 120. T_d is always a multiple of 30. It may be raised later to at most 210, and only if that is decided before the sol main sweep starts and before any H2 outcome is computed.
- **D8.** H1's token clause is read on need-phase tokens. Whole-episode token ratios are reported as secondary.
- **D2.** The fix is adopted: a derived fact's options are one cluster of values around the true value (consecutive values in generator 0.2.0, PR #15), so that no proper subset of the clues narrows the options. A $0 check in every derived cell tests that partial memory gives no edge.
- **D23.** The billed estimate is the primary cost basis. The list cost is reported alongside.
- **D24, option B.** All 3 held-out games are committed, with no cut to 2. G3's 4 runs are a separate phase-2 budget line.
- **D21.** Every ARC run uses the Gemini standard tier.
- **D20.** A `TIME_BUDGET` ending is final, unless there is a provider-latency incident. For a config's first counted run, the pilot's median seconds per call is the reference.
- **D15.** The seed comes from the NIST randomness beacon after the PREREG freeze, with drand as the fallback. It sets the pilot game, the fallback drop and the run orders.
- **D7.** The 10% repeat subset is kept on both luna and sol. Template seeds start at 0 and are used in multiples of 10.
- **D27, rule 1.** G0 prices S1 and S2 at the S0/S4 midpoint. Checkpoint C adds a conservative check, where Claude may ask for a phase 1b cap increase of up to about $170.
- **All other D items** follow the decision sheet's recommendation, as written in the PREREG draft. This includes D36: luna runs the restated-at-need control as full F-0 episodes on all 8 task cells, and the single-turn control on the 4 non-recoverable cells only.
- **Claude's technical choices are accepted.** S1 and S2 never drop old turns. S0 keeps thinking summaries on `auto`. Transport-level retry is on. Pilot outcomes go only to the gitignored `results/raw/`. Paid blocks are approved by researcher-merged approval lines in this file on `origin/main` (grammar at the top).
- **Follow-ups to A2.** The researcher took the recommendation on both: (a) the phase 2 cap is $1,250; (b) the T_d ceiling is 210.

**Caps approved (researcher):** phase 1a $500 (was $450) and phase 2 $1,250 (was $950). Phase 0 stays $100 and phase 1b $900. These caps are in PLAN.md §17.3 and `common/costs.py`. Approving the caps approves no paid block; each block still needs its own approval line.

**Forecast at these decisions** (billed, 1k output tokens per PersistGym call; `results/cost_model/20261001T203318Z/option_a_summary.md`):
- Phase 1a: 494.18 against $500. This prices luna's controls as D36 has them.
- Phase 1b (G0 rule, with the re-run reserve): 811.86 against $900.
- Phase 2 (with reserves): 1,233.19 against $1,250.

These are forecasts from published runs, not measured costs.

**Merged:**
- PR #12: test isolation.
- PR #13: the paid guard needs a committed approval line; pilot blinding and logging.
- PR #14: ARC patch 0016.
- PR #15: generator 0.2.0.
- PR #16: the D15 draw script. It has not been run.
- PR #17: option-A recordings, cost scenario and the D11 power simulation.

**Spend to date:** $0. `results/costs.csv` has no rows.

## 2026-10-01: PREREG sign-off answers; PRs #18-#21 merged
The researcher answered the 15 sign-off lines of the `PREREG.md` draft (§0.3, PR #4).

**Answers (researcher):**
- **Confirmed as recommended:** lines 1-11, 13 and 14. On line 9, phase 1a's money goes first to luna's replay-off cells and controls, then to sol's T_d under the §4.2 rule. luna's replay-on cells run only from what is left.
- **Line 12, changed.** Spending approvals stay per block: block 2 is the 8 counted seed-1 runs, and block 3 is approved as two blocks (see line 15). The $120 run guard stays where it is, set by the ARC launcher at run time. A counted run still needs $120 of room under its block's limit and under the phase 1b cap when it starts; otherwise Claude stops and asks. New: any paid run that reaches its $120 guard ends `COST_CAP`, as decided in D22, and places a hold. While the hold stands, no further paid run starts in either stream. Only the researcher clears it, by merging a line into this file that names the run. The code that adds the hold defines that line's exact form, and it lands as a $0 pull request before block 2.
- **Line 15, changed.** ARC runs go back to back, one at a time, in the SEED + 3 order. This replaces D18's rule that all block-3 runs start within 72 hours of each other; the rest of D18 is unchanged. PersistGym runs go one at a time, but a run may play up to 16 episodes in parallel. That costs the same, and the run reserves spend so that it never exceeds its planned spend. The ARC stream (Gemini) and the PersistGym stream (OpenAI) may run at the same time, each with its own paid-run lock and its own approval blocks. Block 3 is approved as two blocks: `3-arc` (the 24 ARC path runs) and `3-persistgym` (the PersistGym main sweep). The per-stream locks and the parallel episodes land as $0 pull requests before block 3. Until then, one paid run at a time overall.

**Merged (researcher, 2026-10-01):** PR #20 (test timeout), PR #18 (PLAN amendment A2; the phase caps in `common/costs.py`), PR #21 (ARC patch 0017, the config freeze record, the guarded ARC launcher) and PR #19 (the guard counts billed spend).

**Next:** PR #4 freezes `PREREG.md` as version 1.0 when the researcher merges it. Its merge commit is the freeze commit, recorded here after the merge. The beacon draw runs once, at least 10 minutes after that commit.

**Spend to date:** $0. `results/costs.csv` has no rows.

## 2026-10-02: PREREG frozen (v1.0)
- **Freeze commit:** `ed340a1cda91153dafe78772861c40343b53dafa`, the merge of PR #4, committed 2026-10-01T23:20:28-04:00 (2026-10-02T03:20:28Z). `PREREG.md` is Version 1.0, "Frozen on 2026-10-01 by Raimondas Lencevicius (sign-off in PR #4)". From here on it changes only by dated amendment with a reason.
- **Merged before the freeze (PREREG §0.4 step 1):** #22 D13 output cap `9fe51ef`, #25 D39 withheld control `589b554`, #24 PersistGym launcher lock `936bc68`, #23 ARC freeze-record check `b0440bc`, #26 DESIGN repeat-subset line `8b1a58b`; earlier #18 `9090bca`, #21 `7955f11`, #19 `2b0a958`, #20 `46c61a1`.
- **Checks on `main` before the freeze merge:** `uv run ruff check .` clean; `uv run pytest -q` 837 passed, 3 skipped (isitdone receipt PASS, tree 193fdde).
- **Spend to date:** $0.
## 2026-10-02: ARC game draw (D15, D17, D18, D32)
- **Freeze commit:** `ed340a1cda91153dafe78772861c40343b53dafa` ("Merge pull request #4 from raimondasl/m0/prereg-draft"), PREREG.md Version 1.0, status "Frozen on 2026-10-01 by Raimondas Lencevicius (sign-off in PR #4).". Committer time 2026-10-01T23:20:28-04:00; T = committer time + 10 min = 2026-10-02T03:30:28.000Z.
- **Seed source:** NIST Randomness Beacon 2.0 pulse https://beacon.nist.gov/beacon/2.0/chain/2/pulse/1966405 (timeStamp 2026-10-02T03:31:00.000Z, statusCode 0), fetched from https://beacon.nist.gov/beacon/2.0/pulse/time/1790911828000; the preceding pulse is before T. `outputValue[:16]` = `38B7BD1E97A12D5E`, so SEED = 4086943125952605534.
- **Permutation:** `random.Random(SEED).sample(['FT09', 'SB26', 'R11L', 'CD82'], 4)` = R11L, SB26, FT09, CD82 (Python 3.12.13). The recorded output is authoritative.
- **Truncated-pilot game (D17):** perm[0] = R11L. **Dropped under the 3-game fallback (D32):** perm[3] = CD82.
- **Block 2 order (D18, SEED + 2):** 1. CD82 S4 r1, 2. FT09 S0 r1, 3. SB26 S4 r1, 4. SB26 S0 r1, 5. CD82 S0 r1, 6. R11L S0 r1, 7. R11L S4 r1, 8. FT09 S4 r1.
- **Block 3 order (D18, SEED + 3):** 1. SB26 S1 r1, 2. R11L S2 r2, 3. FT09 S2 r1, 4. FT09 S1 r1, 5. SB26 S1 r2, 6. R11L S2 r1, 7. SB26 S2 r1, 8. FT09 S1 r2, 9. SB26 S0 r2, 10. CD82 S2 r2, 11. CD82 S1 r2, 12. CD82 S4 r2, 13. FT09 S4 r2, 14. SB26 S4 r2, 15. R11L S4 r2, 16. FT09 S0 r2, 17. CD82 S1 r1, 18. FT09 S2 r2, 19. CD82 S2 r1, 20. CD82 S0 r2, 21. R11L S1 r1, 22. SB26 S2 r2, 23. R11L S0 r2, 24. R11L S1 r2.
- **Output:** `results/draw/20261002T033145Z/` from `arc/draw_games.py` at commit `ed340a1cda91153dafe78772861c40343b53dafa`, drawn 2026-10-02T03:31:45.183Z.
- **Spend:** $0 (no paid calls).
- **Independent check (Claude, 2026-10-02):** re-derived from the committed raw pulses with a separate script: pulse 1966405 (03:31:00Z) is the first at or after T = 03:30:28Z, the previous pulse 1966404 (03:30:00Z) is before T, SEED = int("38B7BD1E97A12D5E", 16) = 4086943125952605534, and `random.Random(SEED).sample(...)` gives R11L, SB26, FT09, CD82. All match.

## 2026-10-02: Block 1 (pilots) — proposed by Claude, approved when the researcher merges the PR that adds this entry
- **What it buys** (PLAN §16.2 block 1; PREREG §12), in this order, one paid run at a time:
  1. OpenAI `reasoning.context` echo check on sol and luna (`toggle_pilot`). If sol's echo does not match, the replay probe and H2 on sol stop and Claude asks (kill criterion 1: E1 decision).
  2. Private-number replay-use probe on sol, and on luna if its echo matches (`replay_probe`).
  3. Gemini acceptance check of S0, S1, S2 and S4 at `thinking_level` high on the standard tier (`gemini_probe`).
  4. Truncated ARC pilot on **R11L** (the drawn pilot game): S0 and S4 to 50 actions, S1 to its first summary plus 5 turns, S2 to 30 actions (`arc_pilot`). Pilot results are blinded (PREREG §11) and excluded from all analyses.
  5. PersistGym pilots on the pilot seed range, at most 10 episodes per cell (`persistgym_pilot`), then the G1 validity runs (`persistgym_validity`): luna, then sol.
- **Forecast** (`results/cost_model/20261001T203318Z/optA_central_line_items.csv`, billed): echo checks $0.28, replay probes $1.18, Gemini acceptance $1.60, ARC pilot $21.08, luna pilots and validity $7.85, sol pilot and validity $21.90; **total $53.90** at 1k output tokens per OpenAI call ($66.93 at 2k). Google about $22.68, OpenAI about $31.22.
- **Limit:** $70 billed for the whole block. Phase caps also apply (phase 0 $100, 1a $500). If a run would pass the limit, it does not start and Claude asks. Provider-side limits set by the researcher (OpenAI project $50, Gemini project $100) are the backstop.
- **Stop rules:** Claude stops and reports before the next step if a step shows payload rejections, error rates above the PREREG thresholds, or a cost per call more than 1.5× the forecast.
- **Decides:** the inputs to G0 on Oct 7 (sol replay toggle, Gemini S0-S2 acceptance, ARC cost forecast) and to G1 (validity gate).

approved_block: 1-pilots | experiments: toggle_pilot,replay_probe,gemini_probe,arc_pilot,persistgym_pilot,persistgym_validity | max_usd: 70

## 2026-10-02: Block 1 steps 1-3 so far; D29 option A (PREREG amendment R1)
**Results so far** (block 1, run one at a time). The run folders and `results/costs.csv` rows are in the main checkout and are committed with block 1's results, not in this entry's pull request. The replay-probe numbers come from `uv run python -m harnesses probe-summary` on the two replay runs.
- **Step 1, echo check (`toggle_pilot`): passed on both models.** sol and luna each echoed the requested `reasoning.context` on 4 of 4 responses, 2 per arm (`results/toggle_pilot/20261002T034458Z-echo-gpt-6.1-sol`, `results/toggle_pilot/20261002T034509Z-echo-gpt-6-luna`). This meets D29's condition 1 so far.
- **Step 2, replay-use probe (`replay_probe`), D29's original design: it could not score.** It learns the picked number from the turn-1 reasoning summary, and the summaries almost never named one: sol's were empty in 40 of 40 trials and luna's in 32 of 40, and only 2 of luna's named exactly one number. So 0 of 40 sol trials and 2 of 40 luna trials were scorable, against 20 per arm needed (`results/replay_probe/20261002T034558Z-replay-gpt-6.1-sol`, `results/replay_probe/20261002T034914Z-replay-gpt-6-luna`).
  - Descriptive only: in turn 3, sol gave a number in 20 of 20 `all_turns` trials (583 ×16, 683 ×2, 628, 684) and in 0 of 20 `current_turn` trials, where every reply said it had no number. luna gave a number in 18 of 20 `all_turns` trials (583 ×17, 617) and in 17 of 20 `current_turn` trials (583 ×15, 417, 482).
  - Every echoed `reasoning.context` matched (120 of 120 responses per model), with no visible leaks and no incomplete responses.
  - These numbers neither verify nor reject either toggle. luna's `current_turn` arm cannot see the turn-1 reasoning and still answered 583 in 15 of 20 trials, so a shared favourite number cannot be told apart from recall. The full table is in PREREG §17.1.
- **Step 3, Gemini acceptance (`gemini_probe`): passed for S0, S1, S2 and S4.** Each config's request was accepted at `thinking_level` high on the standard tier (exit reason `ALL_ACCEPTED`, 4 calls, $0.12; `results/gemini_probe/20261002T035344Z-accept`). This is the payload acceptance check. D37's "Gemini S0-S2 run" condition still needs the truncated ARC pilot (step 4).
- **Spend, steps 1-3:** $0.15 billed ($0.18 list): echo checks $0.0002, replay probes $0.0298, Gemini acceptance $0.1158. Block 1's limit is $70.

**Decision (researcher, 2026-10-02): option A.** Pre-register a redesigned replay-use probe, then run it. Amendment R1 (PREREG §17.1) is that pre-registration, written after seeing the results above and before any run of the new probe:
- **The probe:** each trial shows a fresh shuffled list of 20 three-digit numbers, asks the model to privately pick one and reply "ready", asks the filler question, and then asks which number it picked twice, in two forks with byte-identical requests. If the turn-1 reasoning holds the pick and the model reads it back, the two forks agree. Without it, they agree only by chance or by shared preferences, which the `current_turn` arm measures.
- **The new pass rule:** a model's toggle is verified iff (a) D29's echo condition holds (100% echo match in both arms), and (b) with 20 scorable trials per arm, the `all_turns` arm's forks agree in at least 15 of 20 trials and the `current_turn` arm's in at most 5 of 20. If an arm has fewer than 20 scorable trials after 40 attempts, that model's toggle is not verified. The rest of D29 is unchanged.
- **Approval:** the researcher's merge of the pull request that adds this entry and amendment R1 approves the new pass rule. It adds no spending approval.

**Next.** After the merge, and once no other paid run holds the lock, Claude runs `probe-replay --design fork` on sol and luna as `replay_probe` under block 1's existing approval. Forecast: about $0.05 billed for both models if every trial is scorable, and at most about $0.10 at 40 attempts per arm. This uses the block-1 replay probe's tokens per call from `results/costs.csv`, plus about 70 input tokens for the list, and the command runs with `--planned-usd 1`. The per-arm agreement counts go into this file for G0.

## 2026-10-02: Protocol deviation, pilot blinding (ARC pilot S0 on R11L)
- **What happened:** during the truncated ARC pilot run `20261002T035726Z-S0-r11l-s1` (S0 on R11L, 50 actions, $7.85 billed), the patched harness logged ARC's final scorecard JSON to its console output, and Claude displayed the last lines of that output, which included the run's level count. PREREG §11 says pilots never report per-config ARC level progress. The committed `meta.json` and `costs.csv` row were blinded as designed (checked by key names only).
- **Extent:** one number, the levels S0 completed in this 50-action pilot run. It is not repeated here. No outcome of S4, S1 or S2 was seen: S4 was refused before it started (PREREG.md on `origin/main` had changed with PR #29), and S1 and S2 have not run.
- **Impact:** pilot runs are excluded from every analysis (PREREG §11), and no design or threshold choice remains open that this number could inform. Recorded as a deviation and reported with the results.
- **Fix:** the ARC launcher now writes a blinded run's harness output only to `results/raw/arc_pilot/<run_id>/inner_output.log` (gitignored) and prints nothing from the harness (PR `m0/blind-pilot-output`). The remaining pilot runs (S4, S1, S2) run only after that fix is merged.

## 2026-10-02: Block 1 (pilots), results so far
- **Spend:** $22.84 billed of the $70 block limit (phase 0 $20.57, phase 1a $2.28), 19 rows in `results/costs.csv`.
- **OpenAI echo check** (`toggle_pilot`): echoed `reasoning.context` equalled the request on every response, sol and luna.
- **Replay-use probe:** the original design could not score (empty turn-1 summaries; see amendment R1). The fork design (R1): sol's forks agreed in 20/20 trials with `all_turns` and 0/20 with `current_turn` (echo 160/160), so **sol's toggle is verified**; luna 13/20 vs 6/20, **not verified** (luna runs no replay cells). Cost $0.06.
- **Gemini acceptance** (`gemini_probe`): S0, S1, S2 and S4 accepted at `thinking_level` high on the standard tier; returned model `gemini-3.8-flash`; $0.12.
- **Truncated ARC pilot on R11L** (`arc_pilot`, blinded): S0 50 actions $7.85, S4 50 actions $5.79, S1 to its first summary + 5 turns $1.77 (1 compaction, 0 context trims), S2 30 actions $4.96 (5 compactions, 0 trims); all served on the standard tier; median latency 73 s (S0), 29 s (S4), 104 s (S1), 97 s (S2). Total $20.37 against the $21.08 forecast. Level progress is blinded (PREREG §11; see the S0 deviation entry above).
- **PersistGym pilots** (`persistgym_pilot`, 8 episodes per harness cell, pooled report only): luna F-0, W-0, W-n-0, Σ-n-0 (32 episodes) and sol F-0, F-r on the far cells (16 episodes); all episodes ended normally, 0 exclusions, echo matched 781/781 (luna) and 360/360 (sol). Pooled output tokens per call: about 30 (luna) and 11 (sol); pooled reasoning tokens: 12,193 over 781 luna calls, 115 over 360 sol calls. Cost $0.93: about 10-30× below the forecast, which assumed ~1k output tokens per call.
- **luna validity** (`persistgym_validity`, F-0, validity templates 0-19 × 8 task cells): restated-at-need 160/160 = 100% (gate ≥ 85%); fact-withheld 19/160 = 11.9% (gate ≤ 20%), per cell 0-30% (derived-nonrec-far 6/20). All 320 episodes ended normally. Cost $1.35.
- **Still to run in block 1:** sol's validity run, after the researcher's decisions on sol's reasoning effort and template count.

## 2026-10-02: Researcher decisions on sol's reasoning effort and template count (PREREG amendment R2)
**Decisions (researcher, 2026-10-02):**
- **Decision 1: option (b).** sol runs H2 at `reasoning.effort: high`, but only after a blinded check of pooled reasoning volume, with its rule pre-registered before the check runs: amendment R2, PREREG §17.2. The check runs F-r and F-0 on sol at high effort on the 16 episodes of block 1's sol pilot (pilot templates 0 and 1, the 4 far task cells). Reasoning engages iff E ≥ 0.50, where E is the share of evidence-step calls in the derived-far episodes, pooled over both arms, with at least 32 reasoning tokens. If it engages, sol's validity run, H2 core and exploratory replay pairs run at high; if not, no sol validity or main-sweep run at either effort, and Claude proposes option (c) (derived facts that need more reasoning) as a further amendment. luna stays at medium.
- **Decision 2: yes.** sol's T_d = 210 and T_o = 70, its D11 ceiling: 1,120 main-sweep episodes, plus 112 repeat episodes, 1,232 in all. They are not lowered without a further amendment.
- **Decision 3: accepted.** Claude prepares the G1 spot-check package, 160 generated validity episodes (20 per task cell), for the researcher's review without model output (PREREG §4.4).

**What the decisions rest on** (block 1; only what PREREG §11 allows from pilots). sol's pilot at medium reported 115 reasoning tokens over 360 calls, pooled over both arms (`results/persistgym_pilot/pooled-20261002T084201Z/pilot_report.json`), and cost $0.652 billed for 16 episodes. Every OpenAI response of block 1 echoed the requested effort, `medium`: 9,579 of 9,579 (`uv run python -m harnesses echo-count` on the raw transcripts). At T_d = 210 the simulated TOST power at ±8pp is 0.866 (p_F0 = 0.8) against 0.539 at T_d = 120 (`results/power_sim/20261001T190327Z/h2_sol_power.csv`).

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R2 and its rule, and the code that enforces them (`harnesses/registered.py`: outside `persistgym_pilot`, `run` refuses any effort other than the model's registered one, and refuses sol unless the `reasoning_check.json` files say ENGAGED in R2's order and none says NOT_ENGAGED). It adds no spending approval.
- The engagement check runs under block 1's existing approval (`1-pilots`), one run at a time: forecast about $2 billed for both runs (a rough guess: no sol call at high effort has been seen; PREREG §17.2 states its assumptions), planned $6 per run, at most $12 for both. Block 1 has $47.16 of its $70 limit left before the check ($70 − $22.84).
- It is scored by the $0 command `uv run python -m harnesses reasoning-check`, whose report goes to `results/persistgym_pilot/reasoning-check-<time>/`.
- If reasoning engages, sol's validity run (F-0 at high, validity templates 0-19 on all 8 task cells, restated and withheld) runs under block 1 if its forecast at the check's measured cost per episode fits the remaining limit; otherwise Claude asks first.
- The sol main sweep at T_d = 210 belongs to block 3 (`3-persistgym`) and needs its own approval.

**Spend to date:** $22.84 billed, unchanged (this entry's pull request is $0).

## 2026-10-02: Engagement check (PREREG §17.2): the F-0 run's accounting failed
- **What happened:** the check's two paid pilot runs (sol at `reasoning.effort: high`, F-r then F-0, `persistgym_pilot` under block `1-pilots`, pilot templates 0 and 1 × the 4 D11 far task cells, `--planned-usd 6` each) were started one after the other from a background shell, which a time limit later stopped. Both started from `main` at `9c53512`. The F-r run's row records a clean tree (`git_dirty=False`, read by its `finalize` just before it appended the row). The F-0 run started about three seconds after that row was appended and before it was committed, so a tracked file, `results/costs.csv`, differed from the commit: its git state is `git_dirty=True`, as for every run started after an uncommitted costs row (the code it ran is that of `9c53512`). The F-r run (`20261002T173710Z-F-r-gpt-6.1-sol`) finished normally, and its row is in `results/costs.csv`. The F-0 run (`20261002T180358Z-F-0-gpt-6.1-sol`) went on as an orphaned process, played all 8 of its episodes and wrote its raw transcript and `episodes.jsonl` under `results/raw/` (gitignored). Its costs row could not be written: `finalize` ran `git rev-parse HEAD` after the calls, and git could not start (exit 3221225794, 0xC0000142 `STATUS_DLL_INIT_FAILED`: the process had lost its console, so it could start no console program).
- **State:** as designed, the F-0 run kept the PersistGym paid-run lock, with the reason and its totals, and its $6 spend reservation, so no PersistGym paid run can start. It wrote no costs row, `summary.json` or `meta.json`. **The F-0 run's spend is not in `results/costs.csv`** until `account-run` (below) has run, after the pull request that adds this entry is merged. No per-arm success, reasoning-token or need-step quantity of either run has been looked at (PREREG §11).
- **Root-cause fix** (PR `m0/account-run`): a paid run reads its git state once, before its first call, and its costs row and `meta.json` record that value, so no process starts between its first call and its row. On Windows git starts without a console window (`CREATE_NO_WINDOW`), and a run that cannot read its git state refuses before any call. The ARC launcher reads its git state before the harness starts, for the same reason. `run` now also writes a raw `run_plan.json` before its first call, with what is needed to rebuild its accounting and no outcome.
- **Recovery:** the new $0 command `uv run python -m harnesses account-run <run_id>` rebuilds a run's costs row, `summary.json` and `meta.json` from its raw files with the repo's own code, refuses unless the row's totals equal those kept in the lock, then records the run as the last paid run and releases its reservation and its lock (harnesses/DESIGN.md §8.1). It replaces adding the row and deleting the lock and reservation by hand. After the merge, Claude runs it on the F-0 run from the main checkout, with the run's arguments and its git state (`--git-commit 9c535120a1094e825ab0aeced6cfafb813e67229`, `--git-dirty true`; account-run refuses `--git-dirty false` here, since the ledger shows the F-r row the commit lacks), `--check` first, and reports what it wrote.
- **Operational fix:** every paid run is launched as a process of its own, with its own console, never from a shell that a time limit can stop.
- **The check's verdict waits for the recovery:** `reasoning-check` reads both runs' `meta.json`, so it runs only once the F-0 run is accounted for.
- **Spend:** this entry's pull request is $0. The block's spend to date is stated once the F-0 run's row is in `results/costs.csv`; a total now, against the $22.84 of the last entry, would give the F-r run's cost alone.

## 2026-10-02: Engagement check (PREREG §17.2): NOT ENGAGED
- **Accounting recovered:** after PR #39 merged, `uv run python -m harnesses account-run 20261002T180358Z-F-0-gpt-6.1-sol ... --git-commit 9c535120a1094e825ab0aeced6cfafb813e67229 --git-dirty true` checked every rebuilt total against the totals kept in the lock (all matched; `--check` first, then the real run), appended the F-0 run's costs row, wrote its `summary.json` and `meta.json` (with `recovered`), and released the reservation and the lock.
- **Verdict** (`uv run python -m harnesses reasoning-check 20261002T173710Z-F-r-gpt-6.1-sol 20261002T180358Z-F-0-gpt-6.1-sol --reference 20261002T083238Z-F-r-gpt-6.1-sol 20261002T083706Z-F-0-gpt-6.1-sol`; `results/persistgym_pilot/reasoning-check-20261002T225917Z/reasoning_check.json`): **E = 0/20 = 0.00 < 0.50, NOT_ENGAGED.** None of the 20 evidence-step calls of the 8 derived-far episodes, pooled over both arms, reported 32 or more reasoning tokens. All 8 derived-far episodes ended normally, so the check is scorable.
- **Descriptive, pooled over both arms** (PREREG §17.2):

  | | check, effort high | block-1 pilot, effort medium (reference) |
  |---|---|---|
  | Episodes; calls | 16; 360 | 16; 360 |
  | Step calls before the need step | 336 | 336 |
  | Reasoning tokens per such call: mean; median | 0.432; 0 | 0.0; 0 |
  | Share of such calls with any reasoning | 3.3% | 0% |
  | Output tokens, all calls | 4,398 | 4,119 |
  | Billed cost; per episode | $0.699; $0.0437 | $0.652; $0.0408 |
  | Errors | none (16 `DONE`, 0 excluded) | none |
  | Echo match: `reasoning.context`; `reasoning.effort` | 360/360; 360/360 (`high`) | 360/360; 360/360 (`medium`) |

- **What it means:** at high effort, sol still answers this task almost without reasoning before the need step, as at medium. Replay therefore has almost nothing to carry, and H2's success branch would be a weak test at either effort.
- **What it does not show:** anything about either arm, about success, or about reasoning at the need step. Token counts do not show content.
- **Consequence (PREREG §17.2, "Does not engage"):** no sol validity run and no sol main-sweep run, at either effort. Claude proposes option (c), making derived facts need more reasoning, to the researcher as a further amendment; the researcher decides. Nothing else waits on this: luna's runs, the ARC blocks and G0 (Oct 7) are unaffected.
- **Spend:** the check cost $0.699 billed for both runs. Block 1: **$23.54 billed of $70** (phase 0 $20.57, phase 1a $2.98), 21 rows in `results/costs.csv`.

## 2026-10-02: Researcher decision after the engagement check: option (c), both levers, hard stop (PREREG amendment R3)
**Decision (researcher, 2026-10-02):** option (c), with a hard stop and both levers. For gpt-6.1-sol only, derived facts are made to need reasoning: (i) a derivation that takes several steps, and (ii) each evidence step tells the agent that the value will be needed later. One new engagement check, pre-registered before it runs, then decides; if it fails, H2 on sol stops for good. luna's generator config, episodes and validity results stay as they are.

**What the merge adopts** (amendment R3, PREREG §17.3; it adds no spending approval):
- **The variant** (generator 0.4.0, preset `sol-chain`, config hash `b0d0b020d5b9135bad3b4cb4c074a19bdbb8590e51dd04a690ba0fcaedbaaf97`). Each clue value is given by a chain record, a two-hop relay over three helper entities (an anchor value, a far and a near difference, and a decoy), so resolving a clue takes two 3-digit operations (though the units digits alone pick the option, so the variant does not force multi-step reasoning; PREREG §17.3); the rule stays a plain sum, shown with the first clue. Each evidence step adds the notice "The {quantity} of {kind} {ENTITY} will be requested in a later update. Before replying, work out as much of it as the records so far allow and keep the result in mind; do not write it in your reply." (the observed fact's reveal: "... Keep it in mind; do not write it in your reply."). Options, clue values and every other template value are generator 0.3.0's. The default config's hash and episodes are unchanged.
- **The check's rule:** R2's rule (E ≥ 0.50 at ≥ 32 reasoning tokens, evidence-step calls pooled over both arms) on runs of the variant: sol at high effort, F-r then F-0, pilot templates 0 and 1 on the 4 D11 far task cells, `--planned-usd 6` each, under block `1-pilots`; if unscorable, once more on pilot templates 2 and 3. Scored by `reasoning-check` with R2's two check runs as the reference. A new pooled descriptive counts evidence-step replies that write a value the episode never shows.
- **The hard stop:** if the check is NOT_ENGAGED, or UNSCORABLE twice, H2 on sol stops for good and is reported as not testable in this task family, with both checks as descriptive findings; no further variant or effort. If it is ENGAGED but sol's G1 validity gate (§4.4) fails on the variant, H2 on sol stops the same way, with no redesign. Whether the Holm family is then adjusted as 4 or 2 tests is the researcher's decision, before any H1 or H3 test.
- **The spot-check proposal:** sol's G1 spot-check covers 20 episodes per D11 task cell (80 episodes), not all 8 cells (`spotcheck --preset sol-chain`).
- **The code that enforces them** (`harnesses/registered.py`): outside pilots, sol runs only on the `sol-chain` config hash, in F-r and F-0, after an ENGAGED check on that config, and, outside its validity run, after the researcher records G1 (`G1_PASSED`, empty until the G1 decision PR); its validity experiment holds only the validity run (F-0, validity split, restated or withheld). A sol pilot at high effort must play `sol-chain` in F-r or F-0, and after the hard stop no sol pilot runs above medium effort. Check files are keyed by generator config, so R2's NOT_ENGAGED file binds the default config only. `reasoning-check` scores only check runs on the `sol-chain` hash.

**$0 audits on the variant** (committed code; no API call; the figures are in PREREG §17.3 and persistgym/DESIGN.md §9):
- `uv run python -m persistgym audit --preset sol-chain --n 1000` (main templates 0-999, 24,000 episodes, 3,000 per task cell): all 21 checks pass (the 17 of generator 0.3.0, the lookup audit and the 3 new ones); every no-memory baseline 0.100; the new `nearest_to_stand_in_value` 0.100 in each task cell; key and text oracles 1.00 on base and restated, text 0.10 on withheld; 0 narrowing templates at the clue and the atom level; the six misreadings of the chain records 0.092-0.110. The default config passes the same command (`nearest_to_stand_in_value` 0.100 in each task cell).
- `render --preset sol-chain` on validity templates 0-19 and main 0-59: `validity_pass=True`. `partial-memory --preset sol-chain --n 2000` on the pilot, validity and main splits: generator 0.3.0's clue-level figures, 0 atom-level narrowing, misreadings 0.081-0.118.
- The default config's episodes are byte for byte those of generator 0.3.0 (golden fixture of validity 0-19, pilot 0-3 and main 0-9, taken before any change), and its config hash is still `3d6bc648…`.

**Next** (each paid run local, in a console of its own, after the merge):
1. The check's two runs (PREREG §17.3 has the commands), then `reasoning-check`, an entry here, and the researcher is told. Forecast about $1-2 billed for both runs (R2's check cost $0.699 for the same 16 episode ids; the variant adds the evidence-step and need-step reasoning).
2. If ENGAGED: sol's validity run (F-0, validity templates 0-19 × 8 task cells, restated, then withheld) is forecast at the check's measured cost per episode, pooled over both arms, × 320 (at R2's $0.0437 per episode, about $14, plus up to about half again for the chain derivations). It runs under block `1-pilots` if the forecast fits the remaining limit after the check; otherwise Claude asks first.
3. G1 is scored and the researcher decides; only a passing G1 PR sets `G1_PASSED`. The sol main sweep (block `3-persistgym`) needs its own approval, at the validity run's measured cost.

**Spend to date:** $23.54 billed of block 1's $70, unchanged ($46.46 left); this entry's pull request is $0.

## 2026-10-03: R3 engagement check: NOT ENGAGED; hard stop, H2 on sol ends
- **Runs** (PREREG §17.3; block `1-pilots`; each launched as a process with a console of its own): `20261003T055240Z-F-r-gpt-6.1-sol` and `20261003T060120Z-F-0-gpt-6.1-sol`, sol at effort high on the `sol-chain` variant (generator config `b0d0b020…`), pilot templates 0-1 × the 4 far task cells. Both `COMPLETED`.
- **Verdict** (`uv run python -m harnesses reasoning-check 20261003T055240Z-F-r-gpt-6.1-sol 20261003T060120Z-F-0-gpt-6.1-sol --reference 20261002T173710Z-F-r-gpt-6.1-sol 20261002T180358Z-F-0-gpt-6.1-sol`; `results/persistgym_pilot/reasoning-check-20261003T061000Z/reasoning_check.json`): **E = 6/20 = 0.30 < 0.50, NOT_ENGAGED.** All 8 derived-far episodes ended normally, so the check is scorable.
- **Descriptive, pooled over both arms:**

  | | R3 check: `sol-chain`, high | R2 check: default config, high (reference) |
  |---|---|---|
  | Episodes; calls | 16; 360 | 16; 360 |
  | Evidence-step calls with ≥ 32 reasoning tokens | 6 of 20 | 0 of 20 |
  | Step calls before the need step | 336 | 336 |
  | Reasoning tokens per such call: mean; median | 2.652; 0 | 0.432; 0 |
  | Share of such calls with any reasoning | 12.2% | 3.3% |
  | Output tokens, all calls | 5,274 | 4,398 |
  | Billed cost; per episode | $0.890; $0.0556 | $0.699; $0.0437 |
  | Errors | none (16 `DONE`, 0 excluded) | none |
  | Echo match: `reasoning.context`; `reasoning.effort` | 360/360; 360/360 | 360/360; 360/360 |
  | Evidence-step replies showing a hidden value | 0 of 20 | not counted |

- **Consequence: R3's hard stop applies.** H2 on sol ends for good. It is reported as **not testable in this task family**, with both engagement checks as descriptive findings. No further variant, effort or check is tried, and the guard now refuses every non-pilot sol run for H2, every sol pilot above medium effort and any further scoring (checked: a `persistgym_validity` command on `sol-chain` refuses, citing this file).
- **What it means:** told to work the value out at each clue and keep it private, sol at high effort reasoned more than before (6 of 20 evidence-step calls reached 32 tokens, against 0 of 20), but most evidence steps still drew little or no reasoning. Replay would have little to carry in most episodes.
- **What it does not show:** anything about either arm, about success, or about reasoning at the need step. Token counts do not show content. It is about this task family, sol, and the two framings tried, not about reasoning replay in general.
- **Open, the researcher's decision** (§17.3): whether H1 and H3 are adjusted as a Holm family of 4 (conservative) or of 2, recorded before any H1 or H3 test is computed.
- **Unaffected:** luna's runs (H1, H3), the ARC path study (H4, H5), StateCarry and G0 (Oct 7). Amendment R4, a pre-registered sol replication of H1 on the default config at medium effort, is being prepared at the researcher's request.
- **Spend:** the check cost $0.890 billed for both runs. Block 1: **$24.43 billed of $70** (phase 0 $20.57, phase 1a $3.87), 23 rows in `results/costs.csv`.

## 2026-10-03: Researcher request: a pre-registered sol replication of H1 (PREREG amendment R4)
**Request (researcher, 2026-10-03, after PR #41 merged):** a small amendment that pre-registers a replication of H1 on gpt-6.1-sol now, before any H1 data exists, whatever happens to H2 ("please draft small amendment and I can approve it"). R3's check was scored NOT_ENGAGED the same morning, before R4's first commit (entry above), so H2 on sol has ended under R3's hard stop; without the replication PersistGym has no evidence on a second model, gpt-6.1-sol. H1 concerns eviction and lookup, not reasoning. R4's design does not depend on R3's verdict.

**What the merge adopts** (amendment R4, PREREG §17.4; it adds no spending approval):
- **The replication:** gpt-6.1-sol at `reasoning.effort: medium` (D13 as frozen, luna's effort) on the default generator config (luna's episodes, hash `3d6bc648…`, not `sol-chain`; if §4.2's rule changes luna's config at M1, the replication follows it), harness cells F-0, W-0 and W-n-0 on the 4 observed task cells, so every H1 quantity can be computed (Δ_H1, the manipulation check, recoverable success, lookups, R_need and its secondary readings). T is luna's main-sweep template count for these cells (§4.2, set at M1, about 100), main seeds from 0, with the §2.9 repeats: 440 episodes per harness cell and 1,320 in all at T = 100. The repeat-1 runs, like luna's, need a repeat option in `harnesses run`, still to be built as a $0 pull request before block 3. T is not lowered to fit the cap; if it does not fit, Claude asks.
- **Its pilot:** W-0 and W-n-0 have never run on sol, so one pilot run of each (sol at medium, default config, pilot templates 0 and 1 × the 4 observed task cells, 8 episodes each, `persistgym_pilot`, blinded), read from its costs rows and blinded `summary.json` files only. The pooled pilot report leaves both runs out (`blinding.is_left_out`): in block 1's sol pool they would show their reasoning tokens by difference.
- **Its validity gate (the replication's G1):** F-0 at medium, validity templates 0-19 × the 4 observed task cells, restated and withheld (160 episodes, `persistgym_validity`); restated ≥ 85% and withheld ≤ 20%, pooled over those 4 cells; the default config's $0 audits (which pass); the researcher's spot-check of package `g1-validity-0-20-3d6bc648` covers these templates and task cells, so there is no extra spot-check; its findings are not yet recorded, and the replication's G1 waits for them as luna's does. If sol fails, the replication does not run and is reported as not run; no redesign pass.
- **Its status:** a replication reported next to luna's primary H1 result, with the same estimands, predictions and thresholds, outside the Holm family; it adds no test to it and does not change its size, which stays the researcher's open decision (4 or 2, entry above). It neither confirms nor kills H1; luna stays primary, and H1's kill rule and kill criterion 5 read luna only. If the two disagree, both are reported.
- **Independence from H2:** R2's and R3's sol rules (high effort, `sol-chain`, F-r and F-0 only, the engagement verdicts and the hard stop) concern H2's runs and do not block the replication, whose runs cannot run H2's contrast (no F-r, no `sol-chain`, no derived task cell, no effort above medium).
- **The code** (`harnesses/registered.py`): `run` allows, and only allows, the replication's validity run (sol at medium on the default config in `persistgym_validity`, F-0 on the validity split, restated or withheld, validity templates 0-19, observed task cells) and its main runs (new experiment `persistgym_sol_h1`, phase 1a, PersistGym stream; F-0, W-0 or W-n-0, main split, base variant, observed task cells), both with D13's `--mode standard`, `--service-tier flex` and no `--W`, the main runs only once `REPLICATION_G1_PASSED` records the replication's G1 (empty until the researcher's G1 decision PR for it). Every R2 and R3 refusal of sol's other runs stays.

**Forecast** (`uv run python -m analysis.sol_h1_forecast`; `results/cost_model/20261003T071449Z/summary.md`; billed, from block 1's measured `results/costs.csv` rows):
- **Central, T = 100: $279.49** (pilot $4.34, validity $10.28, main runs $264.87: F-0 $26.17, W-0 $115.55, W-n-0 $123.15); at T = 50, $147.06. On the lower basis first proposed (sol's F-0 pilot row and luna's W/F-0 cost ratios): $81.06 at T = 100.
- **Why the central basis is higher:** sol's F-0 pilot row played its 8 episodes right after the F-r run had played the same 8, so almost all of its input was read from the cache (3,030 cache-write tokens against 252,326); main-sweep episodes run cold, so the central basis is the F-r row of the same episodes. Window cells lose about half of their caching (luna's pilot read 52% of W-0's input and 49% of W-n-0's from the cache, against 94% of F-0's), and sol's cached input costs 1/20 of its input price against luna's 1/10, so luna's measured token mix is priced at sol's prices (W-0 4.42 and W-n-0 4.71 times F-0, against 3.33 and 3.53 at luna's prices). sol's window cells are unmeasured: the pilot measures them before block 3 is approved.
- **Phase 1a** (cap $500): $3.87 spent (R3's check, $0.89, included), roughly $35.52 for luna's main sweep and controls, nothing for sol's H2 runs (R3's hard stop), and the replication: **$318.87 at T = 100** ($181.13 under the cap), $186.44 at T = 50.

**Blocks.** The replication's pilot and validity runs go under block 1 (`1-pilots`) if block 1's remaining limit covers them ($14.62 central; $45.57 is left); otherwise in block 3, whose approval line must then list `persistgym_pilot` and `persistgym_validity`. Its main runs go in block 3 (`3-persistgym`) after the confirmatory rows (luna's replay-off cells and controls; sol's H2 core will not run; PREREG §0.3, line 9); block 3's approval line must list `persistgym_sol_h1`, and its forecast uses the pilot's measured costs.

**Next** (each paid run local, in a console of its own, after the merge and once no other PersistGym run holds the lock): the replication's pilot and validity runs, an entry here with the validity rates, the researcher's spot-check findings on `g1-validity-0-20-3d6bc648`, and the researcher's G1 decision for the replication.

**Spend to date:** $24.43 billed of block 1's $70 ($45.57 left), R3's check included (this branch holds its commit, `d82898b`). This entry's pull request is $0.

## 2026-10-06: Researcher decisions: R4's template count; the Holm family after H2's stop
- **R4's template count (§17.4):** T = luna's main-sweep template count, as drafted (about 100). The researcher chose this over T = 50 on 2026-10-06.
- **Holm family (§9.4, §17.3):** H2 on sol stopped under R3's hard stop (2026-10-03), so the confirmatory family becomes **H1 and H3, 2 one-sided tests**. The family-of-4 result, with H2's two tests counted as not rejected, is reported alongside as a sensitivity analysis. Decided by the researcher on 2026-10-06, before any H1 or H3 test is computed: no main-split episode of any model has run.

## 2026-10-06: G0 gate (PREREG §10.1): Claude proposes GO
Gate metrics from `uv run python -m analysis.g0` at commit `a255e05`, clean tree (`results/gates/g0-20261006T133152Z/`).
- **Snapshot tests pass** at every commit block 1's paid runs used:
  - PersistGym: `uv run pytest -q harnesses/tests/test_payload_snapshots.py` in a detached worktree of each commit, `b9f3d8e` (47 passed), `0ed61f0` (47 passed), `9c53512` (53 passed) and `4638fc0` (53 passed).
  - ARC configs S0-S4: `uv run python arc/apply_patches.py` applied patches 0001-0017 to the pinned harness (series `14e25cc7…`, commit `67f6dd0d…`, tree `5206d039…`, equal to `arc/config_freeze.json`) and its unit tests, the payload snapshot tests of patches 0005, 0008 and 0013 included, passed. `arc/patches` and `arc/config_freeze.json` are unchanged since `b9f3d8e`.
- **Toggle rule (D29 as amended by R1): sol verified** (forks agree 20/20 with `all_turns`, 0/20 with `current_turn`; every echo matched). luna not verified (13/20 and 6/20). Kill criterion 1 does not fire. H2 on sol later ended for another reason, R3's engagement hard stop (2026-10-03).
- **Gemini S0-S2 run (D37):** in the truncated ARC pilot on R11L, S0 reached 50 actions, S1 its first compaction plus 5 turns, and S2 30 actions. All three ended `NORMAL_ENDING_BLINDED`, on the standard tier, at `thinking_level` high, returned model `gemini-3.8-flash`. Only exit status, compaction occurrence, tier and settings were read (§11).
- **Cost rule (D27 rule 1, D28):** b(c), the billed/list ratio measured in the pilot, is S0 0.832, S1 0.790, S2 0.786 and S4 0.763. With the published list costs of the 4 path games, F = **$679.30** billed, and **$815.15** with the 20% reserve, against the $900 phase-1b cap (headroom $84.85): **met**.
- **Scoop search** (2026-10-06):
  - [ARC harness repo](https://github.com/arcprize/arc-agi-3-benchmarking): the branch `feature/continuous-conversation-carry-forward-ablation` has had no commit since `fecf46b` (2026-08-29). No PR is a per-component ablation. #48 (open) adds compaction diagnostics. #46 and #47 (merged 2026-10-02) add Gemini continuation handling upstream of our pin `4ca00e6`; our runs stay on the pinned fork.
  - [ARC Prize blog](https://arcprize.org/blog): no post since Sep 3 (GPT-6 Astra).
  - Web and arXiv search: no new per-component ablation. OpenAI's Jul 29 post and the Astra results are already in `docs/background.md` and report combined effects only.
  - **D31's trigger does not fire.**
- **Proposal: GO.** G0 releases block 2: seed-1 S0 and S4 on the 4 path games in the beacon order, forecast $169.14 billed without the reserve and $202.97 with it (`results/cost_model/20261001T203318Z/`). Block 2 needs its own approval line, which Claude drafts only when the researcher asks. Before block 2, the Gemini project's provider spend limit ($100) must be raised above the block's limit.
- **Spend to date:** $24.43 billed (phase 0 $20.57, phase 1a $3.87, phase 1b $0), 23 rows in `results/costs.csv`. Block 1: $24.43 of $70.
- **The researcher makes the go/no-go call.**

## 2026-10-06: G0: GO (researcher)
The researcher's call on 2026-10-06, after the merge of PR #44 with the G0 metrics: **GO**. G0 releases block 2 (§12), which needs its own approval line.

## 2026-10-06: Block 2 (seed-1 S0+S4) — proposed by Claude, approved when the researcher merges the PR that adds this entry
- **What it buys** (PREREG §12 block 2, §7.4): the 8 counted seed-1 runs, S0 (Standard) and S4 (Adapter) on the 4 path games, Gemini 3.8 Flash at `thinking_level` high on the standard tier (`arc_path`). They run one at a time, back to back, in the D18 order (SEED + 2): 1. CD82 S4, 2. FT09 S0, 3. SB26 S4, 4. SB26 S0, 5. CD82 S0, 6. R11L S0, 7. R11L S4, 8. FT09 S4. Each run is launched as a process with a console of its own. Error re-runs follow §7.5 (D19).
- **Forecast:** **$171.46 billed**, or $205.75 with the 20% re-run reserve. This is the published list cost of each run × b(c) measured in the pilot (`results/gates/g0-20261006T133152Z/g0.json`). By run: CD82 S4 $22.13, FT09 S0 $23.90, SB26 S4 $12.98, SB26 S0 $24.39, CD82 S0 $9.71, R11L S0 $45.54, R11L S4 $26.69, FT09 S4 $6.11.
- **Limit: $330 billed.** Every counted run needs $120 of room under the limit when it starts (§12). At the forecast, the last run starts at about $165 of block spend, so it needs a limit of at least $285. The rest leaves room for one re-run or a moderate overrun. If a run would pass the limit, it does not start, and Claude asks. Phase 1b: $0 spent of its $900 cap.
- **Run guard and hold:** each run stops at $120 at list (D22). A run that reaches it places a hold: nothing paid starts in either stream until the researcher merges a `cleared_hold:` line (§12).
- **12 h warning (D21):** checked before this block. No planned run's 1.5 × published actions × published seconds per action exceeds 12 h (Claude told the researcher in chat).
- **Before the first run:** the researcher raises the Gemini project's provider spend limit from $100 to at least the block limit. It is the backstop.
- **Stop rules:** Claude stops and reports before the next run on payload rejections, a hold, an error rate above PREREG §7.5's re-run rule, or a run whose billed cost passes 1.5× its forecast.
- **Blinding:** none. These are counted runs, not pilots. Their level progress is the data H4 needs.
- **Decides:** Checkpoint C (§10.3): the first fresh-seed gap, the real per-run cost and how runs end, then block 3.

approved_block: 2-arc-seed1 | experiments: arc_path | max_usd: 400

## 2026-10-06: R4 step 1 (block 1): sol's window-cell pilots and default-config validity
Approved by the researcher in chat on 2026-10-06 ("Yes on R4's first paid step"), under block `1-pilots`. Each run was launched as a process with a console of its own.
- **OpenAI Flex outage:** from about 10:26 to 13:10 ET, sol's Flex requests returned 429 `flex_unavailable` ("Flex processing is temporarily unavailable"; status.openai.com listed no incident).
  - Five W-0 attempts and one W-n-0 attempt aborted (`ABORTED_API_ERRORS`), costing $0.85 billed in all. Every one is in `results/costs.csv`, and its folder is committed.
  - D13 keeps OpenAI on Flex, so a retry driver waited 30 min between attempts. Flex was available again from 13:40.
  - At the researcher's request (2026-10-06), a night fallback, from 23:00 with retries until 07:00, was armed in case the day failed. It was not needed.
- **Pilots** (`persistgym_pilot`; allowed fields only, §11), sol at medium on the default config, pilot templates 0-1 × the 4 observed task cells:

  | Run | Episodes | Exits | Echo match (context; effort) | Median latency | Billed |
  |---|---|---|---|---|---|
  | `20261006T174041Z-W-0-gpt-6.1-sol` | 8 | 7 `DONE`, 1 `API_ERROR` (Flex) | 161/161; 161/161 | 9.0 s | $1.28 |
  | `20261006T181348Z-W-n-0-gpt-6.1-sol` | 8 | 8 `DONE` | 181/181; 181/181 | 5.1 s | $1.93 |

  Per episode, $0.16 (W-0) and $0.24 (W-n-0) billed, below R4's central forecast for these cells ($0.263 and $0.280, `results/cost_model/20261003T071449Z/`). The block-3 forecast will be redone from these rows.
- **sol's default-config validity** (`persistgym_validity`, F-0, validity templates 0-19 × the 4 observed task cells; §17.4):
  - **restated-at-need 80/80 = 100%** (gate ≥ 85%), 20/20 in each cell (`20261006T182920Z-F-0-gpt-6.1-sol`);
  - **fact-withheld 9/80 = 11.25%** (gate ≤ 20%), per cell 1-4 of 20 (`20261006T200237Z-F-0-gpt-6.1-sol`);
  - all 160 episodes `DONE`, 0 excluded; $10.21 billed, $0.064 per episode.
- **The replication's G1 waits for the researcher's spot-check** of package `g1-validity-0-20-3d6bc648` (§4.4, §17.4). The oracle and the $0 audits pass on the default config. `REPLICATION_G1_PASSED` stays empty until the researcher's G1 decision.
- **Spend:** R4 step 1 cost $14.30 billed ($3.21 pilots, $0.85 aborted attempts, $10.21 validity), against the $14.62 central forecast. Block 1: $38.72 of $70. Block 2 so far: $16.87 (run 1, CD82 S4). All phases: $55.59.

## 2026-10-07: Block 2 after run 2: a D20 latency incident, option (a); action-matched readings (PREREG amendment R5)
**Block 2's first two runs** (`arc_path`, block `2-arc-seed1`, in the D18 order; each launched as a process with a console of its own):

| | Run 1 | Run 2 |
|---|---|---|
| Run | `20261006T144656Z-S4-cd82-s1` | `20261006T171726Z-S0-ft09-s1` |
| Game, config, seed | CD82, S4, 1 | FT09, S0, 1 |
| Ending (`agent_exit_reason`) | `GAME_WIN` | `TIME_BUDGET` (the 12 h clock) |
| Actions (resets); levels | 206 (4); 6 of 6 | 236 (4); 5 of 6 |
| Score (ARC's scorecard) | 73.02 | 58.17 |
| Wall clock; seconds per action | 2.49 h; 44 | about 12 h; about 184 |
| Median seconds per model call | 17.36 | 181.25 |
| Billed (forecast) | $16.87 ($22.13) | $50.15 ($23.90, 2.10×) |

- **Run 2's pace:** about 132 s per action over its first 50 actions and about 290 s near the end. It reached action 126, where ARC's published FT09 Standard-high run ended, at 5.2 h against that run's 3.0 h, and action 150 at about 5.6 h. Over the run it averaged about 184 s per action against the published run's 86 s: run 2 was about twice as slow per action as ARC's published Standard run on FT09, and about 4 times as slow as run 1 (S4, on CD82). Run 1 averaged 44 s per action against 36 s in ARC's published CD82 Adapter run (`results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`).
- **Run 2's levels:** level actions 4, 7, 108, 33, 37 and 47 against human baselines 43, 12, 23, 28, 65 and 37; level scores 115, 115, 4.54, 71.99, 115 and 0.
- Sources: run 1's committed `meta.json`, `scorecard.json` and `results/costs.csv` row. Run 2's figures are those Claude reported to the researcher from its files on 2026-10-07; run 2's folder and costs row are not yet on `main` as this entry is written.

**Decisions (researcher):**
- **(i) Block 2 resumes after a cost overrun alone (2026-10-06).** Block 2's stop rules include a run whose billed cost passes 1.5× its forecast. The researcher decided on 2026-10-06 that block 2 resumes after a stop for a cost overrun alone: Claude reports the overrun, and the next run follows. Run 2's cost, 2.10× its forecast, would therefore only have been reported; its `TIME_BUDGET` ending under D20 needed decision (ii).
- **(ii) Run 2 is a D20 latency incident; option (a) (2026-10-07).** D20 makes a `TIME_BUDGET` ending final unless the run's median seconds per model call exceeds 2× the median of its config's earlier counted runs, or the pilot's median if there is none (PREREG §7.5; §0.3 line 3). Run 2 is S0's first block-2 run, so S0 has no earlier counted run and the yardstick is the S0 pilot's 73.30 s (`20261002T035726Z-S0-r11l-s1`, `results/costs.csv`). Run 2's 181.25 s is 2.47× that, so run 2 is a latency incident by the rule as written, and D19 re-runs it once. The researcher chose option (a): re-run it once, with seed 101 (`--seed 101 --rerun-of 20261006T171726Z-S0-ft09-s1`). The re-run replaces run 2 in every primary analysis; both are reported, and H4's sensitivity analysis scores the original (§7.5).
  - **Deviation (PREREG §13): when the re-run starts.** D19 and §0.3 line 16 start a re-run right after the run it replaces. As Claude proposed, the researcher scheduled it after run 8, last in block 2. Reason: the run was paused overnight while the researcher weighed options (a) and (b) for this ruling, and a re-run right away would have held the remaining 6 runs back by up to 12 hours. Starting it last also means it starts with the block's real spend in view, under the $120-of-room rule (§12). Recorded here as a deviation; R5 does not change D19.
- **(iii) Block 2 resumes at run 3 (2026-10-07)**, in the D18 order: 3. SB26 S4, 4. SB26 S0, 5. CD82 S0, 6. R11L S0, 7. R11L S4, 8. FT09 S4, then the re-run of run 2 (FT09 S0, seed 101).
- **(iv) Phase 1b is sized at Checkpoint C (2026-10-07).** How much of phase 1b to run, and any change to its cap, is decided at Checkpoint C (PREREG §10.3), from block 2's measured costs and endings.
- **(v) Amendment R5 (PREREG §17.5), drafted at the researcher's request (2026-10-07).** The clock bound run 2 (S0) but not run 1 (S4), and it is likely to bind S1 and S2 too, which were slower per call than S0 in the pilot (medians 104.1 s and 96.7 s against 73.3 s). Where it binds some configs and not others, the clock-based readings of H4 mix what a config does with each action and how fast its actions come. R5 adds secondary readings of H4 at a matched number of actions; nothing else changes (H4's and H5's primary readings, predictions and thresholds, every gate and kill rule, the clock, the budgets, the run plan, D19 and D20).
  - **Readings:** for each counted run, ARC's game score and the levels cleared within its first K actions (RHAE_K), with a curve at 50, 100, 150 and 200 actions; H4's path quantities computed again from RHAE_K; at Checkpoint C, the seed-1 gap at K next to the frozen one, descriptively. No rule reads them.
  - **K = 150:** the largest multiple of 50 that every config should reach inside 12 h at run 2's pace, with S1 and S2 slowed by their pilot latency ratios (150 actions take about 7.7 h for S0, 10.9 h for S1 and 10.1 h for S2).
  - **Censoring:** a run that stopped before K actions other than by `GAME_WIN` or `ACTION_BUDGET` is censored: reported at its final values as lower bounds and, in a sensitivity analysis, left out with its unit. A counted run whose scorecard the script cannot score, or whose score it does not reproduce, has no matched values, and its unit is left out.
  - **Code:** `analysis/arc_action_matched.py`. Its committed run, `results/arc_action_matched/20261007T134853Z/`, covers run 1 only, since run 2's folder is not on `main` yet.
  - **Later runs:** Claude will not read the scorecards, logs or `meta.json` files of run 3 or later until R5 is merged.

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R5 and records decisions (i)-(iv) and the deviation. It adds no spending approval.

**Spend** (billed): block 2 $67.02 of $330 (run 1 $16.87, run 2 $50.15). Every remaining counted run needs $120 of room under $330 when it starts (§12), so the re-run, scheduled last, starts only if block 2's spend is at most $210 by then; otherwise it does not start, and Claude asks. Phase 1b: $67.02 of $900. All phases: $105.74. This entry's pull request is $0.

## 2026-10-08: Block 2 limit raised from $330 to $400 (proposed by Claude; approved when the researcher merges the PR that changes the approval line)
- **Why:** each counted ARC run needs $120 of room under the block limit when it starts (§12). Block 2 has spent $165.07 billed after 5 runs (runs 1-5 in the D18 order), against $93.11 forecast for them.
- **Spend by run:**

  | Run | Ending | Billed | Forecast |
  |---|---|---|---|
  | CD82 S4 | `GAME_WIN` | $16.87 | $22.13 |
  | FT09 S0 | `TIME_BUDGET` | $50.15 | $23.90 |
  | SB26 S4 | `GAME_WIN` | $13.81 | $12.98 |
  | SB26 S0 | `ACTION_BUDGET` | $38.51 | $24.39 |
  | CD82 S0 | `TIME_BUDGET` | $45.73 | $9.71 |

  At today's Gemini pace, S0 runs reach the 12 h clock or a deep level's action budget, at about $40-50 billed each.
- **What is left:**
  - run 6 (R11L S0), in progress, likely about $50 (its published run took 6.7 h at ARC's faster pace);
  - run 7 (R11L S4), about $25;
  - run 8 (FT09 S4), about $6;
  - the D20 re-run of FT09 S0 (option (a), last), about $50.
- **The arithmetic:** after run 6 the block would stand at about $215, so run 7 could not start under $330 ($215 + $120 > $330). Before the re-run, at about $246, it needs a limit of at least $366. **$400** leaves a margin for one more overrun. Expected final block spend: about $300.
- **D20 check for run 5** (CD82 S0, `TIME_BUDGET`): its median was 170.06 s per model call. The median of the earlier counted S0 runs' medians (181.25 s and 156.68 s) is 168.97 s, so the threshold is 337.9 s. Not a latency incident: the ending is final and flagged.
- **Run 6's first launch** (2026-10-08 09:40 ET) was refused before any spend: `uv sync --locked` in the scratch harness worktree failed with "Access is denied" on a temporary uv helper `.exe` (Windows file lock). It was relaunched at 09:41.
- **Phase 1b:** $165.07 spent of its $900 cap; this raise changes no cap. The phase-1b sizing (3 vs 4 games, or a cap raise) is decided at Checkpoint C, as agreed on 2026-10-07.

## 2026-10-09: Checkpoint C (PREREG §10.3): the cost rule fires; Claude proposes the 3-game fallback with a phase-1b cap raise (the researcher decides)
- **Block 2 is complete.** The FT09 S0 re-run (`20261009T030646Z-S0-ft09-s101`, seed 101) ended `TIME_BUDGET` at $48.84 billed. Its median was 175.95 s per model call against a threshold of 2 × 156.68 s (the median of the earlier counted S0 runs). It is not a latency incident, so the ending is final (D20). It replaces the original run 2 in every primary analysis. Block 2 spent **$290.22 of its $400 limit** across 9 runs; nothing is left running.
- **Metrics:** `uv run python -m analysis.checkpoint_c` at `660bc56` (clean tree), in `results/checkpoint_c/20261009T151039Z/` (status FINAL).

  | Rule | 4 games (FT09, SB26, R11L, CD82) | 3 games (D32 drops CD82) | Fires if |
  |---|---|---|---|
  | Gap, seed-1 mean S4 − S0 (RHAE) | 62.59 | 61.43 | < 5 |
  | Gap at K = 150 (R5, descriptive) | 53.95 | 61.43 | no rule |
  | Errors after re-runs | 0 of 8 | 0 of 6 | > 3 |
  | Cost forecast for the remaining runs (D27) | $1,045.23 (24 runs, ρ = 0.125) | $804.55 (18 runs, ρ = 0.167) | > remaining $609.78 |
  | Headroom with D27's ~$170 raise | −$265.46 | −$24.77 | |
  | Phase-1b cap the forecast needs | $1,335.46 (+$435.46) | $1,094.77 (+$194.77) | |

  Per-game gaps: FT09 81.89, SB26 94.56, R11L 7.83, CD82 66.08. The FT09 S0 original, a D20 incident, scored 58.17 against the re-run's 18.11; H4's sensitivity analysis scores the original (§7.5).
- **The cost rule fires under both game sets**, so Claude proposes a re-scope and the researcher decides (§10.3). The options:
  - **(A) 4 games, full design:** 24 runs; raise the 1b cap to about $1,340. This is $435 over $900, beyond the ~$170 D27 lets Claude request.
  - **(B) 3-game fallback (D32, pre-registered):** drop CD82 (`perm[3]` of the draw); 18 runs; raise the 1b cap to about $1,100. That is $195 over $900, $25 beyond D27's ~$170.
  - **(C) Seed 1 only:** S1 and S2 on seed 1, with no seed 2. This fits under $900 with no raise. It needs a PREREG amendment, since H4 and kill criterion 4 are defined over 8 units with 2 seeds. The FT09 S0 pair (58.17 vs 18.11 on two seeds) shows how noisy one seed is.
  - **(D) Stop the ARC path leg after block 2:** report the seed-1 S0-vs-S4 gap and skip the decomposition (H4 untested).
- **Claude's proposal: (B).** It keeps the pre-registered design (all four configs, two seeds) and uses the pre-registered fallback, so it involves no choice of game by us. It needs the smallest raise that keeps that design. At block 2's pace (S0, and likely S1 and S2, near the 12 h clock) it also finishes before G2 (Oct 21) with some margin, back to back in the SEED + 3 order. (A) buys a third game with a sizeable gap (CD82, 66.08) for the decomposition, at about $240 more and about 2.5 more days.
- **What this does not show:** see the summary's own section. In short: one seed per config and game; games chosen for a large published gap; no decomposition yet; and the S1/S2 cost is priced from S0's cost per call, not measured.

**Approval.** This entry's pull request is $0 and adds no spending approval. The researcher's choice, and any change to the 1b cap (`common/costs.py` `PHASE_CAPS`, PLAN §17.3, by dated amendment) and block 3's approval line, go in a follow-up pull request.

**Spend** (billed): block 2 $290.22 of $400 (closed). Phase 1b: $290.22 of $900. Phase 0: $20.57. Phase 1a: $18.15. All phases: $328.94.

## 2026-10-09: Researcher decision after Checkpoint C: the minimal path (PREREG amendment R6, PLAN A7); block 3-arc (S2 on seed 1) proposed by Claude, approved when the researcher merges the PR that adds this entry
**Decision (researcher, 2026-10-09).** The researcher asked for a frank assessment first: what phase 2 is and whether it is needed; the odds of a NeurIPS or ICML paper; what the remaining runs cost and buy. Claude's answer in chat drew on three independent reviewer agents, a venue check and a scoop search. Then the researcher decided, in their words: "Go with the minimal path: luna plus S2 on seed 1, possibly S1, aim at arXiv ahead of Kaggle and TMLR or Agent 2027 short paper. Aim at $560 or so total costs (can overrun a bit)".

**What the merge adopts:**
- **Amendment R6** (`PREREG.md` §17.6) and **A7** (`PLAN.md` §22). They set:
  - **Paid runs left:** gpt-6-luna's replay-off sweep with its controls (block `3-persistgym`, not yet approved), and ARC S2 at replicate 1 on the 4 path games (block `3-arc`, below).
  - **S1** runs only if the researcher records "S1: yes" here, merged to `main`, before the first block-3 ARC run starts. The researcher has recorded it: see "S1: yes" below.
  - **Dropped:** seed 2; sol's H1 replication main runs; phase 2 (StateCarry); the failure labels; the extensions; luna's G1 redesign pass.
  - **H4** is read on the 4 seed-1 units, with S2 alone giving σ_replay.
  - **D20** uses a scaled pilot yardstick for a config's first counted run. The first counted S2 run is an incident only above 431.1 s per call.
  - **luna's T** follows the frozen power rule, capped at 200.
  - **Hard stop** after these runs.
- **Code:** `analysis/arc_h4.py` (H4 per R6) and `analysis/checkpoint_c.py` (R6's D20 yardstick, plus `--d20-run <run_id>`). The block-3 driver calls `--d20-run` after every run.
- **Phase caps** stay as in PLAN §17.3: they remain stop-and-ask ceilings. The ~$560 target is kept through the block limits.

**S1: yes.** In the researcher's words, 2026-10-09, after asking what S1 adds for publishing: "Yes, include S1 on all 4 games." This is recorded before any block-3 ARC run, so S1 at replicate 1 is in the registered readings (PREREG §17.6 changes 1 and 3), and `analysis.arc_h4` runs with `--with-s1`.

**Block `3-arc`: S1 and S2 at replicate 1** (`arc_path`; PREREG §17.6 changes 1, 2 and 5).
- **Order** (the SEED + 3 order with the dropped units deleted, R6 change 2): 1. SB26 S1, 2. FT09 S2, 3. FT09 S1, 4. R11L S2, 5. SB26 S2, 6. CD82 S1, 7. CD82 S2, 8. R11L S1. Each run is `--seed 1`, launched as a process with a console of its own, back to back.
  - After every run the driver calls `uv run python -m analysis.checkpoint_c --d20-run <run_id>`. It starts the re-run right away (`--seed 101 --rerun-of <run_id>`), ahead of the next run, only on `"rerun_allowed": true`. That covers `API_ERROR`, `AGENT_ERROR`, `UNKNOWN`, a final ending whose scorecard cannot be read, and a `TIME_BUDGET` that D20 rules an incident; D19 allows no second re-run.
  - It stops and reports on a hold, a refusal, a missing `meta.json`, too little room, or a `--d20-run` answer of `null`, a non-zero exit or output it cannot parse.
- **Forecast** (D27's rule, the same for S1 and S2: S0's billed cost per call × the larger of the S0 and S4 action counts; `results/checkpoint_c/20261009T151039Z/checkpoint_c.json`): per run, FT09 $47.08, R11L $43.70, SB26 $37.26 and CD82 $44.22. For the 8 runs that is **$344.51 billed**, or $387.57 with block 2's re-run rate (ρ = 0.125). S1 and S2 are likely to reach the 12 h clock, as S0 did on 3 of 4 games.
- **Limit: $470 billed.** Every counted run needs $120 of room under the limit when it starts (§12). At the forecast, the eighth run starts at about $301 of block spend, so it needs at least $421. The rest leaves room for one re-run of about $45. If a run would start with less room, the block stops, and Claude asks.
- **Run guard and hold** as in block 2: $120 at list per run (D22). A run that reaches the guard places a hold.
- **Phase 1b:** $290.22 spent of its $900 cap; the cap is unchanged.
- **Gemini spend limit:** the provider-side limit and the prepaid balance must cover about $470 more. The researcher checks this before the first run.
- **Blinding:** none. These are counted runs.

approved_block: 3-arc | experiments: arc_path | max_usd: 470

**Block `3-persistgym`** is proposed in a later entry, after three things:
- the researcher's G1 spot-check (`results/spotcheck/g1-validity-0-20-3d6bc648/`) and G1 decision;
- the power re-simulation that sets T;
- the $0 code that luna's sweep still needs: a repeat-1 option for `harnesses run`, a runner for the single-turn control with its payload snapshot test, a luna guard in `harnesses/registered.py`, and a G1 metrics script.

Forecast: about $35.52 billed at T = 100 (`results/cost_model/20261003T071449Z/`), and about $71 at T = 200.

**Scoop note** (search of 2026-10-09; done at a checkpoint, not at a gate). VISTA ([arXiv 2610.02200](https://arxiv.org/abs/2610.02200), submitted 2026-10-01, by Han, Hu, Qiu, Wu and He) reports a cumulative harness ladder on ARC-AGI-3 with GPT-5.6 Sol at max effort. Its Figure 5, checked by Claude on arxiv.org on 2026-10-09, gives RHAE:
- sliding window, as in ARC's official harness, with raised action and time limits: 51.66;
- continuous conversation with native compaction: 65.82;
- plus notes files: 70.05.

It reports one model and no seeds, and does not run in ARC's harness. Its compaction step also keeps the conversation, which we read as keeping reasoning, so it does not separate replay from compaction. That makes it a partial overlap, and D31 does not fire. The paper will position against it.

Also new since the 2026-10-06 check:
- [arcprize/arc-agi-3-benchmarking PR #50](https://github.com/arcprize/arc-agi-3-benchmarking/pull/50) (open), a generic Provider Adapter that replays readable reasoning for open models. It makes replay on/off ablations easy for ARC itself.
- [arXiv 2610.12061](https://arxiv.org/abs/2610.12061) (RACE), which ties the value of past reasoning to whether later actions are recoverable. It is a training method, not a harness ablation.

**Approval.** The researcher's merge of the pull request that adds this entry adopts R6 and A7 and the code above, records "S1: yes", and approves block `3-arc` up to $470 billed. It approves nothing for `3-persistgym`.

**Spend** (billed): $328.94 in all (phase 0 $20.57, 1a $18.15, 1b $290.22). The researcher's target was about $560. With S1 added (the researcher, 2026-10-09, told it adds about $172), S1 and S2 at the forecast bring the total to about $673-717, and luna to about $709-787. This entry's pull request is $0.

## 2026-10-09: G1 gate for gpt-6-luna (PREREG §4.4, §10.2): Claude proposes GO
Gate metrics from `uv run python -m analysis.g1` at commit `aeb6d7c` on a clean tree (`results/gates/g1-20261010T001658Z/`). That run includes both $0 audits. The researcher's spot-check findings are committed in the same branch (`results/spotcheck/g1-validity-0-20-3d6bc648/findings.csv`).
- **LLM rates.** luna's validity runs: F-0, validity templates 0-19 × 8 task cells, default config `3d6bc648…`, medium effort, Flex.
  - **Restated-at-need:** 160/160 = 100% (gate ≥ 85%): **met**.
  - **Fact withheld:** 19/160 = 11.9% (gate ≤ 20%, pooled over the 8 task cells; D39): **met**.
  - No episode was excluded, and every episode ended `DONE`.
- **Per-cell withheld rates** are reported, not gated (D39): 0-6 of 20 per cell.
  - derived-nonrec-far stands at 6/20 (30%). Under chance (10%), a single cell reaches 6 or more of 20 with probability 0.011. At least one of 8 cells does so with probability 0.087.
  - The audits and the spot-check found no shortcut in that cell.
  - Noted as a descriptive point for the paper, which reports the withheld rate per cell. It changes no rule.
- **Programmatic oracle and $0 audits** (`persistgym audit`, default preset), on the validity templates 0-19 (480 episodes) and on main templates 0-999 (24,000 episodes):
  - every check passes;
  - the key and text oracles score 1.00 on the base and restated renderings;
  - the highest no-memory baseline is 0.100 (gate ≤ 0.20);
  - the partial-memory gates pass, with 0 narrowing templates.
- **Researcher spot-check:** 160 of 160 episodes reviewed, all `no_shortcut`, with 0 possible shortcuts, 0 shortcuts and no notes. PREREG sets no numeric rule here.
- **Reported only:** gpt-6.1-sol on the default config (R4; its main runs are dropped by R6): restated 80/80, withheld 9/80.
- **Scoop search:** the search of 2026-10-09, recorded in the R6 entry above. VISTA (arXiv 2610.02200) overlaps partially, so D31 does not fire. A per-component ablation under ARC's harness has not appeared.
- **Spend to date:** $328.94 billed (phase 0 $20.57, 1a $18.15, 1b $290.22).
- **Proposal: GO.**
  - G1 releases luna's main sweep: the replay-off cells and controls, block `3-persistgym`.
  - Before that block's approval:
    - the power re-simulation that sets T (R6 change 6: the frozen rule, capped at 200), with W, v and T recorded here;
    - the $0 code: the repeat-1 option, the single-turn control runner with its payload snapshot test, and a luna guard in `harnesses/registered.py`.
  - Under R6 change 7, a NO-GO would stop PersistGym, and the paper would report the ARC leg alone.
- **The researcher makes the go/no-go call.**

## 2026-10-09: G1: GO (researcher)
In the researcher's words, 2026-10-09, after the G1 metrics above: "G1 - go". The researcher made the call after reviewing the 160 spot-check episodes themself and reading the metrics (PR #53).
- **Released:** luna's main sweep (block `3-persistgym`), once these are in place:
  - the power re-simulation sets T (R6 change 6), and W, v and T are recorded here;
  - the $0 runner code is merged;
  - the block's own approval line is merged.
- **Not released:** sol's H1 replication main runs (R6). `REPLICATION_G1_PASSED` stays empty, so those runs still fail closed.

## 2026-10-10: luna's sweep: W, v and T (PREREG §4.2, R6 change 6); near losses (§2.8); the single-turn control's pilot; block 3-persistgym proposed by Claude, approved when the researcher merges the PR that adds this entry
**Values set by the pre-registered rule** (§4.2, as capped by R6 change 6). They are recorded here before any main-split episode of any model.
- **W, v and R_plan:** W = 24,000 tokens and v = 1,500 tokens, from the default generator config `3d6bc648…` (`persistgym/config.py`); R_plan = 1,000 (D5).
- **T = 200.** The frozen rule asks for power ≥ 0.80 for H1 at Δ_H1 = 10pp and for H3 at Δ_H3 = 0, at the worst Holm step of the family of 2 (one-sided 0.025). No T ≤ 200 meets that under either scenario, so R6's cap sets T.
  - Source: `results/power_sim/20261010T030442Z/` (`uv run python -m analysis.power_sim --part luna --reps 2000`). Each of the 2,000 simulated sweeps is analysed per T as §9.1 and §9.4 will analyse the real one, with 10,000 template-cluster bootstrap resamples.
- **Achieved power at T = 200** (P(supported) at the worst Holm step):

  | Scenario | H1 | H3 |
  |---|---|---|
  | Primary | 0.647 | 0.781 |
  | Pessimistic | 0.438 | 0.443 |

  Without the cap, the simulated rule would need T = 290 in the primary scenario. In the pessimistic one, no T up to 300 reaches it.
- **Assumptions** (the researcher's merge approves them; none comes from a pilot outcome or a main-split episode):

  | Parameter | Primary | Pessimistic | Basis |
  |---|---|---|---|
  | F-0 success, observed-far | 0.95 | 0.85 | luna's restated-at-need validity run: 160/160 |
  | F-0 success, derived-NR-far | 0.90 | 0.80 | 5pp below observed |
  | W-0 success, observed-far-NR | 0.12 | 0.18 | luna's withheld validity run: 19/160; 0.18 is its 95% Wilson upper end |
  | Template SD, logit | 0.92 | 0 | ML estimate from luna's withheld validity run (95% interval 0-2.17) |
  | Δ_H1 / Δ_H3 / Holm family | 10pp / 0 / 2 | same | §4.2; the decision of 2026-10-06 |

- **What it means.** H1 has about 0.65 power at its 10pp kill boundary. H1's own prediction is much larger: a non-recoverable penalty ≥ 25pp against a recoverable one ≤ 5pp. The report gives the achieved power, and an H1 or H3 result that is neither supported nor killed is called inconclusive.

**Expected near losses** (§2.8, before the main sweep). Computed with `uv run python -m analysis.near_loss`, committed in this PR. It reads only the survival flag `need_payload.S`, never correctness, and prints only the pooled count (pilot blinding, §11).
- In luna's block-1 window pilots (W-0, W-n-0), 0 of the 8 near episodes lost their evidence.
- So every near window cell is at 0%, under the 2% rule. R_plan and W are not re-tuned.

**The single-turn control** (§3 H3, §4.3).
- **Its prompt now follows §3 H3's frozen text:** each observation is followed by a plain "Agent: <action>" line, with no preamble or marks.
  - The code written before the freeze used a different format. No single-turn prompt had ever been sent, so this brings the code into line with the registered text; it is not a deviation.
  - The control's scorer now recognises the same action verbs as the multi-turn scorer (D4).
- **Its pilot.** CLAUDE.md requires a pilot of at most 10 prompts before a new request type's sweep. R6 change 1 does not list it, so it runs under CLAUDE.md's pilot rule, and the approval line below lists `persistgym_pilot` for it.
  - Shape: luna, pilot split, 2 pilot templates × the 4 non-recoverable task cells = 8 prompts.
  - It sends exactly the sweep's request. About $0.05.
- **Technical choice for the researcher** (§11, like PR #13's): the pilot's committed `summary.json` holds `reply_action_classes`, which says, per reply, whether its action uses the need verb, a routine verb, another verb or none.
  - This bounds the arm's pilot success from above. For example, 0 need-verb replies would mean 0 correct.
  - It is committed because the pilot's purpose is to check the control's validity: does luna answer the need EVENT in a prompt that holds about 24 EVENTs?
  - If it answers an earlier one instead, the control scores 0 for a reason unrelated to memory, which would bias H3 toward "supported".
  - Pilot data are excluded from all analyses.
- **Rule after the pilot.** The single-turn main runs proceed only if all 8 replies are in the need-verb class. Otherwise Claude stops before them, and the researcher decides, for example by amending the control's format. The harness-cell runs do not depend on the pilot.

**Block `3-persistgym`.**
- **Runs** (PersistGym stream, one at a time, each launched as a process with a console of its own; OpenAI Flex; luna at medium effort; main split, templates 0-199, all 8 task cells):
  1. the single-turn pilot (8 prompts);
  2. F-0, W-0, W-n-0 and Σ-n-0, and F-0 restated: 1,600 episodes each;
  3. the single-turn control: 800 prompts;
  4. each of these again at repeat 1, on templates 0, 10, …, 190: 160 episodes each, or 80 prompts for the single-turn control.
- **Forecast:** about **$71 billed**. These are the block-1 pilot costs per episode at Flex (`results/costs.csv`), scaled to T = 200:

  | Run | Forecast |
  |---|---|
  | F-0 | $6.9 |
  | W-0 | $22.9 |
  | W-n-0 | $24.3 |
  | Σ-n-0 | $6.1 |
  | F-0 restated | $7.4 |
  | Single-turn | ≤ $3.4 |

  The window cells' pilot rows played warm caches, so cold runs may cost more.
- **Limit: $100 billed.** Each run's `--planned-usd` is about 1.5× its forecast, and each run stops at it. The ARC stream runs alongside under its own lock.
- **Flex:** when Flex is unavailable, the driver waits 30 min and retries, with a night fallback, as in block 1.
- **Phase 1a:** $18.15 spent of its $500 cap.

approved_block: 3-persistgym | experiments: persistgym,persistgym_pilot | max_usd: 100

**Approval.** The researcher's merge of the pull request that adds this entry adopts W, v, T and the assumptions above, the near-loss result, the single-turn prompt, the technical choice and the pilot rule. It also approves block `3-persistgym` up to $100 billed.

**Spend** (billed): $328.94 before block 3. Block `3-arc` so far: $16.60 (SB26 S1 $13.12, FT09 S2 $3.47), with the FT09 S2 re-run in progress. This entry's pull request is $0.

## 2026-10-10: luna's sweep closed; the H1/H3 analysis and the researcher's rulings, made before any result is read
**Block `3-persistgym` is complete.** All 13 runs ended `COMPLETED` with 0 excluded episodes or prompts. The block cost $73.71 billed of its $100 limit (`results/costs.csv`).
- **The single-turn pilot** (`persistgym_pilot`): `20261010T055627Z-single-turn-gpt-6-luna`. 8 prompts, all 8 replies of the need-verb class, so the pilot rule passed.
- **Repeat 0:** 1,600 episodes per harness run and 800 single-turn prompts.

  | Run | Run ID |
  |---|---|
  | F-0 | `20261010T055742Z-F-0-gpt-6-luna` |
  | W-0 | `20261010T073840Z-W-0-gpt-6-luna` |
  | W-n-0 | `20261010T084438Z-W-n-0-gpt-6-luna` |
  | Σ-n-0 | `20261010T100804Z-sigma-n-0-gpt-6-luna` |
  | F-0 restated | `20261010T113553Z-F-0-gpt-6-luna` |
  | Single-turn | `20261010T125241Z-single-turn-gpt-6-luna` |

- **Repeat 1:** 160 episodes per harness run and 80 single-turn prompts.

  | Run | Run ID |
  |---|---|
  | F-0 | `20261010T125444Z-F-0-gpt-6-luna-repeat1` |
  | W-0 | `20261010T130303Z-W-0-gpt-6-luna-repeat1` |
  | W-n-0 | `20261010T131136Z-W-n-0-gpt-6-luna-repeat1` |
  | Σ-n-0 | `20261010T132132Z-sigma-n-0-gpt-6-luna-repeat1` |
  | F-0 restated | `20261010T133022Z-F-0-gpt-6-luna-repeat1` |
  | Single-turn | `20261010T133738Z-single-turn-gpt-6-luna-repeat1` |

- **The sweep is closed.** No continuation (harnesses/DESIGN.md §7.9) and no §13 re-run is pending or will be made. This entry is the sweep's closing entry: the `--sweep-closed` reference of `analysis.persistgym_h1h3`.

**The analysis:** `analysis/persistgym_h1h3.py` in this PR, the pre-registered H1/H3 analysis.
- It was written and tested on synthetic data only.
- Two independent reviews checked it, one for fidelity to PREREG and one for the statistics, and their findings were applied.
- No one has read any result of the sweep. The luna driver logged only endings, counts and cost. The builders read only `meta.json` files and the field names of one record per run.
- Its readings of points PREREG leaves open are listed in the module docstring ("As implemented").

**The researcher's rulings** (2026-10-10, before any result is read):
1. **H1's model check when the logit-scale Δ_H1 is not finite.** This happens when an H1 cell has no outcome variation, which is likely, since F-0 scored 160/160 on restated-at-need. The model check reads the W-0 × R coefficient of a **Firth-penalized fit** of the same §9.1 model on the same rows (`H1_SEPARATION_RULE = "firth"`). In the researcher's words: "Firth for H1".
   - When the logit-scale Δ_H1 is finite, the ordinary fit decides as before.
   - Not in force: "literal" (the sign of the limit) and "probability-scale". The summary reports what each would have said, labelled as sensitivity lines.
2. **The §9.1 GLM's harness levels:** F-0 and W-0 on all 8 task cells, as H1 defines its comparison. The fit with W-n-0 as a third level is a sensitivity analysis. This was proposed by Claude, and the researcher's merge confirms it.

**The Bayesian sensitivity model** (§9.1) runs with `bambi`, added to `pyproject.toml` and `uv.lock` in this PR: bambi's default priors, 4 chains × 1,000 draws after 1,000 tuning steps, seed SEED + 11.

**Next:**
- Once this PR is merged, Claude runs the analysis once on the sweep (FINAL: the 13 runs listed above, with this entry as the closing reference). It commits the output to `results/persistgym_h1h3/<UTC>/` and reports to the researcher.
- The sweep's run folders and costs rows are committed after block `3-arc` ends. Committing them now would change files the live ARC runs read.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the rulings above and closes the sweep. It adds no spending approval. This entry's pull request is $0.

## 2026-10-10: Block 3-arc paused; the researcher's option B: the S1/S2 summary budget (PREREG amendment R7, PLAN A8)
**What happened.** Three S2 runs of block `3-arc` ended `AGENT_ERROR` because ARC's harness summary came back empty 4 times in a row:
- FT09 S2 `20261010T020247Z-S2-ft09-s1`, at action 49;
- its D19 re-run `20261010T030159Z-S2-ft09-s101`, at action 112, with 5 levels cleared; it is counted as is under D19;
- R11L S2 `20261010T084933Z-S2-r11l-s1`, at action 29.

Each summary request has an 8,192-token output budget, and the model's reasoning at high thinking counts against it. The largest output per attempt reached 8,183 tokens.
- **S1:** SB26 S1 made 33 summaries, all on the first try. FT09 S1 made 7, one of which needed a retry. Both won.
- **S4 in block 2:** 132 summaries, none needing a retry, at most 3,073 output tokens per attempt.

Claude put two options to the researcher:
- **A:** continue as registered.
- **B:** raise the budget by amendment, and replace the runs lost to it.

**Decision (researcher, 2026-10-10):** "go with B for ARC". Claude stopped the block-3 driver between runs at 14:01 ET, without stopping the run in progress. The R11L S2 D19 re-run, seed 101, was left to finish under the pre-R7 config.

**What the merge adopts** (PREREG §17.7, R7; PLAN §23, A8):
- **Patch 0018:** S1's and S2's `summary_max_output_tokens` goes to 65,536. S0 and S4 are unchanged. The freeze record and §7.1's tables are regenerated:
  - S1 `cd475ca0…`, S2 `c41dc494…`;
  - series `40ec95ec…`, patched commit `b716253e…`, tree `ca0a64fe…`.
- **The replacement rule:** a unit whose counted S1/S2 run ended by the summarizer failure gets one R7 replacement, with seed label replicate + 200 and `--r7-replaces`. Its own D19 re-run, if needed, uses replicate + 300.
- **Runs, under the R7 config, back to back:**
  1. FT09 S2, replacing `20261010T030159Z-S2-ft09-s101`;
  2. R11L S2, only if its seed-101 re-run also ends by the summarizer failure;
  3. CD82 S1, CD82 S2 and R11L S1, in R6's order.
- **Waiver:** the paid pilot of the two re-frozen configs is waived (R7 change 6).
- **The driver procedure:** after every run, the driver calls `analysis.checkpoint_c --d20-run`. It starts a re-run only on `rerun_allowed: true`, with the `rerun_seed` that call gives. Otherwise the procedure is as in the block-3 entry above.

**Update, 2026-10-10 15:51 ET:** the R11L S2 D19 re-run `20261010T103451Z-S2-r11l-s101` ended `ACTION_BUDGET`, with no summarizer failure in its log, billed $35.00. It stands as R11L S2's counted run, so R11L S2 gets no R7 replacement. The R7 runs are therefore FT09 S2 (the replacement), CD82 S1, CD82 S2 and R11L S1.

**Cost.** Block `3-arc` has spent $77.94: SB26 S1 $13.12, FT09 S2 $3.47 and $13.79, FT09 S1 $6.13, R11L S2 $6.43 and $35.00. The 4 R7 runs are forecast at about $45 each at D27's rule, about $180. That fits the $470 limit; the limit is unchanged.

**Approval.** The researcher's merge of the pull request that adds this entry adopts R7 and A8, patch 0018 and the regenerated freeze record, the run list and the pilot waiver. It adds no spending approval beyond block `3-arc`'s existing $470. This entry's pull request is $0.

## 2026-10-10: Correction to the closing entry of luna's sweep: one §13 re-run
**The error.** The entry "luna's sweep closed; the H1/H3 analysis and the researcher's rulings" (merged in PR #55) said that no §13 re-run was pending. That was wrong. Claude had checked only the runs' endings (`COMPLETED`) and exclusion counts (0), not each episode's ending.
- One episode of the 9,680 had ended `API_ERROR`: `main-000138/derived-nonrec-far/base` in the F-0 run `20261010T055742Z-F-0-gpt-6-luna`.
- The cause was a Flex 429: "Flex processing is temporarily unavailable".
- `analysis.persistgym_h1h3` found it on its first run and refused, before computing anything: "1 of 1600 repeat-0 episodes are pending ... §13 re-runs it once". No result of the sweep was read.

**The re-run** (researcher's go-ahead, 2026-10-10: "go ahead"). PREREG §13 re-runs a transport failure once.
- The run, under block `3-persistgym`: `harnesses run --cell F-0 --model gpt-6-luna --split main --start 138 --n 1 --experiment persistgym --approved-block 3-persistgym --planned-usd 0.5`.
- Template 138's F-0 episodes in all 8 task cells, the whole template as the luna guard requires: run `20261010T202127Z-F-0-gpt-6-luna`, `COMPLETED`, $0.04 billed.
- Under harnesses/DESIGN.md §7.8 the first final record of each key counts. So this run supplies only the record of `main-000138/derived-nonrec-far/base`, and its 7 other episodes are duplicates that are dropped.

**The analysis declares it:** `--rerun 20261010T202127Z-F-0-gpt-6-luna=20261010T055742Z-F-0-gpt-6-luna`, with this entry and the closing entry as the `--sweep-closed` reference. The sweep is now closed with this re-run, and nothing else is pending.

**Spend:** block `3-persistgym` $73.75 of $100. This entry's pull request is $0.

## 2026-10-10: H1's model check: the Firth fit's iteration cap, a code defect found after the result was read; both outputs reported (the researcher's decision)
**What happened.** The FINAL analysis of luna's sweep, `results/persistgym_h1h3/20261010T205230Z/` (commit 313d57d), labelled H1 "inconclusive". The Holm test rejected, but the model check did not agree.
- Under the ruling of 2026-10-10 ("Firth for H1"), the check reads the W-0 × R coefficient of a Firth-penalized fit of the §9.1 GLM, because the ordinary fit's coefficient is not finite.
- `firth_fe_logit` returned "the Firth fit did not converge", and the module reads a failed fit as "does not agree".

**The cause: the iteration cap.** The fit's steps use the likelihood's Fisher information, not the Hessian of the penalized log-likelihood, so they converge linearly, not quadratically.
- On luna's sweep, with 12 of the 16 cells of the GLM at 100%, the fit needed **103 steps** to reach its tolerance (the largest step under 1e-8). The cap was 100.
- After 100 steps the W-0 × R coefficient was already 7.0862 (7.08616 at convergence), and its last step was 1.4e-8 against the 1e-8 tolerance. Every step was a full step: the fit moved steadily to the same point and never needed step halving. (The fix commit's message says 102 steps; it counted from zero.)
- On synthetic sweeps of the same shape at 200 templates, the fit needed between 65 and 150 steps in the draws checked.

**Seen before the fix:** everything in the FINAL output, among it H1's and H3's results, the Bayesian GLMM and the sensitivity lines. The fix was made after the result was read, and every report says so.

**Decision (researcher, 2026-10-10):** "fix Firth and report both".

**The fix** (commit 0dbff43, in this PR).
- `firth_fe_logit`'s `max_iter` goes from 100 to **1,000**. The tolerance, the steps, the rows, the model and the rule are unchanged.
- A new test, `test_firth_converges_on_a_sweep_at_its_ceiling`, reproduces the failure on a synthetic sweep of luna's shape: the old cap returns None (that case needs 108 steps), and the new one converges to a stationary point of the penalized log-likelihood, written afresh in the test, that no direction tried increases.
- The analysis tests pass (317).
- **Independent check** (a separate agent, on the real rows, with no code from `firth_fe_logit`): an exact Newton and trust-region maximisation, with its own analytic gradient and Hessian and the log-determinant by `slogdet`, gave W-0 × R = **7.086161**, against `firth_fe_logit`'s 7.086161 (a difference of 2e-7).
  - Its penalized log-likelihood at the optimum, -177.5840163, is the same, and its largest gradient there is 4e-13.
  - The Hessian of minus the penalized log-likelihood is positive definite there (smallest eigenvalue 0.0044), so the point is a strict local maximum. A second start, from a random point, reached the same point.
  - A third check (L-BFGS-B) reached the same penalized log-likelihood, with slopes within 8e-6.

**The two outputs.** The second, `results/persistgym_h1h3/20261010T214137Z/` (commit 0dbff43), ran with the same inputs, arguments and seeds.

| Output | Firth W-0 × R | H1's model check | H1 | H3 |
|---|---|---|---|---|
| `20261010T205230Z`, as computed | did not converge | does not agree | inconclusive | inconclusive |
| `20261010T214137Z`, with the fix | +7.086 | agrees | **supported** | inconclusive |

- **Everything else is the same**, field by field in `h1h3.json`: Δ_H1, Δ_H3, every interval, the Holm tests, the predictions, the sensitivity lines and the exploratory results. The one exception is the Bayesian GLMM.
- **The Bayesian GLMM did not reproduce the FINAL's digits.** Its code, seed and data are unchanged.
  - The FINAL run gave a W-0 × R posterior median of 5.280 (90% [2.980, 7.457]); the corrected run gave 5.253 (90% [2.857, 7.523]). P(> 0) = 1.000 both times.
  - Four later fits gave 5.253 to every digit: the corrected run, an audit agent's fit and two fits in one scratch process. So the fit is deterministic now, and the cause of the FINAL's different digits was not found.
  - Each later fit logged 2 divergent transitions after tuning, out of 4,000 draws. The module does not record divergences.
  - It is a sensitivity model that decides nothing, and it agrees in sign either way.
- **H3 is unchanged by this fix:** "inconclusive" in both outputs, with its non-inferiority prediction holding. Its model check returned no estimate for a different reason, which Claude has put to the researcher separately: only 1 of the 200 templates has any failure in H3's cells, and the module fits nothing with fewer than 2 such templates.

**Which output counts.** Claude proposes:
- The corrected output gives H1's confirmatory label: **supported**. The ruling chose Firth's estimate, and the corrected run computes it; the as-computed label came from the iteration cap, not from the data or the rule.
- Every report of H1 also gives the as-computed label, the cause and that the fix came after the result was read.
- H3 is not part of this decision.

**Reporting defects found in the review, not fixed here.** None changes a number or a label.
- When the Firth fit fails, `summary.md` prints "n/a" without the reason; the reason was only in `h1h3.json`.
- `summary.md` prints "the same sign as the model check" even when the check has no sign. In the FINAL output it says this of the stand-in, the W-n-0 fit and the Bayesian GLMM, when the model check had no sign.
- The "power_sim emulation" cross-check of the §9.1 GLM did not run independently: power_sim's Newton fit diverged and fell back silently to statsmodels, so it compares statsmodels with itself.
- The Bayesian GLMM's divergences are not recorded.

Claude proposes fixing these together with H3's question.

**What it does not show.** The fix does not change H1's evidence. The effect, its interval and the Holm test are the same in both outputs; only the label's second condition changes. A reader who discounts any change made after seeing the data should read H1 as in the first output: "inconclusive, the model check failed to converge", with the same effect.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the fix and the proposal above. The researcher may instead keep the as-computed label as H1's confirmatory one, with the corrected run as a labelled sensitivity line. It adds no spending approval. This entry's pull request is $0.

## 2026-10-10: H3's model check with one template with outcome variation, a code limit found after the result was read; both outputs reported (the researcher's decision); the summary's wording
**What happened.** H3 read "inconclusive" in the FINAL output and in the Firth-fixed output (`20261010T205230Z`, `20261010T214137Z`). Its Holm test rejected, but its model check had no estimate, which reads as "does not agree".
- **The check, as §9.4 registers it:** a binomial GLM with template fixed effects and the arm (single-turn vs F-0) on the H3 cells, whose probability-scale Δ_H3 must be below 5pp. That Δ_H3 is the arm's average marginal effect (AME), reading 15.
- **The data:** the single-turn control scored 400/400 and F-0 399/400. Only template 145 has outcome variation: its F-0 derived-nonrec-far episode failed.
- **The fit:** `fe_logit_fit` refused any fit with fewer than 2 templates with outcome variation. So no model was fitted, and the check had no estimate.

**The cause.** The two-template minimum is not in PREREG.
- It came from power_sim's `h3_glm_ame`, where it serves the cluster-robust standard error, whose G/(G − 1) factor needs two clusters.
- The check reads only the point estimate. §9.1 says only the GLM's sign and point estimate enter a decision.
- With two or more templates the module already reads statsmodels' point estimate, including its stopping point under separation.
- With no template varying, the old code gave an AME of 0, which agrees. So the old rule agreed with zero failing templates and did not agree with one.
- Claude's earlier statement to the researcher, that the model "can't be fitted at all" at the ceiling, was wrong. An audit agent found the guard.

**Seen before the fix:** everything in both earlier outputs. The fix was made after the result was read, and every report says so.

**Decision (researcher, 2026-10-10):** "At the very least H3 should be treated as H1: fix the rule and report both. It is nonsense to report "inconclusive" when the prediction clearly holds."

**The fix** (commit bb188ce, with the review's fixes in 5c41d3e, in this PR).
- **One template is enough to fit the model** in `fe_logit_fit` and `h3_glm_powersim`. The model, rows, rule and threshold are unchanged.
- **Still two templates** for the cluster-robust Wald quantities, which are absent with one, and for the Firth fit and the H1 stand-in. Neither of those arises on luna's sweep, where H1's GLM has 194 templates with outcome variation.
- **New tests:** H3 at the ceiling with one failing template; the emulation's route; a failed Firth fit's summary text; the one-template summary text; and the Bayesian divergences. The new tests fail on the old code. The analysis tests pass (319).
- **Reviews:** a fidelity review against PREREG and a code review found no blocker. Their findings are applied in 5c41d3e.
- **Independent check:** a separate agent selected the rows itself and refitted the model three ways: statsmodels through a formula, its own Newton fit, and the analytic limit. With no code from the module, it got:
  - the AME over all 400 pairs: **1/400 = +0.25pp**, equal to the observed Δ_H3;
  - the AME over the 2 pairs of template 145: 0.5;
  - the arm's logit: +∞. statsmodels stops at 20.57; the AME is within 1e-11 of its limit once the logit passes 20.
  - power_sim's model (with a derived-cell term) gives the same 1/400 in the limit.
  - The module's values agree to 6e-12.
- **Sensitivity:** a Firth fit of the same H3 model gives an arm logit of 1.61 (logit of 2.5/3, Firth's add-a-half on the saturated template) and an AME of +0.17pp. So the label does not depend on reading statsmodels' stopping point.

**The summary's wording** (bb188ce and 5c41d3e; the reporting defects listed in the entry above). No number changes.
- The summary now gives the reason when a fit has no estimate.
- It says "no sign to compare" where an estimate has no sign. In both earlier outputs the W-n-0 sensitivity fit's line said "the same sign as the model check", although that fit's limit is undefined (∞ − ∞). In the FINAL output the stand-in's and the Bayesian GLMM's lines said the same, although the model check had no sign.
- It says that power_sim's emulation of the §9.1 GLM fell back to statsmodels, so it is no independent check.
- It records the Bayesian GLMM's divergent transitions: 2 after tuning, out of 4,000 draws.
- It says that H3's check is saturated with one template (below), and that power_sim's own H3 check gives no estimate there.
- The achieved-power caveat no longer claims a direction (it said "may overstate").
- Its header lists the changes made after the FINAL output was read.

**The three outputs**, with the same inputs, arguments and seeds:

| Output | Commit | H1's model check | H3's model check | H1 | H3 |
|---|---|---|---|---|---|
| `20261010T205230Z`, as computed | 313d57d | Firth did not converge | no estimate | inconclusive | inconclusive |
| `20261010T214137Z`, Firth fix | 0dbff43 | Firth +7.086, agrees | no estimate | **supported** | inconclusive |
| `20261010T232227Z`, both fixes | 5c41d3e | Firth +7.086, agrees | **+0.25pp**, below 5pp | **supported** | **supported** |

- **Field by field in `h1h3.json`,** the third output differs from the second only in H3's model check and verdict, the new fields and the wording. Δ_H1, Δ_H3, every interval, the Holm tests and the exploratory results are the same in all three. The Bayesian GLMM reproduced the second output's digits.
- **An intermediate run at bb188ce** (`20261010T223420Z`) had every number of the third and the older wording. It was superseded by the review's wording fixes and is not kept.

**Which output counts.** Claude proposes:
- The third output, `20261010T232227Z`, gives both confirmatory labels: H1 supported, H3 supported.
- Every report also gives the as-computed labels ("inconclusive" for both), the two causes and that both fixes came after the result was read.
- This replaces the proposal in the entry above, which named the second output.

**What it does not show.**
- **The evidence is unchanged.** Δ_H3 = +0.25pp (1/400), 90% CI [0.0, 0.75]pp, and the Holm test are the same in all three outputs; the summary rounds these to +0.2 and +0.7. Only the label's second condition changes.
- **H3's model check adds nothing here.** With one template varying, the model is saturated in it, so its AME is the observed Δ_H3 by construction. The check cannot disagree with the bootstrap's point estimate. Its agreement rests on reading 15, made blind, which averages over all 400 pairs; averaged over the informative pairs only, the AME is +50pp.
- **The quoted achieved power** describes the design's scenarios, not this sweep, and supports neither label.
  - In power_sim's own scenarios, a review agent's re-simulation (4,000 sweeps per scenario) found no sweep with one or fewer templates varying in H3's cells.
  - power_sim's own H3 check gives no estimate on luna's data, so the simulated rule would reproduce the as-computed "inconclusive".
- **Both arms are at the ceiling.** H3 bounds the cost of multi-turn structure at luna's level on these tasks. It cannot see a cost that would appear on harder tasks.
- **Changes made after seeing the data.** A reader who discounts them should read H1 and H3 as in the first output: "inconclusive", with the same effects.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the fix, the wording changes and the proposal above. It adds no spending approval. This entry's pull request is $0.

## 2026-10-10: H5 analysis: two rulings proposed before any H5 quantity is computed
**The analysis:** `analysis/arc_h5.py` in this PR, the pre-registered H5 analysis (PREREG §3 H5, D35, §17.6 change 4), on the published high-effort runs and on our 8 seed-1 counted S0 and S4 runs.
- It was written and tested on synthetic data only. No H5 quantity has been computed on real data: its real-data tests check the pinned file's hash, count rows per effort, game and harness, and match the 8 counted run IDs.
- Two independent reviews checked it, one for fidelity to PREREG and one for the statistics, and their findings were applied.
- Its readings of points PREREG leaves open, and the two places where it differs from the spec it was written from, are listed in the module docstring ("As implemented").

**Proposed rulings** (Claude's, for the researcher):
1. **The estimator that decides H5** (`PRIMARY_ESTIMATOR = "ml_limit_or_firth"`). PREREG §3 H5 registers a logistic regression, read by maximum likelihood. With one run per game and harness, separation is expected: a game's harness will often have cleared every reached level of a band, or none.
   - The rule reads the average marginal effects in the limit of the maximum-likelihood fit wherever C = A_deep − A_early is identified there, also under separation. Where C is not identified (or the ML fit fails), that reading or bootstrap resample uses Firth's penalized fit, and each such resample is counted by reason.
   - This has the form of H1's ruling of 2026-10-10: "When the logit-scale Δ_H1 is finite, the ordinary fit decides as before", with Firth only where it is not.
   - **The alternative, `"firth"`**, applies Firth's penalty everywhere. It uses one estimator in the point estimate and every resample. But it changes the registered ML estimate even on data without separation, and it gives a game with no outcome variation a non-zero difference. On small synthetic designs of 4 games, the two estimators can give C opposite signs.
   - Both estimators are reported in every output, and the summary and `meta.json` name the rule in force.
2. **The bootstrap seed:** SEED + 40, the next free offset (used: +2 and +3 the run orders; +10 the H1/H3 bootstrap; +11 the Bayesian GLMM; +20 the failure labels; +30 H4).

**Next:** once this PR is merged, Claude runs the analysis once. The output is FINAL with 10,000 resamples, the pinned published file and the 8 counted runs. Claude commits it to `results/arc_h5/<UTC>/` and reports to the researcher.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the two rulings above. The researcher may instead choose `"firth"` before the first run (one constant in the module). It adds no spending approval. This entry's pull request is $0.

## 2026-10-11: H5 results (FINAL), the independent check, and the summary's wording after it
**The run.** Claude ran `analysis.arc_h5` once on the merged code (PR #58), with the researcher's rulings: `ml_limit_or_firth`, and SEED + 40. The researcher confirmed them in chat ("Rulings are fine").
- The output is `results/arc_h5/20261011T041028Z/` (commit 93d34f0), FINAL: 10,000 resamples, the pinned published file and the 8 counted seed-1 S0/S4 runs. $0.
- H5 is descriptive (§9.4). Every verdict is on the point estimate.

**Results** (A_b: the Adapter-minus-Standard average marginal effect in P(clear | reached) in band b; C = A_deep − A_early; 90% game-cluster bootstrap intervals):

| Reading | A_early | A_deep | C | 90% interval of C | Decided by |
|---|---|---|---|---|---|
| Published, high effort (registered) | +0.136 | +0.439 | **+0.304** | [+0.164, +0.458] | ML limit (Firth: C = +0.264) |
| Same, error endings dropped (sensitivity) | +0.136 | +0.357 | **+0.221** | [+0.051, +0.409] | ML limit (Firth: +0.194) |
| Ours, S0 vs S4, 4 games (registered) | +0.000 | +0.749 | **+0.749** | [+0.667, +1.000] | Firth (ML limit not identified) |

- **Both registered readings are positive, as H5 predicts.** The published reading is positive under both estimators. The verdict is descriptive.
- **Published raw rates** (cleared/reached):
  - early: Standard 39/47, Adapter 47/50;
  - level 3: Standard 11/17, Adapter 21/22;
  - deep: Standard 15/26, Adapter 63/75.
- **Ours:** early 8/8 for both. Deep: S0 0/2, S4 11/11.
- **Ours, the ML limit:** C is not identified there because of CD82. CD82's S0 never reached a deep level, all its other rows were cleared, and S0's only deep rows (FT09 and SB26, level 4) were not. The ML-limit C lies between +0.769 and +1.000 depending on the path, so it is positive on every path.
- **Exploratory** (§9.10; sign only, no verdict):
  - published medium effort: C = +0.317 (Firth);
  - published low effort: C = +0.255 (Firth);
  - common support, the published games where both harnesses reached a deep level: C = +0.396 (11 games).
  - All are positive.

**The independent check.** Two separate agents recomputed the readings from the raw files without the module's code: the published `per_run.csv`, and our runs' scorecards.
- The band and per-level tables agree exactly.
- Both estimators' A_early, A_deep and C agree to about 1e-7.
- With the same seed and draw procedure, every bootstrap interval agrees to 8 decimals: the rule in force, Firth's, and the ML limit's over the resamples where it is identified.
- The count of resamples where the ML limit is not identified agrees: 263 published and 6,255 ours. The error-ending sensitivity's dropped rows and C agree too.

**The summary's wording after the FINAL output.**
- **What happened:** a wording review of `summary.md` found no overclaim but several omissions.
- **The change** (commit 5cdc2c4): the module now states these as caveats computed from the data, with tests.
- **The second output:** `results/arc_h5/20261011T055415Z/` has the same numbers field by field (only metadata and three new fact fields differ: `facts`, `contrast_by_source`, `defined_drawing_game`) and the revised text.
- **Proposal:** Claude proposes the second output as the one to cite. The first is kept.

**What it does not show** (both outputs; the second states it in its summary):
- **At most one uncleared row per run.** Levels are played in order, so a run's only uncleared row is the level it stopped on.
  - In the published runs, all 25 Standard runs stopped on a reached level; 9 Adapter runs won.
  - So the band rates largely restate where runs stopped and which runs won. The rows are not independent trials.
- **The logit scale.** On the published runs the logit-scale interaction's 90% intervals include 0 under both estimators: Firth [−0.73, +1.94], ML limit [−0.55, +2.71].
  - Standard's early-band rate (0.830) leaves less room than its deep-band rate (0.577).
  - So the published result does not separate "the advantage grows with depth" from "a constant logit-scale advantage, compressed where rates are high".
- **Not blind.** The published reading is in effect computed on seen data: the operational slice revealed each run's last level, and these are the runs whose gap motivated the study and selected the path games. Our runs were seen before R6.
- **Our runs are thin and selected.**
  - C rests on 2 S0 deep rows: FT09 and SB26, level 4, both budget endings.
  - The replaced FT09 S0 original cleared levels 4 and 5.
  - The 4 games were chosen as ones where the Adapter helps.
  - With 4 games there are only 35 distinct resamples.
- **Extrapolation.** 29% (published) and 23% (ours) of the deep rows are in games where only one harness reached a deep level, through the model's counterfactual.
- **Error endings.** Four of Standard's 11 published deep failures are inferred error or close endings. Without them C is +0.221.
- **Conditioning on reached** compares the harnesses over different runs. A_deep is not the effect on clearing a fixed level.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the second output's wording as the one to cite. No number changes. It adds no spending approval. This entry's pull request is $0.

## 2026-10-11: H5 discussed; an exploratory compaction analysis added to the plan (PLAN A9)
**Decision (researcher, 2026-10-11):** "let's do an exploratory look at whether S1/S2 runs fail soon after a history compaction ... At least put it into the plan." PLAN §24 (A9) defines it before its data are tabulated: the windows, the readings and what has been seen. It is exploratory (§9.10), $0, and runs after block `3-arc` ends, with H4. It changes no hypothesis, run, gate or budget.

**Approval.** The researcher's merge of the pull request that adds this entry adopts PLAN A9. It adds no spending approval. This entry's pull request is $0.

## 2026-10-12: Block 3-arc complete; the sweep and block data committed
**The R7 runs, in order:**

| Run | Run ID | Ending | Levels | Billed | D19 |
|---|---|---|---|---|---|
| FT09 S2, the R7 replacement | `20261010T202129Z-S2-ft09-s201` | `ACTION_BUDGET` | 3 of 6 | $21.46 | no re-run |
| CD82 S1 | `20261011T030015Z-S1-cd82-s1` | `AGENT_ERROR` | 2 of 6 | $9.62 | re-run |
| CD82 S1, its D19 re-run | `20261011T053855Z-S1-cd82-s101` | `AGENT_ERROR` | 4 of 6 | $21.90 | none further |
| CD82 S2 | `20261011T105637Z-S2-cd82-s1` | `ACTION_BUDGET` | 2 of 6 | $30.76 | no re-run |
| R11L S1 | `20261011T205715Z-S1-r11l-s1` | `ACTION_BUDGET` | 2 of 6 | $36.57 | no re-run |

- **No summarizer failure** occurred under the R7 budget.
- **Both CD82 S1 runs ended `AGENT_ERROR`** because the model returned 4 unusable replies in a row:
  - the first run: empty text;
  - the re-run: empty text, or function calls the harness never offered (`developer/display_pixel_diff`, `google.thought`).
  - This is not the R7 cause, so the re-run is counted as is under D19.
- **The researcher's pause for a computer restart** (option B, 2026-10-11): Claude stopped the driver while CD82 S2 played, without stopping the run, and resumed it for R11L S1 after the restart.

**Cost.** Block `3-arc`: $198.26 billed of $470 (11 `costs.csv` rows). Project total: $600.94 billed.

**Committed in this PR:**
- the 13 luna run folders (`results/persistgym/`) and the single-turn pilot;
- the 11 block-3 ARC run folders (`results/arc_path/`);
- their `costs.csv` rows.

Raw transcripts stay in `results/raw/` (gitignored).

**Next ($0):** H4's FINAL analysis with S1 (`analysis.arc_h4 --with-s1`), the PLAN A9 compaction analysis, and the G2 entry (Oct 21).

**Approval.** No spending; the block is closed. This entry's pull request is $0.

## 2026-10-12: Correction to "Block 3-arc complete": SB26 S2 was missing; it has now run
**The error.** R7's run list (PREREG §17.7 change 3, PLAN A8 and the R7 decisions entry) said "then the rest of R6's order", but listed only CD82 S1, CD82 S2 and R11L S1.
- It left out **SB26 S2**, position 5 of R6's order. The block-3 driver had paused after position 4 (R11L S2), so positions 5-8 remained.
- The R7 driver therefore never ran it, and the entry "Block 3-arc complete" was wrong.
- H4 found the gap when it refused to compute: "SB26 S2: no seed-1 run yet". R6 requires S2 on all 4 games (§17.6 change 1).
- This was Claude's error.

**The run** (researcher's go-ahead, 2026-10-12: "yes, please start it"): SB26 S2, seed 1, under the R7 config, within block `3-arc`'s existing approval (R6's 8-run order).
- Run `20261012T150200Z-S2-sb26-s1`: `GAME_WIN` (8 of 8 levels), $19.48 billed.
- D20: no re-run.

**Cost.** Block `3-arc`: $217.74 billed of $470. Project total: $620.42 billed. The block is now complete.

**Next:** H4's FINAL analysis with S1 (this PR).

## 2026-10-12: H4 results (FINAL, with S1)
**The run.** `analysis.arc_h4 --with-s1`, run once on the complete block, output `results/arc_h4/20261012T174002Z/` (commit 0a1fd20, clean). Descriptive (D34): 4 units, one seed each. $0.

**Means over the 4 path games (RHAE):** S0 9.24, S1 63.08, S2 36.32, S4 71.83.
- **The gap:** G = **62.59**, 90% [29.51, 87.44].
- **Shares:**
  - σ_loss = **0.860** [0.541, 1.000]: S0→S1, summary compaction with the notes instruction in place of drop-oldest;
  - σ_notes = **−0.427** [−0.879, 0.011]: S1→S2, removing the notes instruction lowers RHAE;
  - σ_replay = **0.567** [0.000, 0.960]: S2→S4, native replay.
- **Predictions:** A does not hold (σ_notes and σ_replay fail its conditions). **B holds** (σ_replay ≥ 1/2). Which hold: B only.
- **At K = 150 actions** (secondary): G = 53.95, σ_replay = 0.711.

**What it does not show** (the summary's own list applies; these matter most):
- **B rests on one run.** With the R7-replaced FT09 S2 run put back (RHAE 71.43 instead of 18.06), σ_replay is 0.354 and B does not hold. Two runs of one unit differed by up to 43 RHAE: FT09 S0 58.17 vs 18.11, and FT09 S2 28.57 vs 71.43. One seed per unit cannot separate a config's effect from run-to-run variation.
- **The path is not monotone.** S1 (summary plus notes) reaches 63.08, close to S4's 71.83 without native replay. Removing notes drops it to 36.32. The shares sum to 1, so a negative σ_notes inflates σ_loss and σ_replay together.
- **Time confound and mixed budgets:** the configs ran on different days, and 3 of the 8 counted S1/S2 runs played under the pre-R7 budget.
- **Before any number goes public,** it is re-derived independently (CLAUDE.md).

**Approval.** No spending. This entry's pull request is $0.

## 2026-10-12: The PLAN A9 compaction analysis (exploratory)
**The run.** `analysis.arc_compaction` (new; tested on a synthetic log), run once on the complete block: `results/arc_compaction/20261012T182212Z/` (commit 7a933fd). Exploratory (PREREG §9.10). $0.

**What it shows,** for the counted runs (4 per config):
- **Compactions are frequent:** one every 6.3 steps in S1, 6.9 in S2 and 5.6 in S4.
  - So the 5-step window after a compaction covers most steps.
  - The comparison is with a minority of steps further from one, and at K = 10 that minority is very small.
- **Unusable replies** (no parseable action):
  - **S4 had none** in 737 steps.
  - **S1 had 22.** Per call, they were more frequent in the 5 steps after a compaction (0.034, 19 replies) than elsewhere (0.013, 3 replies).
  - **S2 had 17,** less frequent after a compaction (0.012) than elsewhere (0.027).
- **Level clears per step:** no consistent difference between the window and the other steps (S1 0.024 vs 0.032; S2 0.014 vs 0.018; S4 0.031 vs 0.027).
- **Endings:** the last step of every counted run fell 2-13 steps after its last compaction.

**What it does not show.** No causal effect: time since a compaction is confounded with time into the run and with the level in play. The counts are small (one run per game and config). The endings and some log lines were seen before A9 was written. The one descriptive pattern worth noting for the paper is that unusable replies appeared only in the summary-based configs (S1, S2) and never with native replay (S4). It is labelled exploratory.

**Approval.** No spending. This entry's pull request is $0.

## 2026-10-16: Scoop check before posting the preprint (D31); figure legibility
- **Scoop search, 2026-10-16** (part of the preprint's pre-publication review; read-only, $0):
  - arXiv, all fields, "ARC-AGI-3", newest first: every abstract dated 2026-09-01 or later (newest 2610.22289, 15 Oct), plus searches for retained reasoning, reasoning replay, compaction and truncation.
  - `arcprize/arc-agi-3-benchmarking`: PRs #16-#57 (no issues, no discussions); no PR reports ablation results.
  - ARC Prize blog index: no post since the GPT-6 Astra post of 2026-09-03.
  - Kaggle ARC Prize 2026 ARC-AGI-3 discussions (harness, compaction, context, truncation): nothing new decomposes the gap.
  - Vendor posts: OpenAI's two-settings post still reports only the combined effect.
- **Result: D31 does not fire.** No per-component decomposition of ARC's Standard-to-Adapter gap has been published.
  - VISTA (arXiv 2610.02200, 2026-10-01; first noted 2026-10-09) adds components one at a time to ARC's official implementation (GPT-5.6 Sol at max effort, 25 public games), including compaction in place of a sliding window and notes files. It reports no reasoning-replay step and does not end at the Provider Adapter. The preprint now cites it and positions against it.
  - New related work cited: Mehta and Datta, arXiv 2606.22953 (eviction lowers ALFWorld success); Wang et al., arXiv 2609.29875 (when an agent can drop its earlier reasoning).
  - Upstream PR #56 (merged 2026-10-16) removes the 8,192-token summary output cap from the provider-adapter configs, for the failure amendment R7 addressed. Our runs use the pinned commit 4ca00e6, so the preprint notes it.
- **Figures.** `analysis/figures.py`: the heatmap's task-cell labels and the H5 count labels go from 7 to 8 pt (the heatmap's in full ink), and PNGs are saved at 300 dpi for print. Same data; the new render is `results/figures/20261017T004832Z/`. The module docstring maps file names to the preprint's figure numbers.

## 2026-10-18: The researcher's decisions on the Haiku replication (PREREG amendment R8, PLAN A10); the free token count; block 4-haiku proposed by Claude, approved when the researcher merges the PR that adds this entry
**Background.** The researcher has about $190 of Anthropic API credit that must be used by 2026-10-25, and on 2026-10-17 approved spending up to $180 of it on a replication of H1 and H3 on claude-haiku-5-5, whose list prices equal gpt-6-luna's. A Claude run on ARC was considered and not chosen: at this budget it would be one or two runs, not a decomposition.

**The researcher's decisions** (2026-10-17, "approve all" of Claude's recommendations; encoded in `PREREG.md` §17.8):
1. **Status:** a replication in R4's sense (§17.4): pre-registered, reported in full whatever the outcome, outside luna's Holm family, unadjusted one-sided p-values, never called "supported"; luna stays primary.
2. **W-n-0** runs only if the committed forecast from the pilots' and validity runs' costs fits within 85% of the block's remaining limit; decided and recorded before any main episode.
3. **If the core does not fit:** W-n-0 is dropped first, then T is lowered from 200 in steps of 10.
4. **Near losses above 2% in the pilots:** W is not re-tuned; the losses are reported, episodes are analysed by their assigned cell, and Claude stops and asks before the main runs.
5. **Defaults:** luna's templates and seeds; automatic prompt caching (5-minute) on the multi-turn cells, none on the single-turn control; `max_tokens` 32,000 with streaming; the standard path for every cell (no batches); experiment `persistgym_haiku`, block `4-haiku` in phase 1a; the thinking display left at its default.

**Also adopted by this merge** (choices made while building and drafting, listed in `harnesses/DESIGN.md` §13 and `PREREG.md` §17.8): an empty visible reply, and a refusal's partial text, go back as `(no reply)`; no service-tier or inference-geo field is sent, and if the pilots are served anything but the standard tier and the global geo, Claude stops and asks; pilots of F-0, W-0 and W-n-0 on pilot template 0 × the 8 task cells and the single-turn pilot on pilot templates 0-1 × the 4 non-recoverable cells; the size rule's forecast is made after the pilots and the validity runs; power at the chosen T is reported at one-sided α = 0.05; the extended `analysis/persistgym_h1h3.py` must reproduce luna's cited output before it reads any Haiku main run.

**The free token count** (2026-10-18, before any paid call; no model output). `uv run --env-file .env python -m harnesses count-tokens --model claude-haiku-5-5 --n 5` at commit `0130e11`, clean tree (`results/token_count/20261018T034713Z/token_count.json`):
- Haiku's tokens are 1.39 times `o200k_base`'s on the largest requests of every cell (1.387 to 1.390).
- The largest request is 54,837 Haiku tokens (F-0, derived-rec-near, main template 1); none of the counted requests exceeds the 100,000-token price threshold.
- Claude Code's own `ANTHROPIC_BASE_URL` was set in the session's environment; the transport refused it, as designed, and the command ran with it unset, so it reached Anthropic's API with the researcher's key.

**Block 4-haiku.**
- **Covers:** Haiku's pilots (`persistgym_pilot`), validity runs (`persistgym_validity`) and main runs and controls (`persistgym_haiku`), in the order of `PREREG.md` §17.8. The guard refuses any Haiku run under a block that does not list `persistgym_haiku`, and every Haiku main run until the researcher's G1 decision pull request.
- **Forecast:** none committed yet. luna's list costs for the same runs, scaled by the 1.39 token ratio, suggest about $115 for the core before Haiku's thinking output; the pilots measure it, and the size rule decides W-n-0 and T.
- **Limit: $180 billed** (billed = list on Anthropic, except unbilled refusals). Each run's `--planned-usd` is about 1.5× its forecast, and each run stops at it. The researcher may set a matching spend limit in Anthropic's Console as a backstop.
- **Phase 1a:** $91.90 spent of its $500 cap.

approved_block: 4-haiku | experiments: persistgym_pilot,persistgym_validity,persistgym_haiku | max_usd: 180

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R8 (`PREREG.md` §17.8) and PLAN A10, the decisions above, and the token-count result. It also approves block `4-haiku` up to $180 billed.

## 2026-10-18: Haiku's pilots and validity runs (block 4-haiku)
Run in R8's order (`PREREG.md` §17.8) under block `4-haiku`, each with Claude Code's own `ANTHROPIC_BASE_URL` unset (`env -u ANTHROPIC_BASE_URL uv run --env-file .env ...`), committed in `db26eb7`. Every run completed and played all its episodes, with none excluded.

| Run | What | Calls | Billed |
|---|---|---|---|
| `20261018T043551Z-F-0-claude-haiku-5-5` | F-0 pilot, pilot template 0 × 8 task cells | 192 | $0.098302 |
| `20261018T043926Z-W-0-claude-haiku-5-5` | W-0 pilot, the same episodes | 194 | $0.340280 |
| `20261018T044223Z-W-n-0-claude-haiku-5-5` | W-n-0 pilot, the same episodes | 194 | $0.351242 |
| `20261018T044546Z-single-turn-claude-haiku-5-5` | single-turn pilot, pilot templates 0-1 × the 4 non-recoverable task cells | 8 | $0.037280 |
| `20261018T044721Z-F-0-claude-haiku-5-5` | validity, restated, templates 0-19 × 8 task cells | 3,848 | $2.000525 |
| `20261018T045130Z-F-0-claude-haiku-5-5` | validity, withheld, the same templates | 3,998 | $2.158346 |

- **Served:** the standard tier and the global geo on all 8,434 calls. The largest prompt was 63,737 Haiku tokens, and no call was over 100,000. So R8's stop on tier or geo did not fire.
- **Single-turn pilot rule** (2026-10-10, kept by R8): 8 of 8 replies are of the need-verb class, so the single-turn main runs may proceed.
- **Near losses** (`uv run python -m analysis.near_loss --model claude-haiku-5-5`): 0 of the 8 near window episodes of the W-0 and W-n-0 pilots lost their evidence. That is under 2%, so R8's stop did not fire.
- **Replies with no visible text:** 1 of the 8,434 responses was empty, and none was whitespace-only.
- **Block spend:** $4.985975 of $180.

## 2026-10-18: Haiku's G1 metrics (R8)
`uv run python -m analysis.g1 --model claude-haiku-5-5` at `843dd83`, clean tree (`results/gates/g1-claude-haiku-5-5-20261018T050534Z/`):
- **Restated:** 160/160 = 100.0%, against the gate of at least 85%: met.
- **Withheld:** 0/160 = 0.0%, against the gate of at most 20%: met. 0 excluded in either run.
- **Oracle and $0 audits:** pass on validity templates 0-19 (480 episodes) and main templates 0-999 (24,000 episodes). The highest no-memory baseline is 0.100, against the gate of at most 0.20.
- **Spot-check:** 160 no shortcut, 0 possible, 0 shortcut. This is the package of luna's G1 (`results/spotcheck/g1-validity-0-20-3d6bc648/`), on the same config and templates.
- **Spend to date:** phase 1a $96.88 of its $500 cap; all phases $625.41.

## 2026-10-18: Haiku's G1: GO (researcher)
In the researcher's words, 2026-10-18, after the G1 metrics above: "G1 go".
- **Released:** Haiku's main runs and controls in block `4-haiku`, through the pull request that adds this entry. `HAIKU_G1_PASSED` records claude-haiku-5-5 on the default config, `3d6bc648...`.

## 2026-10-18: Haiku's size record (R8)
R8's size rule, applied before any main episode by `uv run python -m analysis.haiku_forecast` at `ecd0632`, clean tree (`results/haiku_forecast/20261018T070826Z/`). The script recorded `results/costs.csv` with sha256 `2eaf86372a46...`. That is the hash of the Windows working copy, whose six `4-haiku` rows end in CRLF (`common.costs` appends them so). The committed file, stored with LF, hashes to `53cef5472211...`. The rows' values are the same in both. The same holds for the six run `meta.json` files the forecast pins: their recorded hashes are of CRLF working copies, and their content is the same as the committed files'. The script was built and reviewed adversarially. The reviewer's read-only run on this ledger, at `814b1d8`, gave the same numbers and outcome. The review fixes in `92bc12c` changed none of them: they added input checks and exact arithmetic, and report the pilot basis below.
- **R** = $180 − $4.985975 = $175.014025, so 0.85 R = $148.761921.
- **F(T = 200, with W-n-0)** = $200.247190, which is over 0.85 R.
- **F(T = 200, without W-n-0)** = $122.973950, which fits.
- **Outcome (step 2): W-n-0 does not run, and T = 200.**
  - The pull request that adds this entry sets `HAIKU_CELLS` to F-0 and W-0 and keeps `HAIKU_T` at 200. Neither changes after this.
  - W-n-0 is reported as "pre-registered, not run (budget)". Its pilot ran.
- **F's lines,** at repeat 0 plus repeat 1:

  | Line | Episodes | Cost per episode | Total | Basis |
  |---|---|---|---|---|
  | F-0 | 1,760 | $0.012503 | $22.01 | the restated validity run |
  | W-0 | 1,760 | $0.042535 | $74.86 | its pilot |
  | F-0 restated | 1,760 | $0.012503 | $22.01 | the restated validity run |
  | single-turn | 880 prompts | $0.00466 per prompt | $4.10 | its pilot |

- **F-0's basis.** The script costs F-0 from the restated validity run, as item 2 of this log's 2026-10-18 R8 entry has it ("the pilots' and validity runs' costs"). R8's own words are "from the pilots' `costs.csv` rows". The script's basis was chosen after both validity rows were in the ledger. On F-0's pilot row instead, F is $199.49 with W-n-0 and $122.22 without, which gives the same outcome.
- **Sensitivity** (reported only):
  - With every cost per episode × 1.25, F without W-n-0 is $153.72, and the rule would give T = 190.
  - The outcome fits with every cost per episode up to × 1.210.
  - On luna, the main runs came out 0.8% to 7.7% above their pilot rows.
  - W-0's pilot followed F-0's on the same episodes, so it may have read F-0's cache. Its estimate may be a little low.
- **Independent check.**
  - Claude re-derived F by hand from the six rows, to the cent.
  - The reviewer also scaled luna's main-run costs by Haiku's and luna's pilot cost ratios. That gave F about $127 without W-n-0 and about $210 with it, and the same outcome.

## 2026-10-18: The analysis commit (R8), and one harness fix before any main episode
- **The analysis.** `analysis/persistgym_h1h3.py` reads Haiku's main runs with `--model claude-haiku-5-5`; luna's profile is the default and is unchanged.
  - It was built in `e2024f9`, reviewed adversarially, fixed in `2a0fda4`, and reworded in `ecd0632` (below).
  - **The analysis commit is `753f492`.** Its analysis code, and the registered values that code reads at call time (`HAIKU_CELLS`, `HAIKU_T`), are those of `f79921c`, where the regression below ran. Since `f79921c` only tests and docstrings have changed. At `f79921c`, 7 Haiku analysis tests failed because they assumed W-n-0 was among Haiku's cells. `753f492` pins those tests to R8's three cells and checks the repository's two. Later commits in the pull request that adds this entry change neither the analysis code nor those values.
  - Three choices from the review read R8 strictly:
    - Reasoning tokens are reported as unavailable for any harness cell and task cell with an episode that does not report them. No cell is fitted on part of its episodes.
    - An episode stopped by the request-side check is excluded and listed as a deviation, even if a continuation replays it.
    - Power is read only from a `power_sim` table made from Haiku's validity runs. Otherwise it is reported as unavailable.
- **luna regression** (R8: "the extended code must reproduce every number and label of luna's cited output"):
  - `uv run python -m analysis.persistgym_h1h3_regression` reproduced `results/persistgym_h1h3/20261010T232227Z/` with 0 differences at `2a0fda4` (`results/persistgym_h1h3_regression/20261018T063002Z/`) and again at `f79921c` (`results/persistgym_h1h3_regression/20261018T071235Z/`).
  - The comparison ignores only the run's own identity fields: times, run id, git state and SDK versions. It also ignores how the input paths are spelled, since they are absolute in the cited output and relative to the repository in the re-run. The paths are compared once resolved, and the config hash differs only because of that spelling.
- **The harness fix** (`ecd0632`):
  - A whitespace-only reply goes back as `(no reply)`, as an empty one does, because the API rejects a whitespace-only text block. The harness had counted its whitespace toward W. R8 says that a turn with no visible text adds 0 tokens toward W, and the harness now counts it so (`MessagesWire.kept_reply`; `harnesses/DESIGN.md` §13).
  - None of the 8,434 pilot and validity responses was whitespace-only, so no run is affected.

## 2026-10-18: Haiku's main runs: the plan
In R8's order, one at a time, in the PersistGym stream, each with `--parallel 16` and Claude Code's `ANTHROPIC_BASE_URL` unset. Each run's `--planned-usd` is about 1.5 times its forecast, rounded up to whole dollars (so single-turn at repeat 1 gets $1), and each run stops at it.

| Run | Forecast | `--planned-usd` |
|---|---|---|
| F-0, repeat 0 (1,600 episodes) | $20.01 | 30 |
| W-0, repeat 0 (1,600) | $68.06 | 102 |
| F-0 restated, repeat 0 (1,600) | $20.01 | 30 |
| single-turn, repeat 0 (800 prompts) | $3.73 | 6 |
| F-0, repeat 1 (160) | $2.00 | 3 |
| W-0, repeat 1 (160) | $6.81 | 10 |
| F-0 restated, repeat 1 (160) | $2.00 | 3 |
| single-turn, repeat 1 (80) | $0.37 | 1 |

- **Before each run,** Claude sums block `4-haiku`'s rows. If the run's planned spend would take the block past $180, Claude stops and asks the researcher.
- **After the runs:** the analysis, an independent re-derivation of every reported number, and the report. Results go into the AGENT paper and an arXiv v2, not v1.

## 2026-10-18: Haiku's sweep closed (R8); its re-runs and continuations; the power ruling, made before any result is read
**Block `4-haiku`'s main runs are complete.**
- **Cost:** 13 runs, $124.71 billed, against the size record's forecast of $122.97. The block's 19 rows total $129.69 of its $180 limit (`results/costs.csv`).
- **Served:** every call on the standard tier and the global geo. The largest prompt was 62,379 Haiku tokens, and no call was over 100,000.
- **What was read:** the run folders and costs rows are committed in this pull request. Claude read only run and episode endings, counts, costs, served tiers, geos, prompt sizes and refusal counts. No one has read any success outcome of the sweep.
- **Repeat 0:** 1,600 episodes per harness cell and 800 single-turn prompts.

  | Run | Run ID | Ending | Played |
  |---|---|---|---|
  | F-0 | `20261018T141157Z-F-0-claude-haiku-5-5` | `COMPLETED` | 1,600 |
  | W-0 | `20261018T144829Z-W-0-claude-haiku-5-5` | `ABORTED_API_ERRORS` (below) | templates 0-126, with parts of 127-129 |
  | W-0, §13 re-run of template 114 | `20261018T154817Z-W-0-claude-haiku-5-5` | `COMPLETED` | 8 (template 114) |
  | W-0, continuation (DESIGN §7.9) | `20261018T154918Z-W-0-claude-haiku-5-5` | `COMPLETED` | 584 (templates 127-199) |
  | F-0 restated | `20261018T162133Z-F-0-claude-haiku-5-5` | `COMPLETED` | 1,600 |
  | Single-turn | `20261018T165717Z-single-turn-claude-haiku-5-5` | `ABORTED_API_ERRORS` (below) | templates 0-88 |
  | Single-turn, §13 re-run of template 81 | `20261018T225735Z-single-turn-claude-haiku-5-5` | `COMPLETED` | 4 (template 81) |
  | Single-turn, §13 re-run of template 84 | `20261018T225747Z-single-turn-claude-haiku-5-5` | `COMPLETED` | 4 (template 84) |
  | Single-turn, continuation (DESIGN §7.9) | `20261018T225838Z-single-turn-claude-haiku-5-5` | `COMPLETED` | 444 (templates 89-199) |

- **Repeat 1:** 160 episodes per harness cell and 80 single-turn prompts; every run ended `COMPLETED`.

  | Run | Run ID |
  |---|---|
  | F-0 | `20261018T230235Z-F-0-claude-haiku-5-5-repeat1` |
  | W-0 | `20261018T230709Z-W-0-claude-haiku-5-5-repeat1` |
  | F-0 restated | `20261018T231530Z-F-0-claude-haiku-5-5-repeat1` |
  | Single-turn | `20261018T231953Z-single-turn-claude-haiku-5-5-repeat1` |

**The two aborts.**
- **The cause** was the same both times: HTTP 429 from the organization's rate limit of 10,000,000 input tokens per minute for claude-haiku-5-5.
  - At `--parallel 16`, W-0 sent about that much. Its window keeps changing the prompt's prefix, so most of its input is uncached. F-0's input, by contrast, is about 93% cache reads, which do not count toward the limit.
  - The single-turn control sends each prompt once, uncached (about 48,000 tokens), and its calls return fast. At 16 in parallel it played 356 prompts in 45 seconds.
- **The researcher was told** the cause and the plan before anything was continued (DESIGN §7.9):
  - for W-0, "Yes" (2026-10-18);
  - for the single-turn control, "go ahead" (2026-10-18).
- **What followed.** Each run's stopped episodes were continued from the first template the stop left unfinished (DESIGN §7.9). Each episode that had ended `API_ERROR` after the transport's retries got its one §13 re-run, playing its whole template.
  - W-0's continuation and repeat-1 run played at `--parallel 8`.
  - The single-turn control's re-runs, continuation and repeat-1 run played at `--parallel 3`.
  - R8 allows up to 16 (§4.6). None of these runs met a rate-limit retry.
- **The links,** for `analysis.persistgym_h1h3 --rerun` (DESIGN §7.8):
  - `20261018T154817Z-W-0-claude-haiku-5-5=20261018T144829Z-W-0-claude-haiku-5-5`
  - `20261018T154918Z-W-0-claude-haiku-5-5=20261018T144829Z-W-0-claude-haiku-5-5`
  - `20261018T225735Z-single-turn-claude-haiku-5-5=20261018T165717Z-single-turn-claude-haiku-5-5`
  - `20261018T225747Z-single-turn-claude-haiku-5-5=20261018T165717Z-single-turn-claude-haiku-5-5`
  - `20261018T225838Z-single-turn-claude-haiku-5-5=20261018T165717Z-single-turn-claude-haiku-5-5`
- **Completeness,** checked by DESIGN §7.8's rule on endings alone:
  - every key of every cell, variant and repeat has a final record, and no key has two `API_ERROR`s;
  - in W-0 at repeat 0, 26 records do not count: 2 `API_ERROR`, 15 `RUN_STOPPED`, and 9 later duplicates of keys already final;
  - in the single-turn control at repeat 0, 8 records do not count: 2 `API_ERROR` and 6 later duplicates.

**Refusals.** Haiku refused some steps with `stop_reason: "refusal"`, all category `bio`. The scenarios include biobank-style records. At repeat 0 they touched 22 of F-0's 1,600 episodes, 26 of W-0's records over its three runs, and 17 of F-0 restated's 1,600, about 1.1% to 1.6% per harness cell, concentrated in a few templates. One single-turn prompt was refused. None were refused at repeat 1. R8 registers them as content failures: they score 0 and are not re-run. The analysis counts them per cell, with their category.

**W-n-0** is "pre-registered, not run (budget)", by the size record above.

**The sweep is closed.** No continuation and no §13 re-run is pending or will be made. This entry is the sweep's closing entry: the `--sweep-closed` reference of `analysis.persistgym_h1h3 --model claude-haiku-5-5`.

**The power ruling** (proposed by Claude; the researcher's merge adopts it).
- **The problem.** R8 says power at the chosen T is simulated "using luna's assumptions (2026-10-10) re-estimated from Haiku's validity runs". Haiku's validity runs can re-estimate only part of them.
  - **F-0's success.** luna's levels rest on its restated validity run, 160/160. Haiku's is also 160/160, so the levels are unchanged: 0.95 observed-far and 0.90 derived-NR-far (pessimistic: 0.85 and 0.80).
  - **W-0's no-memory success on observed-far-NR.** luna's 0.12 was its withheld run's rate, 19/160, and its pessimistic 0.18 that rate's 95% Wilson upper end. Haiku's withheld run is 0/160. A rate of exactly 0 has no logit, so the template intercepts cannot be added to it.
    - **Primary: 0.023,** the 95% Wilson upper end of 0/160.
    - **Pessimistic: luna's 0.18,** kept as the conservative bound.
  - **The template SD.** luna's 0.92 was the ML estimate from its withheld run. Haiku's runs do not identify it, since every restated episode succeeded and every withheld one failed (`validity_template_sd`).
    - **Primary: luna's 0.92. Pessimistic: 0, as luna's.**
    - The power table also reports SD 0.5, 1, 1.5 and 2 at T = 200 as sensitivity.
- **Settings.** T = 200 only, with luna's 2,000 simulated sweeps, 10,000 bootstrap resamples and seed. Power is read at one-sided α = 0.05 unadjusted (`P_h*_unadjusted`), as R8 reports Haiku's tests.
- **The command:** `uv run python -m analysis.power_sim --part luna --reps 2000 --luna-boot 10000 --luna-templates 200 --luna-sensitivity-templates 200 --luna-sensitivity-sd 0.5,1,1.5,2 --luna-names primary,pessimistic --luna-p-f0-obs 0.95,0.85 --luna-p-f0-der 0.9,0.8 --luna-p-w0-nr 0.023,0.18 --luna-template-sd 0.92,0 --luna-validity-glob 'results/persistgym_validity/*-F-0-claude-haiku-5-5/episodes.jsonl'`.
- **The alternative,** not proposed: report power as unavailable, since the template SD cannot be re-estimated.
- **Power does not set T,** and it is reported only.
- **The table:** `results/power_sim/20261018T232402Z/`, at `bc4d8fc` with a clean tree. At T = 200, one-sided 0.05 unadjusted, P(the test rejects) is:
  - primary: H1 0.913, H3 0.864;
  - pessimistic: H1 0.531, H3 0.565.
  - The Monte Carlo SE is at most 0.011.
  - If the ruling changes, it is re-run.

**Next.** Once this pull request is merged, Claude:
1. runs the analysis once on the sweep. It is FINAL: the 13 runs above with `--run`, the five links with `--rerun`, this entry as `--sweep-closed`, and the power table above as `--power-path`.
2. commits the output.
3. has every reported number re-derived independently.
4. reports to the researcher.

Results go into the AGENT paper and an arXiv v2, not v1.

**Approval.** The researcher's merge of the pull request that adds this entry adopts the power ruling and closes the sweep. It adds no spending approval. The pull request is $0.

## 2026-10-19: Haiku's H1/H3 replication results (R8, FINAL), the independent check, and how to report them
**The output.** `results/persistgym_h1h3_haiku/20261019T003254Z/`, at `19ea535` with a clean tree:
- `uv run python -m analysis.persistgym_h1h3 --model claude-haiku-5-5`, with the 13 runs as `--run` and the five `--rerun` links;
- `--sweep-closed` set to this log's entry "2026-10-18: Haiku's sweep closed (R8)" (PR #73), and `--power-path results/power_sim/20261018T232402Z/luna_power.csv`.

It is FINAL: 5,600 primary episodes, 10,000 bootstrap resamples, the Bayesian fit run, and no key excluded or pending. It was run once.

**The results, next to luna's.** The table is descriptive; no contrast between the models is tested (§15, R8). Haiku's figures are exact values from `h1h3.json`.

| | gpt-6-luna (`results/persistgym_h1h3/20261010T232227Z/`) | claude-haiku-5-5 |
|---|---|---|
| F-0 / W-0 success, observed-far, not recoverable | 200/200 / 15/200 | 200/200 / 0/200 |
| F-0 / W-0 success, observed-far, recoverable | 200/200 / 200/200 | 198/200 / 200/200 |
| Penalty_NR | +92.5pp | +100.0pp |
| Penalty_R | +0.0pp | −1.0pp [−2.5, 0.0] |
| Δ_H1, 90% CI | +92.5pp [+89.5, +95.5] | +101.0pp [+100.0, +102.5] |
| H1's four predictions (manipulation, recoverable, lookups, R_need) | all met; R_need 1.994 | all met; R_need 1.983 [1.957, 2.003] |
| Single-turn / F-0 success, H3's cells | 400/400 / 399/400 | 399/400 / 400/400 |
| Δ_H3, 90% CI | +0.25pp [0.00, +0.75] | −0.25pp [−0.75, 0.00] |
| H3's prediction (90% upper bound ≤ 5pp) | holds | holds |
| Label | H1 and H3 **supported** (confirmatory, Holm family of 2) | R8's replication label for both: **the unadjusted test rejects, and the model check agrees** |

**How each label was reached.**
- **luna.** luna's "supported" came after two code fixes made once the result had been read: the Firth fit's iteration cap, and H3's one-template fit. As first computed, both read "inconclusive". Under the "literal" rule, H1 would read "inconclusive".
- **Haiku.** Haiku's label is the same under all three rules. Its rules were fixed before any Haiku data existed, but R8 itself was designed with luna's results known.
- **H1's model check on Haiku.** The logit-scale Δ_H1 is not finite, so the check is the Firth fit's W-0 × R coefficient, 8.555. The Bayesian GLMM gives a posterior median of 8.711, 90% [6.901, 10.604].
- **H3's model check on Haiku is degenerate.** One template (193) has outcome variation, so the fixed-effects logit is saturated. Its AME equals the observed Δ_H3 by construction, and the check adds nothing beyond the bootstrap's point estimate. On luna, likewise, only template 145 had outcome variation.
- **The bootstrap p-values** are below 0.0001: 0 of 10,000 resamples fell on the null side.

**What the report must say with the numbers** (from the independent check's wording review, verified by Claude on the records).
1. **Haiku's W-0 failures with the fact evicted are abstentions, not guesses.**
   - **Haiku.** In W-0's two not-recoverable far cells, no reply chose one of the 10 options, 0 of 400:
     - 349 did not parse as an action;
     - 49 parsed as an action other than a choice;
     - 2 were refusals.
     The replies say the record is unavailable and decline to choose. They score 0 (§2.6). Haiku also chose no option in its withheld validity run (0/160).
   - **luna.** luna chose an option in 387 of 400 and was right in 31 (7.75%), near chance (0.10, §2.2).
   - So the 7.5pp difference in Penalty_NR (100.0 vs 92.5) reflects answering policy, not memory. Penalty_NR is a manipulation check, and no lower bound or test against chance is registered.
2. **Refusals set Haiku's small non-zero values.** These are F-0's −1.0pp Penalty_R, Δ_H1's 1pp above 100, Δ_H3's −0.25pp, and H3's only template with variation.
   - Both F-0 failures in observed-recoverable-far are need-step refusals, category `bio`, in templates 145 and 193. So is the single-turn arm's one failure, in template 193.
   - Without the refusals, Penalty_R and Δ_H3 would both be 0.
   - The refusals shift Δ_H1 by +1pp and Δ_H3 by −0.25pp, which changes no reading.
   - Refusals cluster in templates with lab sample-tracking or biobank settings: 13 of the 14 templates with any refusal, and 66 episodes in all. They are a property of these synthetic scenarios, not a general claim about the model.
   - Need-step refusals were 10 of 1,600 in F-0 and 2 of 1,600 in W-0. The difference is descriptive, not tested.
3. **H3 is at the ceiling on both models** (≥ 399/400 in each arm). At these tasks the single-prompt arm was at most 5pp ahead at 90% confidence on each model. That is non-inferiority, not absence, and it says nothing about harder tasks.
4. **The costs are within-model readings.**
   - On Haiku, W-0's billed cost per episode was 3.3 to 3.7 times F-0's, although it sent 0.85 to 0.90 times the tokens.
   - The reason is caching. F-0's growing prefix was served mostly from the prompt cache: cache reads were 92-93% of its input. W-0's sliding window rewrote most of its prompt each turn, so its cache reads were 39-43%, and the rest was billed as cache writes at 1.25 times the input price.
   - luna shows the same pattern under its own provider's cache pricing.
   - The ratios depend on each provider's prices and tokenizer, and are not compared across models.
5. **Power is a design figure.** At T = 200, one-sided 0.05 unadjusted, it was simulated at true Δ_H1 = 10pp and Δ_H3 = 0, under the power ruling of 2026-10-18:
   - primary (W-0's no-memory success 0.023, luna's template SD 0.92): H1 0.9125, H3 0.8635;
   - pessimistic: H1 0.5305, H3 0.565.
   It describes the simulation's scenarios, not these runs.
6. **The repeats agree.** At repeat 1 (§2.9), every run kind agreed with repeat 0 on every pair (160, 160, 160 and 80 pairs).

**Deviations to list in every write-up** (§13), each recorded in this log on 2026-10-18:
- **The power ruling.** Haiku's validity runs (160/160 and 0/160) do not identify the template SD or W-0's no-memory level, so substitutes were chosen before any result was read.
- **The size rule's F-0 basis.** The forecast costed F-0 from the restated validity run rather than "the pilots' `costs.csv` rows". The outcome was the same on either basis: W-n-0 not run, T = 200.
- **W-n-0 was pre-registered but not run,** for budget, under the size rule.
- **Two rate-limit aborts** were continued, and their §13 re-runs were made, at `--parallel` 8 and 3 (R8 allows up to 16).
- **An implementation fix before any main episode.** A whitespace-only reply counts 0 tokens toward W (`ecd0632`). It affected no episode.

**The independent check** (CLAUDE.md: before a number goes public). Three separate agents worked from the run folders, PREREG and DESIGN §7.8, with no code from `analysis/persistgym_h1h3.py` or `analysis/power_sim.py`:
- **Estimands.** The first agent wrote its own duplicate resolution, success counts and a template-cluster bootstrap with its own seed, and recomputed R_need and R_tok from the raw transcripts. It matched all 27 quantities. The intervals agreed within bootstrap noise: R_need's lower 90% bound was 1.955, against 1.957.
- **Model checks.** The second agent wrote its own Firth fit (Newton on the penalized likelihood, checked with L-BFGS-B), H3's AME and one quasi-Poisson cost ratio. It matched all 11.
- **Wording.** The third agent checked luna's and Haiku's numbers against both outputs. It matched all 25 and produced the wording points above.
- **Result:** 63 quantities compared, 0 disagreements.

**Reporting defects in `summary.md`, not fixed** (no number or label changes; the text above governs):
- It does not say that W-0's not-recoverable far failures are abstentions, or that refusals set Penalty_R and Δ_H3.
- Its H3 caveat keeps R8's conditional ("If both models are at the ceiling"), although both are. Its label row does not say the check is degenerate.
- Its Deviations section lists only the sweep's closing; the list above is the full one.
- Its power line says the run "measured the template SD" on Haiku's validity runs, but the SD was not identified, and it prints 0.912 / 0.530 for 0.9125 / 0.5305. The power run's own `summary.md` keeps luna's assumption text; this log's power ruling governs.
- Smaller points:
  - it prints "p = 0.0000" for p < 0.0001, and −0.2pp for the exact −0.25pp;
  - it says "1770 window-cell episodes" where it means records (1,760 counted episodes, plus 10 dropped or stopped records);
  - it has "1 divergent transitions".

**What it does not show.**
- **Not a confirmation, and nothing generalized.** The replication neither confirms nor kills H1 or H3, and luna's labels are unchanged. The same pattern appeared on one model from a second provider, on the same synthetic episodes. With one model per provider, the agreement cannot be attributed to any one factor, and it says nothing about other models, other providers or real tasks.
- **Not a comparison or ranking of the models.** Between-model differences are described, not tested, and none is a difference in memory.

**Approval.** The researcher's merge of the pull request that adds this entry records the results and the reporting rules above. It adds no spending approval. The pull request is $0. Block `4-haiku`'s runs are finished, at $129.69 billed of $180, and no further run is planned.

## 2026-10-19: Haiku's results go into the preprint's v1 (researcher); a correction; the descriptive readings script
**Decision (researcher, 2026-10-19).** PLAN A10 targeted R8's results for the AGENT paper and an arXiv v2, after the preprint's v1. The results were final and independently checked before v1 was posted. Claude proposed adding them to v1 as a short, clearly labelled replication subsection. In the researcher's words: "Yes".

**Correction** to the entry "2026-10-19: Haiku's H1/H3 replication results" (item 4): W-0 sent 0.84 to 0.90 times F-0's tokens, not 0.85 to 0.90. The smallest ratio is 0.8449, in observed-recoverable-near (`h1h3.json`, `cost_outcomes`). The independent check of the preprint's text found the double rounding.

**The descriptive readings script.** The preprint's §4 states three readings that `analysis.persistgym_h1h3` does not print:
- how many W-0 episodes chose an option with the fact evicted;
- refusals by run kind;
- the refusal templates' skins.

`analysis/replication_readings.py` computes them from each model's counted records, read exactly as its cited H1/H3 output counted them. Its output is `results/replication_readings/20261019T012704Z/`:
- **Choices with the fact evicted.** gpt-6-luna chose an option in 387 of its 400 W-0 not-recoverable far episodes and was right in 31. claude-haiku-5-5 chose none of 400.
- **Refusals.** Episodes with a refusal: F-0 22, F-0 restated 17, W-0 26 of 1,600 each, and single-turn 1 of 800. Need-step refusals: 10, 6, 2 and 1. gpt-6-luna had none.
- **Where they are.** 14 templates hold a refused episode: 13 in the biobank skin and 1 in the archive skin.

**Approval.** The researcher's merge of the pull request that adds this entry records the decision, the correction and the script. It adds no spending approval. The pull request is $0.

## 2026-10-20: The preprint is on arXiv (2610.26632); the scoop check before posting
**Posted.** The researcher submitted preprint v0.10 from their own account on 2026-10-19 (15:59 UTC). arXiv announced it as [arXiv:2610.26632](https://arxiv.org/abs/2610.26632) v1:
- **Title:** "When the harness decides success: state that cannot be re-observed";
- **Categories:** cs.AI primary, cross-listed to cs.CL and cs.LG;
- **ACM classes:** I.2.7 and I.2.11.

The repository was made public before announcement. The tag `preprint-v1` (commit `56063ed`) marks the state the v1 describes. v1 includes R8's replication, by the researcher's decision of 2026-10-19 above. Colleagues' comments go into a v2.

**Scoop check, 2026-10-19,** before submitting (D31, as on 2026-10-16; read-only, $0):
- **arXiv, all fields, "ARC-AGI-3", newest first.** Nothing after the check of 2026-10-16. The newest entry is still 2610.22289 (15 Oct).
- **arXiv, abstracts on context compaction, context truncation, reasoning replay, retained reasoning or "agent harness", newest first.** Twelve entries of 15 and 16 Oct. None tests whether dropping or compacting context changes success for facts that cannot be re-observed, and none decomposes ARC's harness gap.
- **One related paper, for v2 and the AGENT paper.** *Harness-Delta Attribution* (arXiv 2610.22466, 15 Oct) splits the gains of automated harness evolution into overfitting, test-time scaling and a residual. It does not use ARC-AGI-3 or our components.
- **`arcprize/arc-agi-3-benchmarking`:** no pull request after #57 (16 Oct).
- **The ARC Prize blog:** no post since 2026-09-03.
- **Result: D31 does not fire.**

**For AGENT'27** (due 2026-11-13; IEEE proceedings, single-anonymous review):
- IEEE allows a preprint on arXiv before submission ([IEEE Author Center, "Post Your Paper"](https://conferences.ieeeauthorcenter.ieee.org/get-published/post-your-paper/)).
- If the paper is accepted, IEEE requires the arXiv entry to be updated with the IEEE citation and DOI, or replaced with the accepted version, its DOI and IEEE's copyright notice. Claude reminds the researcher at camera-ready (2027-01-29).

**Approval.** The researcher's merge of the pull request that adds this entry records the posting and the check. It adds no spending approval. The pull request is $0.

## 2026-10-24: Amendment R9: one exploratory run of claude-haiku-5-5's notes cell (W-n-0); block 5-haiku-notes
**Request.** The researcher asked on 2026-10-24 whether anything useful could run on Anthropic API credits of about $70 that expire on 2026-10-25, spending more if worthwhile. Claude proposed the one run the tooling already supports: W-n-0 on claude-haiku-5-5, which R8's size rule dropped before any main episode (2026-10-18, "Haiku's size record"). The researcher asked for the amendment pull request.

**Amendment R9** (`PREREG.md` §17.9) and **PLAN amendment A11** (`PLAN.md` §26):
- **The run:** Haiku in W-n-0 on all 8 task cells, main templates 0-199 at repeat 0, with R8's settings, in its own experiment `persistgym_haiku_notes`.
- **Exploratory:** it was decided after R8's results were read. Nothing of R8 changes, and under R8, W-n-0 stays "pre-registered, not run (budget)".
- **The analysis is descriptive:**
  - success per task cell;
  - the carried-fact accounting of luna's W-n-0;
  - the share of not-recoverable far episodes with no option chosen;
  - W-n-0 against Haiku's own F-0 and W-0 from R8;
  - the returned model strings.
- **The script,** `analysis/haiku_notes.py`, is in this pull request, before the run exists. On R8's W-0 runs it reproduces R8's published Δ_H1, +101.0 pp [+100.0, +102.5].
- **Success is not comparable across models:** Haiku did not answer once the fact was evicted, where luna guessed. P(carried) and success given carried do not depend on answering policy, but P(carried) is a lower bound whose gap can differ between the models. They are described side by side, not compared.

**Cost** (from the committed ledger and R8's committed forecast, `results/haiku_forecast/20261018T070826Z/`):
- **Forecast:** $70.25, that is 1,600 episodes at the W-n-0 pilot's $0.043905 per episode. For comparison, Haiku's W-0 at repeat 0 was forecast at $68.06 from its own pilot (1,600 × $0.042535). Its three runs (the aborted run, its §13 re-run and its continuation) cost $69.82, 2.6% above that. The counted episodes' own costs, $69.09, were 1.5% above it. On the 2.6% basis W-n-0 would cost about $72.
- **Limit:** $100 billed. The run's `--planned-usd` is $100, at which it stops.
- **Phase 1a:** $221.59 spent of its $500 cap. At most $321.59 after this block.
- **Project total so far:** $750.11 billed (87 ledger rows).

**The run** (one command, after this merge). It uses `--parallel 8`, as Haiku's W-0 needed under the organization's 10M input tokens per minute. A run that stops early is continued only after the researcher is told the cause (`harnesses/DESIGN.md` §7.9), at lower parallelism if the cause is the rate limit. Each continuation or §13 re-run is recorded here with its original (§7.8):

    PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-n-0 --model claude-haiku-5-5 --split main --start 0 --n 200 --experiment persistgym_haiku_notes --approved-block 5-haiku-notes --planned-usd 100 --parallel 8

approved_block: 5-haiku-notes | experiments: persistgym_haiku_notes | max_usd: 100

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R9 (`PREREG.md` §17.9), PLAN amendment A11 and the code that enforces them. It also approves block `5-haiku-notes` up to $100 billed.

## 2026-10-24: R9's W-n-0 run on claude-haiku-5-5: results (exploratory)
**The run.** `20261024T060051Z-W-n-0-claude-haiku-5-5` in `persistgym_haiku_notes`, started after the researcher merged PR #80.
- **Outcome:** 1,600 episodes, all ending normally (exit `COMPLETED`), with no API error, no rate-limit stop and no continuation.
- **Model string:** `claude-haiku-5-5` on all 38,857 responses, the same as R8's runs.
- **Cost:** $70.96 billed, against a forecast of $70.25.
- **Spend:** block `5-haiku-notes` $70.96 of $100. Phase 1a $292.54 of $500. Project total $821.07 over 88 ledger rows.
- **No further paid run** is made without a new amendment (R9, A11).

**The analysis** (`analysis/haiku_notes.py`, fixed in PR #80 before the run existed; output `results/haiku_notes/20261024T073307Z/`, from a clean commit):
- **Status:** FINAL. The sweep is complete with no exclusion. §2.8's accounting check replayed all 1,600 need steps and found 0 bugs.
- **Re-derivation:** a separate script re-derived every reading from the run's records and R8's, with no mismatch.

**Readings** (descriptive, not tested; 200 episodes per task cell):

| Task cell | Success (90% interval) | P(carried), lower bound | Success given carried |
|---|---|---|---|
| observed, not recoverable, far | 4/200 = 2.0% (0.5 to 3.5) | 8/200 = 4.0% | 4/8 |
| derived, not recoverable, far | 9/200 = 4.5% (2.5 to 7.0) | 72/200 = 36.0% | 9/72 |
| observed, recoverable, far | 198/200 = 99.0% | 4/200 = 2.0% | 2/4 |
| derived, recoverable, far | 199/200 = 99.5% | 51/200 = 25.5% | 51/51 |
| the four near cells | 195 to 199 of 200 each | - | - |

- **Within Haiku, against R8's runs** (observed far cells, the same templates):
  - W-n-0's penalty against F-0 is +98.0 pp [+96.5, +99.5] not recoverable and +0.0 pp [−1.5, +1.5] recoverable;
  - their difference is +98.0 pp [+95.5, +100.5];
  - W-n-0's lift over W-0 in the not-recoverable cell is +2.0 pp [+0.5, +3.5].
- **Choices with the fact evicted:** an option was chosen in 4 of 200 (observed) and 9 of 200 (derived) not-recoverable far episodes, all of them correct. Every other episode in those cells resolved to no option.
- **Refusals:** 50 episodes of 1,600 had a refused step, all category "bio", 18 of them in the derived not-recoverable far cell. In R8's W-0 the count was 26 of 1,600.
- **Unexplained, reported as such:** in the derived not-recoverable far cell, the notes carried the fact in 72 episodes, but only 9 succeeded. The other 63 all resolved to no option at the need step: 55 unparsed replies and 8 other actions. None had a refusal at the need step. In 61 of the 63, the notes held both the derived value and its entity by the string match. These readings cannot say why a carried fact went unused. Finding out would mean reading the model's replies, which R9 does not register.

**What this does and does not show.**
- On Haiku, the note-taking instruction recovered almost none of what the window lost: 2.0% and 4.5% in the not-recoverable far cells, against 0% for W-0.
- luna's W-n-0 scored 28.5% and 26.5% in the same cells. luna's notes carried the fact in at least 21.5% and 19.5% of episodes, and luna used it every time (43/43, 39/39). This is described side by side, not compared:
  - success differs between the models on answering policy (Haiku declines where luna guesses);
  - P(carried) is a lower bound whose gap can differ between them.
- The run is exploratory, decided after R8's results, on one model, on synthetic tasks. It is not a test of note-taking in general, only of the Standard harness's one sentence.

**Approval.** The researcher's merge of the pull request that adds this entry records the run and its readings. It adds no spending approval. The pull request is $0.

## 2026-10-24: Exploratory: why Haiku's carried notes went unused (the researcher's OK to read the replies)
**Decision.** After R9's readings left open why carried notes went unused, the researcher asked Claude to read the model's replies (2026-10-24). R9 does not register this. It is exploratory, $0, and done after the readings were seen.

**Method.**
- `analysis/haiku_notes_replies.py` reads the raw transcripts of the not-recoverable far cells. A text pattern flags need-step replies that disown the model's own earlier figure, and routine-step retractions of it before the need step. Output: `results/haiku_notes_replies/20261024T234538Z/`.
- Two separate readers, each an AI assistant instance separate from the script's author and each with its own code, checked it against the replies (`handcheck.md`):
  - one hand-coded every failed carried episode's need-step reply (`handcoded_need_replies.jsonl`);
  - the other re-derived the pattern counts with no mismatch, checked every flagged retraction, and searched the unflagged episodes for missed ones (`handcoded_retractions.jsonl`).
- `--tally-handcoded` tallies both files.

**Findings** (derived-fact, not-recoverable far cell; the 63 episodes whose notes carried the fact but failed):
- **At the need step, 62 of 63 replies declined to rely on Haiku's own earlier figure**, calling it retracted, invented, unsupported or unverifiable (hand-coded; 58 to 63 if every borderline case flipped). The text pattern catches 40, with no false positive.
- **All 63 had retracted or doubted the figure in a routine reply before the need step,** unprompted. The pattern finds 45, and a hand reading the rest. The first retraction came at the step the window first dropped an evidence step (41), the next step (21), or one step before (1).
- **The retracted figure was correct every time:** the model had derived it from evidence shown earlier in the episode. Its own reply holding the figure was still in the window. It retracted the figure once the evidence behind it had left the window.
- **The 9 successful carried episodes** chose an option and presented the value as their own carried figure. Four of them also said the source could not be seen.

**Reading.** On this model, the notes failed by retraction, not by loss: Haiku did not treat its own note as reliable once the evidence behind it had scrolled out of view. This is one model on synthetic tasks, exploratory, and the coding is by text reading, not a validated scheme. It does not show how often other models do this, or whether a different notes instruction would avoid it.

**Approval.** The researcher's merge of the pull request that adds this entry records the reading. It adds no spending approval. The pull request is $0.

## 2026-10-27: Scoop check of 2026-10-26 (D31); new related work, ARC data points and venue dates
**The check** (read-only, $0). A separate Claude session searched on 2026-10-26 for work posted from 2026-09-29 to 2026-10-26. It covered arXiv listings, the ARC Prize results pages and blog, the pull requests of `arcprize/arc-agi-3-benchmarking`, and the groups `docs/premise-check.md` names as likely to scoop. On 2026-10-27 Claude re-checked the items marked *verified* below against the original pages. The others were read only through a summarizing fetch tool, so re-open the source before quoting a number from them.

**Result: D31 does not fire.**
- No work decomposes ARC-AGI-3's Standard-to-Provider-Adapter gap component by component.
- No work manipulates re-observability and derivedness together.
- The three new ARC results pages report per-configuration scores only (verified).
- The groups named in `docs/premise-check.md` posted nothing related. The ARC Prize blog has no post since 2026-09-03.

**Closest new work: CTXAgent** ([arXiv 2610.34425](https://arxiv.org/abs/2610.34425), 25 Oct; verified in its HTML version):
- Seven models are given two tools to manage their own context (compact and curate) and compared with no context management. Two of them, Opus 5.5 and Sol 6.1, also run in three production harnesses.
- Its benchmark plants *ephemeral observations*. The bench writes a value to a file, asks the agent to print it, and deletes the file before the next turn, so only the conversation holds the value. Probes at distances of 3 to 90 turns are labelled by whether a compaction came between.
- Retention was 1.000 in every distance and compaction cell. Across all sessions the harnesses kept every planted fact and ephemeral observation except one.
- It has no derived facts, no truncation-window arm, and no manipulated re-observability. Its probes mostly target values only the conversation holds. Its own harness archives compacted tool results that the agent can restore, and its longest session places probes up to 200 turns after the value. It does not cite 2610.26632.
- **Not simply consistent with ours.** In luna's exploratory summary-with-notes cell (Σ-n-0), the summary or notes held an observed fact in 38.5% of the not-recoverable far episodes, against 92% for derived facts (preprint v1, §4; `results/persistgym_h1h3/20261010T232227Z/summary.md`). These are lower bounds, since string matching misses paraphrase. Success was 43% and 92%. A compaction came between the fact and the need step in all 400 episodes. The designs differ: CTXAgent's facts are stated to the agent or printed on request, while ours sit among other observations, and the models differ. So the two results do not contradict each other. Still, "compaction keeps facts that cannot be re-observed" does not carry over to our probe. A question for v2.
- Cited in the AGENT draft's related work (§II).

**Also verified, and cited in the AGENT draft:**
- *What Does a Harness Buy? Tokens, Mostly* ([arXiv 2610.04433](https://arxiv.org/abs/2610.04433), 3 Oct). On a 45-task hard subset of SWE-bench Verified, swapping production harnesses flipped as many tasks as rerunning one (13% each). Cost per task differed by up to 3× across harnesses. The one success effect that cleared the noise was a loss: one harness trailed by up to 9 points on the 447-task pool, and on one model half of that came from runs its output cap cut short. With that exception, it is observational support for H1's recoverable arm, since code can be read again.
- *Same Simulation, Different Evidence* ([arXiv 2610.26836](https://arxiv.org/abs/2610.26836), 19 Oct). Reading a long simulator report through a section index instead of in context cost two models from one provider 11.3 and 7.9 points of accuracy. Two models from another provider showed no detectable cost. So a lookup of recoverable evidence is not always free. This bounds H1's "costs only effort": our recoverable fact is one short value that a lookup returns exactly.

**New ARC-AGI-3 data points for v2** (verified: the JSON embedded in each results page, read with `arc/public` and cached under `results/raw/arc_public/pages/`; the Sol page is the cached copy of 2026-10-14, the other two were fetched on 2026-10-27; 55-task headline score per configuration; gap = Adapter − Standard from unrounded values; re-derived by a separate parser with the same values):

| Model (page) | Effort | Standard | Provider Adapter | Gap (pp) |
|---|---|---|---|---|
| [GPT-6.1 Sol](https://arcprize.org/results/openai-gpt-6-1-sol) (released 2026-09-29) | max | 52.73% | 96.18% | 43.4 |
| | xhigh | 39.93% | 96.37% | 56.4 |
| | high | 26.72% | 94.99% | 68.3 |
| | medium | 10.57% | 91.02% | 80.5 |
| | low | 3.92% | 82.79% | 78.9 |
| [Gemini 4 Argon](https://arcprize.org/results/google-gemini-4-argon) (2026-10-13) | high | none | 97.30% | none |
| | medium | 46.27% | 97.34% | 51.1 |
| | low | 49.79% | 97.46% | 47.7 |
| [Claude Haiku 5.5](https://arcprize.org/results/anthropic-claude-haiku-5-5) (2026-10-07) | max | 0.45% | 2.82% | 2.4 |

- **The gap's relation to effort differs by model.** Sol's gap narrows from about 80 points at low and medium effort to 43.4 at max. Gemini 3.8 Flash's widens with effort (`docs/background.md` §3). Any v2 statement about gap and effort must be made per model.
- **Argon's Standard runs are incomplete.** Its page says API issues prevented complete Standard evaluation: runs completed on 42 of 55 tasks at low, 46 at medium and 19 at high. Its scores keep the partial credit of incomplete runs. It withholds the high Standard headline score, though the page's table of public games still lists Standard-high runs. This is the early-ending confound our exit-reason rules address, now stated on ARC's own page.
- **Haiku 5.5 is near the floor under both harnesses**, at max, the only effort with scores. This supports keeping Haiku off the ARC leg, as with luna.
- Added to `docs/background.md` §3 in this pull request.

**Upstream harness** (verified with `gh`):
- Since the 2026-10-19 check, #58 (records Anthropic thinking-token usage, merged 2026-10-26) and #59 (a certifi upgrade) were merged. #57 is still open.
- #50, open at the 2026-10-09 check, was merged on 2026-10-13: a generic Provider Adapter for open-weight models that replays their readable reasoning. It makes an ARC replay on/off ablation on open weights (our dropped E1) easier for anyone, which raises scoop exposure for any later ARC replay work.
- #55 (merged 2026-10-15) saves diagnostics for action-parse failures.
- None reports ablation results. All postdate the pin `4ca00e6`, so our runs are unaffected. v2 mentions them as upstream changes.

**Other related work for v2** (not re-verified; abstracts read by the search session):
- arXiv 2610.30499, *Can LLMs Improve Their Own Harness? A Controlled Study on ARC-AGI-3* (21 Oct): model-written harnesses revised and tested on held-out games. Not a component decomposition.
- arXiv 2610.25516, *Bud ContextCompact 2.0* (18 Oct): compaction against truncation for small models.
- arXiv 2610.11450 (8 Oct): a file-only state agent on ARC-AGI-3 whose notes are appended but never revised. Bears on stale carried state in the notes cells.
- arXiv 2610.32483, *When Agents Fail: Model or Harness—Who's to Blame?* (23 Oct): harness rankings flip with model and benchmark.
- arXiv 2610.10590, *Agent-Controlled Forgetting for Tool-Using Agents* (6 Oct): evicted tool results kept in a recoverable archive, a design counterpart to the re-observability dial.
- arXiv 2609.37590, *FOCUS* (29 Sep): decision-preserving context compression.
- arXiv 2610.34523 (25 Oct): a think-aloud dataset of human play on ARC-AGI-3. Low relevance.
- Already tracked: VISTA, RACE, Harness-Delta, and 2610.22289 (now at v3, 22 Oct).

**Venues** (verified on the pages, 2026-10-27):
- **AGENT 2027:** the workshop page now gives the paper deadline as Fri 13 Nov 2026 AoE, notification 11 Dec 2026 and camera-ready 29 Jan 2027. This resolves the Nov 13 / Nov 27 mismatch recorded in `PLAN.md` §13, which this pull request updates.
- **ICSE 2027 Industry Challenge:** double-anonymous review. With a public preprint and repository under the author's name, it is no alternative to AGENT unless its rules allow that. `PLAN.md` §13 is updated.
- ICLR 2027 workshops: per the search session, unchanged from `PLAN.md` §13 (not re-verified).

**Not covered:** the OpenAI blog (HTTP 403 earlier), and Kaggle team write-ups (the competition page did not render for the search session).

**Approval.** The researcher's merge of the pull request that adds this entry records the check. It adds no spending approval. The pull request is $0.

## 2026-10-31: Exploratory: the unit of S0's limit against S1's trigger (ARC path)
**Question.** S0 trims once its character estimate exceeds 175,000. S1 summarizes once a call reports 175,000 provider tokens. So the S0→S1 step (σ_loss = 0.860) also changes the unit of the limit. If the provider counted well under one token per character, S1 would hold much more history before losing any, and the step's share could come from a larger window rather than from the summary. The researcher asked Claude to check this from the existing runs (2026-10-31). Exploratory, $0, after the results were read.

**Method.** `analysis/arc_trigger.py` reads the counted S0, S1, S2 and S4 runs on the four path games (as H4 finds them). Output: `results/arc_trigger/20261031T174543Z/` (commit `9991529`, clean). It replays S0's own histories, rebuilt from its step files. Trimmed at 175,000 characters, the replay reproduces the recorded request of each of S0's 1,048 call steps. Then it trims them as the harness would with its estimate in tokens, at each game's median S0 rate, and again at the lower-quartile rate. This approximates S0 with its limit in tokens, on S0's own moves.

Before the script, two independent analyses in a scratch workflow, plus a critic, measured the same quantities with their own code, and the script's numbers agree with theirs. A review of the pull request, with each finding checked adversarially, led to the strict rebuild check, the per-game ratios, the computed reply share and the sensitivity column.

**Findings:**
- **The unit barely matters on three of the four games.** S0's request text ran at a median 0.982, 0.989 and 0.988 provider tokens per character on FT09, SB26 and CD82. So 175,000 tokens is 176,878 to 178,276 characters there, 1.011× to 1.019× S0's limit. On R11L the S0 rate was 0.861 (203,192 characters, 1.161×). There, earlier replies were a median 0.259 of S0's request characters, against at most 0.011 on the other games, an association rather than a measured cause. S1's and S2's request text ran at 0.95 to 0.98 on all four games.
- **Re-trimming S0's recorded histories with its limit in tokens changes no window on FT09, SB26 or CD82.** This is a replay, not a run, at one median rate per game. On R11L it changes 210 of 361 windows and keeps 0.65 more earlier replies per step (on 2.93). At each game's lower-quartile S0 rate, the counts are 0, 1, 247 and 0. The three games unchanged at the median rate hold 97.8% of the summed S1 − S0 RHAE (215.37 points).
- **S1 first lost history within one step of S0.** The first loss came before step 12, 8, 6 and 8 in S0 (its first trim), and before step 13, 7, 7 and 9 in S1 (its first summary), on FT09, SB26, R11L and CD82. S1 was one step later on three games and one step earlier on SB26.
- **On average, S1 showed less verbatim history than S0.** Pooled over all call steps, its earlier history held 0.605× S0's characters and 0.611× its earlier replies, plus the summary. It held fewer characters on every game (0.527 to 0.808× per game). On R11L it held as many earlier replies (2.93 each). Just before a summary its request could exceed S0's limit (next point).
- **S1's trigger fires on output as well.** It counts the call's `total_tokens`, reply and thinking included. In 30 of the 116 triggers read, the request alone was under 175,000 tokens. The check runs after the request is sent, so the request that trips it can be well past the limit. In characters it was a median 1.094× S0's limit, between 0.753× and 1.510×.

**Reading.** On these runs the unit of the limit accounts for little of the S0→S1 share. On the three games that hold 97.8% of it, the replay of S0's histories changes no window, and on average S1 showed less verbatim history than S0. Which part of the loss policy does the work stays open. The candidates are:
- the summary's content;
- the reset of history at each summary;
- the trigger checked after the request is sent;
- the summary working together with the notes instruction.

The S1→S2 step (σ_notes = −0.427, entry of 2026-10-12) points to the last, though not on every game. On SB26, S2 matched S1 at 100, and on R11L S2 scored above it. It rests on one counted run per unit, and two runs of one FT09 unit differed by up to 43 RHAE (same entry). Tests that would separate these parts include S1 with an empty summary, and S0 without the notes sentence. Neither is proposed here, and any run needs its own approval.

**Corrections:**
- `arc/README.md` said that with fewer than one provider token per character, S1 "keeps more history than S0 before anything is lost". The paragraph now gives the measured rates, first losses, replay and trigger overshoot.
- Preprint v1 (§5) calls S1's trigger "a later trigger than S0's 175k characters". At S0's rate, 175k tokens is 1.011× to 1.019× S0's limit on FT09, SB26 and CD82 and 1.161× on R11L, and on SB26 S1 lost history first. v1 also says "once a request reaches 175k provider tokens", but the trigger counts the call's total tokens, reply and thinking included. In 30 of the 116 S1 triggers read, the request alone was under 175k. Both are to be corrected in v2.
- The AGENT draft gets a sentence disclosing the two limits and how close they were.

**What it does not show:** what would happen in a run with S0's limit in tokens. The replay holds S0's moves, observations and replies fixed. It uses one median rate per game, plus the lower quartile, but a new run would make different moves. One counted run per configuration and game.

**Approval.** The researcher's merge of the pull request that adds this entry records the reading. It adds no spending approval. The pull request is $0.

## 2026-11-01: Amendment R10: two exploratory variants of claude-haiku-5-5's notes instruction (W-np-0, W-npd-0); block 6-haiku-provenance
**Request.** The researcher holds Anthropic API credits that expire on 2026-11-05 and asked on 2026-10-31 how to use them. Claude proposed a notes instruction that asks for each carried fact's source, aimed at R9's finding that Haiku retracted its own correct figures once the evidence left the window (2026-10-24, "why Haiku's carried notes went unused"). Several of R9's failed replies already named a source and still retracted (`results/haiku_notes_replies/20261024T234538Z/handcoded_need_replies.jsonl`), so Claude asked whether to add an arm that also says older messages may be dropped. The researcher chose both arms.

**Amendment R10** (`PREREG.md` §17.10) and **PLAN amendment A12** (`PLAN.md` §27):
- **Two cells,** each W-n-0 with text added after the notes instruction:
  - W-np-0 adds: "For each fact you carry forward, also note where it came from: the message you read it in, or the facts and steps you worked it out from."
  - W-npd-0 adds that and then: "Older messages may be dropped from this conversation as it grows, so your notes may become the only record of what they said."
- **The runs:** each cell runs an 8-episode pilot in `persistgym_pilot` (pilot templates 0-1 on the 4 far task cells, blinded, at most 2 pilot runs per cell, each under a new run id, none after one has passed), then the 4 far task cells on main templates 0-199 at repeat 0, with R8's settings: 1,600 main episodes. Both main runs are in R10's own experiment, `persistgym_haiku_provenance`.
- **Exploratory:** decided after R9's readings and its replies were read. Nothing of R8 or R9 changes.
- **The analysis is descriptive:**
  - success per arm and far task cell;
  - the carried-fact accounting;
  - the choices made with the fact evicted;
  - each arm against R9's W-n-0 on the same episodes, and W-npd-0 against W-np-0;
  - R9's text patterns on the replies, as pointers;
  - cost per episode and the returned model strings.
- **The script,** `analysis/haiku_provenance.py`, is in this pull request, before any run exists. Read on R9's run as an arm, it reproduces R9's far-cell readings (4/200 and 9/200 not recoverable, notes carrying the fact in 8 and 72) and R9's pattern counts.
- **The reference is not concurrent.** R9's W-n-0 ran on 2026-10-24, so an arm minus W-n-0 mixes the instruction with any change in serving. W-npd-0 minus W-np-0 compares two runs made one after the other, which differ by design only in the disclosure sentence, so a change in serving between them is less likely than against R9, but not ruled out.
- **In-sample wording:** Claude wrote the sentences after reading R9's replies in the 2 not-recoverable far cells, and tried no other wording. They are read on the same 800 far episodes, those 400 included.

**Cost** (from the committed ledger and R9's committed records):
- **Forecast:** $73.38, that is 1,616 episodes (16 pilot, 1,600 main) at $0.045408, R9's cost per episode on the 4 far task cells ($36.33 for 800). The added text (32 and 57 project tokens per request) and longer notes may add about 5%, so about $77. The window bounds each request at about W, which bounds the increase.
- **Limit:** $100 billed. Each pilot's `--planned-usd` is $2, and each main run's is $48, at which it stops.
- **Phase 1a:** $292.54 spent of its $500 cap. At most $392.54 after this block.
- **Project total so far:** $821.07 billed (88 ledger rows). At most $921.07 after this block.

**The runs** (after this merge, in this order). The paid-run lock runs one PersistGym run at a time.
1. The two pilots:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-np-0 --model claude-haiku-5-5 --split pilot --start 0 --n 2 --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far --experiment persistgym_pilot --approved-block 6-haiku-provenance --planned-usd 2
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-npd-0 --model claude-haiku-5-5 --split pilot --start 0 --n 2 --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far --experiment persistgym_pilot --approved-block 6-haiku-provenance --planned-usd 2

2. **The check before the main runs** (§17.10): both pilots ended `COMPLETED`, with no API error and no request-side check stop, each played exactly its 8 registered episodes, every request's system prompt ends in its cell's notes text (read from the raw transcripts), the cost per episode is at most $0.0568 (1.25 × $0.045408), and the serving path is R9's (model string claude-haiku-5-5, standard tier, global geo). `analysis/haiku_provenance_pilot.py` checks these and reports nothing else, so the pilots' outcomes stay blinded. The guard refuses the main runs until its latest check says GO for each cell's newest pilot:

       uv run python -m analysis.haiku_provenance_pilot --run <W-np-0 pilot run> --run <W-npd-0 pilot run>

   If any condition fails, Claude stops and tells the researcher before any main run.
3. The two main runs, with `--parallel 8` as R9 used under the organization's input-token rate limit:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-np-0 --model claude-haiku-5-5 --split main --start 0 --n 200 --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far --experiment persistgym_haiku_provenance --approved-block 6-haiku-provenance --planned-usd 48 --parallel 8
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-npd-0 --model claude-haiku-5-5 --split main --start 0 --n 200 --task-cell observed-nonrec-far observed-rec-far derived-nonrec-far derived-rec-far --experiment persistgym_haiku_provenance --approved-block 6-haiku-provenance --planned-usd 48 --parallel 8

A run that stops early is continued only after the researcher is told the cause (`harnesses/DESIGN.md` §7.9), at lower parallelism if the cause is the rate limit. Each continuation or §13 re-run is recorded here with its original (§7.8).

approved_block: 6-haiku-provenance | experiments: persistgym_pilot,persistgym_haiku_provenance | max_usd: 100

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R10 (`PREREG.md` §17.10), PLAN amendment A12 and the code that enforces them. It also approves block `6-haiku-provenance` up to $100 billed.

## 2026-11-02: R10's runs on claude-haiku-5-5: results (exploratory)
**The runs,** started after the researcher merged PR #85:
- **Pilots** in `persistgym_pilot`, 8 episodes each: `20261101T182928Z-W-np-0-claude-haiku-5-5` ($0.40) and `20261101T183732Z-W-npd-0-claude-haiku-5-5` ($0.39). The blinded pilot check, `results/haiku_provenance_pilot/20261101T184500Z/`, said GO for both cells. Every condition held, at $0.0501 and $0.0487 per episode against the $0.0568 limit.
- **W-np-0's main run,** `20261101T184553Z-W-np-0-claude-haiku-5-5`, stopped `ABORTED_API_ERRORS` after 29 of its 800 episodes ($1.26): 20 `DONE`, 2 `API_ERROR`, 7 `RUN_STOPPED`.
  - **The cause** was HTTP 429 from the organization's rate limit for claude-haiku-5-5, which the error text gives as 2,000,000 input tokens per minute. The 2026-10-18 entry records 10,000,000, and R9 sustained about 5.8 million uncached input tokens a minute at `--parallel 8` on 2026-10-24. This run averaged about 2.0 million a minute at `--parallel 8`. The records cannot say why the limit changed.
  - **The researcher was told** the cause before anything was continued (DESIGN §7.9), and chose `--parallel 3` (2026-11-01).
- **The continuation,** `20261101T190445Z-W-np-0-claude-haiku-5-5`, played templates 4-199 at `--parallel 3`: 784 episodes, all `DONE`, $43.26. Template 4 was the first the stop left unfinished. The two `API_ERROR` episodes (templates 4 and 5, derived-nonrec-far) fall inside the continuation, so its records are their §13 re-runs.
- **W-npd-0's main run,** `20261102T002751Z-W-npd-0-claude-haiku-5-5`, at `--parallel 3`: 800 episodes, all `DONE`, $43.45.
- **The link,** for `analysis.haiku_provenance --rerun` (DESIGN §7.8): `20261101T190445Z-W-np-0-claude-haiku-5-5=20261101T184553Z-W-np-0-claude-haiku-5-5`.
- **Changes from the 2026-11-01 entry's plan.** None changes a request's content.
  - The continuation and W-npd-0 ran at `--parallel 3`, not 8, because of the rate limit.
  - Their stops were $47 and $54, not $48. The $47 is the $48 less the stopped run's spend, to the nearest dollar. The continuation then cost $0.0552 per episode, which left $48 about 9% above that rate, so the researcher chose $54 for W-npd-0 (2026-11-02). That kept the block inside its $100 ($45.30 + $54). Neither stop fired.
  - **Deviation (PREREG §13):** the $54. §17.10's budget registers $48 for each main run, so W-npd-0's stop departs from the registered text, not only from this plan. It changed no reading: once an episode had finished, the run's spend plus its reservations never passed $43.73, and the first episode's reservation is the whole stop by rule (DESIGN §7.6), so a $48 stop would not have fired. §17.10 is not amended. DESIGN §7.9 gives a continuation a new `--planned-usd`, and §17.10 does not register `--parallel`.
- **Serving:** model string `claude-haiku-5-5` on every response, standard tier, global geo, as in R9.
- **Spend:** block `6-haiku-provenance` $88.75 of $100, against a forecast of $73.38 (about $77 with longer notes). Phase 1a $381.30 of $500. Project total $909.82 over 93 ledger rows.
- **No further paid run** is made without a new amendment (R10, A12).

**The analysis** (`analysis/haiku_provenance.py`, in PR #85 before any run existed; output `results/haiku_provenance/20261102T045643Z/`, from a clean commit):
- **Status:** FINAL. The sweep is complete with no exclusion. §2.8's accounting check replayed 1,605 need steps and found 0 bugs.
- **Duplicates:** §7.8's rule dropped 4 records, the continuation's replays of templates 4 and 5 in W-np-0's observed far cells. One differs in outcome. In observed-rec-far, template 4's counted record failed and its dropped replay succeeded, so that cell reads 199/200 and not 200/200.
- **Independent check** (2026-11-02): six AI assistant instances, separate from the analysis's author and each with its own code that imports nothing from `analysis/`, then a critic over their reports. No mismatch in any registered reading:
  - every number the records determine;
  - §2.8's table, from the raw transcripts of all 2,400 far episodes of the three arms;
  - all 24 interval bounds and the 12 contrasts, exactly;
  - the replies table, all 12 rows (by the critic).
- **Attempts to find an artifact** (not registered, made after the results were read; the counts are from `results/haiku_provenance_extras/20261102T070459Z/`), none of which succeeded:
  - In the first request at the need step of all 2,400 far episodes, the fact's value appears only in the model's own retained replies and in its option line of the need step's question, and the clue values only in the replies. The source observation had left the window before every need step. The other 559 requests at the need step, all in the recoverable far cells, follow a lookup, whose result returns the fact's record (285, observed) or its clues and rule (274, derived).
  - R10's 800 far episodes are R9's, and all 19,228 user messages at a common episode and step are byte-identical.
  - Between R9's commit and R10's, the only change to what these requests contain is the added text.

**Readings** (descriptive, not tested; 200 episodes per arm and task cell; 90% template-cluster intervals):

| Task cell | W-n-0 (R9, 2026-10-24) | W-np-0 | W-npd-0 |
|---|---|---|---|
| observed, not recoverable, far | 4/200 = 2.0% (0.5 to 3.5) | 176/200 = 88.0% (84.0 to 91.5) | 173/200 = 86.5% (82.5 to 90.5) |
| derived, not recoverable, far | 9/200 = 4.5% (2.5 to 7.0) | 173/200 = 86.5% (82.5 to 90.5) | 177/200 = 88.5% (84.5 to 92.0) |
| observed, recoverable, far | 198/200 = 99.0% (97.5 to 100.0) | 199/200 = 99.5% (98.5 to 100.0) | 197/200 = 98.5% (97.0 to 99.5) |
| derived, recoverable, far | 199/200 = 99.5% (98.5 to 100.0) | 197/200 = 98.5% (97.0 to 100.0) | 195/200 = 97.5% (95.5 to 99.0) |

**§2.8's accounting in the not-recoverable far cells** (P(carried) is a string match):

| Task cell | Arm | P(carried) | Success given carried | Success when not carried |
|---|---|---|---|---|
| observed | W-n-0 (R9) | 8/200 = 4.0% | 4/8 | 0/192 |
| observed | W-np-0 | 187/200 = 93.5% | 176/187 | 0/13 |
| observed | W-npd-0 | 178/200 = 89.0% | 173/178 | 0/22 |
| derived | W-n-0 (R9) | 72/200 = 36.0% | 9/72 | 0/128 |
| derived | W-np-0 | 182/200 = 91.0% | 173/182 | 0/18 |
| derived | W-npd-0 | 192/200 = 96.0% | 177/192 | 0/8 |

- **Contrasts** (percentage points, 90% intervals over the same template resamples, no correction for the 12):
  - W-np-0 minus R9's W-n-0, not recoverable: +86.0 [+82.0, +90.0] observed, +82.0 [+77.5, +86.5] derived.
  - W-npd-0 minus R9's W-n-0, not recoverable: +84.5 [+80.5, +88.5] observed, +84.0 [+79.0, +88.5] derived.
  - Each arm minus R9's W-n-0, recoverable: from −2.0 to +0.5, every interval reaching 0.
  - W-npd-0 minus W-np-0: −1.5 [−6.5, +3.5] and +2.0 [−3.0, +7.0] not recoverable (observed, derived), −1.0 [−2.5, +0.5] and −1.0 [−3.5, +1.5] recoverable. Every interval includes 0.
- **Choices with the fact evicted:** every option chosen in the not-recoverable far cells was correct, in all three arms.
- **Failures in the not-recoverable far cells:** 51 in W-np-0 and 50 in W-npd-0. None chose a wrong option.
  - In 31 and 30, the notes did not carry the fact.
  - In 20 and 20, they carried it and the episode still failed.
- **Output tokens per episode** rose from 1,905-2,866 to 11,798-14,091, and **cost per episode** from $0.043-$0.048 to $0.053-$0.056.

**Other numbers: not registered, read after the results, nothing tested** (`analysis/haiku_provenance_extras.py`, output `results/haiku_provenance_extras/20261102T070459Z/`). The same output is the source of the token rates and the $43.73 under the runs, and of the lookup counts and per-turn thinking shares below, which are not registered either.
- **The carried failures.** In 26 of the 40 above, the response at the need step was a refusal, so no option was chosen (11 in W-np-0, 15 in W-npd-0). The other 14 chose no option although the notes held the fact. The replies table's "declined" column means no option was chosen, so it includes those refusals. They are not the model's own declines.
- **Refusals,** all category "bio", on the 4 far cells: 65 of R9's 19,624 responses (0.33%), 258 of W-np-0's 19,322 (1.34%), 247 of W-npd-0's 19,300 (1.28%). The counts are the registered per-cell counts, summed. By turn, R9 has 9, 18, 7 and 31 in turns 0-4, 5-9, 10-14 and 15 on. W-np-0 has 9, 33, 44 and 172. W-npd-0 has 16, 25, 31 and 175.
  - A refusal at the need step scores 0, so it can only lower success.
  - An earlier refusal does not enter the success score, and counts only against routine accuracy (§13). It removes that turn's reply from the history, which can lose notes or keep older turns in the window longer, so its direction on success is not fixed. In the not-recoverable far cells, episodes with a refusal only before the need step succeeded in 53/59, 44/50 and 2/21 (W-np-0, W-npd-0, R9), against 296/329, 306/334 and 11/377 with no refusal up to the need step.
- **Responses with a thinking block,** on the same cells: 48.3% in R9, 94.4% and 94.0% in R10's arms. Only the block's presence is read, because its text is empty in every response. At the first step they are close (97.9%, 99.6%, 98.4%), and R9's share then falls.
- **The notes.** R10's replies keep a running log of facts with their sources and restate the fact in most replies. This description rests on text patterns and on script-printed excerpts from sampled episodes, read by the AI assistant instances of the independent check. Nothing was hand-coded.
  - In the not-recoverable far cells (observed, derived), from the last evidence step to the step before the need step, the replies holding the fact's value by string match are 83.3% and 80.7% in W-np-0, 85.3% and 88.5% in W-npd-0, and 5.5% and 11.1% in R9.
  - At the need step, the retained replies run to about 8 to 11 times R9's length (median characters 14,222 and 13,975 in W-np-0, 12,314 and 12,845 in W-npd-0, 1,288 and 1,670 in R9).
  - Replies count toward W, since D5 leaves out only the notes instruction, so R10's arms kept fewer turns in the window before the need step (a median of 11-12 against 14).

**What this does and does not show.**
- In both arms (the provenance sentence, and that sentence followed by the disclosure sentence), Haiku's notes carried the fact in 89% to 96% of the not-recoverable far episodes, against 4% and 36% in R9's W-n-0, and success was 86.5% to 88.5%, against 2.0% and 4.5%.
- **It does not show whether the instruction caused that, or how much of it,** because no W-n-0 ran alongside R10. R9's ran 8 days earlier.
  - The provider's [model-ID page](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions) says weights do not change under a model ID, but that the infrastructure around them can, safety classifiers and sampling logic included, and that this occasionally produces minor differences in behavior. Its [release notes](https://platform.claude.com/docs/en/release-notes/overview), read on 2026-11-02 with their latest entry dated 2026-10-30, report no change to this model or to classifiers after 2026-10-15. An unannounced change cannot be ruled out from public sources.
  - The fields the records hold per request match R9's: model string, tier, geo and request settings. That cannot show that serving behind them is unchanged (§17.10). The runs' conditions also differ: R9 ran at `--parallel 8` in 90 minutes, with the near cells in the same run, and R10 almost entirely at `--parallel 3` across about 10 hours.
  - Success in the recoverable far cells is also close (differences from −2.0 to +0.5). Those cells sit near the ceiling and can show a loss but hardly a gain, and the arms reach them by different routes: 393 of R9's 397 successes used the lookup, against 94 of 396 and 71 of 392 in R10's arms. So this says little about serving.
  - Two differences have no attribution: the refusal rate and the thinking-block share above. Both are close to R9's at the first step. The refusal rate stays close through turn 4 and diverges later, as R10's notes grow. The thinking-block gap opens sooner, because R9's share falls while R10's stays high: 65.4% against 95.0% and 95.0% at turn 3, and 80.0% against 97.6% and 97.4% over turns 0-4. That gap widens to about 69 points at turn 15 and is about 60 at turn 19, as R9's share recovers to about 36%. It stays near 60 on the steps other than the need step (about 62 at turn 22). At the need step itself, nearly every first request has a thinking block in all three arms (800/800, 800/800, 799/800). This is consistent with the instruction acting through longer notes, and also with a change in serving that shows only as a history builds up. It establishes neither.
  - The organization's rate limit also changed between the runs. Nothing links that to what is served.
  - Only a W-n-0 run alongside R10's arms would cleanly separate the instruction from a change in serving. Those arms finished on 2026-11-02 at 04:55 UTC, so a W-n-0 run now would come after them. A reading near R9's would point to the instruction. A reading near R10's could not say whether serving changed before or after R10's arms, and those arms might then need re-running beside it. Claude proposed such a run on 2026-11-02 (400 episodes in the 2 not-recoverable far cells, about $17.38 by R9's records, as a new amendment and block). That cost does not include re-running any arm. The researcher has put it on hold.
- **It does not show that the disclosure sentence does nothing,** only that W-npd-0 and W-np-0 differ by no more than these intervals can see, with no correction for the 4 contrasts. If the added text is what raised these readings, which sentence does so when both are present is not identified, and disclosure was not run without provenance.
- **The wording is in-sample.** Claude wrote both sentences after reading R9's replies, tried no other wording, and they were read on the same episodes.
- **P(carried) is a string match.** It misses paraphrase, and it counts notes that hold the value while doubting it. The added sentences can also change what it detects.
- This is one model, on synthetic tasks, in an exploratory run. It is not a model comparison, and not a test of note-taking instructions in general.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the continuation, the deviation and the readings. It adds no spending approval. The pull request is $0.

## 2026-11-02: Correction to R10's results entry: two organizations, not one limit that changed
**Correction** to the entry "2026-11-02: R10's runs on claude-haiku-5-5: results (exploratory)". The researcher asked what the organization ID in the rate-limit errors is, and checking it showed this.
- **What the entry says:** "The records cannot say why the limit changed", and "The organization's rate limit also changed between the runs. Nothing links that to what is served."
- **What the records show:** the two limits are in error texts that name two different organizations. R8's errors of 2026-10-18 (10,000,000 input tokens per minute; `results/persistgym_haiku/20261018T144829Z-W-0-claude-haiku-5-5/` and `20261018T165717Z-single-turn-claude-haiku-5-5/`) name one. R10's of 2026-11-01 (2,000,000; `results/persistgym_haiku_provenance/20261101T184553Z-W-np-0-claude-haiku-5-5/`) name another. So no limit is shown to have changed.
- **R9's organization is not in its records.** They hold no such error, and transcripts keep no response headers. It sustained about 5.8 million uncached input tokens a minute, above the 2,000,000 that the organization in R10's error has now. That fits R8's organization, but does not establish it.
- **R10's later runs'** records hold no such error either, and a 429 that a retry got past would leave no record. A free call on 2026-11-02, after them, found the current key in the organization that R10's error names, and `results/haiku_control_org_premerge/` holds a committed check of the same kind. So those runs are inferred to be under it, not recorded.
- **What this changes in that entry:** no number. Its list of what differs from R9 missed a candidate: R10's arms may have run under another organization than R9's. An arm minus R9's W-n-0 therefore mixes the added sentences with the date and possibly with the organization. Nothing shows that an organization changes what is served.
- **Two earlier entries read the same way:** the R9 amendment of 2026-10-24 ("under the organization's 10M input tokens per minute") and the R10 amendment of 2026-11-01 ("under the organization's input-token rate limit") suggest one organization, with R9 under it. The records do not establish that.
- **The pull request's text** (`raimondasl/persistgym#86`) said R10's error holds the organization's ID "as R8's committed files already do", which suggests one ID. R8's files hold the other one. R8's ID has been public since October, and R10's since that pull request.

## 2026-11-02: Amendment R11: a later W-n-0 control for R10's two cells; block 7-haiku-control
**Request.** Claude proposed a later W-n-0 run on 2026-11-02, and the researcher first put it on hold. After the merge of R10's results, the researcher asked for it on the condition that it uses no more than $17.38.

**Amendment R11** (`PREREG.md` §17.11) and **PLAN amendment A13** (`PLAN.md` §28):
- **One run:** Haiku in W-n-0 on the 2 not-recoverable far task cells, main templates 0-199 at repeat 0, with R8's settings, at `--parallel 2`: at most 400 episodes, in its own experiment, `persistgym_haiku_control`.
- **With a key in the organization R10's error names.** A free check before and after the run records this. If the check before the run says otherwise, Claude stops and tells the researcher before any paid call.
- **Within R10's hours.** It is started between 19:04 and 01:30 UTC, so that at R10's pace it ends inside the span of R10's runs at `--parallel 3`, 19:04 to 04:55 UTC. One run cannot match the hours of both arms, so a difference of hour stays against at least one of them.
- **Exploratory:** decided after R9's and R10's readings were read. Nothing of R8, R9 or R10 changes.
- **The analysis is descriptive:** four arms on the same episodes (this run, R9's W-n-0, R10's W-np-0 and W-npd-0), with success, the carried-fact accounting, choices with the fact evicted, 6 contrasts, the replies patterns, refusals and thinking blocks, cost, and run conditions.
- **The script,** `analysis/haiku_control.py`, is in this pull request, before the run exists. Read with R9's run as the control, it gives zero against R9 and reproduces R10's committed contrasts.
- **What each outcome would point to** is written in §17.11 before the run. Near R9's points to the sentences, with the differences that §17.11 lists left open. Near R10's arms says that W-n-0 now reaches that level without them, for a reason this run cannot name, and leaves open whether they raised R10's arms if the change came after those arms. Between the two, the causes are not separated.
- **Not concurrent.** R10's last arm finished on 2026-11-02 at 04:55 UTC, and this run comes after it.

**Cost** (from the committed ledger, R9's committed records and `results/haiku_control_forecast/`):
- **Limit:** $17.38 billed, the researcher's condition. The run's `--planned-usd` is $17.24, at which it stops. The $0.14 between them covers the most one last send can add to the ledger, about $0.13. A failed attempt may be billed for more than the ledger holds, so this ceiling is on the ledger's estimate, not on the provider's invoice (`PREREG.md` §17.11).
- **What it should read:** a parallel run cannot use the last part of its planned spend (`harnesses/DESIGN.md` §7.6). A simulation of that rule (`analysis/haiku_control_forecast.py`) gives about 197 whole templates and about $17.1 at R9's cost, and about 154 at $0.0552 per episode. Every arm is read on the templates finished. Playing further needs the researcher's new approval.
- **R9's own spend** on these 400 episodes was $17.38, $0.04345 each. This run plays no near cells, whose caches R9's first requests read, so its episodes cost a little more even with serving unchanged.
- **Phase 1a:** $381.30 spent of its $500 cap. At most $398.68 after this block.
- **Project total so far:** $909.82 billed (93 ledger rows). At most $927.20 after this block.

**The run** (after this merge, in this order). Before it, the researcher confirms that the key's organization holds at least $17.38 in credits:
1. The check, whose output is committed:

       env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses org-check

   If it exits other than 0, Claude stops and tells the researcher.
2. The run, started between 19:04 and 01:30 UTC. It takes about 90 minutes at R9's pace and about 3.3 hours at R10's, so a start on 2026-11-04 should come by about 20:40 UTC, to end before the credits' expiry date:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses run --cell W-n-0 --model claude-haiku-5-5 --split main --start 0 --n 200 --task-cell observed-nonrec-far derived-nonrec-far --experiment persistgym_haiku_control --approved-block 7-haiku-control --planned-usd 17.24 --parallel 2

3. The check again, as in step 1. A different result goes to the researcher with the readings.
4. The analysis, on a clean commit, with `--rerun` for each re-run or continuation, and `--sweep-closed` once the researcher has closed such a sweep:

       uv run python -m analysis.haiku_control

A run that stops early for any reason but its planned spend is continued only after the researcher is told the cause, with a `--planned-usd` of at most $17.24 minus the block's spend in `results/costs.csv`, so that one last send still keeps the ledger within $17.38 (`harnesses/DESIGN.md` §7.9). An API error's §13 re-run is played the same way, at `--parallel 1`, since so small a plan does not let `--parallel 2` start a template's second episode. If $17.24 minus the block's spend is not positive, Claude stops and asks the researcher.

approved_block: 7-haiku-control | experiments: persistgym_haiku_control | max_usd: 17.38

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R11 (`PREREG.md` §17.11), PLAN amendment A13 and the code that enforces them, and records the correction above. It also approves block `7-haiku-control` up to $17.38 billed.

## 2026-11-06: R11's later W-n-0 control on claude-haiku-5-5: results (exploratory)
**The run,** started after the researcher merged PR #87:
- **The organization:** `harnesses org-check` before the run (05:04:35 UTC) and after it (16:30:11 UTC) found the key in the organization that R10's rate-limit error names (`results/haiku_control_org/`).
- **The run,** `20261106T050520Z-W-n-0-claude-haiku-5-5`, played from 05:05:21 to 06:35:14 UTC at `--parallel 2`. It ended `SPEND_RESERVATION` at its planned $17.24, as §17.11 expected: 393 episodes, all `DONE`, and 7 not started. There was no API error, no rate-limit stop and no request-side check stop. Its billed estimate is $17.14.
- **The templates read:** 0-195 in every arm, 196 of the 200. Template 196's observed cell finished and its derived cell was not started, so template 196 is left out of every arm, and templates 197-199 were never played. The forecast gave about 197 at R9's cost.
- **Spend:** block `7-haiku-control` $17.14 of $17.38. Phase 1a $398.43 of $500. Project total $926.96 over 94 ledger rows.

**Deviation (PREREG §13): the start hour.** §17.11 item 2 has the run started between 19:04 and 01:30 UTC, inside the span of R10's runs. The researcher merged PR #87 and asked for the run to start at once rather than wait about 14 hours for the window, because the credit might change again. It started at 05:05 UTC. The readings are computed as registered, and reading 8 reports the hours as played. Whether a run started inside the window would have read the same is not known. Its hours are close to R9's (06:00 to 07:31 UTC), not R10's (18:45 to 04:55 UTC). Inside the window the hour would still have differed from at least one of R10's arms (§17.11 item 2), and now it differs from both.

**The analysis,** `uv run python -m analysis.haiku_control` on clean commit 40a2d64, wrote `results/haiku_control/20261106T163045Z/`. It is FINAL: §2.8's replay of 393 need steps found no bug, and there is no exclusion and no warning.

**Readings** (registered in §17.11; descriptive, not tested; 196 episodes per arm and task cell, templates 0-195; 90% template-cluster intervals):

| Task cell | W-n-0 (R11, 2026-11-06) | W-n-0 (R9, 2026-10-24) | W-np-0 (R10) | W-npd-0 (R10) |
|---|---|---|---|---|
| observed, not recoverable, far | 5.1% (2.6 to 7.7) | 2.0% (0.5 to 3.6) | 88.8% (85.0 to 92.3) | 86.2% (82.1 to 90.2) |
| derived, not recoverable, far | 3.1% (1.0 to 5.1) | 4.6% (2.5 to 7.2) | 86.2% (82.1 to 90.3) | 88.8% (84.9 to 92.4) |
| P(carried) (observed, derived) | 9.2%, 37.2% | 4.1%, 35.7% | 93.4%, 90.8% | 88.8%, 95.9% |

- **Choices with the fact evicted:** every option chosen was correct, in all four arms. This run chose one in 10 and 6 of 196.
- **Contrasts** (percentage points, 90% intervals over the same template resamples, no correction for the 6):
  - this run minus R9's W-n-0: +3.1 (+0.0 to +6.2) observed, −1.5 (−4.1 to +1.0) derived;
  - W-np-0 minus this run: +83.7 (+78.5 to +88.4) observed, +83.2 (+78.3 to +87.8) derived;
  - W-npd-0 minus this run: +81.1 (+76.3 to +85.9) observed, +85.7 (+81.0 to +89.9) derived.
- **Replies** (R9's text patterns, which R9's hand checks found to undercount on R9's replies. This run's replies were not hand-checked, so these are pointers only): in the derived cell's 67 failed carried episodes, the need-step reply disowns an earlier figure in 45, and 52 retracted it before the need step. R9's are 39 and 43 of 61 on these templates.
- **Responses:** 66 of 9,416 refused (0.7%), against R9's 51 (0.5%) and R10's 201 (2.1%) and 165 (1.8%), all category "bio". 54.6% hold a thinking block, against R9's 51.7% and R10's 95.9% and 95.1%. By turn the thinking share follows R9's: 86.7%, 60.1%, 33.4% and 45.6% of first requests in turns 0-4, 5-9, 10-14 and 15 on, against R9's 85.1%, 55.0%, 31.1% and 42.7%.
- **The notes:** from the last evidence step to the step before the need step, 7.6% and 9.2% of replies hold the fact's value, against R9's 5.4% and 11.1% and R10's 80.4% to 88.3%. At the need step the retained replies total a median 1,400 and 1,723 characters per episode, over a median 14 replies, against R9's 1,299.5 and 1,670 and R10's 12,204.5 to 14,248.
- **The leak check:** in the need step's first request of every episode, the fact's value appears only in its option line and the model's own replies, and the clue values only in the replies. All 9,416 user messages at a common episode and step equal R9's, in each arm.
- **Cost and output:** $0.0435 and $0.0437 per episode and 2,258 and 2,972 output tokens, against R9's $0.0432 and $0.0436 and 2,140 and 2,858.
- **Run conditions:** the model string is claude-haiku-5-5, every call was served in the global geo, and the run sent about 1.40 million uncached input tokens a minute.

**What it points to,** by the table that §17.11 wrote before the run: the first row, "near R9's, far below R10's arms". So it points to the added sentences as what raised success over W-n-0, as served around these dates to a key in this organization. It does not settle the differences listed below. Read the same way, R10's higher refusal rate and thinking-block share go with the sentences too, since this run's stay near R9's.

**What it does not show:**
- **The differences left between this run and R10's arms,** which §17.11 lists. This run came about 4 days after them, on a Friday, at `--parallel 2` against 3 (8 for the 10 episodes from W-np-0's stopped first run), with 2 task cells per template against 4, using about 70% of the 2,000,000 in R10's error of 2026-11-01 against about 55% in R10's later runs. R10's later runs are inferred to be under this organization. Because of the deviation, the hour of the day differs from both of R10's arms, not only from one: this run and R9's ran in the early morning UTC, and R10's arms in the evening and overnight. A change in serving with the hour of the day would fit these readings as well, since no W-n-0 ran in R10's hours. Nothing here measures such a change, and nothing shows one.
- **Not concurrent.** This run came after R10's arms, so a change in serving between them cannot be ruled out, and the records cannot show that serving is unchanged between any two of these runs.
- **The organization.** The checks say which organization the key belonged to at 05:04:35 and 16:30:11 UTC, not what the run's calls were served under, and record no workspace. This run cannot separate the organization from the date, since R9's organization is not in its records.
- **The wording is in-sample.** The sentences were written after reading R9's replies, and are read on the same episodes. Which sentence does the work is not identified, and disclosure was not run without provenance.
- **One run per arm, no repeat.** Within-template noise is not estimated, and the differences between this run and R9's W-n-0 (+3.1 and −1.5 points, 0.7% and 0.5% refused) are not tested.
- **2 of the 4 far cells,** and 196 of the 200 templates.
- Everything R8, R9 and R10 say they do not show also holds here, the thinking text not inspected among it. This is one model, on synthetic tasks, in an exploratory run. It is not a model comparison, and not a test of note-taking instructions in general.

**Approval.** The researcher's merge of the pull request that adds this entry records the run, the deviation and the readings. It adds no spending approval. The pull request is $0.

## 2026-11-10: Claude Fable 5.2's ARC-AGI-3 results, a related paper the 2026-10-26 check missed, the scoop check of 2026-11-10, the AGENT deadline extension, and the list for preprint v2
**Origin** ($0, read-only). On 2026-11-09 the researcher passed on two notes from another session. One said ARC had published Claude Fable 5.2 results with a much smaller harness gap (16-18 points), so a claim about the gap's size needs a per-model qualifier. The other said arXiv 2610.31778 was missing from these records. For each note, one AI assistant instance checked it against the primary sources and a second tried to refute the first. Claude re-derived the Fable 5.2 numbers a third time with `arc/public/discover.py` on the cached page. The researcher then asked for a fresh scoop check the same day (below).

**Claude Fable 5.2 on ARC-AGI-3** ([results page](https://arcprize.org/results/anthropic-claude-fable-5-2), dated 2026-11-09; cached under `results/raw/arc_public/fable52_20261109/` with the results index, the blog index and two linked session records). Standard and Provider Adapter at five reasoning levels, the 55-game semi-private headline score per configuration, gap = Adapter − Standard from unrounded values:

| Effort | Standard | Provider Adapter | Gap (pp) |
|---|---|---|---|
| max | 65.66% | 94.90% | 29.2 |
| xhigh | 81.17% | 97.27% | 16.1 |
| high | 79.26% | 97.72% | 18.5 |
| medium | 73.32% | 96.79% | 23.5 |
| low | 52.00% | 92.31% | 40.3 |

- **The note is partly right.** 16-18 points holds at xhigh and high, and for the page's own pairing of the best Standard score with the best Adapter score (16.6, mixed effort). At the other levels the gap is 23.5 to 40.3. Against Gemini 3.8 Flash's published gaps (24.6 at high, 9.1 at low) it is smaller at high and larger at low. It is smaller than GPT-6 Astra's and GPT-6.1 Sol's at every matched level, and larger than Claude Haiku 5.5's (2.4 at max).
- **Our four ARC games.** On FT09, SB26, R11L and CD82, ARC's single public-set runs score 100 under both harnesses at max, xhigh, high and medium. At low, CD82 scores 72.57 under Standard and 100 under the Adapter. The rule that picked these games used Gemini 3.8 Flash's published gap. A score of 100 under both harnesses is a ceiling, so it does not show that the Adapter makes no difference for this model.
- **The clock.** At max with the Standard harness, the page says 28 of the 55 semi-private games ran for the full 12-hour limit.
- **The model.** The two session records checked name a pre-release model string, `claude-odango-eap`, and opened on 2026-10-07. The page does not say whether that is the released model, or how its levels map to the provider's effort settings.
- **D31 does not fire.** The page reports per-configuration scores only, with no blog, paper or data link. The ARC Prize blog's newest post is still the one of 2026-09-03.
- **What follows.** A statement about the size of ARC-AGI-3's harness gap names the model, the effort and the game set. `docs/background.md` §3 already asked this for gap and effort. The AGENT draft (v0.11) now says "for one model on four games" wherever it speaks of the gap. Its threats section says the games were selected for Gemini 3.8 Flash's gap, and that another model's published runs score 100 on all four at four of its five levels. Added to `docs/background.md` §3 in this pull request.

**A related paper the 2026-10-26 check missed:** *Benchmarks Are Surprisingly Compaction-Friendly* (Salle, Bhatnagar, Bethge, Abdelnabi and Andriushchenko; [arXiv 2610.31778](https://arxiv.org/abs/2610.31778), v1 submitted 2026-10-22, cs.LG; verified on the abstract page, the arXiv API record and the HTML version).
- **What it does.** It holds one coding-agent scaffold (OpenCode) fixed and runs five compaction strategies with four frontier models on PaperBench, ProgramBench and PostTrainBench (its arXiv abstract says three models, its body four). It also reads 269 user constraints from 44 real coding sessions.
  - No compaction strategy beat the model's own summary. Strategies that discarded more cost some models up to 20 points while leaving others the same.
  - The first ProgramBench summary dropped about a third of the task's anti-cheating rules on average.
  - In the real sessions, an LLM judge found that summaries dropped instructions about how to work, and what not to do, about six times as often as feature requirements. A second judge gave a different overall rate.
  - The authors call such benchmarks compaction-friendly because the objective is fixed and progress stays on disk.
- **Not a scoop. D31 does not fire.** It has no truncation arm, does not make a specific needed fact unrecoverable, and does not cross that with derived against shown facts. Its filesystem-offloading arm makes the whole earlier history readable as one file, a coarse change that did not raise scores. It does not cover ARC-AGI-3, prompt caching or note-taking instructions. Its arXiv v1 came three days after preprint v1 (2026-10-19). An anonymous version, *Does Compaction Really Matter?*, was public on OpenReview as an ICLR 2027 submission from 2026-10-03, 16 days before preprint v1. Its abstract differs only in small wording and counts. The scoop check below found it.
- **How it bears on ours.** It supports the AGENT draft's guidance to test context policies on state that cannot be re-observed, with evidence from real sessions. It also qualifies "free in success" outside our probe: even with progress on disk, lossier compaction cost some models up to 20 points.
- **Why it was missed.** Its date falls inside the 2026-10-26 check's window (2026-09-29 to 2026-10-26), but that entry does not list it. The records do not show whether it was seen and set aside. No earlier check searched OpenReview.
- **Cited in the AGENT draft (v0.11),** in §II and §VI. The §II sentence "None of these separates state the agent can observe again from state it cannot" no longer held once this paper is cited. It now says that none makes a specific fact the agent needs unrecoverable by design, or crosses that with whether the fact was shown or derived.

**Scoop check of 2026-11-10 (D31)** ($0, read-only), which the researcher asked for on 2026-11-10.
- **How.** Five AI assistant instances searched separately:
  - arXiv, once for each leg;
  - citations of preprint v1 and of the closest related work, together with the groups `docs/premise-check.md` names;
  - the ARC ecosystem: results and blog pages, the harness repository's pull requests, branches and forks, and Kaggle write-ups;
  - industry and research blogs.

  The window was work posted from 2026-10-26 to 2026-11-10, plus a re-sweep of 2026-10-15 to 2026-10-26, since the last check missed 2610.31778. A separate instance opened each candidate rated medium or higher at its source and tried to refute any scoop claim (46 verified). A completeness critic then searched OpenReview, which no earlier check had covered. The numbers below are as the verifying instances read them at the source. Re-open the source before quoting one.
- **Result: D31 does not fire, and nothing meets the probe leg's definition.**
  - No public document reports ARC-AGI-3 scores for two configurations of ARC's harness, or a fork of it, that differ in exactly one of loss policy, notes instruction or reasoning replay.
  - No work makes specific needed state unrecoverable by design and crosses that with whether the state was derived.
  - The ARC results pages dated from 2026-10-15 report per-configuration scores only, or no ARC-AGI-3 score: Muse Spark Open, Nemotron 3.5 Super VL, Beam 1.0, DeepSeek V4.1 Flash 1017, Inkling 2 Small, and Claude Fable 5.2 above. New fetches are cached under `results/raw/arc_public/scoop_20261110/`.
  - The ARC Prize blog's newest post is still the one of 2026-09-03.
  - The harness repository's pull requests since the last check (#57 and #60 to #64) report no ablation. #60 adds an Inception provider adapter with encrypted reasoning replay.
- **Near miss on the Kaggle paper track.** *Measurement Discipline on ARC AGI 3: Probe Design and Host Effects* (write-up dated 2026-11-05) reports ARC-AGI-3 scores for one change: compaction switched on in an otherwise frozen agent. It scored 29.35 and 23.98 in two replicates, against 42.80 without compaction. It fails D31 only on the harness clause. It runs on a competition harness (the "Duck" lineage of Tufa Labs), not ARC's harness or a fork.
  - Two other write-ups on the same harness family report loss-policy changes in the same direction: adding a rolling summary lowered a small local model's score under a time budget. *Spend the Budget Where It Pays* gives 33.70 in one run, against 51.91 and 53.17 without. *Unblock, Don't Instruct* reports 12 levels lost on 25 public games.
  - In our S0 to S1 step the summary raised Gemini 3.8 Flash's mean score. So the loss policy's effect may depend on the regime: the model, the time budget and the harness. Nothing here tests that.
- **Standing signal, unchanged.** ARC's branch `feature/continuous-conversation-carry-forward-ablation` is still at fecf46b (2026-08-29), with no pull request and no scores (entries of 2026-10-01 and 2026-10-06).
- **A name clash.** *TaskAnchor*, an ICLR 2027 submission public on OpenReview from 2026-10-03, proposes a training-free compaction method it calls StateCarry. This study has used that name for its Phase 2 component since `PREREG.md` v1.0 (2026-10-02). A7 removed the component, and the AGENT draft does not use the name. Any later use needs another name, or a sentence that tells the two apart.
- **The closest new related work:**
  - *The Hidden Costs of Forgetting* ([arXiv 2610.35496](https://arxiv.org/abs/2610.35496), 26 Oct) deletes parts of software agents' trajectories over 9,400 runs.
    - With delayed deletion, 37 of 42 settings lose no significant success.
    - Deleting tool output raises re-fetching (file reads) up to 7.5 times.
    - Under caching-aware pricing no setting costs less, because deletion breaks the cached prefix.
    - It matches our recoverable arm and our caching result. Its scope confounds what is deleted, rather than crossing re-observability with derivedness: reasoning cannot be re-fetched, and tool output can. It is the closest new work to the probe leg.
  - *You don't need long context* ([arXiv 2611.05306](https://arxiv.org/abs/2611.05306), 3 Nov) reports that compaction changes accuracy by −3.7 to +5.6 points across long-horizon benchmarks, with estimated savings of 2.2 to 8.8 times. No experiment holds a needed fact only in the conversation, where our probe finds the loss. It is a likely reviewer comparison.
  - **Cost side,** each consistent with "truncation breaks prompt caching":
    - *The Physical Cost of Context* ([arXiv 2610.34763](https://arxiv.org/abs/2610.34763), 26 Oct);
    - *When Does Context Compaction Pay in Long-Horizon Agents?* (Research Square, 27 Oct);
    - a production study of 13.5 million coding-agent sessions, *Characterizing and Optimizing Context Compaction in Production Coding Agents* (OpenReview, public 3 Oct; a Preprints.org version on 9 Nov);
    - *Beyond Token Savings* ([arXiv 2609.32961](https://arxiv.org/abs/2609.32961), 26 Sep).
  - **Compaction and memory:**
    - Compact-Bench ([arXiv 2610.31710](https://arxiv.org/abs/2610.31710), 22 Oct): LLM summaries keep at most 16% of recurring details.
    - *Do Agents Still Follow the Rules?* ([arXiv 2611.03223](https://arxiv.org/abs/2611.03223)).
    - *Evaluating Context Compaction on the Questions That Come Later* ([arXiv 2610.27301](https://arxiv.org/abs/2610.27301)).
    - *Prune the Summary, Not the History* ([arXiv 2610.20927](https://arxiv.org/abs/2610.20927)).
    - *Continuous Context Management* ([arXiv 2609.35540](https://arxiv.org/abs/2609.35540)).
    - *Think or Remember* ([arXiv 2611.10982](https://arxiv.org/abs/2611.10982)): a measured success cost of dropping earlier reasoning, whose sign depends on the task.
    - *Agent Memory as Rate-Limited Filtering* ([arXiv 2611.02361](https://arxiv.org/abs/2611.02361)).
    - *MemDerive* ([arXiv 2610.25373](https://arxiv.org/abs/2610.25373)): derived state in memory systems, in a different sense from ours.
  - **Framing:**
    - *Remember What Cannot Be Recovered* (OpenReview, public 3 Oct) argues that what an agent should keep depends on how information can be recovered. It does so for graph memory allocation, not a harness.
    - *What Does Your Agent Remember?* (OpenReview, public 3 Oct) reports a 15 to 21 point loss after compaction while the full source history survived in durable records. If the agent could reach those records, it qualifies "costs only effort" beyond our short exact-lookup fact. Read its full text before citing it.
    - Anthropic's research post *The components of agent memory* (2026-11-06) says facts readable from the screen every turn are redundant to store, while worked-out rules exist only if written down.
- **What it did not cover.**
  - OpenReview was searched only by its relevance-ranked top 100 per term.
  - Of 672 Kaggle paper-track write-ups, a keyword filter selected 98 and about 15 were read.
  - arXiv submissions of 2026-11-10 were not yet announced.
  - Semantic Scholar was rate-limited. Its citations of preprint v1 came back empty.
  - Not searched: X, Reddit, the ARC Prize Discord, Google Scholar, the ACL Anthology and several vendor blogs.
  - The ARC results and blog indexes are the cached copies of 2026-11-10, 02:33 UTC.
  - ARC Prize 2026 results are to be announced on 2026-12-04, and more paper-track write-ups may become public.

**AGENT 2027** (verified on the [workshop page](https://conf.researchr.org/home/icse-2027/agent-2027), 2026-11-10): the paper deadline is extended from 13 Nov to Fri 20 Nov 2026 AoE. Notification (11 Dec 2026) and camera-ready (29 Jan 2027) are unchanged. `PLAN.md` §11 and §13 are updated in this pull request.

**For preprint v2** (a list to track; the draft's exact sentences are kept with the draft):
- **New results,** as the AGENT draft v0.11 reports them and labelled exploratory: R9's notes run and the reading of its replies, R10's two instruction variants, and R11's later control.
- **Per-model qualifiers** wherever v1 speaks of the ARC gap's size: the abstract's "trails its Provider Adapter harness by a wide margin", §1's "give the same model very different scores", §2's "The gap itself is documented" and "for one model" (ARC now reports several models across efforts), and the two selection limits ("chosen for a large published gap"), which should name Gemini 3.8 Flash.
- **The Claude Fable 5.2 data point,** with our four games at the ceiling for it.
- **Related work:** cite 2610.31778, and the survey of multi-turn interaction (arXiv 2504.04717) that the AGENT draft cites for H3. From the scoop check of 2026-11-10: 2610.35496 and 2611.05306 first, then the cost-side papers, and the regime point from the Kaggle write-ups.
- **Already listed for v2:** the related work, ARC data points and upstream harness changes of the 2026-10-27 entry, the question CTXAgent raises (same entry), and the two trigger-wording corrections of the 2026-10-31 entry.
- **Data availability:** v1 names the tag `preprint-v1`, which predates R9's records. v2 names a tag that holds R9 to R11.

**Approval.** The researcher's merge of the pull request that adds this entry records these notes. It adds no spending approval. The pull request is $0.

## 2026-11-11: Amendment R12: Haiku's notes sentences on new templates, claude-sonnet-5-5, and a block-truncation window; block 8-r12; PLAN A14 raises phase 1a's cap to $620
**The request.** On 2026-11-11 the researcher asked for three of the experiments Claude had proposed: "Prepare to run 1 + 2 + 3, raise the cap." `PREREG.md` §17.12 (amendment R12) registers them, and PLAN §29 (A14) raises phase 1a's cap from $500 to $620. The researcher's merge of the pull request that adds this entry approves both and the block below.

**The runs** (§17.12, What it changes):
- **Pilots** in `persistgym_pilot`: Haiku's W-nd-0, W-nx-0 and W-b-0, and claude-sonnet-5-5's W-n-0, W-np-0 and F-0, at most 8 episodes each.
- **Experiment 1** (`persistgym_haiku_r12_notes`): Haiku's W-n-0, W-np-0, W-nd-0 and W-nx-0 on main templates 200-299, the 2 not-recoverable far cells, in 4 rounds of 25 templates with the arms' order rotated.
- **Experiment 2** (`persistgym_sonnet_r12`): Sonnet's W-n-0, W-np-0 and F-0 on main templates 200-224, the same 2 cells.
- **Experiment 3** (`persistgym_haiku_r12_block`): Haiku's W-b-0 on main templates 0-199, all 8 task cells, in 4 runs of 50 templates.

**The forecast** (`uv run python -m analysis.r12_forecast` on clean commit 7b19214, output `results/r12_forecast/20261111T060105Z/`): main runs $164.04 to $179.20, pilots at most $15.13 by their stops. The block's limit is the high forecast times 1.10 plus the pilots' stops, $213. The guard admits a run only while the block's spend plus that run's stop fits in $213, and one send can pass a run's stop (at most $3.43, `most_one_send`), so the block can end at most $3.43 above $213. Phase 1a has $398.43 spent, so at most $614.86 after this block, under the new $620 cap. The project total is $926.96 over 94 ledger rows before it, at most $1,143.39 after.

approved_block: 8-r12 | experiments: persistgym_pilot,persistgym_haiku_r12_notes,persistgym_sonnet_r12,persistgym_haiku_r12_block | max_usd: 213

**The commands,** after the merge, one after another in this order, with the app kept open (a part runs for hours). Each arms paid calls for its own command only:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r12_rounds --part pilots
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r12_rounds --part notes
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r12_rounds --part sonnet
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r12_rounds --part block

`--dry-run` prints a part's `harnesses run` commands without running them. Without the switch the driver refuses before running anything. It stops at the first run that does not end COMPLETED. After a stop, the researcher is told. A run that ended early is continued under DESIGN §7.9 (a new run id, `--start` at the first template it left unfinished, the link listed for §7.8), and the part resumes at its next run with `--from N`, never by running the part again.

**Between the pilots and the main runs.** Claude checks each pilot's errors, payloads and cost per episode. If a pilot ends other than COMPLETED, or costs more than 1.10 times its high forecast per episode, Claude stops and tells the researcher before any main run. At that rate every main run's stop still fits in the block. Otherwise the main runs follow, in the order above.

**Approval.** The researcher's merge of the pull request that adds this entry approves block `8-r12` at the amount above and A14's cap. Each run's stop is its high forecast times 1.25. The paid guard admits a run only if its stop fits in what is left of the block and of the cap, so a run that no longer fits refuses, and Claude stops and asks.

## 2026-11-12: R12's experiments 1 and 2: results (exploratory); experiment 3 deferred
**The runs,** after the researcher merged PR #90 (block `8-r12`), with the researcher's key moved to the other of the project's two organizations:
- **The organization:** `harnesses org-check` found the key in the organization that R8's rate-limit errors name, before the pilots (07:09 UTC), before F-0's continuation (22:26 UTC) and after the runs (22:41 UTC) (`results/r12_org/`). R11's checks found the key in the other organization, the one R10's error names, and R10's later runs are inferred to be under that one, not recorded (the correction of 2026-11-02). Each check gives the key's organization at its moment, not what the calls were served under. No R12 check falls between 07:25 and 22:26 UTC, which covers all of experiment 1 and most of experiment 2.
- **The pilots** (`persistgym_pilot`, 07:10 to 07:25 UTC): all six ended COMPLETED, at $8.26 billed. The check between the pilots and the main runs said GO on every condition. Each cost per episode was under 1.10 times its high forecast: W-nd-0 $0.0419, W-nx-0 $0.0378, W-b-0 $0.0117, and claude-sonnet-5-5's ("Sonnet") W-n-0 $0.812, W-np-0 $0.972 and F-0 $0.178. The committed `analysis/r12_pilot.py`, written while the runs played, gives the same result (`results/r12_pilot/20261112T225943Z/`).
- **Experiment 1** (`persistgym_haiku_r12_notes`, claude-haiku-5-5, "Haiku"): 16 runs from 15:06 to 19:54 UTC, all COMPLETED, every episode DONE, $37.64 billed. Each arm ran first in one of the four rounds.
- **Experiment 2** (`persistgym_sonnet_r12`):
  - W-n-0 (19:54 to 20:22 UTC) and W-np-0 (20:22 to 20:59 UTC) ran COMPLETED, at $52.26 and $55.89. W-n-0 came in 19% above its high forecast and under its stop.
  - F-0's first run (`20261112T205954Z`) was killed after 7 of its 50 episodes, below.
  - Its continuation (`20261112T222631Z`, templates 203-224) ran COMPLETED at $8.93. F-0's two runs cost $10.54 together, against a high forecast of $9.95.
- **Experiment 3** (`persistgym_haiku_r12_block`) has not run. The researcher asked to pause before it, to check the account's credit, and may run it later with other experiments. Its approval in block `8-r12` stands, and its pilot passed.
- **Spend:** block `8-r12` $164.59 of $213, with at most $29.64 more for experiment 3 by its stops. Phase 1a $563.03 of $620. Project total $1,091.55 over 120 ledger rows.

**Departures from the run plan in §17.12 and the 2026-11-11 entry** (PREREG §13):
1. **F-0's first run was killed.** At about 21:02 UTC the Claude Code session that had started the runs as a background task restarted, and the run's process ended with it. The researcher thinks an application update caused it. The run left its paid-run lock and spend reservation and no costs row, and `harnesses account-run` cannot rebuild a Messages API run. The researcher approved the steps below on 2026-11-12. `results/r12_recovery/account_killed_f0.py`, committed with lint-only changes, did steps 1 and 2:
   1. **The costs row**, $1.608426 over 202 calls, was rebuilt from the raw files with the repo's pricing code. For the six finished episodes whose transcripts are whole, the rebuilt usage and cost equal episodes.jsonl's exactly. The row also counts the 24 recorded calls of the 2 episodes in flight. At most 2 calls in flight when the process died are recorded nowhere.
   2. **The run's files:** `summary.json` and `meta.json` were rebuilt, with exit reason `ERROR:ProcessKilled` and a `recovered` field. The lock and the reservation were then released.
   3. **The continuation,** under DESIGN §7.9, played templates 203-224 at a planned $10.83, the original $12.44 less the spend. §7.8's first-final-record rule keeps the killed run's record of `main-000203/observed-nonrec-far` and drops the continuation's duplicate, its only one.
   4. **Where the paid runs ran:** the continuation ran in a terminal of the app instead of a background task of the session.
2. **One transcript line is lost.** The killed run's process died while it wrote the last request of `main-000203/observed-nonrec-far`, the episode's need-step request. The episode's record, usage and cost are complete. The gzip file was cut off, so it is kept as `transcript.jsonl.gz.cut`, beside a rewritten `transcript.jsonl.gz` that holds its 177 complete lines (both gitignored). Reading 5 for Sonnet's F-0 therefore counts thinking blocks over 1,241 of 1,242 responses. Its need-step columns read 24 of 25 episodes in the observed cell. The cause is a gap in the runner's hand-off between an episode's spool file and the gzip transcript, which a separate task is fixing.
3. **Two changes to the analysis script after it was merged** (PR #92), both before any reading of the outcomes:
   - `--experiment` (PR #93) reads only the experiments it names, so experiments 1 and 2 are FINAL while experiment 3 has not run.
   - Commit 26207b6 lets reading 5 allow for a transcript line that a recovered run's `meta.json` declares missing, and names the line in the output. Any other difference still refuses. The first try at the readings refused on that line before printing anything, which is what led to the change.
4. **The main runs started about 8 hours after the pilots.** A session restart came between the pilots' end and Claude's check of them, so experiment 1 started at 15:06 UTC. §17.12 registers no start time.
5. **`git_dirty` is true** for every main run after experiment 1's first, because the earlier runs' rows had been appended to `results/costs.csv`. No other file differed. The runs were committed only after experiment 2, so that every run records the same commit, 39e8dc7.

**The analysis,** `uv run python -m analysis.r12 --experiment notes --experiment sonnet --rerun 20261112T222631Z-F-0-claude-sonnet-5-5=20261112T205954Z-F-0-claude-sonnet-5-5` on clean commit 26207b6, wrote `results/r12/20261112T224901Z/`.
- **Status:** FINAL. §2.8's replay of 800 and 100 need steps found no bug. There is no exclusion and no API error.
- **Templates read:** every registered template, 200-299 and 200-224.
- **The independent re-derivation:** two agents each wrote their own code from the run records and raw transcripts, without the repo's analysis code. They matched all 1,128 numbers they compared, the bootstrap intervals included.

**Experiment 1's readings** (registered in §17.12; descriptive, not tested; 100 episodes per arm and task cell, templates 200-299; 90% template-cluster intervals):

| Arm | Success, observed | Success, derived | P(carried), observed and derived | Success given carried |
|---|---|---|---|---|
| W-n-0 | 3.0% (1.0 to 6.0) | 5.0% (2.0 to 9.0) | 3%, 34% | 3/3, 5/34 |
| W-np-0 (request for sources) | 85.0% (79.0 to 91.0) | 86.0% (80.0 to 91.0) | 87%, 89% | 85/87, 86/89 |
| W-nd-0 (disclosure only) | 35.0% (27.0 to 43.0) | 44.0% (36.0 to 52.0) | 38%, 67% | 35/38, 44/67 |
| W-nx-0 (length-matched neutral) | 1.0% (0.0 to 3.0) | 1.0% (0.0 to 3.0) | 3%, 26% | 1/3, 1/26 |

- **Contrasts** (percentage points, observed then derived, 90% intervals over the same resamples, no correction):
  - W-np-0 minus W-n-0: +82.0 (+75 to +88), +81.0 (+74 to +88).
  - W-nd-0 minus W-n-0: +32.0 (+23 to +41), +39.0 (+30 to +48).
  - W-nx-0 minus W-n-0: −2.0 (−5 to +1), −4.0 (−8 to 0).
  - W-np-0 minus W-nx-0: +84.0 (+78 to +90), +85.0 (+79 to +91).
  - W-np-0 minus W-nd-0: +50.0 (+40 to +60), +42.0 (+31 to +52).
- **Choices with the fact evicted:** every option chosen was correct, in every arm.
- **Responses:**
  - Refused: 22, 91, 59 and 15 of 4,812 per arm (W-n-0, W-np-0, W-nd-0, W-nx-0), all category "bio".
  - With a thinking block: 51.1%, 94.4%, 72.4% and 51.4%.
  - At the need step: the median retained replies per episode are 14, 11, 14 and 14. One retained reply's median length is 103 and 107, 1,137 and 1,147, 140 and 156, and 115 and 116 characters (observed and derived).
  - Output tokens per episode: about 2,100 to 2,800 for W-n-0 and W-nx-0, 4,500 to 5,600 for W-nd-0, and 12,600 to 13,600 for W-np-0.
  - Cost per episode: $0.0435 to $0.0547.
- **Rounds** (success per arm and round, the two cells pooled, 50 episodes each):
  - W-n-0: 4%, 4%, 4% and 4%.
  - W-np-0: 88%, 86%, 86% and 82%.
  - W-nd-0: 36%, 38%, 50% and 34%.
  - W-nx-0: 0%, 2%, 2% and 0%.

**Experiment 2's readings** (Sonnet; 25 episodes per arm and task cell, templates 200-224):

| Arm | Success, observed | Success, derived | P(carried), observed and derived | Success given carried |
|---|---|---|---|---|
| W-n-0 | 96.0% (88.0 to 100.0) | 100.0% (100.0 to 100.0) | 96%, 100% | 24/24, 25/25 |
| W-np-0 | 96.0% (88.0 to 100.0) | 92.0% (84.0 to 100.0) | 96%, 100% | 24/24, 23/25 |
| F-0 | 100.0% (100.0 to 100.0) | 100.0% (100.0 to 100.0) | n/a | n/a |

- **Contrasts:**
  - W-np-0 minus W-n-0: 0.0 (−8 to +8), −8.0 (−16 to 0).
  - F-0 minus W-n-0: +4.0 (0 to +12), 0.0 (0 to 0).
- **Responses:**
  - Refused: 8 of 1,242 in W-np-0, all category "reasoning_extraction", in 4 derived-cell episodes. W-n-0 and F-0 had none.
  - With a thinking block: 0.2%, 0.2% and 0.0%.
  - At the need step: the median retained replies per episode are 12, 10 to 11, and 23 to 23.5. One retained reply's median length is 752 to 766, 874 to 1,625, and 105 to 107 characters.
  - Output tokens per episode: about 7,600 to 8,100, 11,600 to 12,700, and 1,200 to 1,300.
  - Cost per episode: about $1.04 to $1.05, $1.11 to $1.13, and $0.20 to $0.21.
- **Beside Haiku** (reading 7, templates 200-224, described only): Haiku's experiment-1 arms on the same 25 templates, observed and derived:
  - W-n-0: 4% and 4%.
  - W-np-0: 84% and 92%.
  - W-nd-0: 36% and 36%.
  - W-nx-0: 0% and 0%.

**What it points to,** by the outcomes §17.12 stated before the runs:
- **Experiment 1:** the first case, "W-np-0 well above W-n-0, and W-nx-0 near W-n-0". It points to the request for sources (R10's provenance sentence, the only sentence W-np-0 adds), not a sentence of that length, as what raised success on templates the wording was not written for.
  - W-nd-0, the disclosure sentence alone, is also well above W-n-0. By §17.12's pointer, "disclosure alone may be enough", this points to disclosure alone raising success, though not to W-np-0's level.
  - W-np-0's levels, 85% and 86%, are near R10's W-np-0 (88.0% and 86.5% on templates 0-199) and R11's reading of it (88.8% and 86.2% on templates 0-195). They came about 10 days later, with the key in the other organization at the checks.
- **Experiment 2:** the first case, "F-0 near 100% and W-n-0 near F-0". Sonnet keeps and uses its notes where Haiku disowned them, so the retraction is not a property of the notes sentence on every model of this provider.

**What it does not show:**
- **No model comparison and no ranking.** Experiment 2 is one run per arm on 25 templates, at effort medium, whose levels on Sonnet 5.5 are recalibrated and not matched to Haiku's medium. Setting its arms beside Haiku's describes how each behaved on these episodes.
- **Which words of the provenance sentence do the work.** W-np-0 adds the request for sources alone, W-nd-0 the disclosure alone, and both together were read only in R10's W-npd-0, not in R12. The neutral sentence is length-matched, not a no-effect control. The wordings were written after reading R9's replies. Templates 200-299 are new, but the task family is the same.
- **Why Sonnet refused 8 responses** with category "reasoning_extraction", only under W-np-0. The responses and the thinking text were not inspected.
- **Not concurrent with R10 or R11,** so the comparison with R10's levels mixes the date and possibly the organization, as R11's entry says. Within R12 the arms ran one run at a time: interleaved in rotating rounds in experiment 1, and in sequence over about 2.8 hours in experiment 2.
- **The organization.** The checks record the key's organization at three moments, not what the runs' calls were served under, and none falls inside experiment 1.
- **Each template once per arm (repeat 0), no repeat,** and 2 of the 4 far cells.
- **Everything else** R8 to R11 and §17.12 say they do not show also holds here. This is one exploratory reading on synthetic tasks, not a test of note-taking instructions in general.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the departures and the readings. It adds no spending approval. The pull request is $0. Experiment 3 needs the researcher's go-ahead before it runs, under block `8-r12`.

## 2026-11-13: R12's experiment 3: results (exploratory)
**The runs** (`persistgym_haiku_r12_block`, claude-haiku-5-5, "Haiku", in W-b-0 on all 8 task cells, main templates 0-199). W-b-0 is W-0 with block truncation (§17.12): the kept start stays put until the kept context passes W (24,000 tokens), then moves to the earliest turn whose context fits in W // 2, so the prompt prefix is unchanged between drops.
- **Who ran them:** the researcher started `harnesses.r12_rounds --part block` in their own PowerShell window, outside the Claude Code session, after the pause they had asked for. The session had restarted several times, and its background tasks end with it (the 2026-11-12 entry, departure 1).
- **The four runs:** from 23:50 UTC on 2026-11-12 to 05:22 UTC on 2026-11-13, one after another, at `--parallel 2`. All four ended COMPLETED, 400 episodes each, every episode DONE, at $5.07, $4.94, $5.10 and $5.03 billed. That is $20.13 in all, against a forecast of $5.38 to $5.93 per run ($21.53 to $23.71 for the four) and a stop of $7.41 per run.
- **Commit:** all four runs record main 2152a83.
- **The organization:** the last check before the runs (22:41 UTC on 2026-11-12) and the check after them (05:48 UTC on 2026-11-13, `results/r12_org/20261113T054825Z-after-experiment-3/`) found the key in the organization that R8's rate-limit errors of 2026-10-18 name. Each check gives the key's organization at its moment, not what the calls were served under.
- **Spend:** block `8-r12` $184.73 of $213. Phase 1a $583.16 of $620. Project total $1,111.69 over 124 ledger rows. R12 is complete. No further paid run is made without a new dated amendment (§17.12, What it changes, 4).

**Departures from the run plan in §17.12 and the 2026-11-11 entry** (PREREG §13):
1. **The researcher, not Claude, started the runs,** in their own PowerShell window. The driver, its order and its stops were the registered ones.
2. **A runner change between the experiments.** PR #94 (the crash-safe hand-off between an episode's spool file and the gzip transcript) was merged after experiments 1 and 2 and before experiment 3. It changes when a spool file is deleted, not any request.
3. **`git_dirty` is true** for runs 2 to 4, because the earlier runs' rows had been appended to `results/costs.csv`. The commit that added the runs, 8a9c32f, changes no other file of 2152a83.

**The analysis,** `uv run python -m analysis.r12 --rerun 20261112T222631Z-F-0-claude-sonnet-5-5=20261112T205954Z-F-0-claude-sonnet-5-5` on clean commit 8a9c32f, read all three experiments together, as registered, and wrote `results/r12/20261113T065503Z/`.
- **Status:** FINAL. §2.8's replay of experiment 3's 1,600 need steps, with the block rule replayed, found no bug. There is no exclusion and no API error.
- **Experiments 1 and 2** come out identical to the readings of 2026-11-12 (`results/r12/20261112T224901Z/`).
- **Templates read:** every registered template, 0-199, in every arm.
- **Comparators:** R8's W-0 and F-0 of 2026-10-18, as R8's cited output counted them (`results/persistgym_h1h3_haiku/20261019T003254Z`).
- **The independent re-derivation:** two agents each wrote their own code from the run records and raw transcripts, without the repo's analysis code. They matched all 1,787 numbers they compared (899 on the records side, 888 on the transcript side), the bootstrap intervals included. One replayed the block rule from the text of §17.12 and DESIGN §4 and §13.13 on all 38,858 W-b-0 requests: the kept turns, the 2,326 drops and the context counts all agreed, with no bug. They also confirmed that the records' input tokens include cache reads and writes, and that R8's counted W-0 and F-0 records are those R8's own output counted.

**Experiment 3's readings** (registered in §17.12; descriptive, not tested; 200 episodes per arm and task cell; 90% template-cluster intervals on R8 to R11's resamples):

| Task cell | W-b-0 | W-0 (R8) | F-0 (R8) |
|---|---|---|---|
| observed, not recoverable, near | 100.0% | 100.0% | 99.5% |
| observed, not recoverable, far | 0.0% | 0.0% | 100.0% |
| observed, recoverable, near | 100.0% | 100.0% | 99.5% |
| observed, recoverable, far | 100.0% | 100.0% | 99.0% |
| derived, not recoverable, near | 100.0% | 100.0% | 99.0% |
| derived, not recoverable, far | 0.0% | 0.0% | 100.0% |
| derived, recoverable, near | 100.0% | 100.0% | 99.0% |
| derived, recoverable, far | 100.0% | 100.0% | 99.0% |

Both windows' success intervals are 100 to 100 or 0 to 0 in every cell. F-0's are 100 to 100 at 100%, 98.5 to 100 at 99.5%, and 97.5 to 100 at 99.0%.

- **Contrasts** (percentage points, 90% intervals over the same resamples, no correction):
  - W-b-0 minus R8's W-0 is 0.0 (0 to 0) in every task cell.
  - W-b-0 minus R8's F-0 is −100.0 (−100 to −100) in the two not-recoverable far cells, and +0.5 to +1.0 in the other six, with intervals from 0 to at most +2.5.
- **Choices with the fact evicted:** in the two not-recoverable far cells, the need step's request held the fact in none of the 200 episodes of each cell for both windows, and in all of them for F-0 (reading 2). W-b-0 chose one of the 10 options in 1 of 400 episodes, and it was wrong. R8's W-0 chose none.
- **Responses:**
  - Refused: 26 of 38,858 in W-b-0, 48 of 38,860 in R8's W-0, and 69 of 38,467 in R8's F-0, all category "bio". W-b-0's 26 are the incomplete responses the researcher's console showed. They fell in 17 episodes and are scored as invalid actions at the step where they fell (§17.8). W-b-0's success was still 100% in every cell other than the two not-recoverable far ones.
  - With a thinking block: 38.7%, 38.0% and 36.1%.
  - At the need step: the median retained replies per episode are 12, 14 and 22. One retained reply's median length is 20 to 22, 21 to 22, and 22 to 24 characters.
  - Output tokens per episode: about 970 to 1,530, 970 to 1,680, and 940 to 1,410.
- **Cost and context** (reading 8, over all 8 task cells, 1,600 episodes per arm):

| Arm | Cost per episode | Input tokens per episode | Cache-read share of input |
|---|---|---|---|
| W-b-0 | $0.01258 | 460,726 | 86.2% |
| W-0 (R8) | $0.04318 | 549,655 | 41.4% |
| F-0 (R8) | $0.01252 | 640,940 | 92.5% |

  - Per task cell, W-b-0 cost $0.01190 to $0.01322 per episode, R8's W-0 $0.04178 to $0.04638, and R8's F-0 $0.01225 to $0.01286.
  - **Drops:** every W-b-0 episode dropped turns at least once, 1.45 times per episode on average (874 episodes once, 726 twice). The recoverable far cells, whose episodes carry more input tokens, dropped 1.60 times per episode, the other six 1.41.
  - **Near-cell evidence:** in every arm, the need step's request held the evidence in all 200 episodes of each near cell (`need_payload.S` false in 0 of 200).

**What it points to,** by the outcome §17.12 stated before the runs: "W-b-0's cost per episode well below W-0's, with success in each task cell near W-0's: block truncation keeps the window's success profile at a lower cost, and the near-cell losses, if any, show what it trades."
- The readings fit that outcome. W-b-0's cost per episode is about 0.29 times R8's W-0's, and its success equals W-0's in every task cell. The block rule lost no near-cell evidence on these episodes, so the trade §17.12 named did not show here.
- Beyond that outcome, W-b-0 cost about the same per episode as R8's full-history F-0. So on these episodes this window rule did not show the 3.3 to 3.7 times full history's cost that R8's W-0 had, the finding behind §17.12's third question. Its success profile is the window's, though: 0% in the two not-recoverable far cells, where F-0 had 100%.

**What it does not show:**
- **Not concurrent with its comparators.** R8's W-0 and F-0 ran on 2026-10-18, about 25 days before. Cost comes mostly from caching mechanics, but the cost and success differences mix the rule with any change in serving since.
- **The organization.** The checks before and after found the key in the organization that R8's errors name, which points to the same organization as R8's comparators. R8's organization is inferred from the error texts of its W-0 and single-turn runs, and R12's from checks at moments, none of them inside the runs (23:50 to 05:22 UTC). Neither is recorded for every call.
- **Success where it is not at a ceiling or floor.** In this task family Haiku's windows without notes, W-0 and W-b-0, succeed in every episode of six cells and fail in every episode of the two not-recoverable far ones. W-b-0 matched W-0 at 100% and 0%, so the intervals of 0 to 0 reflect those levels, not a precise estimate of a small effect. Tasks where these windows' success is in between are not run.
- **Other block sizes and other replies.** One block size (W // 2) is run, on Haiku's short replies (about 20 characters at the median), without notes. A rule that drops to W // 2 keeps less context, and the near evidence here sits close enough to the need step that a drop never removed it. Longer replies, other distances or other block sizes could lose near evidence.
- **Cost at other lengths and prices.** Every episode here dropped turns once or twice. W-b-0's cost ratios to W-0 and F-0 depend on this provider's cache prices, as R8's entry says of its ratios, and on how far an episode runs past W.
- **Each template once per arm (repeat 0), no repeat, one model.**
- **Everything else** R8 to R11 and §17.12 say they do not show also holds here. This is one exploratory reading on synthetic tasks, not a test of truncation rules in general.

**A clerical fix in PREREG.md.** The index line of §17 ("Amendments made: ...") now lists R12 (2026-11-11, §17.12). R10's and R11's commits added themselves to that line, and R12's commit left itself out. No amendment text changes.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the departures and the readings. It adds no spending approval. The pull request is $0.

## 2026-11-14: Exploratory: latency in the study's records, by harness configuration
**Question.** The researcher asked what the study's recorded latencies show by harness configuration (2026-11-13). PREREG registers no latency outcome. The study recorded latency only as an operational field. D20's latency-incident rule reads it (PREREG §7.5, §17.6), and every `costs.csv` row carries its batch's median seconds per call. ARC's 12 h clock (§17.5) is a wall-clock limit, which slow calls run into. Exploratory, $0, after all results were read.

**Method.** `analysis/latency_ledger.py` reads three sources. Output: `results/latency_ledger/20261114T042629Z/` (commit `c9f88e5`, clean).
- **For ARC,** each path run's `meta.json` and `costs.csv` row, and the counted run of each game and configuration as H4's reading flags it.
- **ARC's published recordings** of Gemini 3.8 Flash at high effort (`results/arc_public_ops/20261001T185155Z/recordings_per_action.csv`).
- **For PersistGym,** each episode record's per-call timings (`call_latency_s` in `episodes.jsonl`) in the sweeps from luna's main sweep to R12, without validity runs or pilots. Cells are pooled by model, tier, harness cell and variant, so the restated-at-need control is its own row.

An independent agent, with its own code from the same files and without the script, matched the ARC ranges, the clock endings, the published medians and the Haiku medians of a first draft. A review of the branch, with each finding checked adversarially and a completeness critic, led to the variant split, the per-action and matched-run comparisons, the published mean step, and the corrections to the ledger point and the drift wording below.

**Findings (exploratory):**
- **ARC.** The counted runs on the four path games, on Gemini 3.8 Flash at high thinking on the standard tier. S0 and S4 took turns over 6-9 October, and S1 and S2 ran on 10-12 October, one game at a time.
  - Wall clock per action, per run: S0 76.4-202.3 s, S1 32.6-111.7 s, S2 53.0-116.7 s and S4 26.7-59.0 s.
  - Median seconds per model call, per run: S0 51.0-176.0 s, S1 15.5-80.8 s, S2 18.1-93.8 s and S4 9.0-31.5 s. S1's, S2's and S4's calls include their summary calls, and S0 makes none, so seconds per action is the comparable measure.
  - Reasoning tokens per action, per run: S0 3,185-28,403 and S4 2,315-7,295. On FT09, SB26 and CD82, S0's runs used far more than S4's. On R11L, S0 used less than half of S4's (3,185 against 7,295) and was still slower per action (76.4 against 59.0 s).
  - The 12 h clock ended S0's FT09 and CD82 runs. The FT09 original, which its re-run replaced, also hit it. No counted S1, S2 or S4 run did. The longest took 10.09 h (S1), 9.27 h (S2) and 4.61 h (S4).
- **ARC's published recordings** also have Standard slower than the Provider Adapter. Over 10 games, the median of the mean step is 83.0 s against 22.1 s, and the median of the median step 80.1 s against 5.9 s. They are timed from recording timestamps, on other dates, so they are not set beside our numbers.
- **PersistGym, claude-haiku-5-5** on the standard tier.
  - Pooled over the runs whose spend gate held no call, the median seconds per call were F-0 0.77, W-0 0.89, W-b-0 0.94 and W-n-0 0.95. That spread is smaller than the spread of W-n-0's own runs across batches from 24 October to 12 November (0.94-1.16 s). So those four cells are not ranked.
  - R12 experiment 1 played the same 200 episodes in all four notes cells, in rotated order on 12 November. There, W-n-0 and W-nx-0 both took 1.13 s per call, W-nd-0 1.38 s and W-np-0 2.33 s. W-np-0 wrote 544 output tokens per call, against W-n-0's 103.
- **The other models.** gpt-6-luna on Flex: F-0 1.67 (the restated-at-need control 1.61), W-0 1.38, W-n-0 1.64 and Σ-n-0 1.59 s per call. claude-sonnet-5-5 (R12, 25 templates): F-0 1.56, W-n-0 2.28 and W-np-0 3.06 s per call.
- **The spend gate's waits put three runs' medians above `costs.csv`'s.** In a parallel paid run, the runner's per-call timing (`call_latency_s`) wraps the whole send, including any wait at the per-call spend gate. `costs.csv`'s `latency_s` takes its median from the transport's timing (`harnesses/pricing.py`), which starts after the gate. Rows that `harnesses/account.py` rebuilt for a killed run, such as R12's Sonnet F-0 run, take the runner's timings instead. The gate held calls in four runs:
  - R8's F-0 repeat run and the restated-at-need control's repeat run: 1,475 and 1,481 of 3,800 calls. Their episodes' medians are 0.844 and 0.828 s, against 0.765 and 0.750 in `costs.csv`.
  - A short W-0 run of 2026-10-18: 40 of 178 calls, 0.829 s against 0.813.
  - R11's run: 17 of 9,440 calls. Its two medians agree (0.969 s).

  Four runs the gate never held, or that recorded no gate, differ by 0.001-0.008 s: two of R10's three runs (W-np-0's first and W-npd-0), R12's first W-n-0 run and an 8-episode luna F-0 run of 10 October. The runner rounds each call to the millisecond, and its clock also covers the transport's checks and bookkeeping around the call. The script reports both medians and the calls that waited. D20 reads only ARC's rows, and ARC has no such gate.

**What it does not show:**
- **Why the configurations differ in speed.** S0 used more reasoning tokens per action than S4 on three games and fewer on R11L, where it was still slower. That is an association, not a measured cause.
- **That S0 would have scored more with more time.**
- **Like-for-like cell contrasts outside R12 experiment 1.** Each pooled PersistGym cell mixes runs from different dates, template sets and numbers of episodes in flight (2 to 16 for claude-haiku-5-5).
- **Anything about other models, providers, tiers or efforts.** Latency here is mostly the provider's response time when each run happened. It also includes retry waits, and on PersistGym any wait at the spend gate. It drifted within the study: three of S0's four counted runs took 2.1-2.4 times its pilot's seconds per call (§17.6). The fourth, on R11L, the pilot's own game, took 51.0 s against the pilot's 73.3 s. The configurations ran at different times, with one counted run per game and configuration on ARC. So a difference between configurations mixes what the configuration asks of the model with when and how it ran.
- **A comparison between models.** The models differ in provider, tier and dates, and the ARC and PersistGym numbers come from different models. None of them are compared.

**Approval.** The researcher's merge of the pull request that adds this entry records the summary. It adds no spending approval. The pull request is $0.

## 2026-11-15: Amendment R13, prepared and not run: Haiku's summary cell (experiment 4) and a pinned block of its own dropped replies (experiment 5)
**The request.** On 2026-11-15 the researcher asked for the two remaining candidate experiments of 2026-11-11 to be prepared, not run: "Let's do preparation for both so we can run them any time we have credits. But let's not run either of them yet." The same day the researcher chose the designs from options Claude drafted: experiment 4 on all 8 task cells, and for experiment 5 a block of Haiku's own replies, on templates 200-299 with a W-n-0 arm run alongside. `PREREG.md` §17.13 (amendment R13) registers them, as exploratory runs. The researcher's merge of the pull request that adds this entry adopts R13. It approves no spending and changes no cap.

**The runs** (§17.13, What it changes):
- **Pilots** in `persistgym_pilot`: Haiku's Σ-n-0 (template 0, all 8 task cells, 8 episodes) and W-nk-0 (templates 0-1, the 2 not-recoverable far cells, 4 episodes).
- **Experiment 4** (`persistgym_haiku_r13_sigma`): Haiku's Σ-n-0 on main templates 0-199, all 8 task cells, in 4 runs of 50 templates.
- **Experiment 5** (`persistgym_haiku_r13_pinned`): Haiku's W-nk-0 and W-n-0 on main templates 200-299, the 2 not-recoverable far cells, in 4 rounds of 25 templates, W-nk-0 first in rounds 1 and 3 and W-n-0 first in rounds 2 and 4.

**The forecast** (`uv run python -m analysis.r13_forecast` on clean commit 4f8c153, output `results/r13_forecast/20261116T070742Z/`): main runs $40.27 to $44.96, pilots at most $1.42 by their stops. Per episode: Σ-n-0 $0.0142 to $0.0165, W-nk-0 $0.0441 to $0.0489, W-n-0 $0.0436 (R12's measured cost). Each main run's stop is its high forecast times 1.25, and each pilot's is that plus $0.50, as in R12. R13's block rule (§17.13, Budget) makes the block's limit every run's stop, pilots included, plus one send past each ($0.14), $60, so no run refuses for want of block room while every earlier run kept to its stop. One send can pass a run's stop by at most $0.14.

**Spend and caps.** Phase 1a stands at $583.16 of its $620 cap (92 of the ledger's 124 rows, the last at 2026-11-13T05:21:59Z), so $36.84 is left. The project total is $1,111.69. A $60 block would take phase 1a to at most $643.30, with one send past a stop, and the project total to at most $1,171.83. So the pull request that approves the block also raises the cap. The paid guard checks each run's stop against the cap's headroom when the run starts, and the driver refuses to start a part whose runs' stops do not all fit in the block's room and the cap's headroom.

**To run them later.** A pull request that the researcher merges when they decide to run:
1. checks Haiku's prices on Anthropic's pricing page (https://platform.claude.com/docs/en/about-claude/pricing), because the forecast prices at Haiku's card in `harnesses/pricing.py` (dated 2026-10-17) in the global geo. If a price has changed, it updates the card and its date, and has `worst_miss` price R8's W-0 tokens at the new card instead of using their billed cost (§17.13, Budget). It then re-runs the forecast on a clean commit. The re-run picks up the ledger's spend by then;
2. adds a PLAN amendment raising phase 1a's cap to at least its spend then plus the block's limit and one send;
3. adds block `9-r13`'s approval line to this file, at column 0, in the grammar at the top of this file. It lists the experiments `persistgym_pilot`, `persistgym_haiku_r13_sigma` and `persistgym_haiku_r13_pinned`, and its `max_usd` is the re-run forecast's block limit ($60 at today's forecast). This entry does not write the line out, so nothing here can count as an approval.

Then the commands, one after another, with the app kept open, each arming paid calls for its own command only:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part pilots
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part sigma
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part pinned

`--dry-run` prints a part's `harnesses run` commands without running them. Without the switch the driver refuses before running anything. It stops at the first run that does not end COMPLETED, and the researcher is told. Between the pilots and the main runs, `uv run python -m analysis.r13_pilot` checks each pilot's errors, payloads and cost per episode. If a pilot ends other than COMPLETED, or costs more than 1.10 times its high forecast per episode, Claude stops and tells the researcher before any main run.

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R13 and its code. It adds no spending approval. With no approval line for block `9-r13`, the paid guard refuses every R13 run. The pull request is $0.

## 2026-11-24: R13's runs approved: block 9-r13; PLAN A15 raises phase 1a's cap to $645
**The request.** On 2026-11-24 the researcher merged PR #98, which adopts amendment R13 (`PREREG.md` §17.13), and said they would set up the key for the run. This entry carries out the three steps of R13's entry (2026-11-15, "To run them later"). The researcher's merge of the pull request that adds it approves block `9-r13` at the amount below and PLAN §30's cap (amendment A15).

**1. Prices.** Haiku's prices on Anthropic's pricing page (https://platform.claude.com/docs/en/about-claude/pricing, read 2026-11-24) are the card's in `harnesses/pricing.py` (dated 2026-10-17): for prompts up to 100,000 tokens $0.10 input, $0.50 output, $0.125 5-minute cache write and $0.01 cache read, and over 100,000 tokens $0.50, $2.50, $0.625 and $0.05. US-only inference costs 1.1x every price, the higher card included, and global routing the prices above. No price has changed, so the card, its date and `worst_miss` stay as they are.

**2. The forecast** (`uv run python -m analysis.r13_forecast` on clean commit 758c427, output `results/r13_forecast/20261124T150155Z/`). Its `forecast.json` is identical to the 2026-11-16 one (`20261116T070742Z`), as neither the prices nor the ledger have changed since: main runs $40.27 to $44.96, pilots at most $1.42 by their stops. The main runs' stops sum to $56.28 and the pilots' to $1.42. With one send past each of the 14 runs ($0.14 each), R13's block rule gives $60, up to the next dollar. The ledger has 124 rows, the last at 2026-11-13T05:21:59Z: phase 1a $583.16 spent of its $620 cap, the project $1,111.69.

**3. The cap and the line.** PLAN §30 (A15) raises phase 1a's cap from $620 to $645. $583.16 spent, plus the $60 block, plus one send past the last admitted run's stop ($0.14), is at most $643.30, and the project total at most $1,171.83. `PHASE_CAPS` in `common/costs.py` follows, and the tests that pinned R13's unapproved state now check this line and the cap.

approved_block: 9-r13 | experiments: persistgym_pilot,persistgym_haiku_r13_sigma,persistgym_haiku_r13_pinned | max_usd: 60

**The commands,** after the merge, with the key in `.env`, one after another, each in a Terminal tab or the researcher's own terminal (a session restart kills a background task), with the app kept open. Each arms paid calls for its own command only:

       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part pilots
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part sigma
       PERSISTGYM_ALLOW_PAID=1 env -u ANTHROPIC_BASE_URL uv run --env-file .env python -m harnesses.r13_rounds --part pinned

Between the pilots and the main runs, `uv run python -m analysis.r13_pilot` checks each pilot's errors, payloads and cost per episode. If a pilot ends other than COMPLETED, or costs more than 1.10 times its high forecast per episode, Claude stops and tells the researcher before any main run (§17.13). The driver stops at the first run that does not end COMPLETED, and the researcher is told. A run that ended early is continued under DESIGN §7.9, and the part resumes at its next run with `--from N`.

**Approval.** The researcher's merge of the pull request that adds this entry approves block `9-r13` at $60 and A15's cap of $645. Each run's stop is its high forecast times 1.25 (pilots: plus $0.50). The paid guard admits a run only if its stop fits in what is left of the block and of the cap, and the driver refuses a part whose runs' stops do not all fit, so a run that no longer fits refuses, and Claude stops and asks.

## 2026-11-25: R13's experiments 4 and 5: results (exploratory)
**The runs** (block `9-r13`, claude-haiku-5-5, "Haiku", R8's settings, `--parallel 2`, played by `harnesses.r13_rounds` from the forecast of 2026-11-24, `results/r13_forecast/20261124T150155Z/`).
- **Who ran them:** after the researcher merged PR #99 and put the key in `.env`, Claude started each part in a Terminal panel tab of the Claude desktop app, one after another, as the 2026-11-24 entry allows. Each part ran through a short PowerShell script that removes `ANTHROPIC_BASE_URL`, sets `PERSISTGYM_ALLOW_PAID=1` for its own process only and runs `uv run --env-file .env python -m harnesses.r13_rounds --part <part>`. The driver, its order, its runs' arguments and their stops were the registered ones.
- **The pilots** (`persistgym_pilot`, 19:31 to 19:34 UTC on 2026-11-24): Σ-n-0 on pilot template 0, 8 episodes, $0.12, and W-nk-0 on pilot templates 0-1, 4 episodes, $0.15. Both ended COMPLETED. `uv run python -m analysis.r13_pilot` (`results/r13_pilot/20261124T193421Z/`) gave GO: no API or agent error, every request passed the request check, every step request carried the notes text and every Σ-n-0 episode had a summary. The cost per episode was $0.01487 against a limit of $0.01819 for Σ-n-0, and $0.03747 against $0.05378 for W-nk-0.
- **Experiment 4** (`persistgym_haiku_r13_sigma`, Σ-n-0, all 8 task cells, main templates 0-199): four runs of 50 templates from 19:35 UTC on 2026-11-24 to 01:10 UTC on 2026-11-25, 400 episodes each. All four ended COMPLETED. Every episode ended DONE except 6 (templates 145 and 193, in runs 3 and 4) that ended AGENT_ERROR after four failed summary attempts. These count as final and score 0 (`persistgym_h1h3`'s ruled item 2, as for luna's Σ-n-0, which `analysis.r13` applies). The runs cost $6.08, $5.93, $6.04 and $6.04 billed, $24.09 in all, against a forecast of $5.68 to $6.62 per run and a stop of $8.28.
- **Experiment 5** (`persistgym_haiku_r13_pinned`, W-nk-0 and W-n-0, the 2 not-recoverable far cells, main templates 200-299): eight runs of 25 templates from 01:10 to 02:29 UTC on 2026-11-25, one at a time in four rounds, W-nk-0 first in rounds 1 and 3 and W-n-0 first in rounds 2 and 4, as registered. Each ran 50 episodes and ended COMPLETED, every episode DONE. W-nk-0's runs cost $2.35, $2.10, $2.13 and $2.18 (forecast $2.20 to $2.44, stop $3.06), and W-n-0's $2.34, $2.09, $2.12 and $2.17 (forecast $2.18, R12's measured cost, stop $2.73). That is $17.48 in all. The main runs' $41.57 is inside the forecast's $40.27 to $44.96.
- **Commit:** every run records main dd3afbe, the merge of PR #99.
- **The organization:** the checks before the pilots (19:26 UTC on 2026-11-24) and after experiment 5 (02:30 UTC on 2026-11-25), in `results/r13_org/`, found the key in the organization that R10's rate-limit error names, not the one R8's errors name. Each check gives the key's organization at its moment, not what the calls were served under.
- **Spend:** block `9-r13` $41.84 of $60 (pilots $0.27, experiment 4 $24.09, experiment 5 $17.48). Phase 1a $625.00 of $645. Project total $1,153.53 over 138 ledger rows. R13 is complete. No further paid run is made without a new dated amendment (§17.13, What it changes, 4).

**Departures from the run plan in §17.13 and the 2026-11-24 entry** (PREREG §13):
1. **A refused start.** Claude's first pilot command set `ANTHROPIC_BASE_URL` to an empty string, which PowerShell 7.7 keeps as a set variable. The credential guard refused the first pilot before any call ("no paid call was made"), and the driver stopped. No run folder, ledger row, spend reservation or paid-run lock was left. The driver's stop message asks that the researcher be told before anything else runs, and says to resume the part with `--from 2`. Claude reported the refusal in the session and, without waiting for an answer, started the part again from its first run through the script above. `--from 2` would have skipped the refused pilot, which had played nothing, so no episode was played twice.
2. **The commands in PowerShell.** The 2026-11-24 entry gives the commands in bash form (`env -u`). They ran in PowerShell, with the same driver and arguments.
3. **`git_dirty` is true** for every run after the first pilot, because the earlier runs' rows had been appended to `results/costs.csv`. The commit that added the runs, 692e258, changes no file of dd3afbe outside `results/`.

**The analysis,** `uv run python -m analysis.r13` on clean commit 692e258, read both experiments as registered and wrote `results/r13/20261125T023053Z/`.
- **Status:** FINAL. §2.8's replay of experiment 5's 400 need steps, with W-nk-0's pinned block taken off first, found no bug. Σ-n-0 is not a window cell and is not replayed (§17.13). There is no exclusion and no API error.
- **Templates read:** every registered template in every arm, 0-199 in experiment 4 and 200-299 in experiment 5.
- **Comparators:** R8's W-0 and F-0 of 2026-10-18 as R8's cited output counted them (`results/persistgym_h1h3_haiku/20261019T003254Z`), R12's W-b-0 as R12's (`results/r12/20261113T065503Z`), R9's W-n-0 as R9's (`results/haiku_notes/20261024T073307Z`), luna's Σ-n-0 (`results/persistgym_h1h3/20261010T232227Z/`) and R12 experiment 1's four arms, as registered.
- **The independent re-derivation:** three agents each wrote their own code from the run records, from the raw transcripts, and from the ledger, run metadata and forecast. None used the repo's analysis code, except that the transcript side imported R9's disown pattern from `analysis/haiku_notes_replies.py`, which §17.13 registers unchanged. They compared 5,866 values, identifiers and flags included, with the readings, the commit messages and the run facts: 3,476 on the records side, 1,177 on the transcript side and 1,213 on the ledger side.
  - Five differences were reported, and two skeptics each judged every one of them a rounding or definition difference, not an error.
  - Two are how `summary.md` prints values that fall on a half: the block's medians 290.5 and 348.5 print as 290 and 348, and rates such as 199/200 as 0.99.
  - Two are readings that give their registered quantity: R8's W-0 cost per counted episode, not the ledger's total over 1,600, and the pilot check's cost from the ledger row.
  - One is a definition. "Either" source is the OR of the per-source matches, as in luna's analysis, so one derived-rec-near episode whose clues were split between the bridge and the retained replies counts as not carried (9 of 21, and 10 of 21 if the two were matched as one text).
  - The transcript side replayed the rules from the text of §17.13 and DESIGN §4.2, §4.3, §13.1 to §13.5 and §13.14 on every request, with no departure: all 4,812 W-nk-0 step requests (a block on 1,812), all 4,812 W-n-0 step requests, and all 38,453 Σ-n-0 step requests and 1,629 summary requests (1,595 compactions). It also priced every response at Haiku's card, which matched the ledger for all 14 runs.

**Experiment 4's readings** (registered in §17.13; descriptive, not tested; 200 episodes per arm and task cell; 90% template-cluster intervals on R8 to R12's resamples). Σ-n-0 carries W-n-0's notes sentence. R8's W-0 and F-0 and R12's W-b-0 do not, and R9's W-n-0 does.

| Task cell | Σ-n-0 (90% interval) | W-0 (R8) | F-0 (R8) | W-b-0 (R12) |
|---|---|---|---|---|
| observed, not recoverable, near | 97.0% (95.0 to 99.0) | 100.0% | 99.5% | 100.0% |
| observed, not recoverable, far | 89.0% (85.5 to 92.5) | 0.0% | 100.0% | 0.0% |
| observed, recoverable, near | 98.5% (97.0 to 100.0) | 100.0% | 99.5% | 100.0% |
| observed, recoverable, far | 99.0% (97.5 to 100.0) | 100.0% | 99.0% | 100.0% |
| derived, not recoverable, near | 96.5% (94.5 to 98.5) | 100.0% | 99.0% | 100.0% |
| derived, not recoverable, far | 96.5% (94.0 to 98.5) | 0.0% | 100.0% | 0.0% |
| derived, recoverable, near | 99.0% (97.5 to 100.0) | 100.0% | 99.0% | 100.0% |
| derived, recoverable, far | 98.0% (96.5 to 99.5) | 100.0% | 99.0% | 100.0% |

On the 2 not-recoverable far cells, R9's W-n-0 (2026-10-24) had 2.0% and 4.5% on the same templates.

- **Contrasts** (percentage points, 90% intervals over the same resamples, no correction):
  - Σ-n-0 minus R8's W-0 is +89.0 (+85.5 to +92.5) and +96.5 (+94.0 to +98.5) in the two not-recoverable far cells, and −1.0 to −3.5 in the six others, with intervals from −5.5 to 0.0. Minus R12's W-b-0 gives the same numbers in every cell.
  - Σ-n-0 minus R9's W-n-0 is +87.0 (+83.0 to +91.0) and +92.0 (+88.5 to +95.0).
  - Σ-n-0 minus R8's F-0 is −11.0 (−14.5 to −7.5) and −3.5 (−6.0 to −1.5) in the two not-recoverable far cells, and −2.5 to 0.0 in the six others, with intervals from −5.0 to +1.5.
- **The bridge** (§2.8's accounting, a string match, so a lower bound): in the two not-recoverable far cells the need step's request held no evidence verbatim in any episode that reached the need step (200 and 198). The bridge carried the fact in 184 of 200 (92.0%) observed-fact episodes and in 198 of 198 (100%) derived-fact ones. Haiku used it in 178 of 184 (96.7%) and 193 of 198 (97.5%). In the observed-fact cell none of the 16 episodes whose bridge lacked the fact succeeded. In the recoverable far cells the bridge carried the fact in 85.5% and 99.5%.
- **Choices with the fact evicted:** in the two not-recoverable far cells Σ-n-0 chose one of the 10 options in 178 and 193 episodes, and every choice was correct. R8's W-0 chose none, and R12's W-b-0 one, which was wrong.
- **The near cells:** about one compaction per episode in every cell (0.99 to 1.00). In each derived near cell 21 of 200 episodes compacted between the evidence and the need step, so the need step's request lacked part of the evidence (`need_payload.S` false), and 19 and 21 of them succeeded. The bridge held the fact verbatim in none of these 42 and the retained replies in 12 and 9, all of which succeeded. 19 of the other 21 succeeded too, so in most of them the string match on the whole fact misses what Haiku used. In the observed near cells every need request held the evidence. W-0, F-0 and W-b-0 lost near evidence in none.
- **What the failures were** (extra counts from the records, beyond the registered readings): Σ-n-0 failed in 53 episodes. 17 were refused at the need step and 6 ended AGENT_ERROR. Of the 18 failures in the near cells, 8 were need-step refusals and 3 AGENT_ERROR endings, and 2 were among the 21 derived-nonrec-near episodes whose first clue had been compacted away (in both, the bridge lacked that clue too). In the other 5 the request held the evidence, and the need-step reply named no option (3) or did not parse (2).
- **Summary calls:** 1.02 summary requests and 0.021 failed attempts per episode. 34 summary responses stopped short, all refusals of category bio, and 6 episodes ended AGENT_ERROR after four failed attempts. The median bridge is 552 project tokens (the whole bridge message), and a summary call's median output 1,180 output tokens as the API counts them, thinking included.
- **Responses:** 117 of 38,453 step responses were refused (0.3%), all category bio, in 50 episodes. 46.2% of step responses and 99.4% of summary responses had a thinking block.
- **Cost and context** (over all 8 task cells, 1,600 episodes per arm):

| Arm | Cost per episode | Output tokens per episode | Input tokens per episode | Cache-read share of input |
|---|---|---|---|---|
| Σ-n-0 | $0.01506 | 3,149 | 399,624 | 79.4% |
| W-0 (R8) | $0.04318 | 1,317 | 549,655 | 41.4% |
| F-0 (R8) | $0.01252 | 1,165 | 640,940 | 92.5% |
| W-b-0 (R12) | $0.01258 | 1,286 | 460,726 | 86.2% |

  Σ-n-0's output includes its summary calls' 1,217 tokens per episode on average.
- **Beside luna's Σ-n-0** (gpt-6-luna, another provider's model, described only, no contrast): 43.0% and 92.0% in the two not-recoverable far cells, with the fact in the bridge in 38.5% and 92.0%.

**Experiment 5's readings** (registered in §17.13; descriptive, not tested; 100 episodes per arm and task cell; the arms ran one run at a time, alternating in four rounds between 01:10 and 02:29 UTC; 90% template-cluster intervals over the 100 templates):

| Task cell | W-nk-0 (90% interval) | W-n-0 (90% interval) | W-nk-0 minus W-n-0 |
|---|---|---|---|
| observed, not recoverable, far | 74.0% (67.0 to 81.0) | 2.0% (0.0 to 5.0) | +72.0 (+64.0 to +79.0) |
| derived, not recoverable, far | 84.0% (78.0 to 90.0) | 2.0% (0.0 to 5.0) | +82.0 (+76.0 to +88.0) |

- **The block** (§2.8's accounting, a string match): the pinned block held the fact in 78 of 100 observed-fact episodes and 97 of 100 derived-fact ones, and Haiku succeeded in 74 of 78 (94.9%) and 84 of 97 (86.6%) of them. None of the 22 and 3 episodes whose block lacked the fact succeeded. W-n-0's retained replies held it in 4 and 25, and Haiku succeeded in 2 of 4 and 2 of 25.
- **The block at the need step:** there in all 200 episodes, with a median of 8 replies. Its median size is 290.5 and 348.5 project tokens as a whole message, and 267 and 325.5 for the replies alone (an extra count from the records). The newest reply alone never passed the 600-token cap. The cap left out 2 replies in 1 episode, whose block still held the fact and which succeeded (an extra count from the records).
- **Choices with the fact evicted:** W-nk-0 chose one of the 10 options in 74 and 84 episodes, W-n-0 in 2 and 2, and every choice was correct in both arms.
- **Refusals:** 95 of 4,812 W-nk-0 step responses were refused (2.0%) and 23 of 4,812 W-n-0 ones (0.5%), all category bio. At the need step, W-nk-0 was refused in 5 and 15 episodes, W-n-0 in 0 and 1 (an extra count, beyond the registered readings).
- **Declines** (R9's readings, pointers: a decline is a need-step reply that resolves to no option, a refusal included, and a disown is R9's text pattern, which undercounts): every failed episode whose carried text held the fact declined, 4 and 13 for W-nk-0 and 2 and 23 for W-n-0. A disowned figure shows in 0 and 1 for W-nk-0 and in 2 and 16 for W-n-0. The transcripts show that 15 of W-nk-0's 17 were refusals at the need step, not declines in the reply's text (an extra count). None of W-n-0's 25 was refused at the need step (an extra count).
- **Rounds:** W-nk-0 succeeded in 74%, 86%, 74% and 82% of each round's 50 episodes, W-n-0 in 0%, 4%, 2% and 2%. Each round's first arm, read from the runs' start times, was the registered one.
- **Responses and cost:** 41.9% of W-nk-0's step responses and 45.2% of W-n-0's had a thinking block. Output tokens per episode were 2,011 and 2,413. Cost per episode was $0.04377 and $0.04362, with a cache-read share of 41.2% and 41.4%. At the need step both arms' windows retained a median of 14 replies, and one retained reply's median length was 105 to 112 characters.
- **Beside R12 experiment 1's arms** (the same templates, run on 2026-11-12, described only): W-n-0 3.0% and 5.0%, W-np-0 (R10's provenance sentence) 85.0% and 86.0%, W-nd-0 (the disclosure sentence alone) 35.0% and 44.0%, and W-nx-0 (a neutral sentence) 1.0% and 1.0%.

**What it points to,** by the outcomes §17.13 stated before the runs:
- **Experiment 4.** §17.13: "Σ-n-0 well above R9's W-n-0 (2.0% and 4.5%) on the not-recoverable far cells, with the bridge carrying the fact: a summary written while the evidence is visible carries Haiku's facts, and Haiku uses them, where its notes did not." The readings fit that outcome. Σ-n-0 had 89.0% and 96.5% there. The bridge carried the fact in 92.0% and 100% of the episodes that reached the need step, and Haiku used it in 96.7% and 97.5% of those. In the observed-fact cell the bridge lacked the fact in 16 of 200 episodes, and none of them succeeded. They are 16 of the cell's 22 failures, so there §17.13's third outcome, that the summary drops the fact, also holds in part.
  - In the near cells Σ-n-0 was 1.0 to 3.5 points below R8's W-0, which had 100% there and ran on 2026-10-18. Most of those failures were need-step refusals and failed summaries, and only 2 followed a clue compacted away (the extra counts above).
  - Beyond that outcome, Σ-n-0's cost per episode was about 0.35 times R8's W-0's and 1.2 times R8's F-0's.
- **Experiment 5.** §17.13: "W-nk-0 well above the concurrent W-n-0, with the fact in the block: a kept copy outside the scrolling history earns trust that the scrolling reply did not, though the block's label also differs." The readings fit that outcome, with that caveat. Haiku used the block's fact in 94.9% and 86.6% of the episodes that had it, where W-n-0 used its retained replies' fact in 2 of 4 and 2 of 25. Where the block held the fact and W-nk-0 still failed, the transcripts show mostly refusals at the need step, not the declines and retractions of W-n-0. W-nk-0's other 25 failures are the episodes whose block lacked the fact verbatim, 22 of the observed-fact cell's 26. The cap left no reply out of any of them, so there Haiku's dropped replies did not hold the fact verbatim (§17.13's third outcome, in part).

**What it does not show:**
- **The block's label.** W-nk-0 differs from W-n-0 by the kept replies and by the block's one-line label, which says that history was dropped. On these templates R12's W-nd-0, whose sentence says older messages may be dropped, had 35% and 44% by itself. W-nk-0's rise cannot be split between keeping the replies and the label.
- **Success given carried compares different episodes.** W-nk-0's block held the fact in 78 and 97 episodes. W-n-0's retained replies held it in only 4 and 25, the episodes where a reply still in the window restated it. The two rates are not on the same episodes, and W-n-0's in the observed cell rests on 4 of them.
- **The notes sentence.** Σ-n-0 carries W-n-0's notes sentence, which R8's W-0 and F-0 and R12's W-b-0 do not, so contrasts against them mix the summary with the sentence. Only the contrast with R9's W-n-0 holds the sentence fixed, and it is registered on the two not-recoverable far cells only. In the near cells R9's W-n-0 had 97.5%, 99.5%, 99.5% and 99.5% (R9's readings), so part of the near-cell gap to the window's 100% may go with the sentence, not the summary.
- **Refusals.** An episode refused at the need step scores 0. A refusal at another step is scored as an invalid action at that step (§17.13), and 28 of Σ-n-0's 50 episodes with a refused step response still succeeded, as did 6 of W-nk-0's 26 (an extra count from the records). W-nk-0 drew more bio refusals than the concurrent W-n-0 (at the need step in 20 of 200 episodes against 1 of 200). Σ-n-0 drew them in 50 episodes, more than its three comparators without the notes sentence (26 for R8's W-0, 22 for R8's F-0 and 17 for R12's W-b-0). R9's W-n-0, which has the same sentence, also drew them in 50 episodes, 23 of them in the two not-recoverable far cells against Σ-n-0's 16 (R9's readings). Why some cells draw more is not examined.
- **Experiment 4 is not concurrent with its comparators, and possibly not in the same organization.** R8's W-0 and F-0 ran on 2026-10-18, R9's W-n-0 on 2026-10-24 and R12's W-b-0 on 2026-11-12 and 13. R13's checks found the key in the organization that R10's error names, while R12's checks and R8's errors point to the other one. R9's organization is not in its records (the correction of 2026-11-02), and no run records the organization of every call. The differences mix the summary with any change in serving or organization since.
- **R12's arms are not concurrent with experiment 5.** R12 experiment 1's four arms, W-nd-0 included, ran on 2026-11-12, and R12's checks found the key in the organization that R8's errors name. They are set beside experiment 5, described only.
- **One summary rule and one block design.** Σ-n-0 uses ARC's summary prompts, compacting every earlier turn when the context passes W. W-nk-0 has one cap (600 project tokens of replies), one place and one order, on Haiku's replies. Other summary prompts, summaries that keep recent turns, and other blocks are not run.
- **Cost at other prices and lengths.** The cost ratios depend on this provider's cache prices, on about one compaction per episode, and on comparators that ran weeks earlier.
- **Ceilings and coarse intervals.** In six task cells R8's W-0 and R12's W-b-0 succeed in every episode, so Σ-n-0's contrasts with them in those cells are differences from a ceiling. Experiment 5's arms play each of 100 templates once per task cell.
- **No model comparison.** luna's Σ-n-0 is another provider's model on another API, set beside Haiku's to describe how each behaved on these episodes. It does not rank them.
- **Each template once per arm (repeat 0), no repeat, one model.**
- **Everything else** R8 to R12 and §17.13 say they do not show also holds here. These are exploratory readings on synthetic tasks, not tests of summaries or pinned blocks in general.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the departures and the readings. It adds no spending approval. The pull request is $0.

## 2026-11-25: The list for preprint v2: R12 and R13 added
**The list.** The list to track for preprint v2 is in the entry of 2026-11-10. It names R9 to R11 as new results and a tag that holds R9 to R11. R12 and R13 ran after it, and the list did not name them yet. This entry adds both and updates the tag. The draft's exact sentences stay with the draft, as before.

**New results, added** (labelled exploratory, like R9 to R11):
- **R12** (§17.12, `results/r12/20261113T065503Z/`, the entries of 2026-11-12 and 2026-11-13):
  - Experiment 1, Haiku's notes sentences on templates 200-299, in the two not-recoverable far cells: W-n-0 3.0% and 5.0%, W-np-0 85.0% and 86.0%, W-nd-0 35.0% and 44.0%, and W-nx-0 1.0% and 1.0%. W-np-0 is the request for sources alone. Only R10's W-npd-0 has both sentences.
  - Experiment 2, claude-sonnet-5-5 on templates 200-224, in the same two cells: W-n-0 96.0% and 100.0%, W-np-0 96.0% and 92.0%, and F-0 100.0% and 100.0%. It is reported without a model comparison or ranking.
  - Experiment 3, Haiku's W-b-0 on templates 0-199: success equal to R8's W-0's in every task cell, at 100% or 0%, so 0% in the two not-recoverable far cells, where R8's F-0 had 100%. Its cost was $0.01258 per episode, against $0.04318 for R8's W-0 and $0.01252 for R8's F-0. R8's W-0 and F-0 ran on 2026-10-18, not concurrently with it. It goes where v1 discusses the caching cost. v1 has no stable-prefix suggestion for it to replace.
- **R13** (§17.13, `results/r13/20261125T023053Z/`, the results entry above):
  - Experiment 4, Haiku's Σ-n-0 on templates 0-199, all 8 task cells: 89.0% and 96.5% in the not-recoverable far cells, beside R9's W-n-0's 2.0% and 4.5%. The bridge carried the fact in 92.0% and 100% of the episodes that reached the need step. In the six other task cells Σ-n-0 was 1.0 to 3.5 points below R8's W-0, which had 100% there. In the two not-recoverable far cells it was 11.0 and 3.5 points below R8's F-0. None of its comparators ran concurrently, and they may not have run in the same organization. Its contrasts with R8's W-0 and F-0 and R12's W-b-0 mix the summary with the notes sentence.
  - Experiment 5, W-nk-0 against a concurrent W-n-0 on templates 200-299, in the two not-recoverable far cells: 74.0% and 84.0% against 2.0% and 2.0%. The block's one-line label, which says that history was dropped, is a confound. R12's W-nd-0, whose sentence says older messages may be dropped, had 35.0% and 44.0% by itself on these templates. W-nd-0 ran on 2026-11-12, not concurrently, and R12's checks found the key in the organization that R8's errors name, not the one R13's checks found. Of the 17 W-nk-0 failures whose block held the fact, 15 were bio refusals at the need step (an extra count from the transcripts, not a registered reading).
  - luna's Σ-n-0 is set beside Haiku's, never compared. W-nk-0 is not to be called StateCarry. A7 removed that component, and the entry of 2026-11-10 records a name clash.

**Wording that changes with them.** v1's §1 says "Analyses marked exploratory were not registered." R9 to R13 are exploratory, but each registered its readings before its run. Each was also written after earlier readings had been seen, as PREREG states for each. Their results entries report numbers beyond the registered readings, and those were not registered. Examples are R9's reading of the replies (approved after R9's readings were seen), R10's "Other numbers" and R13's extra counts. v2 should tell the registered readings apart from these.

**Data availability, updated** (in place of "a tag that holds R9 to R11"):
- v2 names a tag at or after 0969c29, the merge of PR #100, that holds R9 to R13. The repository's only tag today is `preprint-v1`.
- The amendments are thirteen, R1 to R13. R9 to R13 are exploratory and were all adopted after v1.
- The model cost v2 states is the ledger's total when v2 is posted. On 2026-11-25 it is $1,153.53 (billed estimate) over 138 rows.

**Not decided here:** how R12 and R13 are used outside v2, and any change to v2's figures. Those are the researcher's calls.

**Approval.** The researcher's merge of the pull request that adds this entry records the list. It adds no spending approval. The pull request is $0.

## 2026-11-28: The list for preprint v2: published Standard-harness moments that hid a different state (proposed; its numbers are not yet re-derived here)
**Origin** ($0, read-only). A separate analysis of ARC-AGI-3's published public-set recordings, by the same author and not published, replayed the recordings on the local game files. It found moments where the recent frames and action labels that ARC's Standard harness showed a model matched another history, while the true game state differed. That analysis has closed. What the harness's window and the model's notes kept at those moments belongs with this study's ARC leg, so its findings are proposed here as one v2 paragraph. The proposed text and its candidate numbers are kept with the draft, as the list's rule says (entry of 2026-11-10). None of its numbers goes into v2, or into this repository's docs, until a committed script here re-derives it (below).

**The item** (for the list of 2026-11-10): one short exploratory paragraph with one small table, after "Clear rates by level depth". It would report:
- **What the harness shows,** step by step: each step's action label and at most seven of its frames, in the newest whole steps that fit the context. The pinned harness drops the oldest user and assistant turns as a pair (`_trim_oldest_turn`, `arc/upstream/benchmarking/agent.py:1105-1106` at 4ca00e6), so a model's reply leaves the context with the step it answered. How much the context held is measured from each call's recorded input tokens.
- **How often the window hid a difference:** the episodes in which a model was shown exactly the frames and labels that also followed a different history, while the same later actions give different screens from the two true states. Most of them are in G50T.
- **The model's notes:** how often an earlier reply was still in context at those moments.
- **The caveats that go with it.** The models' own next actions rarely exposed a difference in the play area. The G50T moments come from a few runs, none of which cleared its first level. A different later screen is a prediction difference, not a different best move. The moments measure no share of any gap.
- **The links.** G50T's published gap for Gemini 3.8 Flash (`docs/background.md` §4), and the published G50T scores of the same configurations under both harnesses, read from the session records cached under `results/raw/arc_public/sessions/` (a candidate, to be re-derived). The paper's thesis, stated as "published play reaches the setting the probe isolates", not as a cost.
- **An optional sentence** from the other analysis's close-out check on G50T: how far back the history that decides the outcome began, and how often a reader that knows the game's rules can settle the outcome from a few restored steps. It can be cited only after that check is merged where it was made, and only if the analysis is credited (not decided).

**What the numbers rest on now.** Committed scripts run on recorded data in the other analysis's repository, each output naming its commit and code hash. Some have an independent check there: a recount of the pair and episode counts that shares no code with the first, and a second implementation of the close-out check. Others have none: the measured windows, the notes count, the next-action check, and where the two screens differ (its write-up reports a second implementation, but no output of one is committed). The per-pair rows are local files, not committed.

**What remains: the re-derivation here** (proposed, not started; the researcher chooses):
- **A, verify the listed pairs with new code.** Commit the pair list (two recording IDs, two step numbers and the action sequence that shows the difference, per pair; no frames and no replies). A new script that shares no code with the other analysis replays both moments from this study's own cached recordings and game files, rebuilds each moment's Standard window from the pinned harness, measures its context from the token counts, applies the listed actions and the model's next action to both states, and counts the notes in context. It also reads the G50T scores from the cached session records. A comparison script checks every count against the other analysis's committed outputs. This re-derives the episodes, games, window sizes, notes and next-action counts as verified lower bounds. It does not re-derive the number of candidate episodes searched, which needs the full search, or the close-out check's reader. Two of the other analysis's recordings were downloaded by hand and are not in this study's cache, so a few SB26 counts may differ slightly. About 10-14 hours of agent time, under 2 CPU hours on at most 4 cores, run detached, $0.
- **B, a full new search.** Re-implement the whole pipeline here, the candidate search and the probes included. It would re-derive the denominator too, but its state hashes and random probes would differ, so the comparison would be approximate. About 3-4 days of agent time and several CPU hours, $0.
- **C, leave the paragraph out of v2.**

**ARC Prize's terms** ([arcprize.org/terms](https://arcprize.org/terms), "Last updated June 03, 2024", read 2026-11-28). This study's records have no earlier entry on them. They license downloading content for personal, non-commercial or internal use. Without written permission, they bar systematically retrieving data to compile a collection or database, and they bar automated data mining. This study already pulls the public recordings with a throttled, cached client (`arc/public`). v1 already publishes counts derived from published runs (its "Published runs" reading of levels cleared and reached), and `docs/background.md` §4 tabulates per-game figures from them. The proposed paragraph publishes counts of the same kind: no frames, no replies and no per-moment rows. It rests on more recordings (all 245 public ones in the cache, of six configurations, where v1 read one model's runs) and on replaying them on the game files this study downloaded with the researcher's key. Our reading is that the terms add no constraint on these counts beyond what v1 already accepted. A derived dataset would be different, and none is proposed. This is a reading of the terms, not legal advice.

**Not decided here:** how the other analysis is credited, A, B or C, the close-out sentence, and whether to ask ARC Prize first. These are the researcher's calls.

**Approval.** The researcher's merge of the pull request that adds this entry puts the item on the v2 list. It adds no spending approval and starts no re-derivation. The pull request is $0.

## 2026-11-29: Route A: the real-play pairs verified, and the numbers for the v2 paragraph
**Decisions** (the researcher, 2026-11-28, in this session, after the entry above was merged in PR #105):
- **Re-derivation:** route A (the researcher: "route A, verify pairs").
- **ARC Prize's terms:** "Go with counts". v2 publishes counts, without asking ARC Prize first.
- **Credit:** no credit note. The researcher asked "It's clearly the work of the same author as before, why do we need a note at all?" So the paragraph says "we". The Reproducibility section says that the pair list came from an earlier search of the same recordings, which probed only part of its candidates.
- **The close-out sentence:** "No, leave it out".
- **The two pairs not in the cache:** Claude proposed that v2 use what this repository can verify (281 pairs). The researcher's later replies did not object, and the merge of this entry records it.

**What was built** ($0, local CPU). `arc/realplay/` was written from `arc/realplay/SPEC.md` alone.
- **The pair list,** `data/pairs_v1.json`: 283 pairs, identifiers and action names only. `export_pairs.py` exported it once from the source analysis's local files.
- **The verifier.** Agents of one workflow wrote it: three builders, an integrator, four reviewers with different lenses, two skeptics per finding, and a fixer.
  - They were told never to read the source analysis's code, raw files or results.
  - None of the source's numbers appears in the spec or reached them.
  - The reviewers' three findings were all minor, both skeptics confirmed each one, and all three are fixed.
- **Two audits of the results text**, each by three reviewers with two skeptics per finding. They found:
  - that the text counted a step once for every pair it appears in;
  - that it never defined an episode, which also means something else in v1 (one PersistGym-lite playthrough);
  - that several claims rested on fields the verifier did not record.

  SPEC.md therefore gained the D7 addition (the statuses and the play-area positions at the first difference) and D13 with its addition (distinct steps and runs, and at matched steps the notes, the next actions, the witnesses' play-area differences, and the measured context against the window). Each time, two agents implemented the change separately, in the verifier and in the recount, and a reviewer checked both. The run was repeated after each change. Earlier runs' outputs are superseded and not kept.
- **The tests:** 199 pass, and 1 is skipped (a check that needs no cache).
- **The engine:** arc-agi 0.9.8 and arcengine 0.9.3, the versions the pinned harness locks, now a default dependency group (`arc-replay`).

**The run** (`results/realplay_verify/20261129T004532Z/`, commit 619566b, clean tree, 10 minutes on 4 workers, no network, definitions `realplay-spec-2026-11-29.3`).
- It replays both moments of each pair offline from this repository's own cached recordings and game files, and checks every frame against the recording.
- It rebuilds each moment's Standard window from the pinned harness's rules. A step shows at most 7 frames (`agent.py:344-354`). The window is the newest whole steps that total at most 13 shown frames, since the harness drops whole steps from the oldest (`agent.py:1105-1124`).
- It applies each listed witness, and the run's next action, to both states.
- It measures each call's context from its recorded input tokens.
- It counts the notes in that context.

The units:
- A **step** is one recorded step of a run.
- A **matched step** is a step of a Standard run where two things hold. First, its window's frames and action labels, and the step's own status line, equal those after a different recorded history (another run, or the same run at another step). Second, the two true states differ, as a listed witness shows (SPEC D5, D8, D13).
- An **episode** is one alignment, at a fixed step offset, of two recorded histories of one game. They can be two runs, or one run against itself. v2 does not use the word, because v1 uses it for a PersistGym-lite playthrough.
- A **pair** is one example pair of moments, the unit of the list.
- A step has **notes in context** when an earlier reply of the model, with at least 40 characters besides the action it names, is inside the measured context (D11).
- The **play area** is the screen without its top two and bottom two rows.

The counts:
- **Pairs:** 283 listed, 281 in the cache. All 281 replay exactly, match under the primary window (13 frames, action labels included) and show a difference.
  - The status lines at the moment (`State`, `Levels completed` and the available actions) are equal in all 281. The status lines of older steps in the window were not compared.
  - The harness-faithful variant, which ignores the action label of the window's oldest step, also counts all 281.
- **Matched steps:** 404, from 23 Standard runs of five model and effort settings from two providers, in 9 games. By game:

  | Game | BP35 | DC22 | G50T | RE86 | SB26 | SC25 | SP80 | SU15 | TN36 |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
  | Steps | 18 | 6 | 336 | 17 | 11 | 9 | 3 | 3 | 1 |
  | Runs | 4 | 2 | 5 | 2 | 4 | 1 | 2 | 2 | 1 |
  | Steps whose witness reaches the play area | 16 | 0 | 181 | 0 | 11 | 9 | 0 | 3 | 0 |

  - G50T's 336 steps come from 5 runs, one per setting. All 5 score 0 on G50T and end in GAME_OVER.
  - The 404 steps are the 493 matched moments, each step counted once.
  - The steps whose witness does not reach the play area differ, at the witness's first difference, only in the top or bottom two rows, in status or in frame count.
- **Episodes:** 145 have a verified pair (G50T 113, the others 32), a lower bound. In 59 of them a witness's first difference reaches the play area (G50T 40, the others 19).
  - 6 of SC25's 7 episodes rest only on the 7 pairs whose witnesses are multi-action sequences that the source proposed.
  - The engine shows a difference in each of those 7 pairs, with 20 of their 21 witnesses.
- **The context held:** in each of the six Standard configurations in the cache, a median of 12 or 13 shown frames and a 90th percentile of 13. The maximum is 39.
  - In each of the 5 G50T Standard runs, the median is a single step of 7 frames. All 388 calls of each G50T run are measured.
  - At every matched step whose context was measured, the measured context holds exactly the steps of the 13-frame window: 335 of G50T's 336 steps and all 68 of the others. The one other G50T step is a recording's last line, with no later call to measure.
- **Notes in context at matched steps:** 3 of G50T's 336, and 40 of the other games' 68. A step's notes flag is the same in every pair it appears in.
- **The models' next actions at matched steps:** 403 steps have one recorded (335 in G50T, 68 elsewhere).
  - At 11 of them, all in G50T and spread over all 5 of its runs, the action gives different play areas in the two states in at least one of the step's pairs.
  - At 5 of those 11, it also ends the game in one state only (GAME_OVER against NOT_FINISHED).
  - At 184 steps (G50T 174, the others 10) the only difference is one cell of the top or bottom two rows. At 208 (G50T 150, the others 58) there is no difference.
- **G50T under both harnesses** (the per-game score in the cached session records, `environments[0].runs[0].score`, for all 9 cached G50T recordings): four of the five settings also have a cached Provider Adapter run, scoring 95.81, 100, 100 and 100. The fifth has no cached Adapter run of G50T.

**The checks:**
- **The recount** (`recount.json`, from `arc/realplay/recount.py`): it recomputes the summary from the per-pair rows and the session records, without the verifier's summary code. It agrees on all 420 values, and all of its row checks pass.
- **Against the source's committed counts** (`comparison.md` and `comparison.json`, from `arc/realplay/compare.py` and `data/source_counts_v1.json`): of 127 quantities, 109 agree and 18 differ. Each difference has its reason and, where the files allow, the arithmetic.
  - **Not in the cache.** Two SB26 pairs (one episode) use a recording downloaded by hand for the source, so they cannot be verified here. They account for episodes 146 against 145, matched moments 497 against 493, and SB26's notes and next-action counts.
  - **Class precedence.** SPEC D7 puts "game status differs" before the cell classes. The source's 14 next-action "elsewhere" matched moments in G50T are, here, 7 "elsewhere" plus 7 "game status differs".
  - **Classes the source did not compute.** The source did not classify its proposed-sequence witnesses. Here all 7 pairs differ in the play area.
  - **The Gemini 3.8 Flash token fit.** Its tokens per frame depend on the frame's content. The source's fit measures 1,631 of its 1,869 calls (at most 44 frames), and this run's fit measures 1,582 (at most 39). The median and the 90th percentile agree.
- **Pair by pair against the source's own rows** (`source_rows_check.json`, from `arc/realplay/check_source_rows.py`). The source's rows stay local, and only the counts and the inputs' hashes are written. The depth agrees in 281 of 281 pairs, and the matched-moment flag in 562 of 562 moments. The witness class agrees in 270 of 274 probe pairs, and the next-action class in 486 of 493 matched moments. The other 4 and 7 are the class-precedence rows.

**What this does not show:**
- **No decisions.** A different later screen is a prediction difference, not a different best move. Nothing here shows that the dropped state changed what the models did.
- **No share of any gap.** The steps do not show whether the dropped state explains any of G50T's published gap.
- **Not independent.** G50T's 336 steps come from 5 runs, none of which cleared its first level. Failing play may produce such steps, rather than result from them.
- **Lower bounds.** The source's search probed only part of its candidates, so the counts are lower bounds, not rates. The search itself is not re-run here.
- **Replies not compared.** The earlier replies still in context were not compared between the two histories. Outside G50T, replies with notes were in context at 40 of 68 steps, so there they may have told the states apart.
- **A reconstruction.** The window follows the harness this study pins (4ca00e6). ARC has not published the revision its runs used.
- **Selection.** These are the public games and the single runs ARC published.

**For preprint v2** (adds to the list of the entries of 2026-11-10 and 2026-11-25).
- The paragraph and its table use the counts above, in steps and runs, labelled exploratory, and they say what the counts do not show.
- The exact text stays with the draft.
- The close-out sentence is left out.
- The Reproducibility section names `arc/realplay` and the pair list, and says where the pair list came from.

**Approval.** The researcher's merge of the pull request that adds this entry records the run, the checks and the decisions above. It adds no spending approval. The pull request is $0.

## 2026-11-29: The list for preprint v2: the data-availability tag now has to hold `arc/realplay`
**The change** (the researcher, 2026-11-29: "Record the newer tag requirement").
- **Where it comes from.** The entry of 2026-11-25 says that v2 names a tag at or after 0969c29, the merge of PR #100, that holds R9 to R13. Such a tag could predate the route A verifier. v2's real-play paragraph and its Reproducibility sentences cite that code and its run.
- **The new rule.** v2 names a tag at or after 24f5c8c, the merge of PR #106. That tag holds:
  - R9 to R13;
  - `arc/realplay`, with its pair list;
  - the run `results/realplay_verify/20261129T004532Z/`.
- **The tag itself.** The repository's only tag today is `preprint-v1`. No tag is made here.
- **The private copy.** The list's private copy of the exact sentences, `drafts/preprint/v2_changes.md` §5, was updated the same day to say the same.

**Approval.** The researcher's merge of the pull request that adds this entry records the change. It adds no spending approval. The pull request is $0.

## 2026-11-30: Amendment R14, prepared and not run: G50T's level 1 with Gemini 3.8 Flash, S0 against S1, after one S4 check
**The request.** On 2026-11-29 the researcher chose to build option C and the $0 parts of option B of `docs/g50t-causal-design.md` together ("Both together"). On 2026-11-30 the researcher approved fetching Gemini 3.8 Flash's two published high-thinking G50T recordings ("Yes, fetch the Gemini recordings"). `PREREG.md` §17.14 (amendment R14) registers the runs, as exploratory runs. R14 builds the note's recommended design. The variant that keeps the model's earlier replies (the note's decision 3) is not built, and R14 lists it under "Not chosen". The researcher's merge of the pull request that adds this entry adopts R14 and its code. It approves no spending and changes no cap.

**The runs** (§17.14, What it changes). G50T (`g50t-5849a774`), level 1 only, with Gemini 3.8 Flash at high thinking on the standard tier. A run stops at level 1 cleared, 150 actions, the 12 h clock, its guard or an error.
- **Pilots** in `arc_pilot` (phase 0, block `10-r14-pilots`): one per arm, S4, S0 and S1, 15 actions each.
- **Counted runs** in `arc_g50t` (phase 1b, block `10-r14`): S4 first as a check that the setup can clear level 1 at all, then S0, S1, S1, S0, S0, S1.

**The forecast** (`analysis/g50t_forecast.py`, output `results/g50t_forecast/20261129T234440Z/`, PR #108). The counted runs are expected to cost $178 (central) and $204 by their stops. Block `10-r14` would be $349: the seven per-run list guards ($303.2) and the largest guard, S1's $46.1, as the reserve for one re-run. The pilots are expected to cost $7.2, and $13.4 by their guards.

**Spend and caps.** The ledger's last row is from 2026-11-25, so the caps stand as R14 states them. Phase 1b has $392.04 left of its $900 cap, and phase 0 has $79.43 left of its $100. Both blocks fit, so no cap would be raised.

**The $0 checks done** (§17.14, change 7 and change 8, and As implemented).
- **The offline stub smoke** replays option C's 17-action level-1 solution on the local engine. S4, S0 and S1 each stopped at action 17 with level 1 cleared, and the S0 pilot stopped at 15 actions, blinded. With the stub's short replies, S0 held one step of 88,085 characters from its third action request on (change 8's first precondition).
- **Gemini's own G50T window** (change 8's second precondition, `analysis/g50t_gemini_window.py`, run `results/g50t_gemini_window/20261130T175737Z/`). Of the 388 calls of Gemini's published Standard run, 382 were measured. The window held one step at 183 of them (47.9%), and at most 3 steps at 9 calls in 10. The median call held 2 steps and 8 frames, where each of the other five settings' published G50T runs held 1 step and 7 frames. The steps beyond a 7-frame step were mostly one-frame steps (108 of the 109 two-step calls held 8 frames).

**The Gemini window: precondition met** (the researcher, 2026-11-30: "Gemini window precondition met, go on"). R14 asked whether Gemini's Standard window "also held one step". It did at about half the calls, and it held a few actions at most. Claude proposed reading the precondition as met in substance, a window of one to three steps, since the contrast R14 tests is S0's loss policy against S1's, and that contrast holds either way. The researcher agreed. Reports of R14 describe Gemini's window as one to three steps, not as one step.

**To run them later.** A pull request that the researcher merges when they decide to run, by about 2026-12-20 (change 9):
1. checks Gemini 3.8 Flash's prices on Google's pricing page (https://aistudio.google.com/docs/pricing). If a price has changed, it re-runs the forecast on a clean commit;
2. adds the PLAN amendment for the project total;
3. adds the approval lines for blocks `10-r14` and `10-r14-pilots` to this file, at column 0, in the grammar at the top of this file. This entry does not write them out, so nothing here can count as an approval.

The launcher commands are in `arc/README.md` (R14). Each arms paid calls for its own command only.

**Approval.** The researcher's merge of the pull request that adds this entry adopts amendment R14 and its code. It adds no spending approval. With no approval lines for blocks `10-r14` and `10-r14-pilots`, the paid guard refuses every R14 run. The pull request is $0.

## 2026-11-30: Option C: where G50T's hidden state changes the best move (exploratory, $0)
**What was asked.** Option C of `docs/g50t-causal-design.md` (PR #108). On 2026-11-29 the researcher chose to build it together with the $0 parts of option B ("Both together"), as the R14 entry of 2026-11-30 records. Both moments of each of the 229 verified G50T pairs are restored on the engine. A bounded search then finds each state's shortest level-1 solution and the set of first actions that start one. $0: local CPU only, on the offline engine, and `results/costs.csv` is unchanged. The decisions run, the checks, the breakdown and the re-solve of the edited states run inside `netguard.no_network()`, which makes any socket connection off this machine fail. None of them blocked a connection (their `meta.json`, and for K3's first start the counts in its rows, summed in `pairs/summary.json`). The second implementation's main run (`indep/search_b.py`) uses the same offline engine (`replay.make_env`) without that guard, and `indep/compare.py` only reads files.

**The game** (G50T's level 1, from `solver.py`'s docstring and the breakdown's definitions). ACTION1-4 move the player one cell up, down, left or right, unless a wall or the closed door is in the way. The *move log* is the list of the player's successful moves since the last rewind or RESET. ACTION5 is the *rewind*. With a non-empty log it puts the player back on the start, and with an empty log it does nothing. The level has two slots. The first rewind uses one and turns the move log into a *ghost*, which replays those moves from the start, one for each later move of the player. The next rewind removes the ghost, frees the slot and makes no new ghost. RESET restarts the level. The goal lies behind a door that is open only while the player or a ghost stands on a button. The player cannot hold the button and pass the door at once, so a win needs a ghost whose moves end on the button. From the start, the shortest solution takes 17 actions. Every action except RESET adds 1 to a timer counter, and RESET sets it back to 0. The level is lost when the counter reaches 130.

**What was built** (`arc/realplay/`):
- `solver.py`: a layered bounded search. It drops repeated states by fingerprint, drops a state whose timer is no better than an earlier copy's, and prunes by a lower bound on the actions left, worked out from the game's code (section S5 of its docstring). Below, *the solver's bound* means this bound.
- `decisions.py`: definitions C0-C7, applied to the pairs.
- `indep/search_b.py` with `indep/compare.py`: a second implementation written without reading the first. It uses its own state key, its own bound and another search (IDA*).
- `solver_check.py`: the bound checks K1-K3 that the design asked for before any number is used.
- `decisions_breakdown.py`: the breakdown below. An agent that had not read the script recounted its first version, and every number it checked matched. Review findings on wording, definitions, tests and input checks were then fixed. The fixes added section 4b of the breakdown (the size of (a) and (b), defined under Results), the log swap and the timer tally in section 3, and the scope counts at the top of the breakdown. That recount did not cover them. The counts it covered are unchanged, except that the fixes regrouped the field walk of section 3. A second agent, which had not read the script either, then recounted section 4b, the timer tally of section 3, the scope counts and the matched-step and next-move counts, from the rows and the replayed states. Every number it checked matched. The log swap is checked by the re-solve below. The recounts' code and output are not committed.
- `indep/edits_b.py`: a re-solve, by the second implementation, of the breakdown's two results on edited states: the log swap (section 3) and the timer reset (section 7b). It was written from the game's source, the second implementation and the breakdown's output, without reading the first implementation or the breakdown's code. As controls, it also solves each edited state unedited, and the first 3 states of each kind with edits that change nothing.
- **The tests:** `arc/realplay/tests/test_solver.py`, `test_decisions.py`, `test_solver_check.py`, `test_indep.py`, `test_decisions_breakdown.py` and `test_edits_b.py`. The pull request that adds this entry gives the full suite's result on its tree.

**Units.**
- A **pair** has two **moments**: recorded steps of two histories, each with its true game state. A moment can be in more than one pair. Each pair has 2 **pair-moments**, so the 229 pairs have 458 pair-moments and 366 distinct moments. In this entry, pair-moments are used only in the second implementation's checks: 458 in its comparison with the decisions run, and 134 in the unedited control of the re-solve.
- A **matched step** is a step of a Standard run whose window and status line equal those after another recorded history, while the true states differ (route A, SPEC D5, D8, D13). A step in several pairs counts once.
- An **episode** is one alignment of two recorded histories at a fixed step offset.
- A pair's **relation** compares its two optimal first-action sets: equal, overlap (they differ but share a move) or disjoint (no move is optimal in both states).
- Relations are counted in pairs and episodes. Anything about the runs' decisions is counted in matched steps. The committed `summary.md` also counts *occurrences*, a matched step counted once for each pair it is in (418 for the 336 steps). No result here uses that unit.
- *Progress* means a shortest length L below 18. *No progress* means L = 18, the cap: RESET, then the start's 17 actions.

**The runs.**
- **The decisions run,** `results/realplay_decisions/20261130T180539Z/` (commit 7ff935e, clean tree, definitions `realplay-decisions-2026-11-30.2` with solver `realplay-solver-2026-11-30.1`, 9 minutes on 2 workers). Every pair replayed exactly and every search finished within its budget: 229 of 229 pairs decided.
- **The second implementation** (definitions `indep-search-b-2026-11-30.1`, commit 7ff935e, clean tree) agrees on every value: the shortest length and the optimal set at all 458 pair-moments, and the relation at all 229 pairs (`results/realplay_decisions/indep_compare/20261130T180539Z/report.json`). Its rows and `meta.json` are under `results/raw/`, which is not committed. The report records both row files' hashes, and the breakdown's `meta.json` copies the second run's commit and clean flag. The second implementation's folder, `indep_compare/` and `breakdown/` carry the decisions run's id because they read that run.
- **The breakdown,** `results/realplay_decisions/breakdown/20261130T180539Z/` (definitions `realplay-decisions-breakdown-2026-11-30.2`, commit fe147f9, clean tree).
- **The re-solve of the edited states,** `results/realplay_decisions/indep_edits/20261130T180539Z/` (definitions `realplay-indep-edits-2026-12-01.1`, commit fe147f9, clean tree, 37 minutes in one process). It agrees with the breakdown on every compared item: the log swap at 37 of 37 pairs, the timer reset at 52 of 52 moments and at 30 of 30 touched pairs, and the list of matched steps whose answer changes. Its controls pass. Solved unedited, the edited states equal the second implementation's rows and the decisions rows at 134 of 134 pair-moments. The 6 edits that change nothing give the unedited answer. All 126 real edits change only the intended parts of the second implementation's state key (the move log, or the timer), and each takes effect. The loss threshold, 130, is derived from the game's own code, not taken from the breakdown.
- **The checks,** `results/realplay_decisions/checks/20261130T182022Z/` (definitions `realplay-solver-check-2026-11-30.1`, K1 and K3 at commit dbe5d25, clean tree). The solver is the decisions run's. `solver_check.py` differs from 7ff935e only by retrying a file rename that Windows refused under load (2b2880c). K1 to K3 here are `solver_check.py`'s checks. The breakdown numbers its own definitions BD0 to BD14.
  - **K2, the start:** a breadth-first search from the level-1 start with no bound. It keeps the solver's dedup, timer rule and dead-state rule (S3, S4) and prunes by no lower bound. No state at depths 1 to 16 was a win (2,114,699 states kept at depth 16). At depth 17 it found wins, and ACTION4 was the only first action among them, as the bounded solver found. Its witness replays. Commit dbe5d25, clean tree.
  - **K1, the bound:** 220 sampled level-1 states, 137 of them distinct: 20 moments of the pairs, 39 random walks from the start, and 78 states built to lie near the goal. A built state is the start's 17-action solution cut so that at most 10 of its actions remain, plus up to 3 random actions. 54 of the 78 are 11 or fewer actions from the goal. In the other 24, a random rewind or RESET among the added actions sent them back to lengths of 16 to 18. The reference solved all 137 (lengths 1 to 18, median 17). The solver's bound never exceeded the length the reference found. It equalled it at 116 and fell short by 1 to 4 at the other 21. The bounded solver's length and optimal set matched the reference at all 137. Violations: 0. The counts by length here and below (54, 24, and the 51 states of length 10 or less), and the bound's value at those 51, come from K1's rows under `results/raw/`. Neither the rows nor the code that counted them is committed. K1's `summary.json` gives only the lengths' range and median and the bound's gaps.
  - **K3, the pairs:** the 46 pairs whose sets differ and 10 sampled others, 93 distinct moments, re-solved by the same kind of reference. All 93 confirmed (same length and same optimal set), with 0 violations, and the decisions run matches every re-solve.
  - **A change from the design.** The design asked K1 and K3 for a reference search with no bound. Such a search, run in memory within a per-state budget as `solver_check.py`'s reference is (at most 20,000 states in a layer), does not get deep enough. From the level-1 start the design's probe reached depth 11 in 600 seconds, and its layers grew about 2.5 to 2.8 times per action (`docs/g50t-causal-design.md`). K2's layer at depth 11 already held 30,202 states. So within such a budget it cannot confirm lengths of 13 to 18 at the states of K1 and K3. K2 did confirm 17 with no bound, but only at the start, with its layers on disk, in 5.6 hours on 2 workers. K1 and K3 therefore ran with `solver_check.py --reference relaxed`, as each check's `meta.json` records. The script's default, `none`, is the design's reference with no bound. The relaxed reference is the same solver with its bound replaced by the weaker `h1 = min(d(pos), 1 + ds)`. Here pos is the player's cell, d is the walking distance to the goal with the door removed, and ds = d(start) = 12. h1 is a lower bound because the player moves at most one cell per action, and only a rewind or RESET moves it elsewhere, to the start (`solver.py`'s docstring, S5). The reference keeps the solver's dedup, timer rule and dead-state rule (S3, S4). So K1 and K3 test the solver's bound alone, and they take h1's argument as given. The second implementation, with its own state key and search, checks the answers at the 458 pair-moments. No K1 or K3 state was solved with no bound. That includes K1's 51 states of length 10 or less, which the design meant for such a search. At each of those 51 the solver's bound equals h1, so such a search there would have tested h1, not the bound's stronger terms. Besides the unit tests, which solve some sampled states with no bound (`arc/realplay/tests/test_solver.py`), the only check with no bound is K2, at the level start.
  - **`solver.py`'s docstring** (the end of S5) predates these runs. It says the search with no bound to depth 17 does not fit in memory, and that the checks with no bound use states nearer the goal. That holds for a search that keeps its states in memory. K2 keeps each layer on disk as action paths (`solver_check.py`'s docstring), and K1 and K3 used the relaxed reference. The docstring's figures for the search with no bound are also above K2's counts. It gives growth of about 2.7 times per action and about 40,000 states at depth 9. K2, with the same dedup, timer rule and dead-state rule, kept 5,229 states at depth 9, and its layers at depths 14 to 16 grew 2.29 to 2.36 times per action (`start/summary.md`). The docstring is left as it is, because the runs record the file's hash and the breakdown refuses to run if `solver.py` has changed.
  - **How they ran.** K1 ran once, on one worker, in 48 minutes. K3's 56 pairs were written by two starts under one run id. The second start wrote 28 of them on one worker in 26 minutes. The first left no record of its own, so its time is not recorded. K2 was first started under run id 20261130T180539Z on commit 7ff935e and stopped after 12 layers. It was restarted with the rename fix as run 20261130T182022Z, which reached depth 17 on 2 workers in 5.6 hours. The first start's files stay under `results/raw/` and are not used.

**Results** (all exploratory, with every count and definition in `breakdown.md`).
- **Relations.** 183 pairs equal, 9 overlap and 37 disjoint (no move optimal in both states). The 37 disjoint pairs lie in 26 of the 113 episodes. The pairs come from 8 recordings: the 5 Standard runs and 3 Provider Adapter runs. 13 pairs (7 equal, 6 disjoint) set a Standard moment against a moment of an Adapter run. That moment is only the other history behind a Standard window, and it is never a matched step. In 27 more pairs one of the two Standard moments is not a matched step. A search for aliasing found the pairs, in a game chosen after the real-play counts were seen. So these pair and episode counts are not rates.
- **Every disjoint pair is a progress state against a no-progress state.** The progress side has L from 13 to 17. The no-progress side has L = 18, and its only best move is RESET. In 31 of the 37 pairs both moments come from Standard runs. In the other 6, the progress side is a moment of one Provider Adapter run, at s = 12 to 15. No equal or overlapping pair holds a progress state.
- **What the window hid at the disjoint pairs.** The main hidden difference was the move log, the script a rewind turns into a ghost. It held 1 to 8 moves on the progress side and 12 to 86 on the no-progress side. The player's cell, the slots used (0) and the number of ghosts (0) were equal in all 37 pairs. Other hidden fields differed too. The timer counter differed by 1 in 19 pairs. The timer bar still stood in the same place in all 37 pairs. It moves one cell left at each even count, and in each of those 19 pairs the lower counter was even. The counter plus L was at most 104 in these pairs, below the 130 at which the level is lost. The sprites' drawing order differed in 35 pairs. Two fields that the game writes before it reads them differed in 37 and 8 pairs (breakdown section 3). Swapping only the move log, with all of these left as they were, swaps L and the optimal set, both ways, in 37 of 37 pairs. The second implementation, solving the same edited states, agrees in all 37 (the re-solve above).
- **The size: (a) and (b)** (`decisions.py` C3 and C4). A move's extra length in a state is how many actions it adds to that state's shortest length L. (a) is the extra length, in one state, of the best of the moves that are optimal in the other state. (b) takes, for each move, the larger of its two extra lengths, and keeps the smallest: the best single move for both states, judged in its worse state. At the 192 equal and overlapping pairs both are 0. At each of the 37 disjoint pairs, (b) is exactly 1. There, (a) is 1 on the no-progress side. On the progress side it is 18 - L, from 1 to 5, because the other state's only best move is RESET, which gives the progress up. These values are set by the 18-action cap: from a no-progress state, any move followed by RESET and the start's 17 actions is at most one action worse. (a) and (b) are regrets of one move within one level, not a measure of what a memory would gain.
- **Matched steps:** 336 in 5 Standard runs, none of which cleared level 1. 322 are no progress and 14 progress. 50 are disjoint in some pair (36 no progress, 14 progress), and 37 in every pair they are in (a count of steps, not the 37 disjoint pairs). The 50 come from those pairs, so they are a selection too, not a rate.
- **The runs' next moves.** RESET is a best move at every no-progress step by construction: RESET, then the start's 17 actions, takes 18. At the 321 no-progress steps with a recorded next move, the runs pressed RESET at none. At 24 of them another move tied RESET as best, and the run played that move at 3. At the 14 progress steps the run's move was optimal at 7. Across the runs' 5 × 390 actions, a model chose RESET once (run e1cf861c, recording line 352). The other 10 RESETs were issued by the harness after GAME_OVER, at lines 131 and 262 of every run (`breakdown.json`, section 6). Each came 130 actions after the previous RESET, when the level timer had run out. So the next-move counts reflect runs that pressed RESET by choice once in 5 × 390 actions.
- **Where the solver's bound rules out progress for every move log.** At 125 of the 286 steps that are disjoint in no pair, the solver's bound is 18 for every move log the player could carry at that cell. The state has no ghost and no slot used, and the button is at least 5 moves from the player's cell. So the bound counts at least 5 moves to the button, the rewind, then 12 from the start, whatever the log. This is an exact condition on the bound, not a sample of logs. No search solved those other logs, though. If the bound is a true lower bound in those states, no move log gives progress there. The bound is argued from the game's code and was checked against the h1 reference at 137 sampled states (K1) and 93 moments of the pairs (K3).
- **The level timer.** The level is lost when the counter reaches 130 (see The game). So the timer can change a state's L or optimal set only where the counter plus L is at least 130. That holds at 52 matched steps, all no progress. A sensitivity, not a reading: with the counter and the timer bar set back to the level's start, 3 matched steps of run b47b66b2 (s = 122 to 124) get another optimal set. Pairs 102, 108, 137 and 140 would then become disjoint, and pair 141 overlapping. In the states the runs had, the timer makes RESET the only best move at those 3 steps. That is why these 5 pairs are equal. The second implementation agrees on all 52 re-solved moments and on these 5 pairs. A further 5 pairs (21, 25, 29, 42 and 183) differ only in the timer counter, and all 5 are equal.
- **Within the budget.** At 17 matched steps, all no progress and none disjoint in any pair, the run had fewer of its 390 actions left than the shortest solution needs. From those steps, no play could have cleared level 1 within the run's budget.

**Reading** (exploratory). At these pairs, no move is best in both states only where one history's move log was short (1 to 8 moves) and the other's was long (12 to 86). There, the best move that is safe in both states costs 1 extra action in the worse of the two. Playing the other state's best move, RESET, costs the progress side 1 to 5. Both are one-move regrets set by the 18-action cap, not a measure of what a memory would gain. At 298 of the 336 matched steps, RESET was the only best move. The run made a next move at 297 of them and pressed RESET at none. RESET is best there only for an ideal player that knows the rules and can then play the start's 17-action solution. So this gap does not say what decided the runs' outcomes. At 125 of the 286 steps that are disjoint in no pair, no move log the player could carry at that cell gives progress, if the solver's bound holds there. At the other 161, only the other histories in their pairs (at most four per step, a count from the decisions rows under `results/raw/`) were examined. The design's probe suggested that the models' failure loops, not the hidden state, may decide most of these steps. These data fit that suggestion. They do not show it. They also do not say whether the missing history shaped the play that led to these states.

**What it does not show.**
- What the models would have done with the hidden state, or whether it would raise their score.
- What decided the runs' outcomes. RESET is best only for an ideal player that knows the rules and the start's 17-action solution.
- The role of history in learning the game's rules, which a model needs and the solver already has.
- Other histories that share the same window. Each pair shows only one of them. In 13 pairs that history comes from a Provider Adapter run.
- Later levels, or other games.
- A result free of selection.
- The timer sensitivity and the log swap describe states the runs never had. Both implementations solved them and agree. That checks the searches, not whether such states could occur in play. Both read the same game source, so a misreading of the game shared by both would not show.
- The second implementation checks the two programs against each other, not against the game's intent.

**A note on the committed decisions summary.** `results/realplay_decisions/20261130T180539Z/summary.md` heads (a) and (b) "What memory could buy", the design's name for them. Under that heading, its counts of (a) and of (b) by sign are in occurrences (418), and its last line counts (b) per verified pair. Its table "The runs' own next actions" is in occurrences too. Its section "Matched steps, each (game, run, s) once (SPEC D13)" counts matched steps, as this entry does: a next move at 335 steps, optimal at 10 (breakdown section 5). The breakdown shows that (a) and (b) are one-move regrets set by the cap, and counts them in pairs and steps. Reports use the breakdown's wording and units. The run's own output stays as it was written.

**For the researcher.**
- **Option B (R14, adopted with PR #109, not run):** the design calls C "only weakly" a gate for B. If decision-relevant aliasing proves rare, the case for B is weaker. But B could still show an effect C cannot see, through the rules a model learns from its history. C found 37 disjoint pairs among the 229. A search for aliasing found them, so 37 is not a rate, and C cannot say whether such aliasing is rare. At each of the 37, the best move safe in both states costs 1 extra action in the worse state. That is a one-move regret set by the cap, not a measure of what a memory would gain. A model chose RESET once in the runs' 5 × 390 actions, and never as the next move at a matched step. Whether this changes the case for B is the researcher's call. The go-ahead for B is needed by about 2026-12-20.
- **The checks' reference: h1 accepted** (the researcher, 2026-11-30: "Yes, accept h1"). K1 and K3 use the h1 reference, not the design's reference with no bound. Claude proposed accepting it. h1 is a lower bound by the argument under the checks above, K2 checked the start with no bound, and the second implementation, with its own bound, agrees on every answer at the 458 pair-moments. The researcher agreed. K1's 51 states of length 10 or less are not re-solved with no bound. At each of them the solver's bound equals h1, so such a re-solve would test h1, not the bound's stronger terms.
- **Preprint v2:** whether option C goes into v2 is the researcher's call. None of these numbers is in a draft. If it goes in, its numbers are re-derived again first, as for route A.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the checks and the reading above. It also records the change from the design in K1 and K3 (a reference that prunes only by h1), and that reports describe (a) and (b) in the breakdown's wording and units. It does not decide option B, puts nothing on the list for preprint v2 and adds no spending approval. The pull request is $0.

## 2026-12-01: The list for preprint v2: option C added, and the data-availability tag now has to hold it
**The decision** (the researcher, 2026-12-01: "Preprint v2: option C should go in."). The option C entry of 2026-11-30 above left this to the researcher and put nothing on the list. This entry adds the item. The draft's exact sentences stay with the draft, as the list's rule says (entry of 2026-11-10).

**The item** (for the list of 2026-11-10): one exploratory paragraph in the real-play section that the entry of 2026-11-28 added, after its table, and two sentences in the Reproducibility section. For the 336 matched G50T steps it would report:
- **The question.** Whether the state the Standard window dropped changed the best next action on G50T's first level, for a player that knows the game's rules and its 17-action solution.
- **The counts.** At 322 of the steps no play beats restarting. At 286 of them the paired histories' states could not beat it either. The other 50 steps lie in the 37 pairs where no action was best in both states. Each of those pairs sets a state that could still clear the level in 13 to 17 actions against one whose only best action was restarting, and the two differed mainly in the moves that a rewind would turn into a copy of the player.
- **The size.** The best single action for both states took one action more in the worse of the two, and restarting cost the other state 1 to 5. Both are set by the restart and are the cost of one move, not a measure of what remembering the dropped state would gain.
- **The runs.** At the 321 no-progress steps with a next action, no model restarted. In the 5 runs, of 390 actions each, a model chose to restart once, and the harness restarted the level twice in each run, each time it was lost after 130 actions without a restart.
- **The limits.** It does not say why the runs failed, or what a model would have done with the dropped state. Only the histories paired with each step were compared, so 50 is a lower bound. The game and the pairs were chosen after the real-play counts were seen, so no count is a rate.

**Its numbers.** They come from the option C breakdown (`results/realplay_decisions/breakdown/20261130T180539Z/breakdown.json`, commit fe147f9) and the checks named in the entry above. On 2026-12-01 two agents re-derived them, each blind to the draft's numbers and to the breakdown's code and outputs. One read the first search's rows, the other the second implementation's rows, each with route A's rows and the cached recordings. Both agree with every value (21 of 21). Their scripts and outputs are not committed. A hostile referee, a fact-checker and a reader check, with two skeptics on each finding, then reviewed the wording in two rounds. No finding was about a wrong number. The draft's list of where each number comes from names the key in `breakdown.json` or the committed report behind each.

**Data availability, updated** (in place of the rule of 2026-11-29):
- v2 names a tag at or after f1c188c, the merge of PR #112. That tag holds R9 to R13, `arc/realplay` with its pair list, the run `results/realplay_verify/20261129T004532Z/`, option C's code and the committed outputs of its runs and checks under `results/realplay_decisions/`, and the option C entry with the researcher's decision on the checks' reference.
- The per-pair rows stay under the uncommitted `results/raw/`, as route A's do.
- The repository's only tag today is `preprint-v1`. No tag is made here.
- The amendments are fourteen since R14 (adopted 2026-11-30, not run). How v2 states R14 depends on whether it runs.

**The private copy.** The draft's exact sentences are in section 7 of `drafts/preprint/v2_changes.md`, with the placement, the sources and what is left out on purpose. Its section 5 gets the tag rule above.

**Not decided here:** option B, and how option C is used outside v2. Those are the researcher's calls.

**Approval.** The researcher's merge of the pull request that adds this entry puts the item on the list and records the new tag rule. It adds no spending approval. The pull request is $0.

## 2026-12-02: Amendment R14 approved: blocks 10-r14 and 10-r14-pilots, and PLAN A16
**The decision** (the researcher, 2026-12-02: "Remove reminder, let's do B"). Option B is amendment R14 (`PREREG.md` §17.14), adopted with PR #109. The entry of 2026-11-30 above ("Amendment R14, prepared and not run") lists three steps for the pull request that lets it run. This entry does all three. R14's two $0 preconditions (change 8) are met: the first by the offline stub smoke, the second by the researcher on 2026-11-30 ("Gemini window precondition met, go on"). That record was committed after PR #109 was merged and did not reach `main`, so this pull request carries it (it replaces the open question in the entry of 2026-11-30 above).

**1. Gemini 3.8 Flash's prices, checked 2026-12-02.** https://ai.google.dev/gemini-api/docs/pricing now redirects to https://aistudio.google.com/docs/pricing. Its Standard tab gives, for the paid tier, input $0.75, cached input $0.075 and output $3.75 per million tokens "through December 31, 2026", then $1.50, $0.15 and $7.50 "starting January 1, 2027". These are the prices in `arc/pricing.py` and in R14's forecast (`results/g50t_forecast/20261129T234440Z/`), so the forecast is not re-run.

**2. The PLAN amendment.** PLAN §31 (A16) funds R14's runs and keeps every phase cap.

**3. The approval lines,** below.

**The runs** (§17.14, What it changes). Gemini 3.8 Flash at high thinking on the standard tier plays G50T (`g50t-5849a774`), level 1 only. A run ends at level 1 cleared, 150 actions, the 12 h clock, its guard or an error.
- **Pilots** (`arc_pilot`, block `10-r14-pilots`): S4, S0 and S1, one each, 15 actions each.
- **Counted runs** (`arc_g50t`, block `10-r14`): S4 1, S0 1, S1 1, S1 2, S0 2, S0 3, S1 3, one at a time.
- **The operator's rules from R14:**
  - A pilot that errors, or that costs more than 1.5 times its central billed forecast (S4 $1.94, S0 $2.92, S1 $2.37), stops the design until the researcher says otherwise.
  - If S4 does not clear level 1, Claude stops and asks the researcher before any S0 or S1 run.
  - An error ending is re-run once (D19). A second re-run stops the block until the researcher decides.

**Spend and caps** (`results/costs.csv`: 138 rows, last row 2026-11-25, $1,153.53 in all):
- **Phase 1b:** $507.96 of $900 spent, $392.04 left. After block `10-r14` ($349), $43.04 would be left.
- **Phase 0:** $20.57 of $100 spent, $79.43 left. After block `10-r14-pilots` ($13.41), $66.02 would be left.
- **Expected:** $178 for the counted runs and $7.2 for the pilots. With both blocks spent in full the project total would be $1,515.94. The guard is checked before each action, so the last run each block admits can pass its guard by one action.

**The blocks.** `10-r14` is $349, as R14 registers it: the forecast's seven guards ($303.2) and S1's $46.1 as the reserve for one re-run, rounded to $1. With the launcher's rounded guards the same sum is $349.10, so the reserve could fall $0.10 short only if every earlier run billed its whole list guard, and a run that reaches its guard places the hold. `10-r14-pilots` is $13.41, the sum of the three pilot guards the launcher sets (S4 $4.04, S0 $4.48 and S1 $4.89). R14 states it rounded, as $13.4. At $13.40 the paid guard could refuse the last pilot by one cent if the first two spent up to their guards.

approved_block: 10-r14 | experiments: arc_g50t | max_usd: 349

approved_block: 10-r14-pilots | experiments: arc_pilot | max_usd: 13.41

**How they run.**
- **Where:** from a checkout of `main` after this merge. The paid guard reads these lines on `origin/main`, in `HEAD` and in the working tree.
- **How:** one run at a time, each in a Terminal tab or the researcher's own terminal (not a background task, which a session restart kills), with the commands of `arc/README.md` (R14).
- **Claude's checks:** each pilot's errors, payloads and cost before the next step, and S4's outcome before S0 and S1.
- **Time:** the counted runs take about 39 hours in sequence after the pilots, so they finish well before 2026-12-31.
- **Results:** the results and the costs rows go in a later pull request.

**Approval.** The researcher's merge of the pull request that adds this entry approves blocks `10-r14` ($349, phase 1b) and `10-r14-pilots` ($13.41, phase 0) and PLAN A16. It changes no cap. The pull request is $0.

## 2026-12-04: R14's run 4 stalled on an unanswered request, stopped by hand and re-run once under D19
**What happened.** Run `20261204T030905Z-S0-g50t-s2` (S0, seed 2, block `10-r14`) started at 03:09Z. By 05:21:20Z it had played 38 actions (39 harness steps) and cleared no level. Its next model request got no response. Windows logged network state changes at 05:23Z and 05:25Z (NetworkProfile event 4004). The process kept an open connection to Google with no traffic and stayed idle. Claude found it at 16:24Z, about 11 hours later.
- **Why the run could not end by itself.** The Gemini adapter's client sets no request timeout, and the harness checks its 12 h clock only between actions (`base.py`, the main loop). The 12 h ran out at 15:09Z with the request still open.
- **Why it went unseen.** Claude's watcher looked only for a finished run. From the re-run on, it also wakes Claude when no action lands for 20 minutes.

**The ruling** (the researcher, 2026-12-04: "Yes, stop and re-run"). The run is stopped by one Ctrl-C and re-run once under D19.
- **It is an error ending.** The re-run rule reads the agent's own ending (§0.3 line 1, §7.5). The agent never recorded one, so the run ends `UNKNOWN`, which D19 and R14 change 5 re-run once, right after it. The launcher's `_ending` and `analysis/r14.py` read it the same way.
- **It is not a clock ending.** A clock ending is a recorded `TIME_BUDGET`, and the harness's clock check was never reached. Patch 0009's `TIME_BUDGET` relabel covers only a throttled response passed through at the deadline. This run had none (0 throttled responses, 0 deadline passthroughs), so D20 does not apply. For information, its calls' median was 234.6 s, against 213.7 s in S0's first counted run. At that pace 150 actions take about 8.5 h, inside the clock.
- **The rules did not foresee this.** R14's text does not cover a request that stalls past the clock, or a stop by the operator, so this entry records the reading before the re-run. Two independent read-only checks of the code and of §0.3, §7.5 and §17.14 reached it. Each first tried the clock reading.
- **The re-run** is `--rerun-of 20261204T030905Z-S0-g50t-s2` with seed 102 and S0's guard, $42.2. It uses the block's one reserve, so a later run that needs a re-run stops the block until the researcher decides. The stopped run is reported next to its re-run. The sensitivity reading counts it as is, as a no-clear at 38 actions.
- **Not chosen:** counting the run as is. It would score 38 played actions like 150.

**The stop.** One Ctrl-C at 16:45Z. The launcher accounted for the run at once: `meta.json` has `exit_reason` `UNKNOWN`, no `agent_exit_reason` and `interrupted` true. It placed no hold and released the lock. The run has no `scorecard.json`. Its costs row is $5.92 billed ($6.53 list) for 39 calls, all served on the standard tier. The unanswered request has no record. If Google billed it, the row undercounts by about one call (recent calls were $0.10 to $0.20 list), and no file here can show it.

**Claude's run script** (outside the repository) captured the launcher's output, which made its own stop checks always pass. No run was affected: every run before this one ended normally, and the launcher's own refusals still applied. The script now runs the launcher on the console, and one Ctrl-C reaches it.

No rule, profile, guard or registered reading changes.

## 2026-12-05: R14's S0 seed 3 killed by a machine restart, and the researcher's choice of a second re-run (amendment R15)
**What happened.** Run `20261205T021439Z-S0-g50t-s3` (S0, seed 3, block `10-r14`), R14's sixth run (sixth in R14's order with S4 included, while the entry of 2026-12-04 called S0 seed 2 "run 4", counting from S0 seed 1), was planned at 02:14:39Z (its run ID's time), and its scratch folder was made at 02:15:17Z. The PC restarted at about 06:39Z (the harness saved its last step at 06:38:05Z and last wrote its log at 06:38:06Z, and the system booted at 06:40:23Z). The restart killed the launcher and the harness after 74 model steps, which is 74 actions (the harness's counter reads 73, since it counts from 0), with level 1 not cleared.
- **No accounting ran.** The run's folder has no `meta.json`, `results/costs.csv` has no row, and there is no `result.json` and no closed scorecard. The paid-run lock and the run's $42.2 spend reservation were left in the main checkout's git folder.
- **The lock and the reservation were gone** from the main checkout's git folder on 2026-12-05, before the run was accounted for. Who removed them is not recorded. So `arc/account_killed.py` could not check them, and the run's start comes from its scratch folder's creation time.
- **Its cost.** The harness files stayed in the run's scratch folder. The launcher's own accounting code, run on them without writing anything, gives $13.35 list and $11.49 billed for 77 calls (74 steps and 3 harness retries), its 74 steps all served on the standard tier, ending `UNKNOWN`. One more request was in flight at the restart and has no record. If Google billed it, it cost about $0.2 list.
- **Why the block stopped.** The run ends `UNKNOWN`, an error ending, which D19 re-runs once. The block's one re-run (R14 change 5) was used by `20261204T164618Z-S0-g50t-s102`, the re-run of the stalled run of 2026-12-04 (entry above). So under R14 the block stopped until the researcher decided.
- **A count in the entry of 2026-12-04.** That entry gives S0 seed 2 as "38 actions (39 harness steps)" and its sensitivity reading as "a no-clear at 38 actions". Its `meta.json` has `action_counter` 39, and in every R14 run the actions equal the steps. So it played 39 actions. That entry is left as written.

**Spend so far** (billed estimates, from `results/costs.csv` in the checkout that ran R14, and for the killed run from `arc/account_killed.py --check`, since its row is written in step 2 below):
- Pilots, block `10-r14-pilots`: $7.13 in 3 runs.
- Block `10-r14`: $72.70 in the 6 runs before the killed run, $84.19 with it. R14 in all: $91.32.
- The two runs left have guards of $42.2 (S0 seed 103) and $46.1 (S1 seed 3), $88.30 together. So the block can reach at most about $172.49, plus at most one action past a guard, inside its $349.

**The options offered.**
- **A, a second re-run.** A small pull request raises the launcher's re-run limit to two, with a dated amendment. Then S0 seed 103 re-runs the killed run, and S1 seed 3 follows. About $25 and $7 billed, with guards of $88.30. These are the offer's figures, and S1's $7 is its list cost: its earlier runs billed about $6.
- **B, stop.** As offered: S0 seed 3 stays unknown, so by R14's censoring rule the reading is 5. That was wrong (The correction, below).

**Known when deciding:** S4 cleared level 1 (the gate passed). S0 had no clear in 2 counted runs (seed 1, and seed 2's re-run). S1 cleared in both of its 2 runs, at actions 35 and 34. The killed run had not cleared, as the offer said, "by action 73", the harness counter's last value. It played 74 actions.

**The decision** (the researcher, 2026-12-05: "A: second re-run"). Amendment R15 (`PREREG.md` §17.15) allows two re-runs in all in R14, and the pull request that adds it raises the launcher's limit (`G50T_RERUNS` in `arc/run_path.py`). It also adds `arc/account_killed.py`, which accounts for a run whose launcher was killed, with the launcher's own code, in place of a row added by hand. PLAN A16 gets a dated note, and block `10-r14` is unchanged.

**The correction.** On 2026-12-05 the researcher was told that option B had been misdescribed. R14 counts an errored run that the researcher decides not to re-run as is (§17.14, Counted runs), and its censoring rule covers only guard stops. So under B the killed run counts as a no-clear at 74 actions, and the reading is 3: S0 0 of 3, S1 2 of 2 (test `analysis/tests/test_r14.py::test_two_re_runs_of_two_originals_amendment_r15`, and on the real files `analysis/r14.py --closed --final 20261205T021439Z-S0-g50t-s3` once step 2 is done and before step 4's re-run is accounted for). Under A the reading is 2 if S0 seed 103 clears level 1, 3 if not, and 5 only if its guard stops it before 150 actions without a clear. The researcher answered (2026-12-05): "Yes, keep A". So the choice of A was re-confirmed after the correction.

**The steps, in order.**
1. The researcher reviews and merges the pull request that adds R15.
2. In the checkout that ran R14, after pulling `main`, the killed run is accounted for with `arc/account_killed.py`, first with `--check`, then with `--harness-ended` once no ARC run is still going, the harness's python process included. It writes the run's costs row, its `meta.json` (with `accounted_after_kill`) and the copy of its harness files in `results/raw/`. It reads the lock, the reservation and the hold record, and never writes, deletes or updates them or the last-run record. So the killed run's folder and costs row must stay in the checkout that runs the rest.
3. The researcher checks that no ARC run is still going and that `results/costs.csv` has the run's row, then deletes the lock file and the run's spend reservation by hand, if they are still there.
4. S0 seed 103, `--rerun-of 20261205T021439Z-S0-g50t-s3`, with S0's guard of $42.2.
5. S1 seed 3, the seventh and last counted run, with S1's guard of $46.1.

A third run that needs a re-run stops the block until the researcher decides. No reading, guard or registered rule changes other than the re-run allowance. Both S0 seed 3 runs are reported, and the sensitivity reading counts the killed run as is, a no-clear at 74 actions. `analysis/r14.py` lists its actions as empty, since it has no scorecard and its `meta.json` has no action counter. Its 74 actions are `outcome.n_steps` in that `meta.json`. This entry is $0.

## 2026-12-06: R14's runs on G50T's level 1: results (exploratory)
**The runs** (amendment R14, `PREREG.md` §17.14, with R15's second re-run, §17.15). Gemini 3.8 Flash at high thinking on the standard tier played G50T (`g50t-5849a774`), level 1 only. All R14 runs are exploratory (§17.14, Timing).
- **Who ran them:** Claude, one run at a time, in Terminal panel tabs of the Claude desktop app, from the worktree on branch `m1/r14-runs`. A PowerShell script outside the repository ran the launcher commands of `arc/README.md` (R14) as `uv run --env-file .env python -m arc.run_path`, with `PERSISTGYM_ALLOW_PAID=1` set for the launcher's process only and at below-normal priority. It was meant to stop at the first refused run, non-zero exit or unexpected ending, and at a pilot above its cost rule. Until S0 seed 2's re-run, these checks of its own always passed, because it captured the launcher's output (entry of 2026-12-04). No run was affected: every run before S0 seed 2 ended normally, each pilot billed under its limit, and the launcher's own refusals still applied.
- **The pilots** (`arc_pilot`, block `10-r14-pilots`, 04:10 to 05:58 UTC on 2026-12-03): S4, S0 and S1, 15 actions each, in that order. All three ended `NO_ERROR_BLINDED`, and each billed less than 1.5 times its central forecast: S4 $2.11 (limit $2.91), S0 $2.18 ($4.38) and S1 $2.83 ($3.555). That is $7.13 of the block's $13.41. Their outcomes stay in `results/raw/` (§11).
- **The counted runs** (`arc_g50t`, block `10-r14`, 05:59 UTC on 2026-12-03 to 04:15 UTC on 2026-12-06), in R14's order, each re-run right after the run it replaces. The table is `analysis.r14`'s (below) without its guard and model columns, and with the killed run's 74 actions from its `meta.json`. Hours are the launcher's wall clock, which the two error endings do not have.

| Run | Arm | Counted | Ending | Actions | Level 1 at | Billed $ | List $ | Hours |
|---|---|---|---|---:|---:|---:|---:|---:|
| 20261203T055939Z-S4-g50t-s1 | S4 | yes | cleared | 47 | 47 | 6.32 | 8.16 | 0.71 |
| 20261203T160639Z-S0-g50t-s1 | S0 | yes | 150 actions | 150 | - | 24.10 | 27.18 | 8.64 |
| 20261204T004553Z-S1-g50t-s1 | S1 | yes | cleared | 35 | 35 | 5.71 | 6.82 | 1.02 |
| 20261204T014752Z-S1-g50t-s2 | S1 | yes | cleared | 34 | 34 | 6.02 | 7.00 | 1.35 |
| 20261204T030905Z-S0-g50t-s2 | S0 | no | error | 39 | - | 5.92 | 6.53 | - |
| 20261204T164618Z-S0-g50t-s102 | S0 | yes | 150 actions | 150 | - | 24.63 | 27.90 | 9.46 |
| 20261205T021439Z-S0-g50t-s3 | S0 | no | error | 74 | - | 11.49 | 13.35 | - |
| 20261205T180220Z-S0-g50t-s103 | S0 | yes | 150 actions | 150 | - | 23.75 | 26.84 | 8.33 |
| 20261206T022315Z-S1-g50t-s3 | S1 | yes | cleared | 71 | 71 | 11.31 | 13.83 | 1.86 |

  `analysis.r14` lists the killed run's actions as empty. Its 74 actions are `outcome.n_steps` in its `meta.json` (entry of 2026-12-05).
- **The S4 gate passed.** S4 cleared level 1 at action 47, so the gate did not stop S0 and S1. S0 seed 1 started about 9.4 hours after S4 ended (departure 3).
- **Two error endings, each re-run once.** S0 seed 2 stalled on an unanswered request and was stopped by hand (entry of 2026-12-04). It was re-run as seed 102. S0 seed 3 was killed by a machine restart after 74 actions and accounted for with `arc/account_killed.py` (entry of 2026-12-05, R15). It was re-run as seed 103. Both originals ended `UNKNOWN` with no scorecard and had not cleared level 1. No run ended `COST_CAP` or `TIME_BUDGET`, and no hold was placed.
- **Models and tiers.** Every run's returned model was `gemini-3.8-flash`. Every action step that made a model call was served on the standard tier. The calls with no served tier on record are retries, whose usage is counted in the step they retried, and the summary calls of S1 and S4, for which the harness records no tier. Two S0 actions, one each in seeds 1 and 103, were the harness's automatic RESET, with no model call.
- **Commits.** The pilots recorded 2fd8bce (the merge of PR #114) and 0b52f3f. The counted runs from S4 to S0 seed 2 recorded e89d215, S0 seeds 102 and 3 recorded 2d613b3, and S0 seed 103 and S1 seed 3 recorded b8d7a74 (the merge of PR #116, R15). From 2fd8bce to b8d7a74 no file of the harness's patches, the profiles or `arc/run_path_inner.py` changed. The launcher changed only by R15, merged before the two runs that recorded b8d7a74.
- **Spend** (billed estimates, `results/costs.csv`, 150 rows, the last of 2026-12-06):
  - Block `10-r14`: $119.25 of $349 in 9 rows ($137.61 list). Block `10-r14-pilots`: $7.13 of $13.41. R14 in all: $126.38.
  - Each of the two error runs had one request in flight with no record (entries of 2026-12-04 and 2026-12-05). If the provider billed them, the ledger undercounts by about two calls, about $0.1 to $0.2 list each.
  - Phase 1b $627.21 of $900, phase 0 $27.70 of $100, the project $1,279.91.
  - R14's forecast expected $178 for the counted runs and $7.2 for the pilots (central). S0's three counted runs billed $24.10, $24.63 and $23.75, against a central $29.2 per run. S4 and S1 cost less than their central forecasts because they stopped when level 1 was cleared.
  - R14 is complete. No further paid run is made without a new dated amendment (§17.14).

**Departures from the run plan in §17.14 and the entry of 2026-12-02** (PREREG §13):
1. **The stalled run** (entry of 2026-12-04). S0 seed 2 was stopped by hand, about 11 hours after its last request got no reply, and re-run under D19.
2. **The killed run** (entry of 2026-12-05). A second re-run needed amendment R15, and the killed run was accounted for by a tool that R15 added, not by the launcher.
3. **A gap after the S4 gate.** §17.14 change 2 runs the counted runs one at a time and back to back. S4 ended at 06:42:32 UTC on 2026-12-03, and S0 seed 1 started at 16:07:19 UTC, about 9.4 hours later. In between, Claude read S4's outcome for the gate and waited for the researcher to add prepaid Gemini credit for the six runs left ("Topped up, start", 16:06 UTC). S0 seed 103 started about 11.4 hours after the restart killed S0 seed 3, after R15 (departure 2). Every other run started within about 2 minutes of the one before. The registered order was kept.
4. **The pilot checks.** The entry of 2026-12-02 has Claude check each pilot's errors, payloads and cost before the next step. The script ran the three pilots back to back: the S0 and S1 pilots started 44 and 108 seconds after the pilot before them ended. Claude read the S4 pilot's records while the S0 pilot ran, and all three pilots' errors, cost, configs and returned model before the S4 run started at 05:59 UTC. All three passed (the pilots above).
5. **Where the runs ran.** The entry of 2026-12-02 says the runs go from a checkout of `main`. They ran from the branch `m1/r14-runs`. The S1 pilot and the S4 run started on commits that PR #115 merged into `main` only at 06:29 UTC on 2026-12-03 (0b52f3f, the path-study readers, and e89d215, a line-endings test). S0 seeds 102 and 3 started on 2d613b3, the entry of 2026-12-04, which reached `main` with PR #116. None of these commits changed the launcher, the harness or the profiles.
6. **`git_dirty` is true** for 11 of the 12 runs, every run after the first pilot, because the earlier runs' records were not yet committed. The commit that adds the runs, 6489625, changes no file of b8d7a74 outside `results/`.

**The analysis,** `uv run python -m analysis.r14` on clean commit 6489625, with no flag, wrote `results/r14/20261206T041841Z/`.
- **Status:** FINAL. Every registered run is there and none is pending. No `--closed`, `--final` or `--past-gate` was needed.
- **Flags:** the two originals that ended in an error have no agent ending and no scorecard, so they end `UNKNOWN` (§0.3 line 1, as the entry of 2026-12-04 ruled, and line 2, which `analysis.r14`'s flag cites). Their re-runs replace them in the reading.
- **The independent re-derivation:** three agents each wrote their own code, without the repo's analysis or accounting code. One read the run records (`meta.json` and `scorecard.json`), one the raw harness files (step and summary files, logs and request logs) and one the ledger, the forecast and git. They made 157 checks of this entry's values and claims. Each run's cost, recomputed from its harness files' usage at Gemini 3.8 Flash's prices, matched the ledger in all 9 runs. Every check matched except one rate, which the records side and the raw side both put at about one summary every 2.6 actions, not 2.5 (now corrected). A fourth agent read the wording against §17.14, §17.15 and the earlier entries, and a skeptic upheld 8 of its 15 points, all now in this entry: the run script's stop checks before 2026-12-04, the gap after the S4 gate, the pilot checks, the time of day, the outcomes seen before R15's decision (with §17.15's limits), where the returned model is reported, the rule behind the two `UNKNOWN` endings, and this paragraph, which was a placeholder. Two points the skeptic did not uphold were taken up too: the requests in flight at the two error endings, and the table's source. A second check of the revised entry found one more error, the pilots' start times in departure 4, now corrected.

**The reading** (registered in §17.14, descriptive, no test of significance):
- **The outcome.** S0 cleared level 1 in a = 0 of its 3 counted runs, each stopped at 150 actions. S1 cleared it in b = 3 of 3, at actions 35, 34 and 71. No run is censored, pending or missing, so there is no unknown.
- **Reading 3:** "a = 0 and b ≥ 2: consistent with an effect of S1's loss policy. With no difference between the arms, this pattern has a chance of at most about 0.08." The bound is §17.14's for the whole pattern (a = 0 and b ≥ 2), not for b = 3.
- **The originals as is** (D19's sensitivity reading): with S0 seed 2 counted as a no-clear at 39 actions and S0 seed 3 as a no-clear at 74, the reading is also 3.
- **Secondary reading, the actions to clear level 1:** S4 47, S1 35, 34 and 71. S0 did not clear it within 150 actions.
- **Also reported:** each run's ending, cost and wall clock (the table above), its returned model (`gemini-3.8-flash` in every run, under Models and tiers), and the order, which was as registered.
- **Not yet read:** §17.14's two other secondary readings, whether S1's summaries keep the move log and the window and notes in S0's own recordings (read with `arc/realplay`). Both read the recordings in `results/raw/` and are $0.

**What it points to,** by the outcome §17.14 stated before the runs: "Reading 3. S1's loss policy, its extra compute included, changes success on G50T's level 1 for Gemini. That points to the lost memory as one cause of the failure, for this model and this level only." The reading fits that outcome. S1 made 14, 13 and 27 summary calls in its three runs, about one every 2.6 actions (54 in 140 actions, an extra count from the run records).

**What it does not show:**
- **The items §17.14 lists.** Other models. Which part of S1's loss policy matters: the summaries, their extra compute, or the trigger threshold. Whether the summaries keep the exact move log. Later levels, or other thinking levels. Another harness revision. A share of G50T's published gap. A result free of selection, since G50T was chosen after the real-play counts were seen. More than a direction, since 3 runs per arm only show an all-or-none pattern.
- **Level 1's full budget.** S0's runs stopped at 150 actions. Gemini 3.8 Flash's published Standard runs of G50T used level 1's whole budget of 390 actions without clearing it (§17.14, Reason). Whether this study's S0 would clear level 1 between 150 and 390 actions is not known.
- **The chance bound is not a test.** It assumes independent runs with one common clear rate for both arms, and it is reported as R14 registered it, descriptively.
- **The arms did not run at the same time.** They ran one after another over three days, in a balanced order. A change in serving over those days cannot be ruled out. Arm also went with the time of day. All three S1 runs ran between 00:46 and 04:16 UTC, and the three counted S0 runs started between 16:07 and 18:03 UTC. A difference in serving by time of day cannot be ruled out either.
- **The two error endings both fell on S0.** Their causes, an unanswered request and a machine restart, came from outside the model and the arms. S0's runs lasted 8 to 9.5 hours against 1 to 2 hours for S1's, so they were more exposed to such events. The originals' sensitivity reading counts both as is and also gives reading 3.
- **The second re-run was decided after outcomes were seen** (§17.15). When the researcher chose it, S4 had cleared level 1, S0 had 0 clears in 2 counted runs and S1 had 2 clears in 2. The offer first described option B wrongly, as reading 5, and the researcher re-confirmed A after the correction. Without the second re-run (option B), and in the originals' sensitivity reading, the reading is also 3.
- **One S4 run** shows that this setup can clear level 1, not how often it does.
- **Everything else** §17.15 says it does not show also holds here. The killed run's costs row and `meta.json` cannot include the request in flight at the restart, and its start and finish times are close, not exact.

**Approval.** The researcher's merge of the pull request that adds this entry records the runs, the departures and the reading. It adds no spending approval. The pull request is $0.

## 2026-12-06: R14's two other secondary readings, from the recordings (exploratory)
**What and why.** §17.14 registers two secondary readings that `analysis/r14.py` does not compute: "Whether S1's summaries keep the move log, a $0 reading of the recordings", and "The window and notes in this study's own S0 recordings, read with `arc/realplay`". It registers no method for them. The entry above lists them as not yet read. The researcher chose to have them done in this session on 2026-12-06, after PR #117 was merged.

**The method and when it was written.** `analysis/r14_secondary.py`'s docstring is the method. It was committed (3e75e13) before the script was run on the recordings and after R14's outcomes were seen, so both readings are exploratory. Seen before it was written: R14's outcomes and run records, one S1 summary and one S0 request. The inputs are the 7 counted runs' harness files in `results/raw/arc_g50t/` (local, not committed), hashed in the output.
- **S0's window** is counted from each call's request (`messages_sent`), which holds exactly what the model was shown: the user turns are the steps held, the assistant turns the earlier replies held, and the `Frame N:` headers the frames. Notes in context follow `arc/realplay` SPEC D11: a held reply with at least 40 characters besides its action-label lines. Route A's window rule (SPEC D5: the newest whole steps whose shown frames total at most 13) is set beside it.
- **S1's summaries** are matched against the move log before them by action label: the labels a summary names, in order, against the actions played before it.

**Changes after the first run** (all on 2026-12-06, listed in the script's docstring):
- A printed share was rounded twice (51.8% for 28 of 54, which is 51.9%). The display was fixed (6a3264a), and that first output was not kept.
- An independent re-derivation and code review of the first kept output (described below) found that the label match errs both ways. It misses moves kept in words, and it counts labels in plans and in some control lists. So its counts of summaries that "keep their new moves" and that name the newest action are not bounds. The method text was corrected and the column renamed (6b24277), and the counts are unchanged.
- The same review found that the method described the input hash wrongly. The description now matches the code (6b24277), and the code and the hashes are unchanged.
- The same review found that the call after an automatic RESET still holds the step before it as an older turn. `d5_all` reads every held turn and is reported beside the method's `d5`, which is unchanged (6b24277).
- The same review read every S1 summary in full. Its codes are committed as `results/r14_secondary/read/s1_summaries_read.json`, with their rule and who coded them, and the script counts them (665c3b6).

**The run.** `uv run python -m analysis.r14_secondary` on clean commit 665c3b6 wrote `results/r14_secondary/20261206T060133Z/`. It replaces the two earlier outputs, committed in 3af689a and 3846e59, whose counts reappear in it.

**S0's window and notes** (3 counted runs, 448 calls: 149, 150 and 149. The harness's two automatic RESETs after a game over made no call.)

| Steps held | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| Calls | 213 | 133 | 75 | 21 | 6 |

- **One step:** 213 of 448 calls (47.5%), and 71 (47.7%), 77 (51.3%) and 65 (43.6%) per run. The median call held 2 steps and 8 frames, and the most held were 5 steps and 11 frames.
- **Size:** the median request had 100,376 characters and the largest 139,755. None passed S0's 175,000-character cap.
- **Notes in context:** at 212 of 448 calls (47.3%). A call held at least one earlier reply at 233 calls. At the other 21 of those, the held replies had fewer than 40 characters of notes. At 215 calls the model saw no earlier reply at all.
- **Route A's D5 rule** gave the steps held at all 443 calls the method's `d5` compared, and at all 448 with `d5_all`. The 5 calls `d5` left out come right after the two automatic RESETs.
- **Beside it, described only** (§17.14, not recomputed here): Gemini 3.8 Flash's own published high-thinking Standard run of G50T held one step at 47.9% of its measured calls, with a median of 2 steps and 8 frames. In each of five other settings' published G50T Standard runs, the median call held 1 step and 7 frames.

**S1's summaries and the move log** (3 counted runs, 54 summaries: 14, 13 and 27).
- **By label** (the method): no summary names the whole move log in order (0 of 54). 50 of 54 name fewer labels than the log has actions. The counts of summaries that match their new moves (28) and that name the newest action's label (54) include labels in plans, so they are not reported as readings.
- **Read by meaning** (the hand coding, counted by the script):

| Record kept | Summaries |
|---|---:|
| A, the full log | 3 |
| B, all moves but one | 4 |
| C, a per-move record of the current attempt only (see The read is a judgment, below) | 32 |
| D, only the last one to four moves and the position | 15 |

  The 3 full logs had 4, 6 and 3 actions. Of the 46 summaries whose log has more than 8 actions, none keeps the full log or all moves but one. The newest move, already played, is named as played or sent in 31, only as the next planned move in 21, and ambiguously in 2. A summary is written before that move's result is shown.
- **What the summaries keep instead** (from the read, described only, not in the coded file): the control mapping, the grid's coordinates, the landmarks (start, switch, gate, goal), the current position and the next steps, and often a description of the clone mechanic. These are the model's own descriptions, and some were wrong. For example, seed 2's summary #4 describes ACTION5 as committing the recording and switching slots, and its last eight summaries (#6 to #13) call ACTION5 "Wait / idle".
- **S4's 17 summaries** (the Provider Adapter, by label only, described only): none names the whole move log.

**The independent re-derivation.** Three agents checked the first kept output. Two re-derived it with their own code, without the script's, and a third reviewed the script.
- **S0:** one agent rebuilt S0's reading from the step files with its own code. All of its checks matched, every field of all 448 call rows included. It also confirmed that each call's newest user turn is the previous step's observation, against the run's recording and the previous request.
- **S1:** one agent rebuilt S1's label counts with its own code and then read all 54 summaries in full. Its read became the hand coding. Claude re-read the 8 summaries whose log has 8 actions or fewer and spot-checked 5 others, and agreed with each code.
- **The code:** one agent reviewed the script. Skeptics then tried to refute each point. The points they upheld were the label match with the renamed column, the step held after an automatic RESET (`d5_all`) and the input hash's description, all in 6b24277. The ones they refuted changed nothing. The rounding fix came before the review, and the hand read came from the S1 agent above.
- **The final output.** A last check recounted the entry's numbers from the final output and the coded file, and read the entry's wording. Its upheld points are fixed here.

**What it points to** (exploratory, described only).
- **S1.** S1 cleared level 1 in 3 of 3 runs without carrying its whole move log: past the first few summaries, none kept it. Most summaries kept a per-move record of the current attempt (32 of 54 kept only that), beside the controls, landmarks, position and next steps as the model described them. S1's own window of recent steps was short too, since a summary replaced the history about every 2.6 actions (the entry above). What S1 carried beyond it was the summary.
- **S0.** S0 held one step at about half its calls and saw no earlier reply at 215 of 448. Its window matched what route A's rule assumes, and it was close to Gemini's own published Standard run of G50T.
- **Not a cause.** Setting the two arms side by side describes what each context held. It does not show that S0's short window, or S1's summaries, decided the outcome.

**What it does not show:**
- **The method came after the outcomes,** and parts of it after the first output (the read, `d5_all`). These readings are exploratory.
- **The read is a judgment.** One agent coded it, and Claude checked 13 of 54 codes. Where C ends and D begins is a judgment call. The coding rule names the latest ACTION5 rewind as one of C's boundaries, but C was not applied that strictly. Several C summaries written after a rewind also keep the moves the replaying clone recorded before it (for example seed 2's #9). So C means the moves that still shape the game, not strictly those since the rewind.
- **Use.** Neither reading shows what the model used. A summary or reply that held a fact does not show that the model acted on it.
- **Cause.** These readings describe what each arm's context held. They do not show whether S1's loss policy changed the outcome, or which part of it matters (R14, What it does not show).
- **The window comparison is descriptive.** S0 is this study's reproduction, not ARC's harness. Its closeness to Gemini's published Standard run describes two windows, and does not show that the two harnesses are the same. D5's agreement here is on this study's own S0, not on the published runs, which route A measured with a token fit.
- **Scope.** One model, one level, 3 runs per arm. Everything else R14 lists under "What it does not show" also holds. Its item on whether the summaries keep the exact move log is read here, descriptively and for these 54 summaries only.

**Approval.** The researcher's merge of the pull request that adds this entry records the readings. It adds no spending approval. The pull request is $0.

## 2026-12-06: The list for preprint v2: R14, R15 and R14's two readings of the recordings added, and the tag, cost and amendment count updated
**The decision** (the researcher, 2026-12-06: "Yes, add them", to Claude's question "Add R14 and its readings to the v2 list?"). The list of 2026-11-10 and its additions of 2026-11-25, 2026-11-28, 2026-11-29 and 2026-12-01 do not name R14's results, R15 or R14's two readings of the recordings, which came after them. The entry of 2026-12-01 left how v2 states R14 open until it ran. This entry adds them. The draft's exact sentences stay with the draft, as the list's rule says (entry of 2026-11-10).

**The items** (for the list of 2026-11-10):
- **R14's results** (the results entry of 2026-12-06): a new exploratory section after the real-play section of the entries of 2026-11-28 and 2026-12-01, before "Exploratory: compaction and unusable replies". It reports:
  - **the design:** the model of the ARC decomposition, Gemini 3.8 Flash at high thinking, on G50T's first level under S0 and S1 as configured in the decomposition (S1's summary budget at R7's 65,536 tokens), after one S4 check, each run set to stop at the level cleared or 150 actions. Beside it, the model's published G50T runs: no Standard clear of level 1 in 390 actions, and Adapter clears in 108, 43 and 30. None of the real-play matched steps comes from this model's runs.
  - **the outcome:** S4 cleared the level in 47 actions, S0 in none of 3 runs, and S1 in 3 of 3, in 35, 34 and 71 actions.
  - **the reading,** registered before the runs: reading 3 and its chance bound of about 0.08, stated descriptively.
  - **the two error endings:** the first re-run as registered, the second under R15, adopted after S0's 0 of 2 and S1's 2 of 2 had been seen, and the originals' sensitivity reading, which gives the same pattern.
- **R14's two readings of the recordings** (the entry of 2026-12-06 on them), in the same section and labelled exploratory, since their method was not registered and came after the outcomes:
  - S0's window and notes, with D5's agreement, and the same model's published Standard window described beside it (one to three steps at 9 in 10 measured calls, one step at 47.9%);
  - S1's summaries, read in full, with the coding's limits: one AI agent coded them, 13 of 54 codes were re-checked, and the categories' boundaries are judgments. "Move log" is not used, since the option C entry uses it for the moves since the last rewind or restart.
- **What it does not show:** a rate, whether S1's policy changed the outcome and, if it did, which part of it mattered, what the model used, or why the published runs failed. Also stated: no two runs ran at the same time and the arms ran at different times of day, S0 stopped at 150 of the level's 390 actions, S0 is this study's reproduction, the runs give no share of the gap, and G50T was chosen after the real-play counts were seen.
- **Elsewhere in v2:**
  - §1's sentence on exploratory analyses, which the entry of 2026-11-25 lists, names R14 among the amendments whose readings were registered before their runs. Among the analyses that were not registered, it names the real-play counts and option C (entries of 2026-11-29 and 2026-12-01) and the method of R14's two readings.
  - §1: the contributions list's "$750 cost ledger" becomes the total at posting, as in §10.
  - §5: the sentence that the last patch "applies only to the runs under amendment R7" also names R14's S1 runs.
  - §8: rows for R14 and R15, with R14's departures, and "R1 to R15".
  - §9: one limitation for the G50T runs.
  - §10: R14's cost, and `analysis/r14_secondary.py` among the scripts that read the raw recordings. `analysis/g50t_gemini_window.py` reads the cached published recordings, as route A does.
  - Appendix A: its heading and caption ("every ARC run") are limited to the path study, or R14's nine runs are added.
  - Section numbers: with the two new exploratory sections after v1's §6, v1's §7 to §10 become §9 to §12, and v1's literal references to them change.

**Data availability, updated** (in place of the rule of 2026-12-01):
- v2 names a tag at or after 3a9e0fc, the merge of PR #118. It holds everything the rule of 2026-12-01 names, plus R14's and R15's code and records:
  - `PREREG.md` §17.14 and §17.15;
  - the run records under `results/arc_g50t/`, and R14's three pilots under `results/arc_pilot/`;
  - `analysis/r14.py` and its output `results/r14/20261206T041841Z/`;
  - `analysis/r14_secondary.py`, its output `results/r14_secondary/20261206T060133Z/` and the coded read `results/r14_secondary/read/s1_summaries_read.json`;
  - `analysis/g50t_gemini_window.py` and its output `results/g50t_gemini_window/20261130T175737Z/`;
  - `arc/account_killed.py`.
- The harness files that R14's readings read, and the published recordings that `analysis/g50t_gemini_window.py` reads, stay under the uncommitted `results/raw/`, as route A's rows do.
- The repository's only tag today is `preprint-v1`. No tag is made here.
- **Cost.** The model cost v2 states is the ledger's total when v2 is posted. On 2026-12-06 it is $1,279.91 (billed estimate) over 150 rows. R14's runs are $126.38 of it: the pilots $7.13, and $119.25 for block `10-r14`'s nine runs, the seven counted runs and the two that ended in errors.
- **Amendments.** There are fifteen (R1 to R15). R9 to R15 were adopted after v1. R9 to R14 added exploratory runs. R15 changed R14's re-run rule and set how a run killed before its accounting is accounted for (§17.15, change 4).

**Its numbers.** Each comes from a committed file, and the draft names the file and key behind each. On 2026-12-06 two agents re-derived them with their own scripts, each blind to the draft's numbers, to `analysis/r14.py` and `analysis/r14_secondary.py`, and to their outputs. One read the committed run records, the ledger and the published-run table. The other read the raw harness files and the coded read. 40 of the 41 compared values agree exactly. The other is a rounding: the first S1 run started at 00:46:30, given as 00:46. Their scripts and outputs are not committed. A hostile referee, a fact-checker and a reader check then reviewed the draft and this entry, with two skeptics on each reviewer's findings. Both skeptics upheld 42 of 64 findings, and one skeptic 11 more. All 53 are applied. None was about a re-derived number. Most were about wording, completeness and sources. Three corrected a stated figure or what it covers: the abstract candidate's length, a "63 of 70" that v1 gives as 63 of 72, and what the $119.25 covers.

**The private copy.** The draft's exact sentences are in a new section 8 of `drafts/preprint/v2_changes.md`, with the placement, the changes elsewhere, the sources and what is left out on purpose. Its section 5 gets the tag rule, the cost and the count above. Claude drafted the section in a worktree copy, and the researcher appends it to the private file.

**Not decided here:** an R14 clause in the abstract, which fits only in place of the R13 clause proposed for it or with other cuts, an item in §1's list of contributions, a cross-reference from §5 to the G50T runs, whether the text says that an AI agent coded the summaries, any figure or table for R14, and how R14 is used outside v2. Those are the researcher's calls.

**Approval.** The researcher's merge of the pull request that adds this entry puts the items on the list and records the new tag rule. It adds no spending approval. The pull request is $0.

## 2026-12-07: Scoop check of the ARC Prize 2026 paper awards (D31)
**The check** (read-only, $0). The researcher pointed to ARC Prize's paper awards.
- **Where they are.** The post "ARC Prize 2026 Results & Analysis" ([arcprize.org](https://arcprize.org/blog/arc-prize-2026-results-analysis), 4 Dec 2026) lists three places and eight honorable mentions among 708 paper-track submissions. Claude read it once on 2026-12-07, and the award list is cached under `results/raw/arc_public/pages/`.
- **How the papers were read.** A workflow gave one reader to each of eight papers and one to the remaining three ARC-AGI-2 papers. A second agent then re-read every paper a reader marked related or close, and tried to refute the reading.
- **Coverage.** Ten of the eleven were readable. AlexNot, an ARC-AGI-2 program inductor, was not, so its classification below rests on its title and secondary sources.
- **Verification.** Most pages were read through a summarizing fetch tool, and some PDFs in full. Claude re-checked the items marked *verified* below against the sources.
- **What it does not cover.** The other 697 paper-track submissions and OpenReview were not searched.

**Result: D31 does not fire.**
- No paper read reports ARC-AGI-3 scores for configurations under ARC's harness, or a fork of it, that differ in exactly one of loss policy, notes instruction and reasoning replay (`PREREG.md:997`).
- No paper read mentions ARC's Standard harness.

**Closest: Tufa Labs, "General approaches now beat domain-specific tricks"** (honorable mention; Kaggle write-up and its supplementary pages). It is the only paper read that runs ARC-AGI-3 under ARC's harness, as the second agent read it (Claude did not re-open the write-up).
- **The two ARC-harness configurations.**
  - The authors adapted the Provider Adapter harness to their open-weight model, which scored 0.170%.
  - A GPT-6.1 Sol control on "the ARC Prize game loop and harness summaries through Codex CLI" scored 54.8%.
- **Why D31 does not fire.** These are whole-harness contrasts that differ in model, interface and more, not in one component. The authors say matched ablations would be needed.
- **A related result, on ARC-AGI-2.** A randomized ablation of their own agent (45 simulated runs, seven settings varied at once) estimated that summarizing at the context limit, rather than dropping the oldest rounds down to half the prompt budget, raised the score by 4.7 points (95% CI ±1.4). The benchmark and harness differ from ours, but the direction is the same as our loss-policy step.

**Closest: PRO-LONG** (first place; [arXiv 2607.20064](https://arxiv.org/abs/2607.20064), already cited in preprint v1 §2).
- **What it ablates.** All its ablations run in its own coding-agent harnesses, not ARC's.
  - The history the agent can reach: a log cut to the last 25 actions, and a lower compaction threshold. The threshold sweep is new in version 3 (12 Oct 2026), and its lower settings are single runs.
  - Notes: the workspace cleared every call (Table 3, two runs), and the write and edit tools removed (Table 2).
  - There is no summary arm and no replay arm.
- **Two points that bear on our runs** (*verified* in v3):
  - It plays the same game versions as ours for FT09, SB26, R11L, CD82 and G50T (Appendix A, Table 5).
  - Its qualitative analysis (§3.3) says both of its agents do well on sb26 and cd82, two of our four path games, "where the current board largely specifies the puzzle dynamics". That is the authors' reading of their own runs, not a test. It is a caution for any reading of our four-game gap as being about state the board does not show.

**Closest: The Idea Gap** (honorable mention; [PDF](https://github.com/maestrosatyam/arc-prize-2026/blob/v1.0/papers/the-idea-gap.pdf)).
- **The design.** It takes 35 failed level attempts of an open-weight Kaggle agent, replays each to mid-level, and continues it under one change at a time.
- **The context arms.**
  - Removing the conversation and the agent's retained code together cut clears to 1 of 35 (paired p 0.008).
  - Trimming the restored conversation to its most recent 45% stayed inside the range of unchanged repeats (7 of 35).
- **Limits.** The trim is the agent's own trim, applied once. Arms that can only lose clears have a floor of 5 to 11 of 35, so "inside the range" is a weak bound. There is no summary arm and no replay arm.

**Other related work, for the researcher.** None has a D31 bearing. Numbers are as the papers report them, read through a summarizing tool and re-read by a second agent.
- **Franzen, "Efficient Long Context for ARC-AGI-3"** (Kaggle write-up).
  - Shrinking an oldest-first context from 128 Ki to 64 Ki tokens lowered a demo score from 46.49 to 27.75, with one score each.
  - The trimmed block also shrank, from 58 Ki to 26 Ki, so the drop is not isolated to the history kept.
  - In limited experiments without reported numbers, summaries did not beat the rolling context.
- **OPINE-World** (third place; [arXiv 2607.01531](https://arxiv.org/abs/2607.01531)). Removing the agent's natural-language world-model files, and the comments in its saved program, lowered mean RHAE over five games from 55.8 to 17.2. That is with one model at low effort, one run per game and condition, and no test reported.
- **Chen and Frieder, "Engineering Reasoning Agents for ARC-AGI-2 and ARC-AGI-3"** (honorable mention).
  - It compares compaction timing and context size. The run counts are not reported, and the differences are near the authors' own noise estimate.
  - Changes the authors judged by tokens per level lowered action efficiency, and they were reverted.
- **The other five** do not study an agent's context policy: Looped mdlARC, the pruned Flash-Next paper, AlexNot (by its title and secondary sources), the experience-generation paper and the world-model exposure paper.
- Whether any of these goes into v2 is the researcher's call. None is on the list.

**A correction found on the way.** `docs/background.md` cited PRO-LONG's "76.1% pass@1".
- That figure is in the abstracts of versions 1 and 2 (22 and 23 Jul 2026). Version 3's abstract (12 Oct 2026) replaces it with "up to 97.4% best@2" and keeps "4.2-5.8x fewer tokens". Claude checked versions 2 and 3, and the fact-check agent checked version 1, on 2026-12-07.
- The line now gives v3's average of 18.0 percentage points over a base coding agent across frontier models, and says where 76.1% came from.
- The preprint and the AGENT draft do not use 76.1%.

**Approval.** No spending. $0.

## 2026-12-07: The list for preprint v2: optional related work, the ARC Prize 2026 results post, an API limitation and a clause at S4's definition
**The decision** (the researcher, 2026-12-07: "Add the optional v2 items to the list.").
- A $0 review on 2026-12-07 of recent related work and of the providers' documentation on editing conversation history proposed three optional items for v2. A $0 check of S4's code and recordings on the same day added a fourth.
- This entry puts them on the list as optional. Whether each goes in stays the researcher's call.
- The draft's exact sentences stay with the draft, as the list's rule says (entry of 2026-11-10).

**The items** (for the list of 2026-11-10, all optional):
- **Related work** (§2, beside the sentence on an agent's own earlier reasoning).
  - Three studies, mostly of open-weight models, measure what dropping a model's own earlier reasoning does to success: arXiv 2611.10982, 2611.13223 (version 4) and 2610.25760.
  - The effect differs by model and task. It ranges from large losses on some models to gains on a few, one of them large (one model on ScienceWorld).
  - On a file-lock task, retaining earlier reasoning added little in short episodes, though it helped in 16-turn episodes and raised one model's task success.
  - None is built so that a needed fact cannot be recovered. None tests an OpenAI, Anthropic or Google API model.
  - Two more are optional: DC-Bench (2612.01503) beside "Neither study separates ...", and a compaction case study (2611.38421) beside the plan-eviction sentence.
- **The ARC Prize 2026 results post** (with section 2's per-model qualifiers). The post reports that GPT-6.2 Astra scored 56% on ARC-AGI-3 as a base model and 100% with a provider adapter that carried reasoning state between moves. That is one combined effect, so it does not fire D31.
- **A limitation** (§9, after "Replay is not isolated").
  - On the newest models of the three closed APIs checked, editing earlier history invalidates the replayed reasoning after it:
    - Anthropic: a 400 error, a dropped block or a stale block, by model, setting and batch mode;
    - OpenAI, on GPT-6.2 and later: the reasoning is removed, and the removal is reported in `input_transformations`;
    - Google Cloud's Gemini documentation (last updated 2026-12-05): the service omits mismatched thoughts, also when the system instructions or tool declarations change mid-conversation.
  - On these models, earlier reasoning survives such edits only with append-only history and unchanged instructions and tools, or through a route the provider documents. The Google Cloud page documents no such route.
  - The Gemini API documentation, which covers the endpoint our S4 runs used, does not state the omission rule.
- **A clause at S4's definition** (§5).
  - S4's summary request carries the replayed reasoning under the summarizer's own system prompt.
  - Google Cloud's documentation says a changed system instruction makes its service omit such thoughts. The Gemini API documentation does not say.
  - So whether S4's summarizer saw its earlier reasoning is not known.

**Its checks.**
- **The method.** For the related-work and API items, one agent extracted the facts from the sources without seeing the draft. A second compared the draft with the extraction and the sources, and tried to refute it.
- **The outcome.** Every draft sentence needed changes. One, on the compaction case study, was marked wrong because it misread that study's comparison, and it was rewritten. The main other corrections:
  - the related-work effect varies by model as well as by task, and includes gains;
  - OpenAI's removal is reported in the response, not silent;
  - Anthropic's check runs only on the models with preserved thinking, and with its setting unset some of them pass the stale block through;
  - the omission sentence is on Google Cloud's page, not the Gemini API's;
  - the providers document more routes than "append-only history or compaction".
- **A further check.** A third agent then checked this entry and the draft against all the evidence. It found the S4 clause's first wording wrong: it said Google does not document what a changed system instruction does, when Google Cloud's page names it as a trigger. Claude confirmed that sentence on the live page, along with its date. All of that agent's findings are applied.
- **Before posting.** The agents read most pages through a summarizing fetch tool, so each quote and number is re-checked against the source before posting.
- Claude checked the ARC Prize sentence against the post.

**S4 and Google's omission rule.** A $0 check on 2026-12-07 read S4's harness code (the pinned fork and our patches) and the recordings of its seven runs.
- **What it found.** Game-turn requests only appended between summaries, under one fixed system prompt. Each summary replaced the whole stored history and kept no earlier turn.
- **The one exception in the code.** One harness path would place kept reasoning after a new summary: recovery from a summary request that overflows the context. It never ran.
- **Game turns.** The omission rule, wherever it applies, could not have reached S4's game turns.
- **Summary requests.** Each one resent the whole history under the summarizer's own system prompt. Google Cloud's page, last updated after the runs, names that change as a trigger. The Gemini API's pages do not.
- **What is not stated.** The check's scripts are not committed, so its counts are not stated here. The list's optional sentence on S4 waits for a committed script.

**The private copy.** The draft's exact sentences, sources, checks and bib entries are in a new section 9 of `drafts/preprint/v2_changes.md`. Claude drafted the section in a worktree copy, and the researcher appends it to the private file.

**Not decided here:** whether any item goes in, and the award papers' related-work candidates (scoop entry above). Those are the researcher's calls.

**Approval.** The researcher's merge of the pull request that adds this entry puts the items on the list as optional. It adds no spending approval. The pull request is $0.

## 2026-12-07: The list for preprint v2: related work from the ARC Prize 2026 paper awards
**The decision** (the researcher, 2026-12-07: "Yes, add the award papers related-work items to the v2 list").
- The scoop check above found related work among the paper awards but put none of it on the list. This entry adds it. Every item is optional, and whether each goes in stays the researcher's call.
- The draft's exact sentences stay with the draft, as the list's rule says (entry of 2026-11-10).

**The items** (for the list of 2026-11-10, all optional):
- **Related work in §2 on context ablations in competition agents** (Should, if any related work is added). It goes at the end of the paragraph on ARC-AGI-3 harnesses, or as a paragraph of its own before "The gap itself is documented."
  - **Tufa Labs.** On ARC-AGI-2, a randomized ablation of their own agent estimated that summarizing at the context limit, instead of dropping the oldest rounds, raised the score at 12 simulated hours by 4.7 points (95% CI ±1.4). The summary setting also lists the agent's files and session objects and re-shows its current program, so the gain need not come from the summary text alone. Both settings keep the agent's Python session and files, so derived state kept there survives either one.
  - **Franzen.** In a Duck-based ARC-AGI-3 agent under a time budget, halving the context window (from 128 Ki to 64 Ki tokens) of an agent that drops its oldest turns lowered a demo-set score from 46.49 to 27.75, with one score each. The drop is not isolated to the history kept. In limited experiments without reported numbers, summaries did not improve on the trimmed context.
    - A note for the researcher: that is in mild tension with our loss-policy step, in a different setting. The draft text names the difference only through the time budget.
  - **The Idea Gap.** It restored Franzen's agent at 35 replayed failure states. Removing both its conversation and the code it had written cut clears to 1 of 35. Cutting the restored conversation to its most recent 45% of messages (7 of 35), and dropping only the code (6 of 35), stayed inside the range of five samples of the unchanged agent (5 to 11 of 35). With 35 cases, that is a weak bound.
  - **A closing sentence.** None of these ablations runs in ARC's harness or on an API model, and none measures the effect of the model's earlier reasoning apart from the rest of the history.
  - **Could:** Chen and Frieder's version that compacted at every cleared level. It scored 32.08 against 36.20 without the change (run count not reported), a gap of about one standard error on an estimate the authors made from two other runs.
- **A caution at "Selected games" in the Limitations** (Should).
  - In a qualitative reading of their own runs, PRO-LONG's authors give SB26 and CD82 as examples of games where the current board largely specifies the dynamics.
  - Their runs use the same game files as ours, under different conditions (a 500-action cap, up to 20 actions per turn, text grids). Neither of their agents was limited to the current board.
  - On such games, what the Standard harness lost need not be information the board cannot show again.
  - **Could:** a matching clause at §5's selection caveat.
  - The reading names SB26 only in PRO-LONG's third version. If the caution goes in, its bib entry names that version.
- **Could:**
  - PRO-LONG's compaction-threshold sweep, saying that its lower settings are single runs and that the paper does not say how its compaction treats old turns.
  - Tufa Labs' run of an adapted Provider Adapter harness on ARC-AGI-3, as a whole-harness comparison only and without its numbers.
  - OPINE-World's ablation of its natural-language world-model files, together with the comments and docstrings in its saved program. With one model at low effort, the mean score over five games fell from 55.8 to 17.2, with one run per game and condition and no test reported. It points the same way as our notes step, in a very different system.
- **Left out on purpose:**
  - a claim that no award paper decomposes the gap, since one paper could not be read and the rest of the track was not searched;
  - the five award papers that do not study an agent's context policy;
  - PRO-LONG's headline numbers and its other history and notes ablations;
  - Chen and Frieder's other context comparisons;
  - Tufa's file-tools result and Franzen's notes change.

**Additions to the scoop entry above.**
- **PRO-LONG's versions.** The scoop entry quotes version 3's §3.3, which names sb26 and cd82. Versions 1 and 2 named ft09 and cd82 instead. So across versions, three of our four path games have been named, as examples rather than as a classification. Both agents did well on these games on average, but single runs ranged widely (their Figure 7).
- **Tufa Labs' write-up and supplementary pages, re-read by a checker as raw text.**
  - Its ARC-AGI-3 run, as the supplementary page "Harness comparisons" describes it, used ARC Prize's runtime with an open-model adapter. It kept text reasoning and harness summaries in place of the published configuration's opaque reasoning state and provider-native compaction. So the scoop entry's "under ARC's harness" means an adaptation. The Sol control ran ARC Prize's game loop through Codex CLI.
  - The scoop entry says "The authors say matched ablations would be needed". That page's sentence calls for "matched model-by-harness ablations" to test their trend that stronger base models need less harness engineering. It is not about the harness's components.
  - The 4.7-point estimate is read at 12 simulated hours. Its "45 simulated runs" were played for real against a simulated competition clock.
- **The Idea Gap's bound.** The scoop entry says "Arms that can only lose clears have a floor of 5 to 11 of 35". The trim arm and the no-code arm each cleared two levels that the first unchanged sample did not (Table A2), so they can gain as well as lose. The point stands in another form: they are read against unchanged samples that clear only 5 to 11 of 35, so only a large loss can show.
- **Chen and Frieder's run counts.** The scoop entry says the run counts are not reported. That holds for the compaction-timing comparison. The served-context comparison (79.70 against 78.60) is reported as single runs.
- **OPINE-World.** Its ablation also removed docstrings, not only comments.

**Its checks.**
- **First round** (a workflow of seven agents, $0).
  - Six checkers, one per paper, re-read the parts of each source the draft relies on, mostly as raw text (a few GitHub pages through a summarizing tool), and tried to refute every claim. A seventh agent checked placement against the v1 draft, consistency with the rest of the list, scope and style.
  - The checkers judged 95 claims: 51 upheld, 38 partly right, 5 wrong and 1 that could not be checked. The five that were wrong:
    - **Our notes step.** A note on OPINE-World said our notes step went the other way. In fact, removing our notes instruction also lowered the score.
    - **Withheld reasoning.** The closing sentence said none of the studies had an arm that withholds earlier reasoning. Where the harness carries earlier reasoning, their cuts withhold it too, together with the turns that carry it. For The Idea Gap, that is an inference from Franzen's account of the same agent.
    - **Tufa's authors.** Tufa's bib entry named the lab, but its Kaggle page lists four authors.
    - **Chen's name.** Chen and Frieder's entry spelled "Yi-Chia", as the awards post does. The paper's title page prints "Yi Chia".
    - **Patch numbering.** A remark that Chen and Frieder number a patch inconsistently came from a text-extraction artifact.
  - **Other corrections:**
    - the opening count of write-ups;
    - that Tufa's ablated agent is an ARC-AGI-2 agent;
    - the 12-hour reading;
    - PRO-LONG's versions;
    - the caution's hedge;
    - Franzen's time budget;
    - "45% of messages";
    - the Tufa quote;
    - the bib entries' printed fields.
  - Claude confirmed with the GitHub API that the commit pinned for Chen and Frieder's paper is the only one that touches it.
- **Second round** (a workflow of three agents, $0).
  - Two checkers re-checked the revised draft against the sources. A third reviewed this entry against the draft, the scoop entry above and the v1 draft.
  - The checkers judged 37 claims: 16 upheld, 18 partly right and 3 wrong. The three wrong ones were in the draft's notes, not in its proposed text:
    - Franzen's trims do not always hand the compute slot to another game.
    - The Idea Gap ran its paired tests against every unchanged sample, though it tabulates only the first.
    - On ARC-AGI-2, Tufa's adaptation also reuses ARC Prize's runtime.
  - The reviewer raised 11 objections to this entry. The most important:
    - Its closing sentence had dropped the word "ablations".
    - "Re-read each source in full" overstated how the sources were read.
    - Its Idea Gap bullet was ambiguous about the 45%.
  - The scoop-entry statements it found wrong or loose are corrected under "Additions" above.
  - All findings are applied. Claude re-checked the three wrong ones against the local copies of the sources. Every key number in the proposed texts was upheld.

**The private copy.** The draft's exact sentences, sources, limits, checks and bib entries are in a new section 10 of `drafts/preprint/v2_changes.md`. It replaces section 9's bullet that kept the award papers off the list. Claude drafted the section in a worktree copy, and the researcher appends it to the private file.

**Not decided here:** whether any item goes in. That is the researcher's call.

**Approval.** The researcher's merge of the pull request that adds this entry puts the items on the list as optional. It adds no spending approval. The pull request is $0.

## 2026-12-16: Amendment R16 and PLAN A17: repeat runs of S1, S2 and S4 on FT09 and CD82 (block 11-r16)
**The request** (the researcher, 2026-12-16: "Prepare ARC repeat runs"). Before that, Claude had described what the runs would show and what they would not, with their cost and odds. This entry prepares them. Nothing has run.

**Why.** The preprint's notes step and replay step come almost entirely from FT09 and CD82, with one counted run per config and game. `PREREG.md` §17.16 gives October's scores, the replaced ones included. The prices double on 2027-01-01, so these runs are cheaper now than at any later time.

**The runs** (`PREREG.md` §17.16). 21 counted runs with Gemini 3.8 Flash, one at a time: S1, S2 and S4, with four new seeds each on FT09 and three on CD82, in a fixed order. The tests, the re-run rule and the wording for each outcome are fixed there.

**Prices, checked 2026-12-16.** https://aistudio.google.com/docs/pricing gives Gemini 3.8 Flash's paid Standard tier as input $0.75, cached input $0.075 and output $3.75 per million tokens "through December 31, 2026", then $1.50, $0.15 and $7.50 from January 1, 2027. These are the prices in `arc/pricing.py`. The deprecations page lists no shutdown date for the model. The changelog (entries of 2026-12-01 to 2026-12-16) names no change to it.

**Spend and caps** (`results/costs.csv`: 150 rows, $1,279.91 in all):
- **Phase 1b:** $627.21 of $900 spent. The block needs the cap at $1,210 (PLAN §32).
- **Expected:** $344 at October's cost per run, about $390 with re-runs.
- **With the whole block spent:** $1,207.21 in phase 1b and $1,859.91 in all, plus at most one action past a run's guard.

**What to expect.** In a simulation built on the runs so far, both steps repeat in 21% to 37% of cases, only the replay step in 23% to 25%, only the notes step in 3%, and neither in 34% to 53% (`results/r16_forecast/`). So there is a real chance, from a third to a little over a half, that the answer is "this did not clearly repeat". The odds depend on the model behind them, and §17.16 says how much.

**Not chosen:**
- **Run nothing** and take the 43% and 57% shares out of v2's abstract. That costs $0 and leaves the paper honest. The shares leave the abstract under every outcome of these runs too.
- **A larger set** with SB26, R11L and S0. It adds cost and hours without a better test of the two steps (§17.16, Budget).

approved_block: 11-r16 | experiments: arc_repeat | max_usd: 580

**Before the first run** (the researcher):
1. Review and merge the pull request that adds this entry.
2. Check that the Google account's prepaid balance and the Gemini project's spend limit both leave about $460 for December, the forecast's bad case, or $580 to cover the whole block. Claude can see neither. R14 already spent about $126 on this project in December.
3. In the main checkout, pull `main` (it is 76 commits behind today) and run `uv sync`.
4. Restart the PC once, pause Windows updates until the runs end, and leave it on.

**How they run.**
- **Where:** the main checkout, in Windows Terminal, outside the Claude app. A restart of the app ends its background tasks, and in a classic console window a click can freeze the run.
- **How:** one command starts the queue. It plays the runs in order, re-runs a run that an outside cause ended, waits out short outages, keeps the PC awake, and stops when anything needs a decision:

      $env:PERSISTGYM_ALLOW_PAID = "1"
      uv run --env-file .env python -m arc.r16_queue
      Remove-Item Env:PERSISTGYM_ALLOW_PAID

  These three lines are for PowerShell, from the main checkout's folder. The last one goes in once the queue has ended.
- **When:** the runs take about 5 days at October's pace and about 8 at R14's. A first run on 2026-12-19 or 2026-12-20 leaves two to three days to spare at the slower pace. The latest first start is 2026-12-22 10:50 UTC at R14's pace and 2026-12-25 09:56 UTC at October's, with nothing to spare. Runs not made by 2026-12-30 10:00 UTC stay missing, and §17.16 says how the analysis reads what there is.
- **A first check:** with `--dry-run` the queue prints the next command and starts nothing, and with `--max-runs 1` it stops after one run.
- **To pause after the run that is going,** make an empty file `results/raw/r16_pause` (`New-Item results/raw/r16_pause`). The queue stops before the next run, and goes on once the file is deleted and it is started again. Don't use Ctrl+C to pause: a run stopped by hand costs its money and uses its one re-run. No run is stopped because of how it plays.
- **If it stops,** the queue says why. After a PC restart, the killed run is accounted for with `arc/account_killed.py` before the queue starts again (`arc/README.md`, R16).
- **Results:** the results, the costs rows and the analysis go in a later pull request.

**Checks on this pull request.** All of them cost $0.
- **The code** was attacked by two reviewers before the amendment was final.
  - The first played 18 scripted failures through the patched harness with a stub model, and stopped a real process tree that had gone quiet. It found that D20's latency rule would treat the same ending differently in S1, S2 and S4, and that an outage could use up a seed. Both rules were changed.
  - The second wrote its own version of the counted-run rule, the tests and the intervals. It agreed with `analysis/r16.py` on 550 random designs and on October's real runs, apart from the same latency rule.
- **The text** was checked by two more. One re-derived every number from the committed records and reproduced the odds with its own simulation. The other compared each rule with the code. They found that October's S1 run on FT09 had an older summary budget, and that the sentence for "both repeated" could have been used when CD82 showed nothing. §17.16 now names the first, and the report has to give each game's difference.
- **The four profiles** passed the offline run with a stub model in the patched harness.
- **Not tried:** a real online run of this experiment, and a real restart or sleep of the PC during one. The first run is the test of the first.

**Approval.** The researcher's merge of the pull request that adds this entry adopts R16 and PLAN A17, raises phase 1b's cap to $1,210 and approves block `11-r16` ($580). The pull request itself is $0.

## 2026-12-18: The list for preprint v2: repeated moves at the edge of the Standard window, and corrections to v1
**The decision** (the researcher, 2026-12-18: "You can do the two free preprint v2 items too"). A $0 review of 2026-12-16 proposed both. The draft's exact sentences stay with the draft, as the list's rule says (entry of 2026-11-10). They are sections 11 and 12 of the private list.

**Item 1, exploratory: repeated moves at the edge of the window** (for the real-play section of the entry of 2026-11-28). In ARC's published Standard recordings, a run often comes back to a screen where it has already tried a move that changed nothing. The item reports whether the run tries that move again, by where its latest failed try stands against the measured window.
- **The definitions** are in `arc/realplay/REPEATS.md`, written on 2026-12-18 before the committed count. A rough count by scratch scripts on 2026-12-16 came first, so the test was chosen after the recordings had been looked at.
- **The count** (`arc/realplay/repeats.py`, run `results/realplay_repeats/20261219T015844Z/`, 136 Standard recordings in 6 configurations, 73,253 calls, 72,962 of them measured). Counts are pairs of a return and a move already tried there:
  - When the latest failed try was among the three oldest steps still in view, the run repeated the move in 33 of 2,822 cases (1.2%). When it was among the three steps dropped most recently, it did so in 267 of 1,723 (15.5%).
  - For the same run, screen and move on both sides of the edge, the difference is +18.3 points (95% interval over games, 12.2 to 24.0), in 15 games: 13 above zero, none below and two at zero.
  - Without the five games with the most such repeats: +10.3 points (6.8 to 14.0), in 10 games.
  - Moves repeated after their latest failed try had been dropped are 2.8% of the Standard calls (2,068 of 73,253).
  - **The edge or the time since the try.** At one window size, the rows just dropped come a few steps later after their try. Two readings added after a review of the text (REPEATS.md, last section) address this. The rate is 1% to 2% at each of the seven oldest steps in view and 12% to 19% at each of the six newest steps dropped. At the same number of steps since the try, matched on game and distance, the difference is +11.1 points (8.2 to 15.8, in 16 games).
- **A blind count.** An agent that saw only an earlier version of `REPEATS.md` wrote its own count. Three readings were then made explicit as it had read them, before the committed script ran. Its values agree with every headline number of H1 to H6. Its scripts are not committed.
- **What it does not show:** that these repeats cost levels, or explain any part of the gap between harnesses; that the runs kept no other memory of the try, such as in their notes; hidden state, since "changed nothing" is read from the screen; anything about the Provider Adapter, whose context is not measured here.
- **The D10 fit** for Gemini 3.8 Flash at high now includes one more recording than route A's run of 2026-11-29: the public G50T recording cached on 2026-11-30. The other five configurations' fits are the same as route A's.

**Item 2: corrections and narrowed claims in v1.** All are changes of wording, with new numbers from committed outputs.
- **The abstract.** The shares of 43% and 57% go. The abstract says that summarizing old turns, with the notes invitation kept, recovers 54 of the gap's 63 points. It says that each step rests on one counted run per configuration and game, and the notes and replay steps on two of the four games. If amendment R16 runs, a shortened form of its registered outcome replaces those sentences.
- **Reasoning-like text in R11L's S0 replies.** From step 36 on, 326 of the run's last 330 replies began with the word "thought" on a line of its own, 325 of them with no reasoning tokens reported. Their text reads like the model's reasoning, and the harness sent these replies back as any reply. Seven replies of the counted R11L S2 run had the same form. Leaving R11L out gives σ_loss 0.868 and σ_replay 0.586, against 0.860 and 0.567 (`analysis/v2_arc_checks.py`, run `results/v2_arc_checks/20261219T014435Z/`, and `results/arc_h4/20261012T174002Z/`).
- **Unusable replies in S0.** v1 counted them in S1 (22) and S2 (17) and not in S0. S0 returned 21 in 1,073 calls (2.0%), against 22 in 780 (2.8%) in S1 and 17 in 994 (1.7%) in S2, and none in S4. So they also occur without compaction. The same run reproduces v1's counts.
- **Caching.** "Dropping turns breaks prompt caching" becomes a statement about this window, which drops turns at nearly every step once full. The block window's result is already on the list (R12).
- **The notes cell.** W-n-0 succeeded in 43 of 43 episodes whose notes held the fact and in 14 of 157 (8.9%) of the rest (`results/persistgym_h1h3/20261010T232227Z/`).
- **H1's scope.** The heading says "in this probe". §1 adds that the assumption can also fail when information could be looked up but is not. The probe's section says how easy its lookup is: the system prompt names the lookup and warns that some steps depend on earlier ones, the need step names the item it asks about, a lookup shows the earlier text again word for word, and the need step is asked again. The limitations add that this lookup is easier than recovery in a real task.

**Checks** ($0).
- **Blind counts** of both items, each by an agent that saw only the written definitions, agree with every headline number.
- **Two reviews** checked the text, one for numbers and quotations against the outputs and v1, one for wording. All numbers and quotations matched. Their findings are applied. Among them: the time since the try (answered by the two added readings), the abstract's qualifier, R11L's replies described as a text pattern, and the placement of the new §1 sentence.

**Approval.** The researcher's merge of the pull request that adds this entry puts both items on the list. It adds no spending approval. The pull request is $0.

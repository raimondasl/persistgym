# Further ARC-AGI-3 runs: the plan and the options

Written 2026-12-22. This page summarizes what is planned, what else could be run, what each set would show, and what it needs. It is written so that someone who does not know the project can judge the cost and run it.

**It approves nothing.** Only the runs of amendment R16 are registered and approved (`PREREG.md` §17.16, `PLAN.md` §32, block `11-r16`), and none of them has started. Any other set needs its own dated amendment, launcher change and approval first.

Every number about the sets comes from `analysis/arc_run_options.py`, output `results/arc_run_options/20261222T144053Z/`, unless another source is named. These are estimates for planning. That output also has the sets, hours and dates that this page leaves out.

## The question

ARC-AGI-3's harness has two configurations, and Gemini 3.8 Flash at high thinking scores very differently under them. In October we split that gap into steps, on four games with one counted run per configuration and game (`results/arc_h4/20261012T174002Z/`).

| Label | Configuration | Mean score, four games |
|---|---|---:|
| S0 | **Standard**: a text history that drops the oldest turns, with the notes instruction | 9.2 |
| S1 | **Summary + notes**: old turns are summarized instead of dropped, notes instruction kept | 63.1 |
| S2 | **Summary only**: the same without the notes instruction | 36.3 |
| S4 | **Provider Adapter**: summaries, no notes instruction, and the model's own reasoning sent back | 71.8 |

One run per cell is too few. Four combinations of configuration and game ran twice in October under the same settings, and their scores differed by 10, 27, 40 and 43 points. New runs can answer three different questions:

1. **Do the notes step and the replay step come back?** (S1 against S2, and S4 against S2.) They rest on two games, FT09 and CD82. This is what R16 is registered to test.
2. **Does the main step come back?** (S1 against S0, 54 of the gap's 63 points.) R16 has no S0 run, so it cannot say.
3. **Does the main step hold on other games?** All four October games were chosen for a large published gap.

## The sets

| Set | What it runs | Configurations | Games | Runs | Cost, with re-runs | Run hours | What it tests |
|---|---|---|---|---:|---:|---:|---|
| F | **Summary + notes on five new games** | S1 | VC33, SP80, TN36, AR25, SU15 | 5 | $185–$227 ($211–$259) | 48 | Main step, against published runs |
| G | The three held-out games of F | S1 | VC33, SP80, TN36 | 3 | $122–$164 ($139–$187) | 34 | Main step, against published runs |
| A | **Registered (R16), three runs each** | S1, S2, S4 | FT09 and CD82 | 18 | $310 ($354) | 78 | Notes, replay |
| A21 | The same with a fourth pass on FT09, as R16 lists it | S1, S2, S4 | FT09 and CD82 | 21 | $344 ($392) | 87 | Notes, replay |
| C | Without summary only | S0, S1, S4 | FT09 and CD82 | 18 | $437 ($498) | 103 | Main step |
| D | Without Provider Adapter | S0, S1, S2 | FT09 and CD82 | 18 | $524 ($598) | 139 | Main step, notes |
| E | Without summary + notes | S0, S2, S4 | FT09 and CD82 | 18 | $510 ($581) | 129 | Replay |
| B | All four configurations | S0, S1, S2, S4 | FT09 and CD82 | 24 | $594 ($677) | 150 | Main step, notes, replay |

**How to read the costs.** They are billed estimates at the prices of 2026: tokens times the dated price card. The second figure adds October's share of re-runs (14%). Gemini 3.8 Flash's prices double on 2027-01-01 (`docs/background.md`), so the same runs then cost twice as much. A game that we have not run is priced from ARC's published Provider Adapter run on it, times what S1 cost us over the published Adapter runs on the four October games. That ratio varied a lot from game to game, so the figures for F and G are the least certain. They are given as a range: SU15, SP80 and TN36 would reach the 12-hour clock at that ratio, and the lower figure cuts their cost there in proportion.

**The limit per run.** The harness stops a run at $120 at list prices. TN36 in F and G would come to about $112 if nothing stopped it, and to about $62 if the 12-hour clock does, so it could come close to that limit even now. A run that reaches it ends early, its score counts the levels cleared by then, and no further paid run can start until the researcher clears the hold (`PREREG.md` §7.7).

**The money left.** Phase 1b had $582.79 left when R16 was planned (`results/r16_forecast/20261216T222646Z/`), and nothing has been spent on it since. B needs more than that, and so does D with its re-runs. E would leave nothing to spare.

## What limits the speed

**The model's thinking time, one call after another.** Each move needs the model's answer to the move before it, so a run cannot be split up. The computer is idle while it waits. Standard thinks longest, and it usually plays until the harness's 12-hour clock stops it or close to it.

| Configuration | Median time per call | Output tokens per call | One run on FT09 | One run on CD82 |
|---|---:|---:|---:|---:|
| S0, Standard | 193 s | 22,800 | 12.0 h | 12.0 h |
| S1, Summary + notes | 39 s | 10,700 | 1.6 h | 5.3 h |
| S2, Summary only | 81 s | 13,800 | 6.6 h | 8.9 h |
| S4, Provider Adapter | 17 s | 4,600 | 1.0 h | 2.5 h |

- **Rate limits did not matter at this pace.** Over all 30 runs of October and December, 10 replies were refusals for a rate limit or a busy service, out of 5,403 requests.
- **Runs go one at a time by our own rule**, not by a technical limit. `PREREG.md` §0.3 (lines 14 and 15) sets the order, and `common/paidlock.py` lets only one ARC run at a time go in one clone of the repository.

**Two runs at once would nearly halve the calendar.** They do not need a second computer.

| Set | Runs at once | Days, at October's and R14's pace | Latest first start, October's pace | Latest first start, R14's pace |
|---|---:|---:|---|---|
| F | 1 | 2.8 to 4.5 | Dec 27 17:55 | Dec 26 03:58 |
| F | 2 | 1.4 to 2.3 | Dec 29 03:41 | Dec 28 09:44 |
| A | 1 | 4.6 to 7.3 | Dec 25 22:05 | Dec 23 06:11 |
| A | 2 | 2.5 to 4.0 | Dec 27 23:33 | Dec 26 12:57 |
| C | 1 | 6.1 to 9.6 | Dec 24 10:01 | passed |
| C | 2 | 3.2 to 5.1 | Dec 27 07:06 | Dec 25 10:45 |
| B | 1 | 8.8 to 14.0 | passed | passed |
| B | 2 | 4.6 to 7.3 | Dec 25 20:49 | Dec 23 04:10 |

The latest first start is the last moment that still lets every run begin by 2026-12-30 10:00 UTC, the last start R16 allows. October's pace is the time that passed for each hour of counted runs then, re-runs and waiting included. The later G50T runs (R14) were slower, so both paces are given.

## Would two streams, or two computers, still be comparable?

**Yes for the computer itself.** The model runs at the provider and the game on ARC's server. What has to stay equal is everything that reaches the model.

| Keep the same | Why |
|---|---|
| Model string, thinking level, standard service tier | A different tier or model version is a different condition |
| The same API (the Gemini developer API) | The same model on another platform can be served, limited and versioned differently. If another API has to be used, run every configuration of a comparison there and treat October's runs as a separate set |
| The pinned harness, our patches and the frozen profiles | `arc/config_freeze.json` checks them |
| Whole passes per stream: one game and seed, every configuration, one after another | Differences between streams, accounts or days then fall on all configurations alike |

**What to watch.**

- **The 12-hour clock.** Standard thinks longest, and two of its four counted runs in October ended on the clock. If parallel load or a busy week slows the model down, Standard gets fewer moves and scores lower, which would make the gap look larger. Record the median seconds per call and compare it with October's.
- **Shared limits.** The provider applies rate limits to a project, not to a key or a computer. Two computers on one project share them.
- **Spending guards.** The lock, the reserved spend, the holds, the cost ledger and the runs that decide which one comes next all live in one clone of the repository. Two computers would not see each other's spending. Each needs its own part of the block, and the ledgers have to be merged afterwards. One computer with two streams avoids most of this.
- **Restarts and sleep.** In December a PC restart killed one run, and a request that never got a reply cost another 11 hours. The launcher now stops R16's runs after 60 silent minutes, and any other set should get the same rule.

## What each set can show

**On FT09 and CD82, with three runs per configuration** (sets A to E). The odds come from a simulation of how runs clear levels, fitted to October's runs, with and without ARC's published ones. They depend on that model, so use them to compare sets, not as forecasts.

| Step | Chance that the true difference is above 0 | Chance that three runs each would show it (one exact test at 5%) |
|---|---|---|
| Main step, S1 against S0 | 96% to 98% | 58% to 61% |
| Notes, S1 against S2 | 73% to 82% | 25% to 36% |
| Replay, S4 against S2 | 94% to 96% | 49% to 66% |

So even three runs per configuration can easily miss a real step.

**On the five new games, with one S1 run each** (set F). The question is how much of the published gap S1 recovers there.

- The simulation's middle value is 38% of the gap, with 90% of its results between −19% and 97%.
- The model corrects neither for how the games were picked nor for the 12-hour clock, so these figures are probably high.
- A new Standard run on the same games would also tend to land above the published one, because the games were picked for a large published gap. Its middle value is 5%, between −27% and 52%.
- The two ranges overlap widely. Set F alone would settle the question only if S1 recovered most of the gap or almost none of it.

**What none of them shows:** anything about other models, about games without a large published gap, or about which part of a summary helps. R14's repeats on G50T's first level (`results/r14/20261206T041841Z/`) already point the same way as October's main step: Standard cleared that level in 0 of 3 runs and summary + notes in 3 of 3. They stopped after that level, so they give no game score.

## Which set first

1. **F, summary + notes once on each of five new games.** The biggest limit of the October result is that it rests on four games, and more repeats do not change that. F also costs less than any set that runs Standard again. Its weakness is the comparison with single published runs. **If money and time allow, add one Standard run per new game**, so that both sides are our own runs from the same days. October's Standard runs cost $39 to $49 each and cannot pass 12 hours, so this adds roughly $190 to $245 and up to 60 run hours.
2. **A, the registered runs.** They are ready to start, and they test the two steps we are least sure of.
3. **C, without summary only.** It is the cheapest direct repeat of the main step with Provider Adapter beside it. That step is also the one we are most sure of, and C gives up the notes and replay steps.
4. **B, all four configurations.** The complete version of A and C, if neither cost nor time binds.

## Before any run

| Step | For A (registered) | For any other set |
|---|---|---|
| Amendment in `PREREG.md` with the runs, their order, the test and the wording of each outcome, merged before the first run | Done (R16) | Needed |
| Approval line and cap in `PLAN.md` | Done ($580) | Needed |
| Launcher accepts the runs | Done (`arc/r16.py`, `arc/r16_queue.py`) | A new design file. The launcher also refuses games off October's path, and the held-out games by name (`arc/run_path.py`) |
| Two runs at once | Needs a change to `PREREG.md` §0.3, the lock and the queue | The same |
| Runs after 2026-12-31 | Needs a change to `CLAUDE.md`'s rule, R16's last start and the dated price table (`harnesses/pricing.py`), and twice the budget | The same. At the new prices two games of F, SP80 and TN36, would also pass the $120 limit per run, and SU15 would come to it |
| Room on the account for the whole block, and rate limits above the table below | To check | To check |

**Accounts and keys.** The runs need a Gemini API key on a paid project and an ARC API key, in a local `.env` that is never committed (`.env.example` lists the names). A run is one Python process that mostly waits. It needs no GPU.

**Load on the API,** for checking a rate limit. The rates of runs that go at once add up, and a single minute can be higher than a run's average:

| Set | Model calls | Input tokens (cached) | Output tokens | Highest input rate in one October run |
|---|---:|---:|---:|---:|
| F | 2,618 | 286M (139M) | 28M | 295k tokens a minute |
| A | 3,897 | 404M (221M) | 42M | 372k tokens a minute |
| C | 3,546 | 450M (137M) | 51M | 372k tokens a minute |
| B | 5,292 | 617M (235M) | 77M | 372k tokens a minute |

**To start the registered runs** (this spends money, and the researcher starts it):

```bash
uv run --env-file .env python -m arc.r16_queue --dry-run
PERSISTGYM_ALLOW_PAID=1 uv run --env-file .env python -m arc.r16_queue
```

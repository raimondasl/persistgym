# Further ARC runs: what each set would cost, take and could show ($0)

This page approves nothing. It prices sets of runs from the runs made so far and from ARC's published ones.

## The sets

| Set | | Configs | Runs per config | Runs | Steps it can test |
|---|---|---|---|---:|---|
| A | prepared, three each | S1, S2, S4 | FT09 3, CD82 3 | 18 | notes, replay |
| A21 | prepared, as in R16 | S1, S2, S4 | FT09 4, CD82 3 | 21 | notes, replay |
| B | all four configs | S0, S1, S2, S4 | FT09 3, CD82 3 | 24 | loss, notes, replay |
| C | without S2 | S0, S1, S4 | FT09 3, CD82 3 | 18 | loss |
| D | without S4 | S0, S1, S2 | FT09 3, CD82 3 | 18 | loss, notes |
| E | without S1 | S0, S2, S4 | FT09 3, CD82 3 | 18 | replay |
| F | S1 on five new games | S1 | AR25 1, VC33 1, SU15 1, SP80 1, TN36 1 | 5 | none |
| G | S1 on the held-out games | S1 | VC33 1, SP80 1, TN36 1 | 3 | none |

Configs: S0 is Standard, S1 is summaries and notes, S2 is summaries only, S4 is Provider Adapter. Steps: loss is S1 minus S0, notes is S1 minus S2, replay is S4 minus S2. Set C also gives S4 minus S1, which joins replay with the loss of the notes. Set E also gives S2 minus S0, which joins the summaries with the loss of the notes.

A21 is the design of amendment R16 (PREREG §17.16), and A is its first six passes. Every other set would need a new dated amendment.

The new games are the 5 public games with the lowest published Adapter list cost among those with a published gap of at least 20 points and a published Standard run that ended normally, without the four path games. PREREG §7.2 set VC33, SP80, TN36 aside as held-out games, and set G is these three.

## Cost, in billed $

| Set | Runs | Now | Now, with re-runs | From 2027-01-01 | From 2027-01-01, with re-runs |
|---|---:|---:|---:|---:|---:|
| A | 18 | 310 | 354 | 620 | 707 |
| A21 | 21 | 344 | 392 | 687 | 784 |
| B | 24 | 594 | 677 | 1187 | 1354 |
| C | 18 | 437 | 498 | 874 | 997 |
| D | 18 | 524 | 598 | 1049 | 1197 |
| E | 18 | 510 | 581 | 1019 | 1163 |
| F | 5 | 227 | 259 | 454 | 518 |
| G | 3 | 164 | 187 | 328 | 374 |

The re-run allowance is October's share: 14% of the cost and 15% of the hours. Gemini 3.8 Flash's input, cached input and output prices all double on 2027-01-01 (docs/background.md).

**The costs of F and G are high readings.** Some of their runs would reach the 12 h clock, and the table does not cut their cost there. Cut in proportion to the hours, and with re-runs in brackets: F $185 ($211) and G $122 ($139).

## Run hours

| Set | Counted runs | With re-runs |
|---|---:|---:|
| A | 77.7 | 89.4 |
| A21 | 87.0 | 100.0 |
| B | 149.8 | 172.4 |
| C | 103.3 | 118.9 |
| D | 139.3 | 160.3 |
| E | 129.1 | 148.5 |
| F | 48.3 | 55.5 |
| G | 33.5 | 38.6 |

## Elapsed time and latest first start (UTC)

| Set | Runs at once | Busiest stream, run hours | October's pace, days | October's pace, latest first start | R14's pace, days | R14's pace, latest first start |
|---|---:|---:|---:|---|---:|---|
| A | 1 | 77.7 | 4.6 | 2026-12-25 22:05 | 7.3 | 2026-12-23 06:11 |
| A | 2 | 42.5 | 2.5 | 2026-12-27 23:33 | 4.0 | 2026-12-26 12:57 |
| A | 3 | 25.9 | 1.5 | 2026-12-28 22:58 | 2.4 | 2026-12-28 02:13 |
| A21 | 1 | 87.0 | 5.1 | 2026-12-25 09:03 | 8.1 | 2026-12-22 09:26 |
| A21 | 2 | 44.4 | 2.6 | 2026-12-27 20:54 | 4.1 | 2026-12-26 08:44 |
| A21 | 3 | 35.2 | 2.1 | 2026-12-28 09:56 | 3.3 | 2026-12-27 05:29 |
| B | 1 | 149.8 | 8.8 | 2026-12-21 16:36 | 14.0 | 2026-12-16 12:36 |
| B | 2 | 78.6 | 4.6 | 2026-12-25 20:49 | 7.3 | 2026-12-23 04:10 |
| B | 3 | 49.9 | 2.9 | 2026-12-27 13:08 | 4.7 | 2026-12-25 20:22 |
| C | 1 | 103.3 | 6.1 | 2026-12-24 10:01 | 9.6 | 2026-12-20 20:45 |
| C | 2 | 54.2 | 3.2 | 2026-12-27 07:06 | 5.1 | 2026-12-25 10:45 |
| C | 3 | 34.4 | 2.0 | 2026-12-28 10:56 | 3.2 | 2026-12-27 07:05 |
| D | 1 | 139.3 | 8.2 | 2026-12-22 08:15 | 13.0 | 2026-12-17 13:31 |
| D | 2 | 72.6 | 4.3 | 2026-12-26 06:08 | 6.8 | 2026-12-23 18:59 |
| D | 3 | 46.4 | 2.7 | 2026-12-27 18:56 | 4.3 | 2026-12-26 05:36 |
| E | 1 | 129.1 | 7.6 | 2026-12-22 21:45 | 12.1 | 2026-12-18 11:01 |
| E | 2 | 66.4 | 3.9 | 2026-12-26 13:58 | 6.2 | 2026-12-24 07:28 |
| E | 3 | 43.0 | 2.5 | 2026-12-27 22:51 | 4.0 | 2026-12-26 11:50 |
| F | 1 | 48.3 | 2.8 | 2026-12-27 17:55 | 4.5 | 2026-12-26 03:58 |
| F | 2 | 24.3 | 1.4 | 2026-12-29 03:41 | 2.3 | 2026-12-28 09:44 |
| F | 3 | 21.5 | 1.3 | 2026-12-29 17:06 | 2.0 | 2026-12-29 07:07 |
| G | 1 | 33.5 | 2.0 | 2026-12-29 00:13 | 3.1 | 2026-12-28 04:14 |
| G | 2 | 21.5 | 1.3 | 2026-12-29 17:06 | 2.0 | 2026-12-29 07:07 |
| G | 3 | 12.0 | 0.7 | 2026-12-30 10:00 | 1.1 | 2026-12-30 10:00 |

A pace is elapsed over counted run hours: 1.41 in October and 2.24 in R14. It holds the gaps, stops and re-runs of its block. A stream takes whole passes, longest first, so the configs of one pass run one after another in the same stream.

From the latest first start, the last run of the busiest stream still starts by 2026-12-30 10:00 UTC, with nothing to spare. The shortest run is taken to come last, which is the cautious reading. R16's own forecast knows its order, so its dates for A21 are a little later. The launcher allows one ARC run at a time (arc/README.md), and both paces were measured that way. For two or three at once they are assumed to hold for each stream.

## What the runs could show

Simulated with `analysis.r16_forecast`'s model of how runs clear levels: 2,000 drawn truths and 4 sets of new runs for each. The largest standard error is 0.010. The odds depend on the model, and they are a guide for planning.

**On FT09 and CD82, 3 runs per config.** Each range is over the odds with and without ARC's published runs as evidence.

| Step | Sets that test it | Chance that the true mean difference is above 0 | Chance that one exact test at 5% shows it |
|---|---|---|---|
| S1 - S0 (summaries instead of dropping old turns) | B, C, D | 96% to 98% | 58% to 61% |
| S1 - S2 (notes) | A, A21, B, D | 73% to 82% | 25% to 36% |
| S4 - S2 (replay) | A, A21, B, E | 94% to 96% | 49% to 66% |

The test is one-sided, shuffles the two configs' runs within each game, and stands alone, without Holm's correction for several tests. The odds of R16's own two tests with Holm are in `results/r16_forecast/`. A21 has a fourth run per config on FT09, which this table leaves out.

**On the new games, one S1 run each.** The share of the published gap that the new runs recover is their mean score minus the published Standard mean, over the published Adapter mean minus the published Standard mean.

| Set | New runs | Share recovered: median (5% to 95%) | Chance that their mean is above published Standard's |
|---|---|---|---:|
| F | S1 | 38% (-19% to 97%) | 86% |
| F | a new S0 run, for comparison | 5% (-27% to 52%) | 59% |
| G | S1 | 49% (-17% to 135%) | 86% |
| G | a new S0 run, for comparison | 10% (-25% to 80%) | 62% |

The published means are 20.8 (Standard) and 80.3 (Adapter) for set F and 15.4 (Standard) and 70.6 (Adapter) for set G. Each comes from one run per game. The games were chosen for a large published gap, so a new run of any config tends to score above the published Standard run. The comparison rows give a rough idea of how much of that a new Standard run would give. The model corrects neither for how the games were chosen nor for the 12 h clock, which some of these runs would reach, so the shares are probably high. Sets F and G have no new S0 run, so they cannot separate S1's effect from the choice of games. The evidence here is October's runs and the published runs on all nine games, so there is one number and not a range.

**Not in this evidence:** the repeats of G50T's level 1 (`results/r14/20261206T041841Z/summary.json`), where S0 cleared the level in 0 of 3 runs and S1 in 3 of 3. They were stopped after level 1 or 150 actions, and they bear on the loss step.

## Capacity

| Set | Model calls | Input tokens, M | of which cached, M | Output tokens, M | Highest input tokens per minute in a counted run of its configs |
|---|---:|---:|---:|---:|---:|
| A | 3,897 | 403.9 | 220.9 | 41.6 | 372,134 |
| A21 | 4,357 | 448.9 | 250.8 | 47.0 | 372,134 |
| B | 5,292 | 617.4 | 234.6 | 77.1 | 372,134 |
| C | 3,546 | 449.8 | 136.6 | 51.1 | 372,134 |
| D | 4,209 | 491.1 | 171.9 | 72.6 | 294,771 |
| E | 4,224 | 507.4 | 174.5 | 65.8 | 372,134 |
| F | 2,618 | 286.3 | 138.8 | 28.2 | 294,771 |
| G | 1,892 | 207.0 | 100.4 | 20.4 | 294,771 |

Re-runs are not in these totals. Output tokens include thinking. The highest input rate in any counted run was 372,134 tokens per minute (20261007T133444Z-S4-sb26-s1), cached tokens included. It is the mean over that run, so single minutes can be higher. The rates of runs going at once add up.

Over all 30 runs in `results/arc_path` and `results/arc_g50t`, 10 responses were throttled, against 5,403 HTTP requests (8 of 4,564 in arc_path, 2 of 839 in arc_g50t). All of these runs went one at a time.

| Config | Runs | Median seconds per call | Output tokens per call | Highest input tokens per minute |
|---|---:|---:|---:|---:|
| S0 | 10 | 193 | 22,788 | 98,729 |
| S1 | 8 | 39 | 10,741 | 294,771 |
| S2 | 7 | 81 | 13,765 | 180,011 |
| S4 | 5 | 17 | 4,594 | 372,134 |

The seconds are the median over runs of each run's own median call. The tokens are all output tokens over all calls. Both take every run, the replaced ones included, and the last column takes the counted ones.

## One run

| Run | Billed $ | List $ | Hours | Based on |
|---|---:|---:|---:|---|
| FT09 S0 | 48.84 | 49.88 | 12.0 | 20261009T030646Z-S0-ft09-s101 |
| FT09 S1 | 6.13 | 10.73 | 1.6 | 20261010T071105Z-S1-ft09-s1 |
| FT09 S2 | 21.46 | 31.44 | 6.6 | 20261010T202129Z-S2-ft09-s201 |
| FT09 S4 | 6.18 | 11.76 | 1.0 | 20261009T020602Z-S4-ft09-s1 |
| CD82 S0 | 45.73 | 47.78 | 12.0 | 20261008T013832Z-S0-cd82-s1 |
| CD82 S1 | 21.90 | 30.82 | 5.3 | 20261011T053855Z-S1-cd82-s101 |
| CD82 S2 | 30.76 | 42.85 | 8.9 | 20261011T105637Z-S2-cd82-s1 |
| CD82 S4 | 16.87 | 25.41 | 2.5 | 20261006T144656Z-S4-cd82-s1 |
| SB26 S0 | 38.51 | 41.31 | 11.0 | 20261007T143700Z-S0-sb26-s1 |
| SB26 S1 | 13.12 | 17.64 | 1.2 | 20261010T005046Z-S1-sb26-s1 |
| SB26 S2 | 19.48 | 25.41 | 2.6 | 20261012T150200Z-S2-sb26-s1 |
| SB26 S4 | 13.81 | 18.46 | 1.0 | 20261007T133444Z-S4-sb26-s1 |
| R11L S0 | 43.34 | 48.74 | 7.7 | 20261008T134155Z-S0-r11l-s1 |
| R11L S1 | 36.57 | 50.64 | 10.1 | 20261011T205715Z-S1-r11l-s1 |
| R11L S2 | 35.00 | 46.23 | 9.3 | 20261010T103451Z-S2-r11l-s101 |
| R11L S4 | 26.80 | 38.50 | 4.6 | 20261008T212807Z-S4-r11l-s1 |
| AR25 S1 | 21.97 | 32.12 | 2.7 | published Adapter run, scaled |
| VC33 S1 | 27.12 | 48.98 | 9.5 | published Adapter run, scaled |
| SU15 S1 | 40.92 | 59.81 | 12.0 | published Adapter run, scaled |
| SP80 S1 | 50.28 | 82.33 | 12.0 | published Adapter run, scaled |
| TN36 S1 | 86.57 | 112.16 | 12.0 | published Adapter run, scaled |

A path game's run costs and takes what October's counted run of that game and config did. S1 on a new game is the published Adapter run times what our S1 runs cost and took over the published Adapter runs on the four path games. That ratio is 1.29 (1.04 to 1.78 from game to game) for cost and 3.44 (1.99 to 5.81 from game to game) for hours, so a single new game can differ a lot. SU15, SP80, TN36 would pass the 12 h clock at that ratio, and their hours are set to the clock. Their costs are not cut, so they are high readings.

AR25 and SU15 have a published list cost only. It is multiplied by 0.657, the billed over the list cost of the seven games that have both.

The harness ends a run at $120 at list prices (D22). The highest expected list cost is TN36 S1's $112. At the doubled prices SP80 S1 and TN36 S1 would pass that limit, so the costs from January 1 assume a higher one.

## What this rests on

Every number assumes that the model served has not changed since October, that every seed ends with a counted run, and that a new run costs and takes what one earlier run did. Each path game and config has only one counted run, and S1 has none on the new games, so the real costs and hours will scatter around these. October's S1 runs on FT09 and SB26 played under a smaller summary budget than the current profile (PREREG §17.7).

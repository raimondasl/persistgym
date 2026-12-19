# R16 forecast for the first 18 of R16's 21 runs (FT09 3, CD82 3 per config), as if the runs stopped there by a decision made before the first one: cost, time and the chance of each outcome ($0)

## Cost and hours

18 counted runs, each at the cost and hours of October's counted run of the same game and config.

| | Billed $ | Run hours |
|---|---:|---:|
| one CD82 S1 run (20261011T053855Z-S1-cd82-s101) | 21.90 | 5.3 |
| one CD82 S2 run (20261011T105637Z-S2-cd82-s1) | 30.76 | 8.9 |
| one CD82 S4 run (20261006T144656Z-S4-cd82-s1) | 16.87 | 2.5 |
| one FT09 S1 run (20261010T071105Z-S1-ft09-s1) | 6.13 | 1.6 |
| one FT09 S2 run (20261010T202129Z-S2-ft09-s201) | 21.46 | 6.6 |
| one FT09 S4 run (20261009T020602Z-S4-ft09-s1) | 6.18 | 1.0 |
| one pass of FT09 | 33.77 | 9.3 |
| one pass of CD82 | 69.53 | 16.6 |
| **all counted runs** | 309.90 | 77.7 |
| with re-runs (+14% cost and +15% hours, October's share) | 353.53 | 89.4 |
| bad case (+33%, a judgement) | 412.17 | 103.3 |

October's share leaves out the three runs that S2's summarizer failure ended, which R7 fixed. In R14 the re-runs' share was 17% of the counted cost. R16 re-runs only after an outside cause, so these shares are stand-ins.

## Elapsed time

| Pace | Elapsed over counted hours | All runs take | Latest first start (UTC) |
|---|---:|---:|---|
| October | 137.1 / 97.5 = 1.41 | 109 h (4.6 days) | 2026-12-26 00:11 |
| R14 | 70.3 / 31.4 = 2.24 | 174 h (7.3 days) | 2026-12-23 09:31 |

From the latest first start, the last run still starts by 2026-12-30 10:00 UTC, with nothing to spare. The paces already hold their own blocks' re-runs, gaps and stops.

## Money

- **Phase 1b:** $627.21 spent of $1,210, so $582.79 is left.
- **Block 11-r16:** $580. With all of it spent, phase 1b would be at $1,207.21 and the project at $1,859.91.
- **Room:** a run needs $120 when it starts, so the last run can start only if the runs before it cost at most $460. They are expected to cost $293, $334 with re-runs and $390 in the bad case.

## The chance of each outcome

Simulated for exactly this design with `analysis.r16`'s own tests: 2,000 drawn truths and 4 sets of 18 runs for each, with and without ARC's published runs as evidence. How much configs, levels and games may differ (the scale) is learned from the runs. The largest standard error is 0.011. The odds depend on the model, and they are a guide for planning.

| Outcome | Range | with published runs, learned scale | without published runs, learned scale |
|---|---|---:|---:|
| both repeated | 19% to 33% | 19% | 33% |
| only replay repeated | 22% to 25% | 22% | 25% |
| only notes repeated | 3% | 3% | 3% |
| neither repeated | 39% to 57% | 57% | 39% |
| the notes step repeated, with or without the other | 22% to 36% | 22% | 36% |
| the replay step repeated, with or without the other | 40% to 58% | 40% | 58% |

The scale the runs point to, as the median with the 5th to 95th percentile: 1.06 (0.52 to 2.05) with published runs, 1.83 (0.81 to 3.52) without published runs.

**With the scale fixed instead,** to show how much it moves the odds. The first estimate of these odds, made before R16 was written, used fixed scales of 1 and 2.

| Outcome | Range | with published runs, scale 0.5 | without published runs, scale 0.5 | with published runs, scale 1 | without published runs, scale 1 | with published runs, scale 2 | without published runs, scale 2 |
|---|---|---:|---:|---:|---:|---:|---:|
| both repeated | 6% to 35% | 6% | 6% | 15% | 14% | 35% | 33% |
| only replay repeated | 10% to 28% | 13% | 10% | 22% | 19% | 26% | 28% |
| only notes repeated | 3% to 4% | 3% | 4% | 3% | 4% | 3% | 3% |
| neither repeated | 36% to 81% | 77% | 81% | 59% | 62% | 36% | 36% |
| the notes step repeated, with or without the other | 9% to 38% | 9% | 10% | 19% | 18% | 38% | 36% |
| the replay step repeated, with or without the other | 16% to 61% | 20% | 16% | 37% | 33% | 61% | 61% |

## Checks of the test and the interval

- **The 90% interval of the notes step** holds the true step in 90% to 91% of the simulated sets. Its median half width is 29 to 33 points. There is none in 0.0% of the sets.
- **The 90% interval of the replay step** holds the true step in 90% to 91% of the simulated sets. Its median half width is 28 to 32 points.
- **Three equally good configs:** at least one step is wrongly called repeated in 2.9% to 3.7% of the sets. The tests allow at most 5%.
- **The chains:** across chains, a level's logit at the end correlates with its value halfway by at most 0.07. A value near 0 means that the chains had forgotten their start.

## What the simulated truths look like

Mean expected score per cell, and the mean true step with its 5th to 95th percentile.

| | with published runs, learned scale | without published runs, learned scale | with published runs, scale 0.5 | without published runs, scale 0.5 | with published runs, scale 1 | without published runs, scale 1 | with published runs, scale 2 | without published runs, scale 2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FT09 S1 | 75 | 84 | 59 | 59 | 76 | 75 | 87 | 86 |
| FT09 S2 | 61 | 60 | 55 | 54 | 63 | 61 | 63 | 60 |
| FT09 S4 | 86 | 87 | 74 | 65 | 87 | 80 | 94 | 89 |
| CD82 S1 | 31 | 30 | 31 | 32 | 31 | 32 | 30 | 29 |
| CD82 S2 | 25 | 22 | 29 | 29 | 25 | 28 | 20 | 22 |
| CD82 S4 | 51 | 60 | 46 | 44 | 51 | 54 | 54 | 62 |
| true notes step | +10 (-19 to +37) | +16 (-13 to +41) | +4 (-24 to +29) | +4 (-22 to +29) | +10 (-19 to +35) | +9 (-21 to +35) | +17 (-10 to +41) | +17 (-11 to +42) |
| true replay step | +25 (+1 to +49) | +33 (+4 to +57) | +18 (-5 to +40) | +13 (-13 to +38) | +25 (-0 to +49) | +23 (-6 to +49) | +32 (+7 to +55) | +34 (+7 to +57) |

October's counted runs gave +55 for the notes step and +71 for the replay step on these two games. The model expects less, because each cell has only one to three runs and its prior pulls the configs together. It assumes that every seed ends with a counted run, that the model served has not changed since October, and that runs of one config on one game are alike and independent.

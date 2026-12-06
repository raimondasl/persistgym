# R14: G50T's level 1 under S0, S1 and one S4 check (FINAL)

Generated 2026-12-06T04:18:41+00:00 at 648962578a34. PREREG.md §17.14 (amendment R14), PREREG version 1.0. Descriptive only: no test of significance.

**S4 gate:** passed (run 20261203T055939Z-S4-g50t-s1).

**Reading 3.** a = 0 and b ≥ 2: consistent with an effect of S1's loss policy. With no difference between the arms, this pattern has a chance of at most about 0.08.
(No unknown.)

| Arm | Registered | Clears | No clear | Censored | Pending | Missing |
|---|---:|---:|---:|---:|---:|---:|
| S4 | 1 | 1 | 0 | 0 | 0 | 0 |
| S0 | 3 | 0 | 3 | 0 | 0 | 0 |
| S1 | 3 | 3 | 0 | 0 | 0 | 0 |

a = 0 of 3 (S0), b = 3 of 3 (S1), side by side.

**Actions to clear level 1** (counted runs that cleared it): S4 [47], S0 [none], S1 [35, 34, 71].

**Originals as is** (each chain's original run in place of its re-run, as is (D19)): reading 3 (no unknown).

## Runs

| Run | Arm | Counted | Ending | Actions | Level 1 at | Billed $ | List $ | Guard $ | Hours | Model |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 20261203T055939Z-S4-g50t-s1 | S4 | yes | cleared | 47 | 47 | 6.32 | 8.16 | 38.10 | 0.71 | gemini-3.8-flash |
| 20261203T160639Z-S0-g50t-s1 | S0 | yes | 150 actions | 150 | - | 24.10 | 27.18 | 42.20 | 8.64 | gemini-3.8-flash |
| 20261204T004553Z-S1-g50t-s1 | S1 | yes | cleared | 35 | 35 | 5.71 | 6.82 | 46.10 | 1.02 | gemini-3.8-flash |
| 20261204T014752Z-S1-g50t-s2 | S1 | yes | cleared | 34 | 34 | 6.02 | 7.00 | 46.10 | 1.35 | gemini-3.8-flash |
| 20261204T030905Z-S0-g50t-s2 | S0 | no | error | 39 | - | 5.92 | 6.53 | 42.20 | - | gemini-3.8-flash |
| 20261204T164618Z-S0-g50t-s102 | S0 | yes | 150 actions | 150 | - | 24.63 | 27.90 | 42.20 | 9.46 | gemini-3.8-flash |
| 20261205T021439Z-S0-g50t-s3 | S0 | no | error | - | - | 11.49 | 13.35 | 42.20 | - | gemini-3.8-flash |
| 20261205T180220Z-S0-g50t-s103 | S0 | yes | 150 actions | 150 | - | 23.75 | 26.84 | 42.20 | 8.33 | gemini-3.8-flash |
| 20261206T022315Z-S1-g50t-s3 | S1 | yes | cleared | 71 | 71 | 11.31 | 13.83 | 46.10 | 1.86 | gemini-3.8-flash |

**Order:** registered S4, S0, S1, S1, S0, S0, S1. As registered.

## Warnings and flags

- 20261204T030905Z-S0-g50t-s2: scorecard unreadable (no scorecard.json): ending UNKNOWN (§0.3 line 2)
- 20261205T021439Z-S0-g50t-s3: scorecard unreadable (no scorecard.json): ending UNKNOWN (§0.3 line 2)

## What this does not show

For Gemini 3.8 Flash on G50T's level 1, the reading says whether S1's loss policy instead of S0's changes success within 150 actions. It does not show:
- the other models' behaviour, only Gemini 3.8 Flash's at high thinking;
- which part of S1's loss policy matters: the summaries, their extra compute, or the trigger threshold;
- whether the summaries keep the exact move log (a separate $0 reading of the recordings);
- later levels, or other thinking levels;
- another harness revision (ARC has not published its own);
- a share of G50T's published gap;
- a result free of selection, since G50T was chosen after the real-play counts were seen;
- more than a direction, since 3 runs per arm only show an all-or-none pattern.

Not computed here: whether S1's summaries keep the move log, and the window and notes in S0's own recordings (both read the recordings).

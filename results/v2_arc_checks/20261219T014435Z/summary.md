# Three checks of the ARC path runs for preprint v2 (descriptive)

Computed 2026-12-19T01:44:35+00:00 at commit b35dbd7 (dirty: False) by `analysis/v2_arc_checks.py`. The method was written on 2026-12-18, after the results were known. These are descriptive checks, not tests.

Runs: each configuration's counted run on the path games (FT09, SB26, R11L, CD82), the runs of the H4 output below. The replaced runs are given apart.

## 1. Unusable replies per call

An unusable reply is a log line "Could not parse action from response" or "Unusable API response" (attempt n/m). A call is a saved step or an unusable reply.

| Configuration | Runs | Steps | Unusable (parse, API) | Calls | Rate |
|---|---:|---:|---|---:|---:|
| S0 | 4 | 1052 | 21 (14, 7) | 1073 | 1.96% |
| S1 | 4 | 758 | 22 (11, 11) | 780 | 2.82% |
| S2 | 4 | 977 | 17 (8, 9) | 994 | 1.71% |
| S4 | 4 | 737 | 0 (0, 0) | 737 | 0.00% |
| S0 (replaced) | 1 | 236 | 0 (0, 0) | 236 | 0.00% |
| S1 (replaced) | 1 | 87 | 12 (9, 3) | 99 | 12.12% |
| S2 (replaced) | 3 | 189 | 1 (0, 1) | 190 | 0.53% |

v1 gave S1 22, S2 17 and S4 0 unusable replies, with 737 S4 steps. Found: S1 22, S2 17, S4 0 with 737 S4 steps. **v1 reproduced: yes.**

Checks: step files and the log's saved steps agree in every run: yes. Log lines that name a phrase but do not match the whole pattern: 0.

| Run | Game | Config | Counted | Steps | Unusable (parse, API) | Calls | Rate |
|---|---|---|---|---:|---|---:|---:|
| `20261006T144656Z-S4-cd82-s1` | CD82 | S4 | True | 206 | 0 (0, 0) | 206 | 0.00% |
| `20261006T171726Z-S0-ft09-s1` | FT09 | S0 | False | 236 | 0 (0, 0) | 236 | 0.00% |
| `20261007T133444Z-S4-sb26-s1` | SB26 | S4 | True | 138 | 0 (0, 0) | 138 | 0.00% |
| `20261007T143700Z-S0-sb26-s1` | SB26 | S0 | True | 238 | 8 (7, 1) | 246 | 3.25% |
| `20261008T013832Z-S0-cd82-s1` | CD82 | S0 | True | 235 | 8 (4, 4) | 243 | 3.29% |
| `20261008T134155Z-S0-r11l-s1` | R11L | S0 | True | 365 | 1 (1, 0) | 366 | 0.27% |
| `20261008T212807Z-S4-r11l-s1` | R11L | S4 | True | 281 | 0 (0, 0) | 281 | 0.00% |
| `20261009T020602Z-S4-ft09-s1` | FT09 | S4 | True | 112 | 0 (0, 0) | 112 | 0.00% |
| `20261009T030646Z-S0-ft09-s101` | FT09 | S0 | True | 214 | 4 (2, 2) | 218 | 1.83% |
| `20261010T005046Z-S1-sb26-s1` | SB26 | S1 | True | 131 | 0 (0, 0) | 131 | 0.00% |
| `20261010T020247Z-S2-ft09-s1` | FT09 | S2 | False | 49 | 0 (0, 0) | 49 | 0.00% |
| `20261010T030159Z-S2-ft09-s101` | FT09 | S2 | False | 112 | 1 (0, 1) | 113 | 0.89% |
| `20261010T071105Z-S1-ft09-s1` | FT09 | S1 | True | 92 | 1 (1, 0) | 93 | 1.08% |
| `20261010T084933Z-S2-r11l-s1` | R11L | S2 | False | 28 | 0 (0, 0) | 28 | 0.00% |
| `20261010T103451Z-S2-r11l-s101` | R11L | S2 | True | 286 | 3 (2, 1) | 289 | 1.04% |
| `20261010T202129Z-S2-ft09-s201` | FT09 | S2 | True | 219 | 1 (1, 0) | 220 | 0.45% |
| `20261011T030015Z-S1-cd82-s1` | CD82 | S1 | False | 87 | 12 (9, 3) | 99 | 12.12% |
| `20261011T053855Z-S1-cd82-s101` | CD82 | S1 | True | 210 | 14 (7, 7) | 224 | 6.25% |
| `20261011T105637Z-S2-cd82-s1` | CD82 | S2 | True | 297 | 12 (5, 7) | 309 | 3.88% |
| `20261011T205715Z-S1-r11l-s1` | R11L | S1 | True | 325 | 7 (3, 4) | 332 | 2.11% |
| `20261012T150200Z-S2-sb26-s1` | SB26 | S2 | True | 175 | 1 (0, 1) | 176 | 0.57% |

## 2. Visible reasoning

A reasoning-format reply starts, after leading whitespace, with the word `thought` followed by a line break or the end of the text. A step has no reasoning tokens when `usage.reasoning_tokens` is missing, null or 0.

Counted R11L S0 run `20261008T134155Z-S0-r11l-s1`:

- Steps: 365 (the last is step 365).
- Reasoning-format replies: 326. The first is at step 36 and the last at step 365.
- From the first such step to the run's last step: 330 steps, of which 326 have a reasoning-format reply.
- Steps without reasoning tokens: 329 in all, 329 from the first such step on.
- Beside them: 4 null replies, and 325 reasoning-format replies without reasoning tokens.

Every other counted run has none (expected): no. Runs with some: 20261010T103451Z-S2-r11l-s101.

| Run | Config | Counted | Steps | Reasoning-format | First, last step | No reasoning tokens | Null replies |
|---|---|---|---:|---:|---|---:|---:|
| `20261008T134155Z-S0-r11l-s1` | S0 | True | 365 | 326 | 36, 365 | 329 | 4 |
| `20261006T144656Z-S4-cd82-s1` | S4 | True | 206 | 0 | - | 0 | 0 |
| `20261007T133444Z-S4-sb26-s1` | S4 | True | 138 | 0 | - | 0 | 0 |
| `20261007T143700Z-S0-sb26-s1` | S0 | True | 238 | 0 | - | 4 | 0 |
| `20261008T013832Z-S0-cd82-s1` | S0 | True | 235 | 0 | - | 0 | 0 |
| `20261008T212807Z-S4-r11l-s1` | S4 | True | 281 | 0 | - | 4 | 4 |
| `20261009T020602Z-S4-ft09-s1` | S4 | True | 112 | 0 | - | 0 | 0 |
| `20261009T030646Z-S0-ft09-s101` | S0 | True | 214 | 0 | - | 2 | 0 |
| `20261010T005046Z-S1-sb26-s1` | S1 | True | 131 | 0 | - | 5 | 0 |
| `20261010T071105Z-S1-ft09-s1` | S1 | True | 92 | 0 | - | 7 | 0 |
| `20261010T103451Z-S2-r11l-s101` | S2 | True | 286 | 7 | 56, 267 | 9 | 4 |
| `20261010T202129Z-S2-ft09-s201` | S2 | True | 219 | 0 | - | 10 | 0 |
| `20261011T053855Z-S1-cd82-s101` | S1 | True | 210 | 0 | - | 6 | 0 |
| `20261011T105637Z-S2-cd82-s1` | S2 | True | 297 | 0 | - | 9 | 0 |
| `20261011T205715Z-S1-r11l-s1` | S1 | True | 325 | 0 | - | 7 | 4 |
| `20261012T150200Z-S2-sb26-s1` | S2 | True | 175 | 0 | - | 1 | 0 |
| `20261006T171726Z-S0-ft09-s1` | S0 | False | 236 | 0 | - | 32 | 0 |
| `20261010T020247Z-S2-ft09-s1` | S2 | False | 49 | 0 | - | 2 | 0 |
| `20261010T030159Z-S2-ft09-s101` | S2 | False | 112 | 0 | - | 2 | 0 |
| `20261010T084933Z-S2-r11l-s1` | S2 | False | 28 | 0 | - | 1 | 1 |
| `20261011T030015Z-S1-cd82-s1` | S1 | False | 87 | 1 | 36, 36 | 3 | 0 |

## 3. R11L's part in the loss-policy share

From `results/arc_h4/20261012T174002Z/h4.json`: G = 62.59 and σ_loss = 0.860. A game's term is (RHAE_S1 − RHAE_S0) / (4 G), and the 4 terms sum to σ_loss: FT09 0.327, SB26 0.378, R11L 0.019, CD82 0.136.

- R11L's term: (11.21 − 6.45) / (4 × 62.59) = 0.019.
- σ_loss without that term (G unchanged): 0.841.
- σ_loss with R11L left out (means and G over the other 3 games, G = 80.84): 0.868.

Checks (recomputed against the output's own values): G agrees, sigma_loss agrees, terms_sum agrees, G_left_out agrees.

## What it does not show

- **Not a test.** The method was written after the results were known, and the counts are descriptive. One counted run per game and configuration.
- **Unusable replies are what the log names.** Other warnings (for example a provider's incomplete responses) and failed summary requests are not counted, and a reply the harness parsed into an action counts as usable whatever it says.
- **The reasoning format is a text pattern.** It finds replies that start with the word `thought` on its own line. It does not show where the model's reasoning went, whether it changed play, or why the provider returned it there.
- **R11L's term is arithmetic on the H4 output.** It does not show what σ_loss would be with other runs or games, and the leave-one-out value changes G as well.

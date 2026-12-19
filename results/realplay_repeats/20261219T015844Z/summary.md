# Repeated moves at the edge of the Standard window

Definitions: `arc/realplay/REPEATS.md` (sha256 `e7a39ebed27308ef`). Exploratory: the question and the test were chosen after a look at the same recordings. Every number below comes from `arc/realplay/repeats.py`.

## Coverage

The count read 136 recordings of the Standard harness, out of 247 cached recordings. Of the others, 111 are Provider Adapter runs and 0 have no known configuration. The recordings read come from 25 games and 6 configurations.

They hold 74499 lines (0 without a frame) and 73253 calls. D10 measures the window of 72962 calls and not of 291. Of the measured calls, 19 are flagged non-monotone by D10-e and still count as measured.

There are 9202 no-op tries and 12892 returns, 12862 of them on measured calls. The count has 28066 rows (a return on a measured call and a known action at distance 2 or more) from 24 games. Of these, 2822 are just in view, 1723 just dropped and 23521 at other margins. 19 rows come from non-monotone calls.

## H1. Rates

Just in view (margin 0 to 2), the return repeated the known action in 33 of 2822 rows (1.2%). Just dropped (margin -1 to -3), it repeated it in 267 of 1723 rows (15.5%).

## H2. The paired difference

Over 392 strata with rows on both sides (2850 rows) in 15 games, the Mantel-Haenszel risk difference (just dropped minus just in view) is +18.3 percentage points. Its 95% bootstrap interval is +12.2 to +24.0 points (10,000 resamples of the 15 games, seed 20261218).

## H3. Per game

Of the 15 games with strata on both sides, 13 have an estimate above 0, 0 below 0 and 2 exactly 0.

| Game | Strata | Estimate (pp) | Just in view | Just dropped |
|---|---:|---:|---|---|
| bp35-0a0ad940 | 11 | +13.6 | 0 of 42 rows (0.0%) | 3 of 25 rows (12.0%) |
| cd82-fb555c5d | 43 | +23.3 | 5 of 308 rows (1.6%) | 37 of 180 rows (20.6%) |
| dc22-fdcac232 | 58 | +12.7 | 3 of 322 rows (0.9%) | 17 of 241 rows (7.1%) |
| ft09-0d8bbf25 | 4 | +22.5 | 0 of 10 rows (0.0%) | 2 of 10 rows (20.0%) |
| g50t-5849a774 | 8 | +54.6 | 2 of 84 rows (2.4%) | 24 of 64 rows (37.5%) |
| ka59-38d34dbb | 1 | +0.0 | 0 of 11 rows (0.0%) | 1 of 9 rows (11.1%) |
| lf52-271a04aa | 98 | +13.4 | 10 of 874 rows (1.1%) | 47 of 404 rows (11.6%) |
| m0r0-492f87ba | 10 | +6.2 | 1 of 51 rows (2.0%) | 6 of 41 rows (14.6%) |
| s5i5-18d95033 | 18 | +4.1 | 1 of 100 rows (1.0%) | 2 of 32 rows (6.2%) |
| sb26-7fbdac44 | 1 | +0.0 | 0 of 43 rows (0.0%) | 0 of 1 rows (0.0%) |
| sk48-d8078629 | 14 | +6.8 | 3 of 64 rows (4.7%) | 3 of 36 rows (8.3%) |
| sp80-589a99af | 4 | +45.2 | 2 of 41 rows (4.9%) | 5 of 19 rows (26.3%) |
| su15-1944f8ab | 89 | +26.1 | 6 of 508 rows (1.2%) | 93 of 450 rows (20.7%) |
| tn36-ef4dde99 | 10 | +10.1 | 0 of 82 rows (0.0%) | 21 of 105 rows (20.0%) |
| vc33-5430563c | 23 | +9.2 | 0 of 251 rows (0.0%) | 5 of 84 rows (6.0%) |

## H4. Without the heaviest games

Without the 5 games with the most repeats among the just-dropped rows (su15-1944f8ab (93), lf52-271a04aa (47), cd82-fb555c5d (37), g50t-5849a774 (24), tn36-ef4dde99 (21)), the return repeated the known action in 10 of 966 rows (1.0%) just in view and in 45 of 520 rows (8.7%) just dropped. The paired difference is +10.3 points (95% interval +6.8 to +14.0) over 144 strata in 10 games.

## H5. Share of calls

Of 73253 Standard calls, 2068 (2.8%) repeat a known action whose latest no-op try's observation had been dropped. Another 368 repeat a known action whose latest try was still in view. 7 calls repeat a known action but are not measured by D10. They are not in the numerator, and neither is any other of the 291 unmeasured calls.

## H6. Per configuration

Not a comparison of models: the configurations reached different screens.

| Configuration | Runs | Calls | Measured | Just in view | Just dropped |
|---|---:|---:|---:|---|---|
| anthropic-claude-opus-5-high | 25 | 10189 | 10189 | 10 of 371 rows (2.7%) | 39 of 245 rows (15.9%) |
| google-gemini-3-8-flash-high | 11 | 2232 | 1943 | 2 of 97 rows (2.1%) | 14 of 72 rows (19.4%) |
| openai-gpt-6-1-sol-low | 25 | 10536 | 10535 | 7 of 637 rows (1.1%) | 65 of 360 rows (18.1%) |
| openai-gpt-6-1-sol-medium | 25 | 15740 | 15740 | 9 of 899 rows (1.0%) | 96 of 516 rows (18.6%) |
| openai-gpt-6-astra-high | 25 | 13976 | 13975 | 0 of 254 rows (0.0%) | 9 of 153 rows (5.9%) |
| openai-gpt-6-astra-low | 25 | 20580 | 20580 | 5 of 564 rows (0.9%) | 44 of 377 rows (11.7%) |

## Added after review: the edge or the time since the try

The just-dropped rows come a few steps later after their try than the just-in-view rows. These two readings were added on 2026-12-18 after a review pointed that out (REPEATS.md, last section).

| Margin | -6 | -5 | -4 | -3 | -2 | -1 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Repeats | 34/266 | 32/271 | 67/362 | 77/479 | 84/500 | 106/744 | 12/1086 | 13/1017 | 8/719 | 11/568 | 11/834 | 14/769 | 8/526 |

At the same number of steps since the try (2 to 13), the try's step was still in view in 225 of 7637 rows (2.9%) and dropped in 481 of 2971 rows (16.2%). Matched on game and exact distance (71 strata in 16 games), the difference is +11.1 points, 95% interval +8.2 to +15.8.


## Rules applied

- R1: 30 returns on calls D10 does not measure are left out, with 33 pairs at distance 2 or more.
- R2: 8864 pairs at distance 1 on measured returns are left out.
- R3: this file and summary.json hold counts, rates and game-level estimates only.

## What it does not show

- That these repeats cost levels, or that they explain any part of the gap between harnesses.
- That a run did not remember the try in some other way, such as in its notes.
- What happens in hidden state: "nothing happened" is read from the visible screen.
- A result free of selection: the test was chosen after the data had been looked at.
- Anything about the Provider Adapter, whose context is not measured here.

"""What R16's runs should cost and take, and how likely each outcome is (PREREG §17.16; $0).

Run: ``uv run python -m analysis.r16_forecast [--first-runs N] [--no-write]``. It makes no call and reads
committed files only: ``results/arc_path`` and ``results/arc_g50t`` (``meta.json`` and
``scorecard.json``), ``results/arc_public_ops/20261001T185155Z/per_run.csv`` and
``results/costs.csv``. It writes ``results/r16_forecast/<UTC>/forecast.json``, ``summary.md``
and ``meta.json``. It takes several minutes on one core, so start it at below-normal priority.

**The design** is R16's 21 runs (`arc.r16.ORDER`), or with ``--first-runs N`` only the first N of
them in that order, as if the runs stopped there by a decision made before the first run (PREREG
§17.16, change 5). Everything below is then about those N runs.

**1. Cost and hours.** Each of the design's runs is expected to cost and take what
October's counted run of the same game and config did (``cost_usd.billed_est`` and
``wall_clock_s``). Two allowances are added to that:

* **re-runs:** October's own share. It is what the replaced runs cost (or took) over what the
  counted runs did, on all four games and all configs, without the three runs that S2's
  summarizer failure ended (`SUMMARY_FAILURES`), because R7 fixed that. R14's share is shown
  beside it. R16 re-runs only after an outside cause, so this is a stand-in for a rate that
  nobody has measured.
* **bad case:** the runs cost and take 33% more than October's (`BAD_CASE`), re-runs included.
  This is a judgement, not a measurement.

**2. Elapsed time.** A pace is elapsed over counted hours. Elapsed is from the first start to the
last finish of a block's runs, so it holds the gaps, the re-runs and the stops. Counted is the
sum of ``wall_clock_s`` over the runs that no other run replaces. October's pace sums both over
the path's two blocks (`OCTOBER_BLOCKS`). R14's is over ``results/arc_g50t``. No re-run
allowance is added to an elapsed time, since the paces already hold their own re-runs.

**3. Money.** Phase 1b's spend to date from ``results/costs.csv``, the block and the cap. A run
needs $120 of room when it starts (D22), so the block can fund the last run only if the runs
before it cost at most the block less $120.

**4. The chance of each outcome,** by simulation of exactly this design, read with
`analysis.r16`'s own tests and intervals.

* **The truth model.** A run plays its game level by level and stops at the first level it does
  not clear. The chance of clearing a level is logistic: logit p = config + level of the game +
  config x game. The priors are normal, with means 1, 0 and 0 and standard deviations 1.5, 1.5
  and 1.2 times a scale.
* **The scale is learned from the runs.** It says how much configs, levels and games may differ,
  and the odds depend on it more than on anything else. So it has a prior of its own,
  log-uniform from 0.25 to 4 (`SCALE_RANGE`), and each truth is drawn with its own scale.
* **The evidence.** All 21 October runs on the four path games, the replaced ones included, and
  in half of the sets ARC's eight published high-effort runs on those games (Standard read as S0,
  Provider Adapter as S4). Each cleared level counts as a success, and the level a run ended
  on as a failure. S1's own error endings on CD82 count as such failures, as they do in R16.
  S2's three summarizer failures do not: those runs tell what they cleared and no more.
* **The draws.** `CHAINS` independent Metropolis chains of `STEPS` steps, one truth from the end
  of each. `REPS` sets of 21 runs are simulated for each truth. A cleared level's score is drawn
  from the observed scores of that level: with even odds from the config's own, if it has any, or
  from every config's.
* **The sets** (`SETS`): with and without the published runs. Every probability is reported as
  its range over the two, never as one number.
* **Fixed scales beside them** (`FIXED`): 0.5, 1 and 2, with and without the published runs, to
  show how much the scale moves the odds. The first estimate of these odds (2026-12-16, before R16
  was written) used fixed scales of 1 and 2.
* **Checks.** How often the 90% interval holds the true step, its half width, and how often the
  tests call at least one step "repeated" when all three configs are equally good. `mixing` says
  whether the chains ran long enough.

The standard errors treat each truth as one observation. They cover the simulation's noise only.
The probabilities depend on the model and its priors. They are a guide for planning. The
simulation assumes that every seed ends with a counted run, that nothing about the model served
has changed since October, and that runs of one config on one game are alike and independent.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import scipy

from analysis import arc_action_matched as am
from analysis import r16 as reading
from arc import r16
from common import costs, runmeta

RESULTS = runmeta.REPO_ROOT / "results"
OUT_NAME = "r16_forecast"
PUBLISHED = "arc_public_ops/20261001T185155Z/per_run.csv"
R14_EXPERIMENT = "arc_g50t"
OCTOBER_BLOCKS = ("2-arc-seed1", "3-arc")

PHASE = "1b"
BLOCK_USD = 580.0                       # block 11-r16's limit (PLAN §32, amendment A17)
ROOM_USD = 120.0                        # D22: the room a run needs when it starts
BAD_CASE = 0.33                         # a judgement (module docstring)

# The runs that S2's summarizer failure ended, which amendment R7 fixed (PREREG §17.7).
SUMMARY_FAILURES = ("20261010T020247Z-S2-ft09-s1", "20261010T030159Z-S2-ft09-s101",
                    "20261010T084933Z-S2-r11l-s1")

GAMES = ("ft09", "cd82", "sb26", "r11l")
ARMS = ("S0", "S1", "S2", "S4")
PUBLISHED_ARMS = {"standard": "S0", "provider_adapter": "S4"}
PRIOR_MEAN = 1.0                        # of the config effect, on the logit scale
PRIOR_SD = {"arm": 1.5, "level": 1.5, "arm_by_game": 1.2}       # times the scale
PROPOSAL_SD = {"arm": 0.9, "level": 1.3, "arm_by_game": 1.2}    # times the scale
NO_SCORE_SEEN = 70.0                    # a cleared level's score where none was observed
SCALE_RANGE = (0.25, 4.0)               # the learned scale's log-uniform prior
SCALE_JUMP = {"spread": 0.15, "stretch": 0.25}  # of log scale, per kind of move
SEED = 20261216
CHAINS, STEPS, REPS = 2000, 1500, 4
MEAN_DRAWS = 200_000                    # draws behind each expected score (`Play.mean_by_cleared`)
MAX_SE = 0.015
OUTPUTS = ("forecast.json", "summary.md")


@dataclass(frozen=True)
class Assumptions:
    published: bool                     # whether ARC's published high-effort runs are evidence
    scale: float | None                 # the prior scale, or None: learned from the runs

    @property
    def label(self) -> str:
        scale = "learned scale" if self.scale is None else f"scale {self.scale:g}"
        return f"{'with' if self.published else 'without'} published runs, {scale}"


SETS = tuple(Assumptions(p, None) for p in (True, False))
FIXED = tuple(Assumptions(p, s) for s in (0.5, 1.0, 2.0) for p in (True, False))


# --- cost, time and money --------------------------------------------------------------------

def october_runs(results: Path = RESULTS) -> list[am.Run]:
    """Every October path run. Raises ValueError if one cannot be read."""
    runs, skipped = am.collect(am.run_folders(results / r16.PATH_EXPERIMENT))
    if skipped or not runs:
        raise ValueError(f"October's path runs cannot all be read: {skipped or 'no run'}")
    return runs


def cell_costs(runs: Iterable[am.Run]) -> dict[tuple[str, str], dict]:
    """(game, config) -> the run ID, billed cost and hours of October's counted run. Raises
    ValueError unless each of R16's cells has exactly one."""
    out: dict[tuple[str, str], dict] = {}
    for r in runs:
        cell = (r.game.lower(), r.config)
        if r.counted and cell[0] in r16.GAMES and cell[1] in r16.ARMS:
            if cell in out:
                raise ValueError(f"two counted runs of {cell}: {out[cell]['run_id']}, {r.run_id}")
            out[cell] = {"run_id": r.run_id, "usd": r.cost_billed_usd,
                         "hours": r.wall_clock_s / 3600}
    missing = {(g, a) for g in r16.GAMES for a in r16.ARMS} - set(out)
    if missing:
        raise ValueError(f"no counted October run of {sorted(missing)}")
    return out


def rerun_share(runs: Iterable[am.Run]) -> dict[str, float]:
    """What the replaced runs cost and took, over what the counted ones did, without S2's
    summarizer failures (module docstring, 1)."""
    runs = list(runs)
    counted = [r for r in runs if r.counted]
    lost = [r for r in runs if not r.counted and r.run_id not in SUMMARY_FAILURES]
    return {"usd": sum(r.cost_billed_usd for r in lost) / sum(r.cost_billed_usd for r in counted),
            "hours": sum(r.wall_clock_s for r in lost) / sum(r.wall_clock_s for r in counted)}


def design_cost(cells: Mapping[tuple[str, str], Mapping], share: Mapping[str, float],
                runs: Sequence[tuple[str, str, int]] = r16.ORDER) -> dict:
    """The design's cost and hours per pass and in all, and with each allowance. `runs` is the
    design: R16's order, or a start of it."""
    def total(units: Iterable[tuple[str, str]]) -> dict[str, float]:
        units = list(units)
        return {k: math.fsum(cells[u][k] for u in units) for k in ("usd", "hours")}

    units = [(game, arm) for game, arm, _ in runs]
    in_all, before_last = total(units), total(units[:-1])["usd"]
    grow = {"total": {"usd": 1.0, "hours": 1.0},
            "with_reruns": {k: 1 + share[k] for k in ("usd", "hours")},
            "bad_case": {k: 1 + BAD_CASE for k in ("usd", "hours")}}
    return {
        "runs": len(runs),
        "per_run": {f"{g} {a}": dict(v) for (g, a), v in sorted(cells.items())},
        "per_pass": {g: total((g, a) for a in r16.ARMS) for g in r16.GAMES},
        **{case: {k: v * x[k] for k, v in in_all.items()} for case, x in grow.items()},
        "before_last_run_usd": {case: before_last * x["usd"] for case, x in grow.items()},
        "rerun_share": dict(share), "bad_case_share": BAD_CASE,
    }


def _time(meta: Mapping[str, Any], key: str) -> datetime:
    t = datetime.fromisoformat(meta[key])
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def replaced_ids(metas: Iterable[Mapping[str, Any]]) -> set[str]:
    return {m[k] for m in metas for k in ("rerun_of", "r7_replaces") if m.get(k)}


def pace(metas: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    """Elapsed hours, counted hours and their ratio over one block's runs (module docstring,
    2)."""
    replaced = replaced_ids(metas)
    elapsed = (max(_time(m, "finished_utc") for m in metas)
               - min(_time(m, "started_utc") for m in metas)).total_seconds() / 3600
    counted = sum(m["wall_clock_s"] for m in metas if m["run_id"] not in replaced) / 3600
    return {"runs": len(metas), "elapsed_h": elapsed, "counted_h": counted,
            "ratio": elapsed / counted}


def paces(results: Path = RESULTS) -> dict:
    """October's pace, per block and over both, and R14's."""
    path = r16.metas_in(results / r16.PATH_EXPERIMENT)
    blocks = {b: pace([m for m in path if m.get("approved_block") == b]) for b in OCTOBER_BLOCKS}
    elapsed, counted = (sum(b[k] for b in blocks.values()) for k in ("elapsed_h", "counted_h"))
    return {"october": {"blocks": blocks, "elapsed_h": elapsed, "counted_h": counted,
                        "ratio": elapsed / counted},
            "r14": pace(r16.metas_in(results / R14_EXPERIMENT))}


def r14_rerun_share(results: Path = RESULTS) -> float:
    """What R14's replaced runs cost, over what its counted runs did."""
    metas = r16.metas_in(results / R14_EXPERIMENT)
    replaced = replaced_ids(metas)
    lost, counted = (sum(m["cost_usd"]["billed_est"] for m in metas
                         if (m["run_id"] in replaced) == r) for r in (True, False))
    return lost / counted


def calendar(cells: Mapping[tuple[str, str], Mapping], pace_of: Mapping[str, Mapping],
             runs: Sequence[tuple[str, str, int]] = r16.ORDER) -> dict:
    """Per pace, the elapsed time of the design, and the latest first start from which the last
    run still starts by `arc.r16.LAST_START`."""
    hours = math.fsum(cells[(g, a)]["hours"] for g, a, _ in runs)
    before_last = hours - cells[runs[-1][:2]]["hours"]
    return {name: {"ratio": p["ratio"], "elapsed_h": hours * p["ratio"],
                   "elapsed_days": hours * p["ratio"] / 24,
                   "latest_first_start_utc": (r16.LAST_START - timedelta(
                       hours=before_last * p["ratio"])).isoformat(timespec="minutes")}
            for name, p in pace_of.items()}


def money(results: Path = RESULTS) -> dict:
    """Phase 1b's spend to date and what the block and the cap leave."""
    spend = costs.spend_by_phase(costs.read_rows(results / "costs.csv"))
    spent, cap = spend[PHASE], costs.PHASE_CAPS[PHASE]
    return {"phase": PHASE, "spent_usd": spent, "cap_usd": cap, "cap_room_usd": cap - spent,
            "block": r16.BLOCK, "block_usd": BLOCK_USD, "after_block_usd": spent + BLOCK_USD,
            "block_fits": spent + BLOCK_USD <= cap,
            "most_before_last_run_usd": BLOCK_USD - ROOM_USD,
            "project_spent_usd": math.fsum(spend.values()),
            "project_after_block_usd": math.fsum(spend.values()) + BLOCK_USD}


# --- the evidence ----------------------------------------------------------------------------

@dataclass(frozen=True)
class Observed:
    """One run as the truth model sees it."""
    run_id: str
    game: str
    arm: str
    levels: int                         # in the game
    scores: tuple[float, ...]           # of the levels it cleared, in order
    failed: bool                        # whether its ending counts against the next level


def october_evidence(runs: Iterable[am.Run]) -> list[Observed]:
    """October's runs, the replaced ones included. A run that did not clear the game failed on
    the level it ended on, unless S2's summarizer failure ended it."""
    return [Observed(r.run_id, r.game.lower(), r.config, r.level_count,
                     tuple(r.level_scores[:r.levels_completed]),
                     r.levels_completed < r.level_count and r.run_id not in SUMMARY_FAILURES)
            for r in runs]


def published_evidence(results: Path = RESULTS, games: Sequence[str] = GAMES) -> list[Observed]:
    """ARC's published high-effort runs on `games`, scored level by level as ARC scores them
    (`analysis.arc_action_matched.level_score`)."""
    out = []
    with (results / PUBLISHED).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            game = row["game"].lower()
            if row["effort"] != "high" or game not in games:
                continue
            actions = [int(x) for x in row["level_actions"].split()]
            baselines = [int(x) for x in row["level_baselines"].split()]
            cleared, levels = int(row["levels_completed"]), int(row["level_count"])
            out.append(Observed(
                row["guid"], game, PUBLISHED_ARMS[row["harness"]], levels,
                tuple(am.level_score(b, a, True) for b, a in
                      zip(baselines[:cleared], actions[:cleared], strict=True)),
                cleared < levels))
    return out


class Evidence:
    """The runs as counts and pools. `cleared` and `failed` are [game, config, level] counts,
    `levels` the levels of each game and `pool[game, level]` the (config, score) pairs seen on a
    level. Indexes are those of `games` and `ARMS`. R16's forecast uses `GAMES`, and
    `analysis.arc_run_options` gives a longer list."""

    def __init__(self, runs: Sequence[Observed], games: Sequence[str] = GAMES):
        self.games = tuple(games)
        counts = {r.game: r.levels for r in runs}
        if set(counts) != set(self.games) or any(counts[r.game] != r.levels for r in runs):
            raise ValueError(f"the runs give the games {counts}, not one level count for each of "
                             f"{self.games}")
        self.runs = len(runs)
        self.levels = [counts[g] for g in self.games]
        shape = (len(self.games), len(ARMS), max(self.levels))
        self.cleared, self.failed = np.zeros(shape), np.zeros(shape)
        self.pool: dict[tuple[int, int], list[tuple[int, float]]] = {}
        for r in runs:
            i, j, n = self.games.index(r.game), ARMS.index(r.arm), len(r.scores)
            self.cleared[i, j, :n] += 1
            if r.failed:
                self.failed[i, j, n] += 1
            for level, score in enumerate(r.scores):
                self.pool.setdefault((i, level), []).append((j, score))


# --- the truth model -------------------------------------------------------------------------

def draw_truths(ev: Evidence, scale: float | None, chains: int, steps: int,
                rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The logits [chain, game, config, level] at the end of `chains` independent Metropolis
    chains, those halfway (for `mixing`), and each chain's scale. Each step updates the config
    effects one by one, then all level effects and then all config-by-game effects. The level
    effects are independent of each other given the rest, and so are the config-by-game effects.
    With `scale` None it then updates the scale in two ways: with the effects held (only their
    prior changes), and stretching the effects with it (only the likelihood changes). A level that
    a game does not have has no counts, so it follows the prior, and nothing reads it."""
    wins, tries = ev.cleared, ev.cleared + ev.failed
    real = np.arange(wins.shape[2]) < np.array(ev.levels)[:, None]      # [game, level]
    low, high = np.log(SCALE_RANGE)
    s = (np.full(chains, float(scale)) if scale is not None
         else np.exp(rng.uniform(low, high, chains)))
    arm = PRIOR_MEAN + 0.3 * s[:, None] * rng.normal(0, PRIOR_SD["arm"], (chains, len(ARMS)))
    level = np.zeros((chains, len(ev.games), wins.shape[2]))
    both = np.zeros((chains, len(ev.games), len(ARMS)))
    logit = np.zeros((chains, *wins.shape)) + arm[:, None, :, None]

    def fit(x: np.ndarray, j: int | slice = slice(None)) -> np.ndarray:
        """The log likelihood of each [game, config, level] count at the logits x."""
        return wins[:, j] * x - tries[:, j] * np.logaddexp(0, x)

    def prior(now: np.ndarray, move: np.ndarray, spread: np.ndarray) -> np.ndarray:
        """The change in the log prior of effects (as distances from their mean) that move."""
        return -((now + move) ** 2 - now ** 2) / (2 * spread ** 2)

    def accept(gain: np.ndarray) -> np.ndarray:
        return np.log(rng.random(gain.shape)) < gain

    def logits() -> np.ndarray:
        return arm[:, None, :, None] + level[:, :, None, :] + both[:, :, :, None]

    now, halfway = fit(logit), logit
    for step in range(steps):
        if step == steps // 2:
            halfway = logit.copy()
        for j in range(len(ARMS)):
            move = s * rng.normal(0, PROPOSAL_SD["arm"], chains)
            new = fit(logit[:, :, j] + move[:, None, None], j)
            ok = accept((new - now[:, :, j]).sum((1, 2))
                        + prior(arm[:, j] - PRIOR_MEAN, move, s * PRIOR_SD["arm"]))
            arm[ok, j] += move[ok]
            logit[ok, :, j] += move[ok, None, None]
            now[ok, :, j] = new[ok]
        for effect, name, axis in ((level, "level", 2), (both, "arm_by_game", 3)):
            move = s[:, None, None] * rng.normal(0, PROPOSAL_SD[name], effect.shape)
            new = fit(logit + np.expand_dims(move, axis))
            ok = accept((new - now).sum(axis)
                        + prior(effect, move, s[:, None, None] * PRIOR_SD[name]))
            move *= ok
            effect += move
            logit += np.expand_dims(move, axis)
            now = np.where(np.expand_dims(ok, axis), new, now)
        if scale is not None:
            continue
        # The effects held: their normal priors are all that depends on the scale.
        squares = (((arm - PRIOR_MEAN) / PRIOR_SD["arm"]) ** 2).sum(1)
        squares += ((level / PRIOR_SD["level"]) ** 2 * real).sum((1, 2))
        squares += ((both / PRIOR_SD["arm_by_game"]) ** 2).sum((1, 2))
        count = arm.shape[1] + real.sum() + both[0].size
        jump = rng.normal(0, SCALE_JUMP["spread"], chains)
        inside = (np.log(s) + jump >= low) & (np.log(s) + jump <= high)
        gain = -count * jump - squares / (2 * s ** 2) * (np.exp(-2 * jump) - 1)
        s = np.where(accept(gain) & inside, s * np.exp(jump), s)
        # The effects stretched with the scale: their priors do not change, the fit does.
        jump = rng.normal(0, SCALE_JUMP["stretch"], chains)
        inside = (np.log(s) + jump >= low) & (np.log(s) + jump <= high)
        new = fit(PRIOR_MEAN + (logit - PRIOR_MEAN) * np.exp(jump)[:, None, None, None])
        ok = accept((new - now).sum((1, 2, 3))) & inside
        by = np.where(ok, np.exp(jump), 1.0)
        s = s * by
        arm = PRIOR_MEAN + (arm - PRIOR_MEAN) * by[:, None]
        level, both = level * by[:, None, None], both * by[:, None, None]
        logit = logits()
        now = np.where(ok[:, None, None, None], new, now)
    return logit, halfway, s


def mixing(logit: np.ndarray, halfway: np.ndarray) -> dict[str, float]:
    """Whether the chains had settled and forgotten their start, over the logits of R16's cells:
    the largest correlation across chains between the halfway and the last states, and the
    largest shift of a mean between them, in standard errors."""
    pick = np.ix_(range(len(logit)), [GAMES.index(g) for g in r16.GAMES],
                  [ARMS.index(a) for a in r16.ARMS], range(6))
    end, half = (x[pick].reshape(len(x), -1) for x in (logit, halfway))
    n = len(end)
    z_end, z_half = ((x - x.mean(0)) / x.std(0) for x in (end, half))
    shift = (end.mean(0) - half.mean(0)) / np.sqrt((end.var(0) + half.var(0)) / n)
    return {"largest_correlation": float(np.abs((z_end * z_half).mean(0)).max()),
            "largest_mean_shift_se": float(np.abs(shift).max())}


def game_scores(level_scores: np.ndarray, cleared: np.ndarray) -> np.ndarray:
    """ARC's game score over the last axis (the levels), as
    `analysis.arc_action_matched.game_score` computes it."""
    weight = np.arange(1, level_scores.shape[-1] + 1)
    return np.minimum((level_scores * cleared * weight).sum(-1),
                      100 * (cleared * weight).sum(-1)) / weight.sum()


class Play:
    """Simulated runs of one config on one game."""

    def __init__(self, ev: Evidence, game: str, arm: str):
        i, j = ev.games.index(game), ARMS.index(arm)
        self.at = (i, j)
        self.levels = ev.levels[i]
        self.pools = []                 # per level: every config's scores, and this one's own
        for level in range(self.levels):
            seen = ev.pool.get((i, level), [(-1, NO_SCORE_SEEN)])
            self.pools.append((np.array([s for _, s in seen]),
                               np.array([s for k, s in seen if k == j])))

    def level_scores(self, shape: tuple[int, ...], rng: np.random.Generator) -> np.ndarray:
        """What each level scores if it is cleared, [*shape, level] (module docstring, 4)."""
        out = np.empty((*shape, self.levels))
        for level, (every, own) in enumerate(self.pools):
            out[..., level] = rng.choice(every, shape)
            if len(own):
                out[..., level] = np.where(rng.random(shape) < 0.5, rng.choice(own, shape),
                                           out[..., level])
        return out

    def p(self, logit: np.ndarray) -> np.ndarray:
        """The chance of clearing each level, [chain, level]."""
        return 1 / (1 + np.exp(-logit[:, self.at[0], self.at[1], :self.levels]))

    def runs(self, logit: np.ndarray, reps: int, n: int, rng: np.random.Generator) -> np.ndarray:
        """The scores of n runs in each of `reps` repeats of the design, [chain, rep, run]."""
        shape = (len(logit), reps, n)
        hit = rng.random((*shape, self.levels)) < self.p(logit)[:, None, None, :]
        return game_scores(self.level_scores(shape, rng), np.cumprod(hit, axis=-1))

    def mean_by_cleared(self, rng: np.random.Generator, draws: int = MEAN_DRAWS) -> np.ndarray:
        """The mean score of a run that clears exactly 0, 1, ... levels."""
        scores = self.level_scores((draws,), rng)
        return np.array([game_scores(scores, np.arange(self.levels) < n).mean()
                         for n in range(self.levels + 1)])

    def expected(self, logit: np.ndarray, by_cleared: np.ndarray) -> np.ndarray:
        """The expected score of a run under each chain's truth."""
        return np.cumprod(self.p(logit), axis=1) @ np.diff(by_cleared)


# --- the simulation --------------------------------------------------------------------------

def _share(hits: np.ndarray) -> dict[str, float]:
    """The mean of [chain, rep] values and its standard error over chains."""
    by_chain = hits.reshape(len(hits), -1).mean(1)
    return {"p": float(by_chain.mean()),
            "se": float(by_chain.std(ddof=1) / math.sqrt(len(by_chain)))}


def read_all(scores: Mapping[tuple[str, str], np.ndarray], *, intervals: bool
             ) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """`analysis.r16`'s reading of every simulated design: the outcomes [chain, rep], and per
    step, if asked, the intervals' low and high ends [chain, rep, 2] (NaN without one)."""
    chains, reps, _ = next(iter(scores.values())).shape
    outcomes = np.empty((chains, reps), dtype=object)
    ends = {s: np.full((chains, reps, 2), np.nan) for s in reading.STEPS} if intervals else {}
    for c in range(chains):
        for r in range(reps):
            cells = {a: {g: scores[g, a][c, r].tolist() for g in r16.GAMES} for a in r16.ARMS}
            outcomes[c, r] = reading.read_tests(cells)["outcome"]
            for s, kept in ends.items():
                a, b = reading.STEPS[s]
                got = reading.interval(cells[a], cells[b])
                if got["low"] is not None:
                    kept[c, r] = got["low"], got["high"]
    return outcomes, ends


def _interval_check(ends: np.ndarray, truth: np.ndarray) -> dict:
    """How often a step's interval holds the truth, among those that exist, and its width."""
    there = ~np.isnan(ends[..., 0])
    holds = (ends[..., 0] <= truth[:, None]) & (truth[:, None] <= ends[..., 1])
    # A ratio of two means over chains, with its linearized standard error.
    n_there, n_holds = there.mean(1), (holds & there).mean(1)
    coverage = n_holds.mean() / n_there.mean()
    se = (n_holds - coverage * n_there).std(ddof=1) / n_there.mean() / math.sqrt(len(there))
    quartiles = np.quantile((ends[..., 1] - ends[..., 0])[there] / 2, (0.25, 0.5, 0.75))
    return {"coverage": {"p": float(coverage), "se": float(se)}, "none": _share(~there),
            "half_width": dict(zip(("q25", "median", "q75"), map(float, quartiles),
                                   strict=True))}


def simulate(ev: Evidence, scale: float | None, rng: np.random.Generator, *,
             chains: int = CHAINS, steps: int = STEPS, reps: int = REPS,
             runs: Sequence[tuple[str, str, int]] = r16.ORDER) -> dict:
    """The chance of each outcome under one assumption set, with the checks, for the design
    `runs` (R16's order, or a start of it)."""
    logit, halfway, scales = draw_truths(ev, scale, chains, steps, rng)
    plays = {(g, a): Play(ev, g, a) for g in r16.GAMES for a in r16.ARMS}
    n = Counter((g, a) for g, a, _ in runs)
    truth = {k: p.expected(logit, p.mean_by_cleared(rng)) for k, p in plays.items()}
    true_step = {s: np.mean([truth[g, a] - truth[g, b] for g in r16.GAMES], axis=0)
                 for s, (a, b) in reading.STEPS.items()}

    outcomes, ends = read_all({(g, a): p.runs(logit, reps, n[g, a], rng)
                               for (g, a), p in plays.items()}, intervals=True)
    null = {}
    for same in r16.ARMS:               # all three configs play as `same` does
        null_outcomes, _ = read_all({(g, a): plays[g, same].runs(logit, reps, n[g, a], rng)
                                     for g, a in plays}, intervals=False)
        null[same] = _share(null_outcomes != reading.NEITHER)
    return {
        "outcomes": {o: _share(outcomes == o) for o in reading.OUTCOMES},
        "repeated": {"notes": _share((outcomes == reading.BOTH)
                                     | (outcomes == reading.ONLY_NOTES)),
                     "replay": _share((outcomes == reading.BOTH)
                                      | (outcomes == reading.ONLY_REPLAY))},
        "interval": {s: _interval_check(ends[s], true_step[s]) for s in reading.STEPS},
        "false_positive_all_configs_equal": null,
        "true_step": {s: {"mean": float(x.mean()), "q05": float(np.quantile(x, 0.05)),
                          "q95": float(np.quantile(x, 0.95)), "above_0": _share(x > 0)}
                      for s, x in true_step.items()},
        "true_score": {f"{g} {a}": float(x.mean()) for (g, a), x in truth.items()},
        "scale_drawn": {k: float(np.quantile(scales, q))
                        for k, q in (("q05", 0.05), ("median", 0.5), ("q95", 0.95))},
        "mixing": mixing(logit, halfway),
    }


def standard_errors(x: Any) -> list[float]:
    """Every standard error in a set's results."""
    if not isinstance(x, dict):
        return []
    return [v for k, y in x.items() for v in ([y] if k == "se" else standard_errors(y))]


def ranges(sets: Sequence[Mapping[str, Any]]) -> dict:
    """The smallest and the largest value over the assumption sets, of every headline."""
    def span(*path: str) -> list[float]:
        values = []
        for s in sets:
            x: Any = s
            for k in path:
                x = x[k]
            values.append(x)
        return [min(values), max(values)]

    null = [span("false_positive_all_configs_equal", a, "p") for a in r16.ARMS]
    return {
        "outcomes": {o: span("outcomes", o, "p") for o in reading.OUTCOMES},
        "repeated": {s: span("repeated", s, "p") for s in reading.STEPS},
        "interval_coverage": {s: span("interval", s, "coverage", "p") for s in reading.STEPS},
        "interval_none": {s: span("interval", s, "none", "p") for s in reading.STEPS},
        "interval_half_width_median": {s: span("interval", s, "half_width", "median")
                                       for s in reading.STEPS},
        "false_positive_all_configs_equal": [min(x[0] for x in null), max(x[1] for x in null)],
        "true_step_mean": {s: span("true_step", s, "mean") for s in reading.STEPS},
    }


def simulation(october: Sequence[am.Run], results: Path = RESULTS, *, chains: int = CHAINS,
               steps: int = STEPS, reps: int = REPS,
               runs: Sequence[tuple[str, str, int]] = r16.ORDER) -> dict:
    """The two sets with a learned scale and their ranges, and the fixed scales beside them. Each
    set has its own fixed random stream."""
    own, published = october_evidence(october), published_evidence(results)
    done = []
    for k, s in enumerate((*SETS, *FIXED)):
        ev = Evidence([*own, *published] if s.published else own)
        done.append({"label": s.label, "published": s.published, "scale": s.scale,
                     "runs_as_evidence": ev.runs,
                     **simulate(ev, s.scale, np.random.default_rng([SEED, k]), chains=chains,
                                steps=steps, reps=reps, runs=runs)})
    largest = max(max(standard_errors(s)) for s in done)
    sets, fixed = done[:len(SETS)], done[len(SETS):]
    return {"seed": SEED, "chains": chains, "steps": steps, "reps": reps,
            "largest_standard_error": largest, "precise_enough": largest <= MAX_SE,
            "largest_halfway_correlation": max(s["mixing"]["largest_correlation"] for s in done),
            "sets": sets, "ranges": ranges(sets),
            "fixed_scales": fixed, "fixed_scale_ranges": ranges(fixed)}


# --- output ----------------------------------------------------------------------------------

def first_runs(n: int) -> tuple[tuple[str, str, int], ...]:
    """The first n runs of R16's order. Raises ValueError unless every game and config has a
    run among them, since no step could be estimated otherwise."""
    runs = r16.ORDER[:n]
    if not 1 <= n <= len(r16.ORDER) or len({(g, a) for g, a, _ in runs}) < len(
            r16.GAMES) * len(r16.ARMS):
        raise ValueError(f"the first {n} runs of R16's order do not give every game and config a "
                         f"run: n must be from 6 to {len(r16.ORDER)}")
    return runs


def forecast(results: Path = RESULTS, *, runs: Sequence[tuple[str, str, int]] = r16.ORDER,
             **sizes: int) -> dict:
    october = october_runs(results)
    cells, speed = cell_costs(october), paces(results)
    per_cell = Counter((g, a) for g, a, _ in runs)
    return {
        "design": {"experiment": r16.EXPERIMENT, "block": r16.BLOCK,
                   "seeds": {g: list(s) for g, s in r16.SEEDS.items()}, "arms": list(r16.ARMS),
                   "first_runs": len(runs),
                   "runs_per_cell": {f"{g} {a}": per_cell[g, a] for g in r16.GAMES
                                     for a in r16.ARMS}},
        "cost": {**design_cost(cells, rerun_share(october), runs),
                 "r14_rerun_share_usd": r14_rerun_share(results)},
        "pace": speed, "calendar": calendar(cells, speed, runs), "money": money(results),
        "october_steps": {s: x["estimate"]
                          for s, x in reading.october(results)["steps"].items()},
        "simulation": simulation(october, results, runs=runs, **sizes),
    }


def percent(lo_hi: Sequence[float], digits: int = 0) -> str:
    lo, hi = (f"{100 * x:.{digits}f}" for x in lo_hi)
    return f"{lo}%" if lo == hi else f"{lo}% to {hi}%"


def points(lo_hi: Sequence[float]) -> str:
    lo, hi = (f"{x:.0f}" for x in lo_hi)
    return lo if lo == hi else f"{lo} to {hi}"


def _cost_lines(c: Mapping[str, Any]) -> list[str]:
    def row(label: str, x: Mapping[str, float]) -> str:
        return f"| {label} | {x['usd']:.2f} | {x['hours']:.1f} |"

    share = c["rerun_share"]
    return [
        "## Cost and hours", "",
        (f"{c['runs']} counted runs, each at the cost and hours of October's counted run of the "
         "same game and config."), "",
        "| | Billed $ | Run hours |", "|---|---:|---:|",
        *(row(f"one {k.upper()} run ({v['run_id']})", v) for k, v in c["per_run"].items()),
        *(row(f"one pass of {g.upper()}", v) for g, v in c["per_pass"].items()),
        row("**all counted runs**", c["total"]),
        row(f"with re-runs (+{100 * share['usd']:.0f}% cost and +{100 * share['hours']:.0f}% "
            "hours, October's share)", c["with_reruns"]),
        row(f"bad case (+{100 * c['bad_case_share']:.0f}%, a judgement)", c["bad_case"]), "",
        ("October's share leaves out the three runs that S2's summarizer failure ended, which R7 "
         f"fixed. In R14 the re-runs' share was {100 * c['r14_rerun_share_usd']:.0f}% of the "
         "counted cost. R16 re-runs only after an outside cause, so these shares are "
         "stand-ins."), ""]


def _time_lines(f: Mapping[str, Any]) -> list[str]:
    rows = []
    for name, x in f["calendar"].items():
        p = f["pace"][name]
        rows.append(f"| {'October' if name == 'october' else name.upper()} | "
                    f"{p['elapsed_h']:.1f} / {p['counted_h']:.1f} = {x['ratio']:.2f} | "
                    f"{x['elapsed_h']:.0f} h ({x['elapsed_days']:.1f} days) | "
                    f"{x['latest_first_start_utc'][:16].replace('T', ' ')} |")
    return [
        "## Elapsed time", "",
        "| Pace | Elapsed over counted hours | All runs take | Latest first start (UTC) |",
        "|---|---:|---:|---|", *rows, "",
        ("From the latest first start, the last run still starts by "
         f"{r16.LAST_START:%Y-%m-%d %H:%M} UTC, with nothing to spare. The paces already hold "
         "their own blocks' re-runs, gaps and stops."), ""]


def _money_lines(m: Mapping[str, Any], before_last: Mapping[str, float]) -> list[str]:
    return [
        "## Money", "",
        (f"- **Phase {m['phase']}:** ${m['spent_usd']:.2f} spent of ${m['cap_usd']:,.0f}, so "
         f"${m['cap_room_usd']:.2f} is left."),
        (f"- **Block {m['block']}:** ${m['block_usd']:.0f}. With all of it spent, phase "
         f"{m['phase']} would be at ${m['after_block_usd']:,.2f} and the project at "
         f"${m['project_after_block_usd']:,.2f}."),
        (f"- **Room:** a run needs ${ROOM_USD:.0f} when it starts, so the last run can start only "
         f"if the runs before it cost at most ${m['most_before_last_run_usd']:.0f}. They are "
         f"expected to cost ${before_last['total']:.0f}, ${before_last['with_reruns']:.0f} with "
         f"re-runs and ${before_last['bad_case']:.0f} in the bad case."), ""]


def _outcome_rows(sets: Sequence[Mapping[str, Any]], span: Mapping[str, Any]) -> list[str]:
    rows = [(f"{o} repeated", span["outcomes"][o], [s["outcomes"][o]["p"] for s in sets])
            for o in reading.OUTCOMES]
    rows += [(f"the {k} step repeated, with or without the other", span["repeated"][k],
              [s["repeated"][k]["p"] for s in sets]) for k in reading.STEPS]
    return ["| Outcome | Range | " + " | ".join(s["label"] for s in sets) + " |",
            "|---|---|" + "---:|" * len(sets),
            *(f"| {name} | {percent(r)} | " + " | ".join(f"{100 * v:.0f}%" for v in values) + " |"
              for name, r, values in rows)]


def _outcome_lines(sim: Mapping[str, Any], runs: int) -> list[str]:
    precise = "." if sim["precise_enough"] else f", above the {MAX_SE} asked for."
    return [
        "## The chance of each outcome", "",
        (f"Simulated for exactly this design with `analysis.r16`'s own tests: {sim['chains']:,} "
         f"drawn truths and {sim['reps']} sets of {runs} runs for each, with and without ARC's "
         "published runs as evidence. How much configs, levels and games may differ (the scale) is "
         "learned from the runs. The largest standard error is "
         f"{sim['largest_standard_error']:.3f}{precise} The odds depend on the model, and they are "
         "a guide for planning."), "",
        *_outcome_rows(sim["sets"], sim["ranges"]), "",
        "The scale the runs point to, as the median with the 5th to 95th percentile: "
        + ", ".join(f"{s['scale_drawn']['median']:.2f} ({s['scale_drawn']['q05']:.2f} to "
                    f"{s['scale_drawn']['q95']:.2f}) {s['label'].split(',')[0]}"
                    for s in sim["sets"]) + ".", "",
        ("**With the scale fixed instead,** to show how much it moves the odds. The first estimate "
         "of these odds, made before R16 was written, used fixed scales of 1 and 2."), "",
        *_outcome_rows(sim["fixed_scales"], sim["fixed_scale_ranges"]), ""]


def _check_lines(sim: Mapping[str, Any]) -> list[str]:
    span, lines = sim["ranges"], ["## Checks of the test and the interval", ""]
    for k in reading.STEPS:
        none = span["interval_none"][k]
        lines.append(
            f"- **The 90% interval of the {k} step** holds the true step in "
            f"{percent(span['interval_coverage'][k])} of the simulated sets. Its median half "
            f"width is {points(span['interval_half_width_median'][k])} points."
            + (f" There is none in {percent(none, 1)} of the sets." if none[1] > 0 else ""))
    return [*lines,
            ("- **Three equally good configs:** at least one step is wrongly called repeated in "
             f"{percent(span['false_positive_all_configs_equal'], 1)} of the sets. The tests "
             "allow at most 5%."),
            ("- **The chains:** across chains, a level's logit at the end correlates with its value "
             f"halfway by at most {sim['largest_halfway_correlation']:.2f}. A value near 0 means "
             "that the chains had forgotten their start."), ""]


def _truth_lines(sim: Mapping[str, Any], october: Mapping[str, float]) -> list[str]:
    sets = [*sim["sets"], *sim["fixed_scales"]]

    def step(x: Mapping[str, float]) -> str:
        return f"{x['mean']:+.0f} ({x['q05']:+.0f} to {x['q95']:+.0f})"

    return [
        "## What the simulated truths look like", "",
        "Mean expected score per cell, and the mean true step with its 5th to 95th percentile.",
        "", "| | " + " | ".join(s["label"] for s in sets) + " |", "|---|" + "---:|" * len(sets),
        *(f"| {k.upper()} | " + " | ".join(f"{s['true_score'][k]:.0f}" for s in sets) + " |"
          for k in sets[0]["true_score"]),
        *(f"| true {k} step | " + " | ".join(step(s["true_step"][k]) for s in sets) + " |"
          for k in reading.STEPS), "",
        (f"October's counted runs gave {october['notes']:+.0f} for the notes step and "
         f"{october['replay']:+.0f} for the replay step on these two games. The model expects "
         "less, because each cell has only one to three runs and its prior pulls the configs "
         "together. It assumes that every seed ends with a counted run, that the model served "
         "has not changed since October, and that runs of one config on one game are alike and "
         "independent.")]


def summary_lines(f: Mapping[str, Any]) -> list[str]:
    n, design = f["design"]["first_runs"], ""
    if n < len(r16.ORDER):
        cells = f["design"]["runs_per_cell"]
        each = ", ".join(f"{g.upper()} {min(cells[f'{g} {a}'] for a in r16.ARMS)}"
                         if len({cells[f'{g} {a}'] for a in r16.ARMS}) == 1 else
                         f"{g.upper()} " + "/".join(str(cells[f'{g} {a}']) for a in r16.ARMS)
                         for g in r16.GAMES)
        design = (f" for the first {n} of R16's {len(r16.ORDER)} runs ({each} per config), as if "
                  f"the runs stopped there by a decision made before the first one")
    return [f"# R16 forecast{design}: cost, time and the chance of each outcome ($0)", "",
            *_cost_lines(f["cost"]), *_time_lines(f),
            *_money_lines(f["money"], f["cost"]["before_last_run_usd"]),
            *_outcome_lines(f["simulation"], f["cost"]["runs"]),
            *_check_lines(f["simulation"]),
            *_truth_lines(f["simulation"], f["october_steps"])]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--no-write", action="store_true", help="print only")
    ap.add_argument("--first-runs", type=int, default=len(r16.ORDER), metavar="N",
                    help=f"only the first N runs of R16's order (6 to {len(r16.ORDER)})")
    a = ap.parse_args(argv)
    try:
        runs = first_runs(a.first_runs)
    except ValueError as e:
        ap.error(str(e))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    now, git = datetime.now(UTC), runmeta.git_state()
    f = forecast(runs=runs)
    text = "\n".join(summary_lines(f)) + "\n"
    print(text)
    if a.no_write:
        return 0
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    out = RESULTS / OUT_NAME / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "forecast.json").write_text(json.dumps(f, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8", newline="\n")
    (out / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    runmeta.write_meta(
        out, git=git, experiment=OUT_NAME, run_id=run_id, cell_or_config="r16",
        config={"prereg": reading.PREREG_REF, **f["design"],
                "inputs": [f"{r16.PATH_EXPERIMENT}/", f"{R14_EXPERIMENT}/", PUBLISHED,
                           "costs.csv"],
                "october_blocks": list(OCTOBER_BLOCKS),
                "summary_failures": list(SUMMARY_FAILURES), "block_usd": BLOCK_USD,
                "room_usd": ROOM_USD, "bad_case": BAD_CASE, "prior_mean": PRIOR_MEAN,
                "prior_sd": PRIOR_SD, "proposal_sd": PROPOSAL_SD,
                "no_score_seen": NO_SCORE_SEEN, "mean_draws": MEAN_DRAWS,
                "chains": CHAINS, "steps": STEPS, "reps": REPS, "first_runs": len(runs),
                "sets": [s.label for s in SETS],
                "fixed_scales": [s.label for s in FIXED], "scale_range": list(SCALE_RANGE)},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None,
        template_id=list(r16.GAMES), repeat_index=None, seeds={"rng": SEED},
        started_utc=now.isoformat(timespec="seconds"), finished_utc=runmeta.utc_now(),
        exit_reason="completed", tokens=None, cost_usd=0.0, raw_transcript_path=None,
        outputs=list(OUTPUTS), paid_calls=0, numpy=np.__version__, scipy=scipy.__version__)
    print(f"written: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

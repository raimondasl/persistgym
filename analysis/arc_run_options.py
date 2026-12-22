"""What further ARC runs would cost, how long they would take and what they could show ($0).

Run: ``uv run python -m analysis.arc_run_options [--no-write] [--allow-dirty] [--out-root DIR]``.
It makes no call and approves nothing. It reads committed files only: ``results/arc_path`` and
``results/arc_g50t`` (``meta.json`` and ``scorecard.json``), ``eligibility.csv`` and
``per_run.csv`` in ``results/arc_public_ops/20261001T185155Z``, ``optA_arc_run_costs.csv`` in
``results/cost_model/20261001T203318Z``, ``results/r14/20261206T041841Z/summary.json`` and the
table of PREREG §7.2. It writes ``results/arc_run_options/<UTC>/options.json``, ``summary.md``
and ``meta.json``, and refuses to write from a dirty tree without ``--allow-dirty``. The three
simulations run side by side, each on one core for two to four minutes, so start it at
below-normal priority. ``--jobs 1`` runs them one after another, with the same numbers.

The costs, paces and odds come from `analysis.r16_forecast`, whose docstring explains them. This
module applies them to other sets of runs.

**1. The sets** (`run_sets`). A set names the configs, the games and the runs per config on each
game. S0 is Standard, S1 has summaries and notes, S2 has summaries only and S4 is the Provider
Adapter. A21 is amendment R16's design and A is its first six passes. The other sets are
alternatives that nobody has approved.

**2. New games** (`choose_new_games`). Among the public games with a published gap of at least 20
points whose published Standard run ended normally (`NORMAL_ENDINGS`), without the four path
games, the five whose published Adapter run had the lowest list cost. Set G keeps those of them
that PREREG §7.2 names as held out. The script refuses if these are not `HELD_OUT`.

**3. Cost and hours of one run.**

* **On a path game:** what October's counted run of the same game and config cost and took
  (``cost_usd.billed_est`` and ``wall_clock_s``), as in `r16_forecast.cell_costs`.
* **S1 on a new game:** the published Adapter run's billed cost and hours times a ratio. The ratio
  is the sum over our four counted S1 runs over the sum over the four published Adapter runs on
  the same games. Hours stop at the harness's 12 h clock (`CLOCK_H`). Costs, calls and tokens are
  not cut there, so they are high readings. ``usd_cut_at_the_clock`` also gives the cost cut in
  proportion to the hours.
  AR25 and SU15 have a published list cost only. It is turned into a billed estimate with the
  ratio of billed to list cost over the seven games that have both.
* **Re-runs:** October's own share (`r16_forecast.rerun_share`), shown as a separate column.
* **After 2026-12-31** Gemini 3.8 Flash's prices for input, cached input and output all double
  (`PRICE_FACTOR_2027`; docs/background.md gives the price page), so every cost is given twice.

**4. Elapsed time** (`streams`, `schedule`). With k runs going at once there are k streams. A
stream takes whole passes: one game and seed, with every config of the set, one after another.
The longest pass goes first, always to the stream with the fewest hours so far. The elapsed time
is the busiest stream's hours times a pace, which is elapsed over counted hours in October or in
R14 (`r16_forecast.paces`). The paces already hold their blocks' re-runs, so no allowance is
added. The latest first start is `arc.r16.LAST_START` minus the pace times the busiest stream's
hours without its shortest run. That puts the shortest run last, which is the cautious reading,
because every longer run must then have ended before the last one starts.

**5. Capacity.** Expected calls and tokens per set, from the counted runs' ``n_calls`` and
``tokens``. On a new game they are the four counted S1 runs' totals, scaled by cost. A run's input
tokens per minute are its input tokens over its minutes, cached ones included. That is a mean over
the whole run, so single minutes can be higher.

**6. The odds** use `r16_forecast`'s truth model with its learned scale.

* **On FT09 and CD82** (`step_odds`), with three runs per config: the chance that a step's true
  mean difference is above 0, and the chance that one exact one-sided within-game permutation test
  (`analysis.r16.exact_p`) reaches 5% on the new runs. Each is a single test without Holm's
  correction. R16's own two tests with Holm are in `analysis.r16_forecast`. Every number is a
  range over two sets of evidence, with and without ARC's published runs.
* **On the new games** (`gap_odds`): what share of the published gap S1's new runs would recover.
  The share is S1's mean score minus the published Standard mean, over the published Adapter mean
  minus the published Standard mean. The evidence is October's runs and the published runs on all
  nine games. Without the published runs nothing is known about the new games, so there is one
  number here and not a range. The same is computed for a new Standard run on each game. The games
  were chosen for a large published gap, so a new run of any config is likely to score above the
  published Standard run, and that comparison gives a rough idea of how much. The model corrects
  neither for that choice nor for the 12 h clock, so the shares are probably high.

The standard errors cover the simulation's noise only. The odds depend on the model and its
priors, and they are a guide for planning. G50T's repeats of level 1 (R14) are not in the evidence,
because they were stopped after level 1 or 150 actions.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from collections.abc import Collection, Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import scipy

from analysis import arc_action_matched as am
from analysis import r16 as reading
from analysis import r16_forecast as rf
from arc import r16
from common import runmeta

RESULTS = runmeta.REPO_ROOT / "results"
OUT_NAME = "arc_run_options"
OUTPUTS = ("options.json", "summary.md")
ELIGIBILITY = "arc_public_ops/20261001T185155Z/eligibility.csv"
PUBLISHED_COSTS = "cost_model/20261001T203318Z/optA_arc_run_costs.csv"
R14_READING = "r14/20261206T041841Z/summary.json"

CONFIGS = {"S0": "Standard", "S1": "summaries and notes", "S2": "summaries only",
           "S4": "Provider Adapter"}
REPEAT_GAMES = r16.GAMES                # FT09 and CD82
RUNS_EACH = 3                           # runs per config and game in sets A to E

MIN_GAP = 20.0                          # points of the published gap (PREREG §7.2)
NORMAL_ENDINGS = ("GAME_WIN", "ACTION_BUDGET", "TIME_BUDGET")
N_NEW = 5
HELD_OUT = ("vc33", "sp80", "tn36")     # PREREG §7.2, checked against its table

CLOCK_H = 12.0                          # the harness's clock for one run
GUARD_LIST_USD = 120.0                  # D22: the harness ends a run here, at list prices
PRICE_FACTOR_2027 = 2.0                 # docs/background.md, from Google's price page
STREAMS = (1, 2, 3)

STEPS = {"loss": ("S1", "S0"), **reading.STEPS}     # each step: first config minus second
STEP_NAMES = {"loss": "S1 - S0 (summaries instead of dropping old turns)",
              "notes": "S1 - S2 (notes)", "replay": "S4 - S2 (replay)"}
SEED = 20261222
QUANTITIES = ("usd", "list_usd", "hours", "calls", "input_tokens", "cached_input_tokens",
              "output_tokens")
TOKENS = QUANTITIES[4:]


class Refusal(ValueError):
    """The inputs do not support the numbers, or the tree is dirty (exit 2)."""


@dataclass(frozen=True)
class RunSet:
    key: str
    name: str
    configs: tuple[str, ...]
    runs: Mapping[str, int]             # game -> runs per config

    @property
    def passes(self) -> list[list[tuple[str, str]]]:
        """One pass per game and seed: every config of the set, as (game, config)."""
        return [[(g, c) for c in self.configs] for g, n in self.runs.items() for _ in range(n)]

    @property
    def cells(self) -> list[tuple[str, str]]:
        return [cell for one in self.passes for cell in one]

    @property
    def steps(self) -> list[str]:
        """The steps between two configs of the set that it can test."""
        return [s for s, pair in STEPS.items() if set(pair) <= set(self.configs)]


# --- the sets and the new games --------------------------------------------------------------

def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def choose_new_games(eligibility: Iterable[Mapping[str, str]]) -> list[str]:
    """The `N_NEW` games of the rule in the module docstring (2), cheapest first."""
    fit = [r for r in eligibility
           if float(r["gap"]) >= MIN_GAP and r["std_ending"] in NORMAL_ENDINGS
           and r["game"].lower() not in rf.GAMES]
    if len(fit) < N_NEW:
        raise Refusal(f"only {len(fit)} games pass the rule for new games")
    return [r["game"].lower() for r in sorted(fit, key=lambda r: float(r["pa_cost_usd"]))[:N_NEW]]


def prereg_roles(prereg: str) -> dict[str, str]:
    """game -> "path" or "held out", from the table of PREREG §7.2."""
    section = re.search(r"^### 7\.2 .*?(?=^### )", prereg, re.MULTILINE | re.DOTALL)
    rows = re.findall(r"^\| (\w{4}) \| (path|held out) \|", section[0] if section else "",
                      re.MULTILINE)
    return {game.lower(): role for game, role in rows}


def check_held_out(new_games: Collection[str], prereg: str) -> None:
    """Raises Refusal unless `HELD_OUT` are PREREG §7.2's held-out games, and new games here."""
    roles = prereg_roles(prereg)
    named = {g for g, role in roles.items() if role == "held out"}
    if named != set(HELD_OUT) or {g for g, r in roles.items() if r == "path"} != set(rf.GAMES):
        raise Refusal(f"PREREG §7.2 gives other games than expected: {roles}")
    if not named <= set(new_games):
        raise Refusal(f"the held-out games {sorted(named)} are not all among {new_games}")


def run_sets(new_games: Sequence[str]) -> list[RunSet]:
    three = dict.fromkeys(REPEAT_GAMES, RUNS_EACH)
    return [
        RunSet("A", "prepared, three each", r16.ARMS, three),
        RunSet("A21", "prepared, as in R16", r16.ARMS, {g: len(s) for g, s in r16.SEEDS.items()}),
        RunSet("B", "all four configs", ("S0", "S1", "S2", "S4"), three),
        RunSet("C", "without S2", ("S0", "S1", "S4"), three),
        RunSet("D", "without S4", ("S0", "S1", "S2"), three),
        RunSet("E", "without S1", ("S0", "S2", "S4"), three),
        RunSet("F", "S1 on five new games", ("S1",), dict.fromkeys(new_games, 1)),
        RunSet("G", "S1 on the held-out games", ("S1",),
               {g: 1 for g in new_games if g in HELD_OUT}),
    ]


# --- one run: cost, hours, calls and tokens --------------------------------------------------

def total(runs: Iterable[Mapping[str, float]]) -> dict[str, float]:
    runs = list(runs)
    return {k: math.fsum(r[k] for r in runs) for k in QUANTITIES}


def counted_runs(metas: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str], dict]:
    """(game, config) -> what October's counted run cost, took and used. Raises Refusal unless
    there is exactly one per path game and config."""
    replaced = rf.replaced_ids(metas)
    out: dict[tuple[str, str], dict] = {}
    for m in metas:
        if m["run_id"] in replaced:
            continue
        cell = (m["game_requested"].lower(), m["cell_or_config"])
        if cell in out:
            raise Refusal(f"two counted runs of {cell}: {out[cell]['run_id']}, {m['run_id']}")
        out[cell] = {"run_id": m["run_id"], "usd": m["cost_usd"]["billed_est"],
                     "list_usd": m["cost_usd"]["list"], "hours": m["wall_clock_s"] / 3600,
                     "calls": m["n_calls"], **{k: m["tokens"][k] for k in TOKENS}}
    if set(out) != {(g, c) for g in rf.GAMES for c in CONFIGS}:
        raise Refusal(f"the counted path runs are not one per game and config: {sorted(out)}")
    return out


def published_adapter(results: Path, games: Iterable[str]) -> tuple[dict[str, dict], float]:
    """game -> the billed cost, list cost and hours of ARC's published high-effort Adapter run,
    and the ratio of billed to list cost over the games that have both."""
    list_usd = {r["game"].lower(): float(r["pa_cost_usd"]) for r in _rows(results / ELIGIBILITY)}
    billed = {r["game"].lower(): float(r["S4"]) for r in _rows(results / PUBLISHED_COSTS)
              if r["basis"] == "billed_standard"}
    hours = {r["game"].lower(): float(r["duration_h"]) for r in _rows(results / rf.PUBLISHED)
             if r["effort"] == "high" and r["harness"] == "provider_adapter"}
    ratio = math.fsum(billed.values()) / math.fsum(list_usd[g] for g in billed)
    return {g: {"usd": billed.get(g, list_usd[g] * ratio), "list_usd": list_usd[g],
                "hours": hours[g], "billed_is_estimated_from_list": g not in billed}
            for g in games}, ratio


def new_game_runs(own: Mapping[tuple[str, str], Mapping], published: Mapping[str, Mapping],
                  new_games: Iterable[str]) -> tuple[dict[tuple[str, str], dict], dict]:
    """What S1 is expected to cost, take and use on each new game, and the ratios behind it
    (module docstring, 3 and 5)."""
    s1 = {g: own[g, "S1"] for g in rf.GAMES}
    ours = total(s1.values())
    ratios: dict[str, Any] = {}
    for k in ("usd", "list_usd", "hours"):
        per_game = {g: s1[g][k] / published[g][k] for g in rf.GAMES}
        ratios[k] = {"ratio": ours[k] / math.fsum(published[g][k] for g in rf.GAMES),
                     "per_game": per_game}
    out = {}
    for g in new_games:
        usd, list_usd, hours = (published[g][k] * ratios[k]["ratio"]
                                for k in ("usd", "list_usd", "hours"))
        scale = usd / ours["usd"]
        out[g, "S1"] = {"usd": usd, "list_usd": list_usd, "hours": min(hours, CLOCK_H),
                        "hours_without_the_clock": hours,
                        "usd_cut_at_the_clock": usd * min(1.0, CLOCK_H / hours),
                        **{k: ours[k] * scale for k in ("calls", *TOKENS)}}
    return out, ratios


# --- elapsed time ----------------------------------------------------------------------------

def streams(passes: Iterable[Sequence[float]], k: int) -> list[list[float]]:
    """The run hours of each of k streams (module docstring, 4)."""
    out: list[list[float]] = [[] for _ in range(k)]
    for one in sorted(passes, key=math.fsum, reverse=True):
        min(out, key=math.fsum).extend(one)
    return out


def schedule(passes: Sequence[Sequence[float]], pace_of: Mapping[str, float]) -> dict:
    """Per number of runs at once, the busiest stream's hours and, per pace, the elapsed time and
    the latest first start."""
    out = {}
    for k in STREAMS:
        split = streams(passes, k)
        busiest = max(split, key=math.fsum)
        hours, shortest = math.fsum(busiest), min(busiest)
        out[str(k)] = {
            "stream_hours": [math.fsum(s) for s in split],
            "busiest_hours": hours, "shortest_run_hours": shortest,
            "pace": {name: {"elapsed_h": hours * p, "elapsed_days": hours * p / 24,
                            "latest_first_start_utc": (r16.LAST_START - timedelta(
                                hours=(hours - shortest) * p)).isoformat(timespec="minutes")}
                     for name, p in pace_of.items()}}
    return out


# --- capacity --------------------------------------------------------------------------------

def input_per_minute(meta: Mapping[str, Any]) -> float:
    return meta["tokens"]["input_tokens"] / (meta["wall_clock_s"] / 60)


def peak(metas: Iterable[Mapping[str, Any]], configs: Collection[str]) -> dict:
    """The counted run of `configs` with the most input tokens per minute."""
    m = max((m for m in metas if m["cell_or_config"] in configs), key=input_per_minute)
    return {"run_id": m["run_id"], "config": m["cell_or_config"],
            "input_tokens_per_minute": input_per_minute(m)}


def speed_and_throttling(metas: Mapping[str, Sequence[Mapping[str, Any]]]) -> dict:
    """Throttled responses against HTTP requests per experiment, and each config's speed. Every
    run is in it, the replaced and killed ones included."""
    def requests(some: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        some = list(some)
        return {"runs": len(some), "calls": sum(m["n_calls"] for m in some),
                "http_requests": sum(m["n_http_requests"] for m in some),
                "throttled_responses": sum(m["transport_retry"]["throttled_responses"]
                                           for m in some)}

    every = [m for some in metas.values() for m in some]
    configs = {}
    for c in CONFIGS:
        some = [m for m in every if m["cell_or_config"] == c]
        configs[c] = {
            "runs": len(some),
            "median_s_per_call": statistics.median(m["latency"]["median_s"] for m in some),
            "output_tokens_per_call": (sum(m["tokens"]["output_tokens"] for m in some)
                                       / sum(m["n_calls"] for m in some))}
    return {"by_experiment": {name: requests(some) for name, some in metas.items()},
            "all": requests(every), "by_config": configs}


# --- the odds --------------------------------------------------------------------------------

def _settled(end: np.ndarray, half: np.ndarray) -> dict[str, float]:
    """As `r16_forecast.mixing`, over expected scores [chain, cell] at the last and at the
    halfway state: the largest correlation across chains and the largest shift of a mean, in
    standard errors."""
    z_end, z_half = ((x - x.mean(0)) / x.std(0) for x in (end, half))
    shift = (end.mean(0) - half.mean(0)) / np.sqrt((end.var(0) + half.var(0)) / len(end))
    return {"largest_correlation": float(np.abs((z_end * z_half).mean(0)).max()),
            "largest_mean_shift_se": float(np.abs(shift).max())}


def step_odds(ev: rf.Evidence, rng: np.random.Generator, *, chains: int = rf.CHAINS,
              steps: int = rf.STEPS, reps: int = rf.REPS) -> dict:
    """Per step, the chance that it is truly above 0 and the chance that one exact test shows it
    in `RUNS_EACH` new runs per config on `REPEAT_GAMES`."""
    logit, halfway, _ = rf.draw_truths(ev, None, chains, steps, rng)
    plays = {(g, c): rf.Play(ev, g, c) for g in REPEAT_GAMES for c in CONFIGS}
    means = {cell: p.mean_by_cleared(rng) for cell, p in plays.items()}
    truth = {cell: p.expected(logit, means[cell]) for cell, p in plays.items()}
    before = [p.expected(halfway, means[cell]) for cell, p in plays.items()]
    scores = {cell: p.runs(logit, reps, RUNS_EACH, rng) for cell, p in plays.items()}
    out: dict[str, Any] = {}
    for name, (a, b) in STEPS.items():
        true = np.mean([truth[g, a] - truth[g, b] for g in REPEAT_GAMES], axis=0)
        p = np.array([[reading.exact_p({g: scores[g, a][c, r] for g in REPEAT_GAMES},
                                       {g: scores[g, b][c, r] for g in REPEAT_GAMES})
                       for r in range(reps)] for c in range(chains)])
        out[name] = {"above_0": rf._share(true > 0), "shown": rf._share(p <= reading.ALPHA),
                     "true_step": {"mean": float(true.mean()),
                                   "q05": float(np.quantile(true, 0.05)),
                                   "q95": float(np.quantile(true, 0.95))}}
    return {"runs_as_evidence": ev.runs, "steps": out,
            "mixing": _settled(np.stack([*truth.values()], axis=1), np.stack(before, axis=1))}


def published_scores(results: Path = RESULTS) -> dict[str, dict[str, float]]:
    """game -> the scores of ARC's published high-effort Standard and Adapter runs."""
    return {r["game"].lower(): {"S0": float(r["std_score"]), "S4": float(r["pa_score"])}
            for r in _rows(results / ELIGIBILITY)}


def gap_odds(ev: rf.Evidence, sets: Iterable[RunSet], published: Mapping[str, Mapping[str, float]],
             rng: np.random.Generator, *, chains: int = rf.CHAINS, steps: int = rf.STEPS,
             reps: int = rf.REPS) -> dict:
    """Per set of single runs on new games, the share of the published gap that S1's runs recover
    and the chance that their mean is above published Standard's, and the same for new Standard
    runs (module docstring, 6)."""
    logit, halfway, _ = rf.draw_truths(ev, None, chains, steps, rng)
    sets = list(sets)
    cells = {(g, c): rf.Play(ev, g, c) for s in sets for g in s.runs for c in ("S1", "S0")}
    scores = {cell: p.runs(logit, reps, 1, rng)[..., 0] for cell, p in cells.items()}
    s1 = [(p, p.mean_by_cleared(rng)) for (_, c), p in cells.items() if c == "S1"]
    out = {}
    for s in sets:
        low, high = (statistics.fmean(published[g][c] for g in s.runs) for c in ("S0", "S4"))
        out[s.key] = {"games": list(s.runs), "published_standard": low, "published_adapter": high}
        for c in ("S1", "S0"):
            mean = np.mean([scores[g, c] for g in s.runs], axis=0)
            q05, median, q95 = (float(q) for q in np.quantile((mean - low) / (high - low),
                                                             (0.05, 0.5, 0.95)))
            out[s.key][c] = {"share": {"q05": q05, "median": median, "q95": q95},
                             "above_published_standard": rf._share(mean > low + 1e-9),
                             "mean_score": float(mean.mean())}
    return {"runs_as_evidence": ev.runs, "sets": out,
            "mixing": _settled(*(np.stack([p.expected(x, m) for p, m in s1], axis=1)
                                 for x in (logit, halfway)))}


def odds(october: Sequence[am.Run], sets: Iterable[RunSet], new_games: Sequence[str],
         results: Path = RESULTS, *, jobs: int = 1, **sizes: int) -> dict:
    """Both kinds of odds. Each simulation has its own fixed random stream, so running up to
    `jobs` of them at once changes no number."""
    own, everywhere = rf.october_evidence(october), (*rf.GAMES, *new_games)
    evidence = (True, False)
    calls = [(step_odds, (rf.Evidence([*own, *rf.published_evidence(results)] if published
                                      else own),)) for published in evidence]
    calls.append((gap_odds, (
        rf.Evidence([*own, *rf.published_evidence(results, everywhere)], everywhere),
        [s for s in sets if set(s.runs) <= set(new_games)], published_scores(results))))
    calls = [(f, (*args, np.random.default_rng([SEED, k]))) for k, (f, args) in enumerate(calls)]
    if jobs > 1:
        with ProcessPoolExecutor(min(jobs, len(calls))) as pool:
            done = [f.result() for f in [pool.submit(f, *a, **sizes) for f, a in calls]]
    else:
        done = [f(*a, **sizes) for f, a in calls]
    *steps, gaps = done
    path = [{"label": f"{'with' if published else 'without'} published runs",
             "published": published, **x} for published, x in zip(evidence, steps, strict=True)]
    ranges = {step: {k: [f(x["steps"][step][k]["p"] for x in path) for f in (min, max)]
                     for k in ("above_0", "shown")} for step in STEPS}
    largest = max(rf.standard_errors({"path": dict(enumerate(path)), "gaps": gaps}))
    return {"seed": SEED, "chains": rf.CHAINS, "steps": rf.STEPS, "reps": rf.REPS, **sizes,
            "largest_standard_error": largest, "precise_enough": largest <= rf.MAX_SE,
            "path_games": {"games": list(REPEAT_GAMES), "runs_per_config": RUNS_EACH,
                           "evidence": path, "ranges": ranges},
            "new_games": gaps}


# --- everything ------------------------------------------------------------------------------

def set_entry(s: RunSet, runs: Mapping[tuple[str, str], Mapping], share: Mapping[str, float],
              pace_of: Mapping[str, float], counted: Sequence[Mapping[str, Any]]) -> dict:
    """One set's costs, hours, elapsed times and capacity."""
    t = total(runs[cell] for cell in s.cells)
    with_reruns = {k: t[k] * (1 + share[k]) for k in ("usd", "hours")}
    cut = math.fsum(runs[cell].get("usd_cut_at_the_clock", runs[cell]["usd"]) for cell in s.cells)
    return {
        "name": s.name, "configs": list(s.configs), "runs_per_config": dict(s.runs),
        "runs": len(s.cells), "steps": s.steps,
        "usd": {"now": t["usd"], "now_with_reruns": with_reruns["usd"],
                "from_2027": t["usd"] * PRICE_FACTOR_2027,
                "from_2027_with_reruns": with_reruns["usd"] * PRICE_FACTOR_2027,
                "now_cut_at_the_clock": cut,
                "now_cut_with_reruns": cut * (1 + share["usd"])},
        "hours": {"counted": t["hours"], "with_reruns": with_reruns["hours"]},
        "at_once": schedule([[runs[cell]["hours"] for cell in one] for one in s.passes], pace_of),
        "capacity": {**{k: t[k] for k in ("calls", *TOKENS)}, "peak": peak(counted, s.configs)}}


def options(results: Path = RESULTS, prereg: Path = runmeta.REPO_ROOT / "PREREG.md", *,
            jobs: int = 1, **sizes: int) -> dict:
    new_games = choose_new_games(_rows(results / ELIGIBILITY))
    check_held_out(new_games, prereg.read_text(encoding="utf-8"))
    metas = {name: r16.metas_in(results / name) for name in (r16.PATH_EXPERIMENT,
                                                             rf.R14_EXPERIMENT)}
    own = counted_runs(metas[r16.PATH_EXPERIMENT])
    published, billed_over_list = published_adapter(results, (*rf.GAMES, *new_games))
    new, ratios = new_game_runs(own, published, new_games)
    runs = {**own, **new}
    october = rf.october_runs(results)
    share, sets = rf.rerun_share(october), run_sets(new_games)
    speed = {name: p["ratio"] for name, p in rf.paces(results).items()}
    counted = [m for some in metas.values() for m in some
               if m["run_id"] not in rf.replaced_ids(some)]
    r14 = json.loads((results / R14_READING).read_text(encoding="utf-8"))["counts"]
    return {
        "approves": "nothing",
        "new_games": {"games": new_games, "held_out": [g for g in new_games if g in HELD_OUT],
                      "published_adapter": {g: published[g] for g in (*rf.GAMES, *new_games)},
                      "s1_over_published_adapter": ratios,
                      "billed_over_list": billed_over_list},
        "per_run": {f"{g} {c}": dict(runs[g, c]) for g in (*rf.GAMES, *new_games)
                    for c in CONFIGS if (g, c) in runs},
        "rerun_share": share, "pace": speed, "price_factor_2027": PRICE_FACTOR_2027,
        "last_start_utc": r16.LAST_START.isoformat(timespec="minutes"),
        "sets": {s.key: set_entry(s, runs, share, speed, counted) for s in sets},
        "capacity": {**speed_and_throttling(metas), "peak": peak(counted, CONFIGS),
                     "peak_by_config": {c: peak(counted, (c,)) for c in CONFIGS}},
        "odds": odds(october, sets, new_games, results, jobs=jobs, **sizes),
        "not_in_evidence": {"game": "G50T", "level": 1, "source": f"results/{R14_READING}",
                            "cleared": {c: {"runs": r14[c]["registered"],
                                            "cleared": r14[c]["clears"]} for c in ("S0", "S1")}},
    }


# --- output ----------------------------------------------------------------------------------

def _set_lines(o: Mapping[str, Any]) -> list[str]:
    new = o["new_games"]
    return [
        "## The sets", "",
        "| Set | | Configs | Runs per config | Runs | Steps it can test |",
        "|---|---|---|---|---:|---|",
        *(f"| {k} | {s['name']} | {', '.join(s['configs'])} | "
          f"{', '.join(f'{g.upper()} {n}' for g, n in s['runs_per_config'].items())} | "
          f"{s['runs']} | {', '.join(s['steps']) or 'none'} |" for k, s in o["sets"].items()), "",
        ("Configs: " + ", ".join(f"{c} is {name}" for c, name in CONFIGS.items()) + ". Steps: "
         + ", ".join(f"{k} is {a} minus {b}" for k, (a, b) in STEPS.items()) + ". Set C also "
         "gives S4 minus S1, which joins replay with the loss of the notes. Set E also gives S2 "
         "minus S0, which joins the summaries with the loss of the notes."), "",
        ("A21 is the design of amendment R16 (PREREG §17.16), and A is its first six passes. "
         "Every other set would need a new dated amendment."), "",
        (f"The new games are the {N_NEW} public games with the lowest published Adapter list cost "
         f"among those with a published gap of at least {MIN_GAP:.0f} points and a published "
         "Standard run that ended normally, without the four path games. PREREG §7.2 set "
         f"{', '.join(g.upper() for g in new['held_out'])} aside as held-out games, and set G is "
         "these three."), ""]


def _run_lines(o: Mapping[str, Any]) -> list[str]:
    new, r = o["new_games"], o["new_games"]["s1_over_published_adapter"]

    def spread(k: str) -> str:
        low, high = (f(r[k]["per_game"].values()) for f in (min, max))
        return f"{r[k]['ratio']:.2f} ({low:.2f} to {high:.2f} from game to game)"

    capped = [g.upper() for g in new["games"]
              if o["per_run"][f"{g} S1"]["hours_without_the_clock"] > CLOCK_H]
    from_list = [g.upper() for g in new["games"]
                 if new["published_adapter"][g]["billed_is_estimated_from_list"]]
    twice = {k: v["list_usd"] * PRICE_FACTOR_2027 for k, v in o["per_run"].items()}
    over = [k.upper() for k, v in twice.items() if v > GUARD_LIST_USD]
    most = max(o["per_run"], key=lambda k: o["per_run"][k]["list_usd"])
    return [
        "## One run", "",
        "| Run | Billed $ | List $ | Hours | Based on |", "|---|---:|---:|---:|---|",
        *(f"| {k.upper()} | {v['usd']:.2f} | {v['list_usd']:.2f} | {v['hours']:.1f} | "
          f"{v.get('run_id', 'published Adapter run, scaled')} |" for k, v in o["per_run"].items()),
        "",
        ("A path game's run costs and takes what October's counted run of that game and config "
         "did. S1 on a new game is the published Adapter run times what our S1 runs cost and took "
         f"over the published Adapter runs on the four path games. That ratio is {spread('usd')} "
         f"for cost and {spread('hours')} for hours, so a single new game can differ a lot. "
         f"{', '.join(capped)} would pass the {CLOCK_H:.0f} h clock at that ratio, and their "
         "hours are set to the clock. Their costs are not cut, so they are high readings."), "",
        (f"{' and '.join(from_list)} have a published list cost only. It is multiplied by "
         f"{new['billed_over_list']:.3f}, the billed over the list cost of the "
         "seven games that have both."), "",
        (f"The harness ends a run at ${GUARD_LIST_USD:.0f} at list prices (D22). The highest "
         f"expected list cost is {most.upper()}'s ${o['per_run'][most]['list_usd']:.0f}. At the "
         f"doubled prices {' and '.join(over) or 'no run'} would pass that limit, so the costs "
         "from January 1 assume a higher one."), ""]


def _cost_lines(o: Mapping[str, Any]) -> list[str]:
    share = o["rerun_share"]
    return [
        "## Cost, in billed $", "",
        ("| Set | Runs | Now | Now, with re-runs | From 2027-01-01 | From 2027-01-01, with "
         "re-runs |"), "|---|---:|---:|---:|---:|---:|",
        *(f"| {k} | {s['runs']} | " + " | ".join(
            f"{s['usd'][x]:.0f}" for x in ("now", "now_with_reruns", "from_2027",
                                           "from_2027_with_reruns")) + " |"
          for k, s in o["sets"].items()), "",
        (f"The re-run allowance is October's share: {100 * share['usd']:.0f}% of the cost and "
         f"{100 * share['hours']:.0f}% of the hours. Gemini 3.8 Flash's input, cached input and "
         f"output prices all double on 2027-01-01 (docs/background.md)."), "",
        ("**The costs of F and G are high readings.** Some of their runs would reach the "
         f"{CLOCK_H:.0f} h clock, and the table does not cut their cost there. Cut in proportion "
         "to the hours, and with re-runs in brackets: " + " and ".join(
             f"{k} ${s['usd']['now_cut_at_the_clock']:.0f} "
             f"(${s['usd']['now_cut_with_reruns']:.0f})"
             for k, s in o["sets"].items() if k in "FG") + "."), "",
        "## Run hours", "",
        "| Set | Counted runs | With re-runs |", "|---|---:|---:|",
        *(f"| {k} | {s['hours']['counted']:.1f} | {s['hours']['with_reruns']:.1f} |"
          for k, s in o["sets"].items()), ""]


def _time_lines(o: Mapping[str, Any]) -> list[str]:
    pace_of = o["pace"]

    def cell(x: Mapping[str, Any]) -> str:
        start = x["latest_first_start_utc"][:16].replace("T", " ")
        return f"{x['elapsed_days']:.1f} | {start}"

    rows = [f"| {k} | {n} | {x['busiest_hours']:.1f} | "
            + " | ".join(cell(x["pace"][p]) for p in pace_of) + " |"
            for k, s in o["sets"].items() for n, x in s["at_once"].items()]
    names = {"october": "October's pace", "r14": "R14's pace"}
    return [
        "## Elapsed time and latest first start (UTC)", "",
        "| Set | Runs at once | Busiest stream, run hours | "
        + " | ".join(f"{names[p]}, days | {names[p]}, latest first start" for p in pace_of)
        + " |", "|---|---:|---:|" + "---:|---|" * len(pace_of), *rows, "",
        (f"A pace is elapsed over counted run hours: {pace_of['october']:.2f} in October and "
         f"{pace_of['r14']:.2f} in R14. It holds the gaps, stops and re-runs of its block. A "
         "stream takes whole passes, longest first, so the configs of one pass run one after "
         "another in the same stream."), "",
        ("From the latest first start, the last run of the busiest stream still starts by "
         f"{r16.LAST_START:%Y-%m-%d %H:%M} UTC, with nothing to spare. The shortest run is taken "
         "to come last, which is the cautious reading. R16's own forecast knows its order, so its "
         "dates for A21 are a little later. The launcher allows one ARC run at a time "
         "(arc/README.md), and both paces were measured that way. For two or three at once they "
         "are assumed to hold for each stream."), ""]


def _odds_lines(o: Mapping[str, Any]) -> list[str]:
    x, g50t = o["odds"], o["not_in_evidence"]
    path, new = x["path_games"], x["new_games"]
    precise = "." if x["precise_enough"] else f", above the {rf.MAX_SE} asked for."
    testing = {s: ", ".join(k for k, v in o["sets"].items() if s in v["steps"]) for s in STEPS}

    def share(y: Mapping[str, float]) -> str:
        return f"{100 * y['median']:.0f}% ({100 * y['q05']:.0f}% to {100 * y['q95']:.0f}%)"

    rows = []
    for k, s in new["sets"].items():
        for c, name in (("S1", "S1"), ("S0", "a new S0 run, for comparison")):
            rows.append(f"| {k} | {name} | {share(s[c]['share'])} | "
                        f"{100 * s[c]['above_published_standard']['p']:.0f}% |")
    r14 = g50t["cleared"]
    return [
        "## What the runs could show", "",
        (f"Simulated with `analysis.r16_forecast`'s model of how runs clear levels: "
         f"{x['chains']:,} drawn truths and {x['reps']} sets of new runs for each. The largest "
         f"standard error is {x['largest_standard_error']:.3f}{precise} The odds depend on the "
         "model, and they are a guide for planning."), "",
        (f"**On {' and '.join(g.upper() for g in path['games'])}, "
         f"{path['runs_per_config']} runs per config.** Each range is over the odds with and "
         "without ARC's published runs as evidence."), "",
        ("| Step | Sets that test it | Chance that the true mean difference is above 0 | Chance "
         "that one exact test at 5% shows it |"), "|---|---|---|---|",
        *(f"| {STEP_NAMES[s]} | {testing[s]} | {rf.percent(path['ranges'][s]['above_0'])} | "
          f"{rf.percent(path['ranges'][s]['shown'])} |" for s in STEPS), "",
        ("The test is one-sided, shuffles the two configs' runs within each game, and stands "
         "alone, without Holm's correction for several tests. The odds of R16's own two tests with "
         "Holm are in `results/r16_forecast/`. A21 has a fourth run per config on FT09, which this "
         "table leaves out."), "",
        ("**On the new games, one S1 run each.** The share of the published gap that the new runs "
         "recover is their mean score minus the published Standard mean, over the published "
         "Adapter mean minus the published Standard mean."), "",
        ("| Set | New runs | Share recovered: median (5% to 95%) | Chance that their mean is above "
         "published Standard's |"), "|---|---|---|---:|", *rows, "",
        ("The published means are " + " and ".join(
            f"{s['published_standard']:.1f} (Standard) and {s['published_adapter']:.1f} (Adapter) "
            f"for set {k}" for k, s in new["sets"].items())
         + ". Each comes from one run per game. The games were chosen for a large published gap, "
         "so a new run of any config tends to score above the published Standard run. The "
         "comparison rows give a rough idea of how much of that a new Standard run would give. "
         "The model corrects neither for how the games were chosen nor for the 12 h clock, which "
         "some of these runs would reach, so the shares are probably high. Sets F and G have no "
         "new S0 run, so they cannot separate S1's effect from the choice of games. The evidence "
         "here is October's runs and the published runs on all nine games, so there is one number "
         "and not a range."), "",
        (f"**Not in this evidence:** the repeats of {g50t['game']}'s level {g50t['level']} "
         f"(`{g50t['source']}`), where S0 cleared the level in {r14['S0']['cleared']} of "
         f"{r14['S0']['runs']} runs and S1 in {r14['S1']['cleared']} of {r14['S1']['runs']}. They "
         "were stopped after level 1 or 150 actions, and they bear on the loss step."), ""]


def _capacity_lines(o: Mapping[str, Any]) -> list[str]:
    c = o["capacity"]
    every, top = c["all"], c["peak"]
    return [
        "## Capacity", "",
        ("| Set | Model calls | Input tokens, M | of which cached, M | Output tokens, M | Highest "
         "input tokens per minute in a counted run of its configs |"),
        "|---|---:|---:|---:|---:|---:|",
        *(f"| {k} | {s['capacity']['calls']:,.0f} | "
          + " | ".join(f"{s['capacity'][t] / 1e6:.1f}" for t in TOKENS)
          + f" | {s['capacity']['peak']['input_tokens_per_minute']:,.0f} |"
          for k, s in o["sets"].items()), "",
        ("Re-runs are not in these totals. Output tokens include thinking. The highest input rate "
         f"in any counted run was {top['input_tokens_per_minute']:,.0f} tokens per minute "
         f"({top['run_id']}), cached tokens included. It is the mean over that run, so single "
         "minutes can be higher. The rates of runs going at once add up."), "",
        (f"Over all {every['runs']} runs in `results/arc_path` and `results/arc_g50t`, "
         f"{every['throttled_responses']} responses were throttled, against "
         f"{every['http_requests']:,} HTTP requests ("
         + ", ".join(f"{v['throttled_responses']} of {v['http_requests']:,} in {name}"
                     for name, v in c["by_experiment"].items())
         + "). All of these runs went one at a time."), "",
        ("| Config | Runs | Median seconds per call | Output tokens per call | Highest input "
         "tokens per minute |"), "|---|---:|---:|---:|---:|",
        *(f"| {k} | {v['runs']} | {v['median_s_per_call']:.0f} | "
          f"{v['output_tokens_per_call']:,.0f} | "
          f"{c['peak_by_config'][k]['input_tokens_per_minute']:,.0f} |"
          for k, v in c["by_config"].items()), "",
        ("The seconds are the median over runs of each run's own median call. The tokens are all "
         "output tokens over all calls. Both take every run, the replaced ones included, and the "
         "last column takes the counted ones."), ""]


def summary_lines(o: Mapping[str, Any]) -> list[str]:
    return ["# Further ARC runs: what each set would cost, take and could show ($0)", "",
            ("This page approves nothing. It prices sets of runs from the runs made so far and "
             "from ARC's published ones."), "",
            *_set_lines(o), *_cost_lines(o), *_time_lines(o), *_odds_lines(o),
            *_capacity_lines(o), *_run_lines(o),
            "## What this rests on", "",
            ("Every number assumes that the model served has not changed since October, that every "
             "seed ends with a counted run, and that a new run costs and takes what one earlier "
             "run did. Each path game and config has only one counted run, and S1 has none on the "
             "new games, so the real costs and hours will scatter around these. October's S1 runs "
             "on FT09 and SB26 played under a smaller summary budget than the current profile "
             "(PREREG §17.7).")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--no-write", action="store_true", help="print only")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="write from a dirty tree (recorded in meta.json)")
    ap.add_argument("--out-root", type=Path, default=None,
                    help="write under DIR/results/... instead of the repository (a trial)")
    ap.add_argument("--jobs", type=int, default=3, choices=(1, 2, 3),
                    help="simulations to run at once (default 3)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    now, git = datetime.now(UTC), runmeta.git_state()
    try:
        if git["git_dirty"] and not (a.allow_dirty or a.no_write):
            raise Refusal("the tree is dirty. Commit first or pass --allow-dirty")
        o = options(jobs=a.jobs)
    except Refusal as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    text = "\n".join(summary_lines(o)) + "\n"
    print(text)
    if a.no_write:
        return 0
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    out = (a.out_root / "results" if a.out_root else RESULTS) / OUT_NAME / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "options.json").write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n",
                                      encoding="utf-8", newline="\n")
    (out / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    runmeta.write_meta(
        out, git=git, experiment=OUT_NAME, run_id=run_id, cell_or_config="run_sets",
        config={"sets": {k: {x: s[x] for x in ("configs", "runs_per_config")}
                         for k, s in o["sets"].items()},
                "inputs": [f"{r16.PATH_EXPERIMENT}/", f"{rf.R14_EXPERIMENT}/", rf.PUBLISHED,
                           ELIGIBILITY, PUBLISHED_COSTS, R14_READING, "PREREG.md §7.2"],
                "min_gap": MIN_GAP, "normal_endings": list(NORMAL_ENDINGS), "n_new": N_NEW,
                "clock_h": CLOCK_H, "price_factor_2027": PRICE_FACTOR_2027,
                "guard_list_usd": GUARD_LIST_USD, "streams": list(STREAMS),
                "last_start_utc": o["last_start_utc"], "alpha": reading.ALPHA,
                "runs_each": RUNS_EACH, "chains": rf.CHAINS, "steps": rf.STEPS, "reps": rf.REPS,
                "scale_range": list(rf.SCALE_RANGE)},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None,
        template_id=[*rf.GAMES, *o["new_games"]["games"]], repeat_index=None,
        seeds={"rng": SEED}, started_utc=now.isoformat(timespec="seconds"),
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=None, outputs=list(OUTPUTS), paid_calls=0,
        allow_dirty=a.allow_dirty, numpy=np.__version__, scipy=scipy.__version__)
    print(f"written: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

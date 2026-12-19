"""Repeated moves at the edge of the Standard window (``arc/realplay/REPEATS.md``).

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -m arc.realplay.repeats \\
        [--run-id <UTC stamp>] [--allow-dirty] [--no-write] [--out-root <dir>]

The question: when a run of ARC's Standard harness comes back to a screen where it has already
tried a move that did nothing, does it try that move again more often once that try has left its
context window? Exploratory: the question and the test were chosen after a look at the same
recordings. $0: it reads cached files only, inside ``netguard.no_network()``. No model, engine or
network is used.

**Inputs.** Every cached recording ``arc_public/recordings/<game>/<guid>.ndjson`` whose cached
session record ``arc_public/sessions/<guid>.json`` names a Standard configuration, as route A's
``context.standard_runs_in_cache`` lists them (``context.is_standard``: the configuration does
not end in ``-provider-adapter``). Only Standard runs are counted. Each such recording is read
once, as a stream, and gives both route A's D10 call record (``context.run_calls_from_lines``)
and the lines this count needs. The window of each call is route A's D10 (SPEC.md D10):
``context.fit_config`` per configuration over all those recordings, then ``context.measure_run``.

**Definitions** (REPEATS.md, "Definitions").

- *Line, call.* Line ``i`` of a recording (0-based, line 0 is the start) is the state after the
  ``i``-th action. Line ``i >= 1`` is a call when its metadata is not null (``io.metadata``), its
  action is not ``RESET``, and the state of line ``i - 1`` is neither ``GAME_OVER`` nor ``WIN``.
  The call on line ``i`` was made on the observation of line ``i - 1``.
- *Screen.* The last frame of a line without its top 2 and bottom 2 rows (rows 2 to 61), compared
  exactly. *Level* is the line's ``levels_completed``.
- *Action.* The full action label with a click's coordinates (``io.label``): ``ACTION6(40,33)``
  and ``ACTION6(40,34)`` are different actions.
- *No-op try.* A call on line ``t`` whose lines ``t - 1`` and ``t`` have the same level and the
  same screen, and whose line ``t`` state is not ``GAME_OVER`` or ``WIN``. An animation that ends
  on the same screen counts. Its key is (level, screen of line ``t - 1``, action).
- *Return.* A call on line ``i`` whose line ``i - 1`` has a level and screen for which at least
  one no-op try exists on an earlier line ``t < i`` of the same run, at any attempt of the level
  (a reset does not clear them). Its *known actions* are the actions with such a try, and
  ``t_a`` is the line of the latest no-op try of action ``a`` before ``i``.
- *Repeat.* The return's action equals the known action ``a``. *Distance* is ``i - t_a``.
- *Window.* D10 measures ``k``, the newest whole steps the call on line ``i`` held, so
  ``o = i - k`` is the oldest observation in view.
- *Margin* of known action ``a`` at the call on line ``i``: ``m = (t_a - 1) - o``. With
  ``m >= 0`` the observation the latest try was made on is in view, with ``m < 0`` it was
  dropped. ``m = -1`` counts as dropped, since the harness drops a step's observation and the
  reply that answered it together.

**The count.** One row per return on a measured call and known action at distance 2 or more:
game, run, configuration, level, screen, action, distance, margin, and whether the return
repeated the action. *Just in view* is margin 0, 1 or 2. *Just dropped* is margin -1, -2 or -3.

- *H1.* Repeats over rows, for just in view and for just dropped.
- *H2.* Strata are (game, run, level, screen, action). Over the strata with rows on both sides,
  the Mantel-Haenszel risk difference (just dropped minus just in view) with weights
  ``w = n1 * n0 / (n1 + n0)``. A game's terms ``w * (p1 - p0)`` and weights are summed, and the
  estimate is all games' terms over all games' weights, in percentage points. Its 95% interval
  comes from 10,000 bootstrap resamples of the games with strata on both sides, with replacement
  (``numpy.random.default_rng(20261218)``), as percentiles 2.5 and 97.5.
- *H3.* Each such game's own estimate (its terms over its weights), and how many are above 0,
  below 0 and exactly 0.
- *H4.* H1 and H2 again without the 5 games with the most repeats among the just-dropped rows,
  ties broken by game name. Its bootstrap starts a new generator with the same seed.
- *H5.* Over all Standard calls, measured or not, the calls whose action is a known action of
  that call's screen and level whose latest no-op try's observation was dropped (margin below 0
  at that call, any distance). Calls that D10 does not measure are not in the numerator and are
  counted apart.
- *H6.* H1's two rates per configuration. Not a comparison of models: the configurations
  reached different screens.
- *Coverage.* Recordings read, Standard runs, calls, measured calls, no-op tries, returns, rows,
  games.

**Rules.** R1: a call D10 does not measure is left out of H1 to H4 and counted apart. R2:
distance 1 is left out, because the try is then always the newest step in view. R3: no frames,
replies or per-row data go to committed files. The rows go to
``results/raw/realplay_repeats/<run_id>/rows.csv`` (gitignored), and the committed
``summary.json``, ``summary.md`` and ``meta.json`` hold counts, rates and game-level estimates.

**Choices where REPEATS.md leaves room** (reported to the caller).

- RP-a. A line without a frame has no screen. It is never part of a no-op try, and a call made
  on it is never a return. The coverage counts such lines.
- RP-b. A screen is compared as the canonical JSON text of rows 2 to 61 of the last frame, which
  is an exact comparison. ``rows.csv`` names a screen by the first 16 hex digits of that text's
  sha256, an identifier and not the screen itself.
- RP-c. A call is measured when ``context.measure_run`` gives it a k, whether or not D10-e flags
  it as non-monotone, since route A counts those as measured too. The coverage counts the
  non-monotone calls and rows.
- RP-d. The bootstrap pool is sorted by game name. All indices come from one call,
  ``rng.integers(0, G, size=(10_000, G))``, and row r is resample r. The percentiles are
  ``numpy.percentile``'s default (linear interpolation).
- RP-e. The per-game sums and the point estimates use exact fractions, so "exactly 0" in H3 is
  exact. The bootstrap uses floats.
- RP-f. H4 ranks the games that have just-dropped rows by their repeats among those rows (most
  first), then by name, and removes the first 5.
- RP-g. H5 divides by every Standard call. Its numerator needs a measured call. A call that
  repeats a known action but is not measured is counted apart, and so is every unmeasured call.
  The repeat calls whose latest try is still in view are reported too.
- RP-h. R1 reports the returns on unmeasured calls and their (return, known action) pairs at
  distance 2 or more. R2 reports the pairs at distance 1 on measured returns.
- RP-i. A run's configuration is its session record's ``config``. A recording without one is
  listed as unknown and not counted (route A's fallback to the pair list is not used, because
  REPEATS.md names only the recordings and session records as inputs).
- Dirty-a. The tree is dirty when ``git status --porcelain --untracked-files=all`` lists anything
  outside ``results/realplay_repeats/``. A dirty tree is refused unless ``--allow-dirty``, which
  meta.json records. ``--no-write`` writes nothing and is never refused for a dirty tree.
- Out-a. ``--out-root DIR`` writes under ``DIR/results/realplay_repeats/<run_id>/`` and
  ``DIR/results/raw/realplay_repeats/<run_id>/`` instead of the repository (a trial). An
  existing output folder of the run id is refused, never overwritten.
- Rows-a. Besides REPEATS.md's fields, ``rows.csv`` gives each row's call line, its k, its side
  and D10-e's monotone flag, so a reader can recount H1 to H4 from the file alone.

summary.json and summary.md hold no run id, timestamp or timing, so a rerun on the same inputs
gives the same bytes. meta.json holds the git commit and dirty flag, the package versions, the
sha256 of REPEATS.md, of the code and of every cached input read (and a digest of them), the D10
fits, the start and end times and the exit reason. It has no token or cost fields.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from fractions import Fraction
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any

import numpy as np

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arc.realplay import context, io, netguard
from common import runmeta

EXPERIMENT = "realplay_repeats"
DEFINITIONS_PATH = Path(__file__).resolve().parent / "REPEATS.md"
CODE_DIR = Path(__file__).resolve().parent
CODE_FILES = ("repeats.py", "context.py", "history.py", "io.py", "netguard.py")
OUT_ROOT = io.REPO / "results" / EXPERIMENT
RAW_OUT_ROOT = io.REPO / "results" / "raw" / EXPERIMENT
PACKAGES = ("numpy", "statsmodels")

SEED = 20261218
RESAMPLES = 10_000
PERCENTILES = (2.5, 97.5)
MIN_DISTANCE = 2                          # R2
IN_VIEW = frozenset({0, 1, 2})            # margins of "just in view"
DROPPED = frozenset({-1, -2, -3})         # margins of "just dropped"
HEAVY_GAMES = 5                           # H4
ENDED = frozenset({"GAME_OVER", "WIN"})
SCREEN_ROWS = slice(2, 62)                # rows 2 to 61 of 64
SCREEN_ID_HEX = 16                        # RP-b
SIDE_IN_VIEW = "just_in_view"
SIDE_DROPPED = "just_dropped"
SIDES = (SIDE_IN_VIEW, SIDE_DROPPED)
ROW_FIELDS = ("game_id", "guid", "config", "level", "screen", "action", "line", "k",
              "distance", "margin", "side", "repeated", "monotone")

_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class Refused(RuntimeError):
    """The run was refused before anything was written (dirty tree, existing outputs, ...)."""


# ── Lines ─────────────────────────────────────────────────────────────────────


def screen_text(frame: Sequence) -> str:
    """RP-b: rows 2 to 61 of one frame as canonical JSON text (exact comparison)."""
    return json.dumps(frame[SCREEN_ROWS], separators=(",", ":"))


@dataclass
class RunLines:
    """What the count needs from one recording, one entry per line (no frames kept)."""

    game_id: str
    guid: str
    config: str
    level: list[int] = field(default_factory=list)
    screen: list[int | None] = field(default_factory=list)    # per-run screen id (RP-a)
    state: list[str] = field(default_factory=list)
    action: list[str] = field(default_factory=list)
    has_meta: list[bool] = field(default_factory=list)
    screen_hash: list[str] = field(default_factory=list)      # by screen id (RP-b)
    _ids: dict[str, int] = field(default_factory=dict, repr=False)

    @property
    def n_lines(self) -> int:
        return len(self.level)

    def add(self, line: dict) -> None:
        data = line["data"]
        self.level.append(int(data["levels_completed"]))
        self.state.append(data["state"])
        self.action.append(io.label(line))
        self.has_meta.append(io.metadata(line) is not None)
        frames = data.get("frame") or []
        self.screen.append(self._screen_id(screen_text(frames[-1])) if frames else None)

    def _screen_id(self, text: str) -> int:
        sid = self._ids.get(text)
        if sid is None:
            sid = self._ids[text] = len(self.screen_hash)
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            self.screen_hash.append(digest[:SCREEN_ID_HEX])
        return sid

    def release(self) -> None:
        """Drop the screen texts once every line is in (the ids and hashes stay)."""
        self._ids = {}

    @classmethod
    def from_lines(cls, lines: Iterable[dict], game_id: str = "", guid: str = "",
                   config: str = "") -> RunLines:
        run = cls(game_id, guid, config)
        for line in lines:
            run.add(line)
        run.release()
        return run


def is_call(run: RunLines, i: int) -> bool:
    """A call: metadata not null, action not RESET, line ``i - 1`` neither GAME_OVER nor WIN."""
    return (1 <= i < run.n_lines and run.has_meta[i] and run.action[i] != "RESET"
            and run.state[i - 1] not in ENDED)


def is_noop_try(run: RunLines, t: int) -> bool:
    """A call whose lines ``t - 1`` and ``t`` share level and screen, not ending the game."""
    return (is_call(run, t) and run.screen[t - 1] is not None
            and run.level[t] == run.level[t - 1] and run.screen[t] == run.screen[t - 1]
            and run.state[t] not in ENDED)


@dataclass
class Events:
    """One run's calls, no-op tries, and per return line its known actions with ``t_a``."""

    calls: list[int]
    tries: list[int]
    returns: dict[int, dict[str, int]]


def events(run: RunLines) -> Events:
    calls: list[int] = []
    tries: list[int] = []
    returns: dict[int, dict[str, int]] = {}
    latest: dict[tuple[int, int], dict[str, int]] = {}    # (level, screen) -> action -> t
    for i in range(1, run.n_lines):
        if not is_call(run, i):
            continue
        calls.append(i)
        prev = run.screen[i - 1]
        if prev is None:                                   # RP-a
            continue
        key = (run.level[i - 1], prev)
        known = latest.get(key)
        if known:
            returns[i] = dict(known)                       # tries on lines t < i only
        if is_noop_try(run, i):
            tries.append(i)
            latest.setdefault(key, {})[run.action[i]] = i
    return Events(calls, tries, returns)


# ── Rows of one run ───────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Row:
    game_id: str
    guid: str
    config: str
    level: int
    screen_id: int
    screen: str
    action: str
    line: int
    k: int
    distance: int
    margin: int
    repeated: bool
    monotone: bool | None = None

    @property
    def side(self) -> str | None:
        return side_of(self.margin)

    @property
    def stratum(self) -> tuple:
        return (self.game_id, self.guid, self.level, self.screen_id, self.action)

    def csv_row(self) -> dict:
        return {"game_id": self.game_id, "guid": self.guid, "config": self.config,
                "level": self.level, "screen": self.screen, "action": self.action,
                "line": self.line, "k": self.k, "distance": self.distance,
                "margin": self.margin, "side": self.side or "", "repeated": int(self.repeated),
                "monotone": "" if self.monotone is None else int(self.monotone)}


def side_of(margin: int) -> str | None:
    if margin in IN_VIEW:
        return SIDE_IN_VIEW
    if margin in DROPPED:
        return SIDE_DROPPED
    return None


def margin_of(i: int, k: int, t_a: int) -> int:
    """``m = (t_a - 1) - o`` with ``o = i - k``, the oldest observation in view."""
    return (t_a - 1) - (i - k)


@dataclass
class RunCount:
    """One run's rows and the counts of its coverage, R1, R2 and H5."""

    game_id: str
    guid: str
    config: str
    rows: list[Row]
    counts: Counter


def count_run(run: RunLines, k_of: Mapping[int, int | None],
              monotone_of: Mapping[int, bool | None] | None = None) -> RunCount:
    """Rows and counts of one run, given D10's k per call line (None or absent: not measured)."""
    ev = events(run)
    monotone_of = monotone_of or {}
    c: Counter = Counter()
    c["lines"] = run.n_lines
    c["lines_without_frame"] = sum(s is None for s in run.screen)
    c["calls"] = len(ev.calls)
    c["noop_tries"] = len(ev.tries)
    c["returns"] = len(ev.returns)
    rows: list[Row] = []
    for i in ev.calls:
        k = k_of.get(i)
        if k is None:
            c["calls_not_measured"] += 1
        else:
            c["calls_measured"] += 1
            if monotone_of.get(i) is False:
                c["calls_measured_non_monotone"] += 1
        known = ev.returns.get(i)
        if not known:
            continue
        act = run.action[i]
        if k is None:
            c["returns_not_measured"] += 1                                  # R1
            c["pairs_not_measured_d2"] += sum(i - t >= MIN_DISTANCE for t in known.values())
        else:
            c["returns_measured"] += 1
        for a, t in sorted(known.items()):
            d = i - t
            if k is None:
                continue
            if d < MIN_DISTANCE:
                c["pairs_distance_1"] += 1                                  # R2
                continue
            rows.append(Row(run.game_id, run.guid, run.config, run.level[i - 1],
                            run.screen[i - 1], run.screen_hash[run.screen[i - 1]], a, i, k,
                            d, margin_of(i, k, t), act == a, monotone_of.get(i)))
        # H5: the call's own action among the known actions, any distance
        if act in known:
            c["h5_repeat_calls"] += 1
            if k is None:
                c["h5_repeat_calls_not_measured"] += 1
            elif margin_of(i, k, known[act]) < 0:
                c["h5_numerator"] += 1
            else:
                c["h5_repeat_calls_in_view"] += 1
    c["rows"] = len(rows)
    c["rows_non_monotone"] = sum(r.monotone is False for r in rows)
    return RunCount(run.game_id, run.guid, run.config, rows, c)


# ── H1 to H6 ──────────────────────────────────────────────────────────────────


def _rate(rows: int, repeats: int) -> dict:
    return {"rows": rows, "repeats": repeats, "rate": repeats / rows if rows else None}


def rates(rows: Iterable[Row]) -> dict:
    """H1: repeats over rows, for just in view and for just dropped."""
    n: Counter = Counter()
    r: Counter = Counter()
    for row in rows:
        s = row.side
        if s is not None:
            n[s] += 1
            r[s] += row.repeated
    return {s: _rate(n[s], r[s]) for s in SIDES}


def strata(rows: Iterable[Row], side: Callable[[Row], str | None] = lambda r: r.side,
           key: Callable[[Row], tuple] = lambda r: r.stratum
           ) -> dict[tuple, dict[str, list[int]]]:
    """Per stratum and side, ``[rows, repeats]``, over the rows of either side. `side` and
    `key` default to H2's: the row's side and (game, run, level, screen, action). The key's
    first element must be the game."""
    out: dict[tuple, dict[str, list[int]]] = {}
    for row in rows:
        s = side(row)
        if s is None:
            continue
        cell = out.setdefault(key(row), {SIDE_IN_VIEW: [0, 0], SIDE_DROPPED: [0, 0]})[s]
        cell[0] += 1
        cell[1] += row.repeated
    return out


def game_terms(rows: Iterable[Row], side: Callable[[Row], str | None] = lambda r: r.side,
               key: Callable[[Row], tuple] = lambda r: r.stratum) -> dict[str, dict]:
    """H2: per game, the summed terms ``w * (p1 - p0)`` and weights over strata on both sides.

    With ``n1, r1`` the just-dropped rows and repeats and ``n0, r0`` the just-in-view ones,
    ``w * (p1 - p0) = (n0 * r1 - n1 * r0) / (n1 + n0)`` and ``w = n1 * n0 / (n1 + n0)``,
    kept as exact fractions (RP-e).
    """
    out: dict[str, dict] = {}
    for k, sides in strata(rows, side, key).items():
        n1, r1 = sides[SIDE_DROPPED]
        n0, r0 = sides[SIDE_IN_VIEW]
        if n1 == 0 or n0 == 0:
            continue
        g = out.setdefault(k[0], {"term": Fraction(0), "weight": Fraction(0),
                                    "n_strata": 0, "n_rows": 0})
        g["term"] += Fraction(n0 * r1 - n1 * r0, n1 + n0)
        g["weight"] += Fraction(n1 * n0, n1 + n0)
        g["n_strata"] += 1
        g["n_rows"] += n1 + n0
    return dict(sorted(out.items()))


def mh_estimate(terms: Mapping[str, dict]) -> Fraction | None:
    """H2: all games' terms over all games' weights (a fraction, not yet in points)."""
    w = sum((g["weight"] for g in terms.values()), Fraction(0))
    if w == 0:
        return None
    return sum((g["term"] for g in terms.values()), Fraction(0)) / w


def bootstrap(terms: Mapping[str, dict], seed: int = SEED,
              resamples: int = RESAMPLES) -> dict:
    """H2's interval: resample the games with replacement (RP-d), in percentage points."""
    pool = sorted(terms)
    out = {"n_games": len(pool), "games": pool, "seed": seed, "resamples": resamples,
           "percentiles": list(PERCENTILES), "ci95_pp": None}
    if not pool:
        return out
    t = np.array([float(terms[g]["term"]) for g in pool])
    w = np.array([float(terms[g]["weight"]) for g in pool])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(pool), size=(resamples, len(pool)))
    est = t[idx].sum(axis=1) / w[idx].sum(axis=1) * 100.0
    lo, hi = np.percentile(est, PERCENTILES)
    out["ci95_pp"] = [float(lo), float(hi)]
    return out


def _pp(x: Fraction | None) -> float | None:
    return None if x is None else float(x * 100)


def h2(rows: Sequence[Row], seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    terms = game_terms(rows)
    est = mh_estimate(terms)
    boot = bootstrap(terms, seed, resamples)
    return {"estimate_pp": _pp(est), "ci95_pp": boot["ci95_pp"], "n_games": boot["n_games"],
            "games": boot["games"], "n_strata": sum(g["n_strata"] for g in terms.values()),
            "n_rows_in_strata": sum(g["n_rows"] for g in terms.values()),
            "bootstrap": {k: boot[k] for k in ("seed", "resamples", "percentiles")}}


# ── Added after review (REPEATS.md, "Added on 2026-12-18 after the first committed run") ──

EDGE_MARGINS = range(-6, 7)                # the margins shown one by one
SAME_DISTANCES = range(2, 14)              # 2 to 13 steps between the try and the return


def _in_or_dropped(row: Row) -> str | None:
    """The side by the margin's sign alone, for rows 2 to 13 steps after their try."""
    if row.distance not in SAME_DISTANCES:
        return None
    return SIDE_IN_VIEW if row.margin >= 0 else SIDE_DROPPED


def edge_checks(rows: Sequence[Row], seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    """Whether the jump is at the window's edge or comes with time since the try.

    * ``by_margin``: H1's rate at each margin from -6 to 6. At one window size, margins 0 and
      -1 are one step apart in time, so a jump between them is at the edge.
    * ``same_distance``: rows 2 to 13 steps after their try, in view (margin 0 or more)
      against dropped (below 0), as H2 compares them but with strata (game, distance): the same
      game and the same number of steps since the try, with different window sizes. Its interval
      resamples games as H2's does."""
    by_margin = {}
    for m in EDGE_MARGINS:
        sel = [r for r in rows if r.margin == m]
        by_margin[str(m)] = _rate(len(sel), sum(r.repeated for r in sel))
    terms = game_terms(rows, _in_or_dropped, lambda r: (r.game_id, r.distance))
    boot = bootstrap(terms, seed, resamples)
    pooled: Counter = Counter()
    for r in rows:
        s = _in_or_dropped(r)
        if s is not None:
            pooled[s, "n"] += 1
            pooled[s, "r"] += r.repeated
    return {"by_margin": by_margin,
            "same_distance": {
                "distances": [SAME_DISTANCES.start, SAME_DISTANCES.stop - 1],
                **{s: _rate(pooled[s, "n"], pooled[s, "r"]) for s in SIDES},
                "estimate_pp": _pp(mh_estimate(terms)), "ci95_pp": boot["ci95_pp"],
                "n_games": boot["n_games"],
                "n_strata": sum(g["n_strata"] for g in terms.values())}}


def h3(rows: Sequence[Row]) -> dict:
    """Each game's own estimate (its terms over its weights) and the count of each sign."""
    terms = game_terms(rows)
    per_side: dict[str, dict] = {}
    for g in terms:
        per_side[g] = rates(r for r in rows if r.game_id == g)
    per_game = {}
    signs: Counter = Counter()
    for g, v in terms.items():
        est = v["term"] / v["weight"]
        signs["above_0" if est > 0 else "below_0" if est < 0 else "exactly_0"] += 1
        per_game[g] = {"estimate_pp": _pp(est), "n_strata": v["n_strata"],
                       "weight": float(v["weight"]), **per_side[g]}
    return {"n_games": len(terms), "above_0": signs["above_0"], "below_0": signs["below_0"],
            "exactly_0": signs["exactly_0"], "per_game": per_game}


def heaviest_games(rows: Iterable[Row], n: int = HEAVY_GAMES) -> list[tuple[str, int]]:
    """H4 (RP-f): the games with the most repeats among the just-dropped rows, ties by name."""
    reps: Counter = Counter()
    for row in rows:
        if row.side == SIDE_DROPPED:
            reps[row.game_id] += row.repeated
    return sorted(reps.items(), key=lambda kv: (-kv[1], kv[0]))[:n]


def h4(rows: Sequence[Row], seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    heavy = heaviest_games(rows)
    names = {g for g, _ in heavy}
    rest = [r for r in rows if r.game_id not in names]
    return {"removed": [{"game_id": g, "just_dropped_repeats": n} for g, n in heavy],
            "h1": rates(rest), "h2": h2(rest, seed, resamples)}


def h6(rows: Sequence[Row], counts_by_config: Mapping[str, Counter]) -> dict:
    """H1's two rates per configuration, with the configuration's calls (not a ranking)."""
    out = {}
    for config in sorted(counts_by_config):
        c = counts_by_config[config]
        out[config] = {"runs": c["runs"], "calls": c["calls"],
                       "calls_measured": c["calls_measured"], "rows": c["rows"],
                       **rates(r for r in rows if r.config == config)}
    return out


# ── The whole count ───────────────────────────────────────────────────────────


def summarize(counts: Sequence[RunCount], cache: Mapping[str, Any],
              seed: int = SEED, resamples: int = RESAMPLES) -> dict:
    """summary.json's content from the run counts (no run id, time or per-row data)."""
    rows = [r for rc in counts for r in rc.rows]
    total: Counter = Counter()
    by_config: dict[str, Counter] = {}
    games_runs: set[str] = set()
    for rc in counts:
        total.update(rc.counts)
        bc = by_config.setdefault(rc.config, Counter())
        bc.update(rc.counts)
        bc["runs"] += 1
        games_runs.add(rc.game_id)
    side_rows = Counter(r.side for r in rows)
    coverage = {
        "recordings_in_cache": cache["recordings_in_cache"],
        "recordings_provider_adapter_not_read": cache["n_adapter"],
        "recordings_unknown_config_not_read": cache["n_unknown"],
        "recordings_read": len(counts), "standard_runs": len(counts),
        "games": len(games_runs), "configurations": len(by_config),
        "lines": total["lines"], "lines_without_frame": total["lines_without_frame"],
        "calls": total["calls"], "calls_measured": total["calls_measured"],
        "calls_not_measured": total["calls_not_measured"],
        "calls_measured_non_monotone": total["calls_measured_non_monotone"],
        "noop_tries": total["noop_tries"], "returns": total["returns"],
        "returns_measured": total["returns_measured"],
        "rows": len(rows), "rows_just_in_view": side_rows[SIDE_IN_VIEW],
        "rows_just_dropped": side_rows[SIDE_DROPPED], "rows_other_margins": side_rows[None],
        "rows_non_monotone": total["rows_non_monotone"],
        "games_with_rows": len({r.game_id for r in rows}),
    }
    h5_calls = total["calls"]
    summary = {
        "definitions": "arc/realplay/REPEATS.md",
        "definitions_sha256": io.sha256_file(DEFINITIONS_PATH),
        "exploratory": True,
        "coverage": coverage,
        "h1": rates(rows),
        "h2": h2(rows, seed, resamples),
        "h3": h3(rows),
        "h4": h4(rows, seed, resamples),
        "h5": {"calls": h5_calls, "numerator": total["h5_numerator"],
               "share": total["h5_numerator"] / h5_calls if h5_calls else None,
               "repeat_calls": total["h5_repeat_calls"],
               "repeat_calls_in_view": total["h5_repeat_calls_in_view"],
               "repeat_calls_not_measured": total["h5_repeat_calls_not_measured"],
               "calls_not_measured": total["calls_not_measured"]},
        "h6": h6(rows, by_config),
        "edge_checks": edge_checks(rows, seed, resamples),
        "rules": {"r1": {"calls_not_measured": total["calls_not_measured"],
                         "returns_not_measured": total["returns_not_measured"],
                         "pairs_distance_2_or_more_not_measured":
                             total["pairs_not_measured_d2"]},
                  "r2": {"pairs_distance_1_left_out": total["pairs_distance_1"]}},
        "fits": cache["fits_brief"],
    }
    return summary


def _stream(path: Path, sink: RunLines, digest: Any) -> Iterator[dict]:
    """Every line of a recording, hashed and added to ``sink`` as it passes."""
    with path.open("rb") as fh:
        for raw in fh:
            digest.update(raw)
            if raw.strip():
                line = json.loads(raw)
                sink.add(line)
                yield line


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(io.raw_dir().resolve()).as_posix()
    except ValueError:
        return path.name


def _fit_brief(fit: context.Fit) -> dict:
    return {"unit": fit.unit, "ok": fit.ok, "n_runs": fit.n_runs, "n_calls": fit.n_calls,
            "n_fit_calls": fit.n_fit_calls, "n_within": fit.n_within}


def compute(cap: int = context.MAX_CONTEXT_CHARS, seed: int = SEED,
            resamples: int = RESAMPLES, log=print) -> dict:
    """Read the cache, fit D10, count. Returns the summary, the rows, inputs and fits."""
    found = context.standard_runs_in_cache()
    cached = sorted(io.recordings_dir().glob("*/*.ndjson"))
    inputs: dict[str, str] = {}
    for path in cached:                     # standard_runs_in_cache read these
        sp = io.sessions_dir() / f"{path.stem}.json"
        if sp.exists():
            inputs[_rel(sp)] = io.sha256_file(sp)
    loaded: list[tuple[RunLines, context.RunCalls]] = []
    for n, e in enumerate(found["standard"], 1):
        path = io.recording_path(e["game_id"], e["guid"])
        rl = RunLines(e["game_id"], e["guid"], e["config"])
        h = hashlib.sha256()
        rc = context.run_calls_from_lines(_stream(path, rl, h), e["game_id"], e["guid"],
                                          e["config"], cap)
        rl.release()
        inputs[_rel(path)] = h.hexdigest()
        loaded.append((rl, rc))
        if n % 20 == 0:
            log(f"  read {n} of {len(found['standard'])} Standard recordings")
    by_config: dict[str, list[context.RunCalls]] = {}
    for _, rc in loaded:
        by_config.setdefault(rc.config, []).append(rc)
    fits = {c: context.fit_config(by_config[c], c, cap) for c in sorted(by_config)}
    counts: list[RunCount] = []
    for rl, rc in loaded:
        ms = context.measure_run(fits[rc.config], rc)
        counts.append(count_run(rl, {m.i: m.k for m in ms}, {m.i: m.monotone for m in ms}))
    cache = {"recordings_in_cache": len(cached), "n_adapter": found["n_adapter"],
             "n_unknown": len(found["unknown_config"]),
             "fits_brief": {c: _fit_brief(f) for c, f in fits.items()}}
    summary = summarize(counts, cache, seed, resamples)
    rows = sorted((r for rc in counts for r in rc.rows),
                  key=lambda r: (r.game_id, r.guid, r.line, r.action))
    return {"summary": summary, "rows": rows, "inputs": dict(sorted(inputs.items())),
            "fits": fits}


# ── Outputs ───────────────────────────────────────────────────────────────────


def _clean(obj: Any) -> Any:
    """JSON-safe: NaN and infinities become None, tuples lists, keys strings."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


def _sha_text(obj: Any) -> str:
    text = json.dumps(_clean(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(_clean(obj), indent=2, ensure_ascii=False, allow_nan=False)
                    + "\n", encoding="utf-8", newline="\n")


def write_rows(path: Path, rows: Iterable[Row]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=ROW_FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r.csv_row())


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.1f}%"


def _num(x: float | None, nd: int = 1) -> str:
    return "n/a" if x is None else f"{x:+.{nd}f}"


def _ci(ci: Sequence[float] | None) -> str:
    return "n/a" if ci is None else f"{ci[0]:+.1f} to {ci[1]:+.1f}"


def _rate_text(r: dict) -> str:
    return f"{r['repeats']} of {r['rows']} rows ({_pct(r['rate'])})"


def headline(s: dict) -> list[str]:
    """The headline numbers, one per line (printed by the CLI)."""
    cov, h1, h2_, h3_, h4_, h5 = (s["coverage"], s["h1"], s["h2"], s["h3"], s["h4"], s["h5"])
    removed = ", ".join(g["game_id"] for g in h4_["removed"])
    out = [
        (f"coverage: {cov['recordings_read']} Standard recordings of "
         f"{cov['recordings_in_cache']} cached, {cov['games']} games, {cov['calls']} calls "
         f"({cov['calls_measured']} measured), {cov['noop_tries']} no-op tries, "
         f"{cov['returns']} returns ({cov['returns_measured']} measured), {cov['rows']} rows "
         f"({cov['rows_just_in_view']} just in view, {cov['rows_just_dropped']} just "
         f"dropped), {cov['games_with_rows']} games with rows"),
        (f"H1: just in view {_rate_text(h1[SIDE_IN_VIEW])}, just dropped "
         f"{_rate_text(h1[SIDE_DROPPED])}"),
        (f"H2: {_num(h2_['estimate_pp'])} pp, 95% CI {_ci(h2_['ci95_pp'])}, "
         f"{h2_['n_games']} games, {h2_['n_strata']} strata"),
        (f"H3: {h3_['above_0']} games above 0, {h3_['below_0']} below 0, "
         f"{h3_['exactly_0']} exactly 0"),
        (f"H4: without {removed}: just in view {_rate_text(h4_['h1'][SIDE_IN_VIEW])}, just "
         f"dropped {_rate_text(h4_['h1'][SIDE_DROPPED])}, {_num(h4_['h2']['estimate_pp'])} pp, "
         f"95% CI {_ci(h4_['h2']['ci95_pp'])}, {h4_['h2']['n_games']} games"),
        (f"H5: {h5['numerator']} of {h5['calls']} calls ({_pct(h5['share'])}), "
         f"{h5['repeat_calls_in_view']} repeat calls with the try in view, "
         f"{h5['repeat_calls_not_measured']} repeat calls not measured, "
         f"{h5['calls_not_measured']} calls not measured"),
    ]
    for config, v in s["h6"].items():
        out.append(f"H6 {config}: just in view {_rate_text(v[SIDE_IN_VIEW])}, just dropped "
                   f"{_rate_text(v[SIDE_DROPPED])}")
    r1, r2 = s["rules"]["r1"], s["rules"]["r2"]
    out.append(f"R1: {r1['returns_not_measured']} returns on unmeasured calls "
               f"({r1['pairs_distance_2_or_more_not_measured']} pairs at distance 2 or more) "
               f"left out. R2: {r2['pairs_distance_1_left_out']} pairs at distance 1 left out")
    return out


NOT_SHOWN = (
    ("That these repeats cost levels, or that they explain any part of the gap between "
     "harnesses."),
    "That a run did not remember the try in some other way, such as in its notes.",
    "What happens in hidden state: \"nothing happened\" is read from the visible screen.",
    "A result free of selection: the test was chosen after the data had been looked at.",
    "Anything about the Provider Adapter, whose context is not measured here.",
)


def summary_markdown(s: dict) -> str:
    """summary.md: H1 to H6, coverage and what the count does not show, in plain sentences."""
    cov, h1, h2_, h3_, h4_, h5 = (s["coverage"], s["h1"], s["h2"], s["h3"], s["h4"], s["h5"])
    out = ["# Repeated moves at the edge of the Standard window", ""]

    def para(*parts: str) -> None:
        out.extend(["".join(parts), ""])

    para(f"Definitions: `{s['definitions']}` (sha256 `{s['definitions_sha256'][:16]}`). ",
         "Exploratory: the question and the test were chosen after a look at the same ",
         "recordings. Every number below comes from `arc/realplay/repeats.py`.")
    out += ["## Coverage", ""]
    para(f"The count read {cov['recordings_read']} recordings of the Standard harness, out of ",
         f"{cov['recordings_in_cache']} cached recordings. Of the others, ",
         f"{cov['recordings_provider_adapter_not_read']} are Provider Adapter runs and ",
         f"{cov['recordings_unknown_config_not_read']} have no known configuration. The ",
         f"recordings read come from {cov['games']} games and {cov['configurations']} ",
         "configurations.")
    para(f"They hold {cov['lines']} lines ({cov['lines_without_frame']} without a frame) and ",
         f"{cov['calls']} calls. D10 measures the window of {cov['calls_measured']} calls and ",
         f"not of {cov['calls_not_measured']}. Of the measured calls, ",
         f"{cov['calls_measured_non_monotone']} are flagged non-monotone by D10-e and still ",
         "count as measured.")
    para(f"There are {cov['noop_tries']} no-op tries and {cov['returns']} returns, ",
         f"{cov['returns_measured']} of them on measured calls. The count has {cov['rows']} ",
         "rows (a return on a measured call and a known action at distance 2 or more) from ",
         f"{cov['games_with_rows']} games. Of these, {cov['rows_just_in_view']} are just in ",
         f"view, {cov['rows_just_dropped']} just dropped and {cov['rows_other_margins']} at ",
         f"other margins. {cov['rows_non_monotone']} rows come from non-monotone calls.")
    out += ["## H1. Rates", ""]
    para("Just in view (margin 0 to 2), the return repeated the known action in ",
         f"{_rate_text(h1[SIDE_IN_VIEW])}. Just dropped (margin -1 to -3), it repeated it in ",
         f"{_rate_text(h1[SIDE_DROPPED])}.")
    out += ["## H2. The paired difference", ""]
    para(f"Over {h2_['n_strata']} strata with rows on both sides ({h2_['n_rows_in_strata']} ",
         f"rows) in {h2_['n_games']} games, the Mantel-Haenszel risk difference (just dropped ",
         f"minus just in view) is {_num(h2_['estimate_pp'])} percentage points. Its 95% ",
         f"bootstrap interval is {_ci(h2_['ci95_pp'])} points ({RESAMPLES:,} resamples of the ",
         f"{h2_['n_games']} games, seed {SEED}).")
    out += ["## H3. Per game", ""]
    para(f"Of the {h3_['n_games']} games with strata on both sides, {h3_['above_0']} have an ",
         f"estimate above 0, {h3_['below_0']} below 0 and {h3_['exactly_0']} exactly 0.")
    out += ["| Game | Strata | Estimate (pp) | Just in view | Just dropped |",
            "|---|---:|---:|---|---|"]
    for g, v in h3_["per_game"].items():
        out.append(f"| {g} | {v['n_strata']} | {_num(v['estimate_pp'])} | "
                   f"{_rate_text(v[SIDE_IN_VIEW])} | {_rate_text(v[SIDE_DROPPED])} |")
    out += ["", "## H4. Without the heaviest games", ""]
    removed = ", ".join(f"{g['game_id']} ({g['just_dropped_repeats']})" for g in h4_["removed"])
    para(f"Without the {len(h4_['removed'])} games with the most repeats among the ",
         f"just-dropped rows ({removed}), the return repeated the known action in ",
         f"{_rate_text(h4_['h1'][SIDE_IN_VIEW])} just in view and in ",
         f"{_rate_text(h4_['h1'][SIDE_DROPPED])} just dropped. The paired difference is ",
         f"{_num(h4_['h2']['estimate_pp'])} points (95% interval {_ci(h4_['h2']['ci95_pp'])}) ",
         f"over {h4_['h2']['n_strata']} strata in {h4_['h2']['n_games']} games.")
    out += ["## H5. Share of calls", ""]
    para(f"Of {h5['calls']} Standard calls, {h5['numerator']} ({_pct(h5['share'])}) repeat a ",
         "known action whose latest no-op try's observation had been dropped. Another ",
         f"{h5['repeat_calls_in_view']} repeat a known action whose latest try was still in ",
         f"view. {h5['repeat_calls_not_measured']} calls repeat a known action but are not ",
         "measured by D10. They are not in the numerator, and neither is any other of the ",
         f"{h5['calls_not_measured']} unmeasured calls.")
    out += ["## H6. Per configuration", "",
            "Not a comparison of models: the configurations reached different screens.", "",
            "| Configuration | Runs | Calls | Measured | Just in view | Just dropped |",
            "|---|---:|---:|---:|---|---|"]
    for config, v in s["h6"].items():
        out.append(f"| {config} | {v['runs']} | {v['calls']} | {v['calls_measured']} | "
                   f"{_rate_text(v[SIDE_IN_VIEW])} | {_rate_text(v[SIDE_DROPPED])} |")
    e = s["edge_checks"]
    sd = e["same_distance"]
    out += ["", "## Added after review: the edge or the time since the try", "",
            ("The just-dropped rows come a few steps later after their try than the just-in-view "
             "rows. These two readings were added on 2026-12-18 after a review pointed that out "
             "(REPEATS.md, last section)."), "",
            "| Margin | " + " | ".join(e["by_margin"]) + " |",
            "|---|" + "---:|" * len(e["by_margin"]),
            "| Repeats | " + " | ".join(f"{v['repeats']}/{v['rows']}" for v in e["by_margin"].values())
            + " |", ""]
    para(f"At the same number of steps since the try ({sd['distances'][0]} to "
         f"{sd['distances'][1]}), the try's step was still in view in {_rate_text(sd[SIDE_IN_VIEW])} "
         f"and dropped in {_rate_text(sd[SIDE_DROPPED])}. Matched on game and exact distance "
         f"({sd['n_strata']} strata in {sd['n_games']} games), the difference is "
         f"{_num(sd['estimate_pp'])} points, 95% interval {_ci(sd['ci95_pp'])}.")
    r1, r2 = s["rules"]["r1"], s["rules"]["r2"]
    out += ["", "## Rules applied", ""]
    out.append(f"- R1: {r1['returns_not_measured']} returns on calls D10 does not measure are "
               f"left out, with {r1['pairs_distance_2_or_more_not_measured']} pairs at "
               "distance 2 or more.")
    out.append(f"- R2: {r2['pairs_distance_1_left_out']} pairs at distance 1 on measured "
               "returns are left out.")
    out.append("- R3: this file and summary.json hold counts, rates and game-level estimates "
               "only.")
    out += ["", "## What it does not show", ""]
    out += [f"- {x}" for x in NOT_SHOWN]
    return "\n".join(out) + "\n"


# ── The run ───────────────────────────────────────────────────────────────────


def git_info(repo: Path = io.REPO) -> dict:
    """Dirty-a: the commit and whether anything outside results/realplay_repeats/ changed."""
    commit = runmeta.run_git("rev-parse", "HEAD", repo=repo)
    status = runmeta.run_git("status", "--porcelain", "--untracked-files=all", "--", ".",
                             f":(exclude)results/{EXPERIMENT}", repo=repo)
    return {"git_commit": commit, "git_dirty": bool(status),
            "git_dirty_paths": len(status.splitlines()) if status else 0}


def versions() -> dict:
    out = {"python": platform.python_version()}
    for name in PACKAGES:
        try:
            out[name] = importlib_metadata.version(name)
        except importlib_metadata.PackageNotFoundError:
            out[name] = None
    return out


def code_sha256() -> dict[str, str]:
    return {name: io.sha256_file(CODE_DIR / name) for name in CODE_FILES}


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def run(run_id: str | None = None, *, allow_dirty: bool = False, no_write: bool = False,
        out_root: Path | None = None, git: dict | None = None,
        cap: int = context.MAX_CONTEXT_CHARS, seed: int = SEED, resamples: int = RESAMPLES,
        log=print) -> dict:
    """Count, write, and return ``{"meta", "summary", "paths"}``. Raises ``Refused`` early."""
    run_id = run_id or utc_stamp()
    if not _RUN_ID.match(run_id):
        raise Refused(f"--run-id {run_id!r}: use letters, digits, '.', '_' and '-'")
    git = git_info() if git is None else git
    if git["git_dirty"] and not allow_dirty and not no_write:
        raise Refused("the tree is dirty (git status lists changes outside "
                      f"results/{EXPERIMENT}/). Commit first or pass --allow-dirty")
    if out_root is None:
        out_dir, raw_dir = OUT_ROOT / run_id, RAW_OUT_ROOT / run_id
    else:
        out_dir = out_root / "results" / EXPERIMENT / run_id
        raw_dir = out_root / "results" / "raw" / EXPERIMENT / run_id
    if not no_write and (out_dir.exists() or raw_dir.exists()):
        raise Refused(f"outputs of run {run_id} exist already. Use a new --run-id")
    started = runmeta.utc_now()
    t0 = time.perf_counter()
    with netguard.no_network() as guard:
        result = compute(cap, seed, resamples, log)
        blocked = list(guard.blocked)
    summary = result["summary"]
    inputs = result["inputs"]
    fits = {c: f.as_dict() for c, f in result["fits"].items()}
    meta = {
        "experiment": EXPERIMENT, "run_id": run_id,
        "definitions": "arc/realplay/REPEATS.md",
        "definitions_sha256": io.sha256_file(DEFINITIONS_PATH),
        "prereg_version": runmeta.prereg_version(io.REPO),
        "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
        "git_dirty_paths": git.get("git_dirty_paths"), "allow_dirty": allow_dirty,
        "versions": versions(), "code_sha256": code_sha256(),
        "max_context_chars": cap,
        "bootstrap": {"seed": seed, "resamples": resamples, "percentiles": list(PERCENTILES),
                      "draw": "rng.integers(0, G, size=(resamples, G)), pool sorted by name"},
        "inputs_root": "PERSISTGYM_RAW_DIR", "n_inputs": len(inputs),
        "inputs_digest": _sha_text(inputs), "inputs_sha256": inputs,
        "fits_sha256": _sha_text(fits), "fits": fits,
        "network_guard": {"active": True, "blocked": len(blocked)},
        "timing_s": {"wall": round(time.perf_counter() - t0, 1)},
        "outputs": ["summary.json", "summary.md", "meta.json"],
        "raw_rows": f"results/raw/{EXPERIMENT}/{run_id}/rows.csv",
        "n_rows": len(result["rows"]),
        "started_utc": started, "finished_utc": runmeta.utc_now(),
        "exit_reason": "completed" if not blocked else "completed, network attempts blocked",
    }
    paths = {}
    if not no_write:
        out_dir.mkdir(parents=True)
        raw_dir.mkdir(parents=True)
        write_rows(raw_dir / "rows.csv", result["rows"])
        _write_json(out_dir / "summary.json", summary)
        (out_dir / "summary.md").write_text(summary_markdown(_clean(summary)),
                                            encoding="utf-8", newline="\n")
        _write_json(out_dir / "meta.json", meta)
        paths = {"out_dir": str(out_dir), "rows": str(raw_dir / "rows.csv")}
    return {"meta": _clean(meta), "summary": _clean(summary), "paths": paths}


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="arc.realplay.repeats", description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", default=None, help="default: the UTC time, as 20261218T120000Z")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="write committed outputs from a dirty tree (recorded in meta.json)")
    ap.add_argument("--no-write", action="store_true", help="count and print, write nothing")
    ap.add_argument("--out-root", type=Path, default=None,
                    help="write under DIR/results/... instead of the repository (a trial)")
    args = ap.parse_args(argv)
    try:
        out = run(args.run_id, allow_dirty=args.allow_dirty, no_write=args.no_write,
                  out_root=args.out_root)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    for line in headline(out["summary"]):
        print(line)
    if out["paths"]:
        print(f"wrote {out['paths']['out_dir']} and {out['paths']['rows']}")
    print(f"exit: {out['meta']['exit_reason']}")
    return 0 if out["meta"]["exit_reason"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())

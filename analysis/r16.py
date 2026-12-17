"""R16's reading: S1, S2 and S4 again on FT09 and CD82 (PREREG §17.16; $0).

Run: ``uv run python -m analysis.r16 [--results-root DIR] [--raw-root DIR] [--closed REASON]
[--status] [--no-write] [--out-dir DIR]`` ($0: it reads files only). It writes
``<results root>/r16/<UTC>/summary.json``, ``summary.md`` and ``meta.json``, and prints the
summary. Nothing here is ranked, and October's runs are never pooled with these.

**Inputs.** Every folder in ``<results root>/arc_repeat/``: its ``meta.json`` (of which only
`META_FIELDS` can reach an output) and its ``scorecard.json``. The design, the order and what
ends a run for an outside cause are `arc.r16`'s, which the launcher uses too. ``--raw-root``
(default ``<results root>/raw``) holds the runs' raw folders (gitignored). The verdict of a run
that ended ``AGENT_ERROR`` needs its ``harness.log``. The reply lengths and the summaries need
its ``harness/`` folder, and read "not read" without it.

**Counted run of a seed** (game, arm, seed of `arc.r16.ORDER`):

* the original run, if its own play ended it (verdict ``own``);
* else its re-run (seed + 100), if its own play ended that one;
* else none, and the seed is **missing**.

An original that an outside cause ended and that has no re-run yet is **pending**. The output is
final when every seed is counted or missing, and the script refuses before that (exit 2). A run
whose own play ended it but whose scorecard gives no score (only a guard stop can be one) has
nothing to count, so its seed is missing and a warning says so.

**--closed REASON** says that no more runs will be made, and why (time, budget or the
researcher). The pending seeds and those not run are then missing. The reason goes into the
outputs, and the output is always written (``--no-write`` is refused), so that no look at the
tests goes unrecorded. If a run could still start (`arc.r16.next_run` names one or cannot tell,
and `arc.r16.LAST_START` has not passed), the title says ``CLOSED EARLY`` and how many seeds were
not run. With every seed done there is nothing to close, and the flag is refused.

**A launch without a reply** from the model (`arc.r16.no_reply`) is not a run. It enters no
cell, no seed's state, no total and no order check. The outputs list such launches by name.

**Score.** ARC's game score from the run's scorecard, 0 to 100, as
`analysis.arc_action_matched` loads it.

**The two steps.** notes = S1 minus S2, replay = S4 minus S2. The estimate of a step is the mean
over the two games of (mean of the first arm's runs minus mean of the second arm's runs).

**The test** (`exact_p`, `holm`), on these runs only. The two arms' labels are shuffled within
each game over every arrangement. p is the share of arrangements whose estimate is at least the
observed one (one-sided, tolerance 1e-9). Holm's correction covers the two steps at 5%. A step
**repeated** iff its Holm-adjusted p is at most 0.05. If any arm has fewer than 3 counted runs
on FT09 or fewer than 2 on CD82, no test is made and the output is descriptive.

Both steps subtract the same S2 runs, so the two tests are not independent, and the summary says
so. It also gives the smallest p that these scores could have given (`read_tests`): the share of
arrangements that reach the largest estimate. Tied scores make it larger than 1 over the number
of arrangements.

**The interval** (`interval`) of a step: 90%, from each cell's own spread. V is the sum over the
step's four cells of (s² / n) / 4, with Welch-Satterthwaite degrees of freedom and Student's t
quantile at 0.95. There is none if a cell has one run or V is 0, and the output says which. It
is an approximation: the scores are bounded and the cells have few runs.

**The outcome** is one of the four sentences that PREREG §17.16 fixes (`OUTCOMES`, word for
word), with the steps' points and intervals filled in (`outcome_text`), or `NO_TEST`.

**Also reported, descriptive.** Every run's score, levels, actions and ending. S4 minus S1 with
its interval. Both steps without each game's lowest S2 run. Both steps on the original runs: a
seed's original stands in for its re-run wherever the original has a score, whatever ended it.
Each step per game. The share of levels cleared, the visible reply length and the summaries per
arm (a summary that needed more than one attempt, or whose output tokens, summed over its
attempts, reached the profile's summary budget). The model string, the game version, the pace,
the cost and the hours per run, and the order the runs started in against the registered one.
Beside it, October's runs on the two games from ``results/arc_path``, each with its ending.

**Runs that did not end by themselves.** A run stopped by hand (``interrupted`` in its
meta.json) is flagged, because the report must give the technical reason. A killed run
(``accounted_after_kill``), a stall stop (``stalled``) and the time the PC slept (``slept``) are
shown too. Such a run often has no ``wall_clock_s`` and no scorecard. Its hours are then finished
minus started and its actions the harness's saved steps (``outcome.n_steps``), and both are
marked.

**--status** prints the operational fields only (run, seed, ending, verdict, cost, hours and
what comes next): no score, level or action count. It writes nothing, and it never refuses
because runs are missing.

**For the forecast** (`analysis/r16_forecast.py`): `exact_p`, `holm`, `outcome_of`, `interval`,
`step` and `read_tests` are pure functions of the scores by game.

**What is written** is built from allowlists (`TOP_FIELDS`, `RUN_FIELDS`, `LAUNCH_FIELDS`,
`OCTOBER_FIELDS`, `OUTPUTS`): no transcript text, transcript path or key is copied.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import statistics
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
from scipy import stats

from analysis import arc_action_matched as am
from arc import r16
from common import runmeta

REPO_ROOT = runmeta.REPO_ROOT
RESULTS = REPO_ROOT / "results"
PREREG_REF = "PREREG.md §17.16 (amendment R16)"
OUT_NAME = "r16"

STEPS = {"notes": ("S1", "S2"), "replay": ("S4", "S2")}     # the two tested steps
THIRD = ("S4", "S1")                                        # reported, never tested
ALPHA = 0.05
INTERVAL_LEVEL = 0.90
TOLERANCE = 1e-9                        # two estimates this close are equal (exact_p)
MIN_RUNS = {"ft09": 3, "cd82": 2}       # counted runs every arm needs for the tests

OCTOBER_VERSIONS = {"ft09": "ft09-0d8bbf25", "cd82": "cd82-fb555c5d"}

COUNTED, MISSING, PENDING, NOT_RUN = "counted", "missing", "pending", "not run"
FINAL, CLOSED_EARLY = "FINAL", "CLOSED EARLY"
NOT_READ = "not read"
# Where a run's hours and actions come from. The second of each pair is marked in the tables.
HARNESS_CLOCK, START_TO_FINISH = "harness clock", "finished minus started"
SCORECARD, SAVED_STEPS = "scorecard", "saved steps"

BOTH, ONLY_REPLAY, ONLY_NOTES, NEITHER = "both", "only replay", "only notes", "neither"
DESCRIPTIVE = "descriptive"
# PREREG §17.16, "What each outcome lets the report say", word for word. `outcome_text` fills in
# X (the notes step's points), Y (the replay step's) and "its interval".
OUTCOMES = {
    BOTH: ("In new runs on FT09 and CD82, the two games that carried both steps in the first "
           "runs, both steps repeated: removing the note-taking instruction lowered the score by "
           "X points, with its interval, and native replay with its message format raised it by Y"
           " points, with its interval."),
    ONLY_REPLAY: ("Native replay with its message format again raised the score, by Y points, "
                  "with its interval. The cost of removing the note-taking instruction did not "
                  "clearly repeat (X points, with its interval)."),
    ONLY_NOTES: ("Removing the note-taking instruction again lowered the score, by X points, with"
                 " its interval. The gain from native replay with its message format did not "
                 "clearly repeat (Y points, with its interval)."),
    NEITHER: ("Neither step clearly repeated in new runs, so we no longer split the gap between "
              "them. The notes step was X points, with its interval, and the replay step was Y "
              "points, with its interval. This is not evidence of no effect, because the runs are"
              " few."),
}
LETTERS = {"X": "notes", "Y": "replay"}
_LETTER = re.compile(r"\b([XY]) points, with its interval")
REPEATED = {BOTH: ("notes", "replay"), ONLY_REPLAY: ("replay",), ONLY_NOTES: ("notes",),
            NEITHER: ()}
NO_TEST = ("No test was made, because at least one arm has too few counted runs. The numbers are "
           "descriptive and do not say whether either step repeated.")
SAME_S2 = "The two tests are not independent, because both steps subtract the same S2 runs."

# PREREG §17.16, "What it does not show", word for word.
NOT_SHOWN = (
    "Anything about other games, other models or other thinking levels.",
    "The S0 to S1 step. No S0 is run, so that step stays a comparison across dates.",
    ("Which part of the notes step matters. Removing the instruction removes both the request to "
     "write and the notes themselves."),
    ("Native replay by itself. S4 also changes the message format and gives its summaries 8,192 "
     "output tokens instead of 65,536."),
    ("October's S1 on FT09 once more. That run (100.00) played under the older summary budget of "
     "8,192 output tokens, and the new S1 runs play under 65,536."),
    "A result free of selection, since the two games were chosen after October's results.",
    ("That a step is absent, if it does not repeat. With three or four runs per config, a real "
     "step of moderate size can fail the test."),
    ("A fixed model. Gemini 3.8 Flash has no dated snapshot, so the model served in December may "
     "differ from October's."),
)

META_FIELDS = ("experiment", "run_id", "cell_or_config", "game_requested", "seeds", "rerun_of",
               "agent_exit_reason", "exit_reason", "started_utc", "finished_utc",
               "wall_clock_s", "cost_usd", "model_returned", "approved_block", "hold_placed",
               "latency", "n_calls", "config", "config_hash", "outcome", "stalled", "slept",
               "interrupted", "accounted_after_kill")
"""The meta.json fields the outputs are made from (`config`: only its summary budget, `outcome`:
only its `game_id_served` and `n_steps`, `accounted_after_kill`: only its `cause` and
`accounted_utc`). `arc.r16`'s verdict and `load_runs`'s refusals read a few more."""

RUN_FIELDS = ("run_id", "game", "arm", "seed", "rerun_of", "counted", "agent_exit_reason",
              "exit_reason", "ending", "verdict", "verdict_why", "score", "levels_completed",
              "level_count", "actions", "actions_from", "started_utc", "finished_utc", "hours",
              "hours_from", "median_s_per_call", "n_calls", "cost_billed_usd", "cost_list_usd",
              "model_returned", "game_version", "approved_block", "hold_placed", "interrupted",
              "accounted_after_kill", "stalled_s", "slept_s", "replies", "summaries", "flags")
LAUNCH_FIELDS = ("run_id", "game", "arm", "seed", "rerun_of", "ending")
OCTOBER_FIELDS = ("run_id", "game", "arm", "seed", "rerun_of", "r7_replaces", "counted",
                  "agent_exit_reason", "score", "levels_completed", "level_count", "actions",
                  "summary_budget")
TOP_FIELDS = ("generated_utc", "git_commit", "git_dirty", "prereg", "prereg_version", "status",
              "closed", "inputs", "registered", "outcome", "tests", "steps", "s4_minus_s1",
              "without_lowest_s2", "on_originals", "scores", "seeds", "levels", "replies",
              "summaries", "totals", "order", "warnings", "runs", "launches_without_reply",
              "october", "not_shown")
OUTPUTS = ("summary.json", "summary.md")

# The harness's own line for a summary request that failed after its last attempt. It saves no
# compaction record, so the line is the only trace.
_SUMMARY_FAILED = re.compile(
    r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3} \| ERROR \| Harness summary compaction failed before "
    r"step ", re.MULTILINE)
_SUMMARY_COUNTS = ("saved", "more_than_one_attempt", "reached_budget", "either", "failed")

ByGame = Mapping[str, Sequence[float]]


class Refusal(ValueError):
    """Inputs R16's reading cannot be computed from (exit 2)."""


# --- the test and the interval: pure functions of the scores by game ------------------------

def _games(a_by_game: ByGame, b_by_game: ByGame) -> list[str]:
    if not a_by_game or set(a_by_game) != set(b_by_game):
        raise ValueError(f"the two arms need the same games: {sorted(a_by_game)} and "
                         f"{sorted(b_by_game)}")
    return list(a_by_game)


@cache
def _first_arm_places(n: int, m: int) -> np.ndarray:
    """Every way to give n of n + m runs to the first arm, one per row. The first row is
    0..n-1, the arrangement that was observed."""
    return np.array(list(itertools.combinations(range(n + m), n)))


def _differences(a: Sequence[float], b: Sequence[float]) -> np.ndarray:
    """One game's difference of means under every arrangement, the observed one first."""
    if not len(a) or not len(b):
        raise ValueError("a cell has no run")
    pooled = np.array([*a, *b], dtype=float)
    first = pooled[_first_arm_places(len(a), len(b))].sum(axis=1)
    return first / len(a) - (pooled.sum() - first) / len(b)


def _estimates(a_by_game: ByGame, b_by_game: ByGame) -> np.ndarray:
    """The estimate under every way to shuffle the two arms' labels within each game, the
    observed one first."""
    games = _games(a_by_game, b_by_game)
    total = np.zeros(1)
    for g in games:
        total = np.add.outer(total, _differences(a_by_game[g], b_by_game[g])).ravel()
    return total / len(games)


def _share_reaching(estimates: np.ndarray, value: float) -> float:
    return int(np.count_nonzero(estimates >= value - TOLERANCE)) / estimates.size


def exact_p(a_by_game: ByGame, b_by_game: ByGame) -> float:
    """The exact one-sided p of "the first arm scores above the second": over every way to
    shuffle the two arms' labels within each game, the share whose estimate is at least the
    observed one. The arms may have different numbers of runs."""
    estimates = _estimates(a_by_game, b_by_game)
    return _share_reaching(estimates, estimates[0])


def holm(p1: float, p2: float) -> tuple[float, float]:
    """Holm's adjusted p values of the two tests, in the order given."""
    low, high = min(p1, p2), max(p1, p2)
    low_adjusted = min(1.0, 2 * low)
    high_adjusted = max(low_adjusted, high)
    return (low_adjusted, high_adjusted) if p1 <= p2 else (high_adjusted, low_adjusted)


def outcome_of(notes_adjusted: float, replay_adjusted: float) -> str:
    """Which of the four outcomes two Holm-adjusted p values give."""
    notes, replay = notes_adjusted <= ALPHA, replay_adjusted <= ALPHA
    if notes and replay:
        return BOTH
    if replay:
        return ONLY_REPLAY
    return ONLY_NOTES if notes else NEITHER


def _per_game(a_by_game: ByGame, b_by_game: ByGame) -> dict[str, float | None]:
    return {g: statistics.fmean(a_by_game[g]) - statistics.fmean(b_by_game[g])
            if len(a_by_game[g]) and len(b_by_game[g]) else None
            for g in _games(a_by_game, b_by_game)}


def _estimate(a_by_game: ByGame, b_by_game: ByGame) -> float | None:
    per_game = list(_per_game(a_by_game, b_by_game).values())
    return None if None in per_game else statistics.fmean(per_game)


def interval(a_by_game: ByGame, b_by_game: ByGame, level: float = INTERVAL_LEVEL,
             names: tuple[str, str] = ("first arm", "second arm")) -> dict:
    """The step's interval from each cell's own spread (module docstring). Without one, `low`,
    `high`, `half_width`, `df` and `variance` are None and `why` says why."""
    games = _games(a_by_game, b_by_game)
    cells = [(f"{g} {name}", arm[g]) for g in games
             for name, arm in zip(names, (a_by_game, b_by_game), strict=True)]
    none = dict.fromkeys(("low", "high", "half_width", "df", "variance"))
    few = [f"{cell} has {len(x)}" for cell, x in cells if len(x) < 2]
    if few:
        return {**none, "level": level, "why": "each cell needs two runs, and " + ", ".join(few)}
    # statistics.variance is exact before its last rounding, so equal scores give exactly 0.
    parts = [(statistics.variance(x) / len(x) / len(games) ** 2, len(x)) for _, x in cells]
    variance = sum(v for v, _ in parts)
    if variance == 0:
        return {**none, "level": level, "why": "no cell has any spread"}
    df = variance ** 2 / sum(v ** 2 / (n - 1) for v, n in parts)
    half = float(stats.t.ppf((1 + level) / 2, df)) * math.sqrt(variance)
    estimate = _estimate(a_by_game, b_by_game)
    return {"low": estimate - half, "high": estimate + half, "half_width": half, "df": df,
            "variance": variance, "level": level, "why": None}


def step(a_by_game: ByGame, b_by_game: ByGame, *,
         names: tuple[str, str] = ("first arm", "second arm")) -> dict:
    """One step, first arm minus second: its estimate, each game's difference, the runs per
    cell and the interval. It makes no test. The estimate is None if a cell has no run."""
    return {"estimate": _estimate(a_by_game, b_by_game),
            "per_game": _per_game(a_by_game, b_by_game),
            "n": {g: [len(a_by_game[g]), len(b_by_game[g])]
                  for g in _games(a_by_game, b_by_game)},
            "interval": interval(a_by_game, b_by_game, names=names)}


def too_few_runs(cells: Mapping[str, ByGame]) -> list[str]:
    """The cells with too few counted runs for the tests (`MIN_RUNS`), empty if none."""
    return [f"too few counted runs: {g} {arm} has {len(cells[arm][g])}, and the tests need {least}"
            for arm in r16.ARMS for g, least in MIN_RUNS.items() if len(cells[arm][g]) < least]


def read_tests(cells: Mapping[str, ByGame]) -> dict:
    """Both tests on the scores `cells[arm][game]`, with Holm's correction and the outcome.
    `smallest_p` is the smallest p that any assignment of the same scores to a step's two arms
    could give."""
    short = too_few_runs(cells)
    if short:
        return {"made": False, "why_not": short, "outcome": DESCRIPTIVE, "by_step": {}}
    estimates = {s: _estimates(cells[a], cells[b]) for s, (a, b) in STEPS.items()}
    p = {s: _share_reaching(x, x[0]) for s, x in estimates.items()}         # `exact_p`
    adjusted = dict(zip(("notes", "replay"), holm(p["notes"], p["replay"]), strict=True))
    by_step = {s: {"p": p[s], "p_holm": adjusted[s], "repeated": adjusted[s] <= ALPHA,
                   "arrangements": x.size, "smallest_p": _share_reaching(x, x.max())}
               for s, x in estimates.items()}
    return {"made": True, "why_not": [], "by_step": by_step,
            "outcome": outcome_of(adjusted["notes"], adjusted["replay"])}


def _points(v: float) -> str:
    return f"{round(v, 1) + 0.0:.1f}"                   # + 0.0: never "-0.0"


def _interval_words(i: Mapping[str, Any]) -> str:
    if i["low"] is None:
        return f"no interval, because {i['why']}"
    return f"its {i['level']:.0%} interval of {_points(i['low'])} to {_points(i['high'])}"


def outcome_text(name: str, steps: Mapping[str, dict]) -> str:
    """The registered sentence of an outcome with the steps' points and intervals filled in
    (`steps` as `steps_of` gives them), and after it each step's difference on each game, which
    PREREG §17.16 asks for. A step that repeated and did not show on one game is said so."""
    if name not in OUTCOMES:
        return NO_TEST

    def fill(m: re.Match) -> str:
        s = steps[LETTERS[m[1]]]
        return f"{_points(s['estimate'])} points, with {_interval_words(s['interval'])}"

    by_game = [" and ".join(f"{_points(v)} on {g.upper()}" for g, v in steps[k]["per_game"].items())
               for k in ("notes", "replay")]
    text = (f"{_LETTER.sub(fill, OUTCOMES[name])} By game, the notes step was {by_game[0]}, and the "
            f"replay step was {by_game[1]}.")
    return text + "".join(f" The {k} step did not show on {g.upper()}." for k in REPEATED[name]
                          for g, v in steps[k]["per_game"].items() if v <= 0)


# --- runs ----------------------------------------------------------------------------------

@dataclass
class Run:
    """One arc_repeat run: its allowlisted meta.json fields, its verdict and its score."""
    meta: dict
    game: str
    arm: str
    seed: int                           # the seed it was run with (a re-run's is + 100)
    verdict: r16.Verdict
    card: am.Run | None = None          # None if its scorecard gives no score
    card_problem: str | None = None
    card_version: str | None = None     # the scorecard's environment
    counted: bool = False
    replies: list[int] | None = None    # visible reply lengths, None if not read
    summaries: dict | None = None       # None if not read
    flags: list[str] = field(default_factory=list)

    @property
    def run_id(self) -> str:
        return str(self.meta["run_id"])

    @property
    def own(self) -> bool:
        return self.verdict.cause == r16.OWN

    @property
    def rerun_of(self) -> str | None:
        return self.meta["rerun_of"] or None

    @property
    def score(self) -> float | None:
        return None if self.card is None else self.card.score_scorecard


@dataclass
class Seed:
    """One registered seed of an arm on a game, with its runs and which one counts."""
    game: str
    arm: str
    seed: int
    original: Run | None = None
    rerun: Run | None = None
    state: str = NOT_RUN
    counted: Run | None = None
    why: str = "not run"

    @property
    def label(self) -> str:
        return f"{self.game} {self.arm} seed {self.seed}"


def _number(v: Any) -> float | None:
    return float(v) if isinstance(v, int | float) and not isinstance(v, bool) else None


def _utc(text: Any) -> datetime | None:
    if not text:
        return None
    t = datetime.fromisoformat(str(text))
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def run_hours(meta: Mapping[str, Any]) -> tuple[float | None, str | None]:
    """A run's hours and where they come from: the harness's own clock, or for a run that did
    not get to record it (a killed or stalled one) finished minus started."""
    seconds = _number(meta.get("wall_clock_s"))
    if seconds is not None:
        return seconds / 3600, HARNESS_CLOCK
    started, finished = _utc(meta.get("started_utc")), _utc(meta.get("finished_utc"))
    if started is None or finished is None or finished < started:
        return None, None
    return (finished - started).total_seconds() / 3600, START_TO_FINISH


def how_it_ended(meta: Mapping[str, Any]) -> str:
    """The run's recorded ending, with what else its meta.json says about how it stopped."""
    ending = str(meta.get("agent_exit_reason") or meta.get("exit_reason") or "no ending")
    slept = _number(meta.get("slept")) or 0
    notes = [note for note, there in (
        ("stopped by hand", meta.get("interrupted")),
        ("killed", meta.get("accounted_after_kill")),
        ("stalled", meta.get("stalled") is not None),
        (f"the PC slept {slept:.0f} s", slept > 0)) if there]
    return f"{ending} ({', '.join(notes)})" if notes else ending


def load_runs(root: Path, raw_root: Path) -> tuple[list[Run], list[dict]]:
    """The experiment's runs in start order, with their verdicts, and apart from them the
    launches that got no reply from the model, which are not runs. Refuses a folder that is not
    a paid run of R16's design, and whatever `arc.r16` would stop and ask about."""
    runs, launches = [], []
    try:
        for m in r16.runs_on_disk(root, root / "costs.csv"):
            run_id, (game, arm, seed) = str(m["run_id"]), r16.unit_of(m)
            if m.get("experiment") != r16.EXPERIMENT:
                raise Refusal(f"run {run_id}: experiment {m.get('experiment')!r}, not "
                              f"{r16.EXPERIMENT!r}")
            if m.get("paid") is not True:
                raise Refusal(f"run {run_id}: not a paid run (offline runs are never read)")
            if any(v is not None for v in (m.get("truncation_limits") or {}).values()):
                raise Refusal(f"run {run_id}: truncated, and R16's runs never are")
            rerun = bool(m.get("rerun_of")) and isinstance(seed, int)
            if (game, arm, seed - r16.RERUN_SEED_OFFSET if rerun else seed) not in r16.ORDER:
                raise Refusal(f"run {run_id}: {game} {arm} seed {seed} is not one of R16's runs")
            if r16.no_reply(m):
                row = {"run_id": run_id, "game": game, "arm": arm, "seed": seed,
                       "rerun_of": m.get("rerun_of") or None, "ending": how_it_ended(m)}
                launches.append({k: row[k] for k in LAUNCH_FIELDS})
                continue
            runs.append(Run({k: m.get(k) for k in META_FIELDS}, game, arm, seed,
                            r16.verdict_on_disk(m, root, raw_root)))
    except r16.Stop as e:
        raise Refusal(str(e)) from None
    return runs, launches


def seeds_of(runs: list[Run]) -> list[Seed]:
    """Every registered seed, with its counted run or why it has none (module docstring).
    Refuses two originals of a seed, two re-runs of a run, and a re-run of a re-run, of another
    game, arm or seed, or of a run that is not here."""
    units = {u: Seed(*u) for u in r16.ORDER}
    by_id = {r.run_id: r for r in runs}
    for r in runs:
        if r.rerun_of is None:
            s = units[(r.game, r.arm, r.seed)]
            if s.original is not None:
                raise Refusal(f"two original runs of {s.label}: {s.original.run_id} and "
                              f"{r.run_id}")
            s.original = r
    for r in runs:
        if r.rerun_of is None:
            continue
        target = by_id.get(r.rerun_of)
        if target is None:
            raise Refusal(f"run {r.run_id} is a re-run of {r.rerun_of}, which is not here")
        if target.rerun_of is not None:
            raise Refusal(f"run {r.run_id} re-runs {target.run_id}, itself a re-run. A re-run is "
                          f"never re-run")
        if (r.game, r.arm, r.seed) != (target.game, target.arm,
                                       target.seed + r16.RERUN_SEED_OFFSET):
            raise Refusal(f"run {r.run_id} is a re-run of {target.run_id}, which has another "
                          f"game, arm or seed")
        s = units[(target.game, target.arm, target.seed)]
        if s.rerun is not None:
            raise Refusal(f"run {target.run_id} has two re-runs: {s.rerun.run_id} and {r.run_id}")
        s.rerun = r
    for s in units.values():
        if s.original is not None and s.original.own:
            s.state, s.counted, s.why = COUNTED, s.original, ""
        elif s.rerun is not None and s.rerun.own:
            s.state, s.counted, s.why = COUNTED, s.rerun, ""
        elif s.rerun is not None:
            s.state, s.why = MISSING, "an outside cause ended its run and its re-run"
        elif s.original is not None:
            s.state, s.why = PENDING, "an outside cause ended its run, and its re-run is not here"
    return list(units.values())


def close(seeds: list[Seed], reason: str, root: Path, raw_root: Path, now: datetime) -> dict:
    """Count the pending seeds and those not run as missing, and return the record of it: the
    reason, how many they were, and whether a run could still have started."""
    waiting = [s for s in seeds if s.state == PENDING]
    not_run = [s for s in seeds if s.state == NOT_RUN]
    if not waiting and not not_run:
        raise Refusal("every seed is done, so there is nothing to close. Run it without --closed")
    for s in (*waiting, *not_run):
        s.state = MISSING
    try:
        n = r16.next_run(root, raw_root, root / "costs.csv")
        coming = None if n is None else f"{n.game} {n.arm} seed {n.seed}"
    except r16.Stop:
        coming = "cannot be told, since the runs do not follow R16's order"
    return {"reason": reason, "early": coming is not None and now <= r16.LAST_START,
            "seeds": len(seeds), "seeds_not_run": len(not_run),
            "seeds_without_rerun": len(waiting), "next_run": coming}


def read_score(run: Run, root: Path) -> None:
    """Set the run's score from its scorecard, or why it has none. Refuses a scorecard that
    gives a score but cannot be read whole."""
    folder = root / r16.EXPERIMENT / run.run_id
    run.card_problem = r16.scorecard_problem(folder)
    if run.card_problem is not None:
        return
    try:
        got = am.load_run(folder, experiment=r16.EXPERIMENT)
    except (ValueError, KeyError, TypeError) as e:
        got = f"{type(e).__name__}: {e}"
    if isinstance(got, str):
        raise Refusal(f"run {run.run_id}: its scorecard gives a score but cannot be read whole "
                      f"({got}). Stop and ask the researcher")
    if not 0 <= got.score_scorecard <= 100:                 # NaN fails this too
        raise Refusal(f"run {run.run_id}: its score {got.score_scorecard} is not in 0 to 100")
    card = json.loads((folder / "scorecard.json").read_text(encoding="utf-8"))
    run.card, run.card_version = got, card["environments"][0].get("id")


def summary_budget(config: Mapping[str, Any] | None) -> int | None:
    """The output tokens a run's profile gives each summary, None if it makes none."""
    runtime = (config or {}).get("runtime") or {}
    return (runtime.get("compaction") or {}).get("summary_max_output_tokens")


def read_raw(run: Run, raw_root: Path) -> None:
    """Set the run's visible reply lengths (characters of each step's reply) and its summary
    counts from its raw folder, or leave them None ("not read")."""
    folder = raw_root / r16.EXPERIMENT / run.run_id
    if not (folder / "harness").is_dir():
        return
    budget = summary_budget(run.meta["config"])
    try:
        steps = [json.loads(p.read_text(encoding="utf-8"))
                 for p in sorted((folder / "harness").glob("step_*.json"))]
        saved = [json.loads(p.read_text(encoding="utf-8"))
                 for p in sorted((folder / "harness").glob("compaction_*.json"))]
        log = (folder / "harness.log").read_text(encoding="utf-8", errors="replace")
        replies = [len(s["assistant_response"] or "") for s in steps]
        again = [int(c["attempts"]) > 1 for c in saved]
        full = [budget is not None and c["usage"]["completion_tokens"] >= budget for c in saved]
    except (OSError, ValueError, KeyError, TypeError) as e:
        run.flags.append(f"its raw folder cannot be read ({type(e).__name__}: {e})")
        return
    run.replies = replies
    run.summaries = {"saved": len(saved), "more_than_one_attempt": sum(again),
                     "reached_budget": sum(full),
                     "either": sum(x or y for x, y in zip(again, full, strict=True)),
                     "failed": len(_SUMMARY_FAILED.findall(log)), "budget_tokens": budget}


def game_version(run: Run) -> str | None:
    outcome = run.meta["outcome"] if isinstance(run.meta["outcome"], dict) else {}
    return outcome.get("game_id_served") or run.card_version


def after_kill(run: Run) -> dict | None:
    """What arc/account_killed.py recorded of a run whose launcher was killed."""
    record = run.meta["accounted_after_kill"]
    if not record:
        return None
    record = record if isinstance(record, dict) else {}
    return {k: record.get(k) for k in ("cause", "accounted_utc")}


def flag_run(run: Run) -> None:
    """What the report must say about one run: its departures from what R16 registered, and how
    it was stopped if it did not end by itself."""
    version, want = game_version(run), OCTOBER_VERSIONS[run.game]
    if version != want:
        run.flags.append(f"game version {version}, and October's runs had {want}")
    if run.meta["approved_block"] != r16.BLOCK:
        run.flags.append(f"block {run.meta['approved_block']!r}, not {r16.BLOCK!r}")
    started = _utc(run.meta["started_utc"])
    if started is not None and started > r16.LAST_START:
        run.flags.append(f"started after {r16.LAST_START:%Y-%m-%d %H:%M} UTC")
    if run.card is None:
        run.flags.append(f"no score: {run.card_problem}")
    elif not run.card.checks_passed:
        run.flags.append("its score or its action count does not follow from its scorecard's "
                         "level lists. The scorecard's own score is used")
    if run.meta["stalled"] is not None:
        run.flags.append(f"stopped by the launcher after {run.meta['stalled']} s without a "
                         f"write by the harness")
    if run.meta["interrupted"]:
        run.flags.append("stopped by hand: the report must give the technical reason")
    killed = after_kill(run)
    if killed is not None:
        run.flags.append(f"killed, and accounted for at {killed['accounted_utc']} with this "
                         f"cause: {killed['cause']}")


# --- the reading ----------------------------------------------------------------------------

def scores_by_cell(seeds: list[Seed],
                   pick: Callable[[Seed], Run | None]) -> dict[str, dict[str, list[float]]]:
    """cells[arm][game]: the scores of the runs `pick` chooses, in seed order."""
    cells: dict[str, dict[str, list[float]]] = {a: {g: [] for g in r16.GAMES} for a in r16.ARMS}
    for s in sorted(seeds, key=lambda s: s.seed):
        run = pick(s)
        if run is not None and run.score is not None:
            cells[s.arm][s.game].append(run.score)
    return cells


def counted_run(s: Seed) -> Run | None:
    return s.counted


def original_if_scored(s: Seed) -> Run | None:
    """The seed's original run wherever it has a score, whatever ended it, else its counted
    run."""
    return s.original if s.original is not None and s.original.score is not None else s.counted


def steps_of(cells: Mapping[str, ByGame]) -> dict[str, dict]:
    return {name: step(cells[a], cells[b], names=(a, b)) for name, (a, b) in STEPS.items()}


def _without_interval(steps: dict[str, dict]) -> dict[str, dict]:
    return {name: {k: s[k] for k in ("estimate", "per_game", "n")} for name, s in steps.items()}


def without_lowest(cells: Mapping[str, ByGame], arm: str = "S2") -> dict:
    """Both steps without `arm`'s lowest run on each game. Estimates only: leaving out an
    extreme run makes the spread, and so an interval, too small."""
    cut = {**cells, arm: {g: sorted(x)[1:] for g, x in cells[arm].items()}}
    return _without_interval(steps_of(cut))


def levels_cleared(seeds: list[Seed]) -> dict:
    """Per arm, the levels its counted runs cleared of those they could, by game and in all."""
    out = {}
    for arm in r16.ARMS:
        cards = [(s.game, s.counted.card) for s in seeds
                 if s.arm == arm and s.counted is not None and s.counted.card is not None]
        rows = {}
        for g in (*r16.GAMES, "both"):
            mine = [c for game, c in cards if g in (game, "both")]
            cleared, levels = (sum(c.levels_completed for c in mine),
                               sum(c.level_count for c in mine))
            rows[g] = {"cleared": cleared, "levels": levels,
                       "share": cleared / levels if levels else None}
        out[arm] = rows
    return out


def _counted_runs(seeds: list[Seed], arm: str) -> list[Run]:
    return [s.counted for s in seeds if s.arm == arm and s.counted is not None]


def replies_by_arm(seeds: list[Seed]) -> dict:
    """Per arm, the median visible reply length over all replies of its counted runs."""
    out: dict[str, Any] = {}
    for arm in r16.ARMS:
        runs = _counted_runs(seeds, arm)
        read = [r for r in runs if r.replies]
        by_game = {g: [x for r in read if r.game == g for x in r.replies] for g in r16.GAMES}
        out[arm] = {
            "runs_read": len(read), "runs": len(runs),
            "replies": sum(len(x) for x in by_game.values()),
            "median_chars": statistics.median(itertools.chain(*by_game.values())),
            "median_chars_per_game": {g: statistics.median(x) if x else None
                                      for g, x in by_game.items()}} if read else NOT_READ
    return out


def summaries_by_arm(seeds: list[Seed]) -> dict:
    """Per arm, the summary counts of its counted runs, summed."""
    out: dict[str, Any] = {}
    for arm in r16.ARMS:
        runs = _counted_runs(seeds, arm)
        read = [r.summaries for r in runs if r.summaries is not None]
        out[arm] = {"runs_read": len(read), "runs": len(runs),
                    **{k: sum(x[k] for x in read) for k in _SUMMARY_COUNTS},
                    "budget_tokens": sorted({x["budget_tokens"] for x in read
                                             if x["budget_tokens"] is not None})
                    } if read else NOT_READ
    return out


def order_check(runs: list[Run]) -> dict:
    """The original runs in the order they started against `arc.r16.ORDER`, and each re-run
    against "right after the run it replaces". The first departure of the originals is named,
    since the later ones may only follow from it, and every departure of a re-run."""
    played = [(r.game, r.arm, r.seed) for r in runs if r.rerun_of is None]
    notes = []
    for i, (got, want) in enumerate(zip(played, r16.ORDER, strict=False), start=1):
        if got != want:
            notes.append(f"original run {i} was {' '.join(map(str, got))}, and the order has "
                         f"{' '.join(map(str, want))} there")
            break
    ids = [r.run_id for r in runs]
    for r in runs:
        if r.rerun_of is not None and ids.index(r.run_id) != ids.index(r.rerun_of) + 1:
            notes.append(f"re-run {r.run_id} did not start right after {r.rerun_of}")
    return {"registered": [list(u) for u in r16.ORDER], "observed": [list(u) for u in played],
            "as_registered": not notes, "notes": notes}


def october(root: Path) -> dict | str:
    """October's runs on the two games, each with its ending, and the steps of those counted
    under October's own rules (D19 and R7, one run per cell). `NOT_READ` without the folder."""
    folder = root / r16.PATH_EXPERIMENT
    folders = am.run_folders(folder)
    if not folders:
        return NOT_READ
    try:
        runs, skipped = am.collect(folders)
    except (ValueError, KeyError, TypeError) as e:
        raise Refusal(f"October's runs in {folder} cannot be read: {e}") from None
    rows = [{"run_id": r.run_id, "game": r.game.split("-")[0].lower(), "arm": r.config,
             "seed": r.seed, "rerun_of": r.rerun_of, "r7_replaces": r.r7_replaces,
             "counted": r.counted, "agent_exit_reason": r.agent_exit_reason,
             "score": r.score_scorecard, "levels_completed": r.levels_completed,
             "level_count": r.level_count, "actions": r.actions,
             "summary_budget": summary_budget(json.loads(
                 (r.folder / "meta.json").read_text(encoding="utf-8")).get("config"))}
            for r in sorted(runs, key=lambda r: r.run_id)]
    rows = [{k: x[k] for k in OCTOBER_FIELDS} for x in rows if x["game"] in r16.GAMES]
    cells = {a: {g: [x["score"] for x in rows
                     if x["counted"] and (x["arm"], x["game"]) == (a, g)]
                 for g in r16.GAMES} for a in r16.ARMS}
    return {"runs": rows, "steps": _without_interval(steps_of(cells)),
            "skipped": [{"folder": f, "reason": why} for f, why in skipped]}


def run_row(r: Run) -> dict:
    cost, card = r.meta["cost_usd"] or {}, r.card
    hours, hours_from = run_hours(r.meta)
    actions, actions_from = (card.actions, SCORECARD) if card else (None, None)
    if card is None and isinstance(r.meta["outcome"], dict):
        actions = r.meta["outcome"].get("n_steps")
        actions_from = None if actions is None else SAVED_STEPS
    models = r.meta["model_returned"]
    row = {"run_id": r.run_id, "game": r.game, "arm": r.arm, "seed": r.seed,
           "rerun_of": r.rerun_of, "counted": r.counted,
           "agent_exit_reason": r.meta["agent_exit_reason"], "exit_reason": r.meta["exit_reason"],
           "ending": how_it_ended(r.meta), "verdict": r.verdict.cause,
           "verdict_why": r.verdict.why, "score": r.score,
           "levels_completed": card.levels_completed if card else None,
           "level_count": card.level_count if card else None,
           "actions": actions, "actions_from": actions_from,
           "started_utc": r.meta["started_utc"], "finished_utc": r.meta["finished_utc"],
           "hours": hours, "hours_from": hours_from,
           "median_s_per_call": _number((r.meta["latency"] or {}).get("median_s")),
           "n_calls": r.meta["n_calls"], "cost_billed_usd": _number(cost.get("billed_est")),
           "cost_list_usd": _number(cost.get("list")),
           "model_returned": [str(m) for m in models] if isinstance(models, list) else [],
           "game_version": game_version(r), "approved_block": r.meta["approved_block"],
           "hold_placed": r.meta["hold_placed"], "interrupted": r.meta["interrupted"],
           "accounted_after_kill": after_kill(r), "stalled_s": r.meta["stalled"],
           "slept_s": _number(r.meta["slept"]),
           "replies": {"n": len(r.replies), "median_chars": statistics.median(r.replies)}
           if r.replies else NOT_READ,
           "summaries": r.summaries if r.summaries is not None else NOT_READ,
           "flags": list(r.flags)}
    return {k: row[k] for k in RUN_FIELDS}


def _rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def design_warnings(runs: list[Run], seeds: list[Seed]) -> list[str]:
    """What the runs together show that R16 did not register."""
    out = [f"{s.label} was re-run ({s.rerun.run_id}) although its own play ended its original. "
           f"The original counts, and the re-run is only listed"
           for s in seeds if s.original is not None and s.original.own and s.rerun is not None]
    for arm in r16.ARMS:
        configs = {r.meta["config_hash"] for r in runs if r.arm == arm}
        if len(configs) > 1:
            out.append(f"the {arm} runs have {len(configs)} different config hashes")
    models = {str(m) for r in runs for m in (r.meta["model_returned"] or [])}
    if len(models) > 1:
        out.append(f"the runs returned more than one model string: {', '.join(sorted(models))}")
    return out


def compute(root: Path, raw_root: Path, now: datetime, git: dict, *,
            closed: str | None = None) -> dict:
    """R16's reading of the runs under `root`/arc_repeat (module docstring). Refuses while a
    seed is pending or not run, unless `closed` gives the reason why no more runs are made."""
    runs, launches = load_runs(root, raw_root)
    if not runs:
        raise Refusal(f"no run in {root / r16.EXPERIMENT}")
    seeds = seeds_of(runs)
    record = None if closed is None else close(seeds, closed, root, raw_root, now)
    waiting = [f"{s.label}: {s.why}" for s in seeds if s.state in (PENDING, NOT_RUN)]
    if waiting:
        raise Refusal(f"{len(waiting)} of {len(seeds)} seeds are not done:\n"
                      + "\n".join(f"  - {x}" for x in waiting)
                      + "\nWait for the runs (--status shows what comes next). If no more runs "
                        "will be made, --closed REASON reads the runs there are and always "
                        "writes the result, with the reason.")
    for r in runs:
        read_score(r, root)
        read_raw(r, raw_root)
        flag_run(r)
    warnings = design_warnings(runs, seeds)
    for s in seeds:
        if s.counted is not None and s.counted.score is None:
            s.state, s.why = MISSING, (f"its own play ended {s.counted.run_id}, but that run has "
                                       f"no score: {s.counted.card_problem}")
            s.counted = None
            warnings.append(f"{s.label} is missing: {s.why}")
        elif s.counted is not None:
            s.counted.counted = True
    rows = [run_row(r) for r in runs]
    paid = [SimpleNamespace(**{k: x[k] for k in ("run_id", "cost_billed_usd", "cost_list_usd")})
            for x in rows]
    am.check_costs(paid, root / "costs.csv")
    warnings += [f"run {x.run_id}: its costs.csv row does not match its meta.json ({x.costs_row})"
                 for x in paid if x.costs_row != "match"]
    order = order_check(runs)
    warnings += order["notes"]

    cells = scores_by_cell(seeds, counted_run)
    tests, steps = read_tests(cells), steps_of(cells)
    out = {
        "generated_utc": now.isoformat(timespec="seconds"), **runmeta.check_git_state(dict(git)),
        "prereg": PREREG_REF, "prereg_version": runmeta.prereg_version(),
        "status": CLOSED_EARLY if record is not None and record["early"] else FINAL,
        "closed": record,
        "inputs": {"results_root": _rel(root), "folder": f"{r16.EXPERIMENT}/",
                   "runs": [r.run_id for r in runs]},
        "registered": {"experiment": r16.EXPERIMENT, "block": r16.BLOCK,
                       "games": list(r16.GAMES), "arms": list(r16.ARMS),
                       "seeds": {g: list(x) for g, x in r16.SEEDS.items()},
                       "steps": {k: list(v) for k, v in STEPS.items()}, "alpha": ALPHA,
                       "interval_level": INTERVAL_LEVEL, "min_runs": MIN_RUNS},
        "outcome": {"name": tests["outcome"], "text": outcome_text(tests["outcome"], steps)},
        "tests": tests, "steps": steps,
        "s4_minus_s1": step(cells[THIRD[0]], cells[THIRD[1]], names=THIRD),
        "without_lowest_s2": without_lowest(cells),
        "on_originals": {
            "changed": [s.label for s in seeds if original_if_scored(s) is not s.counted],
            "steps": steps_of(scores_by_cell(seeds, original_if_scored))},
        "scores": cells,
        "seeds": [{"game": s.game, "arm": s.arm, "seed": s.seed, "state": s.state,
                   "run_id": s.counted.run_id if s.counted else None, "why": s.why or None}
                  for s in seeds],
        "levels": levels_cleared(seeds), "replies": replies_by_arm(seeds),
        "summaries": summaries_by_arm(seeds),
        "totals": {"runs": len(rows),
                   "cost_billed_usd": sum(x["cost_billed_usd"] or 0.0 for x in rows),
                   "cost_list_usd": sum(x["cost_list_usd"] or 0.0 for x in rows),
                   "hours": sum(x["hours"] or 0.0 for x in rows),
                   "runs_with_hours_from": {
                       k: sum(x["hours_from"] == k for x in rows)
                       for k in (HARNESS_CLOCK, START_TO_FINISH)},
                   "first_start": rows[0]["started_utc"], "last_start": rows[-1]["started_utc"]},
        "order": order, "warnings": warnings, "runs": rows,
        "launches_without_reply": launches, "october": october(root),
        "not_shown": list(NOT_SHOWN),
    }
    return {k: out[k] for k in TOP_FIELDS}


# --- summary --------------------------------------------------------------------------------

STEP_LABELS = {"notes": "notes (S1 minus S2)", "replay": "replay (S4 minus S2)"}


def _v(v: Any, digits: int = 2) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    if isinstance(v, list):
        return ", ".join(_v(x, digits) for x in v) or "none"
    return str(v)


def _signed(v: float | None) -> str:
    return "-" if v is None else f"{v:+.1f}"


def _interval(i: dict) -> str:
    return f"none ({i['why']})" if i["low"] is None else f"{i['low']:+.1f} to {i['high']:+.1f}"


def _per_game_cells(s: dict) -> str:
    return " | ".join(_signed(s["per_game"][g]) for g in r16.GAMES)


def _levels(x: dict) -> str:
    return "-" if x["level_count"] is None else f"{x['levels_completed']} of {x['level_count']}"


def _hours(hours: float | None, source: str | None) -> str:
    return _v(hours) + (f" ({START_TO_FINISH})" if source == START_TO_FINISH else "")


def _actions(x: dict) -> str:
    return _v(x["actions"]) + (f" ({SAVED_STEPS})" if x["actions_from"] == SAVED_STEPS else "")


def _steps_table(s: dict, games: list[str]) -> list[str]:
    by_step = s["tests"]["by_step"]
    lines = ["## The two steps", "",
             (f"| Step | {games[0]} | {games[1]} | Estimate | 90% interval | p | Holm p | "
              "Repeated |"), "|---|---:|---:|---:|---|---:|---:|---|"]
    for name, x in s["steps"].items():
        t = by_step.get(name)
        test = (f"{t['p']:.4f} | {t['p_holm']:.4f} | {'yes' if t['repeated'] else 'no'}" if t
                else "no test | no test | no test")
        lines.append(f"| {STEP_LABELS[name]} | {_per_game_cells(x)} | {_signed(x['estimate'])} | "
                     f"{_interval(x['interval'])} | {test} |")
    lines += ["", ("In points of ARC's game score (0 to 100). The estimate is the mean of the two "
                   "games' differences. p is one-sided and exact, from shuffling the two arms' "
                   "labels within each game. The interval is approximate, since the cells have "
                   "few runs and the scores are bounded.")]
    if by_step:
        lines += ["", ("The smallest p that any assignment of these scores to the two arms could "
                       "give, before Holm's correction: ")
                  + ", ".join(f"{name} {t['smallest_p']:.4f}" for name, t in by_step.items())
                  + f". {SAME_S2}"]
    return [*lines, ""]


def _title_status(s: dict) -> str:
    c = s["closed"]
    if s["status"] != CLOSED_EARLY:
        return s["status"]
    return (f"{CLOSED_EARLY}, {c['seeds_not_run']} of {c['seeds']} seeds not run"
            + (f" and {c['seeds_without_rerun']} without a re-run"
               if c["seeds_without_rerun"] else ""))


def _closed_lines(c: dict) -> list[str]:
    early = (" This reading was made while a run could still start. The next run: "
             f"{c['next_run']}." if c["early"] else "")
    return [f"**Closed.** The reason given: {c['reason']}", "",
            (f"No more runs will be made. Of {c['seeds']} seeds, {c['seeds_not_run']} were not "
             f"run and {c['seeds_without_rerun']} had no re-run after an outside cause ended "
             f"their run. They are missing here.{early}"), ""]


def _other_readings(s: dict, games: list[str]) -> list[str]:
    third, changed = s["s4_minus_s1"], s["on_originals"]["changed"]
    lines = ["## Other readings (descriptive, no test)", "",
             f"| Reading | {games[0]} | {games[1]} | Estimate | 90% interval |",
             "|---|---:|---:|---:|---|",
             (f"| S4 minus S1 | {_per_game_cells(third)} | {_signed(third['estimate'])} | "
              f"{_interval(third['interval'])} |")]
    lines += [f"| {STEP_LABELS[name]}, without each game's lowest S2 run | {_per_game_cells(x)} | "
              f"{_signed(x['estimate'])} | not computed |"
              for name, x in s["without_lowest_s2"].items()]
    lines += [f"| {STEP_LABELS[name]}, on the original runs | {_per_game_cells(x)} | "
              f"{_signed(x['estimate'])} | {_interval(x['interval'])} |"
              for name, x in s["on_originals"]["steps"].items()]
    return [*lines, "", "\"On the original runs\" uses a seed's original run wherever it has a "
            "score, whatever ended it. "
            + (f"That changes {', '.join(changed)}." if changed else
               "Here that is the same as the main reading."), ""]


def _per_arm(s: dict, games: list[str]) -> list[str]:
    lines = ["## Per arm (counted runs)", "",
             (f"| Arm | Levels cleared, {games[0]} | {games[1]} | Both | Median visible reply "
              f"({games[0]}, {games[1]}) | Summary budget | Summaries | More than one attempt | "
              "Output at the budget | Either | Failed |"),
             "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for arm in r16.ARMS:
        levels = [f"{x['cleared']} of {x['levels']}"
                  + (f" ({x['share']:.0%})" if x["share"] is not None else "")
                  for x in s["levels"][arm].values()]
        rep, summ = s["replies"][arm], s["summaries"][arm]
        reply = rep if rep == NOT_READ else (
            f"{_v(rep['median_chars'], 0)} ("
            + ", ".join(_v(x, 0) for x in rep["median_chars_per_game"].values())
            + f"), {rep['runs_read']} of {rep['runs']} runs read")
        counts = [NOT_READ] * (1 + len(_SUMMARY_COUNTS)) if summ == NOT_READ else [
            _v(summ["budget_tokens"]), *(str(summ[k]) for k in _SUMMARY_COUNTS)]
        lines.append(f"| {arm} | {' | '.join(levels)} | {reply} | {' | '.join(counts)} |")
    return [*lines, "", ("Reply lengths are in characters, over all replies of the arm's runs. A "
                         "summary's output tokens are summed over its attempts. A failed summary "
                         "saved no record and is not among the summaries."), ""]


def _october_lines(o: dict | str, games: list[str]) -> list[str]:
    lines = ["## October's runs on the two games (beside these, never pooled)", ""]
    if o == NOT_READ:
        return [*lines, "Not read: there is no results/arc_path here.", ""]
    lines += ["| Run | Seed | Counted | Ending | Score | Levels | Actions | Summary budget |",
              "|---|---:|---|---|---:|---:|---:|---:|"]
    lines += [f"| {x['run_id']} | {_v(x['seed'])} | {'yes' if x['counted'] else 'no'} | "
              f"{x['agent_exit_reason']} | {_v(x['score'])} | {_levels(x)} | {x['actions']} | "
              f"{_v(x['summary_budget'])} |" for x in o["runs"]]
    lines += ["", "Counted under October's own rules (D19 and R7), one run per cell:"]
    lines += [f"- {STEP_LABELS[name]}: {games[0]} {_signed(x['per_game'][r16.GAMES[0]])}, "
              f"{games[1]} {_signed(x['per_game'][r16.GAMES[1]])}, mean {_signed(x['estimate'])}."
              for name, x in o["steps"].items()]
    return [*lines, ""]


def summary_lines(s: dict) -> list[str]:
    games = [g.upper() for g in r16.GAMES]
    lines = [f"# R16: S1, S2 and S4 again on FT09 and CD82 ({_title_status(s)})", "",
             f"Generated {s['generated_utc']} at {s['git_commit'][:12]}"
             + (" (dirty)" if s["git_dirty"] else "") + f". {s['prereg']}, PREREG version "
             f"{s['prereg_version']}. A follow-up on two games chosen after October's results, "
             "with its test and wording fixed before the runs.", ""]
    if s["closed"]:
        lines += _closed_lines(s["closed"])
    lines += [f"**Outcome: {s['outcome']['name']}.** {s['outcome']['text']}", ""]
    if s["tests"]["why_not"]:
        lines += [f"- {x}." for x in s["tests"]["why_not"]] + [""]
    lines += _steps_table(s, games)
    lines += ["## Scores of the counted runs", "", f"| Arm | {games[0]} | {games[1]} |",
              "|---|---|---|"]
    lines += [f"| {arm} | " + " | ".join(_v(s["scores"][arm][g]) for g in r16.GAMES) + " |"
              for arm in r16.ARMS]
    lines.append("")
    missing = [x for x in s["seeds"] if x["state"] != COUNTED]
    if missing:
        lines += [f"- Missing: {x['game']} {x['arm']} seed {x['seed']} ({x['why']})."
                  for x in missing] + [""]
    lines += ["## Every run", "",
              "| Run | Seed | Counted | Ending | Cause | Score | Levels | Actions |",
              "|---|---:|---|---|---|---:|---:|---:|"]
    lines += [f"| {x['run_id']} | {x['seed']} | {'yes' if x['counted'] else 'no'} | "
              f"{x['ending']} | {x['verdict']}: {x['verdict_why']} | {_v(x['score'])} | "
              f"{_levels(x)} | {_actions(x)} |" for x in s["runs"]] + [""]
    if any(x["actions_from"] == SAVED_STEPS for x in s["runs"]):
        lines += [(f"\"{SAVED_STEPS.capitalize()}\" are the steps the harness saved, for a run "
                   "without a scorecard that gives its actions."), ""]
    if s["launches_without_reply"]:
        lines += [("Launches that got no reply from the model. They are not runs, and nothing "
                   "here counts them:"), ""]
        lines += [f"- {x['run_id']}: {x['ending']}." for x in s["launches_without_reply"]] + [""]
    lines += _other_readings(s, games) + _per_arm(s, games)
    lines += ["## Pace, cost and versions", "",
              ("| Run | Started | Hours | Median s per call | Billed $ | List $ | Model | Game "
               "version |"), "|---|---|---:|---:|---:|---:|---|---|"]
    lines += [f"| {x['run_id']} | {_v(x['started_utc'])} | "
              f"{_hours(x['hours'], x['hours_from'])} | "
              f"{_v(x['median_s_per_call'], 1)} | {_v(x['cost_billed_usd'])} | "
              f"{_v(x['cost_list_usd'])} | {_v(x['model_returned'])} | {_v(x['game_version'])} |"
              for x in s["runs"]]
    t = s["totals"]
    clock, span = (t["runs_with_hours_from"][k] for k in (HARNESS_CLOCK, START_TO_FINISH))
    lines += ["", (f"In all {t['runs']} runs, ${t['cost_billed_usd']:.2f} billed (estimate), "
                   f"${t['cost_list_usd']:.2f} list and {t['hours']:.1f} run hours. The first "
                   f"started {t['first_start']} and the last {t['last_start']}.")]
    if clock < t["runs"]:
        lines[-1] += (f" Hours from the harness's own clock: {clock} runs. Finished minus "
                      f"started, for lack of it: {span}. No hours: {t['runs'] - clock - span}.")
    lines += ["",
              "**Order:** " + ("as registered." if s["order"]["as_registered"] else
                               "not as registered (see the warnings)."), ""]
    flagged = [(x["run_id"], f) for x in s["runs"] for f in x["flags"]]
    if s["warnings"] or flagged:
        lines += ["## Warnings and flags", ""] + [f"- {w}." for w in s["warnings"]]
        lines += [f"- {rid}: {f}." for rid, f in flagged] + [""]
    lines += _october_lines(s["october"], games) + ["## What this does not show", ""]
    return lines + [f"- {x}" for x in s["not_shown"]]


# --- status ---------------------------------------------------------------------------------

def status_lines(root: Path, raw_root: Path, now: datetime) -> list[str]:
    """The operational state: no score, level or action count. It reads what there is, and
    says what it cannot tell."""
    folder = root / r16.EXPERIMENT
    found = r16.metas_in(folder)
    metas = [m for m in found if not r16.no_reply(m)]
    launches = [m for m in found if r16.no_reply(m)]
    lines = [f"# R16 status at {now.isoformat(timespec='seconds')} (no outcomes)", "",
             "| Run | Game | Arm | Seed | Re-run of | Ending | Cause | Billed $ | Hours |",
             "|---|---|---|---:|---|---|---|---:|---:|"]
    cost, hours = 0.0, 0.0
    for m in metas:
        game, arm, seed = r16.unit_of(m)
        try:
            v = r16.verdict_on_disk(m, root, raw_root)
            cause = f"{v.cause}: {v.why}"
        except r16.Stop as e:
            cause = f"cannot be told: {e}"
        billed = _number((m.get("cost_usd") or {}).get("billed_est"))
        took, source = run_hours(m)
        cost, hours = cost + (billed or 0.0), hours + (took or 0.0)
        lines.append(f"| {m['run_id']} | {game} | {arm} | {_v(seed)} | {_v(m.get('rerun_of'))} | "
                     f"{how_it_ended(m)} | {cause} | {_v(billed)} | {_hours(took, source)} |")
    if not metas:
        lines.append("| (no run yet) | | | | | | | | |")
    originals = sum(1 for m in metas if not m.get("rerun_of"))
    lines += ["", (f"{originals} of {len(r16.ORDER)} runs done and {len(metas) - originals} "
                   f"re-runs, ${cost:.2f} billed (estimate), {hours:.1f} run hours."), ""]
    if launches:
        lines += ["Launches that got no reply from the model, which are not runs: "
                  + ", ".join(f"{m['run_id']} ({how_it_ended(m)})" for m in launches) + ".", ""]
    known = {str(m["run_id"]) for m in found}
    unfinished = sorted(p.name for p in folder.glob("*") if p.is_dir() and p.name not in known)
    if unfinished:
        return [*lines, (f"No meta.json yet: {', '.join(unfinished)}. That run is still going, or "
                         "it was killed (arc/account_killed.py accounts for it). What comes next "
                         "is known after that.")]
    try:
        n = r16.next_run(root, raw_root, root / "costs.csv")
    except r16.Stop as e:
        return [*lines, f"What comes next cannot be told: {e}."]
    if n is None:
        return [*lines, "Every run of the order is done."]
    lines.append(f"Next: {n.game} {n.arm} seed {n.seed} ({n.why}).")
    if now > r16.LAST_START:
        lines.append(f"No run starts after {r16.LAST_START:%Y-%m-%d %H:%M} UTC, so it will not be "
                     "made. Read the runs there are with --closed REASON.")
    return lines


# --- main -----------------------------------------------------------------------------------

def write(out_dir: Path, run_id: str, s: dict, text: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
    (out_dir / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    config = {"prereg": PREREG_REF, **s["registered"], "order": s["order"]["registered"],
              "closed": s["closed"], "inputs": s["inputs"]}
    git = {"git_commit": s["git_commit"], "git_dirty": s["git_dirty"]}
    return runmeta.write_meta(
        out_dir, git=git, experiment=OUT_NAME, run_id=run_id, cell_or_config="r16",
        config=config, model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None,
        template_id=list(r16.GAMES), repeat_index=None, seeds=None,
        started_utc=s["generated_utc"], finished_utc=runmeta.utc_now(), exit_reason="completed",
        tokens=None, cost_usd=0.0, raw_transcript_path=None, outputs=list(OUTPUTS),
        paid_calls=0, runs=[x["run_id"] for x in s["runs"] if x["counted"]])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results-root", type=Path, default=RESULTS,
                    help="the results folder to read (default: this checkout's results/)")
    ap.add_argument("--raw-root", type=Path, default=None,
                    help="the folder of the raw runs (default: <results root>/raw)")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="default: <results root>/r16/<UTC>/")
    ap.add_argument("--no-write", action="store_true",
                    help="print only (not with --closed, whose result is always written)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--closed", metavar="REASON",
                      help="no more runs will be made, for this reason, which goes into the "
                           "outputs: the seeds not done are missing")
    mode.add_argument("--status", action="store_true",
                      help="print the operational state only, with no outcome, and write nothing")
    a = ap.parse_args(argv)
    if a.closed is not None:
        a.closed = " ".join(a.closed.split())
        if not a.closed:
            ap.error("--closed needs a reason")
        if a.no_write:
            ap.error("--closed always writes its result, so --no-write cannot go with it")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    now = datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    root = a.results_root.resolve()
    raw_root = (a.raw_root or root / "raw").resolve()
    if a.status:
        print("\n".join(status_lines(root, raw_root, now)))
        return 0
    try:
        s = compute(root, raw_root, now, runmeta.git_state(), closed=a.closed)
    except Refusal as e:
        print(f"R16 refused: {e}", file=sys.stderr)
        return 2
    text = "\n".join(summary_lines(s)) + "\n"
    if not a.no_write:                  # before it is shown, so that nobody sees an unwritten one
        out = a.out_dir or root / OUT_NAME / run_id
        write(out, run_id, s, text)
        print(f"written: {out}", file=sys.stderr)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

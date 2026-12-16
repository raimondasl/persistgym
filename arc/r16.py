"""Amendment R16 (PREREG §17.16): the repeat of S1, S2 and S4 on FT09 and CD82, in one place.

This module holds what the launcher (arc/run_path.py), the queue (arc/r16_queue.py) and the
analysis (analysis/r16.py) must agree on: the runs and their order, what ends a run for an
outside cause, and which run comes next. It reads files only and makes no call.

**The runs** (`ORDER`): 21 counted runs, experiment ``arc_repeat``, block ``11-r16``, one at a
time. FT09 and CD82 take turns, one pass each, until FT09 has four seeds per arm and CD82 three.
In a game's first three passes each arm takes each position once. FT09's fourth pass uses an
order that its first three did not. Seeds are labels, as everywhere on the path (PREREG §7.4).
They start at 11, so no run ID can be confused with October's seeds 1, 2, 101 and 201.

**Own ending or outside cause** (`verdict`). A run that the model or the configuration ended
counts as it ended, whatever its score. A run that something outside ended is re-run once.

| `agent_exit_reason` | Verdict |
|---|---|
| ``COST_CAP`` (either exit field), or any ending of a run whose spend passed D22's guard (``hold_placed``) | own |
| ``GAME_WIN``, ``ACTION_BUDGET`` | own. Outside if the scorecard cannot be read |
| ``TIME_BUDGET`` | own. Outside if the PC slept for `SLEPT_S` or more during the run, since the harness's 12 h clock runs on while it sleeps, or if the scorecard cannot be read |
| ``AGENT_ERROR`` | own if the harness log shows that, since the last saved step or summary, the model sent at least one reply that could not be used, or that a request was too long for the provider. Outside for any other cause (no reply from the model, or a failure of the harness itself), or if the scorecard cannot be read |
| ``API_ERROR``, ``SCORECARD_CLOSED``, ``UNKNOWN`` or missing | outside |

Both of October's S1 runs on CD82 ended ``AGENT_ERROR`` after four unusable replies in a row.
Under this rule they are own endings. A launcher that is killed, a PC restart and a request that
gets no reply (the launcher stops a run whose harness has written nothing for `STALL_S`) all end
``UNKNOWN``.

D20's latency rule (PREREG §7.5) does not apply here. Its limit is twice a config's own median
call time, which is mostly how long the config thinks per call: in October about 33 s for S1,
81 s for S2 and 15 s for S4. The same clock ending would be re-run for S1 and S4 and kept for S2.

**A launch without a reply** (`no_reply`) is not a run. If the model sent nothing at all, nothing
was played or paid, so the same run comes next again, and an outage does not use up a seed.

**The next run** (`next_run`). The next run in `ORDER`, or the re-run of the latest run if an
outside cause ended it. A re-run is never re-run. If an outside cause ends it too, that seed is
missing, and the tests use the runs there are.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from common import costs

EXPERIMENT = "arc_repeat"
PATH_EXPERIMENT = "arc_path"            # October's runs: shown beside these, never pooled
BLOCK = "11-r16"
GAMES = ("ft09", "cd82")
ARMS = ("S1", "S2", "S4")
SEEDS = {"ft09": (11, 12, 13, 14), "cd82": (11, 12, 13)}
PASSES = (
    ("ft09", 11, ("S2", "S4", "S1")),
    ("cd82", 11, ("S1", "S4", "S2")),
    ("ft09", 12, ("S4", "S1", "S2")),
    ("cd82", 12, ("S4", "S2", "S1")),
    ("ft09", 13, ("S1", "S2", "S4")),
    ("cd82", 13, ("S2", "S1", "S4")),
    ("ft09", 14, ("S4", "S2", "S1")),
)
ORDER = tuple((game, arm, seed) for game, seed, arms in PASSES for arm in arms)
RERUN_SEED_OFFSET = 100                 # PREREG §7.4: a re-run of seed s has seed s + 100

# Every Gemini ARC run finishes before 2026-12-31 (CLAUDE.md), and Gemini 3.8 Flash's prices
# double on 2027-01-01. A run lasts at most the harness's 12 h clock and one step.
LAST_START = datetime(2026, 12, 30, 10, 0, tzinfo=UTC)

# A run whose harness has written nothing for this long is stopped (R14's run 4 waited 11 hours
# on a request that never got a reply). The longest wait a working run can show is shorter: at
# most 30 minutes of throttling backoff (patch 0009) and 10 minutes for one request.
STALL_S = 3600.0

# A clock ending counts as caused from outside once the PC has slept this long during the run
# (`slept` in its meta.json, seconds, which the launcher measures).
SLEPT_S = 1800.0

COST_CAP, TIME_BUDGET, AGENT_ERROR = "COST_CAP", "TIME_BUDGET", "AGENT_ERROR"
PLAYED_OUT = ("GAME_WIN", "ACTION_BUDGET")
OWN, OUTSIDE = "own", "outside"

_STAMP = r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3} \| "
_PROGRESS = re.compile(_STAMP + r"INFO \| (?:Saved step \d+ to |Saved harness summary compaction )")
_EXIT = re.compile(_STAMP + r"INFO \| AGENT EXIT REASON ")
# The harness's own words for a reply that arrived and could not be used (agent.py,
# `_request_with_retries`). An "API error: ..." line is a request that got no usable response
# from the provider, which is not a reply of the model.
_BAD_REPLY = re.compile(_STAMP + r"(?:WARNING \| (?:Could not parse action from response"
                        r"|Unusable API response|Provider returned response status)"
                        r"|ERROR \| Action request context overflow could not be recovered)")
_SUMMARY_FAILED = re.compile(_STAMP + r"ERROR \| Harness summary compaction failed before step ")
# The provider refused a summary request as too long, or the summary left no room for the next
# request (compaction.py, CompactionContextOverflowError).
_SUMMARY_TOO_LONG = re.compile(_STAMP + r"ERROR \| Harness summary compaction failed before step .*"
                               r"(?:reached the protected context boundary|is estimated to exceed "
                               r"provider context capacity)")
_HTTP_OK = re.compile(_STAMP + r'INFO \| HTTP Request: .*"HTTP/1\.1 2\d\d')


class Stop(RuntimeError):
    """The runs on disk do not say what comes next: stop and ask the researcher."""


@dataclass(frozen=True)
class Verdict:
    cause: str                          # OWN or OUTSIDE
    why: str


@dataclass(frozen=True)
class Next:
    """The run that comes next: (game, arm, seed), and the run it re-runs if it is a re-run."""
    game: str
    arm: str
    seed: int
    rerun_of: str | None = None
    why: str = ""


def _read(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def scorecard_problem(run_dir: Path) -> str | None:
    """Why the run's scorecard.json gives no score, or None. The reading the analysis uses:
    one environment, one play, and a number for the play's score."""
    card = _read(run_dir / "scorecard.json")
    if card is None:
        return "no readable scorecard.json"
    envs = card.get("environments") if isinstance(card, dict) else None
    if not isinstance(envs, list) or len(envs) != 1 or not isinstance(envs[0], dict):
        return "the scorecard does not have one environment"
    plays = envs[0].get("runs")
    if not isinstance(plays, list) or len(plays) != 1 or not isinstance(plays[0], dict):
        return "the scorecard does not have one play"
    score = plays[0].get("score")
    if isinstance(score, bool) or not isinstance(score, int | float):
        return f"the play's score is {score!r}"
    return None


def last_request(log: str) -> list[str]:
    """The harness log's lines after the last saved step or summary, up to the agent's exit:
    the request that a run ending AGENT_ERROR failed on."""
    lines = log.splitlines()
    end = next((i for i, x in enumerate(lines) if _EXIT.match(x)), len(lines))
    start = max((i for i, x in enumerate(lines[:end]) if _PROGRESS.match(x)), default=-1)
    return lines[start + 1:end]


def own_failure(log: str) -> bool:
    """Whether the request that ended the run failed because of the run itself: the model sent
    at least one reply to it and none could be used, or it was too long for the provider. A failed
    action request logs one line per unusable reply. A failed summary request logs one line for
    all its attempts, so there the replies are its HTTP 2xx lines."""
    tail = last_request(log)
    if any(_BAD_REPLY.match(x) or _SUMMARY_TOO_LONG.match(x) for x in tail):
        return True
    return (any(_SUMMARY_FAILED.match(x) for x in tail)
            and any(_HTTP_OK.match(x) for x in tail))


def no_reply(meta: Mapping[str, Any]) -> bool:
    """Whether the launch got no reply from the model at all (module docstring). `n_calls`
    counts the model's HTTP 2xx responses."""
    return meta.get("n_calls") == 0


def verdict(meta: Mapping[str, Any], run_dir: Path, raw_dir: Path) -> Verdict:
    """Whether the run's own play or an outside cause ended it (module docstring). `run_dir`
    holds its scorecard.json and `raw_dir` its harness.log. Raises Stop if an AGENT_ERROR run
    has no readable log, since nothing else tells the two apart."""
    agent = str(meta.get("agent_exit_reason") or "UNKNOWN")
    if COST_CAP in (meta.get("exit_reason"), agent) or meta.get("hold_placed"):
        return Verdict(OWN, "it reached D22's run guard")
    if agent not in (*PLAYED_OUT, TIME_BUDGET, AGENT_ERROR):
        return Verdict(OUTSIDE, f"it ended {agent}")
    problem = scorecard_problem(run_dir)
    if problem is not None:
        return Verdict(OUTSIDE, f"it ended {agent}, but its score cannot be read ({problem})")
    if agent in PLAYED_OUT:
        return Verdict(OWN, f"it ended {agent}")
    if agent == TIME_BUDGET:
        slept = meta.get("slept") or 0
        if slept >= SLEPT_S:
            return Verdict(OUTSIDE, f"it ended on the 12 h clock, and the PC had slept for "
                                    f"{slept / 60:.0f} minutes of them")
        return Verdict(OWN, "it ended on the 12 h clock")
    log = raw_dir / "harness.log"
    try:
        text = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        raise Stop(f"run {meta.get('run_id')} ended AGENT_ERROR and {log} cannot be read, so its "
                   f"cause cannot be told: stop and ask the researcher") from None
    if own_failure(text):
        return Verdict(OWN, "its last request got no usable reply from the model, or was too long")
    return Verdict(OUTSIDE, "its last request got no reply from the model, or the harness failed")


def metas_in(folder: Path) -> list[dict]:
    """Every readable meta.json of a run in `folder`, in run-ID order (start-time order)."""
    found = (_read(p) for p in sorted(folder.glob("*/meta.json")))
    return sorted((m for m in found if isinstance(m, dict) and m.get("run_id")),
                  key=lambda m: str(m["run_id"]))


def runs_on_disk(results: Path, costs_csv: Path) -> list[dict]:
    """The experiment's runs in run-ID order. Raises Stop if a run folder has no meta.json of
    that run, or costs.csv has a row of a run without a folder: a run that could not be
    accounted for must be looked at, not skipped."""
    folder = results / EXPERIMENT
    runs, unreadable = [], []
    for run_dir in sorted(p for p in folder.glob("*") if p.is_dir()):
        meta = _read(run_dir / "meta.json")
        if isinstance(meta, dict) and meta.get("run_id") == run_dir.name:
            runs.append(meta)
        else:
            unreadable.append(run_dir.name)
    if unreadable:
        raise Stop(f"{folder} has run folders without a readable meta.json of that run "
                   f"({', '.join(unreadable)}). Account for a killed run with "
                   f"arc/account_killed.py (arc/README.md says what to do with one that was "
                   f"killed before its first step), or stop and ask the researcher")
    try:
        rows = costs.read_rows(costs_csv)
    except (OSError, ValueError) as e:
        raise Stop(f"cannot read {costs_csv}: {e}") from None
    lost = sorted({str(r.get("run_id") or "") for r in rows if r.get("experiment") == EXPERIMENT}
                  - {m["run_id"] for m in runs})
    if lost:
        raise Stop(f"{costs_csv} has {EXPERIMENT} rows of runs with no folder in {folder} "
                   f"({', '.join(lost)}): stop and ask the researcher")
    return runs


def unit_of(meta: Mapping[str, Any]) -> tuple[str, str, Any]:
    """(game, arm, seed) of a run's meta.json."""
    return (str(meta.get("game_requested") or "").split("-")[0].lower(),
            str(meta.get("cell_or_config")), (meta.get("seeds") or {}).get("replicate_seed"))


def verdict_on_disk(meta: Mapping[str, Any], results: Path, raw: Path) -> Verdict:
    """`verdict` of one of the experiment's runs."""
    run_id = str(meta["run_id"])
    return verdict(meta, results / EXPERIMENT / run_id, raw / EXPERIMENT / run_id)


def next_run(results: Path, raw: Path, costs_csv: Path) -> Next | None:
    """The run that comes next, or None when all runs of `ORDER` are done. Raises Stop if the
    runs on disk are not a start of `ORDER`, each re-run right after the run it replaces.
    Launches without a reply are left out."""
    runs = [m for m in runs_on_disk(results, costs_csv) if not no_reply(m)]
    done: list[dict] = []
    previous: dict | None = None
    for m in runs:
        target = m.get("rerun_of")
        if target:
            game, arm, seed = unit_of(previous) if previous else ("", "", None)
            if (previous is None or previous["run_id"] != target or previous.get("rerun_of")
                    or unit_of(m) != (game, arm, (seed or 0) + RERUN_SEED_OFFSET)):
                raise Stop(f"run {m['run_id']} re-runs {target}, which is not the run right "
                           f"before it: stop and ask the researcher")
        else:
            done.append(m)
        previous = m
    played = [unit_of(m) for m in done]
    if played != list(ORDER[:len(played)]):
        raise Stop(f"the runs in {results / EXPERIMENT} ({played}) are not a start of R16's "
                   f"order: stop and ask the researcher")
    if previous is not None and not previous.get("rerun_of"):
        v = verdict_on_disk(previous, results, raw)
        if v.cause == OUTSIDE:
            game, arm, seed = unit_of(previous)
            return Next(game, arm, seed + RERUN_SEED_OFFSET, str(previous["run_id"]),
                        f"the re-run of {previous['run_id']}: {v.why}")
    if len(done) == len(ORDER):
        return None
    game, arm, seed = ORDER[len(done)]
    return Next(game, arm, seed, None, f"run {len(done) + 1} of {len(ORDER)} in R16's order")

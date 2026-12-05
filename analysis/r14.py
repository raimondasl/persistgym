"""R14's descriptive reading: G50T's level 1 under S0, S1 and one S4 check (PREREG §17.14; $0).

Run: ``uv run python -m analysis.r14 [--results-root DIR] [--closed] [--final RUN_ID]
[--past-gate] [--allow-incomplete] [--no-write] [--out-dir DIR]`` ($0: it reads files only).
It writes ``<results root>/r14/<UTC>/summary.json``, ``summary.md`` and ``meta.json``, and
prints the summary. Nothing here is a test of significance, and nothing is ranked.

**Inputs.** Every folder in ``<results root>/arc_g50t/`` (R14's experiment, block ``10-r14``):
its ``meta.json`` (the fields in `META_FIELDS` only) and its ``scorecard.json``. Pilots
(``arc_pilot``, blinded under §11) are never read: a folder whose ``meta.json`` is not a paid
``arc_g50t`` run is refused, and so is a run on another game or arm. A folder without a
``meta.json`` is not a finished run and is listed as skipped.

**Per run.** Its arm (``cell_or_config``: S0, S1 or S4), its actions and the actions at which
level 1 was cleared, from ARC's scorecard: the plays' ``actions`` summed, and the actions of the
plays before the first play with ``levels_completed >= 1`` plus that play's first entry of
``level_actions``. A run clears level 1 within 150 actions iff that count is at most 150. Its
ending is one of:

* ``cleared``: level 1 cleared within 150 actions, whatever the run's exit reason;
* ``guard``: ``COST_CAP`` in ``exit_reason`` or ``agent_exit_reason`` (as the launcher reads it);
* ``error``: the agent's ending (``agent_exit_reason``, D19) is ``API_ERROR``, ``AGENT_ERROR``,
  ``SCORECARD_CLOSED`` or missing, or the scorecard cannot be read (``UNKNOWN``, §0.3 line 2);
* ``clock``: ``TIME_BUDGET``;
* ``150 actions``: ``ACTION_BUDGET`` at 150 actions or more.

Any other ending without a clear (``GAME_WIN``, the level-1 stop's own ending, ``ACTION_BUDGET``
before 150 actions) contradicts the scorecard, and the script refuses.

**Outcome and censoring** (§17.14, Analysis). A ``cleared`` run is a clear. A ``guard`` run
before 150 actions without a clear is **censored**: a clear neither way. Every other run is not
a clear, a ``guard`` run at 150 actions or more included (the guard checks after each step, so a
run can pass its stop by one action), and so are a ``clock`` run (D20: final as is) and an
``error`` run that is counted as is.

**Counted runs** (§7.5, D19). A run whose ``rerun_of`` names another replaces it in the readings.
Both are reported. An ``error`` run with no re-run is **pending** (D19 re-runs it once), unless
the researcher decided not to re-run it, which the analyst passes as ``--final RUN_ID``: it is
then counted as is. A re-run that also ends ``error`` is counted as is and flagged. A ``clock``
run is replaced only by a re-run that names it: D20's verdict is the launcher's, not
recomputed here. A guard stop is not re-run automatically, and a re-run of one, if the
researcher made it, replaces it. A re-run of a re-run, two re-runs of one run, a re-run in
another arm or of a run not here, and more original runs in an arm than R14 registers
(S4 1, S0 3, S1 3) are refused.

**The S4 gate** (§17.14). S4 runs first. Its state is ``passed`` (cleared), ``failed`` (not
cleared), ``censored``, ``pending`` or ``missing``. Unless it passed, S0's and S1's outcomes
(ending, actions, clears, a and b) are withheld from every output, because reading 1 says to
stop and ask before reading the others. The originals' sensitivity reading is withheld too
unless it is reading 1, since its S4 is the original run, which may have cleared where the
counted re-run did not. ``--past-gate`` (the researcher said to read them) shows them,
described only. The reading is computed either way, from all the runs.

**The five readings, in their order** (S0 clears in a of 3 runs, S1 in b of 3):

1. S4 fails: the check is inconclusive. Stop and ask before reading the others.
2. a ≥ 1: this study's S0 clears level 1, unlike every published Standard run of G50T. a and b
   are reported side by side only.
3. a = 0 and b ≥ 2: consistent with an effect of S1's loss policy. With no difference between
   the arms, this pattern has a chance of at most about 0.08.
4. a = 0 and b = 0: S1's summaries did not rescue level 1 within 150 actions in 3 runs. This is
   consistent with anything from no effect to a large one.
5. Anything else (a = 0, b = 1): inconclusive.

**The censoring rule** (`reading`). Every censored run, and every pending or missing one, is
an unknown, which may be a clear or not. The script applies the readings to every way the
unknowns could fall. If they all give one reading, that is the reading. If they differ, the
reading is 5 ("where its outcome would change the reading, the reading is 5"). A censored S4
therefore always gives reading 5.

**Status.** FINAL when no run is pending and every registered run is there, or the researcher
closed the design (``--closed``: no more R14 runs will be made, for example after a failed gate
or after the block stopped at a re-run beyond those allowed: one under R14, two since
amendment R15). Missing runs are then unknowns, as censored
ones are. Otherwise the output is PROVISIONAL: the script refuses (exit 2) unless
``--allow-incomplete`` is passed, and then reports the readings still possible. Inconsistent
folders are refused in any case.

**Also reported.** The actions to clear level 1 per run (a secondary reading). The registered
order (S4, S0, S1, S1, S0, S0, S1, each re-run right after the run it replaces) against the
order the runs started in, with each departure named (a warning, not a refusal). The reading
with each chain's original run in place of its re-run (D19's sensitivity analysis), when there
is a re-run. Each run's cost, wall clock, compactions, model string returned and block. The
other secondary readings, whether S1's summaries keep the move log and the window and notes
in S0's recordings, read the recordings and are not computed here.

**What is written** is built from allowlists (`TOP_FIELDS`, `RUN_FIELDS`, `OUTPUTS`): no
transcript path, key or token count is copied.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from common import runmeta

REPO_ROOT = runmeta.REPO_ROOT
RESULTS = REPO_ROOT / "results"
PREREG_REF = "PREREG.md §17.14 (amendment R14)"
EXPERIMENT = "arc_g50t"
OUT_NAME = "r14"
BLOCK = "10-r14"
GAME = "g50t"
ARMS = ("S4", "S0", "S1")
RUNS_PER_ARM = {"S4": 1, "S0": 3, "S1": 3}
ORDER = ("S4", "S0", "S1", "S1", "S0", "S0", "S1")
MAX_ACTIONS = 150
GATE_ARM = "S4"
COMPARED = ("S0", "S1")

COST_CAP = "COST_CAP"
TIME_BUDGET = "TIME_BUDGET"
ACTION_BUDGET = "ACTION_BUDGET"
ERROR_ENDINGS = ("API_ERROR", "AGENT_ERROR", "SCORECARD_CLOSED", "UNKNOWN")

CLEARED, GUARD, ERROR, CLOCK, ACTIONS = "cleared", "guard", "error", "clock", "150 actions"
CLEAR, NO_CLEAR, CENSORED = "clear", "no clear", "censored"
PASSED, FAILED, PENDING, MISSING = "passed", "failed", "pending", "missing"
FINAL, PROVISIONAL = "FINAL", "PROVISIONAL"
WITHHELD = "withheld (S4 gate)"
GATE_WHY = "S4 did not clear level 1, which gives reading 1 whatever S0 and S1 show"

READINGS = {
    1: "S4 fails: the check is inconclusive. Stop and ask before reading the others.",
    2: ("a ≥ 1: this study's S0 clears level 1, unlike every published Standard run of G50T. "
        "a and b are reported side by side only."),
    3: ("a = 0 and b ≥ 2: consistent with an effect of S1's loss policy. With no difference "
        "between the arms, this pattern has a chance of at most about 0.08."),
    4: ("a = 0 and b = 0: S1's summaries did not rescue level 1 within 150 actions in 3 runs. "
        "This is consistent with anything from no effect to a large one: 0 of 3 is "
        "compatible (one-sided 95%) with a true S1 clear rate of up to about 0.63."),
    5: "Anything else (a = 0, b = 1, or an unknown that would change the reading): "
       "inconclusive.",
}

META_FIELDS = ("experiment", "run_id", "cell_or_config", "game_requested", "seeds",
               "rerun_of", "agent_exit_reason", "exit_reason", "started_utc", "finished_utc",
               "wall_clock_s", "cost_usd", "truncation_limits", "model_returned",
               "approved_block", "cost_cap_usd", "n_compactions", "paid", "outcome",
               "hold_placed")
"""The only meta.json fields read (`outcome`: only its `action_counter` and
`truncation.level_stop_fired`, a cross-check of the scorecard)."""

RUN_FIELDS = ("run_id", "arm", "seed", "rerun_of", "replaced_by", "counted", "started_utc",
              "finished_utc", "agent_exit_reason", "exit_reason", "ending", "outcome",
              "actions", "level1_actions", "cleared_within_150", "wall_clock_s",
              "cost_billed_usd", "cost_list_usd", "cost_cap_usd", "hold_placed",
              "n_compactions", "model_returned", "approved_block", "flags")
TOP_FIELDS = ("generated_utc", "git_commit", "git_dirty", "prereg", "prereg_version",
              "status", "provisional_reasons", "warnings", "inputs", "registered", "closed",
              "final_runs", "past_gate", "s4_gate", "reading", "counts", "sensitivity",
              "level1_actions", "order", "runs", "skipped")
OUTPUTS = ("summary.json", "summary.md")


class Refusal(ValueError):
    """Inputs R14's reading cannot be computed from (exit 2)."""


# --- runs ----------------------------------------------------------------------------------

@dataclass
class Run:
    """One arc_g50t run folder: its allowlisted meta.json fields and its scorecard's level 1."""
    folder: Path
    run_id: str
    arm: str
    seed: int | None
    rerun_of: str | None
    agent_exit_reason: str | None
    exit_reason: str | None
    started_utc: str | None
    started: datetime
    finished_utc: str | None
    wall_clock_s: float | None
    cost_billed_usd: float | None
    cost_list_usd: float | None
    cost_cap_usd: float | None
    hold_placed: bool | None
    n_compactions: int | None
    model_returned: list[str]
    approved_block: str | None
    actions: int | None
    level1_actions: int | None
    scorecard_problem: str | None
    ending: str = ""
    flags: list[str] = field(default_factory=list)
    replaced_by: list[str] = field(default_factory=list)

    @property
    def cleared_within(self) -> bool:
        return self.level1_actions is not None and self.level1_actions <= MAX_ACTIONS

    @property
    def outcome(self) -> str:
        if self.ending == CLEARED:
            return CLEAR
        if self.ending == GUARD and (self.actions is None or self.actions < MAX_ACTIONS):
            return CENSORED
        return NO_CLEAR


def _number(v) -> float | None:
    return None if v in (None, "") or isinstance(v, bool) else float(v)


def _int(v) -> int | None:
    return None if v in (None, "") or isinstance(v, bool) else int(v)


def _started(run_id: str, started_utc: str | None) -> datetime:
    if started_utc:
        t = datetime.fromisoformat(started_utc)
        return t if t.tzinfo else t.replace(tzinfo=UTC)
    try:
        return datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    except ValueError:
        raise Refusal(f"run {run_id}: no started_utc in its meta.json and no time in its run "
                      "ID, so its place in the run order is unknown") from None


def level1(card: dict) -> tuple[int | None, int | None, str | None, list[str]]:
    """(actions, actions at which level 1 was cleared or None, why the card cannot be read or
    None, flags) from ARC's scorecard. A full reset starts a new play, so the plays' actions
    are summed, and level 1's clear is counted from the start of the first play."""
    envs = card.get("environments") or []
    if len(envs) != 1:
        return None, None, f"{len(envs)} environments on the scorecard, expected 1", []
    env = envs[0]
    env_id = str(env.get("id") or "")
    if env_id and not env_id.lower().startswith(GAME):
        raise Refusal(f"the scorecard's environment is {env_id!r}, not {GAME.upper()}")
    plays = env.get("runs") or []
    if not plays:
        return None, None, "no play on the scorecard", []
    total, cleared_at, flags = 0, None, []
    for play in plays:
        actions = play.get("actions")
        if not isinstance(actions, int) or isinstance(actions, bool) or actions < 0:
            return None, None, f"a play's actions are {actions!r}", []
        done = _int(play.get("levels_completed")) or 0
        if cleared_at is None and done >= 1:
            first = (play.get("level_actions") or [None])[0]
            if not isinstance(first, int) or isinstance(first, bool) or first < 0:
                return None, None, f"level 1 cleared, but its level_actions are {first!r}", []
            cleared_at = total + first
        total += actions
    if len(plays) > 1:
        flags.append(f"{len(plays)} plays on the scorecard (a full reset), actions summed")
    if isinstance(env.get("actions"), int) and env["actions"] != total:
        flags.append(f"the scorecard's environment counts {env['actions']} actions, its plays "
                     f"{total}")
    return total, cleared_at, None, flags


def _ending(r: Run) -> str:
    """The run's ending (module docstring). Refuses an ending the scorecard contradicts."""
    if r.cleared_within:
        return CLEARED
    if COST_CAP in (r.exit_reason, r.agent_exit_reason):
        return GUARD
    if r.scorecard_problem is not None:
        return ERROR
    agent = r.agent_exit_reason or "UNKNOWN"
    if agent in ERROR_ENDINGS:
        return ERROR
    if agent == TIME_BUDGET:
        return CLOCK
    if agent == ACTION_BUDGET and r.actions is not None and r.actions >= MAX_ACTIONS:
        return ACTIONS
    raise Refusal(f"run {r.run_id}: it ended {agent} after {r.actions} actions without level 1 "
                  f"cleared within {MAX_ACTIONS} on its scorecard. That ending is not one of "
                  "R14's, so the folder is inconsistent")


def load_run(folder: Path) -> Run:
    """The run in `folder`. Refuses a folder that is not a paid arc_g50t run of R14's arms on
    G50T, with no truncation other than the 150-action stop."""
    folder = Path(folder)
    raw = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    meta = {k: raw.get(k) for k in META_FIELDS}
    name = folder.name
    if meta["experiment"] != EXPERIMENT:
        raise Refusal(f"{name}: experiment {meta['experiment']!r}, not {EXPERIMENT!r}. Only "
                      "R14's counted runs are read (pilots are blinded, PREREG §11)")
    if meta["paid"] is not True:
        raise Refusal(f"{name}: not a paid run (offline runs are never read)")
    run_id = str(meta["run_id"])
    arm = str(meta["cell_or_config"])
    if arm not in ARMS:
        raise Refusal(f"run {run_id}: arm {arm!r}, not one of R14's ({', '.join(ARMS)})")
    game = str(meta["game_requested"] or "").lower()
    if game.split("-")[0] != GAME:              # "g50t" or a versioned "g50t-<version>"
        raise Refusal(f"run {run_id}: game {meta['game_requested']!r}, not {GAME.upper()}")
    limits = meta["truncation_limits"] or {}
    if limits.get("after_summary_turns") is not None or limits.get("max_actions") not in (
            None, MAX_ACTIONS):
        raise Refusal(f"run {run_id}: truncation limits {limits}. R14's runs stop at "
                      f"{MAX_ACTIONS} actions or at level 1 cleared, nothing else")
    seeds, cost = meta["seeds"] or {}, meta["cost_usd"] or {}
    outcome = meta["outcome"] if isinstance(meta["outcome"], dict) else {}
    card_path = folder / "scorecard.json"
    flags: list[str] = []
    actions, cleared_at, problem = None, None, "no scorecard.json"
    if card_path.is_file():
        try:
            card = json.loads(card_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as e:
            problem = f"scorecard.json is not readable JSON ({type(e).__name__})"
        else:
            if isinstance(card, dict):
                actions, cleared_at, problem, flags = level1(card)
            else:
                problem = "scorecard.json is not a JSON object"
    counter = _int(outcome.get("action_counter"))
    if actions is None:
        actions = counter
    elif counter is not None and counter != actions:
        flags.append(f"the harness counted {counter} actions, the scorecard {actions}")
    fired = (outcome.get("truncation") or {}).get("level_stop_fired")
    if isinstance(fired, bool) and card_path.is_file() and fired != (cleared_at is not None):
        flags.append(f"the harness's level-1 stop {'fired' if fired else 'did not fire'}, "
                     f"but the scorecard shows level 1 {'not ' if fired else ''}cleared")
    models = meta["model_returned"]
    r = Run(folder=folder, run_id=run_id, arm=arm, seed=_int(seeds.get("replicate_seed")),
            rerun_of=meta["rerun_of"], agent_exit_reason=meta["agent_exit_reason"],
            exit_reason=meta["exit_reason"], started_utc=meta["started_utc"],
            started=_started(run_id, meta["started_utc"]), finished_utc=meta["finished_utc"],
            wall_clock_s=_number(meta["wall_clock_s"]),
            cost_billed_usd=_number(cost.get("billed_est")),
            cost_list_usd=_number(cost.get("list")), cost_cap_usd=_number(meta["cost_cap_usd"]),
            hold_placed=meta["hold_placed"], n_compactions=_int(meta["n_compactions"]),
            model_returned=[str(m) for m in models] if isinstance(models, list) else [],
            approved_block=meta["approved_block"], actions=actions, level1_actions=cleared_at,
            scorecard_problem=problem, flags=flags)
    r.ending = _ending(r)
    if problem is not None:
        r.flags.append(f"scorecard unreadable ({problem}): ending UNKNOWN (§0.3 line 2)")
    if r.level1_actions is not None and not r.cleared_within:
        r.flags.append(f"level 1 cleared after {MAX_ACTIONS} actions, at {r.level1_actions}: "
                       "not a clear within the stop")
    if r.ending == CLEARED and (r.agent_exit_reason in ERROR_ENDINGS
                                or COST_CAP in (r.exit_reason, r.agent_exit_reason)):
        r.flags.append(f"ended {r.agent_exit_reason or r.exit_reason} after clearing level 1")
    if r.outcome == CENSORED:
        r.flags.append(f"guard stop before {MAX_ACTIONS} actions without a clear: censored")
    elif r.ending == GUARD:
        r.flags.append(f"guard stop at {r.actions} actions: not a clear, not censored")
    if r.ending == CLOCK and (r.actions is None or r.actions < MAX_ACTIONS):
        r.flags.append(f"clock ending at {r.actions} actions, before {MAX_ACTIONS}: final as is "
                       "(D20)")
    if r.approved_block != BLOCK:
        r.flags.append(f"block {r.approved_block!r}, not {BLOCK!r}")
    return r


def discover(folder: Path) -> tuple[list[Run], list[tuple[str, str]]]:
    """Every run in `folder`, linked to the run that replaces it, sorted by start, and the
    folders without a meta.json. Refuses two folders with one run ID."""
    if not folder.is_dir():
        return [], []
    runs, skipped = [], []
    for d in sorted(p for p in folder.iterdir() if p.is_dir()):
        if not (d / "meta.json").is_file():
            skipped.append((d.name, "no meta.json (not a finished run)"))
            continue
        runs.append(load_run(d))
    by_id: dict[str, Run] = {}
    for r in runs:
        if r.run_id in by_id:
            raise Refusal(f"two folders hold run {r.run_id}")
        by_id[r.run_id] = r
    for r in runs:
        if r.rerun_of is None:
            continue
        original = by_id.get(r.rerun_of)
        if original is None:
            raise Refusal(f"run {r.run_id} is a re-run of {r.rerun_of}, which is not here")
        if original.arm != r.arm:
            raise Refusal(f"run {r.run_id} ({r.arm}) is a re-run of {original.run_id} "
                          f"({original.arm}), another arm")
        if original.rerun_of is not None:
            raise Refusal(f"run {r.run_id} re-runs {original.run_id}, itself a re-run. There "
                          "is no second re-run (D19)")
        original.replaced_by.append(r.run_id)
    for r in runs:
        if len(r.replaced_by) > 1:
            raise Refusal(f"run {r.run_id} has {len(r.replaced_by)} re-runs "
                          f"({', '.join(r.replaced_by)}). D19 re-runs a run once")
    return sorted(runs, key=lambda r: (r.started, r.run_id)), skipped


# --- counted runs, the gate and the readings ------------------------------------------------

@dataclass
class Chain:
    """One registered run: its original and, if any, the re-run that replaces it."""
    original: Run
    rerun: Run | None

    @property
    def counted(self) -> Run:
        return self.rerun or self.original


def chains(runs: list[Run]) -> dict[str, list[Chain]]:
    by_id = {r.run_id: r for r in runs}
    out: dict[str, list[Chain]] = {a: [] for a in ARMS}
    for r in runs:
        if r.rerun_of is None:
            rerun = by_id[r.replaced_by[0]] if r.replaced_by else None
            out[r.arm].append(Chain(r, rerun))
    for arm, got in out.items():
        if len(got) > RUNS_PER_ARM[arm]:
            ids = ", ".join(c.original.run_id for c in got)
            raise Refusal(f"{len(got)} original {arm} runs ({ids}), but R14 registers "
                          f"{RUNS_PER_ARM[arm]}")
    return out


def state(run: Run, *, is_rerun: bool, final_runs: frozenset[str]) -> str:
    """CLEAR, NO_CLEAR, CENSORED or PENDING for a counted run."""
    if run.ending == ERROR and not is_rerun and run.run_id not in final_runs:
        return PENDING
    return run.outcome


def reading_of(s4_clear: bool, a: int, b: int) -> int:
    """The first of the five readings that applies (§17.14, Analysis)."""
    if not s4_clear:
        return 1
    if a >= 1:
        return 2
    if b >= 2:
        return 3
    if b == 0:
        return 4
    return 5


def reading(states: dict[str, list[str]], *, final: bool) -> dict:
    """The reading under the censoring rule. `states`: per arm, one state per registered run
    (CLEAR, NO_CLEAR, CENSORED, PENDING or MISSING). Every state but CLEAR and NO_CLEAR is an
    unknown: the readings are applied to every way the unknowns could fall. One reading for
    all of them is the reading. Several give 5 if `final`, and no reading yet otherwise."""
    def options(arm: str) -> list[int]:
        known = states[arm].count(CLEAR)
        unknown = sum(1 for s in states[arm] if s not in (CLEAR, NO_CLEAR))
        return list(range(known, known + unknown + 1))

    s4 = [n >= 1 for n in options(GATE_ARM)]
    possible = sorted({reading_of(s, a, b)
                       for s, a, b in itertools.product(s4, options("S0"), options("S1"))})
    unknowns = {arm: [s for s in states[arm] if s not in (CLEAR, NO_CLEAR)] for arm in ARMS}
    if len(possible) == 1:
        number, why = possible[0], "every unknown gives this reading" if any(
            unknowns.values()) else "no unknown"
    elif final:
        number, why = 5, "the unknowns would change the reading, so the reading is 5"
    else:
        number, why = None, "not yet determined: the unknowns would change the reading"
    return {"number": number, "text": READINGS.get(number), "possible": possible,
            "determined": len(possible) == 1, "why": why,
            "unknowns": {arm: v for arm, v in unknowns.items() if v}}


def arm_states(ch: dict[str, list[Chain]], final_runs: frozenset[str], *,
               originals: bool = False) -> dict[str, list[str]]:
    out = {}
    for arm in ARMS:
        got = [c.original.outcome if originals else
               state(c.counted, is_rerun=c.rerun is not None, final_runs=final_runs)
               for c in ch[arm]]
        out[arm] = got + [MISSING] * (RUNS_PER_ARM[arm] - len(got))
    return out


def gate(states: dict[str, list[str]]) -> str:
    s = states[GATE_ARM][0]
    return {CLEAR: PASSED, NO_CLEAR: FAILED}.get(s, s)


def counts(states: list[str]) -> dict:
    return {"clears": states.count(CLEAR), "no_clears": states.count(NO_CLEAR),
            "censored": states.count(CENSORED), "pending": states.count(PENDING),
            "missing": states.count(MISSING), "registered": len(states)}


def order_check(runs: list[Run]) -> dict:
    """The arms of the original runs in the order they started, against R14's, and each re-run
    against "right after the run it replaces" (§17.14). Departures are named."""
    originals = [r for r in runs if r.rerun_of is None]
    observed = [r.arm for r in originals]
    notes = []
    if tuple(observed) != ORDER[:len(observed)]:
        notes.append(f"the original runs started in the order {', '.join(observed)}, not "
                     f"{', '.join(ORDER[:len(observed)])}")
    position = {r.run_id: i for i, r in enumerate(runs)}
    for r in runs:
        if r.rerun_of is None:
            continue
        i, j = position[r.rerun_of], position[r.run_id]
        between = [x.run_id for x in runs[i + 1:j]]
        if j < i:
            notes.append(f"re-run {r.run_id} started before the run it replaces")
        elif between:
            notes.append(f"re-run {r.run_id} did not start right after {r.rerun_of}: "
                         f"{', '.join(between)} started in between")
    return {"registered": list(ORDER), "observed": observed,
            "as_registered": not notes, "notes": notes}


def run_row(r: Run, counted: bool, show: bool) -> dict:
    row = {"run_id": r.run_id, "arm": r.arm, "seed": r.seed, "rerun_of": r.rerun_of,
           "replaced_by": r.replaced_by[0] if r.replaced_by else None, "counted": counted,
           "started_utc": r.started_utc, "finished_utc": r.finished_utc,
           "agent_exit_reason": r.agent_exit_reason, "exit_reason": r.exit_reason,
           "ending": r.ending, "outcome": r.outcome, "actions": r.actions,
           "level1_actions": r.level1_actions, "cleared_within_150": r.cleared_within,
           "wall_clock_s": r.wall_clock_s, "cost_billed_usd": r.cost_billed_usd,
           "cost_list_usd": r.cost_list_usd, "cost_cap_usd": r.cost_cap_usd,
           "hold_placed": r.hold_placed, "n_compactions": r.n_compactions,
           "model_returned": r.model_returned, "approved_block": r.approved_block,
           "flags": list(r.flags)}
    if not show:
        for k in ("agent_exit_reason", "exit_reason", "ending", "outcome", "actions",
                  "level1_actions", "cleared_within_150", "n_compactions"):
            row[k] = WITHHELD
        row["flags"] = [WITHHELD] if r.flags else []
    return {k: row[k] for k in RUN_FIELDS}


def _rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def compute(root: Path, generated: str, git: dict, *, closed: bool = False,
            final_runs: frozenset[str] | set[str] = frozenset(), past_gate: bool = False) -> dict:
    """R14's reading of the runs under `root`/arc_g50t (module docstring)."""
    final_runs = frozenset(final_runs)
    runs, skipped = discover(root / EXPERIMENT)
    by_id = {r.run_id: r for r in runs}
    unknown_final = sorted(final_runs - set(by_id))
    if unknown_final:
        raise Refusal(f"--final names runs that are not here: {', '.join(unknown_final)}")
    for rid in sorted(final_runs):
        r = by_id[rid]
        if r.ending != ERROR or r.rerun_of is not None or r.replaced_by:
            raise Refusal(f"--final {rid}: only an original run that ended in an error and has "
                          "no re-run can be counted as is")
    ch = chains(runs)
    states = arm_states(ch, final_runs)
    g = gate(states)
    show = g == PASSED or past_gate
    reasons = []
    for arm in ARMS:
        for c in ch[arm]:
            s = state(c.counted, is_rerun=c.rerun is not None, final_runs=final_runs)
            if s == PENDING:
                reasons.append(f"run {c.counted.run_id} ({arm}) ended in an error and its D19 "
                               "re-run is not here (pass --final if the researcher decided "
                               "not to re-run it)")
        missing = RUNS_PER_ARM[arm] - len(ch[arm])
        if missing and not closed:
            reasons.append(f"{missing} of {RUNS_PER_ARM[arm]} {arm} runs not here (pass "
                           "--closed if the researcher closed the design)")
    status = FINAL if not reasons else PROVISIONAL
    primary = reading(states, final=status == FINAL)
    warnings = []
    for c in (c for arm in ARMS for c in ch[arm]):
        if c.rerun is not None and c.rerun.ending == ERROR:
            warnings.append(f"re-run {c.rerun.run_id} also ended in an error: counted as is, "
                            "with no second re-run (D19)")
        if c.rerun is not None and c.original.ending not in (ERROR, CLOCK):
            warnings.append(f"run {c.original.run_id} ended {c.original.ending} and was re-run "
                            f"anyway ({c.rerun.run_id}), which replaces it")
    for rid in sorted(final_runs):
        warnings.append(f"run {rid} ended in an error and is counted as is (--final)")
    if g in (FAILED, CENSORED) and any(ch[a] for a in COMPARED):
        warnings.append(f"S0 or S1 runs exist after an S4 check that {g}. "
                        + ("They are shown (--past-gate)." if past_gate else
                           "Their outcomes are withheld until the researcher says to read "
                           "them (--past-gate)."))
    order = order_check(runs)
    warnings += order["notes"]
    has_rerun = any(c.rerun is not None for arm in ARMS for c in ch[arm])
    sensitivity = None
    if has_rerun:
        sensitivity = {"note": "each chain's original run in place of its re-run, as is (D19)",
                       "reading": reading(arm_states(ch, final_runs, originals=True),
                                          final=status == FINAL)}
    counted_ids = {c.counted.run_id for arm in ARMS for c in ch[arm]}
    shown_arms = ARMS if show else (GATE_ARM,)
    c_out = {arm: counts(states[arm]) if arm in shown_arms else WITHHELD for arm in ARMS}
    l1 = {arm: ([c.counted.level1_actions for c in ch[arm] if c.counted.cleared_within]
                if arm in shown_arms else WITHHELD) for arm in ARMS}
    if not show and sensitivity is not None:
        # Its S4 is the original run, which may have cleared where the counted re-run did
        # not: then its reading (2 to 5) would tell S0's and S1's outcomes. Only reading 1
        # says nothing about them, and its reason is stated without their unknowns.
        sr = sensitivity["reading"]
        sensitivity["reading"] = (
            {"number": 1, "text": sr["text"], "determined": True, "why": GATE_WHY}
            if sr["number"] == 1 else
            {"number": WITHHELD, "text": WITHHELD, "determined": WITHHELD, "why": WITHHELD})
    if not show:  # what is still possible, or unknown, would tell S0's and S1's outcomes
        primary = {**primary, "possible": WITHHELD, "unknowns": WITHHELD}
        if primary["number"] == 1:
            primary["why"] = GATE_WHY
    out = {
        "generated_utc": generated, **runmeta.check_git_state(dict(git)),
        "prereg": PREREG_REF, "prereg_version": runmeta.prereg_version(),
        "status": status, "provisional_reasons": reasons, "warnings": warnings,
        "inputs": {"results_root": _rel(root), "folder": f"{EXPERIMENT}/",
                   "runs": [r.run_id for r in runs]},
        "registered": {"experiment": EXPERIMENT, "block": BLOCK, "game": GAME.upper(),
                       "order": list(ORDER), "runs_per_arm": RUNS_PER_ARM,
                       "max_actions": MAX_ACTIONS},
        "closed": closed, "final_runs": sorted(final_runs), "past_gate": past_gate,
        "s4_gate": {"state": g, "run_id": ch[GATE_ARM][0].counted.run_id
                    if ch[GATE_ARM] else None, "shows_s0_s1": show},
        "reading": primary, "counts": c_out, "sensitivity": sensitivity,
        "level1_actions": l1, "order": order,
        "runs": [run_row(r, r.run_id in counted_ids, show or r.arm == GATE_ARM)
                 for r in runs],
        "skipped": [{"folder": f, "reason": why} for f, why in skipped],
    }
    return {k: out[k] for k in TOP_FIELDS}


# --- summary --------------------------------------------------------------------------------

NOT_SHOWN = (
    "the other models' behaviour, only Gemini 3.8 Flash's at high thinking",
    ("which part of S1's loss policy matters: the summaries, their extra compute, or the "
     "trigger threshold"),
    "whether the summaries keep the exact move log (a separate $0 reading of the recordings)",
    "later levels, or other thinking levels",
    "another harness revision (ARC has not published its own)",
    "a share of G50T's published gap",
    "a result free of selection, since G50T was chosen after the real-play counts were seen",
    "more than a direction, since 3 runs per arm only show an all-or-none pattern",
)


def _v(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, list):
        return ", ".join(str(x) for x in v) or "none"
    return str(v)


def summary_lines(s: dict) -> list[str]:
    r = s["reading"]
    lines = [f"# R14: G50T's level 1 under S0, S1 and one S4 check ({s['status']})", "",
             f"Generated {s['generated_utc']} at {s['git_commit'][:12]}"
             + (" (dirty)" if s["git_dirty"] else "") + f". {s['prereg']}, PREREG version "
             f"{s['prereg_version']}. Descriptive only: no test of significance.", ""]
    if s["provisional_reasons"]:
        lines += ["**PROVISIONAL:**"] + [f"- {x}" for x in s["provisional_reasons"]] + [""]
    gate_state = s["s4_gate"]["state"]
    lines += [f"**S4 gate:** {gate_state}"
              + (f" (run {s['s4_gate']['run_id']})" if s["s4_gate"]["run_id"] else "") + ".", ""]
    if r["number"] is None:
        lines += ["**Reading:** not yet determined. Still possible: "
                  + (r["possible"] if r["possible"] == WITHHELD
                     else ", ".join(str(x) for x in r["possible"])) + ".", ""]
    else:
        why = r["why"][:1].upper() + r["why"][1:]
        lines += [f"**Reading {r['number']}.** {r['text']}", f"({why}.)", ""]
    c = s["counts"]
    if c["S0"] != WITHHELD:
        lines += ["| Arm | Registered | Clears | No clear | Censored | Pending | Missing |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        for arm in ARMS:
            x = c[arm]
            lines.append(f"| {arm} | {x['registered']} | {x['clears']} | {x['no_clears']} | "
                         f"{x['censored']} | {x['pending']} | {x['missing']} |")
        lines += ["", (f"a = {c['S0']['clears']} of {c['S0']['registered']} (S0), "
                       f"b = {c['S1']['clears']} of {c['S1']['registered']} (S1), side by "
                       "side."), ""]
        if gate_state != PASSED:
            lines += [("S0 and S1 are shown because the researcher said to read them past "
                       "the gate (--past-gate). They are described only, and the reading is "
                       "unchanged."), ""]
    else:
        lines += [("S0's and S1's outcomes are withheld: the S4 check has not passed, and "
                   "reading 1 says to stop and ask before reading the others."), ""]
    l1 = s["level1_actions"]
    lines += ["**Actions to clear level 1** (counted runs that cleared it): "
              + ", ".join(f"{arm} [{l1[arm] if l1[arm] == WITHHELD else _v(l1[arm])}]"
                          for arm in ARMS) + ".", ""]
    if s["sensitivity"] is not None:
        sr = s["sensitivity"]["reading"]
        if sr["number"] == WITHHELD:
            lines += [(f"**Originals as is** ({s['sensitivity']['note']}): {WITHHELD}, since "
                       "this reading would show S0's and S1's outcomes."), ""]
        else:
            lines += [(f"**Originals as is** ({s['sensitivity']['note']}): reading "
                       f"{_v(sr['number'])} ({sr['why']})."), ""]
    lines += ["## Runs", "",
              ("| Run | Arm | Counted | Ending | Actions | Level 1 at | Billed $ | List $ | "
               "Guard $ | Hours | Model |"), "|---|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for x in s["runs"]:
        hours = x["wall_clock_s"] / 3600 if isinstance(x["wall_clock_s"], float) else None
        lines.append(f"| {x['run_id']} | {x['arm']} | {'yes' if x['counted'] else 'no'} | "
                     f"{_v(x['ending'])} | {_v(x['actions'])} | {_v(x['level1_actions'])} | "
                     f"{_v(x['cost_billed_usd'])} | {_v(x['cost_list_usd'])} | "
                     f"{_v(x['cost_cap_usd'])} | {_v(hours)} | {_v(x['model_returned'])} |")
    if not s["runs"]:
        lines.append("| (no run yet) | | | | | | | | | | |")
    flagged = [(x["run_id"], f) for x in s["runs"] for f in x["flags"]]
    order = s["order"]
    lines += ["", f"**Order:** registered {', '.join(order['registered'])}. "
                  + ("As registered." if order["as_registered"] else "Departures are listed "
                     "under Warnings."), ""]
    if s["warnings"] or flagged:
        lines += ["## Warnings and flags", ""]
        lines += [f"- {w}" for w in s["warnings"]]
        lines += [f"- {rid}: {f}" for rid, f in flagged]
        lines.append("")
    if s["skipped"]:
        lines += ["Skipped folders: " + "; ".join(f"{x['folder']} ({x['reason']})"
                                                  for x in s["skipped"]) + ".", ""]
    lines += ["## What this does not show", "",
              ("For Gemini 3.8 Flash on G50T's level 1, the reading says whether S1's loss "
               "policy instead of S0's changes success within 150 actions. It does not show:")]
    lines += [f"- {x};" for x in NOT_SHOWN[:-1]] + [f"- {NOT_SHOWN[-1]}."]
    lines += ["", ("Not computed here: whether S1's summaries keep the move log, and the "
                   "window and notes in S0's own recordings (both read the recordings).")]
    return lines


# --- main -----------------------------------------------------------------------------------

def write(out_dir: Path, run_id: str, s: dict, text: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
    (out_dir / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    config = {"prereg": PREREG_REF, "experiment": EXPERIMENT, "block": BLOCK,
              "order": list(ORDER), "runs_per_arm": RUNS_PER_ARM, "max_actions": MAX_ACTIONS,
              "closed": s["closed"], "final_runs": s["final_runs"], "past_gate": s["past_gate"],
              "status": s["status"], "inputs": s["inputs"]}
    git = {"git_commit": s["git_commit"], "git_dirty": s["git_dirty"]}
    return runmeta.write_meta(
        out_dir, git=git, experiment=OUT_NAME, run_id=run_id, cell_or_config="r14",
        config=config, model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=GAME,
        repeat_index=None, seeds=None, started_utc=s["generated_utc"],
        finished_utc=runmeta.utc_now(),
        exit_reason="completed" if s["status"] == FINAL else "completed_provisional",
        tokens=None, cost_usd=0.0, raw_transcript_path=None, outputs=list(OUTPUTS),
        paid_calls=0, runs=[x["run_id"] for x in s["runs"] if x["counted"]])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results-root", type=Path, default=RESULTS,
                    help="the results folder to read (default: this checkout's results/)")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="default: <results root>/r14/<UTC>/")
    ap.add_argument("--no-write", action="store_true", help="print only")
    ap.add_argument("--closed", action="store_true",
                    help="the researcher closed R14's design: no more runs will be made, and "
                         "missing runs are unknowns")
    ap.add_argument("--final", action="append", default=[], metavar="RUN_ID",
                    help="an errored run the researcher decided not to re-run (repeatable)")
    ap.add_argument("--past-gate", action="store_true",
                    help="show S0 and S1 after an S4 check that did not pass (the researcher "
                         "said to read them)")
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="report a PROVISIONAL reading while runs are pending or missing")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    now = datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    root = a.results_root.resolve()
    try:
        s = compute(root, now.isoformat(timespec="seconds"), runmeta.git_state(),
                    closed=a.closed, final_runs=set(a.final), past_gate=a.past_gate)
    except Refusal as e:
        print(f"R14 refused: {e}", file=sys.stderr)
        return 2
    if s["status"] != FINAL and not a.allow_incomplete:
        print("R14 refused: the design is not complete:\n"
              + "\n".join(f"  - {x}" for x in s["provisional_reasons"])
              + "\nWait for the runs, or pass --allow-incomplete to see what exists "
              "(PROVISIONAL).", file=sys.stderr)
        return 2
    text = "\n".join(summary_lines(s)) + "\n"
    print(text)
    if not a.no_write:
        out = a.out_dir or root / OUT_NAME / run_id
        write(out, run_id, s, text)
        print(f"written: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

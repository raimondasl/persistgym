"""Option C: does the hidden state change the best move? (``docs/g50t-causal-design.md``)

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I arc/realplay/decisions.py \\
        --run-id <UTC stamp> [--pairs 21-30] [--workers 2] [--max-nodes 200000] [--allow-dirty]

For every selected G50T pair (game ``g50t-5849a774``) of ``arc/realplay/data/pairs_v1.json``
(by default all of them), it restores both moments by exact replay (SPEC D6), checks that the
pair is verified as in the route A run (SPEC D5 and D8, recomputed here), and solves G50T's
level 1 from both states with ``arc/realplay/solver.py``: the shortest length, the complete
set of optimal first actions, and the extra length of every first action. Everything runs
offline inside ``netguard.no_network()``, in the main process and in every worker.

**Definitions** (version ``DEFINITIONS_VERSION``; the solver's own are in ``solver.py``):

- C0. *Scope.* A pair is decided when it is a G50T pair, both moments are in the cache and
  replay exactly (D6), it counts (D5, ``history.matched_and_lost``) and a witness shows the
  difference (D8, applied to deep copies of the replayed states, which ``tests/test_solver``
  proves equal to replays from scratch). That is the route A run's *verified*. A matched
  moment is a D5 matched moment (Standard harness, matched, lost). Only verified pairs enter
  the summary; the others are counted and listed under ``skipped`` (one entry per moment for
  a cache or replay problem, else one per pair). A witness the engine fails on does not make
  a skip by itself: the pair is verified when another witness shows the difference, and
  ``witness_engine_errors`` counts such witnesses per pair; an unverified pair with one gets
  the reason ``NOT_VERIFIED_ENGINE``.
- C1. *Moves.* ``solver.ACTIONS``: ACTION1-ACTION5 and RESET. For a state X with shortest
  length ``L(X)``, ``F(X)`` is its set of optimal first actions and the extra length of a
  first move m is ``e_X(m) = 1 + remaining(X after m) - L(X)`` (0 exactly for m in F(X)).
  ``solver.move_value`` computes it, with ``cap = 1 + L(start)`` (RESET, then the start's
  solution) as a proven upper bound on any remaining length.
- C2. *The relation of the two optimal sets* (pair level): ``equal``, ``overlap`` (they
  differ but share a move) or ``disjoint`` (no shared move: decision-relevant aliasing);
  ``unknown`` when either root search timed out.
- C3. *(a) The other state's best move*, at each moment X of a pair with other moment Y:
  ``min over m in F(Y) of e_X(m)``: the extra length, in X's true state, of the best of the
  moves that are optimal in Y.
- C4. *(b) The best move safe in both* (pair level, the same at both moments):
  ``min over m in ACTIONS of max(e_A(m), e_B(m))``, with the set of moves that attain it.
- C5. *The run's own next action* (D9's label of line s + 1 of the moment's own recording),
  separately: whether it is in F(X) and its extra length ``e_X(label)``. ``not asked`` when the
  recording has no line s + 1. A label outside ACTIONS is valued by the same search.
- C6. *Timeouts are explicit.* Every value is an interval ``[lo, hi]``: exact values have
  ``lo == hi``; after a search timeout ``lo`` comes from the search's lower bound and ``hi``
  from the cap. Minima and maxima are taken on both ends, so a value is exact only when the
  bounds pin it. Summaries count a value as positive when ``lo > 0``, zero when ``hi == 0``
  and ``unknown`` otherwise, and list every timeout with its budget (``reason``).
- C7. *Matched steps* (SPEC D13): the distinct ``(game_id, guid, s)`` of the matched moments
  of verified pairs. A step's own values (L, F, next action) must agree over its occurrences
  (checked; ``inconsistent`` lists any that do not). The pair-level values count a step when
  they hold in at least one of its pairs (``any_*``), and ``max_extra_other`` is the largest
  (a) over its pairs.

**Choices** (reported to the caller):

- Budget-a. Searches are bounded by ``--max-nodes`` (transitions per search) and
  ``--max-layer`` (states per layer, a memory guard): both deterministic, so outputs are the
  same for any worker count. ``--max-seconds`` (off by default) adds a wall-clock limit per
  search; with it the outputs can depend on machine speed, and meta.json records it.
- Memory-b. A search keeps two layers alive, so a worker's states peak near
  ``2 * max_layer`` at about 33 KB each (about 1.3 GB at the default 20,000), plus two
  recordings (Memory-a). ``MAX_WORKERS`` is therefore 2, the most heavy search processes
  this machine may run at once (as ``solver_check.py``).
- Cache-a. Each process solves a moment once and reuses the result in later pairs (the
  search is deterministic, so this changes no output); it keeps at most two recordings
  loaded (Memory-a, about 150 MB each) and clears ``io.load_lines``'s cache after each load.
- Dirty-a, Resume-a, Resume-b, Prereg-a and CLI-a as in ``verify.py``: the tree is dirty when
  ``git status --porcelain --untracked-files=all`` lists anything outside
  ``results/realplay_decisions/``; a restart must have the same inputs (pair list, selection,
  budgets, definitions, code, cached-input hashes, commit, versions) or it is refused; every
  invocation is recorded; ``prereg_version`` is ``common.runmeta.prereg_version()``.

**Outputs.** ``results/raw/realplay_decisions/<run_id>/per_pair.jsonl`` (gitignored): one row
per finished pair, appended as it finishes and rewritten sorted at the end; rows hold
identifiers, action labels, lengths, counts and booleans only. ``run_inputs.json``,
``timing.jsonl`` and ``invocations.jsonl`` beside it. ``results/realplay_decisions/<run_id>/``:
``meta.json`` (git commit and dirty flag, ``--allow-dirty``, the PREREG.md version, versions,
the sha256 of the pair list and of every cached input read, both definitions versions, the
budgets, timestamps, exit reason, timing, the network guard and every invocation; no token or
cost fields, nothing is paid), ``summary.json`` and ``summary.md`` (no run id, timestamp or
timing, so identical for any worker count).

**What it does not show** (from the design): what the models would have done with the
memory; the role of history in learning the rules; other histories that share the window;
later levels; a result free of selection (G50T was chosen after the real-play counts). The
bound comes from reading the game code: ``tests/test_solver.py`` checks it against searches
with a weaker bound and with none, but an independent implementation is still needed before
any number goes public.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import sys
import time
from collections import Counter, OrderedDict
from collections.abc import Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arc.realplay import history, io, netguard, observe, replay, solver
from common import runmeta

EXPERIMENT = "realplay_decisions"
DEFINITIONS_VERSION = "realplay-decisions-2026-11-30.2"
G50T = solver.GAME_ID
CODE_DIR = Path(__file__).resolve().parent
OUT_ROOT = io.REPO / "results" / EXPERIMENT
RAW_OUT_ROOT = io.REPO / "results" / "raw" / EXPERIMENT
MAX_WORKERS = 2          # Memory-b
LINES_KEPT = 2
CHUNK = 4
PACKAGES = ("arc-agi", "arcengine", "numpy")
DEFAULT_BUDGET = {"max_nodes": 200_000, "max_layer": 20_000, "max_seconds": None}

EQUAL, OVERLAP, DISJOINT, UNKNOWN = "equal", "overlap", "disjoint", "unknown"
RELATIONS = (EQUAL, OVERLAP, DISJOINT, UNKNOWN)
NOT_IN_CACHE = "not_in_cache"
MISSING = "recording missing from cache"
OUTSIDE = "moment outside the recording"
REPLAY_MISMATCH = "replay mismatch"
NOT_VERIFIED = "not verified"
NOT_VERIFIED_ENGINE = "not verified (engine error in a witness)"
NOT_ASKED = "not asked"

_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class Refused(RuntimeError):
    """The run was refused before anything was written (dirty tree, changed inputs, ...)."""


# ── Intervals (C6) ────────────────────────────────────────────────────────────


def interval(lo: int, hi: int | None) -> dict:
    """``{"lo", "hi", "exact", "value"}``; ``hi`` None means no upper bound is known."""
    exact = hi is not None and lo == hi
    return {"lo": lo, "hi": hi, "exact": exact, "value": lo if exact else None}


def _hi(x: dict) -> float:
    return float("inf") if x["hi"] is None else x["hi"]


def interval_min(items: Iterable[dict]) -> dict:
    items = list(items)
    if not items:
        raise ValueError("min of no values")
    hi = min(_hi(x) for x in items)
    return interval(min(x["lo"] for x in items), None if hi == float("inf") else int(hi))


def interval_max(items: Iterable[dict]) -> dict:
    items = list(items)
    if not items:
        raise ValueError("max of no values")
    hi = max(_hi(x) for x in items)
    return interval(max(x["lo"] for x in items), None if hi == float("inf") else int(hi))


def sign(x: dict | None) -> str:
    """``positive`` (lo > 0), ``zero`` (hi == 0) or ``unknown`` (C6)."""
    if x is None:
        return UNKNOWN
    if x["lo"] > 0:
        return "positive"
    if x["hi"] == 0:
        return "zero"
    return UNKNOWN


def value_key(x: dict | None) -> str:
    return str(x["value"]) if x is not None and x["exact"] else UNKNOWN


# ── Pair-level definitions (C2-C4) ────────────────────────────────────────────


def relation(first_a: Sequence[str] | None, first_b: Sequence[str] | None) -> str:
    """C2: equal, overlap, disjoint, or unknown when either set is missing."""
    if first_a is None or first_b is None:
        return UNKNOWN
    a, b = set(first_a), set(first_b)
    if a == b:
        return EQUAL
    return OVERLAP if a & b else DISJOINT


def _move_interval(move: dict) -> dict:
    return interval(move["extra_lo"], move["extra_hi"])


def extra_other(moves_x: dict, first_y: Sequence[str]) -> dict:
    """C3 (a): min over Y's optimal moves of their extra length in X."""
    return interval_min(_move_interval(moves_x[m]) for m in first_y)


def regret_safe(moves_a: dict, moves_b: dict,
                labels: Sequence[str] = solver.ACTIONS) -> dict:
    """C4 (b): min over moves of the max of the two extra lengths, with the moves attaining
    it (only when the minimum is exact and each attaining move's maximum is exact)."""
    per = {m: interval_max([_move_interval(moves_a[m]), _move_interval(moves_b[m])])
           for m in labels}
    out = interval_min(per.values())
    out["moves"] = ([m for m in labels if per[m]["exact"] and per[m]["value"] == out["value"]]
                    if out["exact"] else None)
    return out


# ── Selection ─────────────────────────────────────────────────────────────────


def parse_pairs(text: str | None, pairs: Sequence[dict]) -> list[int]:
    """``--pairs`` (``"21-30"``, ``"21,40-42"``; inclusive) or every G50T pair. Indexes of
    other games are refused."""
    g50t = [i for i, p in enumerate(pairs) if p["game_id"] == G50T]
    if text is None:
        return g50t
    out: set[int] = set()
    for part in text.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part.strip())
        if not m:
            raise ValueError(f"--pairs: not a range: {part!r}")
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) is not None else lo
        if lo > hi or hi >= len(pairs):
            raise ValueError(f"--pairs: {part!r} outside 0-{len(pairs) - 1} or reversed")
        out.update(range(lo, hi + 1))
    other = sorted(i for i in out if pairs[i]["game_id"] != G50T)
    if other:
        raise ValueError(f"--pairs: not G50T pairs: {_ranges(other)}")
    return sorted(out)


def _ranges(idx: Sequence[int]) -> str:
    idx = sorted(idx)
    out, i = [], 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        out.append(str(idx[i]) if i == j else f"{idx[i]}-{idx[j]}")
        i = j + 1
    return ",".join(out)


# ── Per-process state ─────────────────────────────────────────────────────────


class _State:
    def __init__(self, budget: dict, guard: netguard.Guard | None) -> None:
        self.budget = budget
        self.guard = guard
        self.lines: OrderedDict = OrderedDict()
        self.moments: dict[tuple[str, int], dict] = {}
        self.extra_labels: dict[tuple[str, int, str], dict] = {}
        self._start: dict | None = None

    @property
    def start(self) -> dict:
        """The level-1 start's result and the cap (C1), solved once per process, outside the
        per-search budget (it takes about 100 transitions; the cap must be proven)."""
        if self._start is None:
            res = solver.solve(solver.start_state(), max_seconds=None, max_nodes=None,
                               max_layer=self.budget["max_layer"])
            if res.status != solver.SOLVED:
                raise RuntimeError(f"the level-1 start was not solved: {res.as_dict()}")
            self._start = {"length": res.length, "first_actions": list(res.first_actions),
                           "cap": 1 + res.length}
        return self._start

    def search_kw(self) -> dict:
        b = self.budget
        return {"max_nodes": b["max_nodes"], "max_layer": b["max_layer"],
                "max_seconds": b["max_seconds"]}


_STATE: _State | None = None
_GUARD_CM = None


def _worker_init(budget: dict) -> None:
    global _STATE, _GUARD_CM
    _GUARD_CM = netguard.no_network()
    _STATE = _State(budget, _GUARD_CM.__enter__())


def _lines(guid: str) -> list[dict]:
    st = _STATE
    if guid in st.lines:
        st.lines.move_to_end(guid)
        return st.lines[guid]
    while len(st.lines) >= LINES_KEPT:          # Memory-a: free before loading
        st.lines.popitem(last=False)
    lines = io.load_lines(G50T, guid)
    io._load_lines_cached.cache_clear()
    st.lines[guid] = lines
    return lines


# ── One moment, one pair ──────────────────────────────────────────────────────


def _solve_dict(res: solver.Result) -> dict:
    d = res.as_dict(timing=False)
    d.pop("bound", None)
    return d


def solve_moment(guid: str, s: int, game: Any) -> dict:
    """L, F and every move's extra length at one moment (cached per process, Cache-a)."""
    st = _STATE
    key = (guid, s)
    if key in st.moments:
        return st.moments[key]
    kw = st.search_kw()
    res = solver.solve(game, **kw)
    out: dict[str, Any] = {"solve": _solve_dict(res), "moves": None}
    if res.status == solver.SOLVED:
        out["moves"] = solver.move_values(game, res, solver.ACTIONS, cap=st.start["cap"], **kw)
    st.moments[key] = out
    return out


def _label_value(guid: str, s: int, game: Any, label: str, moment: dict) -> dict:
    """C5: the value of a label outside ACTIONS (same search), cached."""
    key = (guid, s, label)
    st = _STATE
    if key not in st.extra_labels:
        sv = moment["solve"]
        root = solver.Result(status=sv["status"], length=sv["length"],
                             first_actions=tuple(sv["first_actions"]),
                             witness=tuple(sv["witness"]), nodes=sv["nodes"], seconds=0.0,
                             lower_bound=sv["lower_bound"], h_root=sv["h_root"],
                             bound="strong")
        st.extra_labels[key] = solver.move_value(game, label, root, cap=st.start["cap"],
                                                 **st.search_kw())
    return st.extra_labels[key]


def _shown(game_a: Any, game_b: Any, witness: Sequence[str]) -> bool | None:
    """D8 on deep copies: whether the witness gives a D7 difference (None: engine error)."""
    try:
        oa, ob = [], []
        ga, gb = game_a, game_b
        for label in witness:
            ga, fa = solver.after(ga, label)
            gb, fb = solver.after(gb, label)
            oa.append(observe.outcome(label, fa))
            ob.append(observe.outcome(label, fb))
    except Exception:  # noqa: BLE001  (the toolkit wrapper would log and return no frame)
        return None
    return observe.compare_outcomes(oa, ob)["first_step"] is not None


def witness_verdict(counts: bool | None, shown: Sequence[bool | None]) -> dict:
    """D8 over a pair's witnesses (None: the engine failed on that witness).

    The pair is verified when it counts and any witness shows the difference; engine errors
    are counted and make a skip reason only when the pair ends unverified (C0)."""
    errors = sum(x is None for x in shown)
    any_shown = any(bool(x) for x in shown)
    verified = bool(counts and any_shown)
    skip = None if verified else (NOT_VERIFIED_ENGINE if errors else NOT_VERIFIED)
    return {"shown": any_shown, "verified": verified, "witness_engine_errors": errors,
            "skip": skip}


def decide_pair(index: int, pair: dict) -> dict:
    """The per-pair row (identifiers, labels, lengths, counts and booleans only)."""
    st = _STATE
    blocked0 = len(st.guard.blocked) if st.guard is not None else 0
    moments = [{k: m[k] for k in ("guid", "config", "harness", "s")} for m in pair["moments"]]
    row: dict[str, Any] = {
        "pair": index, "game_id": pair["game_id"], "found_by": pair["found_by"],
        "episode": list(pair["episode"]), "harnesses": [m["harness"] for m in moments],
        "in_cache": False, "replayed_exactly": None, "counts": None, "shown": None,
        "verified": False, "relation": None, "regret_safe": None, "moments": moments,
        "skips": [], "witness_engine_errors": 0, "network_blocked": 0,
    }

    def skip(reason: str, moment: int | None = None) -> dict:
        row["skips"].append({"pair": index, "moment": moment, "reason": reason})
        return row

    def finish() -> dict:
        if st.guard is not None:
            row["network_blocked"] = len(st.guard.blocked) - blocked0
        return row

    if pair["game_id"] != G50T:
        raise ValueError(f"pair {index} is not a G50T pair")
    for j, m in enumerate(pair["moments"]):
        if not m["in_public_cache"]:
            skip(NOT_IN_CACHE, j)
        elif not io.recording_path(G50T, m["guid"]).exists():
            skip(MISSING, j)
    if row["skips"]:
        return finish()
    lines = [_lines(m["guid"]) for m in moments]
    for j, (m, ln) in enumerate(zip(moments, lines, strict=True)):
        if not 0 <= m["s"] < len(ln):
            skip(OUTSIDE, j)
    if row["skips"]:
        return finish()
    row["in_cache"] = True
    mal = history.matched_and_lost(lines[0], moments[0]["s"], lines[1], moments[1]["s"],
                                   harnesses=(moments[0]["harness"], moments[1]["harness"]))
    row["counts"] = mal["counts"]
    for m, w, ln in zip(moments, mal["moments"], lines, strict=True):
        m["matched_moment"] = w["matched_moment"]
        s = m["s"]
        m["next_label"] = io.label(ln[s + 1]) if s + 1 < len(ln) else None
    games = []
    for j, (m, ln) in enumerate(zip(moments, lines, strict=True)):
        rep = replay.replay_lines(G50T, m["guid"], ln, m["s"])
        if not rep.exact:
            skip(REPLAY_MISMATCH, j)
        else:
            games.append(solver.copy_game(solver.game_of(rep)))
        del rep
    row["replayed_exactly"] = not row["skips"]
    if not row["replayed_exactly"]:
        return finish()
    v = witness_verdict(row["counts"], [_shown(games[0], games[1], w)
                                        for w in pair["witnesses"]])
    row["shown"], row["verified"] = v["shown"], v["verified"]
    row["witness_engine_errors"] = v["witness_engine_errors"]
    if v["skip"] is not None:
        skip(v["skip"])
        return finish()

    # C1: both roots and every move
    results = []
    for m, g in zip(moments, games, strict=True):
        r = solve_moment(m["guid"], m["s"], g)
        results.append(r)
        m["solve"] = r["solve"]
        m["moves"] = r["moves"]
    firsts = [r["solve"]["first_actions"] if r["solve"]["status"] == solver.SOLVED else None
              for r in results]
    row["relation"] = relation(*firsts)
    solved = all(f is not None for f in firsts)
    for j, m in enumerate(moments):
        o = 1 - j
        m["extra_other"] = extra_other(m["moves"], firsts[o]) if solved else None
        m["next_action"] = _next_action(m, games[j])
    row["regret_safe"] = (regret_safe(moments[0]["moves"], moments[1]["moves"])
                          if solved else None)
    return finish()


def _next_action(m: dict, game: Any) -> dict:
    """C5 for one moment."""
    label = m.pop("next_label")
    if label is None:
        return {"label": None, "class": NOT_ASKED}
    if m["solve"]["status"] != solver.SOLVED:
        return {"label": label, "class": UNKNOWN, "optimal": None, "extra": None}
    if label in m["moves"]:
        v = m["moves"][label]
    else:
        v = _label_value(m["guid"], m["s"], game, label, m)
    extra = interval(v["extra_lo"], v["extra_hi"])
    optimal = label in m["solve"]["first_actions"]
    out = {"label": label, "class": "optimal" if optimal else
           ("not optimal" if extra["lo"] > 0 else UNKNOWN),
           "optimal": optimal, "extra": extra}
    if v["status"] != solver.SOLVED:
        out["reason"] = v.get("reason")
    return out


def _decide_chunk(items: list[tuple[int, dict]]) -> list[tuple[dict, float]]:
    out = []
    for index, pair in items:
        t0 = time.perf_counter()
        row = decide_pair(index, pair)
        out.append((row, time.perf_counter() - t0))
    return out


# ── Summary ───────────────────────────────────────────────────────────────────


def _counter(c: Counter) -> dict:
    def order(k: Any) -> tuple:
        s = str(k)
        return (0, int(s)) if s.isdigit() else (1, s)
    return {str(k): c[k] for k in sorted(c, key=order)}


def _set_key(first: Sequence[str] | None) -> str:
    return "+".join(first) if first is not None else UNKNOWN


def _timeouts(rows: Sequence[dict]) -> dict:
    items = []
    for r in rows:
        for j, m in enumerate(r["moments"]):
            sv = m.get("solve")
            if sv is not None and sv["status"] != solver.SOLVED:
                items.append({"pair": r["pair"], "moment": j, "what": "root",
                              "status": sv["status"], "reason": sv["reason"]})
            for label, v in (m.get("moves") or {}).items():
                if v["status"] != solver.SOLVED:
                    items.append({"pair": r["pair"], "moment": j, "what": label,
                                  "status": v["status"], "reason": v.get("reason")})
            na = m.get("next_action") or {}
            if (na.get("class") == UNKNOWN and na.get("label") not in solver.ACTIONS
                    and sv is not None and sv["status"] == solver.SOLVED):
                # a label outside ACTIONS valued by its own search (C5); the others are
                # listed above, as their move or as the root
                items.append({"pair": r["pair"], "moment": j, "what": "next action",
                              "status": solver.TIMEOUT, "reason": na.get("reason")})
    return {"n": len(items),
            "roots": sum(1 for i in items if i["what"] == "root"),
            "moves": sum(1 for i in items if i["what"] in solver.ACTIONS),
            "by_reason": _counter(Counter(i["reason"] for i in items)),
            "items": items}


def _next_counts(nas: Iterable[dict | None]) -> dict:
    c: Counter = Counter()
    extra: Counter = Counter()
    for na in nas:
        if na is None or na.get("label") is None:
            c[NOT_ASKED] += 1
            continue
        c["asked"] += 1
        c[na["class"]] += 1
        extra[value_key(na.get("extra"))] += 1
    return {"asked": c["asked"], "optimal": c["optimal"], "not_optimal": c["not optimal"],
            "unknown": c[UNKNOWN], "not_asked": c[NOT_ASKED], "extra": _counter(extra)}


def matched_steps(rows: Sequence[dict]) -> dict[tuple[str, str, int], list[tuple[dict, dict]]]:
    """C7: (game_id, guid, s) -> [(row, moment)] over the matched moments of verified pairs."""
    out: dict[tuple[str, str, int], list[tuple[dict, dict]]] = {}
    for r in rows:
        if not r["verified"]:
            continue
        for m in r["moments"]:
            if m.get("matched_moment"):
                out.setdefault((r["game_id"], m["guid"], m["s"]), []).append((r, m))
    return dict(sorted(out.items()))


def _step_own(m: dict) -> str:
    sv = m["solve"]
    na = m.get("next_action")
    return json.dumps([sv["status"], sv["length"], sv["first_actions"], na], sort_keys=True)


def step_summary(rows: Sequence[dict]) -> dict:
    steps = matched_steps(rows)
    lengths: Counter = Counter()
    firsts: Counter = Counter()
    max_a: Counter = Counter()
    flags: Counter = Counter()
    inconsistent = []
    nas = []
    for key, occ in steps.items():
        if len({_step_own(m) for _, m in occ}) > 1:
            inconsistent.append(list(key))
        _, m0 = occ[0]
        sv = m0["solve"]
        lengths[sv["length"] if sv["status"] == solver.SOLVED else UNKNOWN] += 1
        firsts[_set_key(sv["first_actions"] if sv["status"] == solver.SOLVED else None)] += 1
        nas.append(m0.get("next_action"))
        rels = [r["relation"] for r, _ in occ]
        flags["any_disjoint"] += DISJOINT in rels
        flags["any_differ"] += DISJOINT in rels or OVERLAP in rels
        flags["any_unknown_relation"] += UNKNOWN in rels
        a = [m["extra_other"] for _, m in occ]
        b = [r["regret_safe"] for r, _ in occ]
        for name, vals in (("extra_other", a), ("regret_safe", b)):
            signs = [sign(v) for v in vals]
            flags[f"{name}_positive"] += "positive" in signs
            flags[f"{name}_all_zero"] += all(s == "zero" for s in signs)
            flags[f"{name}_unknown"] += ("positive" not in signs and UNKNOWN in signs)
        known = [v for v in a if v is not None]
        max_a[value_key(interval_max(known)) if len(known) == len(a) else UNKNOWN] += 1
    return {
        "steps": len(steps), "runs": len({(g, guid) for g, guid, _ in steps}),
        "occurrences": sum(len(v) for v in steps.values()),
        "length": _counter(lengths), "first_actions": _counter(firsts),
        "any_disjoint": flags["any_disjoint"], "any_differ": flags["any_differ"],
        "any_unknown_relation": flags["any_unknown_relation"],
        "extra_other": {k: flags[f"extra_other_{k}"] for k in ("positive", "all_zero",
                                                                "unknown")},
        "max_extra_other": _counter(max_a),
        "regret_safe": {k: flags[f"regret_safe_{k}"] for k in ("positive", "all_zero",
                                                                "unknown")},
        "next_action": _next_counts(nas),
        "inconsistent": inconsistent,
    }


def _pair_line(r: dict) -> dict:
    out = {"pair": r["pair"], "harnesses": r["harnesses"], "relation": r["relation"],
           "regret_safe": value_key(r["regret_safe"]),
           "safe_moves": (r["regret_safe"] or {}).get("moves"), "moments": []}
    for m in r["moments"]:
        sv = m.get("solve") or {}
        na = m.get("next_action") or {}
        out["moments"].append({
            "s": m["s"], "matched": m.get("matched_moment"),
            "length": sv.get("length"), "first_actions": sv.get("first_actions"),
            "extra_other": value_key(m.get("extra_other")),
            "next": na.get("label"), "next_class": na.get("class"),
            "next_extra": value_key(na.get("extra")) if na.get("label") else None})
    return out


def summarize(rows: Sequence[dict], selection: Sequence[int], start: dict,
              budget: dict) -> dict:
    rows = sorted(rows, key=lambda r: r["pair"])
    ver = [r for r in rows if r["verified"]]
    pairs = {"selected": len(selection), "in_cache": sum(r["in_cache"] for r in rows),
             "replayed_exactly": sum(bool(r["replayed_exactly"]) for r in rows),
             "counted": sum(bool(r["counts"]) for r in rows),
             "shown": sum(bool(r["shown"]) for r in rows), "verified": len(ver),
             "decided": sum(r["relation"] not in (None, UNKNOWN) for r in ver)}
    rel = Counter(r["relation"] for r in ver)
    by_h: dict[str, Counter] = {}
    firsts: Counter = Counter()
    for r in ver:
        by_h.setdefault("+".join(sorted(r["harnesses"])), Counter())[r["relation"]] += 1
        for m in r["moments"]:
            sv = m["solve"]
            firsts[_set_key(sv["first_actions"] if sv["status"] == solver.SOLVED
                            else None)] += 1
    mm = [(r, m) for r in ver for m in r["moments"] if m.get("matched_moment")]
    skipped = [s for r in rows for s in r["skips"]]
    return {
        "definitions_version": DEFINITIONS_VERSION,
        "solver_definitions_version": solver.DEFINITIONS_VERSION,
        "pairs_selected": _ranges(selection), "n_pairs_selected": len(selection),
        "budget": budget, "start": start, "pairs": pairs,
        "relation": {k: rel[k] for k in RELATIONS},
        "relation_by_harnesses": {h: {k: c[k] for k in RELATIONS}
                                  for h, c in sorted(by_h.items())},
        "first_actions_per_moment": _counter(firsts),
        "regret_safe_per_pair": _counter(Counter(value_key(r["regret_safe"]) for r in ver)),
        "matched_moments": {
            "n": len(mm),
            "extra_other": _counter(Counter(value_key(m["extra_other"]) for _, m in mm)),
            "extra_other_sign": _counter(Counter(sign(m["extra_other"]) for _, m in mm)),
            "regret_safe_sign": _counter(Counter(sign(r["regret_safe"]) for r, _ in mm)),
            "next_action": _next_counts(m.get("next_action") for _, m in mm),
        },
        "matched_steps": step_summary(rows),
        "timeouts": _timeouts(ver),
        "per_pair": [_pair_line(r) for r in ver],
        "skipped": {"n": len(skipped), "pairs": len({s["pair"] for s in skipped}),
                    "by_reason": _counter(Counter(s["reason"] for s in skipped)),
                    "items": skipped},
        "witness_engine_errors": {
            "witnesses": sum(r.get("witness_engine_errors", 0) for r in rows),
            "verified_pairs": sum(bool(r.get("witness_engine_errors")) for r in ver)},
        "network_blocked": sum(r["network_blocked"] for r in rows),
    }


def _table(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return out


def _items(d: dict) -> str:
    return ", ".join(f"{k}: {v}" for k, v in d.items())


def summary_markdown(s: dict) -> str:
    p, ms, st, to = s["pairs"], s["matched_moments"], s["matched_steps"], s["timeouts"]
    ea, rs = st["extra_other"], st["regret_safe"]
    lines = [
        "# Option C: does the hidden state change the best move? (G50T level 1)", "",
        (f"Definitions `{s['definitions_version']}`, solver "
         f"`{s['solver_definitions_version']}`. Pairs selected: {s['pairs_selected']}. "
         f"Budget per search: {s['budget']}."), "",
        (f"Level-1 start: {s['start']['length']} actions, optimal first actions "
         f"{s['start']['first_actions']}; cap on any remaining length {s['start']['cap']}."),
        "",
        "## Pairs", "",
        *_table(list(p), [list(p.values())]), "",
        "## Relation of the two optimal first-action sets (verified pairs)", "",
        *_table(["harnesses", *RELATIONS],
                [["all", *s["relation"].values()]]
                + [[h, *c.values()] for h, c in s["relation_by_harnesses"].items()]), "",
        "Disjoint: no move is optimal in both states (decision-relevant aliasing).", "",
        ("Optimal first-action sets over the verified pairs' moments: "
         f"{_items(s['first_actions_per_moment'])}."), "",
        "## What memory could buy", "",
        (f"At the {ms['n']} matched moments (occurrences): (a) the extra length, in the true "
         "state, of the best move that is optimal in the other state: "
         f"{_items(ms['extra_other'])}; (b) the regret of the best move safe in both, by "
         f"sign: {_items(ms['regret_safe_sign'])}."), "",
        f"Per verified pair, (b): {_items(s['regret_safe_per_pair'])}.", "",
        "## The runs' own next actions (reported separately)", "",
        *_table(list(ms["next_action"]), [[*ms["next_action"].values()]]), "",
        "## Matched steps, each (game, run, s) once (SPEC D13)", "",
        (f"{st['steps']} steps in {st['runs']} runs ({st['occurrences']} occurrences). "
         f"Lengths: {st['length']}. Optimal sets: {st['first_actions']}."), "",
        (f"- Disjoint sets in at least one pair: {st['any_disjoint']}; sets differ in at "
         f"least one pair: {st['any_differ']}; relation unknown in some pair: "
         f"{st['any_unknown_relation']}."),
        (f"- (a) positive in at least one pair: {ea['positive']}; zero in every pair: "
         f"{ea['all_zero']}; unknown: {ea['unknown']}. Largest (a) per step: "
         f"{st['max_extra_other']}."),
        (f"- (b) positive in at least one pair: {rs['positive']}; zero in every pair: "
         f"{rs['all_zero']}; unknown: {rs['unknown']}."),
        f"- Next action: {st['next_action']}.",
        f"- Steps whose own values differ between occurrences: {len(st['inconsistent'])}.",
        "",
        "## Timeouts", "",
        (f"{to['n']} searches stopped by a budget ({to['roots']} roots, {to['moves']} moves), "
         f"by reason {to['by_reason']}. Values they touch are `unknown` above."), "",
        "## Per pair", "",
        *_table(["pair", "harnesses", "relation", "(b)", "s", "matched", "L", "optimal",
                 "(a)", "next", "next extra"],
                [[ln["pair"], "+".join(ln["harnesses"]), ln["relation"], ln["regret_safe"],
                  m["s"], m["matched"], m["length"], _set_key(m["first_actions"]),
                  m["extra_other"], m["next"], m["next_extra"]]
                 for ln in s["per_pair"] for m in ln["moments"]]), "",
        (f"Skipped: {s['skipped']['n']} entries in {s['skipped']['pairs']} pairs "
         f"({s['skipped']['by_reason']}). Witnesses the engine failed on: "
         f"{s['witness_engine_errors']['witnesses']} (in "
         f"{s['witness_engine_errors']['verified_pairs']} verified pairs, verified by another "
         f"witness). Network attempts blocked: {s['network_blocked']}."), "",
        "## What this does not show", "",
        ("What the models would have done with the memory, or whether it would raise their "
         "score; the role of history in learning the game's rules; other histories that "
         "share the same window; later levels; a result free of selection (G50T was chosen "
         "after the real-play counts were seen). The bound comes from reading the game code "
         "and is checked by tests, but a second, independent implementation is needed before "
         "any number goes public."), "",
    ]
    return "\n".join(lines)


# ── Inputs, git, versions ─────────────────────────────────────────────────────


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(io.raw_dir().resolve()).as_posix()
    except ValueError:
        return path.name


def input_files(pairs: Sequence[dict]) -> list[Path]:
    files: set[Path] = set()
    for p in pairs:
        for m in p["moments"]:
            path = io.recording_path(p["game_id"], m["guid"])
            if m["in_public_cache"] and path.exists():
                files.add(path)
    name, _, version = G50T.partition("-")
    folder = io.games_dir() / name / version
    if folder.is_dir():
        files.update(q for q in folder.glob("*") if q.is_file())
    return sorted(files, key=_rel)


def code_sha256() -> dict[str, str]:
    return {q.name: io.sha256_file(q) for q in sorted(CODE_DIR.glob("*.py"))}


def git_info(repo: Path = io.REPO) -> dict:
    """Dirty-a: the commit and whether anything outside results/realplay_decisions/ changed."""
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


def _sha_text(obj: Any) -> str:
    import hashlib
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_rows(path: Path) -> list[dict]:
    """Finished rows; a last line cut off by a crash is dropped (Resume-a)."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    rows = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            if i == len(lines) - 1:
                break
            raise
    good = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in rows)
    if good != text:
        path.write_text(good, encoding="utf-8", newline="\n")
    return rows


def _json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def _write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def _chunks(items: list[tuple[int, dict]]) -> list[list[tuple[int, dict]]]:
    """Consecutive pairs of one episode, at most CHUNK per chunk (recordings are reused)."""
    out: list[list[tuple[int, dict]]] = []
    for item in items:
        if (out and len(out[-1]) < CHUNK
                and out[-1][-1][1]["episode"][:2] == item[1]["episode"][:2]):
            out[-1].append(item)
        else:
            out.append([item])
    return out


# ── The run ───────────────────────────────────────────────────────────────────


def run(run_id: str, pairs_text: str | None = None, workers: int = 1,
        allow_dirty: bool = False, *, budget: dict | None = None,
        pairs_path: Path = io.PAIRS_PATH, out_root: Path = OUT_ROOT,
        raw_root: Path = RAW_OUT_ROOT, git: dict | None = None, log=print) -> dict:
    """Run option C; returns meta.json's content. Raises ``Refused`` before writing."""
    global _STATE
    if not _RUN_ID.match(run_id):
        raise Refused(f"--run-id {run_id!r}: use letters, digits, '.', '_' and '-'")
    if not 1 <= workers <= MAX_WORKERS:
        raise Refused(f"--workers {workers}: 1 to {MAX_WORKERS}")
    budget = {**DEFAULT_BUDGET, **(budget or {})}
    git = git_info() if git is None else git
    if git["git_dirty"] and not allow_dirty:
        raise Refused("the tree is dirty (git status lists changes outside "
                      f"results/{EXPERIMENT}/); commit first or pass --allow-dirty")
    pairs_data = io.load_pairs(pairs_path)
    all_pairs = pairs_data["pairs"]
    try:
        selection = parse_pairs(pairs_text, all_pairs)
    except ValueError as exc:
        raise Refused(str(exc)) from exc
    started = runmeta.utc_now()
    t_start = time.perf_counter()

    with netguard.no_network() as guard:
        t0 = time.perf_counter()
        files = input_files([all_pairs[i] for i in selection])
        inputs = {_rel(q): io.sha256_file(q) for q in files}
        t_hash = time.perf_counter() - t0
        fingerprint = {
            "definitions_version": DEFINITIONS_VERSION,
            "solver_definitions_version": solver.DEFINITIONS_VERSION,
            "pairs_sha256": io.sha256_file(pairs_path),
            "selection": _ranges(selection), "budget": budget,
            "code_sha256": code_sha256(), "inputs_sha256": _sha_text(inputs),
            "git_commit": git["git_commit"], "versions": versions(),
        }
        raw_dir = raw_root / run_id
        out_dir = out_root / run_id
        raw_dir.mkdir(parents=True, exist_ok=True)
        fp_path = raw_dir / "run_inputs.json"
        if fp_path.exists():
            old = json.loads(fp_path.read_text(encoding="utf-8"))
            new = json.loads(_json(fingerprint))
            if old != new:
                diff = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
                raise Refused(f"run {run_id} exists with other inputs ({', '.join(diff)}); "
                              "use a new --run-id")
        else:
            _write_json(fp_path, fingerprint)

        rows_path = raw_dir / "per_pair.jsonl"
        sel = set(selection)
        done = {r["pair"]: r for r in _read_rows(rows_path) if r["pair"] in sel}
        todo = [i for i in selection if i not in done]
        n_resumed = len(done)
        log(f"realplay decisions {run_id}: {len(selection)} pairs selected, {n_resumed} done, "
            f"{len(todo)} to run, {workers} worker(s); hashes {t_hash:.1f} s")
        exit_reason = "completed"
        timings: list[float] = []
        worker_blocked = 0
        start_info: dict | None = None
        try:
            with rows_path.open("a", encoding="utf-8", newline="\n") as rows_fh, \
                    (raw_dir / "timing.jsonl").open("a", encoding="utf-8",
                                                    newline="\n") as time_fh:
                def keep(row: dict, seconds: float) -> None:
                    nonlocal worker_blocked
                    row = json.loads(_json(row))
                    rows_fh.write(_json(row) + "\n")
                    rows_fh.flush()
                    time_fh.write(_json({"pair": row["pair"], "seconds": round(seconds, 3)})
                                  + "\n")
                    time_fh.flush()
                    done[row["pair"]] = row
                    timings.append(seconds)
                    worker_blocked += row["network_blocked"]
                    log(f"  pair {row['pair']}: {seconds:.1f} s, {row['relation']}"
                        + (f" ({'; '.join(s['reason'] for s in row['skips'])})"
                           if row["skips"] else ""))

                _STATE = _State(budget, guard)
                start_info = _STATE.start
                chunks = _chunks([(i, all_pairs[i]) for i in todo])
                if workers == 1:
                    for chunk in chunks:
                        for row, sec in _decide_chunk(chunk):
                            keep(row, sec)
                else:
                    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init,
                                             initargs=(budget,)) as ex:
                        futures = [ex.submit(_decide_chunk, c) for c in chunks]
                        for fut in as_completed(futures):
                            for row, sec in fut.result():
                                keep(row, sec)
        except KeyboardInterrupt:
            exit_reason = "interrupted"
        except BaseException as exc:
            exit_reason = f"error: {type(exc).__name__}: {exc}"
            raise
        finally:
            blocked = list(guard.blocked)
            inv_path = raw_dir / "invocations.jsonl"
            invocations = _read_rows(inv_path)
            meta = {
                "experiment": EXPERIMENT, "run_id": run_id,
                "definitions_version": DEFINITIONS_VERSION,
                "solver_definitions_version": solver.DEFINITIONS_VERSION,
                "prereg_version": runmeta.prereg_version(io.REPO),
                "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                "allow_dirty": allow_dirty, "versions": fingerprint["versions"],
                "pairs_file": pairs_path.name, "pairs_sha256": fingerprint["pairs_sha256"],
                "code_sha256": fingerprint["code_sha256"],
                "pairs_selected": _ranges(selection), "n_pairs_selected": len(selection),
                "budget": budget,
                "deterministic_budget": budget["max_seconds"] is None,
                "workers": workers, "n_rows_resumed": n_resumed, "n_rows_new": len(timings),
                "inputs_root": "PERSISTGYM_RAW_DIR", "n_inputs": len(inputs),
                "inputs_sha256": inputs,
                "network_guard": {"active": True, "main_blocked": len(blocked),
                                  "during_pairs": worker_blocked},
                "timing_s": {"hash_inputs": round(t_hash, 1),
                             "pairs_total": round(sum(timings), 1),
                             "per_pair_median": (round(statistics.median(timings), 2)
                                                 if timings else None),
                             "per_pair_max": round(max(timings), 2) if timings else None,
                             "wall": round(time.perf_counter() - t_start, 1)},
                "raw_rows": f"results/raw/{EXPERIMENT}/{run_id}/per_pair.jsonl",
                "started_utc": invocations[0]["started_utc"] if invocations else started,
                "finished_utc": runmeta.utc_now(),
                "exit_reason": exit_reason,
            }
            out_dir.mkdir(parents=True, exist_ok=True)
            complete = (exit_reason == "completed" and len(done) == len(selection)
                        and start_info is not None)
            if complete:
                rows = [done[i] for i in selection]
                tmp = rows_path.with_suffix(".jsonl.tmp")
                tmp.write_text("".join(_json(r) + "\n" for r in rows), encoding="utf-8",
                               newline="\n")
                os.replace(tmp, rows_path)
                summary = summarize(rows, selection, start_info, budget)
                _write_json(out_dir / "summary.json", summary)
                (out_dir / "summary.md").write_text(summary_markdown(summary),
                                                    encoding="utf-8", newline="\n")
                if blocked or worker_blocked:
                    meta["exit_reason"] = exit_reason = "completed, network attempts blocked"
            this = {"started_utc": started, "finished_utc": meta["finished_utc"],
                    "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                    "git_dirty_paths": git.get("git_dirty_paths"), "allow_dirty": allow_dirty,
                    "versions": fingerprint["versions"], "workers": workers,
                    "n_rows_new": len(timings), "exit_reason": exit_reason}
            with inv_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(_json(this) + "\n")
            invocations.append(this)
            meta["n_invocations"] = len(invocations)
            meta["invocations"] = invocations
            _write_json(out_dir / "meta.json", meta)
            _STATE = None                   # free the loaded recordings
    return meta


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="arc.realplay.decisions",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--pairs", default=None, help="G50T pair indexes, e.g. 21-30 (inclusive)")
    ap.add_argument("--workers", type=int, default=1, help=f"1 to {MAX_WORKERS}")
    ap.add_argument("--max-nodes", type=int, default=DEFAULT_BUDGET["max_nodes"])
    ap.add_argument("--max-layer", type=int, default=DEFAULT_BUDGET["max_layer"])
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="wall clock per search (off by default; makes outputs speed-dependent)")
    ap.add_argument("--allow-dirty", action="store_true")
    args = ap.parse_args(argv)
    budget = {"max_nodes": args.max_nodes, "max_layer": args.max_layer,
              "max_seconds": args.max_seconds}
    try:
        meta = run(args.run_id, args.pairs, args.workers, args.allow_dirty, budget=budget)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"exit: {meta['exit_reason']}")
    return 0 if meta["exit_reason"] == "completed" else 1


if __name__ == "__main__":
    # Run the imported module's main, so workers pickle arc.realplay.decisions's functions.
    import importlib
    sys.exit(importlib.import_module("arc.realplay.decisions").main())

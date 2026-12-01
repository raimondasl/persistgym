"""Checks of the option C solver (``docs/g50t-causal-design.md``, option C: "The bound must be
checked before any number is used").

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I arc/realplay/solver_check.py \\
        --check bound|start|pairs --run-id <id> [--workers 2] [--allow-dirty] [check options]

Everything runs offline inside ``netguard.no_network()``, in the main process and in every
worker (at most ``MAX_WORKERS`` = 2). Each check is resumable: a restart with the same
``--run-id`` continues from its checkpoints and is refused if its inputs changed.

**K1, the bound** (``--check bound``). On sampled level-1 states, the true remaining length
by a reference search with no bound (``--reference none``, the default; ``relaxed`` uses only
``h1``) within a per-state budget, against S5's bound (strong) and ``h1`` (relaxed), and
against the bounded solver's length and first-action set. The states (K1-a):
- ``walk`` (one state in four): a seeded random walk of 1 to 40 actions from the level-1
  start (weights 3, 3, 3, 3, 2, 1 for ACTION1-5 and RESET, as ``tests/test_solver.py``
  samples). Most are far from the goal, so an unbounded reference rarely settles them;
- ``near`` (three in four): a seeded prefix of the start's shortest solution that leaves at
  most ``NEAR`` (10) of its actions, plus 0 to 3 random actions, so that most states are near
  the goal and an unbounded search within the budget can solve them;
- ``moment``: a seeded sample of the distinct cached moments (guid, s) of the G50T pairs,
  restored by exact replay (SPEC D6).
An action that would clear level 1 is left out of a walk (the solver works on level 1). A
state is *checked* when the reference solves it (then ``h <= L`` is asserted directly), or
when the reference stops on a budget with a proven lower bound ``lb`` (no win shorter than
``lb``) and ``h <= lb`` (then ``h <= lb <= L``). Otherwise it is *skipped*. A *violation* is a
bound above a solved length, a bounded answer (length or first-action set) different from a
solved reference, or a bounded length below a reference's proven lower bound. Summaries count
distinct states (by the solver's key) once.

**K2, the level-1 start** (``--check start``). A breadth-first search from the level-1 start
with no bound, layer by layer, to ``--max-layers`` (17 confirms the 17). It uses the solver's
own transitions, dedup and dominance (S3, S4, S6 with ``bound=False``): a child is dropped
when it is dead, or when an earlier layer holds its fingerprint with a counter no higher;
children with the same fingerprint and counter in one layer are merged, their first-action
sets joined. States are not kept: a layer is stored on disk as action paths in path order
(chunks of ``--chunk``), and a worker rebuilds each state by replaying its path from the
start, sharing prefixes with the previous path. Fingerprints and counters (K2-a: 16 bytes of
the solver's fingerprint, or of a hash of a timer-residual key, and a 16-bit counter) are
partitioned into ``--buckets`` files by their first byte, so the dedup holds one bucket in
memory. The layers' fingerprint sets (the earlier layers' minimum counter per fingerprint)
are kept on disk per bucket. A layer is complete when its marker is written; a restart
continues from the last complete layer and from any finished chunk of the next. The CPU time
and peak memory of the remaining layers are estimated from the finished ones (K2-b).

**K3, the pairs** (``--check pairs``). Re-solves the moments of a list of pairs: the bounded
solver with the decisions run's budget, and the reference (no bound by default) with a longer
budget, and compares them. The default list (``--decisions-run``, K3-a) is every verified pair
whose two optimal sets differ (``overlap`` or ``disjoint``), plus a seeded sample of
``--others`` (10) of the other verified pairs. ``--pairs`` gives a list instead. A moment is
``confirmed`` when the reference solves it with the same length and set, ``length confirmed``
when the reference's lower bound reaches the bounded length (the bounded witness is replayed
by the solver, so the length is then exact, but the set is not checked), and ``partial``
otherwise. Where the decisions run has the moment, its length and set must equal the bounded
re-solve (``decisions_match``).

**Outputs.** Checkpoints and rows under ``results/raw/realplay_decisions/checks/<run_id>/
<check>/`` (gitignored; rows hold identifiers, action labels, lengths and counts only), and
``meta.json``, ``summary.json`` and ``summary.md`` under ``results/realplay_decisions/checks/
<run_id>/<check>/``. Summaries hold no run id or timing, except K2's measured timing, which is
its purpose. The exit status is 1 when a check finds a violation or does not finish.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import statistics
import sys
import time
from collections import OrderedDict
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np

from arc.realplay import decisions as D
from arc.realplay import io, netguard, replay, solver
from common import runmeta

DEFINITIONS_VERSION = "realplay-solver-check-2026-11-30.1"
G50T = solver.GAME_ID
CHECKS = ("bound", "start", "pairs")
MAX_WORKERS = 2
RAW_ROOT = D.RAW_OUT_ROOT / "checks"
OUT_ROOT = D.OUT_ROOT / "checks"
LINES_KEPT = 2
SEED = 20261130
WALK_WEIGHTS = (3, 3, 3, 3, 2, 1)
NEAR = 10

DEFAULTS: dict[str, dict] = {
    "bound": {"k": 200, "moments": 20, "seed": SEED, "reference": "none",
              "max_nodes": 60_000, "max_layer": 20_000,
              "bounded_max_nodes": 200_000, "bounded_max_layer": 20_000},
    "start": {"chunk": 2000, "buckets": 64},
    "pairs": {"others": 10, "seed": SEED, "reference": "none",
              "max_nodes": 1_000_000, "max_layer": 20_000},
}

CONFIRMED, LENGTH_CONFIRMED, PARTIAL = "confirmed", "length confirmed", "partial"
CHECKED_SOLVED, CHECKED_LB, SKIPPED = "checked (solved)", "checked (lower bound)", "skipped"
VIOLATION, NOT_EXACT, WON = "violation", "not replayed exactly", "won root"


class Refused(D.Refused):
    """A run refused before anything is written."""


# ── Small helpers ─────────────────────────────────────────────────────────────


def peak_memory_mb() -> float | None:
    """This process's peak working set (Windows) or max RSS (elsewhere), in MB."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class _PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "a", "b", "c", "d",
                                                    "pagefile", "peak_pagefile")]

            k32 = ctypes.WinDLL("kernel32")
            psapi = ctypes.WinDLL("psapi")
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PMC),
                                                   wintypes.DWORD]
            pmc = _PMC()
            pmc.cb = ctypes.sizeof(pmc)
            if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc),
                                              pmc.cb):
                return None
            return round(pmc.peak_ws / 2 ** 20, 1)
        import resource
        kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(kb / 1024 if sys.platform != "darwin" else kb / 2 ** 20, 1)
    except Exception:  # noqa: BLE001  (a diagnostic only)
        return None


def key_bytes(problem: Any, state: Any) -> tuple[bytes, int]:
    """K2-a: the solver's key as 16 bytes and a counter."""
    fp, c = problem.key(state)
    if isinstance(fp, str) and len(fp) == 32:
        b = bytes.fromhex(fp)
    else:
        b = hashlib.blake2b(repr(fp).encode("utf-8"), digest_size=16).digest()
    if not 0 <= int(c) < 2 ** 16:
        raise ValueError(f"counter {c} outside 16 bits")
    return b, int(c)


REPLACE_ATTEMPTS = 20
REPLACE_FIRST_WAIT_S = 0.05
REPLACE_MAX_WAIT_S = 1.0


def _replace(src: Path, dst: Path, *, attempts: int = REPLACE_ATTEMPTS,
             sleep: Callable[[float], None] = time.sleep) -> None:
    """``os.replace``, retried while Windows refuses it with ``PermissionError``.

    On Windows, another process that holds the target open for a moment (a malware scanner
    or the search indexer reading a file just written) makes the rename fail with "Access is
    denied". The suite hit this under load on 2026-11-30. The wait doubles from 0.05 s up to
    1 s, about 16 s in all, and the last error is raised.
    """
    wait = REPLACE_FIRST_WAIT_S
    for i in range(attempts):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            sleep(wait)
            wait = min(2 * wait, REPLACE_MAX_WAIT_S)


def _write_json(path: Path, obj: Any) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                   encoding="utf-8", newline="\n")
    _replace(tmp, path)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _save_npz(dest: Path, /, **arrays: np.ndarray) -> None:
    tmp = dest.with_name(dest.stem + ".tmp.npz")
    np.savez(tmp, **arrays)
    _replace(tmp, dest)


def _save_npy(path: Path, arr: np.ndarray) -> None:
    tmp = path.with_name(path.stem + ".tmp.npy")
    np.save(tmp, arr)
    _replace(tmp, path)


def _short(res: solver.Result) -> dict:
    return {"status": res.status, "length": res.length,
            "first_actions": list(res.first_actions), "lower_bound": res.lower_bound,
            "reason": res.reason, "nodes": res.nodes}


def _search_kw(budget: dict, prefix: str = "") -> dict:
    return {"max_seconds": None, "max_nodes": budget[prefix + "max_nodes"],
            "max_layer": budget[prefix + "max_layer"]}


def _ref_bound(reference: str) -> bool | str:
    if reference == "none":
        return False
    if reference == "relaxed":
        return "relaxed"
    raise Refused(f"--reference {reference!r}: none or relaxed")


# ── Per-process state for K1 and K3 ───────────────────────────────────────────


class _Proc:
    def __init__(self, settings: dict, guard: netguard.Guard | None) -> None:
        self.settings = settings
        self.guard = guard
        self.lines: OrderedDict = OrderedDict()
        self.moments: dict[tuple[str, int], dict] = {}
        self._start: Any = None

    @property
    def start(self) -> Any:
        if self._start is None:
            self._start = solver.start_state()
        return self._start

    def lines_of(self, guid: str) -> list[dict]:
        if guid in self.lines:
            self.lines.move_to_end(guid)
            return self.lines[guid]
        while len(self.lines) >= LINES_KEPT:
            self.lines.popitem(last=False)
        lines = io.load_lines(G50T, guid)
        io._load_lines_cached.cache_clear()
        self.lines[guid] = lines
        return lines

    def moment(self, guid: str, s: int) -> Any | None:
        """A copy of the replayed state at (guid, s), or None when it did not replay exactly."""
        rep = replay.replay_lines(G50T, guid, self.lines_of(guid), s)
        if not rep.exact:
            return None
        return solver.copy_game(solver.game_of(rep))


_PROC: _Proc | None = None
_GUARD_CM = None


def _proc_init(settings: dict) -> None:
    global _PROC, _GUARD_CM
    _GUARD_CM = netguard.no_network()
    _PROC = _Proc(settings, _GUARD_CM.__enter__())


def _blocked() -> int:
    return len(_PROC.guard.blocked) if _PROC is not None and _PROC.guard is not None else 0


# ── K1: the bound ─────────────────────────────────────────────────────────────


def pair_moments(pairs: Sequence[dict]) -> list[dict]:
    """The distinct cached moments (guid, s) of the G50T pairs, in a fixed order."""
    out: dict[tuple[str, int], dict] = {}
    for p in pairs:
        if p["game_id"] != G50T:
            continue
        for m in p["moments"]:
            key = (m["guid"], int(m["s"]))
            if (key not in out and m["in_public_cache"]
                    and io.recording_path(G50T, m["guid"]).exists()):
                out[key] = {"guid": m["guid"], "s": int(m["s"]), "harness": m["harness"]}
    return [out[k] for k in sorted(out)]


def bound_specs(k: int, n_moments: int, seed: int, witness: Sequence[str],
                moments: Sequence[dict]) -> list[dict]:
    """K1-a: the sampled states, as specs (deterministic for a seed)."""
    rng = random.Random(seed)
    specs: list[dict] = []
    for i in range(k):
        if i % 4 == 0:
            acts = rng.choices(solver.ACTIONS, weights=WALK_WEIGHTS, k=rng.randint(1, 40))
            specs.append({"kind": "walk", "actions": acts})
        else:
            pre = rng.randint(max(0, len(witness) - NEAR), len(witness) - 1)
            tail = rng.choices(solver.ACTIONS, weights=WALK_WEIGHTS, k=rng.randint(0, 3))
            specs.append({"kind": "near", "actions": list(witness[:pre]) + tail})
    for m in rng.sample(list(moments), min(n_moments, len(moments))):
        specs.append({"kind": "moment", **m})
    return [{"index": i, **s} for i, s in enumerate(specs)]


def state_of_actions(start: Any, actions: Sequence[str]) -> tuple[Any, list[str]]:
    """The state after ``actions`` from ``start``, leaving out any action that would clear
    level 1 (K1-a); returns the state and the actions applied."""
    g = solver.copy_game(start)
    applied = []
    for a in actions:
        new, _ = solver.after(g, a)
        if new._score >= 1:
            continue
        g = new
        applied.append(a)
    return g, applied


def check_state(spec: dict) -> dict:
    """One K1 row: the bounds, the reference and the bounded solve at one state."""
    st = _PROC
    budget = st.settings
    row: dict[str, Any] = {"index": spec["index"], "kind": spec["kind"], "violations": []}
    if spec["kind"] == "moment":
        row.update(guid=spec["guid"], s=spec["s"], harness=spec["harness"])
        game = st.moment(spec["guid"], spec["s"])
        if game is None:
            row["verdict"] = NOT_EXACT
            return row
    else:
        game, applied = state_of_actions(st.start, spec["actions"])
        row["actions"] = applied
    if game._score >= 1:
        row["verdict"] = WON
        return row
    fp, c = key_bytes(solver.G50TLevel1(game), game)
    row.update(key=fp.hex(), counter=c, dead=solver.kind_of(game) == solver.DEAD)
    lay = solver.layout_for(game)
    h_strong = solver.bound_value(lay, game, "strong")
    h_relaxed = solver.bound_value(lay, game, "relaxed")
    row.update(h_strong=h_strong, h_relaxed=h_relaxed)
    ref = solver.solve(game, bound=_ref_bound(budget["reference"]), **_search_kw(budget))
    bnd = solver.solve(game, bound=True, **_search_kw(budget, "bounded_"))
    row["reference"] = _short(ref)
    row["bounded"] = _short(bnd)
    v = row["violations"]
    if ref.status == solver.SOLVED:
        if h_strong > ref.length:
            v.append(f"strong bound {h_strong} > length {ref.length}")
        if h_relaxed > ref.length:
            v.append(f"relaxed bound {h_relaxed} > length {ref.length}")
        if bnd.status == solver.SOLVED and (bnd.length, bnd.first_actions) != (
                ref.length, ref.first_actions):
            v.append(f"bounded {bnd.length} {list(bnd.first_actions)} != reference "
                     f"{ref.length} {list(ref.first_actions)}")
        if bnd.status == solver.UNSOLVABLE:
            v.append("bounded search found no solution")
        row["verdict"] = VIOLATION if v else CHECKED_SOLVED
    elif ref.status == solver.TIMEOUT:
        lb = ref.lower_bound
        if bnd.status == solver.SOLVED and bnd.length < lb:
            v.append(f"bounded length {bnd.length} < reference lower bound {lb}")
        if v:
            row["verdict"] = VIOLATION
        else:
            row["verdict"] = CHECKED_LB if max(h_strong, h_relaxed) <= lb else SKIPPED
    else:
        v.append(f"reference {ref.status} ({ref.reason}) from a level-1 state")
        row["verdict"] = VIOLATION
    return row


def _bound_chunk(specs: list[dict]) -> list[tuple[dict, float]]:
    out = []
    for spec in specs:
        b0 = _blocked()
        t0 = time.perf_counter()
        row = check_state(spec)
        row["network_blocked"] = _blocked() - b0
        out.append((row, time.perf_counter() - t0))
    return out


def summarize_bound(rows: Sequence[dict]) -> dict:
    """K1 summary over distinct states (first index per key); deterministic."""
    rows = sorted(rows, key=lambda r: r["index"])
    seen: set[tuple[str, int]] = set()
    distinct = []
    dup = 0
    for r in rows:
        if "key" in r:
            k = (r["key"], r["counter"])
            if k in seen:
                dup += 1
                continue
            seen.add(k)
        distinct.append(r)
    by: dict[str, dict[str, int]] = {}
    gaps: dict[str, int] = {}
    lengths = []
    tight = 0
    for r in distinct:
        by.setdefault(r["kind"], {}).setdefault(r["verdict"], 0)
        by[r["kind"]][r["verdict"]] += 1
        if r["verdict"] == CHECKED_SOLVED:
            L = r["reference"]["length"]
            lengths.append(L)
            gap = L - r["h_strong"]
            gaps[str(gap)] = gaps.get(str(gap), 0) + 1
            tight += gap == 0
    total: dict[str, int] = {}
    for d in by.values():
        for k, n in d.items():
            total[k] = total.get(k, 0) + n
    return {
        "check": "bound", "definitions_version": DEFINITIONS_VERSION,
        "solver_definitions_version": solver.DEFINITIONS_VERSION,
        "n_rows": len(rows), "n_distinct": len(distinct), "n_duplicates": dup,
        "verdicts": dict(sorted(total.items())),
        "by_kind": {k: dict(sorted(v.items())) for k, v in sorted(by.items())},
        "checked": total.get(CHECKED_SOLVED, 0) + total.get(CHECKED_LB, 0),
        "solved_lengths": ({"min": min(lengths), "max": max(lengths),
                            "median": statistics.median(lengths)} if lengths else None),
        "solved_gap_length_minus_strong_bound": dict(sorted(gaps.items(),
                                                            key=lambda x: int(x[0]))),
        "solved_tight": tight,
        "violations": [{"index": r["index"], "kind": r["kind"], "violations": r["violations"]}
                       for r in distinct if r["violations"]],
        "network_blocked": sum(r.get("network_blocked", 0) for r in rows),
    }


def _bound_md(s: dict) -> str:
    out = ["# Solver check K1: the bound", "",
           (f"Distinct states: {s['n_distinct']} ({s['n_duplicates']} duplicates left out). "
           f"Checked: {s['checked']}. Violations: {len(s['violations'])}."), "",
           "| kind | verdict | states |", "|---|---|---:|"]
    for kind, d in s["by_kind"].items():
        for verdict, n in d.items():
            out.append(f"| {kind} | {verdict} | {n} |")
    out += ["", (f"Solved lengths: {s['solved_lengths']}. Bound equal to the length in "
            f"{s['solved_tight']} solved states. Gaps (length minus bound): "
            f"{s['solved_gap_length_minus_strong_bound']}."), ""]
    for v in s["violations"]:
        out.append(f"- state {v['index']} ({v['kind']}): {'; '.join(v['violations'])}")
    return "\n".join(out) + "\n"


# ── K3: the pairs ─────────────────────────────────────────────────────────────


def decisions_rows(run_id: str, raw_root: Path = D.RAW_OUT_ROOT) -> tuple[dict, dict, Path]:
    """The decisions run's rows by pair, its run inputs, and the rows' path."""
    path = raw_root / run_id / "per_pair.jsonl"
    if not path.exists():
        raise Refused(f"--decisions-run {run_id}: {path} not found")
    rows = {r["pair"]: r for r in D._read_rows(path)}
    inputs_path = raw_root / run_id / "run_inputs.json"
    inputs = _read_json(inputs_path) if inputs_path.exists() else {}
    return rows, inputs, path


def select_pairs(rows: dict, others: int, seed: int) -> tuple[list[int], list[int]]:
    """K3-a: verified pairs whose sets differ, and a seeded sample of the other verified."""
    verified = sorted(i for i, r in rows.items() if r.get("verified"))
    differ = [i for i in verified if rows[i].get("relation") in (D.OVERLAP, D.DISJOINT)]
    rest = [i for i in verified if i not in set(differ)]
    sample = sorted(random.Random(seed).sample(rest, min(others, len(rest))))
    return differ, sample


def _moment_check(guid: str, s: int, game: Any, dec: dict | None) -> dict:
    st = _PROC
    key = (guid, s)
    if key not in st.moments:
        b = st.settings
        bnd = solver.solve(game, bound=True, max_seconds=b["bounded_max_seconds"],
                           max_nodes=b["bounded_max_nodes"], max_layer=b["bounded_max_layer"])
        ref = solver.solve(game, bound=_ref_bound(b["reference"]), **_search_kw(b))
        out: dict[str, Any] = {"bounded": _short(bnd), "reference": _short(ref)}
        v: list[str] = []
        if bnd.status != solver.SOLVED:
            out["verdict"] = "bounded not solved"
        elif ref.status == solver.SOLVED:
            if (ref.length, ref.first_actions) == (bnd.length, bnd.first_actions):
                out["verdict"] = CONFIRMED
            else:
                v.append(f"reference {ref.length} {list(ref.first_actions)} != bounded "
                         f"{bnd.length} {list(bnd.first_actions)}")
        elif ref.status == solver.TIMEOUT:
            if ref.lower_bound > bnd.length:
                v.append(f"reference lower bound {ref.lower_bound} > bounded length "
                         f"{bnd.length}")
            else:
                out["verdict"] = (LENGTH_CONFIRMED if ref.lower_bound == bnd.length
                                  else PARTIAL)
        else:
            v.append(f"reference {ref.status} ({ref.reason})")
        if v:
            out["verdict"] = VIOLATION
        out["violations"] = v
        st.moments[key] = out
    out = dict(st.moments[key])
    out["violations"] = list(out["violations"])
    if dec is not None and dec.get("solve") is not None:
        ds = dec["solve"]
        b = out["bounded"]
        out["decisions_match"] = (ds["status"], ds["length"], ds["first_actions"]) == (
            b["status"], b["length"], b["first_actions"])
        if not out["decisions_match"]:
            out["violations"].append(
                f"decisions run {ds['status']} {ds['length']} {ds['first_actions']} != "
                f"bounded re-solve {b['status']} {b['length']} {b['first_actions']}")
            out["verdict"] = VIOLATION
    else:
        out["decisions_match"] = None
    return out


def recheck_pair(index: int, pair: dict, dec_row: dict | None) -> dict:
    """One K3 row: both moments re-solved and compared."""
    row: dict[str, Any] = {"pair": index, "decisions_relation":
                           dec_row.get("relation") if dec_row else None, "moments": []}
    firsts = []
    for j, m in enumerate(pair["moments"]):
        mo: dict[str, Any] = {"guid": m["guid"], "s": int(m["s"]), "harness": m["harness"]}
        dec = dec_row["moments"][j] if dec_row and len(dec_row.get("moments", [])) > j else None
        if dec is not None and (dec["guid"], dec["s"]) != (mo["guid"], mo["s"]):
            raise ValueError(f"pair {index}: decisions row moment {j} is another moment")
        if not m["in_public_cache"] or not io.recording_path(G50T, m["guid"]).exists():
            mo["verdict"] = "not in cache"
        else:
            game = _PROC.moment(m["guid"], mo["s"])
            if game is None:
                mo["verdict"] = NOT_EXACT
            else:
                mo.update(_moment_check(m["guid"], mo["s"], game, dec))
        row["moments"].append(mo)
        b = mo.get("bounded")
        firsts.append(b["first_actions"] if b and b["status"] == solver.SOLVED else None)
    row["relation_bounded"] = D.relation(*firsts)
    confirmed = all(mo.get("verdict") == CONFIRMED for mo in row["moments"])
    row["relation_confirmed"] = row["relation_bounded"] if confirmed else None
    return row


def _pairs_chunk(items: list[tuple[int, dict, dict | None]]) -> list[tuple[dict, float]]:
    out = []
    for index, pair, dec in items:
        b0 = _blocked()
        t0 = time.perf_counter()
        row = recheck_pair(index, pair, dec)
        row["network_blocked"] = _blocked() - b0
        out.append((row, time.perf_counter() - t0))
    return out


def summarize_pairs(rows: Sequence[dict], differ: Sequence[int], sample: Sequence[int]) -> dict:
    rows = sorted(rows, key=lambda r: r["pair"])
    verdicts: dict[str, int] = {}
    distinct: dict[tuple[str, int], dict] = {}
    for r in rows:
        for m in r["moments"]:
            distinct.setdefault((m["guid"], m["s"]), m)
    for m in distinct.values():
        verdicts[m["verdict"]] = verdicts.get(m["verdict"], 0) + 1
    lbs = [m["reference"]["lower_bound"] for m in distinct.values()
           if m.get("reference") and m["reference"]["status"] == solver.TIMEOUT]
    viol = [{"pair": r["pair"], "guid": m["guid"], "s": m["s"], "violations": m["violations"]}
            for r in rows for m in r["moments"] if m.get("violations")]
    return {
        "check": "pairs", "definitions_version": DEFINITIONS_VERSION,
        "solver_definitions_version": solver.DEFINITIONS_VERSION,
        "pairs": [r["pair"] for r in rows], "differ": list(differ), "sample": list(sample),
        "n_moments_distinct": len(distinct),
        "moment_verdicts": dict(sorted(verdicts.items())),
        "reference_lower_bounds_at_timeouts": ({"min": min(lbs), "max": max(lbs),
                                                "median": statistics.median(lbs)}
                                               if lbs else None),
        "pairs_relation_confirmed": sum(r["relation_confirmed"] is not None for r in rows),
        "decisions_match": {"true": sum(m.get("decisions_match") is True
                                        for r in rows for m in r["moments"]),
                            "false": sum(m.get("decisions_match") is False
                                         for r in rows for m in r["moments"])},
        "per_pair": [{"pair": r["pair"], "decisions_relation": r["decisions_relation"],
                      "relation_bounded": r["relation_bounded"],
                      "relation_confirmed": r["relation_confirmed"],
                      "verdicts": [m["verdict"] for m in r["moments"]]} for r in rows],
        "violations": viol,
        "network_blocked": sum(r.get("network_blocked", 0) for r in rows),
    }


def _pairs_md(s: dict) -> str:
    out = ["# Solver check K3: the pairs", "",
           (f"Pairs: {len(s['pairs'])} (differing sets: {len(s['differ'])}, sample of the "
           f"others: {len(s['sample'])}). Distinct moments: {s['n_moments_distinct']}. "
           f"Violations: {len(s['violations'])}."), "",
           "| verdict | moments |", "|---|---:|"]
    out += [f"| {k} | {n} |" for k, n in s["moment_verdicts"].items()]
    out += ["", (f"Reference lower bounds where it stopped: "
            f"{s['reference_lower_bounds_at_timeouts']}. Decisions run agrees: "
            f"{s['decisions_match']}."), "",
            "| pair | decisions | bounded | confirmed | moments |", "|---:|---|---|---|---|"]
    for p in s["per_pair"]:
        out.append(f"| {p['pair']} | {p['decisions_relation']} | {p['relation_bounded']} | "
                   f"{p['relation_confirmed']} | {', '.join(p['verdicts'])} |")
    for v in s["violations"]:
        out.append(f"- pair {v['pair']} {v['guid'][:8]}@{v['s']}: {'; '.join(v['violations'])}")
    return "\n".join(out) + "\n"


# ── K2: the external breadth-first search ────────────────────────────────────

REC = np.dtype([("fp", "S16"), ("c", "<u2"), ("g", "<u8"), ("m", "u1")])
SEEN = np.dtype([("fp", "S16"), ("c", "<u2")])


def g50t_start_problem() -> tuple[Any, Any]:
    """The K2 problem and root: G50T's level 1 from the level-1 start (``bound=False``, so
    the problem's bound is never read)."""
    start = solver.start_state()
    return solver.G50TLevel1(solver.copy_game(start), "relaxed"), solver.fast_copy(start)


class _BFSWorker:
    def __init__(self, factory: Callable[[], tuple[Any, Any]]) -> None:
        self.problem, self.root = factory()
        self.actions = tuple(self.problem.actions)
        self.reset_key: tuple[bytes, int] | None = None
        if "RESET" in self.actions:
            child, kind = self.problem.step(self.root, "RESET")
            if kind == solver.LIVE:
                self.reset_child = child
                self.reset_key = key_bytes(self.problem, child)

    def key(self, state: Any, label: str) -> tuple[bytes, int]:
        if label == "RESET" and self.reset_key is not None:
            return self.reset_key           # RESET always gives the same shared start
        return key_bytes(self.problem, state)


_BFS: _BFSWorker | None = None


def _bfs_init(factory: Callable[[], tuple[Any, Any]], guard: bool = True) -> None:
    global _BFS, _GUARD_CM
    if guard:
        _GUARD_CM = netguard.no_network()
        _GUARD_CM.__enter__()
    _BFS = _BFSWorker(factory)


def _layer_dir(root: Path, d: int) -> Path:
    return root / f"L{d:02d}"


def expand_chunk(task: tuple[str, int, int, bool]) -> dict:
    """Expand chunk ``i`` of layer ``depth``: write the children (unless ``write``is False)
    and return the chunk's statistics. Runs in a worker (or in-process for 1 worker)."""
    root_s, depth, i, write = task
    root = Path(root_s)
    w = _BFS
    t_cpu, t_wall = time.process_time(), time.perf_counter()
    data = np.load(_layer_dir(root, depth) / "nodes" / f"n{i:06d}.npz")
    paths, masks = data["path"], data["mask"]
    actions = w.actions
    stack = [w.root]
    prev = None
    parent, action, cmask, fps, cs = [], [], [], [], []
    wins = 0
    witness = None
    dead = transitions = 0
    for j in range(len(masks)):
        p = paths[j]
        if prev is None:
            k = 0
        else:
            diff = np.nonzero(p != prev)[0]
            k = int(diff[0]) if len(diff) else depth
        del stack[k + 1:]
        for t in range(k, depth):
            st, kind = w.problem.step(stack[-1], actions[p[t]])
            if kind != solver.LIVE:
                raise RuntimeError(f"path {list(p)} passes a {kind} state at {t + 1}")
            stack.append(st)
        state = stack[-1]
        base = int(masks[j])
        for a, label in enumerate(actions):
            transitions += 1
            child, kind = w.problem.step(state, label)
            m = base if depth > 0 else (1 << a)
            if kind == solver.WIN:
                wins |= m
                if witness is None:
                    witness = [actions[x] for x in p] + [label]
                continue
            if kind == solver.DEAD:
                dead += 1
                continue
            if not write:
                continue
            fp, c = w.key(child, label)
            parent.append(j)
            action.append(a)
            cmask.append(m)
            fps.append(fp)
            cs.append(c)
        prev = p
    out_dir = _layer_dir(root, depth + 1) / "work" / "raw"
    n_children = len(parent)
    _save_npz(out_dir / f"r{i:06d}.npz", parent=np.array(parent, dtype="<u4"),
              action=np.array(action, dtype="u1"), mask=np.array(cmask, dtype="u1"),
              fp=np.array(fps, dtype="S16"), c=np.array(cs, dtype="<u2"))
    stats = {"chunk": i, "parents": len(masks), "transitions": transitions,
             "dead": dead, "children": n_children, "children_written": write,
             "wins": wins, "witness": witness,
             "cpu_s": round(time.process_time() - t_cpu, 4),
             "wall_s": round(time.perf_counter() - t_wall, 4),
             "peak_mb": peak_memory_mb()}
    _write_json(out_dir / f"r{i:06d}.json", stats)
    return stats


class _NodeWriter:
    """Streams a layer's nodes into fixed-size chunk files, in order."""

    def __init__(self, folder: Path, depth: int, chunk: int) -> None:
        self.folder, self.depth, self.chunk = folder, depth, chunk
        folder.mkdir(parents=True, exist_ok=True)
        self.paths: list[np.ndarray] = []
        self.masks: list[np.ndarray] = []
        self.n_buf = 0
        self.n_files = 0
        self.n_nodes = 0
        self.bytes = 0

    def add(self, paths: np.ndarray, masks: np.ndarray) -> None:
        self.paths.append(paths)
        self.masks.append(masks)
        self.n_buf += len(masks)
        while self.n_buf >= self.chunk:
            self._flush(self.chunk)

    def _flush(self, n: int) -> None:
        P = np.concatenate(self.paths) if self.paths else np.zeros((0, self.depth), "u1")
        M = np.concatenate(self.masks) if self.masks else np.zeros(0, "u1")
        path = self.folder / f"n{self.n_files:06d}.npz"
        _save_npz(path, path=P[:n], mask=M[:n])
        self.bytes += path.stat().st_size
        self.n_files += 1
        self.n_nodes += n
        self.paths, self.masks = [P[n:]], [M[n:]]
        self.n_buf = len(M) - n

    def close(self) -> None:
        if self.n_buf:
            self._flush(self.n_buf)


def _seen_path(root: Path, d: int, k: int) -> Path:
    return _layer_dir(root, d) / "seen" / f"b{k:03d}.npy"


def _bucket_of(fp: np.ndarray, buckets: int) -> np.ndarray:
    first = np.frombuffer(fp.tobytes(), dtype="u1")[::16] if len(fp) else np.zeros(0, "u1")
    return (first.astype(np.int64) * buckets) // 256


def dedup_bucket(recs: np.ndarray, seen: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict,
                                                               np.ndarray]:
    """S3 on one bucket: merge equal (fingerprint, counter) children (first in path order is
    kept, masks joined), then drop those an earlier layer dominates (same fingerprint, counter
    no higher). Returns the kept global indexes, their masks, counts, and the new seen set
    (minimum counter per fingerprint over the earlier layers and the kept children)."""
    n = len(recs)
    if n == 0:
        return np.zeros(0, "<u8"), np.zeros(0, "u1"), {"merged": 0, "dominated": 0}, seen
    order = np.lexsort((recs["g"], recs["c"], recs["fp"]))
    r = recs[order]
    new = np.ones(n, dtype=bool)
    new[1:] = (r["fp"][1:] != r["fp"][:-1]) | (r["c"][1:] != r["c"][:-1])
    starts = np.nonzero(new)[0]
    gmask = np.bitwise_or.reduceat(r["m"], starts)
    rep = r[starts]
    if len(seen):
        pos = np.minimum(np.searchsorted(seen["fp"], rep["fp"]), len(seen) - 1)
        dominated = (seen["fp"][pos] == rep["fp"]) & (seen["c"][pos] <= rep["c"])
    else:
        dominated = np.zeros(len(rep), dtype=bool)
    keep = ~dominated
    kept = rep[keep]
    first = np.ones(len(kept), dtype=bool)
    first[1:] = kept["fp"][1:] != kept["fp"][:-1]
    add = np.empty(int(first.sum()), dtype=SEEN)
    add["fp"], add["c"] = kept["fp"][first], kept["c"][first]
    both = np.concatenate([seen, add])
    o = np.lexsort((both["c"], both["fp"]))
    both = both[o]
    u = np.ones(len(both), dtype=bool)
    u[1:] = both["fp"][1:] != both["fp"][:-1]
    counts = {"merged": int(n - len(starts)), "dominated": int(dominated.sum())}
    return kept["g"], gmask[keep], counts, both[u]


def _chunk_stats(work: Path, n_chunks: int) -> list[dict]:
    return [_read_json(work / "raw" / f"r{i:06d}.json") for i in range(n_chunks)]


def _n_chunks(root: Path, d: int) -> int:
    return len(list((_layer_dir(root, d) / "nodes").glob("n*.npz")))


def _init_root_layer(root: Path, buckets: int, worker: _BFSWorker) -> None:
    L0 = _layer_dir(root, 0)
    (L0 / "nodes").mkdir(parents=True, exist_ok=True)
    (L0 / "seen").mkdir(parents=True, exist_ok=True)
    _save_npz(L0 / "nodes" / "n000000.npz", path=np.zeros((1, 0), "u1"),
              mask=np.zeros(1, "u1"))
    fp, c = key_bytes(worker.problem, worker.root)
    rec = np.array([(fp, c)], dtype=SEEN)
    for k in range(buckets):
        part = rec[_bucket_of(rec["fp"], buckets) == k]
        _save_npy(_seen_path(root, 0, k), part)
    _write_json(L0 / "complete.json", {"depth": 0, "nodes": 1})


def start_bfs(raw: Path, *, max_layers: int, chunk: int, buckets: int, workers: int,
              factory: Callable[[], tuple[Any, Any]] = g50t_start_problem,
              log: Callable[[str], None] = print, guard: bool = True) -> dict:
    """K2: the layered external BFS; resumable. Returns the progress record."""
    if not 1 <= buckets <= 256 or 256 % buckets:
        raise Refused(f"--buckets {buckets}: a power of two from 1 to 256")
    root = raw / "bfs"
    root.mkdir(parents=True, exist_ok=True)
    prog_path = raw / "progress.json"
    prog = _read_json(prog_path) if prog_path.exists() else {"layers": [], "result": None}
    _bfs_init(factory, guard=False)
    w = _BFS
    if not (_layer_dir(root, 0) / "complete.json").exists():
        _init_root_layer(root, buckets, w)
    if w.problem.is_won(w.root):
        prog["result"] = {"status": "solved", "length": 0, "first_actions": [],
                          "witness": []}
    pool = (ProcessPoolExecutor(max_workers=workers, initializer=_bfs_init,
                                initargs=(factory, guard)) if workers > 1 else None)
    try:
        while True:
            res = prog["result"]
            if res is not None and (res["status"] in ("solved", "unsolvable")
                                    or res["depth"] >= max_layers):
                break
            d = len(prog["layers"])           # layers 1..d are complete; expand layer d
            if d >= max_layers:
                prog["result"] = {"status": "reached", "depth": d, "lower_bound": d + 1}
                break
            out = _build_layer(root, d, max_layers, chunk, buckets, pool, w, log)
            if out["complete"]:
                prog["layers"].append(out["layer"])
            else:
                prog["final_expansion"] = out["layer"]
            prog["result"] = out["result"]
            _write_json(prog_path, prog)
    finally:
        if pool is not None:
            pool.shutdown()
    _write_json(prog_path, prog)
    return prog


def _build_layer(root: Path, d: int, max_layers: int, chunk: int, buckets: int,
                 pool: ProcessPoolExecutor | None, w: _BFSWorker,
                 log: Callable[[str], None]) -> dict:
    """Expand layer d into layer d + 1 (phases: expand, partition, dedup, build).

    Returns ``{"complete": bool, "layer": stats, "result": None or a final result}``;
    ``complete`` means layer d + 1's nodes are on disk."""
    nxt = _layer_dir(root, d + 1)
    work = nxt / "work"
    if (nxt / "complete.json").exists():         # finished before a restart
        layer = _read_json(nxt / "complete.json")
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(_layer_dir(root, d), ignore_errors=True)
        return {"complete": True, "layer": layer,
                "result": {"status": "unsolvable", "depth": d + 1} if not layer["nodes"]
                else None}
    (work / "raw").mkdir(parents=True, exist_ok=True)
    write = d + 1 < max_layers
    n_chunks = _n_chunks(root, d)
    t0 = time.perf_counter()
    todo = []
    for i in range(n_chunks):
        sp = work / "raw" / f"r{i:06d}.json"
        if sp.exists() and (_read_json(sp)["children_written"] or not write):
            continue
        todo.append((str(root), d, i, write))
    if pool is None:
        for task in todo:
            expand_chunk(task)
    else:
        futures = [pool.submit(expand_chunk, t) for t in todo]
        for done_n, fut in enumerate(as_completed(futures), 1):
            fut.result()
            if done_n % 200 == 0:
                log(f"    layer {d + 1}: {done_n}/{len(todo)} chunks")
    wall_expand = time.perf_counter() - t0
    stats = _chunk_stats(work, n_chunks)
    layer = {"depth": d + 1, "parents": sum(s["parents"] for s in stats),
             "transitions": sum(s["transitions"] for s in stats),
             "dead": sum(s["dead"] for s in stats),
             "children": sum(s["children"] for s in stats),
             "cpu_expand_s": round(sum(s["cpu_s"] for s in stats), 2),
             "wall_expand_s": round(wall_expand, 2),
             "worker_peak_mb": max((s["peak_mb"] or 0) for s in stats) if stats else None,
             "chunks_resumed": n_chunks - len(todo)}
    wins = 0
    witness = None
    for s in stats:
        wins |= s["wins"]
        if witness is None and s["witness"] is not None:
            witness = s["witness"]
    if wins:
        first = [a for b, a in enumerate(w.actions) if wins >> b & 1]
        layer.update(nodes=None, wins=True)
        log(f"  layer {d + 1}: win, first actions {first}")
        return {"complete": False, "layer": layer,
                "result": {"status": "solved", "length": d + 1, "first_actions": first,
                           "witness": witness}}
    if not write:
        layer.update(nodes=None, wins=False)
        log(f"  layer {d + 1}: no win (children not kept at the last layer)")
        return {"complete": False, "layer": layer,
                "result": {"status": "reached", "depth": d + 1, "lower_bound": d + 2}}
    # partition
    t1 = time.perf_counter()
    offsets = np.cumsum([0] + [s["children"] for s in stats])
    total = int(offsets[-1])
    bdir = work / "buckets"
    if not (work / "partitioned").exists():
        bdir.mkdir(exist_ok=True)
        fhs = [(bdir / f"b{k:03d}.bin").open("wb") for k in range(buckets)]
        try:
            for i in range(n_chunks):
                z = np.load(work / "raw" / f"r{i:06d}.npz")
                n = len(z["mask"])
                rec = np.empty(n, dtype=REC)
                rec["fp"], rec["c"], rec["m"] = z["fp"], z["c"], z["mask"]
                rec["g"] = np.arange(int(offsets[i]), int(offsets[i]) + n, dtype="<u8")
                b = _bucket_of(rec["fp"], buckets)
                for k in np.unique(b):
                    rec[b == k].tofile(fhs[int(k)])
        finally:
            for fh in fhs:
                fh.close()
        (work / "partitioned").write_text("ok\n", encoding="utf-8", newline="\n")
    t2 = time.perf_counter()
    # dedup
    keep_path = work / "keep.u8"
    if not keep_path.exists():
        with keep_path.open("wb") as fh:
            fh.truncate(max(total, 1))
    keep = np.memmap(keep_path, dtype="u1", mode="r+", shape=(max(total, 1),))
    (nxt / "seen").mkdir(parents=True, exist_ok=True)
    merged = dominated = 0
    bucket_max = 0
    for k in range(buckets):
        done = work / f"b{k:03d}.done.json"
        if done.exists():
            c = _read_json(done)
        else:
            recs = np.fromfile(bdir / f"b{k:03d}.bin", dtype=REC)
            seen = np.load(_seen_path(root, d, k))
            g, m, c, new_seen = dedup_bucket(recs, seen)
            keep[g] = m
            keep.flush()
            _save_npy(_seen_path(root, d + 1, k), new_seen)
            c["records"] = len(recs)
            _write_json(done, c)
            del recs, seen, g, m, new_seen
        merged += c["merged"]
        dominated += c["dominated"]
        bucket_max = max(bucket_max, c["records"])
    t3 = time.perf_counter()
    # build
    if (nxt / "nodes").exists():
        shutil.rmtree(nxt / "nodes")
    wr = _NodeWriter(nxt / "nodes", d + 1, chunk)
    prev_nodes = _layer_dir(root, d) / "nodes"
    for i in range(n_chunks):
        sl = np.asarray(keep[offsets[i]:offsets[i + 1]])
        sel = np.nonzero(sl)[0]
        if not len(sel):
            continue
        z = np.load(work / "raw" / f"r{i:06d}.npz")
        pp = np.load(prev_nodes / f"n{i:06d}.npz")["path"]
        par = z["parent"][sel]
        paths = np.concatenate([pp[par], z["action"][sel][:, None]], axis=1).astype("u1")
        wr.add(paths, sl[sel])
    wr.close()
    del keep
    t4 = time.perf_counter()
    layer.update(nodes=wr.n_nodes, merged=merged, dominated=dominated, wins=False,
                 wall_partition_s=round(t2 - t1, 2), wall_dedup_s=round(t3 - t2, 2),
                 wall_build_s=round(t4 - t3, 2), bucket_max_records=bucket_max,
                 nodes_bytes=wr.bytes, main_peak_mb=peak_memory_mb(),
                 seen_bytes=sum(q.stat().st_size for q in (nxt / "seen").glob("*.npy")))
    _write_json(nxt / "complete.json", layer)
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(_layer_dir(root, d), ignore_errors=True)
    log(f"  layer {d + 1}: {wr.n_nodes} nodes ({layer['children']} children, {merged} "
        f"merged, {dominated} dominated, {layer['dead']} dead), "
        f"cpu {layer['cpu_expand_s']:.0f} s, wall {t4 - t0:.0f} s")
    if wr.n_nodes == 0:
        return {"complete": True, "layer": layer,
                "result": {"status": "unsolvable", "depth": d + 1}}
    return {"complete": True, "layer": layer, "result": None}


def estimate(layers: Sequence[dict], target: int, workers: int, buckets: int) -> dict | None:
    """K2-b: the remaining layers' cost, projected from the finished ones.

    Growth: the ratio of kept nodes per layer, as the geometric mean of the last three
    ratios (low and high: their minimum and maximum). CPU: the last expansion's CPU seconds
    per parent node, times the projected nodes of every layer still to expand (up to
    ``target - 1``). Memory: the dedup of the last layer holds one bucket of children (27
    bytes each, about 4 times that with the sort) and the bucket's seen set; workers hold
    only a path of states (their measured peak). Disk: the node paths of the deepest layer
    plus its children's records twice (raw and partitioned).
    """
    full = [x for x in layers if x.get("nodes")]
    if len(full) < 2:
        return None
    nodes = [1] + [x["nodes"] for x in full]
    ratios = [nodes[i + 1] / nodes[i] for i in range(len(nodes) - 1) if nodes[i]]
    last = ratios[-3:]
    r_mid = math.exp(sum(math.log(x) for x in last) / len(last))
    D_ = full[-1]["depth"]
    per_node = full[-1]["cpu_expand_s"] / max(full[-1]["parents"], 1)
    child_per_node = full[-1]["children"] / max(full[-1]["parents"], 1)
    dedup_per_child = ((full[-1].get("wall_partition_s", 0) + full[-1].get("wall_dedup_s", 0)
                        + full[-1].get("wall_build_s", 0)) / max(full[-1]["children"], 1))
    out: dict[str, Any] = {"from_depth": D_, "target": target, "growth_last3": last,
                           "cpu_s_per_node": round(per_node, 5),
                           "children_per_node": round(child_per_node, 3)}
    for name, r in (("low", min(last)), ("mid", r_mid), ("high", max(last))):
        proj = {d: full[-1]["nodes"] * r ** (d - D_) for d in range(D_, target)}
        expand_nodes = sum(proj.values())
        cpu = expand_nodes * per_node
        children_last = proj[target - 1] * child_per_node if target - 1 in proj else 0
        children_prev = (proj[target - 2] * child_per_node if target - 2 in proj
                         else full[-1]["children"])
        seen_total = sum(nodes) + sum(v for d, v in proj.items() if d > D_)
        bucket = children_prev / buckets
        out[name] = {
            "growth": round(r, 3),
            "nodes_at_depth": {str(d): int(v) for d, v in proj.items()},
            "nodes_to_expand": int(expand_nodes),
            "cpu_hours": round(cpu / 3600, 1),
            "wall_hours_on_workers": round(cpu / 3600 / workers, 1),
            "dedup_hours": round(children_prev * dedup_per_child / 3600, 1),
            "main_dedup_mb": round((bucket * REC.itemsize * 4
                                    + seen_total / buckets * SEEN.itemsize * 3) / 2 ** 20, 0),
            "disk_gb": round((proj.get(target - 1, 0) * target
                              + children_prev * (24 + REC.itemsize)) / 1e9, 1),
            "children_last_layer": int(children_last),
        }
    return out


def _start_md(s: dict) -> str:
    out = ["# Solver check K2: the level-1 start, no bound", "",
           f"Result: {s['result']}. Bounded solver: {s['bounded']}. Agrees: {s['agrees']}.", "",
           ("| depth | nodes | children | merged | dominated | dead | cpu s | wall s | "
           "main MB | worker MB |"), "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for x in s["layers"]:
        wall = sum(x.get(k, 0) or 0 for k in ("wall_expand_s", "wall_partition_s",
                                              "wall_dedup_s", "wall_build_s"))
        out.append(f"| {x['depth']} | {x.get('nodes')} | {x['children']} | "
                   f"{x.get('merged', '')} | {x.get('dominated', '')} | {x['dead']} | "
                   f"{x['cpu_expand_s']:.0f} | {wall:.0f} | {x.get('main_peak_mb', '')} | "
                   f"{x.get('worker_peak_mb')} |")
    f = s.get("final_expansion")
    if f:
        out += ["", (f"Last expansion (to depth {f['depth']}, children not kept): "
                f"{f['parents']} parents, {f['transitions']} transitions, win: {f['wins']}, "
                f"cpu {f['cpu_expand_s']:.0f} s, wall {f['wall_expand_s']:.0f} s.")]
    e = s.get("estimate")
    if e:
        out += ["", (f"Estimate to depth {e['target']} from depth {e['from_depth']} "
                f"(growth over the last three layers {e['growth_last3']}):"), "",
                ("| case | growth | nodes to expand | CPU hours | wall hours | dedup hours | "
                "main MB | disk GB |"), "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for name in ("low", "mid", "high"):
            c = e[name]
            out.append(f"| {name} | {c['growth']} | {c['nodes_to_expand']} | {c['cpu_hours']}"
                       f" | {c['wall_hours_on_workers']} | {c['dedup_hours']} | "
                       f"{c['main_dedup_mb']} | {c['disk_gb']} |")
    return "\n".join(out) + "\n"


# ── Runs ──────────────────────────────────────────────────────────────────────


def _files_sha(paths: Sequence[Path]) -> dict[str, str]:
    return {D._rel(q): io.sha256_file(q) for q in sorted(set(paths), key=D._rel)}


def _game_files() -> list[Path]:
    name, _, version = G50T.partition("-")
    folder = io.games_dir() / name / version
    return sorted(q for q in folder.glob("*") if q.is_file()) if folder.is_dir() else []


def run(check: str, run_id: str, *, workers: int = 1, allow_dirty: bool = False,
        settings: dict | None = None, max_layers: int = 17, pairs_text: str | None = None,
        decisions_run: str | None = None, out_root: Path = OUT_ROOT,
        raw_root: Path = RAW_ROOT, decisions_raw_root: Path = D.RAW_OUT_ROOT,
        pairs_path: Path = io.PAIRS_PATH, git: dict | None = None,
        factory: Callable[[], tuple[Any, Any]] = g50t_start_problem, log=print) -> dict:
    """Run one check; returns meta.json's content. Raises ``Refused`` before writing."""
    global _PROC
    if check not in CHECKS:
        raise Refused(f"--check {check!r}: one of {', '.join(CHECKS)}")
    if not D._RUN_ID.match(run_id):
        raise Refused(f"--run-id {run_id!r}: use letters, digits, '.', '_' and '-'")
    if not 1 <= workers <= MAX_WORKERS:
        raise Refused(f"--workers {workers}: 1 to {MAX_WORKERS}")
    settings = {**DEFAULTS[check], **(settings or {})}
    if "reference" in settings:
        _ref_bound(settings["reference"])
    git = D.git_info() if git is None else git
    if git["git_dirty"] and not allow_dirty:
        raise Refused("the tree is dirty (git status lists changes outside "
                      f"results/{D.EXPERIMENT}/); commit first or pass --allow-dirty")
    started = runmeta.utc_now()
    t_start = time.perf_counter()
    raw = raw_root / run_id / check
    out = out_root / run_id / check
    extra: dict[str, Any] = {}

    with netguard.no_network() as guard:
        inputs = _files_sha(_game_files()) if factory is g50t_start_problem else {}
        work_items: list = []
        if check == "bound":
            pairs = io.load_pairs(pairs_path)["pairs"]
            witness = list(solver.start_length().witness) if _game_files() else []
            moments = pair_moments(pairs)
            specs = bound_specs(settings["k"], settings["moments"], settings["seed"], witness,
                                moments)
            used = {m["guid"] for m in specs if m["kind"] == "moment"}
            inputs |= _files_sha([io.recording_path(G50T, g) for g in used])
            inputs[pairs_path.name] = io.sha256_file(pairs_path)
            extra = {"start_witness": witness, "n_states": len(specs),
                     "n_pair_moments": len(moments)}
            work_items = specs
        elif check == "pairs":
            all_pairs = io.load_pairs(pairs_path)["pairs"]
            dec_rows: dict = {}
            dec_inputs: dict = {}
            if decisions_run is not None:
                dec_rows, dec_inputs, dpath = decisions_rows(decisions_run, decisions_raw_root)
                inputs["decisions/" + decisions_run] = io.sha256_file(dpath)
            if pairs_text is not None:
                try:
                    selection = D.parse_pairs(pairs_text, all_pairs)
                except ValueError as exc:
                    raise Refused(str(exc)) from exc
                differ, sample = [i for i in selection if dec_rows.get(i, {}).get(
                    "relation") in (D.OVERLAP, D.DISJOINT)], []
            elif decisions_run is not None:
                differ, sample = select_pairs(dec_rows, settings["others"], settings["seed"])
                selection = sorted(set(differ) | set(sample))
            else:
                raise Refused("--check pairs needs --decisions-run or --pairs")
            if not selection:
                raise Refused("no pairs selected")
            budget = dec_inputs.get("budget") or D.DEFAULT_BUDGET
            settings = {**settings, "bounded_max_nodes": budget["max_nodes"],
                        "bounded_max_layer": budget["max_layer"],
                        "bounded_max_seconds": budget.get("max_seconds")}
            guids = {m["guid"] for i in selection for m in all_pairs[i]["moments"]}
            inputs |= _files_sha([q for q in (io.recording_path(G50T, g) for g in guids)
                                  if q.exists()])
            inputs[pairs_path.name] = io.sha256_file(pairs_path)
            extra = {"decisions_run": decisions_run, "pairs": D._ranges(selection),
                     "differ": differ, "sample": sample}
            work_items = [(i, all_pairs[i], dec_rows.get(i)) for i in selection]
        fingerprint = {
            "check": check, "definitions_version": DEFINITIONS_VERSION,
            "solver_definitions_version": solver.DEFINITIONS_VERSION, "settings": settings,
            "code_sha256": D.code_sha256(), "inputs_sha256": D._sha_text(inputs),
            "git_commit": git["git_commit"], "versions": D.versions(),
            "factory": getattr(factory, "__qualname__", repr(factory)),
            **{k: v for k, v in extra.items() if k != "n_pair_moments"},
        }
        raw.mkdir(parents=True, exist_ok=True)
        fp_path = raw / "run_inputs.json"
        if fp_path.exists():
            old = _read_json(fp_path)
            new = json.loads(D._json(fingerprint))
            if old != new:
                diff = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
                raise Refused(f"run {run_id} ({check}) exists with other inputs "
                              f"({', '.join(diff)}); use a new --run-id")
        else:
            _write_json(fp_path, fingerprint)

        exit_reason = "completed"
        summary: dict | None = None
        worker_blocked = 0
        n_new = 0
        try:
            if check == "start":
                prog = start_bfs(raw, max_layers=max_layers, chunk=settings["chunk"],
                                 buckets=settings["buckets"], workers=workers,
                                 factory=factory, log=log)
                summary = _start_summary(prog, max_layers, workers, settings, factory)
            else:
                summary, worker_blocked, n_new = _rows_check(check, raw, work_items, settings,
                                                             workers, guard, extra, log)
        except KeyboardInterrupt:
            exit_reason = "interrupted"
        except BaseException as exc:
            exit_reason = f"error: {type(exc).__name__}: {exc}"
            raise
        finally:
            blocked = list(guard.blocked)
            out.mkdir(parents=True, exist_ok=True)
            if summary is not None:
                if summary.get("violations"):
                    exit_reason = "completed, violations found"
                elif check == "start" and not summary.get("agrees"):
                    exit_reason = ("completed, depth reached" if summary["result"]["status"]
                                   == "reached" else "completed, disagrees")
                if blocked or worker_blocked:
                    exit_reason += ", network attempts blocked"
                _write_json(out / "summary.json", summary)
                md = {"bound": _bound_md, "pairs": _pairs_md, "start": _start_md}[check]
                (out / "summary.md").write_text(md(summary), encoding="utf-8", newline="\n")
            inv_path = raw / "invocations.jsonl"
            invocations = D._read_rows(inv_path)
            this = {"started_utc": started, "finished_utc": runmeta.utc_now(),
                    "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                    "allow_dirty": allow_dirty, "workers": workers, "n_rows_new": n_new,
                    "max_layers": max_layers if check == "start" else None,
                    "wall_s": round(time.perf_counter() - t_start, 1),
                    "main_peak_mb": peak_memory_mb(), "exit_reason": exit_reason}
            with inv_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(D._json(this) + "\n")
            invocations.append(this)
            meta = {
                "experiment": D.EXPERIMENT + "/checks", "check": check, "run_id": run_id,
                "definitions_version": DEFINITIONS_VERSION,
                "solver_definitions_version": solver.DEFINITIONS_VERSION,
                "prereg_version": runmeta.prereg_version(io.REPO),
                "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                "allow_dirty": allow_dirty, "versions": fingerprint["versions"],
                "code_sha256": fingerprint["code_sha256"], "settings": settings,
                "inputs_root": "PERSISTGYM_RAW_DIR", "inputs_sha256": inputs,
                "network_guard": {"active": True, "main_blocked": len(blocked),
                                  "workers_blocked": worker_blocked},
                "raw": f"results/raw/{D.EXPERIMENT}/checks/{run_id}/{check}/",
                "started_utc": invocations[0]["started_utc"],
                "finished_utc": this["finished_utc"], "exit_reason": exit_reason,
                "n_invocations": len(invocations), "invocations": invocations,
                **{k: v for k, v in extra.items() if k != "start_witness"},
            }
            _write_json(out / "meta.json", meta)
            _PROC = None
    return meta


def _start_summary(prog: dict, max_layers: int, workers: int, settings: dict,
                   factory: Callable) -> dict:
    problem, root = factory()
    if factory is g50t_start_problem:
        bnd = solver.start_length()
    else:
        bnd = solver.search(problem, root, max_seconds=None, bound=True)
    bounded = {"status": bnd.status, "length": bnd.length,
               "first_actions": list(bnd.first_actions)}
    result = prog["result"]
    # None while the search only reached a depth (no answer yet); then the lower bound must
    # not exceed the bounded length.
    agrees = (result is not None and result["status"] == "solved"
              and (result["length"], result["first_actions"]) == (
                  bounded["length"], bounded["first_actions"]))
    if result is not None and result["status"] == "reached":
        agrees = None if (bounded["length"] is None
                          or result["lower_bound"] <= bounded["length"]) else False
    if result and result["status"] == "solved" and result["witness"] is not None:
        if factory is g50t_start_problem:
            result["witness_replays"] = solver.check_witness(solver.start_state(),
                                                             result["witness"])
        else:
            s = root
            for i, a in enumerate(result["witness"]):
                s, kind = problem.step(s, a)
                last = i == len(result["witness"]) - 1
                if (kind == solver.WIN) != last:
                    break
            else:
                result["witness_replays"] = True
            result.setdefault("witness_replays", False)
        agrees = agrees and result["witness_replays"]
    return {"check": "start", "definitions_version": DEFINITIONS_VERSION,
            "solver_definitions_version": solver.DEFINITIONS_VERSION,
            "max_layers": max_layers, "result": result, "bounded": bounded,
            "agrees": agrees, "layers": prog["layers"],
            "final_expansion": prog.get("final_expansion"),
            "estimate": estimate(prog["layers"], 17 if factory is g50t_start_problem else
                                 max_layers, workers, settings["buckets"]),
            "violations": ([] if agrees is not False or result is None
                           else [f"unbounded {result} != bounded {bounded}"])}


def _rows_check(check: str, raw: Path, items: list, settings: dict, workers: int,
                guard: netguard.Guard, extra: dict, log) -> tuple[dict, int, int]:
    """K1 and K3: rows appended as they finish (resumable), then the summary."""
    global _PROC
    rows_path = raw / "rows.jsonl"
    key = "index" if check == "bound" else "pair"
    ids = [it["index"] if check == "bound" else it[0] for it in items]
    done = {r[key]: r for r in D._read_rows(rows_path) if r[key] in set(ids)}
    todo = [it for it, i in zip(items, ids, strict=True) if i not in done]
    log(f"solver check {check}: {len(ids)} items, {len(done)} done, {len(todo)} to run, "
        f"{workers} worker(s)")
    if check == "bound":           # moments of one recording together
        todo.sort(key=lambda s: (s["kind"] != "moment", s.get("guid", ""), s["index"]))
    size = 4 if check == "bound" else 1       # a K3 pair takes minutes: one per task
    chunks = [todo[i:i + size] for i in range(0, len(todo), size)]
    fn = _bound_chunk if check == "bound" else _pairs_chunk
    blocked = 0
    n_new = 0
    with rows_path.open("a", encoding="utf-8", newline="\n") as rows_fh, \
            (raw / "timing.jsonl").open("a", encoding="utf-8", newline="\n") as time_fh:
        def keep(row: dict, seconds: float) -> None:
            nonlocal blocked, n_new
            row = json.loads(D._json(row))
            rows_fh.write(D._json(row) + "\n")
            rows_fh.flush()
            time_fh.write(D._json({key: row[key], "seconds": round(seconds, 3)}) + "\n")
            time_fh.flush()
            done[row[key]] = row
            blocked += row.get("network_blocked", 0)
            n_new += 1
            verdict = row.get("verdict") or [m.get("verdict") for m in row["moments"]]
            log(f"  {key} {row[key]}: {seconds:.1f} s, {verdict}")

        if workers == 1:
            _PROC = _Proc(settings, guard)
            for c in chunks:
                for row, sec in fn(c):
                    keep(row, sec)
        else:
            with ProcessPoolExecutor(max_workers=workers, initializer=_proc_init,
                                     initargs=(settings,)) as ex:
                futures = [ex.submit(fn, c) for c in chunks]
                for fut in as_completed(futures):
                    for row, sec in fut.result():
                        keep(row, sec)
    rows = [done[i] for i in sorted(ids)]
    tmp = rows_path.with_name("rows.jsonl.tmp")
    tmp.write_text("".join(D._json(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    _replace(tmp, rows_path)
    if check == "bound":
        s = summarize_bound(rows)
        s["n_pair_moments"] = extra["n_pair_moments"]
    else:
        s = summarize_pairs(rows, extra["differ"], extra["sample"])
    s["settings"] = settings
    return s, blocked, n_new


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="arc.realplay.solver_check",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--check", required=True, choices=CHECKS)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--workers", type=int, default=1, help=f"1 to {MAX_WORKERS}")
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--k", type=int, help="K1: random states (default 200)")
    ap.add_argument("--moments", type=int, help="K1: sampled pair moments (default 20)")
    ap.add_argument("--seed", type=int, help=f"K1, K3: seed (default {SEED})")
    ap.add_argument("--reference", choices=("none", "relaxed"),
                    help="K1, K3: the reference search's bound (default none)")
    ap.add_argument("--max-nodes", type=int, help="K1, K3: reference transitions per search")
    ap.add_argument("--max-layer", type=int, help="K1, K3: reference states per layer")
    ap.add_argument("--max-layers", type=int, default=17, help="K2: depth to reach")
    ap.add_argument("--chunk", type=int, help="K2: nodes per chunk (default 2000)")
    ap.add_argument("--buckets", type=int, help="K2: dedup buckets (default 64)")
    ap.add_argument("--decisions-run", default=None, help="K3: the decisions run to check")
    ap.add_argument("--pairs", default=None, help="K3: pair indexes instead of the default")
    ap.add_argument("--others", type=int, help="K3: sampled other pairs (default 10)")
    args = ap.parse_args(argv)
    names = {"bound": ("k", "moments", "seed", "reference", "max_nodes", "max_layer"),
             "start": ("chunk", "buckets"),
             "pairs": ("seed", "reference", "max_nodes", "max_layer", "others")}[args.check]
    settings = {n: getattr(args, n) for n in names if getattr(args, n) is not None}
    try:
        meta = run(args.check, args.run_id, workers=args.workers,
                   allow_dirty=args.allow_dirty, settings=settings,
                   max_layers=args.max_layers, pairs_text=args.pairs,
                   decisions_run=args.decisions_run)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"exit: {meta['exit_reason']}")
    return 0 if meta["exit_reason"] == "completed" else 1


if __name__ == "__main__":
    # Run the imported module's main, so workers pickle arc.realplay.solver_check's functions.
    import importlib
    sys.exit(importlib.import_module("arc.realplay.solver_check").main())

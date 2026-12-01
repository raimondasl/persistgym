"""Option C, second implementation: shortest level-1 length and optimal first actions.

For one G50T moment (``docs/g50t-causal-design.md``, "Option C"), this module finds the
least number of actions that clears level 1, and the set of first actions that start a
shortest sequence. It was written independently of the first implementation (not read), from
the game source in the ``arc_games`` cache (``g50t/5849a774/g50t.py``, cited as ``g50t.py``
L<n>), arcengine's ``base_game.py``, ``arc/realplay/SPEC.md`` and ``arc.realplay.io`` /
``arc.realplay.replay`` (used, not edited).

**B1. Units.** An action is one engine call, one recording line (SPEC D1). A moment ``s`` is
the state after line ``s``, restored by the D6 replay (``replay.replay_to``). ``d(X)`` is the
least number of actions after which ``levels_completed >= 1`` first holds, starting from state
X. The actions are G50T's own, ACTION1..ACTION5 (``g50t.py`` L2793), and RESET. A moment's
**length** is ``d(m)``. Its **action length** for action a is ``1 + d(a(m))``, and its
**first set** is the actions whose action length equals the length.

**B2. RESET.** In level 1, RESET rebuilds the level from its clean copy (arcengine
``handle_reset`` / ``level_reset`` / ``full_reset``, both end in ``set_level(0)``; G50T's
``on_set_level``, L2796-2802, makes a fresh logic object and sets the counter to 0). So RESET
leads to the level start S from any level-1 state; this is checked per moment (the state key
after the moment's RESET must equal S's, ``reset_is_start``). Hence ``d(X) <= 1 + d(S)`` for
every X, and a sequence that uses RESET after its first action has length at least
``2 + d(S)``. The search below a first action a therefore uses ACTION1..5 only, up to ``d(S)``
actions, and when it finds none, ``d(a(m)) = 1 + d(S)`` exactly. ``d(S)`` is found by the
same search from S.

**B3. State key.** Built from the fields the game source declares and mutates (``g50t.py``
L1873-2513, L2780-2849), read explicitly, not by walking the object graph:
- the game: level index, ``_score`` (levels completed), ``_state``, ``_next_level``, the
  pending win and lose flags ``qgzorkgosv`` / ``hctlyapjnq`` (L2784-2785);
- the logic object ``vgwycxsxjz``: the move list since the last rewind ``areahjypvy``, the
  saved list ``uocsatwnyt``, the indicator index ``rlazdofsxb``, the flags ``jvtgoshrhq``,
  ``pohkooyzds``, ``dofntsemri``, and the length of the animation list ``hjvvibklzv``;
- the player ``dzxunlkwxt`` and each ghost of ``rloltuowth`` (with its script): position,
  target, delay counter, teleport flag, death-animation fields, visibility and a hash of its
  7x7 pixels (a ghost is recoloured, L2086-2088);
- each enemy of ``kgvnkyaimw`` with its path and heading (none in level 1);
- each door of ``uwxkstolmf``: position, target, open flag, counter, teleport flag;
- each switch of ``hamayflsib``: its open flag, its occupants as roles (player or ghost
  index), and its relay ``nexhtmlmxh`` (open flag, counter, teleport flag);
- each indicator's two lamp sprites' visibility, and the cursor ``zmqoxwsfgh`` (position,
  target).
Left out: arcengine's ``_action_count`` (read only by RESET, which the search never applies
below the first action), the per-action ``_action``, the clean level copies, and the sprite
layer order (it changes rendering, never the dynamics). The **time** (the action counter
``ucorwtereb`` and the timer bar ``twyixucrqi``, L2826-2828, L2844-2849) enters the key only
when it can matter: the game is lost once ``count >= 2 * (bar width + 1)`` (130), and no
search here goes more than ``HORIZON`` actions past a moment, so the counter is in the key
exactly when ``count + HORIZON >= 130`` (or when the bar is not where the counter puts it).
The key is a 16-byte BLAKE2b digest of the tuple's ``repr``. ``test_indep.py`` checks that
states with equal keys stay equal under the same actions.

**B4. Search.** Iterative deepening, depth first (IDA*), with the bound of B5 as the pruning
test, a cycle cut and a failure memo: "no win within r actions from key". The cycle cut
drops a child whose key, without the time, equals that of a state on the current path: the
counter only grows below the first action (RESET is not searched), and a state with the same
key and a larger counter has the same futures except that its timer runs out sooner, so it
is never on a shortest path. A failure below a cut that refers to an ancestor above the
node is not recorded (the graph-history problem), so the memo holds only facts. The memo has
a cap on its entries (``memo_cap``); when full it stops growing (``memo_full``).

**B5. Bound** (own derivation from the source, level 1 only). Cells are player positions on
the 6-pixel grid from the start S (moves are 6 pixels, L2660-2661). Geometry, read from the
start and asserted: one plain switch whose cells B lie in the upper region U, one door (not
a toggle, L2186-2188) wired to it through one relay, covering exactly one walkable cell D when
closed and none when open; two indicators (so at most one ghost, L2759-2765); no enemies; the
goal cell G outside U; U, the cells reachable from S without D, holds S and B. Distances
``dist`` are shortest paths on the walkable cells. Facts used:
1. An action moves the player by at most one cell, except an effective ACTION5 (moves
   non-empty), which rewinds and leaves the player on S (L2720-2777). ACTION5 with no moves
   changes nothing but the time.
2. The player enters D only while the door is open, and at rest the door is open only while
   someone stands on B (L2111-2140, L2198-2221, L2664-2668). The player cannot be on B and
   next to D, so a ghost must be on B. A ghost makes its script's j-th move at the player's
   j-th successful move after a rewind (L2677-2687), so at the player's q-th move the ghost has
   made ``min(q - 1, n)`` moves. Ghost scripts come from cycles without a ghost (a rewind with
   a ghost removes it, L2761-2765), whose moves stay in U and always succeed again.
3. Without a ghost, the win needs an effective ACTION5 that makes a ghost whose script
   reaches B.
For a state with the player on cell p and k moves since the rewind, H_S0 being the bound at
S with no ghost and no moves:
- won: 0; game over: INF;
- p outside U (on D or below): ``min(dist(p, G), 1 + dist(S, G))``, the **generic** bound;
- p in U, no ghost: if the moves so far first reached B after tb moves, e = 0; else
  ``e = dist(p, B)`` and ``tb = k + e``. Bound ``min(e + 1 + max(dist(S, D), tb + 1) +
  dist(D, G), z + 3 + H_S0)``, z being 1 when k = 0 and 0 otherwise (the second term: a
  first ghost that is wasted, then a move and a rewind to clear it);
- p in U, one ghost with an n-move script: with q* the least ``q >= k + dist(p, D)`` whose
  ghost cell after ``min(q - 1, n)`` moves is in B, ``min(q* - k + dist(D, G),
  z + 1 + H_S0)`` (the second term: a rewind, which needs a move first when k = 0).
Each state is checked against what these cases assume (the player's and ghost's cells equal
their move lists replayed from S, scripts and ghost-free moves stay in U, the door is open
exactly when B is occupied). A state that fails a check gets the generic bound, which holds
for every state (fact 1), and is counted in ``bound_fallbacks``. The tests compare the bound
with exact distances found by a search that uses only the generic bound.

**B6. Restores.** A moment's root is restored once per use by the D6 replay from scratch
(``replay.replay_to``). Children are made by ``copy.deepcopy`` of their parent's game (the
level objects nothing mutates in level 1 are shared, ``deep_copy_game``). The copy is checked
per moment
(``copy_check``): along a fixed probe sequence and along every reported shortest sequence,
the copied game's frames, state and levels equal those of a fresh ``replay.replay_to`` plus
``Env.step``, frame by frame and cell by cell. ``restore="replay"`` rebuilds every state from
scratch instead (slow, used by the tests).

**B7. Budgets.** The first set needs exact lengths only for the optimal actions. The RESET
length ``1 + d(S)`` is the first best. The other actions are taken in order of their child's
bound, and action a is searched only for ``d(a(m)) <= min(best - 1, d(S))``; the best shrinks
as shorter ones are found. An action not searched, or with no win within that budget, gets a
lower bound (``action_lengths_at_least``), always above the length, unless its budget was
``d(S)``, when its length is exactly ``2 + d(S)``. ``--cross`` also finds the exact length, in
each moment, of each action in the other moment's first set.

**B8. Verification.** Each first-set action's shortest sequence is replayed from scratch with
``replay.branch`` and must clear level 1 at its last action and not before (``verified``).

**B9. Limits.** Each moment has a wall-clock limit (``time_limit``) and a process
working-set limit (``mem_limit_mb``). A search that hits one stops and the moment gets status
``timeout`` or ``memory_limit`` with what was settled so far, instead of running on.

**Statuses** of a moment: ``solved``; ``timeout`` / ``memory_limit`` (B9, with
``length_at_most`` and the lengths settled); ``copy_mismatch`` (B6 failed: not used) and
``unverified`` (B8 failed: not used); ``replay_mismatch`` (D6); ``not_in_level_1``;
``not_in_cache``; ``error``. ``length`` and ``first_set`` count only in ``solved`` moments.

CLI (resumable: pairs already in ``<out>/per_pair.jsonl`` are skipped; ``--redo-incomplete``
re-runs those not ``ok``, and readers keep the last row per pair):

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I \
        arc/realplay/indep/search_b.py --pairs 21-31,97-106 --out <dir>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import platform
import random
import subprocess
import sys
import time
from collections import Counter, deque
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any, Protocol

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import numpy as np

from arc.realplay import io, replay

# isort: split
from arcengine import ActionInput, GameState

DEFINITIONS = "indep-search-b-2026-11-30.1"
SOLVER = "indep-search-b"
G50T = "g50t-5849a774"
ACTIONS = ("ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5")
RESET = "RESET"
INF = 10**6
HORIZON = 20            # no search goes more than this many actions past a moment (B3)
START_MAX_LEN = 19      # d(S) must be found within this (and 1 + d(S) < HORIZON)
TIME_LIMIT_S = 300.0
MEMO_CAP = 1_000_000
MEM_LIMIT_MB = 2000.0
PACKAGES = ("arc-agi", "arcengine", "numpy")


# ── Limits (B9) ───────────────────────────────────────────────────────────────


def _win_memory() -> tuple[float, float] | None:
    """(working set, peak working set) in MB on Windows, from psapi; None elsewhere."""
    import ctypes
    from ctypes import wintypes

    class _PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]

    pmc = _PMC()
    pmc.cb = ctypes.sizeof(_PMC)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PMC),
                                            wintypes.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
    ok = k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    if not ok:
        return None
    return pmc.WorkingSetSize / 2**20, pmc.PeakWorkingSetSize / 2**20


def memory_mb() -> tuple[float | None, float | None]:
    """(current, peak) resident memory of this process in MB (current None off Windows)."""
    try:
        if sys.platform == "win32":
            got = _win_memory()
            return (None, None) if got is None else got
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return None, peak / (2**20 if sys.platform == "darwin" else 2**10)
    except Exception:  # noqa: BLE001  (a missing counter never stops a search)
        return None, None


class SearchAbort(RuntimeError):
    """A search hit its time or memory limit (B9)."""

    def __init__(self, status: str, detail: str) -> None:
        super().__init__(f"{status}: {detail}")
        self.status = status


class Guard:
    """Wall-clock deadline and working-set limit, checked every expanded node."""

    def __init__(self, time_limit: float | None = None, mem_limit_mb: float | None = None,
                 every: int = 256) -> None:
        self.t0 = time.perf_counter()
        self.deadline = None if time_limit is None else self.t0 + time_limit
        self.mem_limit_mb = mem_limit_mb
        self.every = every
        self._n = 0

    def tick(self) -> None:
        if self.deadline is not None and time.perf_counter() > self.deadline:
            raise SearchAbort("timeout", f"over {self.deadline - self.t0:.0f} s")
        self._n += 1
        if self.mem_limit_mb is not None and self._n % self.every == 0:
            cur, _ = memory_mb()
            if cur is not None and cur > self.mem_limit_mb:
                raise SearchAbort("memory_limit", f"working set {cur:.0f} MB")


# ── Generic search core (B4) ──────────────────────────────────────────────────


@dataclass(frozen=True)
class Info:
    """What the search needs to know about one state."""

    key: Hashable   # equal keys: equal futures within the horizon (B3)
    h: int          # admissible lower bound on the remaining length (INF: no win)
    goal: bool
    cycle: Hashable = None   # the key without the time, for the cycle cut (B4); None: key

    @property
    def ckey(self) -> Hashable:
        return self.key if self.cycle is None else self.cycle


class Problem(Protocol):
    actions: tuple[str, ...]

    def fork(self, live: Any) -> Any:
        """An independent live state equal to ``live``."""

    def step(self, live: Any, action: str) -> Any:
        """Apply ``action`` to ``live`` (consumes it) and return the new live state."""

    def info(self, live: Any) -> Info: ...


@dataclass
class Stats:
    nodes: int = 0        # states expanded
    generated: int = 0    # child states produced
    iterations: int = 0
    h_prunes: int = 0
    memo_prunes: int = 0
    cycle_prunes: int = 0

    def add(self, other: Stats) -> None:
        for k, v in vars(other).items():
            setattr(self, k, getattr(self, k) + v)


class FailMemo:
    """Facts "no win within r actions from key" (B4), at most ``cap`` keys."""

    def __init__(self, cap: int = MEMO_CAP) -> None:
        self._d: dict[Hashable, int] = {}
        self.cap = cap
        self.full = False

    def failed(self, key: Hashable, r: int) -> bool:
        return self._d.get(key, -1) >= r

    def add(self, key: Hashable, r: int) -> None:
        if r < 0:
            return
        old = self._d.get(key)
        if old is not None:
            if r > old:
                self._d[key] = r
            return
        if len(self._d) >= self.cap:
            self.full = True
            return
        self._d[key] = r

    def __len__(self) -> int:
        return len(self._d)


def _dfs(problem: Problem, live: Any, info: Info, path: tuple[str, ...], g: int, limit: int,
         on_path: dict, memo: FailMemo, stats: Stats, guard: Guard
         ) -> tuple[tuple[str, ...] | None, int]:
    """Depth-first probe within ``limit``; consumes ``live``. Returns (path or None, taint)."""
    if info.goal:
        return path, INF
    r = limit - g
    if info.h > r:
        stats.h_prunes += 1
        memo.add(info.key, min(info.h, INF) - 1)
        return None, INF
    if memo.failed(info.key, r):
        stats.memo_prunes += 1
        return None, INF
    if r == 0:
        memo.add(info.key, 0)
        return None, INF
    guard.tick()
    stats.nodes += 1
    on_path[info.ckey] = g
    taint = INF
    acts = problem.actions
    try:
        for idx, a in enumerate(acts):
            base = live if idx == len(acts) - 1 else problem.fork(live)
            child = problem.step(base, a)
            cinfo = problem.info(child)
            stats.generated += 1
            if cinfo.goal:
                return path + (a,), INF
            seen = on_path.get(cinfo.ckey)
            if seen is not None:
                stats.cycle_prunes += 1
                taint = min(taint, seen)
                continue
            res, t = _dfs(problem, child, cinfo, path + (a,), g + 1, limit, on_path, memo,
                          stats, guard)
            if res is not None:
                return res, INF
            taint = min(taint, t)
    finally:
        del on_path[info.ckey]
    if taint >= g:   # every cut referred to this node or below it: the failure is a fact
        memo.add(info.key, r)
        return None, INF
    return None, taint


def shortest(problem: Problem, live: Any, max_len: int, memo: FailMemo | None = None,
             stats: Stats | None = None, guard: Guard | None = None
             ) -> tuple[int | None, tuple[str, ...] | None]:
    """Least number of actions from ``live`` (not consumed) to a goal, if <= ``max_len``.

    Returns (length, the winning actions), or (None, None) when there is none within
    ``max_len``.
    """
    memo = FailMemo() if memo is None else memo
    stats = Stats() if stats is None else stats
    guard = Guard() if guard is None else guard
    info = problem.info(live)
    if info.goal:
        return 0, ()
    limit = max(info.h, 0)
    while limit <= max_len:
        stats.iterations += 1
        res, _ = _dfs(problem, problem.fork(live), info, (), 0, limit, {}, memo, stats, guard)
        if res is not None:
            return len(res), res
        limit += 1
    return None, None


@dataclass
class FirstResult:
    """B7's outcome for one root."""

    best: int
    first: list[str]
    lengths: dict[str, int]           # exact action lengths
    at_least: dict[str, int]          # lower bounds (always above ``best``)
    solutions: dict[str, tuple[str, ...]]   # a shortest sequence per exact action


def optimal_first(problem: Problem, live: Any, reset_length: int,
                  reset_solution: tuple[str, ...], cap: int, memo: FailMemo, stats: Stats,
                  guard: Guard, exact_for: Sequence[str] = (),
                  partial: dict | None = None) -> FirstResult:
    """Action lengths and the first set at ``live`` (B2, B7).

    ``reset_length`` is the length of the outside action (RESET, ``1 + d(S)``), and ``cap``
    is ``d(S)``: from any state the outside action wins within ``1 + cap``. Actions in
    ``exact_for`` get an exact length in any case. ``partial``, when given, is filled as the
    search settles lengths, so a caller still has them after a ``SearchAbort``.
    """
    lengths: dict[str, int] = {RESET: reset_length}
    at_least: dict[str, int] = {}
    sols: dict[str, tuple[str, ...]] = {RESET: reset_solution}
    partial = {} if partial is None else partial
    partial.update(lengths=lengths, at_least=at_least, solutions=sols)
    best = reset_length
    children = {}
    for a in problem.actions:
        child = problem.step(problem.fork(live), a)
        children[a] = (child, problem.info(child))
    order = sorted(problem.actions, key=lambda x: (children[x][1].h, x))
    for a in order:
        child, cinfo = children[a]
        if cinfo.goal:
            lengths[a], sols[a] = 1, (a,)
            best = min(best, 1)
            continue
        budget = cap if a in exact_for else min(cap, best - 1)
        if 1 + cinfo.h > 1 + budget:
            if budget == cap:
                lengths[a] = 2 + cap
            else:   # 1 + h bounds the RESET-free part; RESET caps the length at 2 + cap
                at_least[a] = max(budget + 2, min(1 + cinfo.h, 2 + cap))
            continue
        d, sol = shortest(problem, child, budget, memo, stats, guard)
        if d is not None:
            lengths[a], sols[a] = 1 + d, (a,) + sol
            best = min(best, 1 + d)
        elif budget == cap:   # no win within d(S) after a: a, RESET, S's solution
            lengths[a] = 2 + cap
        else:
            at_least[a] = budget + 2
    first = sorted(a for a, v in lengths.items() if v == best)
    return FirstResult(best, first, lengths, at_least, {a: sols[a] for a in first})


# ── G50T state key (B3) ───────────────────────────────────────────────────────


def lose_count(game: Any) -> int:
    """The least action count at which the timer has run out (L2844-2849)."""
    return 2 * (int(game.twyixucrqi.width) + 1)


def _px(sprite: Any) -> bytes:
    return hashlib.blake2b(np.ascontiguousarray(sprite.pixels).tobytes(),
                           digest_size=8).digest()


def _actor(o: Any) -> tuple:
    """An ``evnxdjdwok`` (player, ghost, enemy) at rest: L1972-2079."""
    return (int(o.x), int(o.y), int(o.xjzbfpegay), int(o.yzwsikkoyp), int(o.ecvzipvalj),
            bool(o.flzkzvlsvl), int(o.quhblunofo), bool(o.qxtpxrcvcd), bool(o.amjlzzsesf),
            bool(o.is_visible), int(o.rotation), _px(o.xmdjbwrpmv))


def _moves(seq: Any) -> tuple:
    return tuple((int(dx), int(dy)) for dx, dy in seq)


def key_tuple(game: Any) -> tuple:
    """The B3 state as a plain tuple (``state_key`` hashes it)."""
    v = game.vgwycxsxjz
    roles = {id(v.dzxunlkwxt): "P"}
    for i, gh in enumerate(v.rloltuowth):
        roles[id(gh)] = f"G{i}"
    for i, en in enumerate(v.kgvnkyaimw):
        roles[id(en)] = f"E{i}"

    def role(o: Any) -> str:
        return roles.get(id(o), f"?{type(o).__name__}")

    count = int(game.ucorwtereb)
    bar = game.twyixucrqi
    bar_ok = int(bar.x) == -(count // 2) and int(bar.y) == 63
    time_part: tuple = ()
    if not bar_ok or count + HORIZON >= lose_count(game):
        time_part = (count, int(bar.x), int(bar.y))
    switches = []
    for sw in v.hamayflsib:
        relay = getattr(sw, "nexhtmlmxh", None)
        rel = None if relay is None else (bool(relay.dijhfchobv), int(relay.ecvzipvalj),
                                          bool(relay.flzkzvlsvl))
        switches.append((type(sw).__name__, bool(getattr(sw, "dijhfchobv", False)),
                         tuple(sorted(role(o) for o in sw.vbqvjbxkfm)), rel))
    doors = tuple((int(d.x), int(d.y), int(getattr(d, "xjzbfpegay", d.x)),
                   int(getattr(d, "yzwsikkoyp", d.y)), bool(getattr(d, "dijhfchobv", False)),
                   int(getattr(d, "ecvzipvalj", 0)), bool(d.flzkzvlsvl), bool(d.is_visible))
                  for d in v.uwxkstolmf)
    cur = v.zmqoxwsfgh
    return (
        (int(game._current_level_index), int(game._score), game._state.name,
         bool(game._next_level), bool(game.qgzorkgosv), bool(game.hctlyapjnq)),
        time_part,
        (_actor(v.dzxunlkwxt), _moves(v.areahjypvy), _moves(v.uocsatwnyt),
         int(v.rlazdofsxb), bool(v.jvtgoshrhq), bool(v.pohkooyzds), bool(v.dofntsemri),
         len(v.hjvvibklzv)),
        tuple((_actor(gh), _moves(script)) for gh, script in v.rloltuowth.items()),
        tuple((_actor(en), _moves(path), int(en.wzgvpxcawd))
              for en, path in v.kgvnkyaimw.items()),
        doors,
        tuple(switches),
        tuple((bool(ind.qhrqjofewa.is_visible), bool(ind.wypkgqewkd.is_visible))
              for ind in v.drofvwhbxb),
        (int(cur.x), int(cur.y), int(cur.xjzbfpegay), int(cur.yzwsikkoyp)),
    )


def _digest(t: tuple) -> bytes:
    return hashlib.blake2b(repr(t).encode("utf-8"), digest_size=16).digest()


def state_key(game: Any) -> bytes:
    """16-byte digest of ``key_tuple`` (memory-light)."""
    return _digest(key_tuple(game))


def levels_completed(game: Any) -> int:
    return int(game._score)


# ── G50T level-1 bound (B5) ───────────────────────────────────────────────────


class StaticError(RuntimeError):
    """The level does not have the structure the bound assumes."""


Cell = tuple[int, int]
_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _bfs(cells: frozenset, sources: Sequence[Cell]) -> dict[Cell, int]:
    dist = {c: 0 for c in sources if c in cells}
    queue = deque(dist)
    while queue:
        c = queue.popleft()
        for dx, dy in _DIRS:
            n = (c[0] + dx, c[1] + dy)
            if n in cells and n not in dist:
                dist[n] = dist[c] + 1
                queue.append(n)
    return dist


def _covers(obj: Any, ox: int, oy: int, px: int, py: int) -> bool:
    """``obj.esidlbhbhw(px, py) != -1`` with obj placed at (ox, oy) (L1962-1969)."""
    dx, dy = px - ox, py - oy
    if dx < 0 or dx >= obj.width or dy < 0 or dy >= obj.height:
        return False
    pix = obj.xmdjbwrpmv.pixels
    val = pix[dx, dy] if obj.rotation in (90, 270) else pix[dy, dx]
    return int(val) != -1


@dataclass
class Level1Bound:
    """The static facts of level 1 and the bound of B5."""

    step: int
    x0: int
    y0: int
    walk: frozenset
    upper: frozenset
    door: Cell
    door_closed_xy: tuple[int, int]
    door_open_xy: tuple[int, int]
    goal: Cell
    button: frozenset
    d_goal: dict
    d_door: dict
    d_button: dict
    h_s0: int        # the bound at S with no ghost and no moves
    fallbacks: Counter = field(default_factory=Counter)

    @classmethod
    def from_start(cls, game: Any) -> Level1Bound:
        v = game.vgwycxsxjz
        need = [
            (int(game._current_level_index) == 0, "not level 1"),
            (not v.kgvnkyaimw, "enemies present"),
            (not v.rloltuowth and int(v.rlazdofsxb) == 0, "ghost at the start"),
            (len(v.drofvwhbxb) == 2, "not two indicators"),
            (len(v.hamayflsib) == 1 and type(v.hamayflsib[0]).__name__ == "lqtxaumfed",
             "not one plain switch"),
            (len(v.uwxkstolmf) == 1 and type(v.uwxkstolmf[0]).__name__ == "yyzqramdhd",
             "not one door"),
            (not v.areahjypvy and not v.hjvvibklzv, "moves or animations at the start"),
        ]
        for ok, why in need:
            if not ok:
                raise StaticError(why)
        sw, door = v.hamayflsib[0], v.uwxkstolmf[0]
        relay = sw.nexhtmlmxh
        if relay is None or list(getattr(relay, "ytztewxdin", [])) != [door]:
            raise StaticError("switch not wired to the door through one relay")
        if door.dpdubazedr or door.dijhfchobv or sw.dijhfchobv:
            raise StaticError("door is a toggle or starts open")
        step = int(type(game).__init__.__globals__["jarvstobjt"])
        player = v.dzxunlkwxt
        x0, y0 = int(v.yugzlzepkr), int(v.vgpdqizwwm)
        if (int(player.x), int(player.y)) != (x0, y0):
            raise StaticError("player not on the start")
        hw, hh = player.width // 2, player.height // 2
        dx, dy = door.hluvhlvimq()
        closed = (int(door.x), int(door.y))
        opened = (closed[0] + dx * step, closed[1] + dy * step)
        walk, shut, open_cells, btn = set(), set(), set(), set()
        span = 64 // step + 1
        for i in range(-span, span + 1):
            for j in range(-span, span + 1):
                cx, cy = x0 + step * i + hw, y0 + step * j + hh
                if v.afbbgvkpip.esidlbhbhw(cx, cy) == -1:
                    continue
                walk.add((i, j))
                if _covers(door, closed[0], closed[1], cx, cy):
                    shut.add((i, j))
                if _covers(door, opened[0], opened[1], cx, cy):
                    open_cells.add((i, j))
                if sw.esidlbhbhw(cx, cy) != -1:
                    btn.add((i, j))
        gx, gy = int(v.whftgckbcu.x) + 1, int(v.whftgckbcu.y) + 1   # L2516-2517
        if (gx - x0) % step or (gy - y0) % step:
            raise StaticError("goal off the grid")
        goal = ((gx - x0) // step, (gy - y0) // step)
        walk_f = frozenset(walk)
        if len(shut) != 1 or open_cells:
            raise StaticError(f"door cells closed {sorted(shut)} open {sorted(open_cells)}")
        (dcell,) = shut
        upper = frozenset(_bfs(walk_f - shut, [(0, 0)]))
        if goal not in walk_f or goal in upper or not btn or not btn <= upper:
            raise StaticError("goal, start and switch not separated by the door")
        d_goal, d_door = _bfs(walk_f, [goal]), _bfs(walk_f, [dcell])
        d_button = _bfs(walk_f, sorted(btn))
        if (0, 0) in btn or min(d_door[c] for c in btn) < 2:
            raise StaticError("switch on the start or next to the door")
        h_s0 = (d_button[(0, 0)] + 1 + max(d_door[(0, 0)], d_button[(0, 0)] + 1)
                + d_goal[dcell])
        return cls(step, x0, y0, walk_f, upper, dcell, closed, opened, goal, frozenset(btn),
                   d_goal, d_door, d_button, h_s0)

    def cell(self, obj: Any) -> Cell | None:
        dx, dy = int(obj.x) - self.x0, int(obj.y) - self.y0
        if dx % self.step or dy % self.step:
            return None
        return dx // self.step, dy // self.step

    def trajectory(self, moves: Sequence[tuple[int, int]]) -> list[Cell] | None:
        pos = (0, 0)
        out = [pos]
        for dx, dy in moves:
            pos = (pos[0] + int(dx), pos[1] + int(dy))
            if pos not in self.walk:
                return None
            out.append(pos)
        return out

    def generic(self, p: Cell) -> int:
        return min(self.d_goal[p], 1 + self.d_goal[(0, 0)])

    def _fallback(self, why: str, value: int) -> int:
        self.fallbacks[why] += 1
        return value

    def h(self, game: Any) -> int:
        """The B5 bound of a level-1 state at rest."""
        if levels_completed(game) >= 1:
            return 0
        if game._state == GameState.GAME_OVER or game.hctlyapjnq:
            return INF
        v = game.vgwycxsxjz
        p = self.cell(v.dzxunlkwxt)
        if p is None or p not in self.walk:
            return self._fallback("player off the grid", 0)
        generic = self.generic(p)
        if v.hjvvibklzv or int(game._current_level_index) != 0 or v.kgvnkyaimw:
            return self._fallback("not at rest in level 1", generic)
        if p not in self.upper:
            return generic
        moves = _moves(v.areahjypvy)
        k = len(moves)
        traj = self.trajectory(moves)
        if traj is None or traj[-1] != p:
            return self._fallback("player trajectory", generic)
        door = v.uwxkstolmf[0]
        door_xy = (int(door.x), int(door.y))
        if door_xy not in (self.door_closed_xy, self.door_open_xy):
            return self._fallback("door between positions", generic)
        door_open = door_xy == self.door_open_xy
        ghosts = list(v.rloltuowth.items())
        if int(v.rlazdofsxb) != len(ghosts) or len(ghosts) > 1:
            return self._fallback("ghost count", generic)
        to_goal = self.d_goal[self.door]
        if not ghosts:
            if not set(traj) <= self.upper:
                return self._fallback("moves leave U without a ghost", generic)
            if door_open != (p in self.button):
                return self._fallback("door state, no ghost", generic)
            hits = [i for i, c in enumerate(traj) if c in self.button]
            if hits:
                e, tb = 0, hits[0]
            else:
                e = self.d_button[p]
                tb = k + e
            first = e + 1 + max(self.d_door[(0, 0)], tb + 1) + to_goal
            return min(first, (k == 0) + 3 + self.h_s0)
        ghost, script = ghosts[0]
        script = _moves(script)
        n = len(script)
        gtraj = self.trajectory(script)
        if gtraj is None or not set(gtraj) <= self.upper:
            return self._fallback("ghost script leaves U", generic)
        gpos = self.cell(ghost)
        if gpos != gtraj[min(k, n)]:
            return self._fallback("ghost position", generic)
        if door_open != (gpos in self.button or p in self.button):
            return self._fallback("door state, ghost", generic)
        q_lo = k + self.d_door[p]
        q_star = None
        for q in range(q_lo, max(q_lo, n + 1) + 1):
            if gtraj[min(q - 1, n)] in self.button:
                q_star = q
                break
        win = INF if q_star is None else q_star - k + to_goal
        return min(win, (k == 0) + 1 + self.h_s0)


# ── G50T problem (B6) ─────────────────────────────────────────────────────────


@dataclass
class Live:
    """A live game and the actions applied since the root."""

    game: Any
    path: tuple[str, ...] = ()


def _step_game(game: Any, label: str) -> Any:
    action, data = replay.parse_label(label)
    return game.perform_action(ActionInput(id=action, data=data or {}), raw=True)


def deep_copy_game(game: Any) -> Any:
    """``copy.deepcopy`` sharing the level objects nothing mutates in this level (B6).

    Shared: the clean level copies (only ever cloned, arcengine ``level_reset`` /
    ``full_reset`` / G50T L2797) and the other levels of ``_levels`` (the game touches only
    ``current_level``, and entering a level first replaces its entry by a clean clone,
    L2797). The list ``_levels`` itself is copied.
    """
    memo = {id(game._clean_levels): game._clean_levels}
    for i, level in enumerate(game._levels):
        if i != game._current_level_index:
            memo[id(level)] = level
    return copy.deepcopy(game, memo)


class G50TProblem:
    """Search from a root game (B4-B6).

    ``root_factory`` returns a fresh game at the root, restored from scratch. With
    ``restore="copy"`` (the CLI's mode) children are deep copies of their parent; with
    ``restore="replay"`` every fork is ``root_factory()`` plus the path.
    """

    actions = ACTIONS

    def __init__(self, root_factory: Callable[[], Any], bound: Level1Bound | None,
                 restore: str = "copy", use_bound: bool = True) -> None:
        if restore not in ("replay", "copy"):
            raise ValueError(restore)
        self.root_factory = root_factory
        self.bound = bound
        self.restore = restore
        self.use_bound = use_bound
        self.forks = 0
        self.engine_steps = 0

    def root(self) -> Live:
        return Live(self.root_factory())

    def fork(self, live: Live) -> Live:
        self.forks += 1
        if self.restore == "copy":
            return Live(deep_copy_game(live.game), live.path)
        game = self.root_factory()
        for label in live.path:
            _step_game(game, label)
        self.engine_steps += len(live.path)
        return Live(game, live.path)

    def step(self, live: Live, action: str) -> Live:
        _step_game(live.game, action)
        self.engine_steps += 1
        return Live(live.game, live.path + (action,))

    def info(self, live: Live) -> Info:
        game = live.game
        goal = levels_completed(game) >= 1
        if goal:
            h = 0
        elif self.bound is not None:
            h = self.bound.h(game) if self.use_bound else self._generic(game)
        else:
            h = INF if game._state == GameState.GAME_OVER else 0
        kt = key_tuple(game)
        key = _digest(kt)
        cycle = _digest((kt[0], *kt[2:])) if kt[1] else None
        return Info(key=key, h=h, goal=goal, cycle=cycle)

    def _generic(self, game: Any) -> int:
        if game._state == GameState.GAME_OVER or game.hctlyapjnq:
            return INF
        p = self.bound.cell(game.vgwycxsxjz.dzxunlkwxt)
        return 0 if p is None or p not in self.bound.walk else self.bound.generic(p)


def _frames_equal(a: Any, b: Any) -> bool:
    fa, fb = list(a.frame or []), list(b.frame or [])
    return (len(fa) == len(fb) and all(np.array_equal(x, y) for x, y in zip(fa, fb, strict=True))
            and a.state == b.state and a.levels_completed == b.levels_completed)


def copy_check(fresh_env: Callable[[], Any], snapshot: Any,
               sequences: Sequence[Sequence[str]]) -> dict:
    """B6: copies of ``snapshot`` and fresh replays give equal frames along ``sequences``.

    ``fresh_env`` returns a ``replay.Env`` restored from scratch at the root.
    """
    n = 0
    for si, seq in enumerate(sequences):
        env = fresh_env()
        game = deep_copy_game(snapshot)
        for i, label in enumerate(seq):
            action, data = replay.parse_label(label)
            want = env.step(action, data)
            got = _step_game(game, label)
            n += 1
            if not _frames_equal(got, want):
                return {"equal": False, "sequences": len(sequences), "actions": n,
                        "first_difference": [si, i, label]}
            if state_key(game) != state_key(env.wrapper._game):
                return {"equal": False, "sequences": len(sequences), "actions": n,
                        "first_difference": [si, i, label, "state key"]}
    return {"equal": True, "sequences": len(sequences), "actions": n,
            "first_difference": None}


def probe_sequence(seed: str, n: int = 16) -> list[str]:
    """A fixed pseudo-random sequence over ACTION1..5 and RESET, each at least once."""
    rng = random.Random(seed)
    labels = [*ACTIONS, RESET]
    seq = labels + [rng.choice(labels[:5]) for _ in range(n - len(labels))]
    rng.shuffle(seq)
    return seq


@dataclass
class Start:
    """The level start S: its key, d(S), a shortest solution, the bound."""

    game_id: str
    key: bytes
    length: int
    solution: tuple[str, ...]
    bound: Level1Bound
    verified: bool
    copy_check: dict
    seconds: float
    stats: dict


_STARTS: dict[tuple[str, str], Start] = {}


def _fresh_start_env(game_id: str) -> Any:
    env = replay.make_env(game_id)
    env.reset()
    return env


def level_start(game_id: str = G50T, restore: str = "copy") -> Start:
    """Solve the level start once per process (B2)."""
    if (game_id, restore) in _STARTS:
        return _STARTS[(game_id, restore)]
    t0 = time.perf_counter()
    snapshot = _fresh_start_env(game_id).wrapper._game
    bound = Level1Bound.from_start(snapshot)
    key = state_key(snapshot)

    def factory() -> Any:
        return _fresh_start_env(game_id).wrapper._game

    problem = G50TProblem(factory, bound, restore=restore)
    stats = Stats()
    d, sol = shortest(problem, Live(snapshot), START_MAX_LEN, FailMemo(), stats, Guard())
    if d is None or 1 + d >= HORIZON:
        raise RuntimeError(f"no level-1 solution from the start within {START_MAX_LEN}")
    check = _fresh_start_env(game_id)
    levels = []
    for label in sol:
        levels.append(check.step(*replay.parse_label(label)).levels_completed)
    verified = levels[-1] >= 1 and all(x < 1 for x in levels[:-1])
    cc = copy_check(lambda: _fresh_start_env(game_id), snapshot,
                    [list(sol), probe_sequence(f"{game_id}:start")])
    start = Start(game_id, key, d, tuple(sol), bound, verified, cc,
                  round(time.perf_counter() - t0, 3),
                  {**vars(stats), "forks": problem.forks, "engine_steps": problem.engine_steps,
                   "bound_fallbacks": dict(bound.fallbacks)})
    bound.fallbacks.clear()
    _STARTS[(game_id, restore)] = start
    return start


# ── One moment ────────────────────────────────────────────────────────────────


def verify_solution(game_id: str, guid: str, s: int, actions: Sequence[str]) -> bool:
    """B8: the sequence clears level 1 at its last action and not before, from scratch."""
    outs = replay.branch(game_id, guid, s, list(actions))
    levels = [o.status[1] for o in outs]
    return bool(levels) and levels[-1] >= 1 and all(x < 1 for x in levels[:-1])


def _replayed_env(game_id: str, guid: str, s: int) -> Any:
    rep = replay.replay_to(game_id, guid, s)
    if not rep.exact:
        raise replay.ReplayMismatch(rep)
    return rep.env


def solve_moment(game_id: str, guid: str, s: int, *, verify: bool = True,
                 restore: str = "copy", exact_for: Sequence[str] = (),
                 time_limit: float | None = TIME_LIMIT_S, memo_cap: int = MEMO_CAP,
                 mem_limit_mb: float | None = MEM_LIMIT_MB) -> dict:
    """Length, first set and action lengths of moment ``s`` of recording ``guid`` (B1-B9).

    ``action_lengths`` holds the exact lengths found; ``action_lengths_at_least`` holds lower
    bounds for the actions that cannot be optimal (B7). Actions in ``exact_for`` get an
    exact length in any case.
    """
    t0 = time.perf_counter()
    start = level_start(game_id)
    out: dict[str, Any] = {"guid": guid, "s": s}
    rep = replay.replay_to(game_id, guid, s)
    if not rep.exact:
        out.update(status="replay_mismatch", first_mismatch=rep.first_mismatch,
                   mismatch_kind=rep.mismatch_kind)
        return out
    snapshot = rep.env.wrapper._game
    count = int(snapshot.ucorwtereb)
    out.update(levels_completed=levels_completed(snapshot), state=snapshot._state.name,
               level_index=int(snapshot._current_level_index), count=count,
               time_in_key=bool(key_tuple(snapshot)[1]),
               replay_seconds=round(rep.seconds, 3))
    if int(snapshot._current_level_index) != 0 or levels_completed(snapshot) >= 1:
        out.update(status="not_in_level_1")
        return out
    problem = G50TProblem(lambda: _replayed_env(game_id, guid, s).wrapper._game, start.bound,
                          restore=restore)
    root = Live(snapshot)
    after_reset = problem.step(problem.fork(root), RESET)
    out["reset_is_start"] = state_key(after_reset.game) == start.key
    stats = Stats()
    memo = FailMemo(memo_cap)
    guard = Guard(time_limit, mem_limit_mb)
    partial: dict = {}
    try:
        if out["reset_is_start"]:
            reset_len, reset_sol = 1 + start.length, (RESET,) + start.solution
        else:   # never seen; searched rather than assumed
            d, sol = shortest(problem, after_reset, start.length, memo, stats, guard)
            if d is None:
                raise RuntimeError("no level-1 solution after the moment's RESET")
            reset_len, reset_sol = 1 + d, (RESET,) + sol
        res = optimal_first(problem, root, reset_len, reset_sol, start.length, memo, stats,
                            guard, exact_for=exact_for, partial=partial)
    except SearchAbort as e:
        lengths = partial.get("lengths", {})
        out.update(status=e.status, abort=str(e),
                   length_at_most=min(lengths.values()) if lengths else None,
                   action_lengths={a: lengths[a] for a in (*ACTIONS, RESET) if a in lengths},
                   action_lengths_at_least=dict(partial.get("at_least", {})))
        _finish(out, t0, problem, stats, memo, start)
        return out
    out.update(status="solved", length=res.best, first_set=res.first,
               action_lengths={a: res.lengths[a] for a in (*ACTIONS, RESET)
                               if a in res.lengths},
               action_lengths_at_least=res.at_least,
               solutions={a: list(res.solutions[a]) for a in res.first})
    seqs = [list(res.solutions[a]) for a in res.first] + [probe_sequence(f"{guid}:{s}")]
    out["copy_check"] = copy_check(lambda: _replayed_env(game_id, guid, s), snapshot, seqs)
    if verify:
        out["verified"] = all(verify_solution(game_id, guid, s, res.solutions[a])
                              for a in res.first)
    if not out["copy_check"]["equal"]:
        out["status"] = "copy_mismatch"     # the result rests on copies: not used
    elif verify and not out["verified"]:
        out["status"] = "unverified"
    _finish(out, t0, problem, stats, memo, start)
    return out


def _finish(out: dict, t0: float, problem: G50TProblem, stats: Stats, memo: FailMemo,
            start: Start) -> None:
    _, peak = memory_mb()
    out.update(seconds=round(time.perf_counter() - t0, 3), forks=problem.forks,
               engine_steps=problem.engine_steps, memo_size=len(memo), memo_full=memo.full,
               **vars(stats), bound_fallbacks=dict(start.bound.fallbacks),
               peak_rss_mb=None if peak is None else round(peak, 1))
    start.bound.fallbacks.clear()


def set_relation(a: Sequence[str] | None, b: Sequence[str] | None) -> str | None:
    """``equal``, ``overlap`` (differ but share a move) or ``disjoint``; None if unknown."""
    if a is None or b is None:
        return None
    sa, sb = set(a), set(b)
    if sa == sb:
        return "equal"
    return "overlap" if sa & sb else "disjoint"


def _solve_safe(game_id: str, m: dict, **kw: Any) -> dict:
    try:
        return solve_moment(game_id, m["guid"], m["s"], **kw)
    except Exception as e:  # noqa: BLE001  (reported per moment, never silent)
        return {"status": "error", "error": f"{type(e).__name__}: {e}"}
    finally:
        io._load_lines_cached.cache_clear()   # recordings are large; keep memory bounded


def solve_pair(pair: dict, *, verify: bool = True, cross: bool = False,
               **limits: Any) -> dict:
    """One row of ``per_pair.jsonl``."""
    t0 = time.perf_counter()
    row: dict[str, Any] = {"pair": pair["pair"], "game_id": pair["game_id"],
                           "solver": SOLVER, "definitions": DEFINITIONS}
    if pair["game_id"] != G50T:
        row.update(status="skipped", reason="not G50T", moments=[])
        return row
    moments = []
    for m in pair["moments"]:
        base = {"guid": m["guid"], "s": m["s"], "harness": m["harness"], "config": m["config"]}
        if not m.get("in_public_cache", True):
            moments.append({**base, "status": "not_in_cache"})
            continue
        moments.append({**base, **_solve_safe(pair["game_id"], m, verify=verify, **limits)})
    if cross and len(moments) == 2 and all(m.get("status") == "solved" for m in moments):
        for i in (0, 1):
            need = [a for a in moments[1 - i]["first_set"]
                    if a in moments[i]["action_lengths_at_least"]]
            if need:
                res = _solve_safe(pair["game_id"], moments[i], verify=False, exact_for=need,
                                  **limits)
                if res.get("status") == "solved":
                    moments[i]["action_lengths"] = res["action_lengths"]
                    moments[i]["action_lengths_at_least"] = res["action_lengths_at_least"]
                    moments[i]["cross_seconds"] = res["seconds"]
                else:
                    moments[i]["cross_error"] = res.get("error", res.get("status"))
    sets = [m.get("first_set") if m.get("status") == "solved" else None for m in moments]
    row.update(status="ok" if all(x is not None for x in sets) else "incomplete",
               moments=moments, sets=set_relation(*sets) if len(sets) == 2 else None,
               seconds=round(time.perf_counter() - t0, 3))
    return row


# ── CLI ───────────────────────────────────────────────────────────────────────


def parse_pairs(text: str) -> list[int]:
    """``21-31,97,100-102`` -> sorted indices."""
    out: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            if hi < lo:
                raise ValueError(f"bad range {part!r}")
            out.update(range(lo, hi + 1))
        else:
            out.add(int(part))
    return sorted(out)


def read_rows(path: Path) -> list[dict]:
    """The rows of a JSONL file, skipping a line cut by an interrupted write."""
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def last_rows(rows: Sequence[dict]) -> dict[Any, dict]:
    """The last row per pair index (a re-run appends; the newest counts)."""
    out: dict[Any, dict] = {}
    for r in rows:
        if "pair" in r:
            out[r["pair"]] = r
    return out


def _git(*args: str) -> str | None:
    try:
        res = subprocess.run(["git", *args], cwd=io.REPO, capture_output=True, text=True,
                             timeout=30, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout.strip()


def versions() -> dict:
    out = {"python": platform.python_version()}
    for name in PACKAGES:
        try:
            out[name] = importlib_metadata.version(name)
        except importlib_metadata.PackageNotFoundError:
            out[name] = None
    return out


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                    newline="\n")


def run(pairs: Sequence[int], out_dir: Path, *, verify: bool = True, cross: bool = False,
        redo_incomplete: bool = False, time_limit: float = TIME_LIMIT_S,
        memo_cap: int = MEMO_CAP, mem_limit_mb: float = MEM_LIMIT_MB) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    rows_path = out_dir / "per_pair.jsonl"
    meta_path = out_dir / "meta.json"
    data = io.load_pairs()
    by_index = {p["pair"]: p for p in data["pairs"]}
    unknown = [i for i in pairs if i not in by_index]
    if unknown:
        raise SystemExit(f"pairs not in the list: {unknown}")
    prior = last_rows(read_rows(rows_path))
    done = {i for i, r in prior.items()
            if not redo_incomplete or r.get("status") in ("ok", "skipped")}
    status = _git("status", "--porcelain")
    meta = {"solver": SOLVER, "definitions": DEFINITIONS, "started_utc": _now(),
            "git_commit": _git("rev-parse", "HEAD"),
            "git_dirty": None if status is None else bool(status),
            "versions": versions(), "pairs_sha256": io.sha256_file(io.PAIRS_PATH),
            "pairs_requested": list(pairs), "pairs_already_done": sorted(done & set(pairs)),
            "restore": "copy", "verify": verify, "cross": cross,
            "time_limit_s": time_limit, "memo_cap": memo_cap, "mem_limit_mb": mem_limit_mb,
            "horizon": HORIZON}
    start = level_start(G50T)
    meta["level_start"] = {"length": start.length, "solution": list(start.solution),
                           "verified": start.verified, "copy_check": start.copy_check,
                           "seconds": start.seconds, "h_s0": start.bound.h_s0, **start.stats}
    write_json(meta_path, meta)
    n_new = 0
    limits = {"time_limit": time_limit, "memo_cap": memo_cap, "mem_limit_mb": mem_limit_mb}
    try:
        for i in pairs:
            if i in done:
                continue
            row = solve_pair(by_index[i], verify=verify, cross=cross, **limits)
            with rows_path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row, sort_keys=True) + "\n")
            n_new += 1
            print(f"pair {i}: {row.get('status')} sets={row.get('sets')} "
                  f"lengths={[m.get('length') for m in row['moments']]} "
                  f"statuses={[m.get('status') for m in row['moments']]} "
                  f"({row.get('seconds')} s)", flush=True)
        meta["exit_reason"] = "completed"
    except KeyboardInterrupt:
        meta["exit_reason"] = "interrupted"
    _, peak = memory_mb()
    meta.update(ended_utc=_now(), pairs_written=n_new,
                peak_rss_mb=None if peak is None else round(peak, 1))
    write_json(meta_path, meta)
    return meta


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pairs", required=True, help="pair indices, e.g. 21-31,97-106")
    ap.add_argument("--out", required=True, type=Path, help="output directory")
    ap.add_argument("--no-verify", action="store_true",
                    help="skip the from-scratch replay of each shortest sequence (B8)")
    ap.add_argument("--cross", action="store_true",
                    help="exact lengths of the other moment's first-set actions (B7)")
    ap.add_argument("--redo-incomplete", action="store_true",
                    help="re-run pairs whose last row is not ok")
    ap.add_argument("--time-limit", type=float, default=TIME_LIMIT_S,
                    help="seconds per moment before status timeout (B9)")
    ap.add_argument("--memo-cap", type=int, default=MEMO_CAP,
                    help="most failure-memo entries per moment (B4)")
    ap.add_argument("--mem-limit-mb", type=float, default=MEM_LIMIT_MB,
                    help="working-set limit in MB before status memory_limit (B9)")
    args = ap.parse_args(argv)
    meta = run(parse_pairs(args.pairs), args.out, verify=not args.no_verify, cross=args.cross,
               redo_incomplete=args.redo_incomplete, time_limit=args.time_limit,
               memo_cap=args.memo_cap, mem_limit_mb=args.mem_limit_mb)
    return 0 if meta.get("exit_reason") == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())

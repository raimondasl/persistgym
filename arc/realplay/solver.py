"""A G50T level-1 solver: shortest action sequences that clear level 1 (option C,
``docs/g50t-causal-design.md``).

``solve(env_or_state, *, max_seconds, bound=True)`` finds, from a G50T state on level 1, the
length of the shortest action sequence that clears level 1, the set of every first action
that starts some shortest sequence, one shortest sequence (the witness), the number of
transitions expanded and the seconds taken. ``remaining`` and ``move_values`` give the
remaining length after a given first move, so that the extra length of any first move is
``1 + remaining(after the move) - length``. Nothing here touches the network; the engine is
the offline toolkit of ``arc/realplay/replay.py``.

Definitions (version ``DEFINITIONS_VERSION``), with the game source cited by line of
``arc_games/g50t/5849a774/g50t.py`` (the cached game file, read only):

**S1. Goal and actions.** Level 1 is cleared when the engine's ``levels_completed`` (the
game's ``_score``) reaches 1: ``G50t.step`` calls ``next_level()`` when the player stands on
the goal (``mrzduxdbbk`` -> ``safkknjslo``, L2516-2518 and L2833-2839). The actions are
ACTION1-ACTION5 (the game's ``available_actions=[1, 2, 3, 4, 5]``, L2793; ``G50TLevel1``
checks it) and RESET, which the harness always offers. A state with ``_score >= 1`` has
remaining length 0. The search's actions are fixed, in this order: ACTION1..ACTION5, RESET.

**S2. Restoring states.** A moment is restored by ``replay.replay_to`` (exact, SPEC D6). Every
transition then works on a ``copy.deepcopy`` of the game object (``copy_game``), stepped by
``perform_action(ActionInput(id=action, data={}), raw=True)``, which is what the toolkit's
``LocalEnvironmentWrapper.step`` does. The copy shares only objects the engine never mutates:
``_clean_levels`` (cloned from, never written) and the levels other than the current one
(``set_level`` and ``full_reset`` replace list entries, they never write into a level).
``tests/test_solver.py`` proves that copy-chained stepping gives the same outcomes as a fresh
replay from scratch on random action sequences.

**S3. Dedup by fingerprint, timer left out (the dominance argument).** ``fingerprint(game)`` is
a canonical hash of the whole object graph reachable from the game (attributes in sorted
order, lists and dicts in order, sets canonicalised by their members' hashes, shared objects
by first visit), except:
- ``_clean_levels`` and the levels other than the current one (constant, S2);
- ``_action`` (overwritten at the start of every action before it is read) and
  ``_full_reset`` (reset at the start of every action, only reported in the frame);
- ``_action_count``: ``handle_reset`` reads it only to choose a full reset over a level reset
  (``arcengine`` base_game.py ``handle_reset``). On level 1 both give the same level-1 start
  (the full reset re-clones every level and sets level 0, score 0; a level reset re-clones
  level 0); the tests check that both resets give the same fingerprint and frames;
- the timer: the counter ``ucorwtereb`` and the timer sprite's ``_x``. The counter rises by 1
  on every non-RESET action (L2826-2828), the timer bar moves one cell left on every even
  count (``tmwgfkaqxj``, L2844-2846), and the level is lost when ``-x > width``
  (``abjneovbvx``, L2848-2849, checked in ``ptayayjhqx`` before the win, L2829-2835). RESET
  re-creates the level with the counter at 0 (``on_set_level``, L2796-2802). Nothing else
  reads either value. So the bar's x is ``x0 - counter // 2`` (``key`` checks this and keeps
  any residual in the key), and two states that agree on everything but the counter behave
  identically under every action sequence, except that the one with the higher counter loses
  no later than the other, and both counters return to 0 at a RESET.

  **Dominance.** If states A and B share a fingerprint and ``counter(A) <= counter(B)``, every
  sequence that clears level 1 from B also clears it from A, so ``remaining(A) <=
  remaining(B)``. The search keys a node by ``(fingerprint, counter)``. A new node at depth d
  is dropped when a kept node of an *earlier* layer (depth < d) has the same fingerprint and a
  counter no higher: then ``d + remaining(B) > d' + remaining(A) >= L``, so the node lies on
  no shortest sequence, and neither the length nor the first-action set changes. Within one
  layer, only nodes equal in fingerprint *and* counter (the same state) are merged, by the
  union of their first-action sets; same-layer nodes that differ in the counter are both
  kept, since both could start a shortest sequence. ``tests/test_solver.py`` checks the
  argument against random continuations of states that share a fingerprint.

**S4. Dead states.** A GAME_OVER state accepts only RESET (``perform_action`` returns no frame
for any other action), and that RESET gives the same level-1 start as a RESET one action
earlier. So a sequence through a GAME_OVER state below the root is never shortest, and such
children are dropped. A GAME_OVER *root* is searched (its answer is RESET first).

**S5. The bound (admissible: never more than the true remaining length).** From the level-1
start, computed once (``Layout``): the lattice of player cells (the start plus multiples of
``jarvstobjt = 6``, L1847), a cell being walkable when the walk sprite (tag ``rsrdfsruqh``)
covers the player's centre, as ``rhvduhvfwn``/``xvkyljflji`` test it (L2644-2658); the goal
cell (``whftgckbcu`` + 1, L2516-2518); the button cell (the one ``lqtxaumfed``, L2111-2139);
the closed door's cells (the one ``yyzqramdhd``, L2179-2262, rotation 270, so it slides one
step right when open, ``hluvhlvimq``); ``d(c)``, the grid distance
from cell c to the goal with every door removed; ``db(c)``, the same distance from c to the
button; ``ds = d(start)``. In level 1, ``ds = 12`` and ``db(start) = 4``.
- *Moves.* ACTION1-4 move the player at most one lattice step to a walkable cell (``move``,
  L2677-2696). ACTION5 with a non-empty move log rewinds it and puts the player on the start
  (``pmlawcgvcp``, L2720-2726, and the controller's ``step``, L2728-2779); with an empty log
  it does nothing. RESET puts the
  player on the start. Level 1 has no enemies and no teleporters (``Layout`` checks it), so
  nothing else moves the player. Hence ``h1 = min(d(pos), 1 + ds)`` is a lower bound in every
  state: either the player walks to the goal from where it is, or some rewind or RESET first
  puts it on the start.
- *C1, no ghost.* The goal side of the level is cut off from the start by the door cells
  (``Layout`` checks the cut). The door is open only while its button's entity set is not
  empty (``lqtxaumfed.kzlgpmhyzf`` -> ``alyzsfkumg`` -> the door, L2123-2170; the door is not a
  toggle door, ``dpdubazedr`` false), and a move into a covered cell is refused
  (``vjpujwqrto``, L2651-2655). With no ghost and no enemy, the player is the only entity
  that can be in that set, the button is not next to a door cell, and leaving the button
  closes the door within the same action (the engine steps until the animations end). So,
  with no ghost, the player cannot enter a door cell, and no win comes before a rewind that
  creates a ghost. The bound uses C1 only in states whose button set holds no entity but the
  player and whose player is on the start side of the cut.
- *Exact ghosts.* A rewind with ``rlazdofsxb + 1 < 2`` slots (L2759-2773) creates a ghost
  whose path is the move log (``areahjypvy``: the successful moves since the last rewind,
  L2677-2680, length p). The ghost replays it from the start, one move per player move
  (L2681-2688). The log was walked by the player from the start with no ghost, so by C1 it
  never enters a door cell; the open door covers no walkable cell (``Layout`` checks it);
  walls do not change. So no ghost move is ever refused, and the ghost's cells are exactly
  the player's cells of that phase. The bound recomputes those cells from the log and uses
  them only when they end where the player (or the ghost) really is.
- *Door timing.* The player is in the door cell for at least one whole action: one move takes
  it in and a later move takes it out. If, in the action that takes it in, the ghost's move
  takes the ghost off the button, the door closes in that same action. It slides back one
  pixel per frame while the player slides in, and when it arrives it kills the player whose
  centre it covers (``yyzqramdhd.rdhwzvqqij``, L2223-2252, ``faggmbnvrz`` at L2246; the
  level is then lost, ``ptayayjhqx``). So the ghost must be on the button both before and
  after its move in that action: its cells ``min(k, n)`` and ``min(k + 1, n)`` of a path of n
  moves, k being the player's log length before the move. Two consecutive cells of a walk
  differ and the level has one button cell, so this needs ``k >= n`` and the ghost's *last*
  cell on the button. The tests replay a ghost that leaves the button as the player enters:
  the level is lost.
- *C2, no ghost.* The coming ghost's path is the log at the rewind, so the player must stand
  on the button when it rewinds: at least ``db(pos)`` more moves, the rewind, then at least
  ``ds`` from the start. Any other route (a RESET, or a ghost that does not end on the
  button and then a second rewind, which removes every ghost with 2 slots, L2761-2765)
  passes through the start with no ghost and an empty log, which costs at least ``1 + H0``
  with ``H0 = db(start) + 1 + ds``. So ``h = min(db(pos) + 1 + ds, 1 + H0)``. At the start:
  ``4 + 1 + 12 = 17``.
- *With a ghost* (one slot used; the next non-empty rewind removes it and returns to the
  start with no ghost and an empty log, as a RESET does): if the ghost's path does not end
  on the button, the door cannot be passed in this phase and ``h = 1 + H0``. Otherwise, by
  the door timing, the move into the door cell needs a log of at least n moves, so at
  least ``max(n - p, 0)`` successful moves come before it, then the move in, then at least
  ``dd = min d(door cell)`` moves to the goal: ``h = min(max(d(pos), max(n - p, 0) + 1 +
  dd), 1 + H0)``. A GAME_OVER state: ``1 + H0`` (only RESET).
- Both cases also need the button's entity set to hold nothing but the player and the
  ghost (a ghost removed while on the button would stay in the set, ``yfcuzfdcnj`` at L2039
  does not take it out, and hold the door open; the rewinds walk every ghost back to the
  start first, so this should not happen, but the bound does not rely on it).
- Any state that meets none of these conditions, and every state when a ``Layout`` check
  fails, gets ``h1``. ``bound="relaxed"`` uses ``h1`` everywhere; ``bound=False`` none.

  *Checks.* ``tests/test_solver.py`` checks that the bound never exceeds the true remaining
  length on sampled states (solved with ``h1`` or with no bound), that it gives the same
  length and first-action set, that the door-timing term is tight on a constructed state
  (14), and that a ghost leaving the button kills the player in the door. The unbounded
  search to depth 17 from the start, which the design names as the strongest check, does
  not fit in memory here: unbounded layers grow about 2.7 times per action, and depth 9
  already holds about 40,000 states (about 1.3 GB at about 33 KB each), so depth 17 would
  need terabytes.
  The unbounded checks therefore use states nearer the goal, as the design allows.

**S6. The search.** Breadth-first by layers, keyed as in S3, with iterative bounds: for
``B = max(1, h(root)), B + 1, ...``, a node at depth k is kept only if ``k + h(node) <= B``.
The first pass that finds a win gives the shortest length L (a node on any shortest sequence
has ``k + h <= L``, so no shortest sequence is cut, and a pass at ``B < L`` cannot find a
win, since a found sequence is real and has length at most B). The first-action set is the
union, over the winning layer's winning transitions, of the parents' first-action sets.
``bound=False`` runs one pass with no bound. Budgets: ``max_seconds`` (wall clock),
``max_nodes`` (transitions expanded; deterministic) and ``max_layer`` (states kept in one
layer, about 33 KB each, a memory guard; deterministic). On a budget stop the status is
``timeout``, ``reason`` names the budget, and ``lower_bound`` says how far the length is
known to reach (L >= it). Only two layers of states are alive at a time, the one being
expanded and the one being built, and ``max_layer`` bounds each, so states peak near
``2 * max_layer * 33 KB`` (about 1.3 GB at the default ``MAX_LAYER`` = 20,000, which keeps
one search process under 2.5 GB); earlier layers leave a fingerprint (16 bytes) and a
counter per state. A pass that ends with an empty layer
while the bound cut nothing proves there is no win (``unsolvable``); so does reaching
``max_length`` with no win (reason ``max_length``). From any level-1 state RESET and the
17-action start solution clear the level, so L <= 18 (``move_value``'s ``cap``).
"""

from __future__ import annotations

import copy
import hashlib
import time
from collections import deque
from collections.abc import Hashable, Iterable, Sequence
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol

import arc.no_dotenv_plugin  # noqa: F401  (must precede arc_agi: disables its .env loading)

# isort: split
import numpy as np
from arcengine import ActionInput, Camera, GameState

from arc.realplay import replay

DEFINITIONS_VERSION = "realplay-solver-2026-11-30.1"
GAME_ID = "g50t-5849a774"
ACTIONS = ("ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5", "RESET")
AVAILABLE_IDS = (1, 2, 3, 4, 5)
MAX_LENGTH = 60
MAX_LAYER = 20_000      # per layer; two are alive (S6): about 1.3 GB of states
INF = 10 ** 9

WIN, DEAD, LIVE = "win", "dead", "live"
SOLVED, TIMEOUT, UNSOLVABLE = "solved", "timeout", "unsolvable"


# ── The generic search (S3, S4, S6) ──────────────────────────────────────────


class Problem(Protocol):
    """What ``search`` needs. ``step`` never mutates its input state.

    ``key`` returns ``(fingerprint, counter)``: two states with one fingerprint must behave
    the same except that a higher counter never helps (S3). A ``dead`` state must be one whose
    only useful continuation is a RESET equal to a RESET from its parent (S4).
    """

    actions: tuple[str, ...]

    def step(self, state: Any, action: str) -> tuple[Any, str]: ...

    def key(self, state: Any) -> tuple[Hashable, int]: ...

    def h(self, state: Any) -> int: ...

    def is_won(self, state: Any) -> bool: ...


@dataclass(frozen=True)
class Result:
    """A search result (S6). ``first_actions`` is in action order; lengths count actions."""

    status: str                       # solved, timeout or unsolvable
    length: int | None
    first_actions: tuple[str, ...]
    witness: tuple[str, ...] | None
    nodes: int                        # transitions expanded, over all passes
    seconds: float
    lower_bound: int                  # the length is at least this (= length when solved)
    h_root: int | None
    bound: str                        # "strong", "relaxed" or "none"
    passes: tuple[tuple[int, int], ...] = ()   # (bound, nodes kept) per finished pass
    reason: str | None = None         # unsolvable: "exhausted" or "max_length";
    #                                   timeout: "max_seconds", "max_nodes" or "max_layer"

    def as_dict(self, *, timing: bool = True) -> dict:
        out = {"status": self.status, "length": self.length,
               "first_actions": list(self.first_actions),
               "witness": list(self.witness) if self.witness is not None else None,
               "nodes": self.nodes, "lower_bound": self.lower_bound, "h_root": self.h_root,
               "bound": self.bound, "passes": [list(p) for p in self.passes],
               "reason": self.reason}
        if timing:
            out["seconds"] = round(self.seconds, 3)
        return out


@dataclass
class _Node:
    state: Any
    first: frozenset | None
    path: tuple[str, ...]


class _Budget(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class _Clock:
    t0: float
    max_seconds: float | None
    max_nodes: int | None
    max_layer: int | None = MAX_LAYER
    nodes: int = 0

    def tick(self) -> None:
        if self.max_nodes is not None and self.nodes >= self.max_nodes:
            raise _Budget("max_nodes")
        if self.max_seconds is not None and time.perf_counter() - self.t0 > self.max_seconds:
            raise _Budget("max_seconds")
        self.nodes += 1

    def layer(self, size: int) -> None:
        if self.max_layer is not None and size > self.max_layer:
            raise _Budget("max_layer")


@dataclass
class _PassOut:
    kind: str                         # "win", "exhausted", "reached"
    depth: int                        # last finished layer (no win up to it)
    kept: int
    pruned: bool
    winners: frozenset = frozenset()
    witness: tuple[str, ...] | None = None


def _order(problem: Problem, names: Iterable[str]) -> tuple[str, ...]:
    names = set(names)
    return tuple(a for a in problem.actions if a in names)


def _one_pass(problem: Problem, root: Any, limit: int, use_h: bool, clock: _Clock,
              progress: list) -> _PassOut:
    """Layers 1..limit; with ``use_h``, keep a node at depth k only if ``k + h <= limit``."""
    fp0, c0 = problem.key(root)
    best: dict[Hashable, int] = {fp0: c0}
    layer: dict[tuple[Hashable, int], _Node] = {(fp0, c0): _Node(root, None, ())}
    kept = 1
    pruned = False
    for depth in range(limit):
        nxt: dict[tuple[Hashable, int], _Node] = {}
        winners: set[str] = set()
        witness = None
        for node in layer.values():
            for a in problem.actions:
                clock.tick()
                child, kind = problem.step(node.state, a)
                first = node.first if node.first is not None else frozenset((a,))
                if kind == WIN:
                    winners |= first
                    if witness is None:
                        witness = node.path + (a,)
                    continue
                if kind == DEAD:
                    continue
                if use_h and depth + 1 + problem.h(child) > limit:
                    pruned = True
                    continue
                fp, c = problem.key(child)
                old = best.get(fp)
                if old is not None and old <= c:
                    continue
                k = (fp, c)
                hit = nxt.get(k)
                if hit is not None:
                    hit.first = hit.first | first
                    continue
                nxt[k] = _Node(child, first, node.path + (a,))
                clock.layer(len(nxt))
        if winners:
            return _PassOut("win", depth, kept, pruned, frozenset(winners), witness)
        progress[0] = max(progress[0], depth + 1)
        if not nxt:
            return _PassOut("exhausted", depth + 1, kept, pruned)
        for fp, c in nxt:
            old = best.get(fp)
            if old is None or c < old:
                best[fp] = c
        kept += len(nxt)
        layer = nxt
    return _PassOut("reached", limit, kept, pruned)


def search(problem: Problem, root: Any, *, max_seconds: float | None = None,
           max_nodes: int | None = None, max_layer: int | None = MAX_LAYER,
           bound: bool = True, min_length: int = 0, max_length: int = MAX_LENGTH,
           bound_name: str | None = None) -> Result:
    """The S6 search from ``root``. ``min_length`` is the caller's claim that L >= it."""
    clock = _Clock(time.perf_counter(), max_seconds, max_nodes, max_layer)
    name = bound_name or ("strong" if bound else "none")
    if problem.is_won(root):
        return Result(SOLVED, 0, (), (), 0, time.perf_counter() - clock.t0, 0, 0, name)
    h0 = problem.h(root) if bound else None
    proven = max((h0 or 0) - 1, min_length - 1, 0)     # no win of length <= proven
    passes: list[tuple[int, int]] = []
    limits = range(max(1, proven + 1), max_length + 1) if bound else [max_length]

    def result(status: str, **kw: Any) -> Result:
        return Result(status=status, nodes=clock.nodes,
                      seconds=time.perf_counter() - clock.t0, h_root=h0, bound=name,
                      passes=tuple(passes), **kw)

    for limit in limits:
        progress = [0]
        try:
            out = _one_pass(problem, root, limit, bound, clock, progress)
        except _Budget as stop:
            if not bound:
                proven = max(proven, progress[0])
            return result(TIMEOUT, length=None, first_actions=(), witness=None,
                          lower_bound=proven + 1, reason=stop.reason)
        passes.append((limit, out.kept))
        if out.kind == "win":
            length = out.depth + 1
            return result(SOLVED, length=length, first_actions=_order(problem, out.winners),
                          witness=out.witness, lower_bound=length)
        if out.kind == "exhausted" and not out.pruned:
            return result(UNSOLVABLE, length=None, first_actions=(), witness=None,
                          lower_bound=max_length + 1, reason="exhausted")
        proven = max(proven, limit)
    return result(UNSOLVABLE, length=None, first_actions=(), witness=None,
                  lower_bound=max_length + 1, reason="max_length")


# ── G50T state handling (S2, S3) ─────────────────────────────────────────────


def game_of(env_or_state: Any) -> Any:
    """The game object of a ``replay.Replayed``, a ``replay.Env``, a toolkit wrapper or a game."""
    obj = env_or_state
    if isinstance(obj, replay.Replayed):
        if not obj.exact or obj.env is None:
            raise ValueError(f"{obj.guid} s={obj.s}: the moment did not replay exactly")
        obj = obj.env
    if isinstance(obj, replay.Env):
        obj = obj.wrapper
    return getattr(obj, "_game", obj)


def copy_game(game: Any) -> Any:
    """``copy.deepcopy`` of a game, sharing only the objects the engine never mutates (S2).

    Shared: ``_clean_levels`` and its levels, the levels other than the current one, and the
    last ``ActionInput`` (the engine stores it and reads its id and data, never writes it).
    """
    memo: dict[int, Any] = {id(game._clean_levels): game._clean_levels}
    for level in game._clean_levels:
        memo[id(level)] = level
    for i, level in enumerate(game._levels):
        if i != game._current_level_index:
            memo[id(level)] = level
    last = getattr(game, "_action", None)
    if last is not None:
        memo[id(last)] = last
    return copy.deepcopy(game, memo)


_INPUTS: dict[str, ActionInput] = {}


def action_input(label: str) -> ActionInput:
    """The ``ActionInput`` of a label, built once and shared (never mutated, see copy_game)."""
    hit = _INPUTS.get(label)
    if hit is None:
        action, data = replay.parse_label(label)
        hit = _INPUTS[label] = ActionInput(id=action, data=data or {})
    return hit


def after(game: Any, label: str) -> tuple[Any, Any]:
    """A copy of ``game`` after the action ``label``, and the engine's raw frame data."""
    new = copy_game(game)
    frame = new.perform_action(action_input(label), raw=True)
    return new, frame


class FastCamera(Camera):
    """A camera that skips drawing: ``render`` returns one shared blank frame.

    ``Camera.render`` only reads the sprites and returns a new array (``arcengine``
    camera.py ``render``/``_raw_render``); the game logic never reads a frame, so the search
    states, which nobody looks at, skip it. ``perform_action`` still calls
    ``current_level.get_sprites()`` as before. ``fingerprint`` treats this class as
    ``Camera``, and the tests check that fast stepping gives the same fingerprints, counters
    and outcomes as normal stepping.
    """

    _BLANK = np.zeros((64, 64), dtype=np.int8)

    def render(self, sprites: Any) -> np.ndarray:
        return self._BLANK


def fast_copy(game: Any) -> Any:
    """A copy of ``game`` whose camera is a ``FastCamera`` (for search states only)."""
    new = copy_game(game)
    if type(new._camera) is Camera:
        new._camera.__class__ = FastCamera
    return new


def kind_of(game: Any) -> str:
    if game._score >= 1:
        return WIN
    if game._state == GameState.GAME_OVER:
        return DEAD
    return LIVE


_GAME_SKIP = frozenset({"_clean_levels", "_action", "_action_count", "_full_reset",
                        "ucorwtereb"})
_ATOMS = (bool, int, float, str, type(None))


def fingerprint(game: Any) -> str:
    """The S3 canonical hash of the game's object graph, timer and constants left out."""
    memo: dict[int, int] = {}
    parts: list = []
    timer_id = id(game.twyixucrqi)
    current = game._levels[game._current_level_index]

    def walk(o: Any) -> None:
        if isinstance(o, Enum):
            parts.append(("E", type(o).__qualname__, o.name))
            return
        if isinstance(o, _ATOMS):
            parts.append((type(o).__name__, o))
            return
        if isinstance(o, np.generic):
            parts.append(("N", str(o.dtype), o.item()))
            return
        if isinstance(o, np.ndarray):
            parts.append(("A", o.shape, str(o.dtype),
                          hashlib.blake2b(o.tobytes(), digest_size=12).hexdigest()))
            return
        oid = id(o)
        if oid in memo:
            parts.append(("R", memo[oid]))
            return
        memo[oid] = len(memo)
        if isinstance(o, (list, tuple)):
            parts.append(("L" if isinstance(o, list) else "T", len(o)))
            for x in o:
                walk(x)
            return
        if isinstance(o, dict):
            parts.append(("D", len(o)))
            for k, v in o.items():        # insertion order is state (iteration order)
                walk(k)
                walk(v)
            return
        if isinstance(o, FastCamera):
            o_name = "Camera"
        else:
            o_name = None
        if isinstance(o, (set, frozenset)):
            subs = []
            for x in o:                   # canonical: members' sub-hashes, sorted
                start, snap = len(parts), dict(memo)
                walk(x)
                subs.append(repr(parts[start:]))
                del parts[start:]
                memo.clear()
                memo.update(snap)
            parts.append(("S", tuple(sorted(subs))))
            return
        attrs = getattr(o, "__dict__", None)
        if attrs is None:
            raise TypeError(f"fingerprint: no rule for {type(o).__qualname__}")
        parts.append(("C", o_name or type(o).__qualname__))
        for k in sorted(attrs):
            if o is game:
                if k in _GAME_SKIP:
                    continue
                if k == "_levels":
                    parts.append(k)
                    walk(current)
                    continue
            elif oid == timer_id and k == "_x":
                continue
            parts.append(k)
            walk(attrs[k])

    walk(game)
    return hashlib.blake2b(repr(parts).encode("utf-8"), digest_size=16).hexdigest()


def timer_residual(game: Any) -> int:
    """The timer bar's x minus ``-counter // 2`` (0 in every reachable level-1 state, S3)."""
    return game.twyixucrqi.x + game.ucorwtereb // 2


# ── The S5 layout and bound ───────────────────────────────────────────────────


Cell = tuple[int, int]
_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


@dataclass(frozen=True)
class Layout:
    """The level-1 facts the bound uses, computed from the level-1 start (S5)."""

    step: int
    start: Cell
    goal: Cell
    cells: frozenset                     # walkable lattice cells, doors ignored
    door_cells: frozenset
    button_cells: frozenset
    dist_goal: dict = field(repr=False)  # cell -> relaxed distance to the goal
    dist_button: dict = field(repr=False)  # cell -> relaxed distance to the button
    goal_side: frozenset = field(repr=False)
    db: int = INF                        # start -> button, relaxed
    ds: int = INF                        # start -> goal, relaxed
    dd: int = INF                        # door cell -> goal, relaxed (the minimum)
    strong: bool = False                 # every C1/C2 check holds
    checks: dict = field(default_factory=dict)

    @property
    def h0(self) -> int:
        return self.db + 1 + self.ds


def _bfs(sources: Iterable[Cell], cells: frozenset, step: int) -> dict[Cell, int]:
    dist = {s: 0 for s in sources if s in cells}
    queue = deque(dist)
    while queue:
        x, y = queue.popleft()
        for dx, dy in _STEPS:
            n = (x + dx * step, y + dy * step)
            if n in cells and n not in dist:
                dist[n] = dist[(x, y)] + 1
                queue.append(n)
    return dist


def _covers(sprite_entity: Any, cell: Cell, pw: int, ph: int) -> bool:
    """Whether ``sprite_entity`` covers the centre of a player at ``cell`` (``xvkyljflji``)."""
    return sprite_entity.esidlbhbhw(cell[0] + pw // 2, cell[1] + ph // 2) != -1


def compute_layout(start_game: Any) -> Layout:
    """The S5 layout of a level-1 start state (used read only)."""
    g = start_game
    c = g.vgwycxsxjz
    p = c.dzxunlkwxt
    step = 6
    pw, ph = p.width, p.height
    start = (c.yugzlzepkr, c.vgpdqizwwm)
    goal = (c.whftgckbcu.x + 1, c.whftgckbcu.y + 1)
    lattice = [(x, y) for x in range(start[0] % step - step, 64 + step, step)
               for y in range(start[1] % step - step, 64 + step, step)]
    cells = frozenset(q for q in lattice if _covers(c.afbbgvkpip, q, pw, ph))
    doors = list(c.uwxkstolmf)
    buttons = list(c.hamayflsib)
    door_cells = frozenset(q for q in cells for d in doors if _covers(d, q, pw, ph))
    button_cells = frozenset(q for q in cells for b in buttons if _covers(b, q, pw, ph))
    dist_goal = _bfs([goal], cells, step)
    goal_side = frozenset(_bfs([goal], cells - door_cells, step))
    near_door = {(x + dx * step, y + dy * step) for x, y in door_cells for dx, dy in _STEPS}
    db_map = _bfs(button_cells, cells, step)
    door_cls = type(doors[0]).__name__ if len(doors) == 1 else None
    open_cells = _open_door_cells(g, cells, pw, ph) if door_cls == "yyzqramdhd" else None
    checks = {
        "level_1": g._current_level_index == 0 and g._score == 0,
        "start_is_player": (p.x, p.y) == start,
        "no_enemies": not c.kgvnkyaimw,
        "no_ghosts": not c.rloltuowth,
        "one_button_no_teleporter": (len(buttons) == 1
                                     and type(buttons[0]).__name__ == "lqtxaumfed"),
        "one_sliding_door": (door_cls == "yyzqramdhd" and not doors[0].dpdubazedr),
        "two_slots": len(c.drofvwhbxb) == 2,
        "door_cells": bool(door_cells),
        "goal_reachable": start in dist_goal,
        "door_cuts_goal_side": start not in goal_side and bool(button_cells)
        and not (button_cells & goal_side),
        "button_not_by_door": not (button_cells & (door_cells | near_door)),
        "open_door_covers_no_cell": open_cells == frozenset(),
        "lattice_step": step == _jarvstobjt(g),
    }
    return Layout(step=step, start=start, goal=goal, cells=cells, door_cells=door_cells,
                  button_cells=button_cells, dist_goal=dist_goal, dist_button=db_map,
                  goal_side=goal_side,
                  db=db_map.get(start, INF), ds=dist_goal.get(start, INF),
                  dd=min((dist_goal.get(q, INF) for q in door_cells), default=INF),
                  strong=all(checks.values()), checks=checks)


def _open_door_cells(game: Any, cells: frozenset, pw: int, ph: int) -> frozenset:
    """The walkable cells the door covers when open (slid by one step, ``kzlgpmhyzf``)."""
    g = copy_game(game)
    door = g.vgwycxsxjz.uwxkstolmf[0]
    dx, dy = door.hluvhlvimq()
    step = _jarvstobjt(g)
    door.xmdjbwrpmv.set_position(door.x + dx * step, door.y + dy * step)
    return frozenset(q for q in cells if _covers(door, q, pw, ph))


def _jarvstobjt(game: Any) -> int | None:
    """The game module's move step (``jarvstobjt``), read from the class's globals."""
    return type(game).step.__globals__.get("jarvstobjt")


def _cells_of(layout: Layout, moves: Sequence[tuple[int, int]]) -> list[Cell]:
    """The cells of a walk from the start along ``moves`` (unit (dx, dy) steps)."""
    x, y = layout.start
    out = [(x, y)]
    for dx, dy in moves:
        x, y = x + dx * layout.step, y + dy * layout.step
        out.append((x, y))
    return out


def bound_value(layout: Layout, game: Any, mode: str = "strong") -> int:
    """The S5 lower bound on the actions left to clear level 1 from ``game``."""
    if game._score >= 1:
        return 0
    strong = mode == "strong" and layout.strong and game._current_level_index == 0
    if game._state == GameState.GAME_OVER:
        return 1 + (layout.h0 if strong else layout.ds)
    c = game.vgwycxsxjz
    player = c.dzxunlkwxt
    pos = (player.x, player.y)
    d = layout.dist_goal.get(pos, INF)
    h1 = min(d, 1 + layout.ds)
    if not strong or pos in layout.goal_side or pos in layout.door_cells:
        return h1
    walk = _cells_of(layout, c.areahjypvy)
    if walk[-1] != pos:
        return h1
    reset_route = 1 + layout.h0
    buttons = layout.button_cells
    p = len(c.areahjypvy)
    if len(buttons) != 1:
        return h1
    if not c.rloltuowth:                                   # C1, C2
        if c.rlazdofsxb != 0 or any(e is not player for e in c.hamayflsib[0].vbqvjbxkfm):
            return h1
        to_button = layout.dist_button.get(pos, INF)
        return min(to_button + 1 + layout.ds, reset_route)
    if len(c.rloltuowth) != 1 or c.rlazdofsxb + 1 != len(c.drofvwhbxb):
        return h1
    (ghost, path), = c.rloltuowth.items()
    if any(e is not player and e is not ghost for e in c.hamayflsib[0].vbqvjbxkfm):
        return h1
    gwalk = _cells_of(layout, path)
    if gwalk[min(p, len(path))] != (ghost.x, ghost.y):
        return h1
    if gwalk[-1] not in buttons:
        return reset_route
    door_timing = max(len(path) - p, 0) + 1 + layout.dd
    return min(max(d, door_timing), reset_route)


_LAYOUTS: dict[str, Layout] = {}


def layout_for(game: Any) -> Layout:
    """The level-1 layout, from a RESET copy of ``game`` (cached per game class)."""
    name = f"{type(game).__module__}.{type(game).__qualname__}"
    if name not in _LAYOUTS:
        start, _ = after(game, "RESET")
        if start._current_level_index != 0:
            raise ValueError("RESET did not give level 1")
        _LAYOUTS[name] = compute_layout(start)
    return _LAYOUTS[name]


class G50TLevel1:
    """The ``Problem`` of clearing G50T level 1 (S1-S5)."""

    actions = ACTIONS

    def __init__(self, game: Any, mode: str = "strong") -> None:
        if tuple(int(a) for a in game._available_actions) != AVAILABLE_IDS:
            raise ValueError(f"available actions {game._available_actions}, expected "
                             f"{list(AVAILABLE_IDS)} (S1)")
        if mode not in ("strong", "relaxed"):
            raise ValueError(f"bound mode {mode!r}")
        self.mode = mode
        self.layout = layout_for(game)
        self.start, _ = after(fast_copy(game), "RESET")

    def step(self, game: Any, action: str) -> tuple[Any, str]:
        """One transition on a copy. RESET gives the shared level-1 start (S3: a full and a
        level reset give the same level-1 state; search states are never mutated)."""
        if action == "RESET":
            return self.start, LIVE
        new, _ = after(game, action)
        return new, kind_of(new)

    def key(self, game: Any) -> tuple[Hashable, int]:
        residual = timer_residual(game)
        fp = fingerprint(game)
        return (fp if residual == 0 else (fp, residual)), int(game.ucorwtereb)

    def h(self, game: Any) -> int:
        return bound_value(self.layout, game, self.mode)

    def is_won(self, game: Any) -> bool:
        return game._score >= 1


# ── The public API ────────────────────────────────────────────────────────────


def _mode(bound: bool | str) -> tuple[bool, str]:
    if bound is True or bound == "strong":
        return True, "strong"
    if bound == "relaxed":
        return True, "relaxed"
    if bound is False or bound == "none":
        return False, "relaxed"
    raise ValueError(f"bound={bound!r}: True, 'relaxed' or False")


def check_witness(game: Any, witness: Sequence[str]) -> bool:
    """Whether ``witness`` clears level 1 from ``game`` at its last action and not before."""
    g = game
    for i, label in enumerate(witness):
        g, _ = after(g, label)
        won = g._score >= 1
        if won != (i == len(witness) - 1):
            return False
    return True


def solve(env_or_state: Any, *, max_seconds: float | None, bound: bool | str = True,
          max_nodes: int | None = None, max_layer: int | None = MAX_LAYER,
          min_length: int = 0, max_length: int = MAX_LENGTH) -> Result:
    """The shortest way to clear level 1 from a G50T state (S1-S6); the input is not changed.

    ``env_or_state``: a ``replay.Replayed`` (it must have replayed exactly), a ``replay.Env``,
    a toolkit wrapper or a game object. ``bound``: True (S5's bound), ``"relaxed"`` (``h1``
    only) or False (no bound). ``min_length`` is the caller's claim that the length is at
    least that much. A solved result's witness is replayed on a copy of the input and must
    clear level 1 at its last action and not before.
    """
    game = copy_game(game_of(env_or_state))
    use_h, mode = _mode(bound)
    problem = G50TLevel1(game, mode)
    name = mode if use_h else "none"
    res = search(problem, fast_copy(game), max_seconds=max_seconds, max_nodes=max_nodes,
                 max_layer=max_layer, bound=use_h, min_length=min_length,
                 max_length=max_length, bound_name=name)
    if res.status == SOLVED and res.length and not check_witness(game, res.witness):
        raise AssertionError(f"solver witness does not clear level 1: {res.witness}")
    return res


def remaining(state_after_action: Any, **kw: Any) -> Result:
    """``solve`` on a state reached by a first move: its length is the remaining length."""
    kw.setdefault("max_seconds", None)
    return solve(state_after_action, **kw)


def remaining_after(env_or_state: Any, label: str, **kw: Any) -> Result:
    """The remaining length after the first move ``label`` (``solve`` on a copy after it).

    The extra length of that first move is ``1 + result.length - solve(state).length``.
    """
    new, _ = after(game_of(env_or_state), label)
    return remaining(new, **kw)


def move_value(game: Any, label: str, root: Result, *, cap: int | None = None,
               max_seconds: float | None = None, max_nodes: int | None = None,
               max_layer: int | None = MAX_LAYER, bound: bool | str = True) -> dict:
    """The remaining length after first move ``label`` and its extra length over ``root``.

    ``extra = 1 + remaining - root.length`` (0 for an optimal first move). A move in
    ``root.first_actions`` has remaining ``root.length - 1`` with no search. Any other move
    has remaining >= ``root.length`` (it starts no shortest sequence), so that is passed on as
    ``min_length``. ``cap`` is a known upper bound on any level-1 state's remaining length
    (1 + the start's length, via RESET): if ``root.length >= cap`` the remaining length is
    ``cap`` with no search, and a search never looks past ``cap``.

    The dict always has ``extra_lo`` and ``extra_hi``: both equal ``extra`` when the value is
    known; after a search timeout ``extra_lo`` comes from the search's lower bound and
    ``extra_hi`` from ``cap`` (None without a cap), and ``extra`` is None.
    """
    if root.status != SOLVED:
        raise ValueError("move_value needs a solved root")
    L = root.length
    g = game_of(game)

    def known(remaining_len: int, how: str, nodes: int) -> dict:
        extra = 1 + remaining_len - L
        return {"label": label, "status": SOLVED, "remaining": remaining_len, "extra": extra,
                "extra_lo": extra, "extra_hi": extra, "how": how, "nodes": nodes}

    if label in root.first_actions:
        return known(L - 1, "optimal", 0)
    new, _ = after(g, label)
    if new._score >= 1:     # a win in one move would be optimal: root.length == 1
        raise AssertionError(f"{label} clears level 1 but is not in the first-action set")
    if cap is not None and L >= cap:
        return known(cap, "cap", 0)
    res = remaining(new, max_seconds=max_seconds, max_nodes=max_nodes, max_layer=max_layer,
                    bound=bound, min_length=L,
                    max_length=cap if cap is not None else MAX_LENGTH)
    if res.status == UNSOLVABLE:
        raise AssertionError(f"{label}: no way to clear level 1 within {res.lower_bound - 1} "
                             "actions, though RESET and the start's solution would")
    if res.status != SOLVED:
        return {"label": label, "status": res.status, "remaining": None, "extra": None,
                "extra_lo": 1 + res.lower_bound - L,
                "extra_hi": 1 + cap - L if cap is not None else None,
                "lower_bound": res.lower_bound, "reason": res.reason, "how": "search",
                "nodes": res.nodes}
    return known(res.length, "search", res.nodes)


def move_values(game: Any, root: Result, labels: Sequence[str] = ACTIONS, **kw: Any) -> dict:
    """``move_value`` for each label, as ``{label: dict}``."""
    return {label: move_value(game, label, root, **kw) for label in labels}


def start_state() -> Any:
    """A fresh G50T game at the level-1 start (offline, from the cache's game files)."""
    env = replay.make_env(GAME_ID)
    env.reset()
    return env.wrapper._game


def start_length(*, max_seconds: float | None = None, max_nodes: int | None = None,
                 bound: bool | str = True) -> Result:
    """The level-1 start's result (17 actions, ACTION4 first, per the scratch probe)."""
    return solve(start_state(), max_seconds=max_seconds, max_nodes=max_nodes, bound=bound)


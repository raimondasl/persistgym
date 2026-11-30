"""Tests of arc/realplay/solver.py: the generic search against exhaustive BFS on synthetic
games, and the G50T level-1 solver (S1-S6) on the cached game files.

The synthetic games need nothing cached. The G50T tests skip when ``PERSISTGYM_RAW_DIR`` has
no G50T game files (the copy-equals-replay test on a recorded moment also needs its
recording).
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from typing import ClassVar

import numpy as np
import pytest
from arcengine import GameState

from arc.realplay import io, observe, replay
from arc.realplay import solver as S

R, L, U, D, X = "ACTION4", "ACTION3", "ACTION1", "ACTION2", "ACTION5"
MOVES = ("ACTION1", "ACTION2", "ACTION3", "ACTION4", "ACTION5")
REC_GUID, REC_S = "c322dbc5-0164-41fe-bfce-95af3b741a6e", 60


# ── A synthetic game against exhaustive BFS ───────────────────────────────────


@dataclass(frozen=True)
class GState:
    x: int
    y: int
    key: bool
    t: int
    dead: bool = False


class Grid:
    """A key-and-door grid with a timer: lose when the counter passes T, checked before the
    win (as G50T does). RESET returns to the start with the counter at 0. The fingerprint
    leaves the counter out, and a lower counter never hurts (S3)."""

    actions = ("U", "D", "L", "R", "K", "RESET")
    _D: ClassVar[dict] = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}

    def __init__(self, w: int, h: int, walls: set, start: tuple, keycell: tuple,
                 goal: tuple, T: int) -> None:
        self.width, self.height, self.walls = w, h, walls
        self.start_xy, self.keycell, self.goal, self.T = start, keycell, goal, T
        self.start = GState(*start, False, 0)

    def step(self, s: GState, a: str) -> tuple[GState, str]:
        if a == "RESET":
            return self.start, S.LIVE
        if s.dead:
            return s, S.DEAD
        x, y, key = s.x, s.y, s.key
        if a in self._D:
            nx, ny = x + self._D[a][0], y + self._D[a][1]
            if (0 <= nx < self.width and 0 <= ny < self.height
                    and (nx, ny) not in self.walls):
                x, y = nx, ny
        elif a == "K" and (x, y) == self.keycell:
            key = True
        t = s.t + 1
        if t > self.T:
            return GState(x, y, key, t, True), S.DEAD
        if key and (x, y) == self.goal:
            return GState(x, y, key, t), S.WIN
        return GState(x, y, key, t), S.LIVE

    def key(self, s: GState):
        return (s.x, s.y, s.key, s.dead), s.t

    def _walk(self, x: int, y: int, key: bool) -> int:
        def md(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])
        if key:
            return md((x, y), self.goal)
        return md((x, y), self.keycell) + md(self.keycell, self.goal)

    def h(self, s: GState) -> int:
        reset = 1 + self._walk(*self.start_xy, False)
        if s.dead:
            return reset
        return min(self._walk(s.x, s.y, s.key), reset)

    def is_won(self, s: GState) -> bool:
        return s.key and (s.x, s.y) == self.goal and not s.dead


def exhaustive(game: Grid, root: GState) -> tuple[int | None, tuple[str, ...]]:
    """Shortest length and optimal first-action set by BFS over every reachable state."""
    if game.is_won(root):
        return 0, ()
    WIN = "WIN"
    edges: dict = {}
    seen = {root}
    queue = deque([root])
    while queue:
        s = queue.popleft()
        edges[s] = {}
        for a in game.actions:
            child, kind = game.step(s, a)
            node = WIN if kind == S.WIN else child
            edges[s][a] = node
            if node != WIN and node not in seen:
                seen.add(node)
                queue.append(node)
    back: dict = {}
    for s, out in edges.items():
        for node in out.values():
            back.setdefault(node, set()).add(s)
    dist = {WIN: 0}
    queue = deque([WIN])
    while queue:
        n = queue.popleft()
        for p in back.get(n, ()):
            if p not in dist:
                dist[p] = dist[n] + 1
                queue.append(p)
    if root not in dist:
        return None, ()
    length = dist[root]
    first = tuple(a for a in game.actions
                  if edges[root][a] in dist and 1 + dist[edges[root][a]] == length)
    return length, first


def _random_grid(rng: random.Random) -> Grid:
    w, h = rng.randint(2, 5), rng.randint(2, 4)
    cells = [(x, y) for x in range(w) for y in range(h)]
    rng.shuffle(cells)
    start, keycell, goal = cells[:3]
    walls = {c for c in cells[3:] if rng.random() < 0.25}
    return Grid(w, h, walls, start, keycell, goal, rng.randint(3, 25))


def test_synthetic_search_matches_exhaustive_bfs():
    rng = random.Random(20261130)
    checked = unsolvable = differing_t = 0
    for _ in range(300):
        game = _random_grid(rng)
        root = game.start
        for _ in range(rng.randint(0, 12)):
            child, kind = game.step(root, rng.choice(game.actions[:5]))
            if kind == S.WIN:
                break
            root = child
        length, first = exhaustive(game, root)
        for bound in (True, False):
            res = S.search(game, root, bound=bound, max_length=80)
            if length is None:
                assert res.status == S.UNSOLVABLE, (game.__dict__, root, res)
                continue
            assert res.status == S.SOLVED, (game.__dict__, root, res)
            assert res.length == length, (game.__dict__, root, res, length)
            assert res.first_actions == first, (game.__dict__, root, res, first)
            if length:
                assert res.witness[0] in first and len(res.witness) == length
                s = root
                for i, a in enumerate(res.witness):
                    s, kind = game.step(s, a)
                    assert (kind == S.WIN) == (i == length - 1)
        checked += length is not None
        unsolvable += length is None
        differing_t += root.t > 0
    assert checked > 150 and unsolvable > 5 and differing_t > 100


def test_synthetic_dead_root_and_won_root():
    game = Grid(3, 1, set(), (0, 0), (1, 0), (2, 0), T=3)
    assert exhaustive(game, game.start) == (3, ("R",))
    dead = game.start
    for _ in range(4):
        dead, kind = game.step(dead, "L")
    assert kind == S.DEAD
    res = S.search(game, dead)
    assert (res.length, res.first_actions) == exhaustive(game, dead) == (4, ("RESET",))
    won = GState(2, 0, True, 1)
    assert S.search(game, won).length == 0


def test_synthetic_budgets_stop_with_a_reason():
    game = Grid(5, 4, set(), (0, 0), (4, 3), (0, 3), T=40)
    res = S.search(game, game.start, bound=False, max_nodes=10)
    assert res.status == S.TIMEOUT and res.reason == "max_nodes" and res.nodes == 10
    res = S.search(game, game.start, bound=False, max_layer=2)
    assert res.status == S.TIMEOUT and res.reason == "max_layer"
    assert 1 <= res.lower_bound <= exhaustive(game, game.start)[0]


# ── G50T ──────────────────────────────────────────────────────────────────────


def _have_g50t() -> bool:
    return (io.games_dir() / "g50t" / "5849a774").is_dir()


g50t = pytest.mark.skipif(not _have_g50t(), reason="G50T game files not cached")


@pytest.fixture(scope="module")
def g0():
    return S.start_state()


def run(g, seq):
    for a in seq:
        g, _ = S.after(g, a)
    return g


def full_state(g) -> tuple:
    return (S.fingerprint(g), g.ucorwtereb, g.twyixucrqi.x, g._action_count, g._score,
            g._state, g._current_level_index)


def _random_seq(rng: random.Random, n: int) -> list[str]:
    weights = [3, 3, 3, 3, 2, 1]
    return rng.choices(S.ACTIONS, weights=weights, k=n)


def _frames_equal(a, b) -> bool:
    fa, fb = observe.frames_of(a), observe.frames_of(b)
    return len(fa) == len(fb) and all(np.array_equal(x, y) for x, y in zip(fa, fb, strict=True))


def _check_chain_against_env(env: replay.Env, seq: list[str]) -> None:
    """The copy chain from ``env``'s state equals stepping ``env`` itself, a replay from
    scratch; each copy leaves its parent and its sibling branches untouched (D6)."""
    g = S.copy_game(S.game_of(env))
    for label in seq:
        before = full_state(g)
        sibling, _ = S.after(g, "ACTION2" if label != "ACTION2" else "ACTION3")
        sib_state = full_state(sibling)
        child, frame = S.after(g, label)
        action, data = replay.parse_label(label)
        want = env.step(action, data)
        assert full_state(g) == before
        assert full_state(sibling) == sib_state
        assert _frames_equal(frame, want)
        assert observe.status(frame) == observe.status(want)
        assert full_state(child) == full_state(env.wrapper._game)
        g = child


@g50t
def test_copy_equals_replay_from_the_start():
    rng = random.Random(7)
    for _ in range(4):
        env = replay.make_env(S.GAME_ID)
        env.reset()
        _check_chain_against_env(env, _random_seq(rng, 60))


@g50t
def test_copy_equals_replay_from_a_recorded_moment():
    if not io.recording_path(S.GAME_ID, REC_GUID).exists():
        pytest.skip("G50T recording not cached")
    rng = random.Random(8)
    for _ in range(2):
        rep = replay.replay_to(S.GAME_ID, REC_GUID, REC_S)
        assert rep.exact
        _check_chain_against_env(rep.env, _random_seq(rng, 40))


@g50t
def test_fast_camera_gives_the_same_states(g0):
    rng = random.Random(9)
    for _ in range(3):
        slow, fast = g0, S.fast_copy(g0)
        assert full_state(slow) == full_state(fast)
        for label in _random_seq(rng, 50):
            slow, _ = S.after(slow, label)
            fast, _ = S.after(fast, label)
            assert full_state(slow) == full_state(fast)
            assert S.kind_of(slow) == S.kind_of(fast)
            assert S.timer_residual(slow) == 0


@g50t
def test_full_and_level_reset_give_the_shared_start(g0):
    full, f_frame = S.after(g0, "RESET")          # _action_count 0: a full reset
    assert full._full_reset and full._action_count == 0
    rng = random.Random(10)
    starts = []
    for n in (1, 5, 20, 140):
        g = run(g0, _random_seq(rng, n) if n < 140 else ["ACTION1"] * n)
        level, l_frame = S.after(g, "RESET")
        assert _frames_equal(f_frame, l_frame)
        starts.append(level)
    assert any(not s._full_reset for s in starts)
    problem = S.G50TLevel1(g0)
    for s in [full, *starts]:
        assert S.fingerprint(s) == S.fingerprint(problem.start) == S.fingerprint(g0)
        assert s.ucorwtereb == 0 and problem.key(s) == problem.key(problem.start)


def _bump(g):
    """A non-RESET action that changes nothing but the counter and timer, or None."""
    for a in ("ACTION1", "ACTION2", "ACTION3", "ACTION4"):
        b, _ = S.after(g, a)
        if S.fingerprint(b) == S.fingerprint(g) and b.ucorwtereb == g.ucorwtereb + 1:
            return a
    return None


@g50t
def test_dominance_on_random_continuations(g0):
    """S3: same fingerprint, lower counter: everything B can do, A does no later."""
    rng = random.Random(11)
    pairs = 0
    b_died_first = 0
    while pairs < 20:
        a_state = run(g0, _random_seq(rng, rng.randint(0, 25)))
        if S.kind_of(a_state) != S.LIVE:
            continue
        bump = _bump(a_state)
        if bump is None:
            continue
        if rng.random() < 0.4:      # near the timer's end
            a_state = run(a_state, [bump] * rng.randint(90, 115))
            if S.kind_of(a_state) != S.LIVE:
                continue
        b_state = run(a_state, [bump] * rng.randint(1, 30))
        if S.kind_of(b_state) != S.LIVE:    # the bumps ran B's timer out
            continue
        pairs += 1
        assert S.fingerprint(a_state) == S.fingerprint(b_state)
        for _ in range(2):
            a, b = a_state, b_state
            for label in _random_seq(rng, 30):
                a, _ = S.after(a, label)
                b, _ = S.after(b, label)
                ka, kb = S.kind_of(a), S.kind_of(b)
                if kb == S.WIN:
                    assert ka == S.WIN
                if ka == S.DEAD:
                    assert kb == S.DEAD
                if ka == S.LIVE and kb == S.LIVE:
                    assert S.fingerprint(a) == S.fingerprint(b)
                    assert a.ucorwtereb <= b.ucorwtereb
                if ka != S.LIVE or kb != S.LIVE:
                    b_died_first += ka == S.LIVE and kb == S.DEAD
                    break
    assert b_died_first > 0


@g50t
def test_layout_and_its_checks(g0):
    lay = S.layout_for(g0)
    assert lay.strong and all(lay.checks.values()), lay.checks
    assert (lay.start, lay.goal) == ((13, 7), (43, 49))
    assert (lay.db, lay.ds, lay.dd, lay.h0) == (4, 12, 7, 17)
    assert S.bound_value(lay, g0) == 17 and S.bound_value(lay, g0, "relaxed") == 12


@g50t
def test_a_ghost_leaving_the_button_kills_the_player_in_the_door(g0):
    """S5 door timing, replayed: the door closes on the player in the same action."""
    assert S.kind_of(run(g0, [R] * 4 + [L, X] + [D] * 5)) == S.DEAD
    # ghost ends on the button: the player passes once its log is at least as long
    ghost6 = run(g0, [R, R, R, R, L, R, X])
    assert S.kind_of(run(ghost6, [D] * 5)) == S.DEAD                   # k = 4 < n = 6
    assert S.kind_of(run(ghost6, [D, U, D, D, D, D, D])) == S.LIVE     # k = 6 >= n
    assert S.kind_of(run(g0, [R] * 4 + [X] + [D] * 7 + [R] * 5)) == S.WIN


@g50t
def test_level_start_is_17_with_action4_first(g0):
    for bound in (True, "relaxed"):
        res = S.solve(g0, max_seconds=300, bound=bound)
        assert res.status == S.SOLVED and res.length == 17
        assert res.first_actions == ("ACTION4",)
        assert S.check_witness(g0, res.witness)
    assert S.start_length().witness == (R,) * 4 + (X,) + (D,) * 7 + (R,) * 5
    assert S.fingerprint(g0) == S.fingerprint(S.start_state())


@g50t
def test_door_timing_bound_is_tight(g0):
    g = run(g0, [R, R, R, R, L, R, X])
    assert S.bound_value(S.layout_for(g0), g) == 14
    for bound in (True, "relaxed"):
        res = S.solve(g, max_seconds=300, bound=bound)
        assert (res.length, res.first_actions) == (14, ("ACTION2", "ACTION4"))


def _sample_states(g0, rng: random.Random, n: int, prefix: range, tail: int) -> list:
    witness = S.start_length().witness
    out = []
    while len(out) < n:
        k = rng.choice(prefix)
        g = run(g0, list(witness[:k]) + rng.choices(MOVES + ("RESET",), k=rng.randint(0, tail)))
        if S.kind_of(g) == S.LIVE:
            out.append(g)
    return out


@g50t
def test_bound_never_exceeds_the_unbounded_length_near_the_goal(g0):
    lay = S.layout_for(g0)
    rng = random.Random(12)
    solved = 0
    for g in _sample_states(g0, rng, 10, range(13, 17), 1):
        ref = S.solve(g, max_seconds=None, bound=False, max_nodes=4000)
        if ref.status != S.SOLVED:
            continue
        solved += 1
        assert S.bound_value(lay, g) <= ref.length
        assert S.bound_value(lay, g, "relaxed") <= ref.length
        res = S.solve(g, max_seconds=None)
        assert (res.length, res.first_actions) == (ref.length, ref.first_actions)
    assert solved >= 7


@g50t
def test_bound_never_exceeds_the_relaxed_length_on_sampled_states(g0):
    """States over the second half of level 1 (ghosts on the button, long logs), solved with
    the relaxed bound h1 as the reference: S5's bound never exceeds the length and gives the
    same length and first-action set. (States whose answer is a RESET need about 20,000
    relaxed transitions each; the report of the build lists a larger check of those.)"""
    lay = S.layout_for(g0)
    rng = random.Random(13)
    states = _sample_states(g0, rng, 6, range(8, 17), 3)
    states += [run(g0, [R, R, R, R, X, D, D, D, D]), run(g0, [R, R, R, R, L, R, X, D, R])]
    solved = 0
    for g in states:
        ref = S.solve(g, max_seconds=None, bound="relaxed", max_nodes=6000)
        if ref.status != S.SOLVED:
            continue
        solved += 1
        assert S.bound_value(lay, g) <= ref.length
        res = S.solve(g, max_seconds=None)
        assert (res.length, res.first_actions) == (ref.length, ref.first_actions)
    assert solved >= 5


@g50t
def test_move_values_and_remaining_after(g0):
    root = S.solve(g0, max_seconds=None)
    vals = S.move_values(g0, root, cap=18)
    assert vals["ACTION4"]["extra"] == 0 and vals["ACTION4"]["how"] == "optimal"
    assert vals["RESET"]["remaining"] == 17 and vals["RESET"]["extra"] == 1
    for label, v in vals.items():
        assert v["status"] == S.SOLVED and v["extra_lo"] == v["extra_hi"] == v["extra"]
        assert (v["extra"] == 0) == (label in root.first_actions)
    for label in ("ACTION2", "ACTION5"):
        rest = S.remaining_after(g0, label, bound=True)
        assert 1 + rest.length - root.length == vals[label]["extra"]


@g50t
def test_game_over_won_and_timeouts(g0):
    dead = run(g0, ["ACTION1"] * 140)
    assert dead._state == GameState.GAME_OVER
    res = S.solve(dead, max_seconds=None)
    assert (res.length, res.first_actions) == (18, ("RESET",))
    won = run(g0, S.start_length().witness)
    assert S.solve(won, max_seconds=None).length == 0
    res = S.solve(g0, max_seconds=None, max_nodes=5)
    assert res.status == S.TIMEOUT and res.reason == "max_nodes" and res.lower_bound == 17
    res = S.solve(g0, max_seconds=None, bound=False, max_layer=3)
    assert res.status == S.TIMEOUT and res.reason == "max_layer" and res.lower_bound >= 1
    root = S.solve(g0, max_seconds=None)
    v = S.move_value(g0, "ACTION2", root, cap=18, max_nodes=3)
    assert v["status"] == S.TIMEOUT and v["extra"] is None
    assert 1 <= v["extra_lo"] <= v["extra_hi"] == 2


@g50t
def test_solve_takes_a_replayed_moment_and_leaves_it_unchanged():
    if not io.recording_path(S.GAME_ID, REC_GUID).exists():
        pytest.skip("G50T recording not cached")
    rep = replay.replay_to(S.GAME_ID, REC_GUID, REC_S)
    before = full_state(S.game_of(rep))
    res = S.solve(rep, max_seconds=None)
    assert res.status == S.SOLVED and S.check_witness(S.game_of(rep), res.witness)
    assert full_state(S.game_of(rep)) == before

"""Tests of the second option-C implementation (``arc/realplay/indep``).

- The search core (``search_b.shortest`` / ``optimal_first``) against brute force on small
  synthetic games: random action graphs with self-loops, cycles and dead ends, an outside
  RESET to the start, and several admissible bounds (none, exact, halved, random).
- Limits: a time limit gives ``SearchAbort("timeout")``, a full memo stays correct.
- ``compare``: first-implementation rows in several schemas.
- The real G50T (skip without the cache): the level start's 17, the copy against fresh
  replays, the state key under equal continuations, the bound's consistency and
  admissibility on sampled states, and one moment solved with copies and with replays only.
"""

from __future__ import annotations

import json
import random
from collections import deque
from pathlib import Path

import pytest

from arc.realplay import io
from arc.realplay.indep import compare as C
from arc.realplay.indep import search_b as B

# ── synthetic games ───────────────────────────────────────────────────────────

ACTS = ("a", "b", "c")


class GraphProblem:
    """A game on a directed graph: live state is a one-element list (mutable)."""

    actions = ACTS

    def __init__(self, trans: dict, goals: set, h: dict) -> None:
        self.trans, self.goals, self.hv = trans, goals, h

    def fork(self, live: list) -> list:
        return list(live)

    def step(self, live: list, action: str) -> list:
        live[0] = self.trans[live[0]][action]
        return live

    def info(self, live: list) -> B.Info:
        x = live[0]
        return B.Info(key=x, h=0 if x in self.goals else self.hv[x], goal=x in self.goals)


def _free_dist(trans: dict, goals: set) -> dict:
    """RESET-free distance to the goal set by backward BFS."""
    back: dict = {x: [] for x in trans}
    for x, row in trans.items():
        for y in row.values():
            back[y].append(x)
    dist = {g: 0 for g in goals}
    q = deque(goals)
    while q:
        y = q.popleft()
        for x in back[y]:
            if x not in dist:
                dist[x] = dist[y] + 1
                q.append(x)
    return dist


def _random_game(rng: random.Random, n: int) -> tuple[dict, set, dict]:
    while True:
        trans = {x: {a: (x if rng.random() < 0.2 else rng.randrange(n)) for a in ACTS}
                 for x in range(n)}
        goals = {rng.randrange(1, n)}
        dist = _free_dist(trans, goals)
        if 0 in dist and dist[0] >= 3:
            return trans, goals, dist


def _brute(trans: dict, goals: set, dist: dict, m: int) -> tuple[int, list[str], dict]:
    """Action lengths with RESET (to node 0) as a fourth action, by brute force."""
    d_s = dist[0]
    full = {x: min(dist.get(x, 10**9), 1 + d_s) for x in trans}
    for g in goals:
        full[g] = 0
    lengths = {a: 1 + full[trans[m][a]] for a in ACTS}
    lengths["RESET"] = 1 + d_s
    best = min(lengths.values())
    return best, sorted(a for a, v in lengths.items() if v == best), lengths


@pytest.mark.parametrize("bound", ["none", "exact", "half", "random"])
def test_optimal_first_matches_brute_force(bound: str) -> None:
    rng = random.Random(f"indep-{bound}")
    checked = 0
    for _ in range(40):
        n = rng.randrange(8, 40)
        trans, goals, dist = _random_game(rng, n)
        inf = B.INF
        if bound == "none":
            h = dict.fromkeys(trans, 0)
        elif bound == "exact":
            h = {x: dist.get(x, inf) for x in trans}
        elif bound == "half":
            h = {x: dist[x] // 2 if x in dist else inf for x in trans}
        else:
            h = {x: rng.randint(0, dist[x]) if x in dist else rng.choice([0, inf])
                 for x in trans}
        prob = GraphProblem(trans, goals, h)
        d_s, sol_s = B.shortest(prob, [0], 3 * n)
        assert d_s == dist[0]
        for m in trans:
            if m in goals:
                continue
            best, first, lengths = _brute(trans, goals, dist, m)
            res = B.optimal_first(prob, [m], 1 + d_s, ("RESET",) + sol_s, d_s, B.FailMemo(),
                                  B.Stats(), B.Guard())
            assert (res.best, res.first) == (best, first), (m, lengths, res)
            for a, v in res.lengths.items():
                assert v == lengths[a]
            for a, v in res.at_least.items():
                assert best < v <= lengths[a]
            assert set(res.lengths) | set(res.at_least) == {*ACTS, "RESET"}
            for a in res.first:
                x = m
                for act in res.solutions[a]:
                    x = 0 if act == "RESET" else trans[x][act]
                assert x in goals and len(res.solutions[a]) == best
            checked += 1
    assert checked > 200


def test_exact_for_gives_exact_lengths() -> None:
    rng = random.Random("indep-exact-for")
    for _ in range(20):
        trans, goals, dist = _random_game(rng, 25)
        prob = GraphProblem(trans, goals, dict.fromkeys(trans, 0))
        d_s, sol_s = B.shortest(prob, [0], 100)
        for m in trans:
            if m in goals:
                continue
            _, _, lengths = _brute(trans, goals, dist, m)
            res = B.optimal_first(prob, [m], 1 + d_s, ("RESET",) + sol_s, d_s, B.FailMemo(),
                                  B.Stats(), B.Guard(), exact_for=ACTS)
            assert res.lengths == lengths and not res.at_least


def test_memo_cap_keeps_results_and_timeout_aborts() -> None:
    rng = random.Random("indep-cap")
    trans, goals, dist = _random_game(rng, 30)
    prob = GraphProblem(trans, goals, dict.fromkeys(trans, 0))
    for m in trans:
        if m not in goals and m in dist:
            memo = B.FailMemo(cap=1)
            assert B.shortest(prob, [m], 60, memo)[0] == dist[m]
            assert len(memo) <= 1
    memo = B.FailMemo(cap=2)
    memo.add("x", 3)
    memo.add("y", 1)
    memo.add("z", 5)
    assert memo.full and len(memo) == 2 and not memo.failed("z", 1)
    memo.add("y", 4)
    assert memo.failed("y", 4) and memo.failed("x", 2) and not memo.failed("x", 4)
    with pytest.raises(B.SearchAbort) as e:
        g = B.Guard(time_limit=-1.0)
        g.tick()
    assert e.value.status == "timeout"


def test_helpers() -> None:
    assert B.parse_pairs("21-23, 97,100-101") == [21, 22, 23, 97, 100, 101]
    with pytest.raises(ValueError):
        B.parse_pairs("5-3")
    assert B.set_relation(["RESET"], ["RESET"]) == "equal"
    assert B.set_relation(["ACTION5", "RESET"], ["RESET"]) == "overlap"
    assert B.set_relation(["ACTION4"], ["RESET"]) == "disjoint"
    assert B.set_relation(None, ["RESET"]) is None
    assert B.last_rows([{"pair": 1, "v": 1}, {"pair": 2}, {"pair": 1, "v": 2}])[1]["v"] == 2
    seq = B.probe_sequence("x")
    assert set(seq) == {*B.ACTIONS, "RESET"} and seq == B.probe_sequence("x")


def test_read_rows_skips_a_cut_line(tmp_path: Path) -> None:
    p = tmp_path / "r.jsonl"
    p.write_text('{"pair": 1}\n{"pair": 2', encoding="utf-8", newline="\n")
    assert B.read_rows(p) == [{"pair": 1}]


# ── compare ───────────────────────────────────────────────────────────────────


def _mine(pair: int, a: tuple, b: tuple) -> dict:
    return {"pair": pair, "status": "ok", "moments": [
        {"guid": "g1", "s": 5, "status": "solved", "length": a[0], "first_set": a[1]},
        {"guid": "g2", "s": 9, "status": "solved", "length": b[0], "first_set": b[1]}]}


def _write_jsonl(path: Path, rows: list) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows) + "not json\n",
                    encoding="utf-8", newline="\n")
    return path


def test_compare_moment_list_schema(tmp_path: Path) -> None:
    first = _write_jsonl(tmp_path / "f.jsonl", [
        {"pair_index": 1, "moments": [
            {"guid": "g2", "step": 9, "shortest": 18, "first_actions": "RESET"},
            {"guid": "g1", "step": 5, "shortest": 14, "first_actions": ["ACTION4"]}]},
        {"pair_index": 2, "moments": [
            {"guid": "g1", "step": 5, "shortest": 18, "first_actions": [0, 5]},
            {"guid": "g2", "step": 9, "shortest": None, "first_actions": None}]},
        {"pair_index": 3, "moments": []},
        {"pair_index": 5, "moments": [
            {"guid": "g1", "step": 5, "shortest": 18, "first_actions": ["RESET"],
             "status": "TIMEOUT"}]}])
    second = _write_jsonl(tmp_path / "s.jsonl", [
        _mine(1, (14, ["ACTION4"]), (18, ["RESET"])),
        _mine(2, (18, ["RESET"]), (18, ["RESET"])),
        _mine(4, (18, ["RESET"]), (18, ["RESET"])),
        _mine(5, (18, ["RESET"]), (18, ["RESET"]))])
    rep = C.report(first, second)
    sf = rep["schema_found"]["first"]
    assert sf["pair_key"] == {"pair_index": 4} and sf["length_key"] == {"shortest": 4}
    assert sf["set_key"] == {"first_actions": 4} and sf["moments_without_length"] == 1
    assert rep["inputs"]["first"]["unreadable"] == 1
    by = {p["pair"]: p for p in rep["per_pair"]}
    assert by[1]["matched_by"] == "guid_s" and by[1]["relation_agree"] is True
    assert all(m["length_agree"] and m["set_agree"] for m in by[1]["moments"])
    m2 = by[2]["moments"]
    assert m2[0]["length_agree"] is True and m2[0]["set_agree"] is False
    assert m2[0]["first"]["first_set"] == ["ACTION5", "RESET"]
    assert m2[1]["length_agree"] is None and by[2]["relation_agree"] is None
    assert not by[4]["in_first"] and by[4]["in_second"]
    s = rep["summary"]
    assert s["moment_length_agree"] == 3 and s["moment_length_not_comparable"] == 3
    assert s["moment_set_disagree"] == 1 and s["pairs_in_one_only"] == 2   # pairs 3, 4
    assert {(d["pair"], d["what"]) for d in rep["disagreements"]} == {(2, "set")}
    assert sf["excluded_by_status"] == 1 and sf["moment_status"]["TIMEOUT"] == 1
    assert by[5]["moments"][0]["length_agree"] is None


def test_compare_ab_and_per_moment_rows(tmp_path: Path) -> None:
    ab = tmp_path / "ab.json"
    ab.write_text(json.dumps({"rows": [
        {"pair": 1, "a": {"len": 14, "optimal_first": ["ACTION4"]},
         "b": {"len": 17, "optimal_first": "ACTION5|RESET"}}]}), encoding="utf-8",
        newline="\n")
    per_moment = _write_jsonl(tmp_path / "pm.jsonl", [
        {"pair": 1, "guid": "g1", "s": 5, "length": 14, "first_set": ["ACTION4"]},
        {"pair": 1, "guid": "g2", "s": 9, "length": 18, "first_set": ["RESET"]}])
    second = _write_jsonl(tmp_path / "s.jsonl", [_mine(1, (14, ["ACTION4"]),
                                                       (18, ["RESET"]))])
    rep = C.report(ab, second)
    p = rep["per_pair"][0]
    assert rep["schema_found"]["first"]["moments_key"] == {"a/b": 1}
    assert p["matched_by"] == "position" and p["relation_first"] == "disjoint"
    assert [m["length_agree"] for m in p["moments"]] == [True, False]
    rep = C.report(per_moment, second)
    p = rep["per_pair"][0]
    assert rep["schema_found"]["first"]["moments_key"] == {"(row is one moment)": 2}
    assert p["matched_by"] == "guid_s" and p["relation_agree"] is True
    out = tmp_path / "rep.json"
    assert C.main(["--first", str(per_moment), "--second", str(second), "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["format"] == C.FORMAT


def test_normalize_set() -> None:
    assert C.normalize_set("ACTION5, RESET") == ["ACTION5", "RESET"]
    assert C.normalize_set(["GameAction.ACTION4"]) == ["ACTION4"]
    assert C.normalize_set({"ACTION4": True, "RESET": False}) == ["ACTION4"]
    assert C.normalize_set(["MOVE_UP"]) is None and C.normalize_set(3) is None
    assert C.normalize_set([]) is None and C.normalize_set("") is None   # a timed-out root


def test_compare_reads_nested_results_and_fails_when_nothing_is_comparable(
        tmp_path: Path) -> None:
    nested = _write_jsonl(tmp_path / "n.jsonl", [
        {"pair": 1, "moments": [
            {"guid": "g1", "s": 5, "solve": {"status": "solved", "length": 15,
                                             "first_actions": ["ACTION4"]}},
            {"guid": "g2", "s": 9, "solve": {"status": "timeout", "length": None,
                                             "first_actions": []}}]}])
    second = _write_jsonl(tmp_path / "s.jsonl", [_mine(1, (14, ["ACTION4"]),
                                                       (18, ["RESET"]))])
    rep = C.report(nested, second)
    sf = rep["schema_found"]["first"]
    assert sf["length_key"] == {"solve.length": 1} and sf["set_key"] == {
        "solve.first_actions": 1}
    assert sf["moment_status"] == {"solved": 1, "timeout": 1}
    m = rep["per_pair"][0]["moments"]
    assert m[0]["length_agree"] is False and m[0]["set_agree"] is True
    assert m[1]["first"]["first_set"] is None and m[1]["set_agree"] is None
    assert [(d["pair"], d["what"]) for d in rep["disagreements"]] == [(1, "length")]
    # a schema with no readable length on one side is not "no disagreements"
    opaque = _write_jsonl(tmp_path / "o.jsonl", [
        {"pair": 1, "moments": [{"guid": "g1", "s": 5, "deep": {"x": {"length": 14}}}]}])
    out = tmp_path / "rep.json"
    assert C.main(["--first", str(opaque), "--second", str(second), "--out", str(out)]) == 2
    assert json.loads(out.read_text(encoding="utf-8"))["usable"] == {"first": False,
                                                                     "second": True}


# ── the real G50T (skips without the cache) ───────────────────────────────────

def _g50t_cached() -> bool:
    return (io.games_dir() / "g50t").exists()


needs_g50t = pytest.mark.skipif(not _g50t_cached(), reason="no cached G50T game "
                                "(set PERSISTGYM_RAW_DIR)")


def _moment(pair: int, harness: str) -> tuple[str, int]:
    p = next(p for p in io.load_pairs()["pairs"] if p["pair"] == pair)
    m = next(m for m in p["moments"] if m["harness"] == harness)
    if not io.recording_path(p["game_id"], m["guid"]).exists():
        pytest.skip("recording not cached")
    return m["guid"], m["s"]


@needs_g50t
def test_g50t_level_start_is_17() -> None:
    st = B.level_start(B.G50T)
    assert st.length == 17 and len(st.solution) == 17 and st.verified
    assert st.copy_check["equal"] and not st.stats["bound_fallbacks"]
    b = st.bound
    assert (b.door, b.goal, sorted(b.button), b.h_s0) == ((0, 5), (5, 7), [(4, 0)], 17)
    # the bound is exact along the solution found
    prob = B.G50TProblem(lambda: None, b)
    live = B.Live(B.deep_copy_game(B._fresh_start_env(B.G50T).wrapper._game))
    for i, a in enumerate(st.solution):
        assert b.h(live.game) == 17 - i
        live = prob.step(live, a)
    assert B.levels_completed(live.game) == 1


@needs_g50t
def test_g50t_copies_equal_fresh_replays_and_keys_close() -> None:
    snap = B._fresh_start_env(B.G50T).wrapper._game
    seqs = [B.probe_sequence(f"t{i}", 24) for i in range(3)]
    cc = B.copy_check(lambda: B._fresh_start_env(B.G50T), snap, seqs)
    assert cc["equal"] and cc["actions"] == 72
    # two histories with equal keys (a blocked move first or last) stay equal under the
    # same continuations; the counters differ by one, below the horizon
    prob = B.G50TProblem(lambda: None, None)

    def run(path: list[str]) -> B.Live:
        live = B.Live(B.deep_copy_game(snap))
        for a in path:
            live = prob.step(live, a)
        return live

    x, y = run(["ACTION1", "ACTION4", "ACTION4"]), run(["ACTION4", "ACTION4"])
    assert B.state_key(x.game) == B.state_key(y.game)
    assert int(x.game.ucorwtereb) != int(y.game.ucorwtereb)
    rng = random.Random(7)
    for _ in range(4):
        xs, ys = prob.fork(x), prob.fork(y)
        for _ in range(20):
            a = rng.choice(B.ACTIONS)
            xs, ys = prob.step(xs, a), prob.step(ys, a)
            assert B.state_key(xs.game) == B.state_key(ys.game)
            assert B.levels_completed(xs.game) == B.levels_completed(ys.game)
    assert B.state_key(run(["ACTION4"]).game) != B.state_key(run(["ACTION2"]).game)


@needs_g50t
def test_g50t_bound_consistent_and_admissible_on_samples() -> None:
    st = B.level_start(B.G50T)
    b = st.bound
    snap = B._fresh_start_env(B.G50T).wrapper._game
    prob = B.G50TProblem(lambda: None, b)
    generic = B.G50TProblem(lambda: None, b, use_bound=False)
    rng = random.Random(11)
    near = []
    for _ in range(8):
        live = B.Live(B.deep_copy_game(snap))
        for a in st.solution[:rng.randint(0, 16)]:
            live = prob.step(live, a)
        for _ in range(8):
            g = live.game
            if B.levels_completed(g) >= 1:
                break
            hx = b.h(g)
            for a in B.ACTIONS:   # consistency: h(X) <= 1 + h(a(X)), 0 at the goal
                c = prob.step(prob.fork(live), a)
                assert hx <= 1 + b.h(c.game), (live.path, a)
            if 0 < hx <= 6:
                near.append(prob.fork(live))   # step mutates the game
            live = prob.step(live, rng.choice(B.ACTIONS))
    assert len(near) >= 5
    for live in near[:5]:   # no path shorter than h, searched with the generic bound only
        h = b.h(live.game)
        assert B.shortest(generic, live, h - 1, guard=B.Guard(120))[0] is None
    assert not b.fallbacks


@needs_g50t
def test_g50t_moment_copy_and_replay_agree() -> None:
    guid, s = _moment(25, "standard")
    a = B.solve_moment(B.G50T, guid, s, time_limit=300)
    b = B.solve_moment(B.G50T, guid, s, restore="replay", verify=False, time_limit=600)
    assert a["status"] == b["status"] == "solved"
    assert a["copy_check"]["equal"] and a["verified"] and a["reset_is_start"]
    for k in ("length", "first_set", "action_lengths", "action_lengths_at_least"):
        assert a[k] == b[k], k
    assert a["length"] == 18 and a["first_set"] == ["ACTION5", "RESET"]


@needs_g50t
def test_g50t_timer_enters_the_key_and_ends_wins() -> None:
    """The game is lost at count 130: after c blocked moves from S a RESET-free win takes
    17 more actions, so it exists for c = 112 and not for c = 113."""
    st = B.level_start(B.G50T)
    snap = B._fresh_start_env(B.G50T).wrapper._game
    prob = B.G50TProblem(lambda: None, st.bound)
    found = {}
    for c in (109, 112, 113):
        live = B.Live(B.deep_copy_game(snap))
        for _ in range(c):
            live = prob.step(live, "ACTION1")   # blocked at S: only the counter moves
        assert bool(B.key_tuple(live.game)[1]) == (c + B.HORIZON >= 130)
        found[c] = B.shortest(prob, live, 17)[0]
    assert found == {109: 17, 112: 17, 113: None}


@needs_g50t
def test_g50t_moment_timeout_is_a_status() -> None:
    guid, s = _moment(22, "provider adapter")
    r = B.solve_moment(B.G50T, guid, s, time_limit=-1.0)
    assert r["status"] == "timeout" and r["length_at_most"] == 18
    assert r["action_lengths"] == {"RESET": 18} and "first_set" not in r

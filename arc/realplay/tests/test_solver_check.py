"""Tests of arc/realplay/solver_check.py: the K2 external search against exhaustive BFS and
the solver's own search on synthetic games (resume, two workers, the bucket dedup by hand),
the summaries and selections by hand, and K1, K2 and K3 on the cached G50T files (skipped
without them).
"""

from __future__ import annotations

import functools
import json
import random

import numpy as np
import pytest

from arc.realplay import decisions as D
from arc.realplay import io
from arc.realplay import solver as S
from arc.realplay import solver_check as C
from arc.realplay.tests.test_solver import _random_grid, exhaustive

GIT = {"git_commit": "0" * 40, "git_dirty": False, "git_dirty_paths": 0}
QUIET = {"log": lambda *_: None}


def grid_problem(seed: int):
    """A K2 factory: a seeded synthetic key-door-timer grid and its start."""
    g = _random_grid(random.Random(seed))
    return g, g.start


# ── The bucket dedup by hand ──────────────────────────────────────────────────


def _recs(rows):
    out = np.empty(len(rows), dtype=C.REC)
    for i, (fp, c, g, m) in enumerate(rows):
        out[i] = (fp, c, g, m)
    return out


def test_dedup_bucket_by_hand():
    a, b, z = b"a" * 15 + b"\x00", b"a" * 15 + b"\x01", b"\x00" * 16
    recs = _recs([(b, 3, 5, 1), (a, 2, 7, 2), (a, 2, 4, 4), (a, 5, 9, 8), (z, 1, 1, 16),
                  (b, 1, 6, 32)])
    seen = np.array([(a, 2), (b, 2)], dtype=C.SEEN)
    seen.sort(order=["fp"])
    g, m, counts, new_seen = C.dedup_bucket(recs, seen)
    # a@2 (g 4 and 7) merged and dominated by seen a@2; a@5 dominated; b@3 dominated by b@2;
    # b@1 kept (lower counter); z@1 kept (new)
    assert dict(zip(g.tolist(), m.tolist(), strict=True)) == {1: 16, 6: 32}
    assert counts == {"merged": 1, "dominated": 3}
    assert {(bytes(x["fp"]).ljust(16, b"\x00"), int(x["c"])) for x in new_seen} == {
        (a, 2), (b, 1), (z, 1)}
    assert list(new_seen["fp"]) == sorted(new_seen["fp"])
    g2, m2, counts2, seen2 = C.dedup_bucket(_recs([(a, 1, 3, 1), (a, 1, 2, 2)]),
                                            np.zeros(0, dtype=C.SEEN))
    assert g2.tolist() == [2] and m2.tolist() == [3] and counts2["merged"] == 1
    assert len(seen2) == 1
    g3, _, _, s3 = C.dedup_bucket(_recs([]), seen)
    assert len(g3) == 0 and len(s3) == len(seen)


def test_buckets_split_by_first_byte():
    fp = np.array([bytes([x]) + b"\x01" * 15 for x in (0, 63, 64, 255)], dtype="S16")
    assert C._bucket_of(fp, 4).tolist() == [0, 0, 1, 3]
    assert C._bucket_of(fp, 1).tolist() == [0, 0, 0, 0]


# ── K2 on synthetic games ─────────────────────────────────────────────────────


def _bfs(tmp_path, seed, name, **kw):
    kw = {"max_layers": 60, "chunk": 2, "buckets": 4, "workers": 1, **kw}
    return C.start_bfs(tmp_path / name, factory=functools.partial(grid_problem, seed),
                       guard=False, **QUIET, **kw)


def test_external_bfs_matches_exhaustive_and_the_solver(tmp_path):
    solved = unsolvable = 0
    for seed in range(40):
        game, root = grid_problem(seed)
        want_len, want_first = exhaustive(game, root)
        ref = S.search(game, root, bound=False)
        prog = _bfs(tmp_path, seed, f"g{seed}")
        res = prog["result"]
        if want_len is None:
            unsolvable += 1
            assert res["status"] == "unsolvable" and ref.status == S.UNSOLVABLE
            continue
        if want_len == 0:
            continue
        solved += 1
        assert res["status"] == "solved"
        assert (res["length"], tuple(res["first_actions"])) == (want_len, want_first)
        assert (ref.length, ref.first_actions) == (want_len, want_first)
        assert len(res["witness"]) == want_len
        # kept states per layer equal the solver's own count (bound=False, one pass)
        kept = S.search(game, root, bound=False, max_length=len(prog["layers"]))
        assert kept.passes[-1][1] == 1 + sum(x["nodes"] for x in prog["layers"])
    assert solved >= 15 and unsolvable >= 1


def _layers(prog):
    keys = ("depth", "nodes", "children", "merged", "dominated", "dead", "transitions")
    return [{k: x.get(k) for k in keys} for x in prog["layers"]], prog["result"]


def _seed_with_depth(n: int) -> int:
    for seed in range(200):
        game, root = grid_problem(seed)
        L, _ = exhaustive(game, root)
        if L is not None and L >= n:
            return seed
    raise AssertionError("no grid deep enough")


def test_external_bfs_resumes_after_a_stop_and_an_interrupt(tmp_path, monkeypatch):
    seed = _seed_with_depth(8)
    straight = _layers(_bfs(tmp_path, seed, "straight"))
    part = _bfs(tmp_path, seed, "resumed", max_layers=3)
    assert part["result"]["status"] == "reached" and part["result"]["depth"] == 3
    assert len(part["layers"]) == 2 and part["final_expansion"]["depth"] == 3
    again = _bfs(tmp_path, seed, "resumed", max_layers=3)
    assert again["result"] == part["result"]
    assert _layers(_bfs(tmp_path, seed, "resumed")) == straight

    calls = {"n": 0}
    real = C.dedup_bucket

    def flaky(*a, **kw):
        calls["n"] += 1
        if calls["n"] == 7:
            raise KeyboardInterrupt
        return real(*a, **kw)

    monkeypatch.setattr(C, "dedup_bucket", flaky)
    with pytest.raises(KeyboardInterrupt):
        _bfs(tmp_path, seed, "interrupted")
    monkeypatch.setattr(C, "dedup_bucket", real)
    assert _layers(_bfs(tmp_path, seed, "interrupted")) == straight


def test_external_bfs_two_workers_give_the_same_layers(tmp_path):
    seed = _seed_with_depth(6)
    one = _layers(_bfs(tmp_path, seed, "one"))
    two = _layers(_bfs(tmp_path, seed, "two", workers=2, chunk=3))
    assert one == two


def test_run_start_writes_meta_and_summary_and_refuses(tmp_path):
    seed = _seed_with_depth(5)
    kw = {"out_root": tmp_path / "out", "raw_root": tmp_path / "raw", "git": GIT,
          "factory": functools.partial(grid_problem, seed), **QUIET}
    meta = C.run("start", "s1", settings={"chunk": 3, "buckets": 2}, max_layers=60, **kw)
    assert meta["exit_reason"] == "completed"
    s = json.loads((tmp_path / "out" / "s1" / "start" / "summary.json").read_text("utf-8"))
    assert s["agrees"] and s["result"]["witness_replays"] and not s["violations"]
    assert s["result"]["length"] == s["bounded"]["length"]
    for key in ("git_commit", "git_dirty", "allow_dirty", "prereg_version", "versions",
                "code_sha256", "settings", "started_utc", "finished_utc", "exit_reason",
                "solver_definitions_version", "network_guard", "invocations"):
        assert key in meta
    assert (tmp_path / "out" / "s1" / "start" / "summary.md").exists()
    again = C.run("start", "s1", settings={"chunk": 3, "buckets": 2}, max_layers=60, **kw)
    assert again["n_invocations"] == 2 and again["exit_reason"] == "completed"
    part = C.run("start", "s5", settings={"chunk": 3, "buckets": 2}, max_layers=2, **kw)
    assert part["exit_reason"] == "completed, depth reached"
    s5 = json.loads((tmp_path / "out" / "s5" / "start" / "summary.json").read_text("utf-8"))
    assert s5["agrees"] is None and s5["violations"] == []
    assert s5["result"] == {"status": "reached", "depth": 2, "lower_bound": 3}
    with pytest.raises(C.Refused, match="other inputs"):
        C.run("start", "s1", settings={"chunk": 4, "buckets": 2}, **kw)
    with pytest.raises(C.Refused, match="dirty"):
        C.run("start", "s2", **{**kw, "git": {**GIT, "git_dirty": True}})
    with pytest.raises(C.Refused, match="workers"):
        C.run("start", "s3", workers=3, **kw)
    with pytest.raises(C.Refused, match="buckets"):
        C.run("start", "s4", settings={"buckets": 3}, **kw)


# ── Summaries, selections and the estimate by hand ────────────────────────────


def test_estimate_by_hand():
    layers = [{"depth": d, "nodes": n, "parents": p, "children": 5 * n, "cpu_expand_s": p / 100,
               "wall_partition_s": 0, "wall_dedup_s": 0, "wall_build_s": 0}
              for d, n, p in ((1, 4, 1), (2, 8, 4), (3, 16, 8), (4, 32, 16))]
    e = C.estimate(layers, 6, workers=2, buckets=4)
    assert e["mid"]["growth"] == 2.0 and e["low"]["growth"] == e["high"]["growth"] == 2.0
    assert e["mid"]["nodes_at_depth"] == {"4": 32, "5": 64}
    assert e["mid"]["nodes_to_expand"] == 96
    assert e["cpu_s_per_node"] == 0.01
    assert e["mid"]["cpu_hours"] == round(96 * 0.01 / 3600, 1)
    assert C.estimate(layers[:1], 6, 2, 4) is None


def test_select_pairs_by_hand():
    rows = {i: {"pair": i, "verified": i != 5, "relation": rel}
            for i, rel in enumerate([D.EQUAL, D.DISJOINT, D.OVERLAP, D.UNKNOWN, D.EQUAL,
                                     D.DISJOINT, D.EQUAL])}
    differ, sample = C.select_pairs(rows, 2, 7)
    assert differ == [1, 2]
    assert len(sample) == 2 and set(sample) <= {0, 3, 4, 6}
    assert C.select_pairs(rows, 2, 7) == (differ, sample)
    assert C.select_pairs(rows, 10, 7)[1] == [0, 3, 4, 6]


def test_bound_specs_are_seeded_and_near_the_goal():
    w = [f"ACTION{1 + i % 5}" for i in range(17)]
    moments = [{"guid": f"g{i}", "s": i, "harness": "standard"} for i in range(5)]
    a = C.bound_specs(12, 3, 5, w, moments)
    assert a == C.bound_specs(12, 3, 5, w, moments) != C.bound_specs(12, 3, 6, w, moments)
    assert [s["index"] for s in a] == list(range(15))
    kinds = [s["kind"] for s in a]
    assert kinds.count("walk") == 3 and kinds.count("near") == 9 and kinds.count("moment") == 3
    for s in a:
        if s["kind"] == "near":
            pre = next(k for k in range(17, -1, -1) if s["actions"][:k] == w[:k])
            assert pre >= 17 - C.NEAR and len(s["actions"]) - pre <= 3


def test_summarize_bound_counts_distinct_states():
    def row(i, key, verdict, L=None, h=3, v=()):
        r = {"index": i, "kind": "walk", "key": key, "counter": 0, "verdict": verdict,
             "h_strong": h, "violations": list(v)}
        if L is not None:
            r["reference"] = {"length": L}
        return r
    rows = [row(0, "a", C.CHECKED_SOLVED, 5), row(1, "a", C.CHECKED_SOLVED, 5),
            row(2, "b", C.CHECKED_SOLVED, 3), row(3, "c", C.SKIPPED),
            row(4, "d", C.VIOLATION, 2, 4, ["strong bound 4 > length 2"]),
            {"index": 5, "kind": "moment", "verdict": C.NOT_EXACT, "violations": []}]
    s = C.summarize_bound(rows)
    assert s["n_distinct"] == 5 and s["n_duplicates"] == 1
    assert s["checked"] == 2 and s["solved_tight"] == 1
    assert s["solved_gap_length_minus_strong_bound"] == {"0": 1, "2": 1}
    assert [v["index"] for v in s["violations"]] == [4]
    assert "Violations: 1" in C._bound_md(s)


# ── G50T on the cache ─────────────────────────────────────────────────────────


def _have_g50t() -> bool:
    return (io.games_dir() / "g50t" / "5849a774").is_dir()


def _have_pair(i: int) -> bool:
    if not _have_g50t():
        return False
    p = io.load_pairs()["pairs"][i]
    return all(io.recording_path(D.G50T, m["guid"]).exists() for m in p["moments"])


g50t = pytest.mark.skipif(not _have_g50t(), reason="G50T game files not cached")
pair21 = pytest.mark.skipif(not _have_pair(21), reason="pair 21 not cached")


@g50t
def test_k2_first_layers_match_the_solver_on_g50t(tmp_path):
    prog = C.start_bfs(tmp_path / "bfs", max_layers=4, chunk=7, buckets=4, workers=1,
                       guard=False, **QUIET)
    assert prog["result"]["status"] == "reached" and len(prog["layers"]) == 3
    ref = S.search(S.G50TLevel1(S.copy_game(S.start_state()), "relaxed"),
                   S.fast_copy(S.start_state()), bound=False, max_length=3, max_layer=None)
    assert ref.passes[-1][1] == 1 + sum(x["nodes"] for x in prog["layers"])
    assert prog["final_expansion"]["wins"] is False
    e = C.estimate(prog["layers"], 17, 2, 64)
    assert e["mid"]["cpu_hours"] >= 0 and e["from_depth"] == 3


@g50t
def test_k1_on_a_few_states(tmp_path):
    kw = {"out_root": tmp_path / "out", "raw_root": tmp_path / "raw", "git": GIT, **QUIET}
    settings = {"k": 3, "moments": 1, "max_nodes": 1500, "max_layer": 5000,
                "bounded_max_nodes": 50_000}
    meta = C.run("bound", "b", settings=settings, **kw)
    assert meta["exit_reason"] == "completed"
    s = json.loads((tmp_path / "out" / "b" / "bound" / "summary.json").read_text("utf-8"))
    assert s["n_rows"] == 4 and not s["violations"] and s["network_blocked"] == 0
    rows = (tmp_path / "raw" / "b" / "bound" / "rows.jsonl").read_text("utf-8")
    assert '"frame' not in rows
    again = C.run("bound", "b", settings=settings, **kw)
    assert again["invocations"][-1]["n_rows_new"] == 0
    assert json.loads((tmp_path / "out" / "b" / "bound" / "summary.json").read_text(
        "utf-8")) == s


@pair21
def test_k3_on_pair_21_against_a_decisions_row(tmp_path):
    dec_root = tmp_path / "dec"
    (dec_root / "d").mkdir(parents=True)
    pair = io.load_pairs()["pairs"][21]
    wrong = {"status": S.SOLVED, "length": 3, "first_actions": ["ACTION1"]}
    row = {"pair": 21, "verified": True, "relation": D.EQUAL,
           "moments": [{"guid": m["guid"], "s": m["s"], "solve": wrong if j == 0 else None}
                       for j, m in enumerate(pair["moments"])]}
    (dec_root / "d" / "per_pair.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8",
                                                   newline="\n")
    kw = {"out_root": tmp_path / "out", "raw_root": tmp_path / "raw", "git": GIT,
          "decisions_raw_root": dec_root, **QUIET}
    meta = C.run("pairs", "p", settings={"max_nodes": 1500, "max_layer": 5000},
                 decisions_run="d", **kw)
    assert meta["exit_reason"] == "completed, violations found"
    s = json.loads((tmp_path / "out" / "p" / "pairs" / "summary.json").read_text("utf-8"))
    assert s["pairs"] == [21] and s["sample"] == [21] and s["differ"] == []
    assert s["decisions_match"] == {"true": 0, "false": 1}
    assert len(s["violations"]) == 1
    assert s["per_pair"][0]["relation_bounded"] == D.EQUAL
    with pytest.raises(C.Refused, match="needs"):
        C.run("pairs", "q", **kw)


def test_replace_retries_a_transient_permission_error(tmp_path, monkeypatch):
    """Windows can refuse a rename while another process reads the target (2026-11-30)."""
    from arc.realplay import solver_check as SC

    src, dst = tmp_path / "a.tmp", tmp_path / "a.json"
    dst.write_text("old", encoding="utf-8")
    src.write_text("new", encoding="utf-8")
    real, calls, waits = SC.os.replace, [], []

    def flaky(a, b):
        calls.append((a, b))
        if len(calls) <= 3:
            raise PermissionError(5, "Access is denied")
        real(a, b)

    monkeypatch.setattr(SC.os, "replace", flaky)
    SC._replace(src, dst, sleep=waits.append)
    assert dst.read_text(encoding="utf-8") == "new" and not src.exists()
    assert len(calls) == 4 and waits == [0.05, 0.1, 0.2]

    # a lasting refusal is raised after the last attempt, and the target is left as it was
    src.write_text("newer", encoding="utf-8")
    calls.clear()
    waits.clear()

    def refuse(a, b):
        calls.append((a, b))
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(SC.os, "replace", refuse)
    with pytest.raises(PermissionError):
        SC._replace(src, dst, attempts=6, sleep=waits.append)
    assert len(calls) == 6 and waits == [0.05, 0.1, 0.2, 0.4, 0.8]
    assert dst.read_text(encoding="utf-8") == "new"
    # the default schedule waits about 16 s in all before giving up
    w, total = SC.REPLACE_FIRST_WAIT_S, 0.0
    for _ in range(SC.REPLACE_ATTEMPTS - 1):
        total += w
        w = min(2 * w, SC.REPLACE_MAX_WAIT_S)
    assert 15 < total < 17

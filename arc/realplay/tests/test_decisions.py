"""Tests of arc/realplay/decisions.py (option C): the C2-C7 definitions by hand, the
summaries and their D13 deduplication, and the CLI on the real cache (skipped without it):
outputs identical for any worker count and after a resume, refusals, no frames in rows.
"""

from __future__ import annotations

import copy
import json

import pytest

from arc.realplay import decisions as D
from arc.realplay import io
from arc.realplay import solver as S
from arc.realplay.indep import compare as C

GIT = {"git_commit": "0" * 40, "git_dirty": False, "git_dirty_paths": 0}


# ── Intervals and pair-level definitions ──────────────────────────────────────


def test_intervals():
    a, b = D.interval(1, 1), D.interval(0, 2)
    assert a["exact"] and a["value"] == 1 and not b["exact"] and b["value"] is None
    assert D.interval_min([a, b]) == D.interval(0, 1)
    assert D.interval_max([a, b]) == D.interval(1, 2)
    assert D.interval_max([a, D.interval(1, None)]) == D.interval(1, None)
    assert D.interval_min([D.interval(3, None), a])["value"] == 1
    assert [D.sign(x) for x in (a, b, D.interval(0, 0), None)] == [
        "positive", "unknown", "zero", "unknown"]
    assert D.value_key(a) == "1" and D.value_key(b) == "unknown"
    with pytest.raises(ValueError):
        D.interval_min([])


def test_relation():
    assert D.relation(["RESET"], ["RESET"]) == D.EQUAL
    assert D.relation(["ACTION5", "RESET"], ["RESET"]) == D.OVERLAP
    assert D.relation(["RESET"], ["ACTION4"]) == D.DISJOINT
    assert D.relation(None, ["ACTION4"]) == D.UNKNOWN


def moves(first, extras, timeouts=()):
    """Move values as solver.move_value gives them: 0 for the optimal set, else ``extras``
    (default 1); a timed-out move has ``extra_lo`` from ``extras`` and ``extra_hi`` 2."""
    out = {}
    for a in S.ACTIONS:
        e = 0 if a in first else extras.get(a, 1)
        if a in timeouts:
            out[a] = {"label": a, "status": S.TIMEOUT, "extra": None, "extra_lo": e,
                      "extra_hi": 2, "reason": "max_nodes"}
        else:
            out[a] = {"label": a, "status": S.SOLVED, "extra": e, "extra_lo": e, "extra_hi": e}
    return out


def test_extra_other_and_regret_safe_by_hand():
    ma = moves(["RESET"], {})
    mb = moves(["ACTION4"], {"RESET": 3, "ACTION1": 2, "ACTION3": 2})
    assert D.extra_other(ma, ["ACTION4"]) == D.interval(1, 1)       # (a) at A
    assert D.extra_other(mb, ["RESET"]) == D.interval(3, 3)         # (a) at B
    b = D.regret_safe(ma, mb)
    assert b["value"] == 1 and b["moves"] == ["ACTION2", "ACTION4", "ACTION5"]
    # (a) takes the best of the other state's optimal moves
    mc = moves(["ACTION2", "ACTION4"], {})
    assert D.extra_other(mb, ["ACTION2", "ACTION4"]) == D.interval(0, 0)
    assert D.regret_safe(mb, mc)["value"] == 0
    # a timeout leaves an interval; the minimum can still be exact
    mt = moves(["RESET"], {}, timeouts=("ACTION4",))
    assert D.extra_other(mt, ["ACTION4"]) == D.interval(1, 2)
    assert D.extra_other(mt, ["ACTION4", "RESET"]) == D.interval(0, 0)
    bt = D.regret_safe(mt, mb)
    assert (bt["lo"], bt["hi"], bt["moves"]) == (1, 1, ["ACTION2", "ACTION5"])


# ── Summaries ─────────────────────────────────────────────────────────────────


def moment(guid, s, matched, length, first, extras, next_label="ACTION1", timeouts=()):
    return {"guid": guid, "config": "c", "harness": "standard" if matched else "adapter",
            "s": s, "matched_moment": matched,
            "solve": {"status": S.SOLVED, "length": length, "first_actions": list(first),
                      "witness": ["RESET"], "nodes": 1, "lower_bound": length,
                      "h_root": length, "passes": [], "reason": None},
            "moves": moves(first, extras, timeouts), "next_label": next_label}


def make_row(index, ma, mb):
    r = {"pair": index, "game_id": D.G50T, "found_by": "probes",
         "episode": [ma["guid"], mb["guid"], 0], "harnesses": [ma["harness"], mb["harness"]],
         "in_cache": True, "replayed_exactly": True, "counts": True, "shown": True,
         "verified": True, "skips": [], "network_blocked": 0, "moments": [ma, mb]}
    firsts = [m["solve"]["first_actions"] for m in r["moments"]]
    r["relation"] = D.relation(*firsts)
    for j, m in enumerate(r["moments"]):
        m["extra_other"] = D.extra_other(m["moves"], firsts[1 - j])
        m["next_action"] = D._next_action(m, None)
    r["regret_safe"] = D.regret_safe(ma["moves"], mb["moves"])
    return json.loads(json.dumps(r))


@pytest.fixture
def rows():
    return [
        # the matched step g1@5 in two pairs: disjoint in one, equal in the other
        make_row(1, moment("g1", 5, True, 18, ["RESET"], {}, "ACTION3"),
                 moment("g2", 3, False, 15, ["ACTION4"], {"RESET": 3})),
        make_row(2, moment("g1", 5, True, 18, ["RESET"], {}, "ACTION3"),
                 moment("g3", 9, False, 18, ["RESET"], {})),
        # a matched step whose next action is optimal; a timed-out move in the other state
        make_row(3, moment("g4", 7, True, 13, ["ACTION5"], {"RESET": 5}, "ACTION5"),
                 moment("g2", 4, False, 18, ["RESET"], {}, timeouts=("ACTION5",))),
    ]


def test_summary_counts_and_d13_dedup(rows):
    s = D.summarize(rows, [1, 2, 3], {"length": 17, "first_actions": ["ACTION4"], "cap": 18},
                    D.DEFAULT_BUDGET)
    assert s["pairs"]["verified"] == 3 and s["pairs"]["decided"] == 3
    assert s["relation"] == {"equal": 1, "overlap": 0, "disjoint": 2, "unknown": 0}
    mm = s["matched_moments"]
    assert mm["n"] == 3
    # (a): g1@5 in pair 1 is e(ACTION4) = 1, in pair 2 e(RESET) = 0; g4@7: e(RESET) = 5
    assert mm["extra_other"] == {"0": 1, "1": 1, "5": 1}
    assert mm["next_action"]["optimal"] == 1 and mm["next_action"]["not_optimal"] == 2
    st = s["matched_steps"]
    assert (st["steps"], st["runs"], st["occurrences"]) == (2, 2, 3)
    assert st["any_disjoint"] == 2 and st["any_differ"] == 2
    assert st["extra_other"] == {"positive": 2, "all_zero": 0, "unknown": 0}
    assert st["max_extra_other"] == {"1": 1, "5": 1}
    assert st["regret_safe"]["positive"] == 2
    assert st["next_action"]["asked"] == 2 and st["next_action"]["optimal"] == 1
    assert st["length"] == {"13": 1, "18": 1} and st["inconsistent"] == []
    assert s["timeouts"]["n"] == 1 and s["timeouts"]["moves"] == 1
    assert s["timeouts"]["items"][0] == {"pair": 3, "moment": 1, "what": "ACTION5",
                                         "status": S.TIMEOUT, "reason": "max_nodes"}
    md = D.summary_markdown(s)
    for heading in ("## Pairs", "## Relation", "## What memory could buy", "## Timeouts",
                    "## Matched steps", "## Per pair", "## What this does not show"):
        assert heading in md
    assert "| 3 | standard+adapter | disjoint |" in md


def test_a_step_that_differs_between_occurrences_is_reported(rows):
    bad = copy.deepcopy(rows)
    bad[1]["moments"][0]["solve"]["length"] = 17
    st = D.step_summary(bad)
    assert st["inconsistent"] == [[D.G50T, "g1", 5]]


def test_unverified_pairs_stay_out_of_the_summary(rows):
    rows[2]["verified"] = False
    s = D.summarize(rows, [1, 2, 3], {"length": 17, "first_actions": [], "cap": 18},
                    D.DEFAULT_BUDGET)
    assert s["pairs"]["verified"] == 2 and s["matched_steps"]["steps"] == 1


def test_witness_engine_error_is_not_a_skip_of_a_verified_pair(rows):
    v = D.witness_verdict(True, [None, True])
    assert v == {"shown": True, "verified": True, "witness_engine_errors": 1, "skip": None}
    assert D.witness_verdict(True, [None, False])["skip"] == D.NOT_VERIFIED_ENGINE
    assert D.witness_verdict(True, [False])["skip"] == D.NOT_VERIFIED
    assert D.witness_verdict(False, [True])["skip"] == D.NOT_VERIFIED
    rows[0]["witness_engine_errors"] = 1
    rows[2].update(verified=False, witness_engine_errors=2,
                   skips=[{"pair": 3, "moment": None, "reason": D.NOT_VERIFIED_ENGINE}])
    s = D.summarize(rows, [1, 2, 3], {"length": 17, "first_actions": [], "cap": 18},
                    D.DEFAULT_BUDGET)
    assert s["pairs"]["verified"] == 2
    assert s["skipped"]["n"] == 1 and s["skipped"]["pairs"] == 1
    assert s["skipped"]["by_reason"] == {D.NOT_VERIFIED_ENGINE: 1}
    assert s["witness_engine_errors"] == {"witnesses": 3, "verified_pairs": 1}
    assert "Skipped: 1 entries in 1 pairs" in D.summary_markdown(s)


# ── Memory guard ──────────────────────────────────────────────────────────────

STATE_BYTES = 33_000            # a level-1 state's deep copy, measured with tracemalloc
RECORDING_BYTES = 150_000_000   # one parsed recording (Memory-a)
PROCESS_LIMIT = 2_500_000_000


def test_workers_and_layers_fit_the_memory_limit(tmp_path):
    assert D.MAX_WORKERS <= 2
    for max_layer in (D.DEFAULT_BUDGET["max_layer"], S.MAX_LAYER):   # two layers alive (S6)
        assert 2 * max_layer * STATE_BYTES + D.LINES_KEPT * RECORDING_BYTES < PROCESS_LIMIT
    with pytest.raises(D.Refused, match="--workers"):
        D.run("w", "21", D.MAX_WORKERS + 1, out_root=tmp_path, raw_root=tmp_path, git=GIT)


# ── The independent comparison reads these rows ───────────────────────────────


def _timed_out(m):
    m = copy.deepcopy(m)
    m["solve"].update(status=S.TIMEOUT, length=None, first_actions=[], reason="max_nodes")
    m["moves"] = None
    return m


def test_compare_reads_decisions_rows(rows, tmp_path):
    """indep/compare.py on rows in this module's schema (nested under ``solve``)."""
    mine = copy.deepcopy(rows)
    mine[2]["moments"][1] = _timed_out(mine[2]["moments"][1])
    first = tmp_path / "per_pair.jsonl"
    first.write_text("".join(D._json(r) + "\n" for r in mine), encoding="utf-8",
                     newline="\n")

    def b_row(r, change=None):
        ms = [{"guid": m["guid"], "s": m["s"], "status": "solved",
               "length": m["solve"]["length"], "first_set": m["solve"]["first_actions"]}
              for m in r["moments"]]
        if change:
            ms[0].update(change)
        return {"pair": r["pair"], "status": "ok", "moments": ms}

    second = tmp_path / "b.jsonl"
    b = [b_row(rows[0], {"length": 17, "first_set": ["ACTION4"]}), b_row(rows[1]),
         b_row(rows[2])]
    second.write_text("".join(json.dumps(r) + "\n" for r in b), encoding="utf-8",
                      newline="\n")
    rep = C.report(first, second)
    assert rep["usable"] == {"first": True, "second": True}
    sf = rep["schema_found"]["first"]
    assert sf["length_key"] == {"solve.length": 5}
    assert sf["moment_status"] == {"solved": 5, "timeout": 1}
    assert {(d["pair"], d["what"]) for d in rep["disagreements"]} == {
        (1, "length"), (1, "set"), (1, "relation")}
    s = rep["summary"]
    assert s["moment_length_agree"] == 4 and s["moment_length_disagree"] == 1
    assert s["moment_length_not_comparable"] == 1       # the timed-out root, not []
    assert s["pair_relation_agree"] == 1 and s["pair_relation_not_comparable"] == 1

    # summary.json's per_pair lines are read too
    summ = tmp_path / "summary.json"
    D._write_json(summ, D.summarize(mine, [1, 2, 3], {"length": 17,
                                                      "first_actions": ["ACTION4"],
                                                      "cap": 18}, D.DEFAULT_BUDGET))
    rep = C.report(summ, second)
    assert rep["usable"]["first"] and rep["schema_found"]["first"]["rows_without_pair"] == 0
    assert (1, "length") in {(d["pair"], d["what"]) for d in rep["disagreements"]}


# ── Selection and chunks ──────────────────────────────────────────────────────


def test_parse_pairs_selects_g50t_only():
    pairs = io.load_pairs()["pairs"]
    g50t = [i for i, p in enumerate(pairs) if p["game_id"] == D.G50T]
    assert D.parse_pairs(None, pairs) == g50t and len(g50t) == 229
    assert D.parse_pairs("21-23,30", pairs) == [21, 22, 23, 30]
    other = next(i for i, p in enumerate(pairs) if p["game_id"] != D.G50T)
    with pytest.raises(ValueError, match="not G50T"):
        D.parse_pairs(str(other), pairs)
    with pytest.raises(ValueError):
        D.parse_pairs("30-21", pairs)


def test_chunks_keep_episodes_together():
    items = [(i, {"episode": [a, b, 0]}) for i, (a, b) in
             enumerate(["xy", "xy", "xz", "xz", "xz", "xz", "xz"])]
    assert [[i for i, _ in c] for c in D._chunks(items)] == [[0, 1], [2, 3, 4, 5], [6]]


# ── The CLI on the real cache ─────────────────────────────────────────────────


def _have_cache(pairs: list[int]) -> bool:
    if not (io.games_dir() / "g50t" / "5849a774").is_dir():
        return False
    data = io.load_pairs()["pairs"]
    return all(io.recording_path(D.G50T, m["guid"]).exists()
               for i in pairs for m in data[i]["moments"])


CLI_PAIRS = [21, 28]
real = pytest.mark.skipif(not _have_cache(CLI_PAIRS), reason="G50T cache not available")


def _outputs(out_root, raw_root, run_id) -> dict:
    return {name: (out_root / run_id / name).read_bytes()
            for name in ("summary.json", "summary.md")} | {
        "rows": (raw_root / run_id / "per_pair.jsonl").read_bytes()}


@real
def test_cli_outputs_identical_for_any_worker_count_and_after_resume(tmp_path):
    out, raw = tmp_path / "out", tmp_path / "raw"
    kw = {"out_root": out, "raw_root": raw, "git": GIT, "log": lambda *_: None}
    m1 = D.run("w1", "21,28", 1, **kw)
    m2 = D.run("w2", "21,28", 2, **kw)
    assert m1["exit_reason"] == m2["exit_reason"] == "completed"
    assert _outputs(out, raw, "w1") == _outputs(out, raw, "w2")
    again = D.run("w1", "21,28", 1, **kw)
    assert again["n_rows_new"] == 0 and again["n_invocations"] == 2
    assert _outputs(out, raw, "w1") == _outputs(out, raw, "w2")

    s = json.loads((out / "w1" / "summary.json").read_text(encoding="utf-8"))
    assert s["start"] == {"length": 17, "first_actions": ["ACTION4"], "cap": 18}
    assert s["pairs"]["verified"] == 2 and s["timeouts"]["n"] == 0
    assert s["relation"][D.DISJOINT] == 1 and s["relation"][D.EQUAL] == 1
    assert s["network_blocked"] == 0
    meta = json.loads((out / "w1" / "meta.json").read_text(encoding="utf-8"))
    for key in ("git_commit", "git_dirty", "allow_dirty", "prereg_version", "versions",
                "pairs_sha256", "code_sha256", "inputs_sha256", "budget", "started_utc",
                "finished_utc", "exit_reason", "solver_definitions_version"):
        assert key in meta
    assert meta["deterministic_budget"] and meta["network_guard"]["active"]
    assert any(k.endswith(".ndjson") for k in meta["inputs_sha256"])
    text = (raw / "w1" / "per_pair.jsonl").read_text(encoding="utf-8")
    assert '"frame' not in text and '"output"' not in text

    with pytest.raises(D.Refused, match="other inputs"):
        D.run("w1", "21,28", 1, budget={"max_nodes": 5}, **kw)
    with pytest.raises(D.Refused, match="dirty"):
        D.run("w3", "21", 1, out_root=out, raw_root=raw, git={**GIT, "git_dirty": True})
    with pytest.raises(D.Refused, match="not G50T"):
        D.run("w4", "0", 1, **kw)


@real
def test_cli_reports_timeouts_explicitly(tmp_path):
    kw = {"out_root": tmp_path / "out", "raw_root": tmp_path / "raw", "git": GIT,
          "log": lambda *_: None}
    D.run("t", "28", 1, budget={"max_nodes": 40}, **kw)
    s = json.loads((tmp_path / "out" / "t" / "summary.json").read_text(encoding="utf-8"))
    assert s["timeouts"]["n"] > 0
    assert set(s["timeouts"]["by_reason"]) == {"max_nodes"}
    assert s["relation"][D.UNKNOWN] + s["relation"][D.DISJOINT] == 1

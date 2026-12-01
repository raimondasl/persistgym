"""Tests of ``arc/realplay/indep/edits_b.py`` (option C edits re-solved by search_b).

- Engine-free: the relation function, edits and key parts, the comparison logic (agree,
  disagree, missing on either side, not comparable, a changed pair the breakdown lists without
  its moments), each control failing (1: the edits_b answer, search_b's row or the decisions
  row differs; 2: a no-op that changes the answer or the key; 3: an edit outside its key part
  or one that did not take effect), the refusals (dirty tree, a sha256 that differs from the
  breakdown's meta, a cached game or recording file that differs or is absent, a disjoint pair
  that is not progress against no progress, an existing report), the dirty-tree rule itself on
  a scratch git repository, the record left by a run that stops early (interrupted or error:
  meta.json, no report), and byte-identical reports on a re-run, all on a tiny fake world
  (rows, pair list, breakdown and a fake backend).
- The real G50T (skip without the cache and the decisions rows): on disjoint pair 27 the log
  swap gives each state the other side's (L, F) as the rows say, a no-op log edit gives the
  unedited answer, and one timer moment (b47b66b2 s=123) is edited as E2 says and solved.
"""

from __future__ import annotations

import json
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from arc.realplay import io, netguard, replay
from arc.realplay.indep import edits_b as E
from common import runmeta
from common.tests.gitrepo import git_in, git_out

GA, GB, GC, GD, GE, GF = (f"{c * 8}-0000" for c in "abcdef")


# ── pure parts ────────────────────────────────────────────────────────────────


def test_relation() -> None:
    assert E.relation(["RESET"], ["RESET"]) == "equal"
    assert E.relation(["ACTION4", "RESET"], ["RESET"]) == "overlap"
    assert E.relation(["ACTION4"], ["RESET"]) == "disjoint"
    assert E.relation(["ACTION5", "RESET"], ["RESET", "ACTION5"]) == "equal"
    assert E.relation(None, ["RESET"]) is None
    assert E.relation([], ["RESET"]) is None   # an empty set is a failed search


def test_edit_labels_and_key_parts() -> None:
    assert E.Edit("log", ("g", 3)).label == "log<-g:3"
    assert E.Edit("timer").label == "timer" and E.NONE.label == "none"
    with pytest.raises(ValueError):
        E.Edit("log")
    with pytest.raises(ValueError):
        E.Edit("timer", ("g", 3))
    with pytest.raises(ValueError):
        E.Edit("other")
    logic = ("P", ((1, 0),), (), 0, False, False, False, 0)
    kt = (("g",), (), logic, (), (), (), (), (), ("c",))
    kt_log = (("g",), (), ("P", ((1, 0), (0, 1)), (), 0, False, False, False, 0),
              (), (), (), (), (), ("c",))
    kt_time = (("g",), (120, -60, 63), logic, (), (), (), (), (), ("c",))
    assert E.parts_changed(kt, kt) == []
    assert E.parts_changed(kt, kt_log) == ["move_log"]
    assert E.parts_changed(kt_time, kt) == ["time"]
    with pytest.raises(ValueError):
        E.key_parts(kt[:8])


def test_field_and_item_verdicts() -> None:
    assert E.field(1, 1)["verdict"] == E.AGREE
    assert E.field(1, 2)["verdict"] == E.DISAGREE
    assert E.field(None, 2)["verdict"] == E.NOT_COMPARABLE
    assert E.field([1], None)["verdict"] == E.NOT_COMPARABLE
    f = {"a": E.field(1, 1), "b": E.field(None, 1)}
    assert E.item_verdict(f) == E.NOT_COMPARABLE
    f["c"] = E.field(1, 2)
    assert E.item_verdict(f) == E.DISAGREE
    assert E.make_item("e1", 3, None, E.MISSING_MINE)["verdict"] == E.MISSING_MINE
    assert E.answer({"status": "timeout", "length": 18}) is None
    assert E.answer({"status": "solved", "length": 18, "first_set": ["RESET"]}) == (18, ["RESET"])


# ── the fake world ────────────────────────────────────────────────────────────

L18, R = 18, ["RESET"]


def _moment(guid: str, s: int, length: int, first: list[str], harness: str = "standard",
            matched: bool = True) -> dict:
    return {"guid": guid, "s": s, "harness": harness, "config": "cfg", "matched_moment": matched,
            "solve": {"status": "solved", "length": length, "first_actions": first}}


ROWS = [
    {"pair": 1, "verified": True, "relation": "disjoint",
     "moments": [_moment(GA, 5, 15, ["ACTION4"], "provider adapter", False),
                 _moment(GB, 40, L18, R)]},
    {"pair": 2, "verified": True, "relation": "equal",
     "moments": [_moment(GC, 120, L18, R), _moment(GD, 121, L18, R)]},
    {"pair": 3, "verified": True, "relation": "equal",
     "moments": [_moment(GE, 10, L18, R), _moment(GF, 11, L18, R)]},
]

FACTS = {(GA, 5): 5, (GB, 40): 40, (GC, 120): 120, (GD, 121): 121, (GE, 10): 10, (GF, 11): 11}
LOGS = {(GA, 5): 2, (GB, 40): 14, (GC, 120): 6, (GD, 121): 7, (GE, 10): 10, (GF, 11): 11}

# (guid, s, edit label) -> (length, first set); unedited answers are the rows'
ANSWERS = {(m["guid"], m["s"], "none"): (m["solve"]["length"], m["solve"]["first_actions"])
           for r in ROWS for m in r["moments"]}
ANSWERS.update({
    (GB, 40, f"log<-{GA}:5"): (15, ["ACTION4"]),
    (GA, 5, f"log<-{GB}:40"): (L18, R),
    (GC, 120, "timer"): (16, ["ACTION4"]),
    (GD, 121, "timer"): (L18, R),
})


class FakeBackend:
    def __init__(self, answers: dict | None = None, broken: set | None = None) -> None:
        self.answers = dict(ANSWERS if answers is None else answers)
        self.broken = broken or set()
        self.calls: list[tuple] = []

    def start(self) -> dict:
        return {"start_length": 17, "start_solution": ["ACTION4"] * 17, "start_verified": True,
                "start_copy_check_equal": True, "fresh_counter": 0, "fresh_bar": [0, 63],
                "bar_width": 64, "bar_in_level": True, "loss_threshold": 130}

    def facts(self, wanted: dict) -> dict:
        return {(g, s): {"replay": "exact", "counter": FACTS[(g, s)], "bar": [0, 63],
                         "log_len": LOGS[(g, s)], "stale_len": 0, "ghosts": 0,
                         "player": [1, 1]}
                for g, ss in wanted.items() for s in ss}

    def solve(self, guid: str, s: int, edit: E.Edit) -> tuple[dict, dict]:
        self.calls.append((guid, s, edit.label))
        kind = edit.kind
        base = "none" if kind.endswith("_noop") else edit.label
        if (guid, s, edit.label) in self.broken:
            return ({"guid": guid, "s": s, "edit": edit.label, "status": "timeout"},
                    {"seconds": 1.0, "peak_rss_mb": None})
        length, first = self.answers[(guid, s, base)]
        res = {"guid": guid, "s": s, "edit": edit.label, "status": "solved", "length": length,
               "first_set": sorted(first), "action_lengths": {"RESET": 18},
               "action_lengths_at_least": {},
               "key_parts_changed": sorted(E.INTENDED[kind])}
        if kind == "log":
            res["log_is_donor"] = True
        if kind == "timer":   # the fresh start's counter and bar (start()), no time part
            res.update(count=0, bar=[0, 63], time_in_key=False)
        return res, {"seconds": 0.5, "peak_rss_mb": None}

    def input_files(self) -> dict:
        return {}


def _breakdown() -> dict:
    side = {"ghosts": 0, "slots": 0}
    return {
        "definitions_version": "fake-breakdown", "decisions_run_id": "RUN", "lose_count": 130,
        "pairs_selected": "1-3",
        "s3_hidden_difference": {
            "pairs": 1,
            "log_swap": {"no_progress_with_progress_log": 1, "progress_with_no_progress_log": 1,
                         "both": 1},
            "items": [{"pair": 1,
                       "progress": {"guid": GA, "s": 5, "length": 15, "log": 2, "counter": 5,
                                    **side},
                       "no progress": {"guid": GB, "s": 40, "length": 18, "log": 14,
                                       "counter": 40, **side},
                       "log_swap": {
                           "no_progress_with_progress_log": {
                               "status": "solved", "length": 15, "first_actions": ["ACTION4"],
                               "as_other_side": True},
                           "progress_with_no_progress_log": {
                               "status": "solved", "length": 18, "first_actions": ["RESET"],
                               "as_other_side": True}}}]},
        "s7_timer": {
            "lose_count": 130, "b_moments_resolved": 2, "b_control_reproduces_row": 2,
            "b_moments_changed": 1, "b_pairs_touched": 1, "b_changed_to": {"disjoint": 1},
            "b_moments": [
                {"guid": GC, "s": 120, "counter": 120, "matched": True, "length": 18,
                 "first_actions": R, "control_reproduces_row": True, "zeroed_status": "solved",
                 "zeroed_length": 16, "zeroed_first_actions": ["ACTION4"], "changed": True},
                {"guid": GD, "s": 121, "counter": 121, "matched": True, "length": 18,
                 "first_actions": R, "control_reproduces_row": True, "zeroed_status": "solved",
                 "zeroed_length": 18, "zeroed_first_actions": R, "changed": False}],
            "b_matched_steps_changed": [
                {"guid": GC, "s": 120, "counter": 120, "first_actions": R,
                 "zeroed_length": 16, "zeroed_first_actions": ["ACTION4"]}],
            "b_pairs_changed": [{"pair": 2, "relation": "equal", "zeroed_relation": "disjoint",
                                 "moments": [[GC[:8], 120], [GD[:8], 121]]}]},
    }


def _world(tmp_path: Path, breakdown: dict | None = None, rows: list | None = None,
           meta_extra: dict | None = None) -> dict:
    rows = ROWS if rows is None else rows
    d = tmp_path / "in"
    d.mkdir(exist_ok=True)
    rows_p, second_p, pairs_p = d / "rows.jsonl", d / "second.jsonl", d / "pairs.json"
    rows_p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    second = [{"pair": r["pair"], "status": "ok",
               "moments": [{"guid": m["guid"], "s": m["s"], "status": "solved",
                            "length": m["solve"]["length"],
                            "first_set": m["solve"]["first_actions"]} for m in r["moments"]]}
              for r in rows]
    second_p.write_text("".join(json.dumps(r) + "\n" for r in second), encoding="utf-8")
    plist = {"format": io.PAIRS_FORMAT, "n_pairs": len(rows),
             "pairs": [{"pair": r["pair"], "game_id": E.G50T,
                        "moments": [{"guid": m["guid"], "s": m["s"], "harness": m["harness"],
                                     "config": "cfg", "in_public_cache": True}
                                    for m in r["moments"]]} for r in rows]}
    pairs_p.write_text(json.dumps(plist), encoding="utf-8")
    bdir = tmp_path / "bd"
    bdir.mkdir(exist_ok=True)
    bd_p = bdir / "breakdown.json"
    bd_p.write_text(json.dumps(breakdown or _breakdown()), encoding="utf-8")
    meta = {"decisions_run_id": "RUN", "files_sha256": {
        "decisions_rows": {"sha256": io.sha256_file(rows_p)},
        "second_rows": {"sha256": io.sha256_file(second_p)},
        "pairs": {"sha256": io.sha256_file(pairs_p)}}}
    meta.update(meta_extra or {})
    (bdir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return {"run_id": "RUN", "rows_path": rows_p, "second_path": second_p,
            "pairs_path": pairs_p, "breakdown": bd_p}


@pytest.fixture
def clean_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(E, "git_info", lambda: {"git_commit": "abc", "git_dirty": False,
                                                "git_dirty_paths": 0})


def _run(world: dict, out: Path, backend: FakeBackend | None = None, **kw) -> tuple:
    return E.run(**world, out_dir=out, backend=backend or FakeBackend(), **kw)


def test_fake_run_passes_and_reports_are_byte_identical(tmp_path: Path, clean_git) -> None:
    w = _world(tmp_path)
    out = tmp_path / "out"
    code, rep, meta = _run(w, out)
    assert code == 0, rep["verdict"]
    assert rep["scope_full"] and rep["e1_log_swap"]["summary"]["both"] == 1
    t = rep["e2_timer"]
    assert [(m["guid"], m["s"]) for m in t["moments"]] == [(GC, 120), (GD, 121)]
    assert [p["pair"] for p in t["pairs"]] == [2] and t["pairs"][0]["edited_relation"] == \
        "disjoint"
    assert rep["controls"]["unedited"]["ok"] == 4
    noop = rep["controls"]["noop"]
    assert noop["ok"] and noop["required"] == {"log_noop": 2, "timer_noop": 2}
    assert set(rep["comparison"]["counts"]) == {"e1", "e2_moment", "e2_pair", "e2_changed_list",
                                                "total"}
    assert not rep["comparison"]["not_agreeing"]
    first = {n: (out / n).read_bytes() for n in ("report.json", "report.md")}
    with pytest.raises(E.Refusal, match="exists"):
        _run(w, out)
    code2, _, meta2 = _run(w, out, overwrite=True)
    assert code2 == 0
    assert {n: (out / n).read_bytes() for n in first} == first
    assert b"started_utc" not in first["report.json"] and "started_utc" in meta2
    assert meta["network_guard"]["blocked"] == 0 and meta["code_sha256"]["edits_b.py"]
    assert meta["exit_reason"] == "completed" and meta["exit_code"] == 0
    assert meta["config_sha256"] == runmeta.config_hash(meta["config"])
    assert meta["config"]["decisions_run_id"] == "RUN" and meta["solves_done"] == len(rep["solves"])
    assert sorted(p.name for p in out.iterdir()) == ["meta.json", "report.json", "report.md"]
    scope = rep["controls"]["edit_scope"]["items"]
    assert {x["timer_is_fresh"] for x in scope if x["solve"].endswith(":timer")} == {True}
    assert {x["timer_is_fresh"] for x in scope if "log<-" in x["solve"]} == {None}


def test_fake_run_finds_a_disagreement(tmp_path: Path, clean_git) -> None:
    answers = dict(ANSWERS)
    answers[(GC, 120, "timer")] = (17, ["ACTION5"])   # differs from the breakdown's 16 ACTION4
    code, rep, _ = _run(_world(tmp_path), tmp_path / "out", FakeBackend(answers))
    assert code == 1
    bad = {(it["section"], json.dumps(it["key"])): it for it in rep["comparison"]["not_agreeing"]}
    it = bad[("e2_moment", json.dumps([GC, 120]))]
    assert it["verdict"] == E.DISAGREE
    assert it["fields"]["edited_length"] == {"edits_b": 17, "breakdown": 16,
                                             "verdict": E.DISAGREE}
    assert it["fields"]["changed"]["verdict"] == E.AGREE   # both changed
    assert any("comparison" in r for r in rep["verdict"]["reasons"])
    assert "edited_length: edits_b 17, breakdown 16 (disagree)" in \
        (tmp_path / "out" / "report.md").read_text(encoding="utf-8")


def test_fake_run_unknown_solve_is_not_comparable(tmp_path: Path, clean_git) -> None:
    be = FakeBackend(broken={(GB, 40, f"log<-{GA}:5")})
    code, rep, _ = _run(_world(tmp_path), tmp_path / "out", be)
    assert code == 1
    e1 = rep["e1_log_swap"]["pairs"][0]
    assert e1["n_edited"]["status"] == "timeout" and e1["n_edited_as_progress_row"] is None
    it = next(i for i in rep["comparison"]["items"] if i["section"] == "e1")
    assert it["verdict"] == E.NOT_COMPARABLE
    assert it["fields"]["n_edited_length"]["verdict"] == E.NOT_COMPARABLE
    assert any("not solved" in r for r in rep["verdict"]["reasons"])
    assert any("edit scope" in r for r in rep["verdict"]["reasons"])   # no key parts known


def test_fake_run_missing_items_on_either_side(tmp_path: Path, clean_git) -> None:
    bd = _breakdown()
    bd["s3_hidden_difference"]["items"] = []   # the breakdown lacks pair 1
    extra = dict(bd["s7_timer"]["b_moments"][0], guid=GE, s=10, counter=10)
    bd["s7_timer"]["b_moments"].append(extra)   # and has a moment edits_b does not put in T
    code, rep, _ = _run(_world(tmp_path, breakdown=bd), tmp_path / "out")
    assert code == 1
    v = {(it["section"], json.dumps(it["key"])): it["verdict"] for it in rep["comparison"]["items"]}
    assert v[("e1", "1")] == E.MISSING_BREAKDOWN
    assert v[("e2_moment", json.dumps([GE, 10]))] == E.MISSING_MINE
    assert v[("e2_pair", "3")] == E.MISSING_MINE   # reconstructed as touched by the breakdown


def test_fake_subset_skips_totals_and_out_of_scope_items(tmp_path: Path, clean_git) -> None:
    code, rep, _ = _run(_world(tmp_path), tmp_path / "out", pairs=[1])
    assert code == 0, rep["verdict"]
    assert not rep["scope_full"] and rep["pairs_selected"] == [1]
    assert [it["key"] for it in rep["comparison"]["items"]] == \
        [1, "matched moments that change", "loss_threshold"]
    with pytest.raises(E.Refusal, match="not in the decisions rows"):
        _run(_world(tmp_path), tmp_path / "out2", pairs=[9])


def test_refuses_a_dirty_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(E, "git_info", lambda: {"git_commit": "abc", "git_dirty": True,
                                                "git_dirty_paths": 2})
    be = FakeBackend()
    with pytest.raises(E.Refusal, match="dirty"):
        _run(_world(tmp_path), tmp_path / "out", be)
    assert not (tmp_path / "out").exists() and not be.calls
    code, _, meta = _run(_world(tmp_path), tmp_path / "out", be, allow_dirty=True)
    assert code == 0 and meta["git_dirty"] and meta["allow_dirty"]


def test_refuses_a_hash_mismatch(tmp_path: Path, clean_git) -> None:
    w = _world(tmp_path)
    meta_p = w["breakdown"].parent / "meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["files_sha256"]["decisions_rows"]["sha256"] = "0" * 64
    meta_p.write_text(json.dumps(meta), encoding="utf-8")
    be = FakeBackend()
    with pytest.raises(E.Refusal, match="decisions_rows"):
        _run(w, tmp_path / "out", be)
    assert not (tmp_path / "out").exists() and not be.calls
    meta["files_sha256"]["decisions_rows"]["sha256"] = io.sha256_file(w["rows_path"])
    meta["decisions_run_id"] = "OTHER"
    meta_p.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(E.Refusal, match="OTHER"):
        _run(w, tmp_path / "out", be)
    meta_p.unlink()   # no meta: nothing recorded to check
    code, rep, _ = _run(w, tmp_path / "out", be)
    assert code == 0 and rep["breakdown"]["inputs_check"]["meta"] == "absent"


def test_refuses_a_disjoint_pair_that_is_not_progress_against_no_progress(
        tmp_path: Path, clean_git) -> None:
    rows = json.loads(json.dumps(ROWS))
    rows[0]["moments"][0]["solve"]["length"] = 18
    be = FakeBackend()
    with pytest.raises(E.Refusal, match="pair 1: disjoint"):
        _run(_world(tmp_path, rows=rows), tmp_path / "out", be)
    assert not be.calls and not (tmp_path / "out").exists()


def test_refuses_rows_that_differ_from_the_pair_list(tmp_path: Path, clean_git) -> None:
    w = _world(tmp_path)
    plist = json.loads(w["pairs_path"].read_text(encoding="utf-8"))
    plist["pairs"][1]["moments"][0]["s"] = 999
    w["pairs_path"].write_text(json.dumps(plist), encoding="utf-8")
    meta_p = w["breakdown"].parent / "meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["files_sha256"]["pairs"]["sha256"] = io.sha256_file(w["pairs_path"])
    meta_p.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(E.Refusal, match="pair 2"):
        _run(w, tmp_path / "out")


def test_network_attempt_is_blocked_and_fails_the_run(tmp_path: Path, clean_git) -> None:
    class Leaky(FakeBackend):
        caught: str | None = None

        def start(self) -> dict:   # code that swallows the block: the guard still records it
            try:
                socket.create_connection(("203.0.113.1", 80), timeout=1)
            except netguard.NetworkBlocked as e:
                self.caught = str(e)
            return super().start()

    be = Leaky()
    code, rep, meta = _run(_world(tmp_path), tmp_path / "out", be)
    assert be.caught and "203.0.113.1" in be.caught
    assert code == 1 and meta["network_guard"]["blocked"] == 1
    assert any("network guard" in r for r in rep["verdict"]["reasons"])


def test_total_memory_guard_marks_solves_unknown() -> None:
    s = E.Solves(FakeBackend(), 100.0, memory=lambda: (500.0, 500.0))
    res = s.get(GA, 5, E.NONE, "control")
    assert res["status"] == "memory_limit_total" and E.answer(res) is None
    assert s.backend.calls == []


def test_breakdown_changed_pair_without_moments_is_compared() -> None:
    """E5: a selected pair the breakdown lists as changed, with none of its moments in
    b_moments and not touched by edits_b, is an item (missing in edits_b), not skipped."""
    rows = {r["pair"]: r for r in ROWS}
    moments = {p: E.row_moments(r) for p, r in rows.items()}
    bd = {"s7_timer": {"b_moments": [], "b_matched_steps_changed": [],
                       "b_pairs_changed": [{"pair": 3, "relation": "equal",
                                            "zeroed_relation": "disjoint"}]}}
    items = E.compare_timer([], [], {"unedited": {"items": []}}, bd, rows, moments)
    pairs = [it for it in items if it["section"] == "e2_pair"]
    assert [(it["key"], it["verdict"]) for it in pairs] == [(3, E.MISSING_MINE)]
    # outside the selection it stays out of scope
    items = E.compare_timer([], [], {"unedited": {"items": []}}, bd, rows,
                            {1: moments[1], 2: moments[2]})
    assert not [it for it in items if it["section"] == "e2_pair"]


# ── controls that fail (E4): each must make the run fail with its own reason ──


def _rewrite_input(w: dict, which: str, change: Callable[[list[dict]], None]) -> None:
    """Change one JSONL input of the fake world and re-record its sha256 in the breakdown's
    meta.json (``which``: decisions_rows or second_rows)."""
    path = w[{"decisions_rows": "rows_path", "second_rows": "second_path"}[which]]
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]
    change(rows)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    meta_p = w["breakdown"].parent / "meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["files_sha256"][which]["sha256"] = io.sha256_file(path)
    meta_p.write_text(json.dumps(meta), encoding="utf-8")


def _set(path: list, value: Any) -> Callable[[list[dict]], None]:
    def change(rows: list[dict]) -> None:
        obj: Any = rows
        for k in path[:-1]:
            obj = obj[k]
        obj[path[-1]] = value
    return change


@pytest.mark.parametrize("variant", ["search_b_row", "edits_b", "decisions_row"])
def test_control_unedited_fails(tmp_path: Path, clean_git, variant: str) -> None:
    """E4 (1) at pair 2's moment (GC, 120): each of the three answers differing alone fails."""
    w = _world(tmp_path)
    be = FakeBackend()
    want = {"edits_b": [L18, R], "search_b_row": [L18, R], "decisions_row": [L18, R]}
    if variant == "search_b_row":
        _rewrite_input(w, "second_rows", _set([1, "moments", 0, "length"], 17))
        want["search_b_row"] = [17, R]
    elif variant == "edits_b":
        be.answers[(GC, 120, "none")] = (17, R)
        want["edits_b"] = [17, R]
    else:   # edits_b == search_b's row, both != the decisions row (120 + 19 >= 130: still in T)
        _rewrite_input(w, "decisions_rows", _set([1, "moments", 0, "solve", "length"], 19))
        want["decisions_row"] = [19, R]
    code, rep, _ = _run(w, tmp_path / "out", be)
    assert code == 1
    (fail,) = rep["controls"]["unedited"]["failures"]
    assert (fail["pair"], fail["guid"], fail["s"]) == (2, GC, 120)
    assert {k: fail[k] for k in want} == want and fail["ok"] is False
    assert "control (1) unedited fails at 1 pair-moments" in rep["verdict"]["reasons"]


class Patched(FakeBackend):
    """A FakeBackend whose solved results of one edit kind get some fields replaced (a value,
    or a function of the result)."""

    def __init__(self, kind: str, **fields: Any) -> None:
        super().__init__()
        self.kind, self.fields = kind, fields

    def solve(self, guid: str, s: int, edit: E.Edit) -> tuple[dict, dict]:
        res, t = super().solve(guid, s, edit)
        if edit.kind == self.kind and res.get("status") == "solved":
            res.update({k: v(res) if callable(v) else v for k, v in self.fields.items()})
        return res, t


@pytest.mark.parametrize("kind, fields, reason", [
    ("log_noop", {"length": lambda r: r["length"] + 1}, "control (2) no-op fails"),
    ("log_noop", {"key_parts_changed": ["move_log"]}, "control (2) no-op fails"),
    ("timer_noop", {"first_set": ["ACTION1"]}, "control (2) no-op fails"),
    ("timer_noop", {"key_parts_changed": ["time"]}, "control (2) no-op fails"),
    ("log", {"key_parts_changed": ["move_log", "stale_log"]},
     "control (3) edit scope fails at 2 edits"),
    ("log", {"log_is_donor": False}, "control (3) edit scope fails at 2 edits"),
    ("timer", {"key_parts_changed": ["player", "time"]},
     "control (3) edit scope fails at 2 edits"),
    ("timer", {"count": 5}, "control (3) edit scope fails at 2 edits"),
    ("timer", {"bar": [-2, 63]}, "control (3) edit scope fails at 2 edits"),
    ("timer", {"time_in_key": True}, "control (3) edit scope fails at 2 edits"),
])
def test_controls_noop_and_scope_fail(tmp_path: Path, clean_git, kind: str, fields: dict,
                                      reason: str) -> None:
    code, rep, _ = _run(_world(tmp_path), tmp_path / "out", Patched(kind, **fields))
    assert code == 1 and rep["verdict"]["reasons"] == [reason]
    if kind == "timer" and "key_parts_changed" not in fields:
        assert {x["timer_is_fresh"] for x in rep["controls"]["edit_scope"]["failures"]} == \
            {False}


def test_git_info_rule(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """E6's dirty-tree rule on a scratch repository: the run's own results do not count,
    untracked files count one by one, and a config that hides them does not."""
    empty = tmp_path / "empty-gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))   # git_info's git, isolated too
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    repo = tmp_path / "repo"
    repo.mkdir()
    git_in(repo, "init", "-q")
    git_in(repo, "commit", "-q", "--allow-empty", "-m", "x")
    head = git_out(repo, "rev-parse", "HEAD").strip()
    own = repo / "results" / "realplay_decisions" / "indep_edits" / "r" / "f.json"
    own.parent.mkdir(parents=True)
    own.write_text("{}", encoding="utf-8")
    assert E.git_info(repo) == {"git_commit": head, "git_dirty": False, "git_dirty_paths": 0}
    (repo / "sub").mkdir()
    for n in ("a.py", "b.py"):
        (repo / "sub" / n).write_text("x", encoding="utf-8")
    # 2, not 1: without --untracked-files=all git prints one "?? sub/" line
    assert E.git_info(repo) == {"git_commit": head, "git_dirty": True, "git_dirty_paths": 2}
    for k, v in (("GIT_CONFIG_COUNT", "1"), ("GIT_CONFIG_KEY_0", "status.showUntrackedFiles"),
                 ("GIT_CONFIG_VALUE_0", "no")):
        monkeypatch.setenv(k, v)
    assert E.git_info(repo)["git_dirty_paths"] == 2   # the explicit flag wins over the config
    for k in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0"):
        monkeypatch.delenv(k)
    near = repo / "results" / "realplay_decisionsX" / "c"
    near.parent.mkdir()
    near.write_text("x", encoding="utf-8")
    assert E.git_info(repo)["git_dirty_paths"] == 3   # the exclude is that directory only


def test_refuses_a_cached_input_that_differs_or_is_absent(
        tmp_path: Path, clean_git, monkeypatch: pytest.MonkeyPatch) -> None:
    rel = "arc_games/g50t/v/g50t.py"
    raw = tmp_path / "raw"
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    f = raw / rel
    f.parent.mkdir(parents=True)
    f.write_text("game source\n", encoding="utf-8")
    be = FakeBackend()
    w = _world(tmp_path, meta_extra={"inputs_sha256": {rel: "0" * 64}})
    with pytest.raises(E.Refusal, match=r"arc_games/g50t/v/g50t\.py \(differs\)"):
        _run(w, tmp_path / "out", be)
    assert not (tmp_path / "out").exists() and not be.calls
    w = _world(tmp_path, meta_extra={"inputs_sha256": {rel: io.sha256_file(f)}})
    code, rep, _ = _run(w, tmp_path / "out", be)
    assert code == 0 and rep["breakdown"]["inputs_check"]["checked"][rel] == "equal"
    f.unlink()
    be2 = FakeBackend()
    with pytest.raises(E.Refusal, match=r"arc_games/g50t/v/g50t\.py \(absent\)"):
        _run(w, tmp_path / "out2", be2)   # a fresh out dir, so 'exists' cannot mask it
    assert not (tmp_path / "out2").exists() and not be2.calls


# ── a run that stops early (E6) ───────────────────────────────────────────────


class Interrupting(FakeBackend):
    """Raises KeyboardInterrupt at its n-th solve; records what meta.json said at the first."""

    def __init__(self, n: int, out: Path) -> None:
        super().__init__()
        self.n, self.out = n, out
        self.seen: tuple = ()

    def solve(self, guid: str, s: int, edit: E.Edit) -> tuple[dict, dict]:
        if not self.calls:
            meta = json.loads((self.out / "meta.json").read_text(encoding="utf-8"))
            self.seen = (meta["exit_reason"], sorted(p.name for p in self.out.iterdir()))
        if len(self.calls) + 1 == self.n:
            raise KeyboardInterrupt
        return super().solve(guid, s, edit)


def test_interrupted_run_leaves_a_record_and_no_report(tmp_path: Path, clean_git) -> None:
    w, out = _world(tmp_path), tmp_path / "out"
    assert _run(w, out)[0] == 0   # an earlier complete run
    be = Interrupting(3, out)
    with pytest.raises(KeyboardInterrupt):
        _run(w, out, be, overwrite=True)
    # before the first solve: the old report is gone and meta.json says running
    assert be.seen == ("running", ["meta.json"])
    assert sorted(p.name for p in out.iterdir()) == ["meta.json", E.PARTIAL]
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["exit_reason"] == "interrupted" and meta["exit_code"] is None
    assert meta["solves_done"] == 2 and meta["solve_timing"]["n"] == 2
    assert meta["outputs"] == ["meta.json", E.PARTIAL] and "finished_utc" in meta
    assert len(json.loads((out / E.PARTIAL).read_text(encoding="utf-8"))) == 2
    # a re-run is not refused (no report.json), and replaces the partial record
    code, _, meta2 = _run(w, out)
    assert code == 0 and meta2["exit_reason"] == "completed"
    assert sorted(p.name for p in out.iterdir()) == ["meta.json", "report.json", "report.md"]


def test_error_after_the_solves_leaves_no_report(tmp_path: Path, clean_git,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(rep: dict) -> str:
        raise RuntimeError("boom")

    monkeypatch.setattr(E, "render_md", boom)
    out = tmp_path / "out"
    with pytest.raises(RuntimeError, match="boom"):
        _run(_world(tmp_path), out)
    assert sorted(p.name for p in out.iterdir()) == ["meta.json", E.PARTIAL]
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["exit_reason"] == "error: RuntimeError: boom"
    assert meta["solves_done"] == len(json.loads((out / E.PARTIAL).read_text(encoding="utf-8")))


def test_report_json_is_written_last(tmp_path: Path, clean_git,
                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """A hard kill (no except runs) between the final writes must not leave a report.json
    beside a meta.json that still says running: report.json, the file the existing-report
    refusal looks for, comes last."""
    order: list[str] = []
    real = E._write_text

    def spy(path: Path, text: str) -> None:
        order.append(path.name)
        real(path, text)

    monkeypatch.setattr(E, "_write_text", spy)
    assert _run(_world(tmp_path), tmp_path / "out")[0] == 0
    assert order == ["meta.json", "report.md", "meta.json", "report.json"]


def test_main_reports_an_interrupt(monkeypatch: pytest.MonkeyPatch,
                                   capsys: pytest.CaptureFixture) -> None:
    def interrupted(**kw: Any) -> tuple:
        raise KeyboardInterrupt

    monkeypatch.setattr(E, "run", interrupted)
    assert E.main(["--pairs", "1"]) == 1
    assert "interrupted" in capsys.readouterr().err


# ── the real G50T (skips without the cache and the rows) ──────────────────────

ROWS_PATH = E.default_paths(E.DEFAULT_RUN_ID)["rows"]


def _have_cache() -> bool:
    return (io.games_dir() / "g50t").exists() and ROWS_PATH.exists()


needs_cache = pytest.mark.skipif(not _have_cache(), reason="no cached G50T game or decisions "
                                 "rows (set PERSISTGYM_RAW_DIR)")


@pytest.fixture(scope="module")
def real() -> dict:
    rows = E.load_rows(ROWS_PATH)
    _, _, moments = E.select_pairs(rows, io.load_pairs(), [27, 102])
    for ms in moments.values():
        for m in ms:
            if not io.recording_path(E.G50T, m["guid"]).exists():
                pytest.skip("recording not cached")
    be = E.RealBackend(time_limit=120.0, mem_limit_mb=E.B.MEM_LIMIT_MB, memo_cap=E.B.MEMO_CAP)
    start = be.start()
    (swap,) = E.plan_log_swaps(rows, {27: moments[27]}, 1 + start["start_length"])
    timer_m = (next(m for m in moments[102] if m["s"] == 123))
    wanted: dict[str, list[int]] = {}
    for m in (swap["P"], swap["N"], timer_m):
        wanted.setdefault(m["guid"], []).append(m["s"])
    return {"be": be, "start": start, "swap": swap, "timer": timer_m,
            "facts": be.facts(wanted)}


@needs_cache
def test_real_log_swap_reproduces_the_other_side(real: dict) -> None:
    be, swap = real["be"], real["swap"]
    P, N = swap["P"], swap["N"]
    fp, fn = real["facts"][(P["guid"], P["s"])], real["facts"][(N["guid"], N["s"])]
    assert fp["replay"] == fn["replay"] == "exact" and fp["player"] == fn["player"]
    assert fp["log_len"] != fn["log_len"]
    n_ed, _ = be.solve(N["guid"], N["s"], E.Edit("log", (P["guid"], P["s"])))
    p_ed, _ = be.solve(P["guid"], P["s"], E.Edit("log", (N["guid"], N["s"])))
    for res, other, own in ((n_ed, P, fn), (p_ed, N, fp)):
        assert res["status"] == "solved", res
        assert res["copy_check"]["equal"] and res["verified"] and res["reset_is_start"]
        assert res["key_parts_changed"] == ["move_log"] and res["log_is_donor"]
        assert res["count"] == own["counter"]   # the counter is not touched
        assert E.answer(res) == (other["length"], other["first_set"])


@needs_cache
def test_real_noop_log_edit_gives_the_unedited_answer(real: dict) -> None:
    be, P = real["be"], real["swap"]["P"]
    base, _ = be.solve(P["guid"], P["s"], E.NONE)
    noop, _ = be.solve(P["guid"], P["s"], E.Edit("log_noop"))
    assert base["status"] == noop["status"] == "solved"
    assert E.answer(base) == (P["length"], P["first_set"])
    for k in ("length", "first_set", "action_lengths", "action_lengths_at_least"):
        assert base[k] == noop[k], k
    assert noop["key_parts_changed"] == [] and base["key_parts_changed"] == []


@needs_cache
def test_real_timer_moment(real: dict) -> None:
    be, m, start = real["be"], real["timer"], real["start"]
    f = real["facts"][(m["guid"], m["s"])]
    threshold = start["loss_threshold"]
    # lost when -x > width, x = x0 - count // 2 (L2844-2849): count >= 2 * (width + 1 + x0)
    assert threshold == 2 * (start["bar_width"] + 1 + start["fresh_bar"][0])
    assert f["counter"] + m["length"] >= threshold and f["bar_in_level"]
    res, _ = be.solve(m["guid"], m["s"], E.Edit("timer"))
    assert res["status"] == "solved", res
    assert res["count"] == start["fresh_counter"] and res["bar"] == start["fresh_bar"]
    assert res["key_parts_changed"] == ["time"] and not res["time_in_key"]
    assert res["copy_check"]["equal"] and res["verified"]
    # an edited shortest solution runs the unedited state's timer out before it wins
    sol = res["solutions"][res["first_set"][0]]
    assert f["counter"] + len(sol) >= threshold
    outs = replay.branch(E.G50T, m["guid"], m["s"], sol)
    assert max(o.status[1] for o in outs) == 0
    assert any(o.status[0] == "GAME_OVER" for o in outs)

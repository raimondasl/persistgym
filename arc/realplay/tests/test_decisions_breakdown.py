"""Tests of arc/realplay/decisions_breakdown.py.

On hand-made rows (no engine): sections 0, 1, 2, 4, 4b, 5 and 9, the scope sentence (BD1), the
RESET classes (BD10), sections 3, 7 and 8 on fabricated replayed states, every sentence of the
markdown (sentinel values), and the refusals (BD0, the dirty tree, the output folder). With the
G50T game files (skipped without them): the field walk (BD7), the history-proof bound (BD12) and
the level budget (BD13). On the real cache (skipped without it): the whole run on four known
pairs, with byte-identical outputs from a second process with another hash seed.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from arc.public import sessions
from arc.realplay import decisions as D
from arc.realplay import decisions_breakdown as B
from arc.realplay import io
from arc.realplay import solver as S

GIT = {"git_commit": "0" * 40, "git_dirty": False, "git_dirty_paths": 0}
CAP = 18
BD12 = {"h0": 17, "ds": 12, "db_start": 4, "bound_cap": 18, "db_threshold": 5,
       "layout_strong": True}


# ── Hand-made rows ────────────────────────────────────────────────────────────


def moves(first, extras, length=None, hows=None):
    """Move values as decisions.py writes them; ``how`` as solver.move_value sets it."""
    out = {}
    for a in S.ACTIONS:
        e = 0 if a in first else extras.get(a, 1)
        how = "optimal" if a in first else ("cap" if length == CAP else "search")
        out[a] = {"label": a, "status": S.SOLVED, "extra": e, "extra_lo": e, "extra_hi": e,
                  "how": (hows or {}).get(a, how)}
    return out


def moment(guid, s, matched, length, first, extras=None, next_label="ACTION1",
           h_root=None, hows=None):
    return {"guid": guid, "config": f"cfg-{guid}", "harness": "standard" if matched
            else "provider adapter", "s": s, "matched_moment": matched,
            "solve": {"status": S.SOLVED, "length": length, "first_actions": list(first),
                      "witness": ["RESET"], "nodes": 1, "lower_bound": length,
                      "h_root": length if h_root is None else h_root, "passes": [],
                      "reason": None},
            "moves": moves(first, extras or {}, length, hows), "next_label": next_label}


def make_row(index, ma, mb, episode):
    r = {"pair": index, "game_id": D.G50T, "found_by": "probes", "episode": episode,
         "harnesses": [ma["harness"], mb["harness"]], "in_cache": True,
         "replayed_exactly": True, "counts": True, "shown": True, "verified": True,
         "skips": [], "witness_engine_errors": 0, "network_blocked": 0, "moments": [ma, mb]}
    firsts = [m["solve"]["first_actions"] for m in r["moments"]]
    r["relation"] = D.relation(*firsts)
    for j, m in enumerate(r["moments"]):
        m["extra_other"] = D.extra_other(m["moves"], firsts[1 - j])
        m["next_action"] = D._next_action(m, None)
    r["regret_safe"] = D.regret_safe(ma["moves"], mb["moves"])
    return json.loads(json.dumps(r))


@pytest.fixture
def rows():
    e1, e2, e3 = ["g1", "g2", 0], ["g4", "g2", 1], ["g4", "g5", 2]
    out = [
        # g1@5 (no progress) is a matched step of two pairs: disjoint, then overlap
        make_row(21, moment("g1", 5, True, 18, ["RESET"], {}, "ACTION3"),
                 moment("g2", 3, False, 15, ["ACTION4"], {"RESET": 3}), e1),
        make_row(22, moment("g1", 5, True, 18, ["RESET"], {}, "ACTION3"),
                 moment("g3", 9, False, 18, ["ACTION5", "RESET"], {}), e1),
        # g4@7 makes progress; its next action is optimal
        make_row(23, moment("g4", 7, True, 13, ["ACTION5"], {"RESET": 5}, "ACTION5"),
                 moment("g2", 4, False, 18, ["RESET"], {}), e2),
        # two no-progress matched steps late in their runs; g4@380 presses RESET
        make_row(24, moment("g4", 380, True, 18, ["RESET"], {}, "RESET"),
                 moment("g5", 2, True, 18, ["RESET"], {}), e3),
    ]
    unverified = make_row(25, moment("g6", 1, True, 14, ["ACTION4"], {}),
                          moment("g7", 1, False, 18, ["RESET"], {}), ["g6", "g7", 0])
    unverified["verified"] = False
    return out + [unverified]


def fake_pairs(rows, path: Path) -> Path:
    """A pair list (``io.PAIRS_FORMAT``) whose entries match the hand-made rows (BD0)."""
    n = max(r["pair"] for r in rows) + 1
    by = {r["pair"]: r for r in rows}
    pairs = []
    for i in range(n):
        r = by.get(i)
        if r is None:
            pairs.append({"pair": i, "game_id": "other-00000000", "episode": ["x", "y", 0],
                          "moments": []})
            continue
        pairs.append({"pair": i, "game_id": r["game_id"], "found_by": r["found_by"],
                      "episode": r["episode"],
                      "moments": [{"guid": m["guid"], "config": m["config"],
                                   "harness": m["harness"], "s": m["s"],
                                   "in_public_cache": True} for m in r["moments"]]})
    path.write_text(json.dumps({"format": io.PAIRS_FORMAT, "n_pairs": n, "pairs": pairs}),
                    encoding="utf-8")
    return path


# ── Fabricated replayed states and run facts (no engine) ──────────────────────


def fab_states(rows, **over):
    """BD6's features for every moment of the verified rows; ``over``: "guid@s" -> fields."""
    out = {}
    for r in rows:
        if not r["verified"]:
            continue
        for m in r["moments"]:
            k = (m["guid"], m["s"])
            prog = m["solve"]["length"] < CAP
            out[k] = {"counter": m["s"] % 100, "bar_x": 0, "bound": m["solve"]["h_root"],
                      "log": 3 if prog else 12, "ghosts": 0, "slots": 0, "pos": [10, 20],
                      "fingerprint": f"fp-{m['guid']}-{m['s']}", "history_proof": None,
                      "state": "NOT_FINISHED"}
    for key, fields in over.items():
        guid, s = key.split("@")
        out[(guid, int(s))].update(fields)
    return out


def fab_facts(guids, n_lines=391, levels=0, **per_guid):
    out = {}
    for g in guids:
        n, lv = per_guid.get(g, (n_lines, levels))
        out[g] = {"n_lines": n, "resets": [], "game_over_lines": 0,
                  "max_levels_completed": lv, "labels": ["RESET"] + ["ACTION1"] * (n - 1)}
    return out


def _brief(m):
    return {"status": S.SOLVED, "length": m["solve"]["length"],
            "first_actions": list(m["solve"]["first_actions"]), "reason": None}


def fab_swaps(rows):
    """BD7's log swap as if it reproduced in every disjoint pair."""
    out = {}
    for r in rows:
        if r["verified"] and r["relation"] == D.DISJOINT:
            p, n = B.progress_sides(r, CAP)
            out[r["pair"]] = {B.NO_PROGRESS: _brief(p), B.PROGRESS: _brief(n)}
    return out


def fab_inputs(rows):
    return {"rows": rows, "summary": {"start": {"cap": CAP}},
            "meta": {"definitions_version": "dv", "solver_definitions_version": "sv",
                     "pairs_selected": "21-24"},
            "second_meta": {"definitions": "bv"},
            "checks": {"code_not_compared": ["solver_check.py"], "code_differs_from_run": []},
            "rows_b": {r["pair"]: b_row(r) for r in rows if r["verified"]}, "start_b": 17}


def fab_breakdown(rows, *, states=None, solved=None, facts=None, other=None, swaps=None):
    other = other if other is not None else {
        r["pair"]: ["vgwycxsxjz.uocsatwnyt"] for r in rows
        if r["verified"] and r["relation"] == D.DISJOINT}
    return B.breakdown(fab_inputs(rows), states or fab_states(rows), solved or {},
                       facts or fab_facts(["g1", "g4", "g5"]), [], 130, 390, "t1", other,
                       swaps or fab_swaps(rows), dict(BD12))


# ── Sections on rows alone ────────────────────────────────────────────────────


def test_progress_and_patterns():
    assert B.progress_of(13, CAP) == B.PROGRESS and B.progress_of(18, CAP) == B.NO_PROGRESS
    assert B.progress_of(None, CAP) == D.UNKNOWN
    with pytest.raises(ValueError):
        B.progress_of(19, CAP)
    assert B.pattern([B.NO_PROGRESS, B.PROGRESS]) == "progress + no progress"
    assert B.pattern([B.PROGRESS, B.PROGRESS]) == "progress + progress"
    assert B.pattern([B.UNKNOWN, B.PROGRESS]) == D.UNKNOWN


def test_section1_relation_by_progress(rows):
    s = B.relation_by_progress(rows, CAP)
    assert s["pairs"] == 4
    t = s["table"]
    assert t[D.DISJOINT]["progress + no progress"] == 2
    assert t[D.OVERLAP]["no progress + no progress"] == 1
    assert t[D.EQUAL]["no progress + no progress"] == 1
    assert t["non-disjoint"]["no progress + no progress"] == 2
    assert s["disjoint_counter_examples"] == []
    assert s["second_move_ties_reset"] == {"pairs": 1, "both_moments": 0,
                                           "by_set": {"ACTION5+RESET": 1}}
    # a disjoint pair of two progress states is listed as a counter-example
    odd = make_row(30, moment("g8", 4, True, 15, ["ACTION4"], {}),
                   moment("g9", 4, False, 15, ["ACTION5"], {}), ["g8", "g9", 0])
    s = B.relation_by_progress([*rows, odd], CAP)
    assert s["disjoint_counter_examples"] == [{"pair": 30, "pattern": "progress + progress"}]


def test_section2_episodes(rows):
    s = B.episodes(rows)
    assert s["episodes"] == 3 and s["with_disjoint_pair"] == 2
    assert s["run_pairs"] == 3
    assert s["with_differing_sets"] == 2
    assert s["disjoint_pairs_per_such_episode"] == {"1": 2}
    assert s["pairs_per_episode"] == {"1": 2, "2": 1}
    # a second offset of the same two runs is another episode, not another run pair
    more = make_row(26, moment("g4", 50, True, 18, ["RESET"], {}),
                    moment("g5", 51, True, 18, ["RESET"], {}), ["g4", "g5", 3])
    s = B.episodes([*rows, more])
    assert (s["episodes"], s["run_pairs"]) == (4, 3)


def test_section4_steps(rows):
    s = B.step_breakdown(rows, CAP)
    assert (s["steps"], s["runs"]) == (4, 3)
    assert s["by_progress"] == {B.NO_PROGRESS: 3, B.PROGRESS: 1, D.UNKNOWN: 0}
    assert s["disjoint_some_pair"] == 2 and s["disjoint_every_pair"] == 1
    assert s["disjoint_some_by_progress"] == {B.NO_PROGRESS: 1, B.PROGRESS: 1, D.UNKNOWN: 0}
    # g1@5: (a) = 1 in the disjoint pair, 0 in the overlap pair (RESET is shared)
    assert s["a_positive_some_pair"] == 2 and s["a_positive_every_pair"] == 1
    assert s["steps_in_more_than_one_pair"] == 1
    g4 = next(x for x in s["per_run"] if x["guid"] == "g4")
    assert (g4["steps"], g4[B.NO_PROGRESS], g4[B.PROGRESS]) == (2, 1, 1)
    assert (g4["disjoint_some"], g4["disjoint_some_progress"], g4["disjoint_every"]) == (
        1, 1, 1)
    assert g4["config"] == "cfg-g4"


def test_a_step_whose_values_differ_between_pairs_is_refused(rows):
    bad = copy.deepcopy(rows)
    bad[1]["moments"][0]["solve"]["length"] = 17
    with pytest.raises(ValueError, match="differ"):
        B.step_breakdown(bad, CAP)


def test_section4b_size_of_a_and_b(rows):
    s = B.regret_sizes(rows, CAP)
    # L = 18 pair-moments: g1@5 twice, g3@9, g2@4, g4@380, g5@2; distinct: 5
    assert (s["cap_pair_moments"], s["cap_moments"]) == (6, 5)
    assert s["cap_non_optimal_by_how_extra"] == {"pair_moments": {"cap, extra 1": 29},
                                                 "moments": {"cap, extra 1": 24}}
    assert s["disjoint_pairs"] == 2
    assert s["disjoint_no_progress_first"] == {"RESET": 2}
    assert s["disjoint_no_progress_a"] == {"1 (cap)": 2}
    # g2@3: (a) = e(RESET) = 3 = 18 - 15; g4@7: 5 = 18 - 13
    assert s["disjoint_progress_a_is_cap_minus_length"] == 2
    # (b) = 1, reached by ACTION1-3 too, optimal in neither state
    assert s["disjoint_b_has_move_optimal_in_neither"] == s["disjoint_b_moves_known"] == 2
    assert s["b_by_relation"] == {D.EQUAL: {"0": 1}, D.OVERLAP: {"0": 1},
                                  D.DISJOINT: {"1": 2}, D.UNKNOWN: {}}
    assert s["step_max_a"][B.NO_PROGRESS] == {B.DIS_SOME: {"1": 1}, B.DIS_NONE: {"0": 2}}
    assert s["step_max_a"][B.PROGRESS] == {B.DIS_SOME: {"5": 1}, B.DIS_NONE: {}}


def test_section4b_counts_a_searched_move_apart_and_a_progress_side_off_the_cap(rows):
    # a no-progress move valued by a search (not by the cap) is counted apart
    searched = make_row(26, moment("g6", 1, True, 18, ["RESET"], {}, hows={"ACTION2": "search"}),
                        moment("g7", 1, True, 18, ["RESET"], {}), ["g6", "g7", 0])
    s = B.regret_sizes([*rows, searched], CAP)
    assert s["cap_non_optimal_by_how_extra"]["pair_moments"] == {"cap, extra 1": 38,
                                                                 "search, extra 1": 1}
    assert s["cap_non_optimal_by_how_extra"]["moments"] == {"cap, extra 1": 33,
                                                            "search, extra 1": 1}
    # a progress side whose (a) is not cap - L (RESET costs 2 here, not 18 - 15)
    off = copy.deepcopy(rows)
    off[0] = make_row(21, moment("g1", 5, True, 18, ["RESET"], {}, "ACTION3"),
                      moment("g2", 3, False, 15, ["ACTION4"], {"RESET": 2}), ["g1", "g2", 0])
    assert B.regret_sizes(off, CAP)["disjoint_progress_a_is_cap_minus_length"] == 1


def test_section5_next_actions(rows):
    s = B.next_actions(rows, CAP)
    np_, p = s[B.NO_PROGRESS], s[B.PROGRESS]
    assert (np_["steps"], np_["asked"], np_["not_asked"]) == (3, 3, 0)
    assert np_["next_is_reset"] == 1 and np_["next_is_optimal"] == 1
    assert np_["next_labels"] == {"ACTION1": 1, "ACTION3": 1, "RESET": 1}
    assert (p["steps"], p["next_is_optimal"]) == (1, 1)
    assert p["optimal_sets"] == {"ACTION5": 1}
    assert p["set_and_next"] == {"ACTION5 -> ACTION5": 1}


def test_section9_budget(rows):
    s = B.budget_section(rows, CAP, 390, fab_facts(["g1", "g4", "g5"]))
    assert s["steps"] == 1 and s["by_progress"] == {B.NO_PROGRESS: 1, B.PROGRESS: 0}
    assert s["items"][0] == {"guid": "g4", "config": "cfg-g4", "s": 380, "left": 10,
                             "length": 18, "progress": B.NO_PROGRESS, "disjoint_some": False}
    assert s["runs_not_spending_exactly_the_budget"] == [] and s["steps_excluded"] == 0
    # the boundary: 17 actions left < L = 18 counts, 18 left does not
    assert B.budget_section(rows, CAP, 397, fab_facts(["g1", "g4", "g5"], 398))["steps"] == 1
    assert B.budget_section(rows, CAP, 398, fab_facts(["g1", "g4", "g5"], 399))["steps"] == 0


def test_section9_leaves_out_runs_that_did_not_spend_exactly_the_budget(rows):
    # g4 stopped early (300 lines): its steps are not counted, and it is listed
    s = B.budget_section(rows, CAP, 390, fab_facts(["g1", "g4", "g5"], g4=(300, 0)))
    assert s["steps"] == 0 and s["steps_excluded"] == 2
    assert s["runs_not_spending_exactly_the_budget"] == [
        {"guid": "g4", "lines": 300, "max_levels_completed": 0}]
    # a run that cleared a level is left out too
    s = B.budget_section(rows, CAP, 390, fab_facts(["g1", "g4", "g5"], g4=(391, 1)))
    assert s["steps"] == 0 and [x["guid"] for x in s["runs_not_spending_exactly_the_budget"]
                                ] == ["g4"]


# ── Section 0: agreement with search_b ────────────────────────────────────────


def b_row(r, top=19):
    """search_b's row for a decisions row: exact lengths for F, RESET and the other F
    (--cross), lower bounds for the rest at progress moments (B7)."""
    ms = []
    for j, m in enumerate(r["moments"]):
        length = m["solve"]["length"]
        exact_for = set(m["solve"]["first_actions"]) | {"RESET"} | set(
            r["moments"][1 - j]["solve"]["first_actions"])
        lengths, at_least = {}, {}
        for a in S.ACTIONS:
            v = length + m["moves"][a]["extra"]
            if length == CAP or a in exact_for:
                lengths[a] = v
            else:
                at_least[a] = min(length + 1, top)
        ms.append({"guid": m["guid"], "s": m["s"], "status": "solved", "length": length,
                   "first_set": sorted(m["solve"]["first_actions"]),
                   "action_lengths": lengths, "action_lengths_at_least": at_least,
                   "verified": True, "copy_check": {"equal": True}, "count": m["s"] % 100})
    return {"pair": r["pair"], "status": "ok", "moments": ms,
            "sets": D.relation(*[m["first_set"] for m in ms])}


def test_section0_full_agreement(rows):
    rb = {r["pair"]: b_row(r) for r in rows}
    s = B.agreement(rows, rb, 19)
    c = s["counts"]
    assert c["moment_length"] == {"agree": 8, "disagree": 0, "not_comparable": 0}
    assert c["moment_set"]["agree"] == 8 and c["pair_relation"]["agree"] == 4
    assert c["pair_relation_field"]["agree"] == 4
    assert c["moment_a"] == {"agree": 8, "disagree": 0, "not_pinned": 0,
                             "not_comparable": 0}
    # (b) is pinned in all four: the unsearched intervals [1, 19 - L] never undercut 1
    assert c["pair_b"] == {"agree": 4, "disagree": 0, "not_pinned": 0, "not_comparable": 0}
    assert s["disagreements"] == []
    assert s["second_checks"]["second_verified"] == 8


def test_section0_disagreements_are_listed(rows):
    rb = {r["pair"]: b_row(r) for r in rows}
    m0 = rb[21]["moments"][1]                    # g2@3: L 15, F {ACTION4}
    m0["action_lengths"]["RESET"] = 17          # (a) at g2@3 would be 2, not 3
    rb[23]["moments"][0].update(length=14)       # a length that differs
    s = B.agreement(rows, rb, 19)
    what = {(d["pair"], d.get("moment"), d["what"]) for d in s["disagreements"]}
    assert (21, 1, "(a)") in what and (23, 0, "length") in what
    assert s["counts"]["moment_length"]["disagree"] == 1
    del rb[24]
    assert B.agreement(rows, rb, 19)["pairs_missing_in_second"] == 1


def test_section0_b_not_pinned():
    """(b) cannot be pinned when an unsearched action's interval undercuts every exact one."""
    ma = moment("ga", 1, True, 15, ["ACTION4"], {"ACTION5": 2, "RESET": 3})
    mb = moment("gb", 1, False, 16, ["ACTION5"], {"ACTION4": 3, "RESET": 2})
    r = make_row(40, ma, mb, ["ga", "gb", 0])
    assert r["regret_safe"]["value"] == 1          # ACTION1-3: max(1, 1) in decisions
    rb = b_row(r)
    s = B.agreement([r], {40: rb}, 19)
    assert s["counts"]["pair_b"] == {"agree": 0, "disagree": 0, "not_pinned": 1,
                                     "not_comparable": 0}
    assert s["b_not_pinned"] == [{"pair": 40, "decisions": "1", "second": [1, 2]}]
    assert B._inside(s["b_not_pinned"][0])
    assert B._compare(D.interval(1, 1), D.interval(2, 3)) == "disagree"
    assert B._compare(D.interval(1, 1), D.interval(1, 1)) == "agree"
    assert B._compare(None, D.interval(1, 1)) == "not comparable"


# ── Sections 3, 7 and 8 on fabricated states ──────────────────────────────────


def test_section3_hidden_difference_and_log_swap(rows):
    states = fab_states(rows, **{"g2@3": {"pos": [10, 20], "log": 2, "bar_x": 1},
                                 "g4@7": {"pos": [16, 20], "log": 4, "slots": 1}})
    other = {21: ["level._sprites (drawing order)", "vgwycxsxjz.uocsatwnyt"],
             23: ["vgwycxsxjz.uocsatwnyt"]}
    swaps = fab_swaps(rows)
    s = B.hidden_difference(rows, states, CAP, other, swaps)
    assert s["pairs"] == 2 and s["not_progress_vs_no_progress"] == 0
    assert s["distinct_states"] == {B.PROGRESS: 2, B.NO_PROGRESS: 2}
    assert s["progress_side_other_harness"] == 1         # g2@3 (pair 21); g4@7 is Standard
    assert (s["pos_equal"], s["slots_equal"], s["ghosts_equal"]) == (1, 1, 2)
    assert s["no_progress_log_longer"] == 2
    assert s["log_swap"] == {"no_progress_with_progress_log": 2,
                             "progress_with_no_progress_log": 2, "both": 2}
    assert s["other_fields"] == {"level._sprites (drawing order)": 1,
                                 "vgwycxsxjz.uocsatwnyt": 2}
    assert s["log_lengths"] == {B.PROGRESS: {"2": 1, "4": 1}, B.NO_PROGRESS: {"12": 2}}
    # counters are s % 100: pair 21 is g1@5 (no progress) vs g2@3, pair 23 g2@4 vs g4@7
    assert s["counter_diff"] == {"2": 1, "-3": 1} and s["counter_equal"] == 0
    assert s["bar_equal"] == 1                           # g2@3's bar stands elsewhere
    assert s["max_counter_plus_length"] == 5 + 18        # g1@5 at L = 18
    assert [x["counter_diff"] for x in s["items"]] == [2, -3]
    # a swap that does not give the other side's L and F is counted as such
    swaps[23][B.PROGRESS] = {**swaps[23][B.PROGRESS], "length": 17}
    s = B.hidden_difference(rows, states, CAP, other, swaps)
    assert s["log_swap"] == {"no_progress_with_progress_log": 2,
                             "progress_with_no_progress_log": 1, "both": 1}
    item = next(x for x in s["items"] if x["pair"] == 23)
    assert not item["log_swap"]["progress_with_no_progress_log"]["as_other_side"]


def test_section8_history_proof_on_fabricated_states(rows):
    states = fab_states(rows, **{"g4@380": {"history_proof": B.HP_FAR},
                                 "g5@2": {"history_proof": B.HP_GAME_OVER}})
    s = B.history_section(rows, states, CAP)
    assert s["steps"] == 4 and s["no_progress_steps"] == 3
    assert s["no_progress_history_proof"] == {B.HP_GAME_OVER: 1, B.HP_FAR: 1, "rest": 1}
    assert s["no_progress_rest_h_root"] == {"18": 1}
    assert s["non_disjoint_steps"] == 2 and s["non_disjoint_history_proof"] == 2
    assert s["non_disjoint_h_root_cap"] == 2 and s["disjoint_some_history_proof"] == 0
    assert s["all_steps_h_root_cap"] == 3 and s["violations"] == []
    # a history-proof class at a progress step contradicts the bound: listed
    states[("g4", 7)]["history_proof"] = B.HP_FAR
    s = B.history_section(rows, states, CAP)
    assert s["violations"] == [{"guid": "g4", "s": 7, "h_root": 13, "length": 13}]


def test_section7_timer_on_fabricated_states(rows):
    # (a): g4@380 at counter 120 can bind (120 + 18 >= 130); g5@2 at 2 cannot
    states = fab_states(rows, **{"g4@380": {"counter": 120, "fingerprint": "same"},
                                 "g5@2": {"counter": 2, "fingerprint": "same"},
                                 "g3@9": {"fingerprint": "fp-g1-5", "counter": 5}})
    keys = B.timer_moments(rows, states, 130)
    assert keys == [("g4", 380), ("g5", 2)]
    # (b): with the timer set back g4@380 would play ACTION4: pair 24 becomes disjoint
    solved = {("g4", 380): {"control": {"status": S.SOLVED, "length": 18,
                                        "first_actions": ["RESET"], "reason": None},
                            "zeroed": {"status": S.SOLVED, "length": 16,
                                       "first_actions": ["ACTION4"], "reason": None}},
              ("g5", 2): {"control": {"status": S.SOLVED, "length": 18,
                                      "first_actions": ["RESET"], "reason": None},
                          "zeroed": {"status": S.SOLVED, "length": 18,
                                     "first_actions": ["RESET"], "reason": None}}}
    s = B.timer_section(rows, states, solved, 130, CAP)
    assert s["a_steps"] == 1 and s["a_by_progress"] == {B.NO_PROGRESS: 1}
    assert s["b_moments_resolved"] == 2 and s["b_control_reproduces_row"] == 2
    assert [(x["guid"], x["s"]) for x in s["b_matched_steps_changed"]] == [("g4", 380)]
    assert s["b_pairs_touched"] == 1
    assert s["b_pairs_changed"] == [{"pair": 24, "relation": D.EQUAL,
                                     "zeroed_relation": D.DISJOINT,
                                     "moments": [["g4", 380], ["g5", 2]]}]
    # (c): pair 24's states share a fingerprint and differ in the counter; pair 22's
    # share one and its counters are equal
    assert s["c_timer_only_pairs"] == [{"pair": 24, "relation": D.EQUAL,
                                        "counters": [120, 2]}]
    assert s["c_timer_only_by_relation"] == {D.EQUAL: 1, D.OVERLAP: 0, D.DISJOINT: 0,
                                             D.UNKNOWN: 0}
    assert s["c_same_fingerprint_same_counter"] == [{"pair": 22, "relation": D.OVERLAP,
                                                    "counters": [5, 5]}]


# ── Scope (BD1) and the markdown ───────────────────────────────────────────────


def test_scope_counts_pairs_and_runs(rows):
    s6 = B.reset_section(rows, fab_facts(["g1", "g4", "g5"]), 390)
    sc = B.scope(rows, s6)
    assert (sc["pairs"], sc["recordings"], sc["moments"], sc["pair_moments"]) == (4, 5, 7, 8)
    assert sc["pairs_with_other_harness"] == 3          # 21, 22, 23: g2 and g3 are Adapter
    assert sc["pairs_with_other_harness_disjoint"] == 2
    assert sc["other_harness_recordings"] == 2 and sc["other_harnesses"] == [
        "provider adapter"]
    assert sc["pairs_with_unmatched_moment"] == 3
    assert sc["pairs_with_unmatched_standard_moment_only"] == 0
    assert B.runs_phrase(sc) == "3 Standard runs that never cleared level 1"
    assert B.pairs_phrase(sc).startswith(
        "4 verified pairs in 5 recordings; 3 of those pairs (2 of them disjoint) have one "
        "moment from a Provider Adapter run (2 recordings)")
    # a step run that cleared a level changes the sentence; so does a non-Standard one
    s6 = B.reset_section(rows, fab_facts(["g1", "g4", "g5"], g4=(391, 1)), 390)
    assert B.runs_phrase(B.scope(rows, s6)) == "3 Standard runs (1 of them cleared level 1)"
    assert B.runs_phrase({**sc, "step_runs_all_standard": False}) == (
        "3 runs (not all Standard) that never cleared level 1")


def test_markdown_scope_follows_the_runs(rows):
    md = B.breakdown_markdown(fab_breakdown(rows))
    assert "come from 3 Standard runs that never cleared level 1" in md
    md = B.breakdown_markdown(fab_breakdown(
        rows, facts=fab_facts(["g1", "g4", "g5"], g4=(391, 2))))
    assert "never cleared" not in md
    assert "come from 3 Standard runs (1 of them cleared level 1)" in md
    assert "Runs not counted because they do not have exactly 391 lines or cleared a " \
           "level: g4 (391 lines, 2 levels) (2 steps)." in md


SENTINELS = [
    # (path in breakdown.json, value, text that must hold it)
    (("s4_steps", "disjoint_some_pair"), 9101, "Disjoint in some pair: 9101 steps"),
    (("s4_steps", "disjoint_every_pair"), 9102, "disjoint in every pair: 9102."),
    (("s4_steps", "a_positive_some_pair"), 9103, "(a) > 0 in some pair: 9103;"),
    (("s4_steps", "a_positive_every_pair"), 9104, "in every pair: 9104 (their size: 4b)"),
    (("s4_steps", "steps_in_more_than_one_pair"), 9105, "one pair: 9105."),
    (("s2_episodes", "episodes"), 9201, "9201 episodes (over 9202 run pairs)"),
    (("s2_episodes", "run_pairs"), 9202, "(over 9202 run pairs) hold a verified pair"),
    (("s2_episodes", "with_disjoint_pair"), 9203, "pair; 9203 hold a disjoint pair"),
    (("s2_episodes", "with_differing_sets"), 9204, "and 9204 a pair whose sets differ"),
    (("s3_hidden_difference", "pairs"), 9300, "9300 disjoint pairs, each progress"),
    (("s3_hidden_difference", "log_swap", "no_progress_with_progress_log"), 9301,
     "the progress side's in 9301 of 9300 pairs"),
    (("s3_hidden_difference", "log_swap", "progress_with_no_progress_log"), 9302,
     "the no-progress side's in 9302 of 9300; both in 9303."),
    (("s3_hidden_difference", "log_swap", "both"), 9303, "both in 9303."),
    (("s3_hidden_difference", "pos_equal"), 9304, "The player cell is equal in 9304 pairs"),
    (("s3_hidden_difference", "slots_equal"), 9305, "the slots used in 9305,"),
    (("s3_hidden_difference", "ghosts_equal"), 9306, "the number of ghosts in 9306."),
    (("s3_hidden_difference", "no_progress_log_longer"), 9307, "is the longer in 9307."),
    (("s3_hidden_difference", "progress_side_other_harness"), 9308,
     "9308 progress sides come from another harness"),
    (("s8_history_proof", "no_progress_steps"), 9404, "Of 9404 no-progress matched steps"),
    (("s8_history_proof", "no_progress_history_proof", B.HP_FAR), 9401,
     "steps, 9401 are history-proof with no ghost and the button at least 9501 moves"),
    (("s8_history_proof", "no_progress_history_proof", B.HP_GAME_OVER), 9402,
     "9402 at GAME_OVER"),
    (("s8_history_proof", "no_progress_history_proof", "rest"), 9403,
     "and 9403 are not history-proof"),
    (("s8_history_proof", "non_disjoint_steps"), 9405, "Of the 9405 steps disjoint in no"),
    (("s8_history_proof", "non_disjoint_history_proof"), 9406, "pair, 9406 are history-proof"),
    (("s8_history_proof", "non_disjoint_h_root_cap"), 9407, "9407 have `h_root` = 18."),
    (("bd12", "db_threshold"), 9501, "i.e. the button at least 9501 moves from the player"),
    (("bd12", "bound_cap"), 9502, "the solver's bound (S5 in `solver.py`) is 1 + H0 = 9502"),
    (("s9_budget", "steps"), 9601, "left of the 390: 9601 ("),
    (("scope", "step_runs"), 9701, "come from 9701 Standard runs that never cleared"),
    (("scope", "pairs"), 9702, "come from 9702 verified pairs in"),
    (("scope", "pairs_with_other_harness"), 9703, "; 9703 of those pairs (9704 of them"),
    (("scope", "pairs_with_other_harness_disjoint"), 9704, "(9704 of them disjoint) have one"),
    (("scope", "pairs_with_unmatched_moment"), 9705, "; 9705 pairs have a moment that is not"),
    (("replay", "counter_vs_second", "pair_moments", "agree"), 9801,
     "`count` at 9801 pair-moments (9802 moments)"),
    (("replay", "counter_vs_second", "moments", "agree"), 9802, "(9802 moments) and differ"),
    (("s4b_regret_sizes", "disjoint_progress_a_is_cap_minus_length"), 9901,
     "actions) in 9901 of 9902."),
    (("s4b_regret_sizes", "disjoint_pairs"), 9902, "Disjoint pairs (9902): F on"),
    (("s4b_regret_sizes", "disjoint_b_has_move_optimal_in_neither"), 9903,
     "in neither state in 9903 of 9904 disjoint pairs"),
    (("s4b_regret_sizes", "disjoint_b_moves_known"), 9904, "of 9904 disjoint pairs with"),
    (("s4b_regret_sizes", "cap_pair_moments"), 9905, "At the 9905 pair-moments with L = 18"),
    (("s4b_regret_sizes", "cap_moments"), 9906, "(9906 distinct moments)"),
    (("s6_resets", "totals", B.MODEL), 9951, "chosen by the model: 9951;"),
    (("s6_resets", "totals", B.HARNESS), 9952, "after GAME_OVER: 9952;"),
    (("s5_next_action", B.NO_PROGRESS, "next_is_reset"), 9961,
     "the next action is RESET at 9961 and optimal at 9962."),
    (("s5_next_action", B.NO_PROGRESS, "next_is_optimal"), 9962, "and optimal at 9962."),
    (("s5_next_action", B.PROGRESS, "next_is_optimal"), 9963,
     "the next action is optimal at 9963."),
    (("s1_relation_by_progress", "non_disjoint_pairs"), 9971, "some moment: 9972 of 9971"),
    (("s1_relation_by_progress", "second_move_ties_reset", "pairs"), 9972, ": 9972 of 9971"),
]


def test_markdown_prints_each_number_in_its_own_sentence(rows):
    """Each sentence must print the value of its own key: distinct sentinels catch a key
    swapped in an f-string."""
    b = fab_breakdown(rows)
    for path, value, _ in SENTINELS:
        d = b
        for k in path[:-1]:
            d = d[k]
        assert path[-1] in d, path
        d[path[-1]] = value
    md = B.breakdown_markdown(b)
    for path, value, text in SENTINELS:
        assert text in md, (path, text)
        assert md.count(str(value)) >= 1


def test_markdown_states_definitions_from_the_data(rows):
    md = B.breakdown_markdown(fab_breakdown(rows))
    assert "1 + H0 = 18 (H0 = db(start) + 1 + ds = 4 + 1 + 12)" in md
    assert "db(pos) + 1 + ds >= 1 + H0, i.e. the button at least 5 moves" in md
    assert "neither on the goal side nor on a door cell" in md
    assert "nothing but the player in the button's entity set" in md
    assert "only the player on the button" not in md
    assert "A run *spent the budget* when it has 391 lines" in md
    assert "**Episode** (BD5): the rows' `episode` field" in md
    assert "not walked (not even its common prefix)" in md and "by size only" in md
    assert "## 4b. Size of (a) and (b)" in md
    assert "valued at exactly 1 by the cap" in md
    assert "differ in nothing but the move log" not in md


# ── Section 6: RESET classes ──────────────────────────────────────────────────


def _line(action_id, state, reasoning=None):
    ai = {"id": action_id}
    if reasoning is not None:
        ai["reasoning"] = reasoning
    return {"data": {"action_input": ai, "state": state, "levels_completed": 0}}


def test_reset_classes_from_the_recording():
    lines = [_line(0, "NOT_FINISHED"),                      # opening RESET: not counted
             _line(1, "GAME_OVER", "{}"),
             _line(0, "NOT_FINISHED"),                      # forced after GAME_OVER
             _line(2, "NOT_FINISHED", "{}"),
             _line(0, "NOT_FINISHED", '{"output": "RESET"}'),   # the model's choice
             _line(0, "NOT_FINISHED")]                      # no metadata, no GAME_OVER
    f = B.reset_lines(lines)
    assert f["n_lines"] == 6 and f["game_over_lines"] == 1
    got = [(x["line"], B.reset_class(x["metadata"], x["previous_state"]))
           for x in f["resets"]]
    assert got == [(2, B.HARNESS), (4, B.MODEL), (5, B.UNCLEAR)]
    assert B.reset_class(True, "GAME_OVER") == B.UNCLEAR


# ── Refusals ──────────────────────────────────────────────────────────────────


def test_dirty_tree_is_refused_before_anything_is_written(tmp_path):
    with pytest.raises(B.Refused, match="dirty"):
        B.run("20261130T180539Z", out_dir=tmp_path / "out",
              git={**GIT, "git_dirty": True, "git_dirty_paths": 1})
    assert not (tmp_path / "out").exists()


def test_allow_dirty_needs_an_out_dir(tmp_path, monkeypatch):
    # guarded: were the check missing, nothing real is read and nothing lands in results/
    monkeypatch.setattr(B, "OUT_ROOT", tmp_path / "default")
    with pytest.raises(B.Refused, match="--out-dir"):
        B.run("20261130T180539Z", allow_dirty=True, git=GIT,
              decisions_root=tmp_path / "none", rows_root=tmp_path / "none")
    assert not (tmp_path / "default").exists()


def test_out_dir_of_another_commit_or_code_is_refused(tmp_path):
    out = tmp_path / "out"
    code = D.code_sha256()
    B.check_out_dir(out, GIT["git_commit"], code, False)          # not there yet
    out.mkdir()
    B.check_out_dir(out, GIT["git_commit"], code, False)          # empty
    D._write_json(out / "meta.json", {"git_commit": GIT["git_commit"], "code_sha256": code})
    B.check_out_dir(out, GIT["git_commit"], code, False)          # same commit and code
    with pytest.raises(B.Refused, match="another commit"):
        B.check_out_dir(out, "1" * 40, code, False)
    with pytest.raises(B.Refused, match="another commit"):
        B.check_out_dir(out, GIT["git_commit"], {**code, "solver.py": "0"}, False)
    B.check_out_dir(out, "1" * 40, code, True)                    # --overwrite
    (out / "meta.json").unlink()
    (out / "breakdown.md").write_text("x")
    with pytest.raises(B.Refused, match="without a meta.json"):
        B.check_out_dir(out, GIT["git_commit"], code, False)
    # run() checks the folder before it reads anything
    D._write_json(out / "meta.json", {"git_commit": "1" * 40, "code_sha256": code})
    with pytest.raises(B.Refused, match="another commit"):
        B.run("t1", out_dir=out, git=GIT, decisions_root=tmp_path / "none")


def _fake_run(tmp_path, rows, run_id="t1", meta_extra=None, pairs_path=None):
    """A decisions run dir and its raw rows under tmp_path; returns run kwargs."""
    pairs_path = pairs_path or fake_pairs(rows, tmp_path / "pairs.json")
    pairs = io.load_pairs(pairs_path)["pairs"]
    sel = sorted(r["pair"] for r in rows)
    meta = {"definitions_version": D.DEFINITIONS_VERSION,
            "solver_definitions_version": S.DEFINITIONS_VERSION,
            "pairs_sha256": io.sha256_file(pairs_path),
            "pairs_selected": D._ranges(sel), "budget": D.DEFAULT_BUDGET,
            "inputs_sha256": {}, "code_sha256": D.code_sha256(), "exit_reason": "completed",
            **(meta_extra or {})}
    start = {"length": 17, "first_actions": ["ACTION4"], "cap": 18}
    summary = D.summarize(rows, D.parse_pairs(meta["pairs_selected"], pairs), start,
                          meta["budget"])
    out, raw = tmp_path / "out", tmp_path / "raw"
    (out / run_id).mkdir(parents=True)
    (raw / run_id).mkdir(parents=True)
    D._write_json(out / run_id / "meta.json", meta)
    D._write_json(out / run_id / "summary.json", summary)
    (raw / run_id / "per_pair.jsonl").write_text(
        "".join(D._json(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return {"decisions_root": out, "rows_root": raw, "pairs_path": pairs_path}


def _second(tmp_path, rows, **meta):
    second = tmp_path / "b" / "per_pair.jsonl"
    second.parent.mkdir(exist_ok=True)
    second.write_text("".join(json.dumps(b_row(r)) + "\n" for r in rows), encoding="utf-8")
    D._write_json(second.parent / "meta.json", {
        "cross": True, "exit_reason": "completed", "level_start": {"length": 17},
        "pairs_sha256": io.sha256_file(tmp_path / "pairs.json"), "definitions": "x",
        "git_commit": "2" * 40, "git_dirty": False, "time_limit_s": 300.0,
        "pairs_written": len(rows), **meta})
    return second


def _write_meta(kw, run_id="t1", **changes):
    path = kw["decisions_root"] / run_id / "meta.json"
    meta = json.loads(path.read_text(encoding="utf-8"))
    D._write_json(path, {**meta, **changes})


def test_inputs_are_checked(rows, tmp_path):
    kw = _fake_run(tmp_path, rows[:4])
    second = _second(tmp_path, rows[:4])
    got = B.load_inputs("t1", second=second, **kw)
    assert got["checks"]["summary_reproduced"] and set(got["rows_b"]) == {21, 22, 23, 24}
    assert got["checks"]["rows_match_pair_list"] == 4
    assert got["checks"]["code_differs_from_run"] == []
    assert got["second_run"] == {"git_commit": "2" * 40, "git_dirty": False,
                                 "time_limit_s": 300.0, "pairs_written": 4,
                                 "definitions": "x"}
    # one changed value in the raw rows no longer gives the committed summary
    bad = copy.deepcopy(rows[:4])
    bad[0]["moments"][0]["next_action"]["label"] = "ACTION2"
    (kw["rows_root"] / "t1" / "per_pair.jsonl").write_text(
        "".join(D._json(r) + "\n" for r in bad), encoding="utf-8", newline="\n")
    with pytest.raises(B.Refused, match="summary"):
        B.load_inputs("t1", second=second, **kw)


@pytest.mark.parametrize("change, match", [
    ({"exit_reason": "completed, network attempts blocked"}, "did not complete"),
    ({"exit_reason": "interrupted"}, "did not complete"),
    ({"pairs_sha256": "0" * 64}, "pair list changed"),
    ({"inputs_sha256": {"arc_games/g50t/5849a774/metadata.json": "0" * 64}},
     "cached inputs differ"),
    ({"code_sha256": None}, "no code_sha256"),
])
def test_a_changed_or_unfinished_run_is_refused(rows, tmp_path, change, match):
    kw = _fake_run(tmp_path, rows[:4])
    second = _second(tmp_path, rows[:4])
    _write_meta(kw, **change)
    with pytest.raises(B.Refused, match=match):
        B.load_inputs("t1", second=second, **kw)


def test_code_must_match_the_run(rows, tmp_path):
    kw = _fake_run(tmp_path, rows[:4])
    second = _second(tmp_path, rows[:4])
    code = D.code_sha256()
    _write_meta(kw, code_sha256={**code, "solver.py": "0" * 64})
    with pytest.raises(B.Refused, match="code changed since the decisions run: solver.py"):
        B.load_inputs("t1", second=second, **kw)
    # another file is listed, not refused; solver_check.py is not compared
    _write_meta(kw, code_sha256={**code, "verify.py": "0" * 64, "solver_check.py": "0" * 64})
    got = B.load_inputs("t1", second=second, **kw)
    assert got["checks"]["code_differs_from_run"] == ["verify.py"]
    assert B.code_against_run({"gone.py": "0"}, {}) == ["gone.py"]


def test_rows_must_match_the_pair_list(rows, tmp_path):
    kw = _fake_run(tmp_path, rows[:4])
    second = _second(tmp_path, rows[:4])
    for what, change in (("moment 1 config", ("moments", 1, "config", "cfg-other")),
                         ("moment 0 guid", ("moments", 0, "guid", "g9")),
                         ("episode", ("episode", 2, 7))):
        bad = copy.deepcopy(rows[:4])
        target = bad[2]
        for k in change[:-2]:
            target = target[k]
        target[change[-2]] = change[-1]
        assert B.rows_against_pairs(bad, io.load_pairs(kw["pairs_path"])["pairs"]) == [
            {"pair": 23, "what": what}]
    # in a run: a row whose config differs is refused (summary.json does not show it)
    bad = copy.deepcopy(rows[:4])
    bad[2]["moments"][1]["config"] = "cfg-other"
    (kw["rows_root"] / "t1" / "per_pair.jsonl").write_text(
        "".join(D._json(r) + "\n" for r in bad), encoding="utf-8", newline="\n")
    with pytest.raises(B.Refused, match="do not match the pair list"):
        B.load_inputs("t1", second=second, **kw)


def test_the_second_run_is_checked(rows, tmp_path):
    kw = _fake_run(tmp_path, rows[:4])
    second = _second(tmp_path, rows[:4], cross=False)
    with pytest.raises(B.Refused, match="cross"):
        B.load_inputs("t1", second=second, **kw)
    second = _second(tmp_path, rows[:4], pairs_sha256="0" * 64)
    with pytest.raises(B.Refused, match="another pair list"):
        B.load_inputs("t1", second=second, **kw)
    second = _second(tmp_path, rows[:4], git_dirty=True)
    with pytest.raises(B.Refused, match="dirty tree"):
        B.load_inputs("t1", second=second, **kw)
    assert B.load_inputs("t1", second=second, allow_dirty=True, **kw)["second_run"][
        "git_dirty"] is True


def test_latest_run_id(tmp_path):
    for name in ("20261130T180539Z", "20261201T000000Z", "breakdown"):
        (tmp_path / name).mkdir()
    for name in ("20261130T180539Z",):
        (tmp_path / name / "summary.json").write_text("{}")
        (tmp_path / name / "meta.json").write_text("{}")
    assert B.latest_run_id(tmp_path) == "20261130T180539Z"
    with pytest.raises(B.Refused):
        B.latest_run_id(tmp_path / "none")


# ── The G50T game files: the field walk, BD12 and BD13 ──────────────────────────

RUN_ID = "20261130T180539Z"
REAL_ROWS = D.RAW_OUT_ROOT / RUN_ID / "per_pair.jsonl"
REAL_B = D.RAW_OUT_ROOT / B.SECOND_DIR / RUN_ID / "per_pair.jsonl"
REAL_PAIRS = [21, 22, 102, 108]
B47 = "b47b66b2-7c25-463d-a94e-60847dc4cf65"
B1B = "1b59e915-a110-4f4d-8837-fd012cb2ce9e"
E9E = "9ec9ae2e-9625-40ce-bfa1-89ac0756c683"


def _have_real() -> bool:
    if not (REAL_ROWS.exists() and REAL_B.exists()
            and (D.OUT_ROOT / RUN_ID / "meta.json").exists()):
        return False
    if not (io.games_dir() / "g50t" / "5849a774").is_dir():
        return False
    return all(io.recording_path(D.G50T, g).exists() for g in (B47, B1B, E9E))


real = pytest.mark.skipif(not _have_real(), reason="G50T cache or decisions run not available")
game_files = pytest.mark.skipif(not (io.games_dir() / "g50t" / "5849a774").is_dir(),
                                reason="G50T game files not available")


class _Slotted:
    __slots__ = ("v",)

    def __init__(self) -> None:
        self.v = 1


@game_files
def test_field_diff_skips_the_log_and_the_timer_and_finds_the_rest():
    start = S.start_state()
    other = S.copy_game(start)
    assert B.field_diff(start, other) == []
    other.vgwycxsxjz.areahjypvy.append((1, 0))
    other.ucorwtereb = 7                               # the timer is left out (S3) ...
    bar = other.twyixucrqi
    bar.set_position(bar.x - 3, bar.y)                 # ... the bar's x too
    assert B.field_diff(start, other) == []
    assert B.field_diff(start, other, skip_log=False) == ["vgwycxsxjz.areahjypvy"]
    other.vgwycxsxjz.rlazdofsxb = 1
    assert B.field_diff(start, other) == ["vgwycxsxjz.rlazdofsxb"]


@game_files
def test_field_diff_reports_a_reordered_sprite_list_as_one_item():
    start = S.start_state()
    other = S.copy_game(start)
    level = other._levels[other._current_level_index]
    level._sprites.reverse()
    assert B.field_diff(start, other) == [f"level._sprites {B.DRAWING_ORDER}"]
    # a sprite that also differs is listed besides the order (matched by key)
    moved = next(sp for sp in level._sprites if sp is not other.twyixucrqi
                 and sp is not other.vgwycxsxjz.dzxunlkwxt and sp.pixels.size)
    moved.pixels = moved.pixels.copy()
    moved.pixels.flat[0] = moved.pixels.flat[0] + 1
    got = B.field_diff(start, other)
    assert got[0] == f"level._sprites {B.DRAWING_ORDER}"
    assert any(p.endswith(".pixels") for p in got[1:])


@game_files
def test_field_diff_stops_at_an_object_it_cannot_walk():
    a, b = S.start_state(), S.start_state()
    a.vgwycxsxjz.extra_slot = _Slotted()
    b.vgwycxsxjz.extra_slot = _Slotted()
    with pytest.raises(TypeError, match="_Slotted at vgwycxsxjz.extra_slot"):
        B.field_diff(a, b)


@game_files
def test_k12_history_proof_holds_for_other_logs_at_the_same_cell():
    start = S.start_state()
    lay = S.layout_for(start)
    bd12 = B.k12_numbers(lay)
    assert bd12 == {"h0": 17, "ds": 12, "db_start": 4, "bound_cap": 18, "db_threshold": 5,
                   "layout_strong": True}
    # at the start: no ghost, the button 4 moves away, so the bound is 17: not proof
    assert B.history_proof(lay, start) is None and S.bound_value(lay, start) == 17
    right, _ = S.after(start, "ACTION4")           # 3 moves from the button: not proof
    assert B.history_proof(lay, right) is None
    # one move down: 5 moves from the button, no ghost: 18 whatever the log (BD12)
    down, _ = S.after(start, "ACTION2")
    assert B.history_proof(lay, down) == B.HP_FAR and S.bound_value(lay, down) == 18
    assert S.solve(down, max_seconds=None, max_nodes=200_000).length == 18
    cell = (down.vgwycxsxjz.dzxunlkwxt.x, down.vgwycxsxjz.dzxunlkwxt.y)
    log0 = list(down.vgwycxsxjz.areahjypvy)
    step = lay.step
    side = next((dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1))
                if (cell[0] + dx * step, cell[1] + dy * step) in lay.cells)
    for walk in (log0 + [(0, -1), (0, 1)], log0 + [side, (-side[0], -side[1])]):
        g = S.copy_game(down)
        g.vgwycxsxjz.areahjypvy = [tuple(x) for x in walk]
        assert S._cells_of(lay, g.vgwycxsxjz.areahjypvy)[-1] == cell
        assert B.history_proof(lay, g) == B.HP_FAR
        assert S.bound_value(lay, g) == 18
        res = S.solve(g, max_seconds=None, max_nodes=200_000)
        assert (res.status, res.length) == (S.SOLVED, 18)


@game_files
def test_k12_a_ghost_state_with_bound_18_is_not_history_proof_and_game_over_is():
    start = S.start_state()
    lay = S.layout_for(start)
    # down, then rewind: a ghost whose path does not end on the button, so the bound is
    # 1 + H0 = 18, but its value rests on the ghost's script: not history-proof
    g, _ = S.after(start, "ACTION2")
    g, _ = S.after(g, "ACTION5")
    assert len(g.vgwycxsxjz.rloltuowth) == 1 and S.bound_value(lay, g) == 18
    assert B.history_proof(lay, g) is None
    # the timer runs out after 130 non-RESET actions: GAME_OVER, bound 18, history-proof
    dead = start
    for _ in range(130):
        dead, _ = S.after(dead, "ACTION1")
    assert S.kind_of(dead) == S.DEAD and S.bound_value(lay, dead) == 18
    assert B.history_proof(lay, dead) == B.HP_GAME_OVER


@game_files
def test_k11_k13_numbers():
    start = S.start_state()
    assert B.lose_count(start) == 130
    assert B.level1_budget() == sessions.level_budget(78) == 390
    assert B.BUDGET_MULTIPLIER is sessions.BUDGET_MULTIPLIER
    other = S.copy_game(start)
    other.ucorwtereb = 7
    z = B.zeroed_copy(other, start)
    assert z.ucorwtereb == 0 and S.timer_residual(z) == 0


# ── The real cache: the whole run on four known pairs ─────────────────────────


def _real_fake_run(tmp_path: Path) -> dict:
    rows = [json.loads(x) for x in REAL_ROWS.read_text(encoding="utf-8").splitlines()
            if x.strip()]
    rows = [r for r in rows if r["pair"] in REAL_PAIRS]
    meta = json.loads((D.OUT_ROOT / RUN_ID / "meta.json").read_text(encoding="utf-8"))
    kw = _fake_run(tmp_path, rows, pairs_path=io.PAIRS_PATH, meta_extra={
        "inputs_sha256": meta["inputs_sha256"], "budget": meta["budget"],
        "definitions_version": meta["definitions_version"],
        "code_sha256": meta["code_sha256"]})
    second = tmp_path / "raw" / "indep_b" / "t1" / "per_pair.jsonl"
    second.parent.mkdir(parents=True)
    keep = [x for x in REAL_B.read_text(encoding="utf-8").splitlines()
            if x.strip() and json.loads(x)["pair"] in REAL_PAIRS]
    second.write_text("".join(x + "\n" for x in keep), encoding="utf-8", newline="\n")
    (second.parent / "meta.json").write_bytes((REAL_B.parent / "meta.json").read_bytes())
    return {**kw, "second": second}


_SUBPROCESS = """
import json, sys
from pathlib import Path
sys.path.insert(0, {repo!r})
from arc.realplay import decisions_breakdown as B
kw = json.loads({kw!r})
kw = {{k: Path(v) for k, v in kw.items()}}
B.run("t1", out_dir=Path({out!r}), git={git!r}, log=lambda *_: None, **kw)
"""


@real
def test_real_pairs_whole_run_and_identical_bytes_under_another_hash_seed(tmp_path):
    kw = _real_fake_run(tmp_path)
    m1 = B.run("t1", out_dir=tmp_path / "bd1", git=GIT, log=lambda *_: None, **kw)
    # the same run in another process with another hash seed (-I would ignore the seed)
    seed = "1" if os.environ.get("PYTHONHASHSEED") == "0" else "0"
    code = _SUBPROCESS.format(repo=str(io.REPO), out=str(tmp_path / "bd2"), git=GIT,
                              kw=json.dumps({k: str(v) for k, v in kw.items()}))
    proc = subprocess.run([sys.executable, "-s", "-P", "-c", code], cwd=tmp_path,
                          env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True,
                          text=True, timeout=600, check=False)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert m1["exit_reason"] == "completed"
    for name in ("breakdown.json", "breakdown.md"):
        assert (tmp_path / "bd1" / name).read_bytes() == (tmp_path / "bd2" / name).read_bytes()
    for key in ("git_commit", "git_dirty", "allow_dirty", "prereg_version", "versions",
                "code_sha256", "code_differs_from_run", "config", "config_sha256",
                "invocation", "second_run", "files_sha256", "inputs_sha256",
                "network_guard", "started_utc", "finished_utc", "exit_reason"):
        assert key in m1
    assert m1["second_run"]["git_commit"] and m1["second_run"]["pairs_written"] == 229
    assert m1["code_differs_from_run"] == [] and m1["network_guard"]["blocked"] == 0
    b = json.loads((tmp_path / "bd1" / "breakdown.json").read_text(encoding="utf-8"))
    md = (tmp_path / "bd1" / "breakdown.md").read_text(encoding="utf-8")
    assert "exploratory" in md and "## 0. Agreement" in md and "## 9." in md
    assert b["replay"]["mismatches"] == [] and b["replay"]["bound_differs_from_h_root"] == []
    assert b["replay"]["counter_vs_second"]["pair_moments"]["disagree"] == 0
    assert (b["lose_count"], b["level1_budget"], b["cap"]) == (130, 390, 18)
    assert b["bd12"]["db_threshold"] == 5

    c0 = b["s0_agreement"]["counts"]
    assert c0["moment_length"]["agree"] == 8 and c0["pair_relation"]["agree"] == 4
    assert c0["moment_a"]["agree"] == 8 and b["s0_agreement"]["disagreements"] == []

    # BD1: pairs 21 and 22 hold an Adapter moment (1b59e915)
    sc = b["scope"]
    assert (sc["pairs"], sc["pairs_with_other_harness"],
            sc["pairs_with_other_harness_disjoint"]) == (4, 2, 1)

    # 3: pair 22, an Adapter moment with a short move log against a long one
    s3 = b["s3_hidden_difference"]
    assert s3["pairs"] == 1
    item = s3["items"][0]
    assert item["pair"] == 22
    assert (item[B.PROGRESS]["guid"], item[B.PROGRESS]["s"]) == (B1B, 14)
    assert (item[B.NO_PROGRESS]["guid"], item[B.NO_PROGRESS]["s"]) == (B47, 277)
    assert item["pos_equal"] and item["slots_equal"]
    assert (item[B.PROGRESS]["log"], item[B.NO_PROGRESS]["log"]) == (3, 15)
    assert (item[B.PROGRESS]["counter"], item[B.NO_PROGRESS]["counter"]) == (14, 15)
    assert item[B.PROGRESS]["ghosts"] == item[B.NO_PROGRESS]["ghosts"] == 0
    # the sprite lists hold the same sprites in another order (equal as multisets): one
    # item, and no sprite field differs
    assert item["other_fields"] == [f"level._sprites {B.DRAWING_ORDER}",
                                    "vgwycxsxjz.uocsatwnyt"]
    # the log swap gives each side the other side's L and F
    assert s3["log_swap"] == {"no_progress_with_progress_log": 1,
                              "progress_with_no_progress_log": 1, "both": 1}

    # 4b: the no-progress side's (a) is the cap's 1; the progress side's is 18 - 14
    s4b = b["s4b_regret_sizes"]
    assert s4b["disjoint_no_progress_a"] == {"1 (cap)": 1}
    assert s4b["disjoint_progress_a_is_cap_minus_length"] == 1
    assert set(s4b["cap_non_optimal_by_how_extra"]["pair_moments"]) == {"cap, extra 1"}

    # 6: the two Standard runs here spent their 390 actions on level 1
    s6 = b["s6_resets"]
    assert s6["runs"] == 2 and s6["all_standard"]
    for run in s6["per_run"]:
        assert run["lines"] == 391 and run["spent_budget"]
        assert run["max_levels_completed"] == 0
        assert run[B.UNCLEAR] == 0 and run[B.MODEL] + run[B.HARNESS] == run["resets"]
    assert {r["guid"] for r in s6["per_run"]} == {B47, E9E}

    # 7: the timer can bind at b47b66b2 s=123, 253 and 384; zeroing it makes 102 and 108
    # disjoint; pair 21 differs only in the counter (2 and 3)
    s7 = b["s7_timer"]
    assert {(x["guid"], x["s"]) for x in s7["a_items"]} == {(B47, 123), (B47, 253),
                                                           (B47, 384)}
    assert s7["b_control_reproduces_row"] == s7["b_moments_resolved"] == 3
    assert [(x["guid"], x["s"]) for x in s7["b_matched_steps_changed"]] == [(B47, 123)]
    assert s7["b_matched_steps_changed"][0]["zeroed_first_actions"] == ["ACTION5"]
    assert {(p["pair"], p["zeroed_relation"]) for p in s7["b_pairs_changed"]} == {
        (102, D.DISJOINT), (108, D.DISJOINT)}
    assert s7["c_timer_only_pairs"] == [{"pair": 21, "relation": D.EQUAL,
                                         "counters": [2, 3]}]

    # 8: the exact classes of the five no-progress steps here
    s8 = b["s8_history_proof"]
    assert s8["violations"] == []
    assert s8["no_progress_steps"] == 5
    assert s8["no_progress_history_proof"] == {B.HP_GAME_OVER: 0, B.HP_FAR: 1, "rest": 4}
    assert (s8["non_disjoint_steps"], s8["non_disjoint_history_proof"]) == (4, 1)

    # 9: s=384 has 6 actions left of 390, fewer than its L = 18
    s9 = b["s9_budget"]
    assert [(x["guid"], x["s"]) for x in s9["items"]] == [(B47, 384)]
    assert s9["runs_not_spending_exactly_the_budget"] == []

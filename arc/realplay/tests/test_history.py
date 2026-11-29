"""Tests for arc/realplay/history.py (D3 indices, D4 items and depth, D5 window, status)."""

from __future__ import annotations

import json

import pytest

from arc.realplay import history, io


def grid(v: int, n: int = 3) -> list[list[int]]:
    return [[v] * n for _ in range(n)]


def line(action: str, frames: list, state: str = "NOT_FINISHED", levels: int = 0,
         avail=(1, 2, 3, 4), meta: dict | None = None, xy: tuple | None = None) -> dict:
    data = {"x": xy[0], "y": xy[1]} if xy else {}
    return {"data": {"state": state, "levels_completed": levels,
                     "available_actions": list(avail), "frame": frames,
                     "action_input": {"id": action, "data": data,
                                      "reasoning": json.dumps(meta) if meta else None}}}


def run(steps) -> list[dict]:
    """``steps``: (label, [frame values]) per line; line 0 should be RESET."""
    return [line(lab, [grid(v) for v in vals]) for lab, vals in steps]


def single(n_steps: int, label: str = "ACTION1") -> list[tuple[str, list[int]]]:
    return [("RESET", [0])] + [(label, [t]) for t in range(1, n_steps)]


# ── D3 ─────────────────────────────────────────────────────────────────────────


def test_shown_indices_follow_interpolate_frames():
    for n in range(8):
        assert history.shown_indices(n) == list(range(n))
    # round(i * 7 / 6): 3.5 rounds to 4 (Python's round)
    assert history.shown_indices(8) == [0, 1, 2, 4, 5, 6, 7]
    # round(1.5 * i): 1.5 -> 2, 4.5 -> 4, 7.5 -> 8 (banker's rounding)
    assert history.shown_indices(10) == [0, 2, 3, 4, 6, 8, 9]
    assert history.shown_indices(13) == [0, 2, 4, 6, 8, 10, 12]
    assert history.shown_indices(1, target=1) == [0]
    assert history.shown_indices(9, target=1) == [8]


def test_action_ids_match_the_engine():
    arcengine = pytest.importorskip("arcengine")
    for a in arcengine.GameAction:
        assert history.ACTION_NAMES[a.value] == a.name
        assert a.is_complex() == (a.name in history.COMPLEX_ACTIONS)


# ── D4 ─────────────────────────────────────────────────────────────────────────


def test_items_are_oldest_first_with_labels():
    lines = [line("RESET", [grid(0)]), line("ACTION1", [grid(1), grid(2)]),
             line("ACTION6", [grid(3)], xy=(3, 4))]
    got = history.items(lines, 2)
    assert [lab for lab, _ in got] == ["RESET", "ACTION1", "ACTION1", "ACTION6(3,4)"]
    assert [f[0][0] for _, f in got] == [0, 1, 2, 3]
    assert len(history.items(lines, 1)) == 3


def test_items_thin_long_animations():
    lines = [line("RESET", [grid(v) for v in range(10)])]
    assert [f[0][0] for _, f in history.items(lines, 0)] == [0, 2, 3, 4, 6, 8, 9]
    assert history.step_sizes(lines, 0) == [7]


def test_equal_histories_have_full_depth():
    a, b = run(single(5)), run(single(5))
    assert history.depth(a, 4, b, 4) == (5, 5)
    r = history.matched_and_lost(a, 4, b, 4, ("standard", "standard"))
    m = r["moments"][0]
    assert m["matched"] and not m["lost"] and m["window_items"] == 5
    assert r["counts"] is False            # matched but nothing was dropped


def test_shorter_history_depth_is_bounded_by_it():
    a, b = run(single(5)), run(single(8))
    # A's frames 0..4 vs B's newest 5..7: differ at once
    assert history.depth(a, 4, b, 7) == (0, 0)
    assert history.depth(a, 4, b, 4) == (5, 5)


def test_long_equal_history_counts_only_with_a_standard_moment():
    a, b = run(single(20)), run(single(20))
    r = history.matched_and_lost(a, 19, b, 19, ("standard", "provider adapter"))
    ma, mb = r["moments"]
    assert ma["window_items"] == 13 and ma["history_items"] == 20
    assert ma["matched"] and ma["lost"] and ma["matched_moment"]
    assert mb["matched"] and mb["lost"] and not mb["matched_moment"]
    assert r["counts"] and r["counts_faithful"]
    r2 = history.matched_and_lost(a, 19, b, 19, ("provider adapter", "provider adapter"))
    assert r2["counts"] is False
    assert history.matched_and_lost(a, 19, b, 19)["counts"] is None


def test_difference_in_the_oldest_window_item():
    s = 19
    a = run(single(20))
    b_steps = single(20)
    b_steps[s - 12] = ("ACTION1", [99])       # the oldest step of a 13-step window
    b = run(b_steps)
    assert history.window_steps(a, s) == list(range(s - 12, s + 1))
    d, df = history.depth(a, s, b, s)
    assert (d, df) == (12, 12)
    r = history.matched_and_lost(a, s, b, s, ("standard", "standard"))
    assert not r["moments"][0]["matched"] and not r["moments"][0]["matched_faithful"]
    assert r["counts"] is False

    c_steps = single(20)
    c_steps[s - 13] = ("ACTION1", [99])       # just outside the window
    c = run(c_steps)
    assert history.depth(a, s, c, s) == (13, 13)
    r = history.matched_and_lost(a, s, c, s, ("standard", "standard"))
    assert r["moments"][0]["matched"] and r["moments"][0]["lost"] and r["counts"]


def test_label_only_difference():
    s = 19
    a = run(single(20))
    b_steps = single(20)
    b_steps[s - 5] = ("ACTION2", [s - 5])     # same frame, another label, inside the window
    b = run(b_steps)
    assert history.depth(a, s, b, s) == (5, 20)
    r = history.matched_and_lost(a, s, b, s, ("standard", "standard"))
    assert not r["moments"][0]["matched"] and not r["moments"][0]["matched_faithful"]

    c_steps = single(20)
    c_steps[s - 12] = ("ACTION2", [s - 12])   # the oldest window step's label only
    c = run(c_steps)
    assert history.depth(a, s, c, s) == (12, 20)
    r = history.matched_and_lost(a, s, c, s, ("standard", "standard"))
    m = r["moments"][0]
    assert m["window_items"] == 13 and m["window_label_items"] == 12
    assert history.window_items(a, s, faithful=True) == 12
    assert not m["matched"] and m["matched_faithful"]
    assert r["counts"] is False and r["counts_faithful"] is True


def test_multi_frame_steps_at_the_13_frame_boundary():
    base = [("RESET", [0]), ("ACTION1", [1]), ("ACTION1", [2])]
    # 6 + 7 = 13 fits: both steps
    a = run(base + [("ACTION1", list(range(10, 16))), ("ACTION2", list(range(20, 27)))])
    assert history.step_sizes(a, 4) == [1, 1, 1, 6, 7]
    assert history.window_steps(a, 4) == [3, 4]
    assert history.window_items(a, 4) == 13
    assert history.window_items(a, 4, faithful=True) == 7
    # 7 + 7 = 14 does not: the newest step only
    b = run(base + [("ACTION1", list(range(10, 17))), ("ACTION2", list(range(20, 27)))])
    assert history.window_steps(b, 4) == [4]
    assert history.window_items(b, 4) == 7
    assert history.window_items(b, 4, faithful=True) == 0
    # 1 + 5 + 7 = 13: three steps; 2 + 5 + 7 = 14: two steps (12 items)
    c = run([("RESET", [0]), ("ACTION1", [1]), ("ACTION1", list(range(10, 15))),
             ("ACTION2", list(range(20, 27)))])
    assert history.window_steps(c, 3) == [1, 2, 3] and history.window_items(c, 3) == 13
    d = run([("RESET", [0]), ("ACTION1", [1, 2]), ("ACTION1", list(range(10, 15))),
             ("ACTION2", list(range(20, 27)))])
    assert history.window_steps(d, 3) == [2, 3] and history.window_items(d, 3) == 12
    # an animation of 12 frames shows 7, so it alone is the window
    e = run(base + [("ACTION1", list(range(30, 42)))])
    assert history.step_sizes(e, 3)[-1] == 7 and history.window_items(e, 3) == 7 + 1 + 1 + 1


def test_difference_in_the_oldest_frame_of_a_multi_frame_window_step():
    a_steps = [("RESET", [0]), ("ACTION1", [1]), ("ACTION1", list(range(10, 16))),
               ("ACTION2", list(range(20, 27)))]
    b_steps = list(a_steps)
    b_steps[2] = ("ACTION1", [99] + list(range(11, 16)))
    a, b = run(a_steps), run(b_steps)
    assert history.depth(a, 3, b, 3) == (12, 12)
    r = history.matched_and_lost(a, 3, b, 3, ("standard", "standard"))
    assert r["moments"][0]["window_items"] == 13 and not r["moments"][0]["matched"]


def test_same_items_on_different_step_boundaries():
    # A: newest step shows frames (5, 6); B: two one-frame steps 5 then 6, same label
    a = run([("RESET", [0]), ("ACTION1", [1]), ("ACTION1", [5, 6])])
    b = run([("RESET", [0]), ("ACTION1", [1]), ("ACTION1", [5]), ("ACTION1", [6])])
    assert history.depth(a, 2, b, 3) == (4, 4)
    r = history.matched_and_lost(a, 2, b, 3)
    assert [m["window_items"] for m in r["moments"]] == [4, 4]


def test_moment_outside_the_recording_raises():
    with pytest.raises(IndexError):
        history.items(run(single(3)), 3)


# ── D5 status line ─────────────────────────────────────────────────────────────


def test_reset_insertion_rules():
    lines = [line("RESET", [grid(0)], avail=(1, 2)), line("ACTION1", [grid(1)], avail=(1, 2)),
             line("RESET", [grid(0)], avail=(1, 2)), line("ACTION6", [grid(1)], avail=(0, 6),
                                                          xy=(1, 2))]
    assert history.available_actions(lines, 0) == ["ACTION1", "ACTION2"]           # first call
    assert history.available_actions(lines, 1) == ["RESET", "ACTION1", "ACTION2"]  # inserted
    assert history.available_actions(lines, 2) == ["ACTION1", "ACTION2"]           # after RESET
    assert history.available_actions(lines, 3) == ["RESET", "ACTION6"]             # listed once
    lines0 = [line("RESET", [grid(0)], avail=(0, 1))]
    assert history.available_actions(lines0, 0) == ["ACTION1"]                     # removed
    assert history.reset_valid(lines, 3) and not history.reset_valid(lines, 2)
    assert history.available_actions_text(["RESET", "ACTION6"]) == (
        "- RESET\n- ACTION6 x y  (where x and y are integers 0-63)")


def test_status_line_check():
    a = [line("RESET", [grid(0)]), line("ACTION1", [grid(1)], levels=1)]
    b = [line("RESET", [grid(0)]), line("ACTION1", [grid(1)], levels=0)]
    r = history.matched_and_lost(a, 1, b, 1)
    assert r["depth"] == 2 and not r["status_equal"]
    assert r["status"][0] == {"state": "NOT_FINISHED", "levels_completed": 1,
                              "actions": ["RESET", "ACTION1", "ACTION2", "ACTION3", "ACTION4"]}
    c = [line("RESET", [grid(0)]), line("RESET", [grid(1)])]
    r2 = history.matched_and_lost(b, 1, c, 1)
    assert r2["depth"] == 0 and r2["depth_frames"] == 2 and not r2["status_equal"]
    assert history.matched_and_lost(a, 1, a, 1)["status_equal"]


# ── cached recordings (skip without the cache) ─────────────────────────────────


def _first_cached_pair():
    try:
        pairs = io.load_pairs()["pairs"]
    except FileNotFoundError:
        return None
    for p in pairs:
        ms = p["moments"]
        if all(m["in_public_cache"] for m in ms) and all(
                io.recording_path(p["game_id"], m["guid"]).exists() for m in ms):
            return p
    return None


def test_cached_pair_runs():
    p = _first_cached_pair()
    if p is None:
        pytest.skip("no cached recordings (set PERSISTGYM_RAW_DIR)")
    (ma, mb) = p["moments"]
    la, lb = io.load_lines(p["game_id"], ma["guid"]), io.load_lines(p["game_id"], mb["guid"])
    r = history.matched_and_lost(la, ma["s"], lb, mb["s"], (ma["harness"], mb["harness"]))
    assert r["depth"] <= r["depth_frames"]
    assert r["depth"] == history.depth(lb, mb["s"], la, ma["s"])[0]
    n = len(history.items(la, ma["s"]))
    assert history.depth(la, ma["s"], la, ma["s"]) == (n, n)
    for m in r["moments"]:
        assert 1 <= m["window_items"] <= max(13, 7) and m["window_items"] <= m["history_items"]
        assert isinstance(m["matched"], bool) and isinstance(m["lost"], bool)
    assert isinstance(r["counts"], bool) and isinstance(r["status_equal"], bool)

"""Tests of arc/realplay/observe.py (SPEC D3 shown frames, D7 status and outcome classes)."""

from __future__ import annotations

import ast
import os
from pathlib import Path

import numpy as np
import pytest
from arcengine import FrameDataRaw, GameState

from arc.realplay import io
from arc.realplay import observe as O

REAL_RAW = os.environ.get("PERSISTGYM_RAW_DIR")


# ── D3 ─────────────────────────────────────────────────────────────────


def _formula(n: int) -> list[int]:
    """SPEC D3 written out: all of n <= 7, else round(i * (n - 1) / 6) for i = 0..6."""
    return list(range(n)) if n <= 7 else [round(i * (n - 1) / 6) for i in range(7)]


@pytest.mark.parametrize("n", range(1, 31))
def test_shown_frames_matches_the_formula(n):
    frames = [f"frame{i}" for i in range(n)]
    shown = O.shown_frames(frames)
    assert shown == [frames[i] for i in _formula(n)]
    assert len(shown) == min(n, 7)
    assert shown[0] == frames[0] and shown[-1] == frames[-1]


def test_shown_frames_known_values_and_empty():
    assert O.shown_indices(8) == [0, 1, 2, 4, 5, 6, 7]   # round(3.5) == 4, round(2.33) == 2
    assert O.shown_indices(13) == [0, 2, 4, 6, 8, 10, 12]
    assert O.shown_indices(10) == [0, 2, 3, 4, 6, 8, 9]  # round(1.5) == 2, round(4.5) == 4
    assert O.shown_frames([]) == []


def test_shown_frames_keeps_the_frame_objects():
    frames = [np.full((2, 2), i) for i in range(9)]
    assert all(any(s is f for f in frames) for s in O.shown_frames(frames))


def _agent_py() -> Path | None:
    """The pinned harness's agent.py: this checkout's submodule, else the main checkout's.

    A worktree's submodule is empty; ``PERSISTGYM_RAW_DIR`` is then the main checkout's
    ``results/raw``, two levels below the checkout.
    """
    rel = Path("arc") / "upstream" / "benchmarking" / "agent.py"
    roots = [io.REPO] + ([Path(REAL_RAW).parents[1]] if REAL_RAW else [])
    return next((r / rel for r in roots if (r / rel).exists()), None)


AGENT_PY = _agent_py()
needs_agent = pytest.mark.skipif(AGENT_PY is None, reason="pinned harness not checked out")


def _harness_interpolate():
    """``interpolate_frames`` compiled from the pinned harness's own source text."""
    tree = ast.parse(AGENT_PY.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef)
               and n.name == "BenchmarkingAgent")
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
              and n.name == "interpolate_frames")
    default = next(n for n in cls.body if isinstance(n, ast.AnnAssign)
                   and getattr(n.target, "id", "") == "MAX_ANIMATION_FRAMES")
    namespace: dict = {}
    code = compile(ast.Module(body=[fn], type_ignores=[]), str(AGENT_PY), "exec")
    exec(code, namespace)  # noqa: S102  (one method of the pinned, read-only harness)
    return namespace["interpolate_frames"], ast.literal_eval(default.value), fn.lineno


@needs_agent
def test_shown_frames_matches_the_harness_source():
    interpolate, default, lineno = _harness_interpolate()
    assert default == O.MAX_ANIMATION_FRAMES == 7
    assert lineno == 344   # the line the module docstring cites

    class Agent:
        MAX_ANIMATION_FRAMES = default

    for n in range(31):
        frames = [[[i]] for i in range(n)]
        assert O.shown_frames(frames) == interpolate(Agent(), frames), n


@needs_agent
def test_harness_status_lines_are_state_name_and_levels():
    text = AGENT_PY.read_text(encoding="utf-8")
    assert 'f"State: {latest_frame.state.name}\\n"' in text
    assert 'f"Levels completed: {latest_frame.levels_completed}"' in text


# ── D7 status ──────────────────────────────────────────────────────────


def test_status_from_a_recording_dict_and_an_engine_frame():
    assert O.status({"state": "GAME_OVER", "levels_completed": 2, "frame": []}) == (
        "GAME_OVER", 2)
    raw = FrameDataRaw(state=GameState.NOT_FINISHED, levels_completed=3)
    assert O.status(raw) == ("NOT_FINISHED", 3)


def test_outcome_thins_frames():
    raw = FrameDataRaw(state=GameState.NOT_FINISHED, levels_completed=0)
    raw.frame = [np.full((64, 64), i % 16, dtype=np.int8) for i in range(9)]
    out = O.outcome("ACTION1", raw)
    assert (out.n_frames, out.n_shown, out.status) == (9, 7, ("NOT_FINISHED", 0))
    assert [int(f[0, 0]) for f in out.shown] == O.shown_indices(9)


# ── D7 classes ─────────────────────────────────────────────────────────


def _grid(fill: int = 0) -> np.ndarray:
    return np.full((64, 64), fill, dtype=np.int8)


def _out(frames, state="NOT_FINISHED", levels=0, label="ACTION1") -> O.Outcome:
    return O.outcome(label, {"state": state, "levels_completed": levels, "frame": frames})


def _with(cells, fill=0):
    g = _grid(fill)
    for r, c in cells:
        g[r, c] = 5
    return g


def test_identical_outcomes_are_none():
    a = [_out([_grid(), _grid(1)]), _out([_grid(2)])]
    b = [_out([_grid(), _grid(1)]), _out([_grid(2)])]
    cmp = O.compare_outcomes(a, b)
    assert cmp["first_step"] is None
    assert (cmp["first_class"], cmp["last_class"], cmp["classes"]) == (
        "none", "none", ["none", "none"])
    assert cmp["first_n_positions"] == 0 and cmp["last_n_shown"] == [1, 1]


def test_status_differs_wins_over_frames():
    a = [_out([_grid()]), _out([_with([(10, 10)])], state="GAME_OVER")]
    b = [_out([_grid()]), _out([_grid(), _grid()])]
    cmp = O.compare_outcomes(a, b)
    assert (cmp["first_step"], cmp["first_class"]) == (1, "game status differs")
    assert cmp["first_n_shown"] == [1, 2] and cmp["first_n_positions"] == 1
    levels = O.compare_outcomes([_out([_grid()], levels=1)], [_out([_grid()], levels=2)])
    assert levels["first_class"] == "game status differs"


def test_frame_count_only():
    a = [_out([_grid(), _grid(1)])]
    b = [_out([_grid(), _grid(1), _grid(2)])]
    cmp = O.compare_outcomes(a, b)
    assert (cmp["first_class"], cmp["first_n_shown"], cmp["first_n_positions"]) == (
        "frame count only", [2, 3], 0)
    empty = O.compare_outcomes([_out([])], [_out([_grid()])])
    assert empty["first_class"] == "frame count only"


def test_frame_count_with_a_differing_common_frame_is_classed_by_the_cells():
    a = [_out([_with([(30, 30)]), _grid(1)])]
    b = [_out([_grid(), _grid(1), _grid(2)])]
    assert O.compare_outcomes(a, b)["first_class"] == "elsewhere"
    a = [_out([_with([(63, 3)]), _grid(1)])]
    assert O.compare_outcomes(a, b)["first_class"] == "edge rows only, one cell"


@pytest.mark.parametrize("row", [0, 1, 62, 63])
def test_edge_rows_one_cell(row):
    cmp = O.compare_outcomes([_out([_with([(row, 17)])])], [_out([_grid()])])
    assert (cmp["first_class"], cmp["first_n_positions"]) == ("edge rows only, one cell", 1)


@pytest.mark.parametrize("row", [2, 31, 61])
def test_one_cell_off_the_edge_rows_is_elsewhere(row):
    assert O.compare_outcomes([_out([_with([(row, 17)])])], [_out([_grid()])])[
        "first_class"] == "elsewhere"


def test_one_position_across_several_frames_counts_once():
    a = [_out([_with([(0, 5)]), _with([(0, 5)])])]
    b = [_out([_grid(), _grid()])]
    cmp = O.compare_outcomes(a, b)
    assert (cmp["first_class"], cmp["first_n_positions"]) == ("edge rows only, one cell", 1)


def test_two_edge_cells_are_elsewhere():
    a = [_out([_with([(0, 5)]), _with([(63, 5)])])]
    cmp = O.compare_outcomes(a, [_out([_grid(), _grid()])])
    assert (cmp["first_class"], cmp["first_n_positions"]) == ("elsewhere", 2)


def test_first_and_last_step_are_recorded_separately():
    a = [_out([_grid()]), _out([_with([(0, 0)])]), _out([_with([(20, 20), (21, 21)])]),
         _out([_grid()])]
    b = [_out([_grid()]), _out([_grid()]), _out([_grid()]), _out([_grid(), _grid()])]
    cmp = O.compare_outcomes(a, b)
    assert cmp["classes"] == ["none", "edge rows only, one cell", "elsewhere",
                              "frame count only"]
    assert (cmp["first_step"], cmp["first_class"], cmp["first_n_positions"]) == (
        1, "edge rows only, one cell", 1)
    assert (cmp["last_class"], cmp["last_n_positions"], cmp["last_n_shown"]) == (
        "frame count only", 0, [1, 2])
    assert cmp["n_steps"] == 4


def test_only_shown_frames_are_compared():
    # 9 frames show indices 0, 1, 3, 4, 5, 7, 8: a difference in frame 2 is invisible (D3).
    base = [_grid(i) for i in range(9)]
    hidden = list(base)
    hidden[2] = _with([(30, 30)], fill=2)
    assert O.shown_indices(9) == [0, 1, 3, 4, 5, 7, 8]
    assert O.compare_outcomes([_out(base)], [_out(hidden)])["first_step"] is None
    shown = list(base)
    shown[4] = _with([(30, 30)], fill=4)
    assert O.compare_outcomes([_out(base)], [_out(shown)])["first_class"] == "elsewhere"


def test_shape_mismatch_is_elsewhere():
    small = np.zeros((4, 4), dtype=np.int8)
    cmp = O.compare_outcomes([_out([small])], [_out([_grid()])])
    assert (cmp["first_class"], cmp["first_n_positions"]) == ("elsewhere", 64 * 64)


def test_compare_rejects_mismatched_sequences():
    with pytest.raises(ValueError):
        O.compare_outcomes([_out([_grid()])], [])
    with pytest.raises(ValueError):
        O.compare_outcomes([], [])
    with pytest.raises(ValueError):
        O.compare_outcomes([_out([_grid()], label="ACTION1")],
                           [_out([_grid()], label="ACTION2")])


def test_classes_are_the_spec_names():
    assert O.CLASSES == ("game status differs", "frame count only",
                         "edge rows only, one cell", "elsewhere", "none")


# ── a real recording (skips without the cache) ────────────────────────


G50T, G50T_GUID = "g50t-5849a774", "c322dbc5-0164-41fe-bfce-95af3b741a6e"


@pytest.mark.skipif(not REAL_RAW or not (Path(REAL_RAW) / "arc_public" / "recordings" / G50T
                                         / f"{G50T_GUID}.ndjson").exists(),
                    reason="G50T recording not cached")
def test_real_recording_outcomes(monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", REAL_RAW)
    lines = io.load_lines(G50T, G50T_GUID)
    outs = [O.outcome(io.label(x), x["data"]) for x in lines]
    assert all(o.n_shown == min(o.n_frames, 7) for o in outs)
    assert any(o.n_frames > 7 for o in outs)
    assert {o.status[0] for o in outs} <= {"NOT_FINISHED", "GAME_OVER", "WIN"}
    assert O.compare_outcomes(outs, outs)["first_step"] is None


# ── D7 addition: statuses and the play area ─────────────────────────────


def test_step_records_hold_statuses_and_play_area_counts():
    a = [_out([_grid()]), _out([_with([(0, 3), (1, 4), (62, 5), (63, 6), (2, 7), (61, 8)])],
                               levels=1)]
    b = [_out([_grid()]), _out([_grid()], levels=1)]
    st = O.classify_step(a[1], b[1])
    assert (st["class"], st["n_positions"], st["n_positions_play"]) == ("elsewhere", 6, 2)
    assert st["status"] == [["NOT_FINISHED", 1], ["NOT_FINISHED", 1]]
    cmp = O.compare_outcomes(a, b)
    assert (cmp["first_step"], cmp["first_n_positions"], cmp["first_n_positions_play"]) == (
        1, 6, 2)
    assert cmp["first_status"] == [["NOT_FINISHED", 1], ["NOT_FINISHED", 1]]


def test_no_difference_has_null_status_and_play_count():
    cmp = O.compare_outcomes([_out([_grid()])], [_out([_grid()])])
    assert cmp["first_status"] is None and cmp["first_n_positions_play"] is None
    assert O.classify_step(_out([_grid()]), _out([_grid()]))["n_positions_play"] == 0


@pytest.mark.parametrize("row", [0, 1, 62, 63])
def test_one_edge_cell_has_no_play_area_positions(row):
    cmp = O.compare_outcomes([_out([_with([(row, 9)])])], [_out([_grid()])])
    assert (cmp["first_class"], cmp["first_n_positions"], cmp["first_n_positions_play"]) == (
        "edge rows only, one cell", 1, 0)


def test_play_area_positions_count_once_across_frames_and_only_common_frames():
    a = [_out([_with([(30, 30), (0, 0)]), _with([(30, 30), (40, 41)]), _with([(50, 50)])])]
    b = [_out([_grid(), _grid()])]
    cmp = O.compare_outcomes(a, b)
    # common frames 0 and 1: {(30,30), (0,0), (40,41)}; frame 2 is not in common
    assert (cmp["first_n_positions"], cmp["first_n_positions_play"]) == (3, 2)
    assert cmp["first_n_shown"] == [3, 2]


def test_status_only_difference_records_both_statuses():
    a = [_out([_grid()]), _out([_grid()], state="GAME_OVER")]
    b = [_out([_grid()]), _out([_grid()])]
    cmp = O.compare_outcomes(a, b)
    assert (cmp["first_step"], cmp["first_class"]) == (1, "game status differs")
    assert (cmp["first_n_positions"], cmp["first_n_positions_play"]) == (0, 0)
    assert cmp["first_status"] == [["GAME_OVER", 0], ["NOT_FINISHED", 0]]
    assert O.ends_game_one_state(cmp["first_status"])


def test_shape_mismatch_play_area_is_the_larger_frames_play_cells():
    small = np.zeros((4, 4), dtype=np.int8)
    cmp = O.compare_outcomes([_out([small])], [_out([_grid()])])
    assert cmp["first_n_positions_play"] == 60 * 64


def test_ends_game_one_state():
    assert O.ends_game_one_state([["GAME_OVER", 0], ["NOT_FINISHED", 0]])
    assert O.ends_game_one_state([["NOT_FINISHED", 2], ["GAME_OVER", 1]])
    assert O.ends_game_one_state([["WIN", 3], ["GAME_OVER", 3]])
    assert not O.ends_game_one_state([["GAME_OVER", 0], ["GAME_OVER", 1]])
    assert not O.ends_game_one_state([["WIN", 1], ["NOT_FINISHED", 1]])
    assert not O.ends_game_one_state([["NOT_FINISHED", 0], ["NOT_FINISHED", 1]])
    assert not O.ends_game_one_state(None)

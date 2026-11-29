"""Tests of arc/realplay/replay.py (SPEC D6): offline env, exact replay, isolated branches.

Synthetic games run from a temp ``PERSISTGYM_RAW_DIR``: the repo's toy game and ``clkg``, a
64x64 test game written here (a click marker, a multi-frame animation, a hidden toggle that
only a later action reveals, a loss, and an engine error). Their recordings are made by
driving the game class directly (not through replay.py), in the cached recordings' schema.
The tests on the real G50T recording skip when the cache is not there.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import socket
import time
from pathlib import Path

import pytest
from arcengine import ActionInput, GameAction

from arc.realplay import io
from arc.realplay import replay as R
from arc.realplay.observe import compare_outcomes, shown_frames

TOY_DIR = Path(__file__).resolve().parents[2] / "toy_game"
REAL_RAW = os.environ.get("PERSISTGYM_RAW_DIR")
G50T, G50T_GUID, G50T_STEPS = "g50t-5849a774", "c322dbc5-0164-41fe-bfce-95af3b741a6e", 390

CLKG_SOURCE = '''
from arcengine import ARCBaseGame, Camera, GameAction, Level, Sprite


class Clkg(ARCBaseGame):
    def __init__(self, seed: int = 0) -> None:
        level = Level(sprites=[Sprite([[9]], name="player", x=10, y=10),
                               Sprite([[3]], name="marker", x=40, y=40)],
                      grid_size=(64, 64), name="only")
        super().__init__(game_id="clkg", levels=[level, level.clone()],
                         camera=Camera(width=64, height=64),
                         available_actions=[1, 2, 3, 4, 5, 6], seed=seed)
        self.hidden = 0
        self.anim = 0

    def step(self) -> None:
        a = self.action.id
        if a == GameAction.ACTION6:
            marker = self.current_level.get_sprites_by_name("marker")[0]
            marker.set_position(int(self.action.data["x"]), int(self.action.data["y"]))
            self.complete_action()
        elif a == GameAction.ACTION1:   # a 10-frame animation: one cell right per frame
            self.current_level.get_sprites_by_name("player")[0].move(1, 0)
            self.anim += 1
            if self.anim == 10:
                self.anim = 0
                self.complete_action()
        elif a == GameAction.ACTION3:   # hidden: no visible change
            self.hidden ^= 1
            self.complete_action()
        elif a == GameAction.ACTION4:   # reveals the hidden toggle
            if self.hidden:
                self.current_level.get_sprites_by_name("player")[0].move(0, 1)
            self.complete_action()
        elif a == GameAction.ACTION2:
            self.lose()
            self.complete_action()
        elif a == GameAction.ACTION5:
            raise RuntimeError("clkg engine error on purpose")
        else:
            self.complete_action()
'''
CLKG_META = {"game_id": "clkg-v1", "title": "clkg (test game)", "class_name": "Clkg"}


@pytest.fixture
def games(tmp_path, monkeypatch):
    """A temp raw dir holding the toy game and clkg in the arc_agi layout."""
    raw = tmp_path / "raw"
    toy = raw / "arc_games" / "toyg" / "v1"
    toy.mkdir(parents=True)
    for name in ("metadata.json", "toyg.py"):
        shutil.copyfile(TOY_DIR / name, toy / name)
    clkg = raw / "arc_games" / "clkg" / "v1"
    clkg.mkdir(parents=True)
    (clkg / "clkg.py").write_text(CLKG_SOURCE, encoding="utf-8")
    (clkg / "metadata.json").write_text(json.dumps(CLKG_META), encoding="utf-8")
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    return raw


def _game_instance(raw: Path, game: str, file: str, cls: str):
    spec = importlib.util.spec_from_file_location(f"test_{game}", raw / "arc_games" / game
                                                  / "v1" / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, cls)(seed=0)


def record(raw: Path, labels: list[str], game: str = "clkg") -> list[dict]:
    """A recording of ``labels`` after the opening RESET, made on the game class directly."""
    file, cls, gid = {"clkg": ("clkg.py", "Clkg", "clkg-v1"),
                      "toyg": ("toyg.py", "Toyg", "toyg-v1")}[game]
    g = _game_instance(raw, game, file, cls)
    lines = []
    for label in ["RESET", *labels]:
        name, data = label, {"game_id": gid}
        if label.startswith("ACTION6("):
            x, y = label[8:-1].split(",")
            name, data = "ACTION6", {"game_id": gid, "x": int(x), "y": int(y)}
        fd = g.perform_action(ActionInput(id=GameAction[name], data=data), raw=True)
        lines.append({"timestamp": "2026-11-28T00:00:00+00:00", "data": {
            "game_id": gid, "state": fd.state.name, "levels_completed": fd.levels_completed,
            "available_actions": list(fd.available_actions),
            "frame": [f.tolist() if hasattr(f, "tolist") else f for f in fd.frame],
            "action_input": {"id": name, "data": data, "reasoning": None}}})
    return lines


HISTORY = ["ACTION1", "ACTION6(5,7)", "ACTION3", "ACTION1", "ACTION6(63,0)", "ACTION3",
           "ACTION3"]


# ── labels ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("label", "action", "data"), [
    ("RESET", GameAction.RESET, None),
    ("ACTION1", GameAction.ACTION1, None),
    ("ACTION7", GameAction.ACTION7, None),
    ("ACTION6(0,63)", GameAction.ACTION6, {"x": 0, "y": 63}),
    ("ACTION6(49,46)", GameAction.ACTION6, {"x": 49, "y": 46}),
])
def test_parse_label(label, action, data):
    assert R.parse_label(label) == (action, data)


@pytest.mark.parametrize("bad", ["ACTION6", "ACTION8", "ACTION0", "action1", "ACTION6(64,0)",
                                 "ACTION6(1, 2)", "ACTION6(-1,2)", "", "RESET "])
def test_parse_label_rejects(bad):
    with pytest.raises(ValueError):
        R.parse_label(bad)


def test_parse_label_does_not_mutate_the_enum():
    before = GameAction.ACTION6.action_data.model_dump()
    R.parse_label("ACTION6(12,34)")
    assert GameAction.ACTION6.action_data.model_dump() == before


def test_every_witness_label_in_the_pair_list_parses():
    pairs = io.load_pairs()["pairs"]
    labels = {a for p in pairs for w in p["witnesses"] for a in w}
    assert labels
    for label in labels:
        R.parse_label(label)


def test_line_action_uses_the_lines_click_data(games):
    lines = record(games, ["ACTION6(5,7)", "ACTION3"])
    assert R.line_action(lines[1]) == (GameAction.ACTION6,
                                       {"game_id": "clkg-v1", "x": 5, "y": 7})
    assert R.line_action(lines[2]) == (GameAction.ACTION3, None)


# ── env ────────────────────────────────────────────────────────────────


def test_make_env_is_offline_and_unknown_game_raises(games):
    env = R.make_env("clkg-v1")
    assert env.wrapper.environment_info.game_id == "clkg-v1"
    with pytest.raises(FileNotFoundError):
        R.make_env("nope-0000")


def test_make_env_refuses_only_reset_levels(games, monkeypatch):
    monkeypatch.setenv("ONLY_RESET_LEVELS", "true")
    with pytest.raises(RuntimeError):
        R.make_env("clkg-v1")


def test_no_network_no_files_no_output(games, tmp_path, monkeypatch, capfd):
    """No non-loopback socket, no file outside the temp dir, nothing printed."""
    attempts = []
    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex

    def guard(addr):
        attempts.append(addr)
        host = addr[0] if isinstance(addr, tuple) else addr
        if host not in {"127.0.0.1", "::1", "localhost"}:
            raise RuntimeError(f"blocked {addr!r}")

    monkeypatch.setattr(socket.socket, "connect",
                        lambda s, a: (guard(a), real_connect(s, a))[1])
    monkeypatch.setattr(socket.socket, "connect_ex",
                        lambda s, a: (guard(a), real_connect_ex(s, a))[1])
    work, tmp = tmp_path / "cwd", tmp_path / "tmp"
    work.mkdir()
    tmp.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setattr("tempfile.tempdir", str(tmp))
    lines = record(games, HISTORY)   # imports the game file (bytecode) before the snapshot
    before = sorted(p for p in tmp_path.rglob("*") if p.is_file())
    R.replay_lines("clkg-v1", "g", lines, len(lines) - 1)
    R.branch_lines("clkg-v1", "g", lines, 3, ["ACTION4", "ACTION2", "RESET"])
    with pytest.raises(R.EngineError):
        R.branch_lines("clkg-v1", "g", lines, 3, ["ACTION5"])
    after = sorted(p for p in tmp_path.rglob("*") if p.is_file())
    assert after == before
    assert attempts == []
    out, err = capfd.readouterr()
    assert out == "" and err == ""


# ── replay ─────────────────────────────────────────────────────────────


def test_replay_is_exact_and_lands_at_s(games):
    lines = record(games, HISTORY)
    for s in (0, 1, 4, len(lines) - 1):
        rep = R.replay_lines("clkg-v1", "g", lines, s)
        assert rep.exact and rep.first_mismatch is None and rep.lines_checked == s + 1
        assert rep.first_status_mismatch is None
        assert R.frames_equal(rep.last, lines[s])
    rec = rep.record()
    assert set(rec) >= {"exact", "first_mismatch", "lines_checked"} and "env" not in rec


def test_replay_animation_has_all_frames(games):
    lines = record(games, ["ACTION1"])
    assert len(lines[1]["data"]["frame"]) == 10
    rep = R.replay_lines("clkg-v1", "g", lines, 1)
    assert rep.exact and len(rep.last.frame) == 10


def test_replay_detects_a_changed_cell(games):
    lines = record(games, HISTORY)
    lines[4] = json.loads(json.dumps(lines[4]))
    lines[4]["data"]["frame"][-1][20][20] = 7
    assert R.replay_lines("clkg-v1", "g", lines, 3).exact
    rep = R.replay_lines("clkg-v1", "g", lines, 6)
    assert (rep.exact, rep.first_mismatch, rep.mismatch_kind, rep.lines_checked) == (
        False, 4, "frames", 4)
    with pytest.raises(R.ReplayMismatch) as info:
        R.branch_lines("clkg-v1", "g", lines, 6, ["ACTION4"])
    assert info.value.replayed.first_mismatch == 4


def test_replay_detects_a_frame_count_change_and_a_wrong_line0(games):
    lines = record(games, HISTORY)
    lines[1] = json.loads(json.dumps(lines[1]))
    lines[1]["data"]["frame"].pop()
    rep = R.replay_lines("clkg-v1", "g", lines, 2)
    assert (rep.exact, rep.first_mismatch, rep.mismatch_kind) == (False, 1, "frame count")
    lines = record(games, HISTORY)
    lines[0]["data"]["frame"][0][0][0] = 1
    assert R.replay_lines("clkg-v1", "g", lines, 2).first_mismatch == 0


def test_replay_wrong_click_data_mismatches(games):
    lines = record(games, HISTORY)
    lines[2]["data"]["action_input"]["data"]["x"] = 6
    rep = R.replay_lines("clkg-v1", "g", lines, 3)
    assert (rep.exact, rep.first_mismatch) == (False, 2)


def test_status_mismatch_is_a_diagnostic_not_a_mismatch(games):
    lines = record(games, HISTORY)
    lines[3]["data"]["levels_completed"] = 5
    rep = R.replay_lines("clkg-v1", "g", lines, 5)
    assert rep.exact and rep.first_status_mismatch == 3


def test_replay_engine_error_is_a_mismatch(games):
    lines = record(games, ["ACTION3"])
    lines.append(json.loads(json.dumps(lines[1])))
    lines[2]["data"]["action_input"]["id"] = "ACTION5"
    rep = R.replay_lines("clkg-v1", "g", lines, 2)
    assert (rep.exact, rep.first_mismatch, rep.mismatch_kind) == (False, 2, "engine error")
    assert "on purpose" in rep.detail


def test_replay_bad_moment(games):
    lines = record(games, HISTORY)
    with pytest.raises(ValueError):
        R.replay_lines("clkg-v1", "g", lines, len(lines))
    with pytest.raises(ValueError):
        R.replay_lines("clkg-v1", "g", lines[1:], 1)


def test_toy_game_replays_through_a_loss_and_resets(games):
    lines = record(games, ["ACTION1", "ACTION2", "RESET", "ACTION1", "ACTION1", "ACTION1"],
                   game="toyg")
    rep = R.replay_lines("toyg-v1", "t", lines, len(lines) - 1)
    assert rep.exact
    assert lines[2]["data"]["state"] == "GAME_OVER"
    assert lines[-1]["data"]["levels_completed"] == 1


# ── branches ───────────────────────────────────────────────────────────


def test_branch_equals_the_recordings_own_continuation(games):
    lines = record(games, HISTORY)
    s = 2
    outs = R.branch_lines("clkg-v1", "g", lines, s, [io.label(x) for x in lines[s + 1:]])
    for o, line in zip(outs, lines[s + 1:], strict=True):
        assert o.label == io.label(line)
        assert o.status == (line["data"]["state"], line["data"]["levels_completed"])
        want = shown_frames(line["data"]["frame"])
        assert len(o.shown) == len(want)
        assert all((f == w).all() for f, w in zip(o.shown, want, strict=True))


def test_branches_are_isolated_and_repeatable(games):
    """Two branches from one moment do not affect each other; a branch twice is identical."""
    lines = record(games, HISTORY)
    s = 3                                       # hidden toggle on
    a_actions = ["ACTION4", "ACTION1", "ACTION3", "ACTION6(1,1)"]
    b_actions = ["ACTION3", "ACTION4", "ACTION2", "RESET"]
    a1 = R.branch_lines("clkg-v1", "g", lines, s, a_actions)
    b1 = R.branch_lines("clkg-v1", "g", lines, s, b_actions)
    a2 = R.branch_lines("clkg-v1", "g", lines, s, a_actions)
    b2 = R.branch_lines("clkg-v1", "g", lines, s, b_actions)
    assert compare_outcomes(a1, a2)["first_step"] is None
    assert compare_outcomes(b1, b2)["first_step"] is None
    # A's first ACTION4 moved the player (hidden on). B toggled it off first, so its ACTION4
    # does not move: had A's toggle leaked into B, B's ACTION3 would have turned it back on.
    b_fresh = R.branch_lines("clkg-v1", "g", lines, s, ["ACTION3", "ACTION4"])
    assert compare_outcomes(b1[:2], b_fresh)["first_step"] is None
    a_after = R.branch_lines("clkg-v1", "g", lines, s, ["ACTION4"])
    assert compare_outcomes(a1[:1], a_after)["first_step"] is None
    assert compare_outcomes(a1[:1], b1[1:2])["first_class"] == "elsewhere"
    assert b1[2].status[0] == "GAME_OVER"


def test_branch_shows_a_hidden_difference(games):
    """Same screen after two histories; the witness ACTION4 separates them (D7)."""
    on = record(games, ["ACTION3"])       # hidden on
    off = record(games, ["ACTION3", "ACTION3"])
    assert on[1]["data"]["frame"] == off[2]["data"]["frame"]
    a = R.branch_lines("clkg-v1", "on", on, 1, ["ACTION3", "ACTION4"])
    b = R.branch_lines("clkg-v1", "off", off, 2, ["ACTION3", "ACTION4"])
    cmp = compare_outcomes(a, b)
    assert cmp["classes"] == ["none", "elsewhere"]   # on->off and off->on, then ACTION4
    assert (cmp["first_step"], cmp["last_class"]) == (1, "elsewhere")
    a = R.branch_lines("clkg-v1", "on", on, 1, ["ACTION4"])
    b = R.branch_lines("clkg-v1", "off", off, 2, ["ACTION4"])
    cmp = compare_outcomes(a, b)
    assert (cmp["first_step"], cmp["first_class"], cmp["first_n_positions"]) == (
        0, "elsewhere", 2)


def test_branch_rejects_a_bad_label_before_replaying(games):
    lines = record(games, HISTORY)
    with pytest.raises(ValueError):
        R.branch_lines("clkg-v1", "g", lines, 2, ["ACTION1", "ACTION9"])


# ── the real G50T recording (skips without the cache) ─────────────────


def _real_recording() -> Path | None:
    if not REAL_RAW:
        return None
    path = Path(REAL_RAW) / "arc_public" / "recordings" / G50T / f"{G50T_GUID}.ndjson"
    games_dir = Path(REAL_RAW) / "arc_games" / "g50t"
    return path if path.exists() and games_dir.exists() else None


real = pytest.mark.skipif(_real_recording() is None, reason="G50T recording not cached")


@real
def test_real_g50t_full_replay_is_exact_and_timed(monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", REAL_RAW)
    lines = io.load_lines(G50T, G50T_GUID)
    assert len(lines) == G50T_STEPS + 1
    t0 = time.perf_counter()
    rep = R.replay_to(G50T, G50T_GUID, G50T_STEPS)
    seconds = time.perf_counter() - t0
    assert rep.exact, rep.record()
    assert rep.first_status_mismatch is None
    print(f"\nG50T full replay ({G50T_STEPS} steps): {seconds:.2f} s")
    assert seconds < 30


@real
def test_real_g50t_branches(monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", REAL_RAW)
    lines = io.load_lines(G50T, G50T_GUID)
    s = 60
    nxt = [io.label(x) for x in lines[s + 1:s + 4]]
    a1 = R.branch(G50T, G50T_GUID, s, nxt)
    other = R.branch(G50T, G50T_GUID, s, ["ACTION5", "ACTION1", "ACTION3"])
    a2 = R.branch(G50T, G50T_GUID, s, nxt)
    assert compare_outcomes(a1, a2)["first_step"] is None
    assert len(other) == 3
    for o, line in zip(a1, lines[s + 1:s + 4], strict=True):
        want = shown_frames(line["data"]["frame"])
        assert o.status == (line["data"]["state"], line["data"]["levels_completed"])
        assert len(o.shown) == len(want)
        assert all((f == w).all() for f, w in zip(o.shown, want, strict=True))

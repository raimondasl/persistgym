"""Tests of arc/realplay/verify.py: the per-pair checks, the outputs, resume, workers, no network.

The synthetic tests build a whole raw dir in tmp: the ``clkg`` test game of ``test_replay.py``
(a hidden toggle that only ACTION4 reveals), recordings made on the game class directly with
harness-like metadata, and a pair list. The one real-cache test skips when
``PERSISTGYM_RAW_DIR`` is unset or the recordings are missing.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from arc.realplay import io, netguard, replay
from arc.realplay import verify as V
from arc.realplay.tests.test_replay import CLKG_META, CLKG_SOURCE, record

GID = "clkg-v1"
GA, GB, GC, GD, GE, GX = (f"{c * 8}-0000-4000-8000-{c * 12}" for c in "abcdef")
CLEAN_GIT = {"git_commit": "0" * 40, "git_dirty": False, "git_dirty_paths": 0}
NOTE = "The marker seems to matter here; I keep clicking it to see what changes."
REAL_RAW = os.environ.get("PERSISTGYM_RAW_DIR")


def _with_metadata(lines: list[dict], text: str) -> list[dict]:
    """Add harness metadata whose input tokens follow the D10 model with k = whole history."""
    frames = chars = 0
    for i, line in enumerate(lines):
        if i >= 1:
            out = f"{text}\n{io.label(line).replace('(', ' ').replace(',', ' ').rstrip(')')}"
            usage = {"input_tokens": 300 + 1000 * frames + 2 * chars, "output_tokens": 20,
                     "output_tokens_details": {"reasoning_tokens": 0}}
            line["data"]["action_input"]["reasoning"] = json.dumps(
                {"output": out, "reasoning": None, "usage": usage})
            chars += len(out)
        frames += len(V.history.shown(line["data"]["frame"]))
    return lines


def _write(raw: Path, guid: str, lines: list[dict]) -> None:
    folder = raw / "arc_public" / "recordings" / GID
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{guid}.ndjson").write_text("".join(json.dumps(ln) + "\n" for ln in lines),
                                           encoding="utf-8")


def _moment(guid: str, s: int, harness: str = "standard", cached: bool = True) -> dict:
    config = "cfg-std" if harness == "standard" else "cfg-std-provider-adapter"
    return {"guid": guid, "config": config, "harness": harness, "s": s,
            "in_public_cache": cached}


def _pair(i: int, ma: dict, mb: dict, witnesses: list, found_by: str = "probes",
          offset: int = 0) -> dict:
    return {"pair": i, "game_id": GID, "found_by": found_by,
            "episode": [ma["guid"], mb["guid"], offset], "moments": [ma, mb],
            "witnesses": witnesses, "source_key": {}}


@pytest.fixture
def synth(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    game = raw / "arc_games" / "clkg" / "v1"
    game.mkdir(parents=True)
    (game / "clkg.py").write_text(CLKG_SOURCE, encoding="utf-8")
    (game / "metadata.json").write_text(json.dumps(CLKG_META), encoding="utf-8")
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    clicks = ["ACTION6(5,7)"] * 13
    a = record(raw, ["ACTION3", *clicks, "ACTION4"])       # hidden toggle on; s=14
    b = record(raw, ["ACTION4", *clicks, "ACTION6(5,7)"])  # toggle off, same screens; s=14
    _write(raw, GA, _with_metadata(a, NOTE))
    _write(raw, GB, _with_metadata(b, "short"))
    c = _with_metadata(record(raw, ["ACTION3", *clicks, "ACTION4"]), NOTE)
    c[1]["data"]["frame"][0][30][30] = 7                    # replay mismatch at line 1
    _write(raw, GC, c)
    _write(raw, GD, _with_metadata(record(raw, ["ACTION3", *clicks]), NOTE))   # s=14 is last
    _write(raw, GE, _with_metadata(record(raw, ["ACTION4", *clicks, "ACTION1"]), "x"))
    pairs = [
        _pair(0, _moment(GA, 14), _moment(GB, 14), [["ACTION4"]]),
        _pair(1, _moment(GA, 14), _moment(GB, 14), [["ACTION6(9,9)"], ["ACTION4", "ACTION3"]],
              found_by="proposed sequence"),
        _pair(2, _moment(GX, 14, cached=False), _moment(GB, 14), [["ACTION4"]], offset=1),
        _pair(3, _moment(GC, 14), _moment(GB, 14), [["ACTION4"]], offset=2),
        _pair(4, _moment(GD, 14), _moment(GE, 14, harness="provider adapter"), [["ACTION4"]],
              offset=3),
    ]
    path = tmp_path / "pairs.json"
    path.write_text(json.dumps({"format": io.PAIRS_FORMAT, "n_pairs": len(pairs),
                                "pairs": pairs}), encoding="utf-8")
    return {"raw": raw, "pairs": path, "out": tmp_path / "out", "rawout": tmp_path / "rawout"}


def _run(synth, run_id: str, **kw) -> dict:
    kw.setdefault("git", CLEAN_GIT)
    return V.run(run_id, kw.pop("pairs_text", None), kw.pop("workers", 1),
                 kw.pop("allow_dirty", False), pairs_path=synth["pairs"],
                 out_root=synth["out"], raw_root=synth["rawout"], log=lambda *_: None, **kw)


def _rows(synth, run_id: str) -> dict[int, dict]:
    path = synth["rawout"] / run_id / "per_pair.jsonl"
    return {r["pair"]: r for r in map(json.loads, path.read_text().splitlines())}


def _summary(synth, run_id: str) -> dict:
    return json.loads((synth["out"] / run_id / "summary.json").read_text(encoding="utf-8"))


# ── selection ────────────────────────────────────────────────────────────────


def test_parse_pairs():
    assert V.parse_pairs(None, 3) == [0, 1, 2]
    assert V.parse_pairs("0-4", 283) == [0, 1, 2, 3, 4]
    assert V.parse_pairs("7, 2-3,3", 10) == [2, 3, 7]
    for bad in ("5-2", "283", "a", "1-", "-1"):
        with pytest.raises(ValueError):
            V.parse_pairs(bad, 283)
    assert V._ranges([0, 1, 2, 5, 7, 8]) == "0-2,5,7-8"


# ── one synthetic run ────────────────────────────────────────────────────────


def test_synthetic_rows_and_summary(synth):
    meta = _run(synth, "t1")
    assert meta["exit_reason"] == "completed"
    assert meta["network_guard"]["main_blocked"] == 0
    assert "tokens" not in meta and "cost_usd" not in meta
    rows = _rows(synth, "t1")
    assert sorted(rows) == [0, 1, 2, 3, 4]

    r0 = rows[0]
    assert r0["in_cache"] and r0["replayed_exactly"] and r0["counts"] and r0["shown"]
    assert r0["verified"] and r0["counts_faithful"] and r0["verified_faithful"]
    assert (r0["depth"], r0["depth_frames"]) == (13, 15)
    assert r0["witness_class"] == "elsewhere" and r0["status_equal"] is True
    ma, mb = r0["moments"]
    assert ma["window_items"] == 13 and ma["lost"] and ma["matched_moment"]
    assert ma["next_action"] == {"label": "ACTION4", "class": "elsewhere",
                                 "n_positions": 2, "n_shown": [1, 1],
                                 "status": [["NOT_FINISHED", 0], ["NOT_FINISHED", 0]],
                                 "n_positions_play": 2}
    assert mb["next_action"]["label"] == "ACTION6(5,7)"
    assert mb["next_action"]["class"] == "none"
    assert mb["next_action"]["status"] is None and mb["next_action"]["n_positions_play"] is None
    w0 = r0["witnesses"][0]
    assert w0["first_status"] == [["NOT_FINISHED", 0], ["NOT_FINISHED", 0]]
    assert w0["first_n_positions_play"] == 2
    assert ma["notes"]["k_source"] == "measured" and ma["notes"]["k"] == 15
    assert ma["notes"]["has_notes"] and not mb["notes"]["has_notes"]

    r1 = rows[1]
    assert [w["shown"] for w in r1["witnesses"]] == [False, True]
    assert r1["witness_class"] == "elsewhere" and r1["verified"]
    assert [(w["first_status"], w["first_n_positions_play"]) for w in r1["witnesses"]] == [
        (None, None), ([["NOT_FINISHED", 0], ["NOT_FINISHED", 0]], 2)]

    r2 = rows[2]
    assert not r2["in_cache"] and r2["verified"] is False
    assert r2["skips"] == [{"pair": 2, "moment": 0, "reason": "not_in_cache"}]

    r3 = rows[3]
    assert r3["in_cache"] and r3["counts"] and r3["replayed_exactly"] is False
    assert r3["shown"] is None and not r3["verified"] and r3["witness_class"] == "not run"
    assert r3["moments"][0]["replay"]["first_mismatch"] == 1
    assert {"pair": 3, "moment": 0, "reason": "replay mismatch", "line": 1,
            "kind": "frames"} in r3["skips"]

    r4 = rows[4]
    md, me = r4["moments"]
    assert md["matched_moment"] and me["matched_moment"] is False and me["matched"]
    assert md["next_action"] == {"label": None, "class": "not asked", "status": None,
                                 "n_positions_play": None}
    assert me["next_action"] is None
    assert md["notes"]["k_source"] == "window" and md["notes"]["k_reason"] == "no line s+1"

    s = _summary(synth, "t1")
    assert s["pairs"]["overall"] == {"listed": 5, "in_cache": 4, "replayed_exactly": 3,
                                     "counted": 4, "shown": 3, "verified": 3}
    assert s["episodes"]["listed"] == 4 and s["episodes"]["with_verified_pair"] == 2
    assert s["episodes"]["n_games_with_verified_pair"] == 1
    mm = s["matched_moments"]
    assert mm["total"] == 7 and mm["distinct_moments"] == 4
    assert mm["per_harness"] == {"standard": 7}
    assert mm["matched_and_lost_any_harness"] == {"provider adapter": 1, "standard": 7}
    assert s["witness_classes"]["probes"][GID] == {"elsewhere": 2, "not run": 2}
    assert s["witness_classes"]["proposed_sequence"][GID] == {"elsewhere": 1}
    assert s["next_action_classes"][GID]["not asked"] == 1
    assert s["skipped"]["by_reason"]["not_in_cache"] == 1
    assert s["measured_context"]["configurations"]["cfg-std"]["fit"]["ok"]
    assert (synth["out"] / "t1" / "summary.md").read_text(encoding="utf-8").startswith("#")

    # D13 by hand: verified pairs 0, 1 (GA@14, GB@14 in both) and 4 (GD@14; GE is Adapter).
    # Pair 3's GC@14 and GB@14 are matched moments of an unverified pair, so not counted.
    assert s["definitions_version"] == "realplay-spec-2026-11-29.3"
    three = {"total": 3, "per_game": {GID: 3}, "per_config": {"cfg-std": 3}, "g50t": 0,
             "other_games": 3}
    assert s["matched_steps"] == three and s["runs_with_matched_step"] == three
    notes = {"steps": 3, "has_notes": 2, "inconsistent": 0}     # GA and GD, not GB
    assert s["notes_at_matched_steps"] == {"per_game": {GID: notes},
                                           "g50t": dict.fromkeys(notes, 0),
                                           "other_games": notes}
    assert s["notes_inconsistent_steps"] == []
    # GA: ACTION4 moves the player (2 play cells) in pairs 0 and 1, counted once;
    # GB: ACTION6(5,7) shows nothing new in either pair; GD: no line s+1
    nxt = {"steps": 3, "with_next_action": 2, "play_area": 1, "ends_game_one_state": 0,
           "edge_cell_only": 0, "no_difference": 1}
    assert s["next_action_at_matched_steps"]["per_game"] == {GID: nxt}
    assert s["next_action_at_matched_steps"]["other_games"] == nxt
    # episodes [GA, GB, 0] (pairs 0 and 1) and [GD, GE, 3] (pair 4): ACTION4 moves the player
    assert s["episodes_play_area"] == {"total": 2, "per_game": {GID: 2}, "g50t": 0,
                                       "other_games": 2}
    # D13 addition: all three steps' pairs show ACTION4's play-area move; GD has no line
    # s+1, so its notes context is the D5 window (not measured)
    ex = s["matched_steps_extra"]["per_game"][GID]
    assert (ex["steps"], ex["witness_play_area"]) == (3, 3)
    assert ex["measured_equals_window"] <= ex["measured"] <= 2


# ── D7 addition and D13 on a second test game ────────────────────────────────

# clkg with a second hidden toggle (ACTION2), an ACTION5 that shows one cell of row 0 when
# ``hidden`` is on and moves the player one cell right when ``hidden2`` is on, and an ACTION4
# that also loses (GAME_OVER, screen unchanged) when ``hidden2`` is on.
_VARIANT = [
    ('Sprite([[3]], name="marker", x=40, y=40)]',
     ('Sprite([[3]], name="marker", x=40, y=40),\n'
      '                               Sprite([[4]], name="flag", x=20, y=0, visible=False)]')),
    ("        self.hidden = 0\n", "        self.hidden = 0\n        self.hidden2 = 0\n"),
    ("""        elif a == GameAction.ACTION2:
            self.lose()
            self.complete_action()""",
     """        elif a == GameAction.ACTION2:   # a second hidden toggle
            self.hidden2 ^= 1
            self.complete_action()"""),
    ("""        elif a == GameAction.ACTION5:
            raise RuntimeError("clkg engine error on purpose")""",
     """        elif a == GameAction.ACTION5:
            if self.hidden:
                self.current_level.get_sprites_by_name("flag")[0].set_visible(True)
            if self.hidden2:
                self.current_level.get_sprites_by_name("player")[0].move(1, 0)
            self.complete_action()"""),
    ("""            if self.hidden:
                self.current_level.get_sprites_by_name("player")[0].move(0, 1)
            self.complete_action()""",
     """            if self.hidden:
                self.current_level.get_sprites_by_name("player")[0].move(0, 1)
            if self.hidden2:
                self.lose()
            self.complete_action()"""),
]
GS, GP1, GP2, GQ = (f"{c * 8}-1111-4000-8000-{c * 12}" for c in "1234")


def _variant_source() -> str:
    src = CLKG_SOURCE
    for old, new in _VARIANT:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    return src


@pytest.fixture
def synth13(tmp_path, monkeypatch):
    """Four Standard runs, all at s = 14 after one prefix action and 13 equal clicks.

    S  (ACTION4 prefix: nothing on)     next ACTION5: no change
    P1 (ACTION3: ``hidden`` on)         next ACTION5: one cell of row 0 appears
    P2 (ACTION2: ``hidden2`` on)        next ACTION4: GAME_OVER, screen unchanged
    Q  (ACTION4: nothing on)            next ACTION3: no change

    Pairs: A = (S, P1) witness ACTION5 (edge cell only), B = (S, P2) witness ACTION5 (play
    area: the player moves), C = (Q, P2) witness ACTION4 (status only). S is a matched moment
    of A and B, P2 of B and C.
    """
    raw = tmp_path / "raw"
    game = raw / "arc_games" / "clkg" / "v1"
    game.mkdir(parents=True)
    (game / "clkg.py").write_text(_variant_source(), encoding="utf-8")
    (game / "metadata.json").write_text(json.dumps(CLKG_META), encoding="utf-8")
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    clicks = ["ACTION6(5,7)"] * 13
    for guid, prefix, nxt, text in ((GS, "ACTION4", "ACTION5", NOTE),
                                    (GP1, "ACTION3", "ACTION5", NOTE),
                                    (GP2, "ACTION2", "ACTION4", "short"),
                                    (GQ, "ACTION4", "ACTION3", "short")):
        _write(raw, guid, _with_metadata(record(raw, [prefix, *clicks, nxt]), text))
    pairs = [
        _pair(0, _moment(GS, 14), _moment(GP1, 14), [["ACTION5"]], offset=0),
        _pair(1, _moment(GS, 14), _moment(GP2, 14), [["ACTION5"]], offset=1),
        _pair(2, _moment(GQ, 14), _moment(GP2, 14), [["ACTION4"]], offset=2),
    ]
    path = tmp_path / "pairs.json"
    path.write_text(json.dumps({"format": io.PAIRS_FORMAT, "n_pairs": len(pairs),
                                "pairs": pairs}), encoding="utf-8")
    return {"raw": raw, "pairs": path, "out": tmp_path / "out", "rawout": tmp_path / "rawout"}


NF, GO = ["NOT_FINISHED", 0], ["GAME_OVER", 0]


def test_d7_addition_fields_and_d13_counts(synth13):
    meta = _run(synth13, "d13")
    assert meta["exit_reason"] == "completed"
    rows = _rows(synth13, "d13")
    assert all(r["verified"] for r in rows.values())

    # witnesses: A shows one edge cell, B the play area, C only the status
    wa, wb, wc = (rows[i]["witnesses"][0] for i in range(3))
    assert (wa["first_class"], wa["first_n_positions"], wa["first_n_positions_play"]) == (
        "edge rows only, one cell", 1, 0)
    assert wa["first_status"] == [NF, NF]
    assert (wb["first_class"], wb["first_n_positions"], wb["first_n_positions_play"]) == (
        "elsewhere", 2, 2)
    assert (wc["first_class"], wc["first_n_positions"], wc["first_n_positions_play"]) == (
        "game status differs", 0, 0)
    assert wc["first_status"] == [NF, GO] and wc["shown"]

    # next actions, per pair
    na = {(i, m["guid"]): m["next_action"] for i, r in rows.items() for m in r["moments"]}
    assert (na[0, GS]["class"], na[0, GS]["n_positions_play"]) == (
        "edge rows only, one cell", 0)
    assert (na[1, GS]["class"], na[1, GS]["n_positions_play"]) == ("elsewhere", 2)
    assert (na[0, GP1]["class"], na[0, GP1]["n_positions_play"]) == (
        "edge rows only, one cell", 0)
    assert na[1, GP2]["class"] == "game status differs" and na[1, GP2]["status"] == [NF, GO]
    assert na[1, GP2]["n_positions_play"] == 0
    assert na[2, GP2]["status"] == [NF, GO]
    assert na[2, GQ] == {"label": "ACTION3", "class": "none", "n_positions": 0,
                         "n_shown": None, "status": None, "n_positions_play": None}

    s = _summary(synth13, "d13")
    four = {"total": 4, "per_game": {GID: 4}, "per_config": {"cfg-std": 4}, "g50t": 0,
            "other_games": 4}
    assert s["matched_moments"]["total"] == 6       # S and P2 twice each
    assert s["matched_steps"] == four and s["runs_with_matched_step"] == four
    notes = {"steps": 4, "has_notes": 2, "inconsistent": 0}     # S and P1
    assert s["notes_at_matched_steps"]["per_game"] == {GID: notes}
    # S: edge cell in A, play area in B -> play_area, not edge_cell_only.
    # P1: edge cell in its one pair -> edge_cell_only. P2: GAME_OVER in B and C -> ends the
    # game in one state (no play-area cell). Q: no difference.
    nxt = {"steps": 4, "with_next_action": 4, "play_area": 1, "ends_game_one_state": 1,
           "edge_cell_only": 1, "no_difference": 1}
    assert s["next_action_at_matched_steps"] == {"per_game": {GID: nxt},
                                                 "g50t": dict.fromkeys(nxt, 0),
                                                 "other_games": nxt}
    # only B's episode has a shown witness with a play-area difference
    assert s["episodes_play_area"] == {"total": 1, "per_game": {GID: 1}, "g50t": 0,
                                       "other_games": 1}
    assert s["episodes"]["with_verified_pair"] == 3
    # D13 addition: S (pair B) and P2 (pair B) reach the play area; P1 (A) and Q (C) do not
    ex = s["matched_steps_extra"]
    assert set(ex) == {"per_game", "g50t", "other_games"} and set(ex["per_game"]) == {GID}
    assert ex["other_games"] == ex["per_game"][GID]
    assert ex["g50t"] == dict.fromkeys(V.EXTRA_KEYS, 0)
    assert (ex["other_games"]["steps"], ex["other_games"]["witness_play_area"]) == (4, 2)
    md = (synth13["out"] / "d13" / "summary.md").read_text(encoding="utf-8")
    assert "More counts at matched steps (D13 addition, a step counts once):" in md
    assert ("| " + " | ".join(map(str, [GID, *ex["per_game"][GID].values()])) + " |") in md
    assert "## Distinct matched steps, runs and episodes (D13)" in md
    assert "Matched steps of verified pairs, each (game, run, s) once: 4" in md
    assert f"| {GID} | 4 | 4 | 1 | 1 | 1 | 1 |" in md     # the next-action table
    assert "Every G50T recording in the cache (0), whether or not the pair list has it" in md


def _row(game: str, verified: bool, moments: list[dict], witnesses=(), episode=None) -> dict:
    return {"game_id": game, "verified": verified, "moments": moments,
            "witnesses": list(witnesses), "episode": episode or [game, "x", 0]}


def _m(guid: str, s: int, config: str, has_notes: bool, na: dict | None,
       n_lines: int = 99, matched: bool = True) -> dict:
    return {"guid": guid, "s": s, "config": config, "matched_moment": matched,
            "n_lines": n_lines, "notes": {"has_notes": has_notes}, "next_action": na}


def _na(cls: str, play: int | None = None, status=None) -> dict:
    return {"label": "ACTION1", "class": cls, "n_positions_play": play, "status": status}


def test_distinct_counts_by_hand():
    """D13 on hand-made rows: G50T against other games, configs, notes, every next-action rule."""
    g, o = V.G50T, "zzzz-1"
    edge, none = _na("edge rows only, one cell", 0, [NF, NF]), _na("none")
    rows = [
        # G50T step (u1, 5) in two verified pairs: notes disagree; edge cell, then play area
        _row(g, True, [_m("u1", 5, "c1", True, edge), _m("v1", 9, "c1", False, none)],
             [{"shown": True, "first_n_positions_play": 0}], [g, "u1", 0]),
        _row(g, True, [_m("u1", 5, "c1", False, _na("elsewhere", 3, [NF, NF])),
                       _m("w1", 2, "c2", False, _na("game status differs", 0, [NF, GO]))],
             [{"shown": False, "first_n_positions_play": None},
              {"shown": True, "first_n_positions_play": 4}], [g, "u1", 1]),
        # (u1, 7): a second step of run u1; its next action is not asked (last line)
        _row(g, True, [_m("u1", 7, "c1", False, _na("not asked"), n_lines=8),
                       _m("v1", 9, "c1", False, none, matched=False)],
             [{"shown": True, "first_n_positions_play": 2}], [g, "u1", 2]),
        # an unverified pair: its matched moments and episode are not counted
        _row(g, False, [_m("x1", 1, "c1", True, edge)],
             [{"shown": True, "first_n_positions_play": 9}], [g, "x1", 0]),
        # other game: an engine error in one pair keeps (y1, 3) out of no_difference
        _row(o, True, [_m("y1", 3, "c2", True, none), _m("z1", 3, "c2", True, edge)],
             [{"shown": True, "first_n_positions_play": 0}], [o, "y1", 0]),
        _row(o, True, [_m("y1", 3, "c2", True, _na("engine error"))],
             [{"shown": True, "first_n_positions_play": 0}], [o, "y1", 1]),
    ]
    d = V.distinct_counts(rows)
    # steps: G50T (u1,5) (v1,9) (w1,2) (u1,7); other (y1,3) (z1,3)
    assert d["matched_steps"] == {"total": 6, "per_game": {g: 4, o: 2},
                                  "per_config": {"c1": 3, "c2": 3}, "g50t": 4, "other_games": 2}
    assert d["runs_with_matched_step"] == {"total": 5, "per_game": {g: 3, o: 2},
                                           "per_config": {"c1": 2, "c2": 3}, "g50t": 3,
                                           "other_games": 2}
    assert d["notes_at_matched_steps"]["per_game"] == {
        g: {"steps": 4, "has_notes": 0, "inconsistent": 1},
        o: {"steps": 2, "has_notes": 2, "inconsistent": 0}}
    assert d["notes_inconsistent_steps"] == [[g, "u1", 5]]
    assert d["notes_at_matched_steps"]["g50t"] == {"steps": 4, "has_notes": 0,
                                                   "inconsistent": 1}
    # G50T: (u1,5) play_area; (v1,9) no_difference; (w1,2) ends; (u1,7) none of them
    # other: (y1,3) none, then an engine error -> neither; (z1,3) edge_cell_only
    assert d["next_action_at_matched_steps"]["g50t"] == {
        "steps": 4, "with_next_action": 3, "play_area": 1, "ends_game_one_state": 1,
        "edge_cell_only": 0, "no_difference": 1}
    assert d["next_action_at_matched_steps"]["other_games"] == {
        "steps": 2, "with_next_action": 2, "play_area": 0, "ends_game_one_state": 0,
        "edge_cell_only": 1, "no_difference": 0}
    # episodes: [g,u1,1] (witness 1) and [g,u1,2]; not [g,x1,0] (unverified)
    assert d["episodes_play_area"] == {"total": 2, "per_game": {g: 2}, "g50t": 2,
                                       "other_games": 0}


def _mk(guid: str, s: int, k_source: str, k: int, window: int, matched: bool = True) -> dict:
    m = _m(guid, s, "c1", False, None, matched=matched)
    m["notes"].update(k_source=k_source, k=k)
    m["window_steps"] = window
    return m


def _w(*shown_play: tuple[bool, int | None]) -> list[dict]:
    return [{"shown": sh, "first_n_positions_play": n} for sh, n in shown_play]


def test_matched_steps_extra_by_hand():
    """D13 addition on hand-made rows: witness_play_area, measured, measured_equals_window."""
    g, o = V.G50T, "zzzz-1"
    rows = [
        # P: (u1,5) measured k 4 = window 4; (v1,9) measured k 2 = window 2. Its only witness
        # with play-area cells is not shown, so P does not reach the play area.
        _row(g, True, [_mk("u1", 5, "measured", 4, 4), _mk("v1", 9, "measured", 2, 2)],
             _w((True, 0), (False, 7)), [g, "u1", 0]),
        # Q: (u1,5) again, k 4 but this pair's window is 3; (w1,2) not measured (D5 window)
        _row(g, True, [_mk("u1", 5, "measured", 4, 3), _mk("w1", 2, "window", 2, 2)],
             _w((True, 3)), [g, "u1", 1]),
        # R: the second shown witness reaches the play area; (v1,9) is not a matched moment
        _row(g, True, [_mk("t1", 4, "measured", 6, 6),
                       _mk("v1", 9, "window", 1, 1, matched=False)],
             _w((True, 0), (True, 5)), [g, "t1", 0]),
        # S: (t1,4) again, this time not measured
        _row(g, True, [_mk("t1", 4, "window", 6, 6)], _w((True, 0)), [g, "t1", 1]),
        # an unverified pair counts nowhere
        _row(g, False, [_mk("x1", 1, "measured", 1, 1)], _w((True, 9)), [g, "x1", 0]),
        # other game: (y1,3) measured k = window; (z1,3) measured k 5, window 2
        _row(o, True, [_mk("y1", 3, "measured", 1, 1), _mk("z1", 3, "measured", 5, 2)],
             _w((True, 0)), [o, "y1", 0]),
    ]
    x = V.matched_steps_extra(rows)
    # G50T steps (t1,4) (u1,5) (v1,9) (w1,2).
    # witness_play_area: (u1,5) via Q only, (w1,2) via Q, (t1,4) via R; (v1,9) is only in P.
    # measured: (u1,5) and (v1,9); (w1,2) is not, (t1,4) is not in S.
    # measured_equals_window: (v1,9); (u1,5) differs from Q's window.
    g50t = {"steps": 4, "witness_play_area": 3, "measured": 2, "measured_equals_window": 1}
    other = {"steps": 2, "witness_play_area": 0, "measured": 2, "measured_equals_window": 1}
    assert x == {"per_game": {g: g50t, o: other}, "g50t": g50t, "other_games": other}
    assert V.distinct_counts(rows)["matched_steps_extra"] == x
    assert V.matched_steps_extra([]) == {"per_game": {},
                                         "g50t": dict.fromkeys(V.EXTRA_KEYS, 0),
                                         "other_games": dict.fromkeys(V.EXTRA_KEYS, 0)}


def test_rows_hold_no_frames_and_no_reply_text(synth):
    _run(synth, "t2", pairs_text="0-1")
    text = (synth["rawout"] / "t2" / "per_pair.jsonl").read_text(encoding="utf-8")
    assert "marker seems" not in text and '"frame"' not in text and '"output"' not in text

    def walk(x):
        if isinstance(x, list):
            assert len(x) < 64
            for v in x:
                walk(v)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, str):
            assert len(x) <= 80
    for line in text.splitlines():
        walk(json.loads(line))


def test_the_checked_replay_branch_equals_a_fresh_replay(synth):
    """Branch-a: the exactness replay serves one branch, with the same outcome as a new one."""
    la, lb = io.load_lines(GID, GA), io.load_lines(GID, GB)
    ma, mb = {"guid": GA, "s": 14}, {"guid": GB, "s": 14}
    for actions in (["ACTION4", "ACTION3"], ["ACTION6(9,9)"], ["ACTION1", "ACTION4"]):
        fresh = {f"{GA}@14": replay.replay_lines(GID, GA, la, 14).env,
                 f"{GB}@14": replay.replay_lines(GID, GB, lb, 14).env}
        reused = V._compare(GID, ma, la, mb, lb, actions, fresh)
        assert fresh == {}
        assert reused == V._compare(GID, ma, la, mb, lb, actions, {})


# ── workers, resume, refusals ────────────────────────────────────────────────


def test_outputs_identical_for_any_worker_count_and_after_resume(synth):
    _run(synth, "w1", workers=1)
    _run(synth, "w2", workers=2)
    for rel in ("per_pair.jsonl",):
        assert ((synth["rawout"] / "w1" / rel).read_bytes()
                == (synth["rawout"] / "w2" / rel).read_bytes())
    for rel in ("summary.json", "summary.md"):
        assert (synth["out"] / "w1" / rel).read_bytes() == (synth["out"] / "w2" / rel).read_bytes()

    # a crash after two rows, with a half-written third: the restart finishes the rest
    path = synth["rawout"] / "w1" / "per_pair.jsonl"
    full = path.read_bytes()
    kept = full.splitlines(keepends=True)
    path.write_bytes(kept[3] + kept[0] + kept[4][:40])
    meta = _run(synth, "w1", workers=1)
    assert meta["n_rows_resumed"] == 2 and meta["n_rows_new"] == 3
    assert path.read_bytes() == full
    assert ((synth["out"] / "w1" / "summary.json").read_bytes()
            == (synth["out"] / "w2" / "summary.json").read_bytes())


def test_dirty_tree_is_refused_unless_allowed(synth):
    dirty = {**CLEAN_GIT, "git_dirty": True}
    with pytest.raises(V.Refused):
        _run(synth, "d1", git=dirty)
    assert not (synth["out"] / "d1").exists() and not (synth["rawout"] / "d1").exists()
    meta = _run(synth, "d2", git=dirty, allow_dirty=True, pairs_text="2")
    assert meta["allow_dirty"] is True and meta["git_dirty"] is True
    saved = json.loads((synth["out"] / "d2" / "meta.json").read_text(encoding="utf-8"))
    assert saved["allow_dirty"] is True


def test_restart_with_other_inputs_is_refused(synth):
    _run(synth, "r1", pairs_text="0")
    with pytest.raises(V.Refused, match="selection"):
        _run(synth, "r1", pairs_text="0-1")
    with pytest.raises(V.Refused):
        _run(synth, "bad id")
    with pytest.raises(V.Refused):
        _run(synth, "r2", workers=5)


def test_restart_with_another_commit_or_versions_is_refused(synth, monkeypatch):
    _run(synth, "c1", pairs_text="0")
    other = {**CLEAN_GIT, "git_commit": "1" * 40}
    with pytest.raises(V.Refused, match="git_commit"):
        _run(synth, "c1", pairs_text="0", git=other)
    real = V.versions()
    monkeypatch.setattr(V, "versions", lambda: {**real, "arcengine": "9.9.9"})
    with pytest.raises(V.Refused, match="versions"):
        _run(synth, "c1", pairs_text="0")


def test_meta_records_prereg_version_and_every_invocation(synth):
    from common import runmeta
    path = synth["rawout"] / "i1" / "per_pair.jsonl"
    first = _run(synth, "i1", pairs_text="0-1")
    assert "prereg_version" in first
    assert first["prereg_version"] == runmeta.prereg_version(io.REPO)
    # a crash after one row: the resume's meta.json keeps the first invocation's record
    path.write_bytes(path.read_bytes().splitlines(keepends=True)[0])
    dirty = {**CLEAN_GIT, "git_dirty": True, "git_dirty_paths": 3}
    meta = _run(synth, "i1", pairs_text="0-1", git=dirty, allow_dirty=True, workers=2)
    saved = json.loads((synth["out"] / "i1" / "meta.json").read_text(encoding="utf-8"))
    assert saved == meta
    inv = meta["invocations"]
    assert meta["n_invocations"] == len(inv) == 2
    assert meta["started_utc"] == inv[0]["started_utc"] == first["started_utc"]
    assert [i["n_rows_new"] for i in inv] == [2, 1]
    assert [i["git_dirty"] for i in inv] == [False, True] and inv[1]["git_dirty_paths"] == 3
    assert [i["workers"] for i in inv] == [1, 2]
    assert all(i["git_commit"] == CLEAN_GIT["git_commit"] and i["versions"] == meta["versions"]
               and i["exit_reason"] == "completed" for i in inv)
    assert len((synth["rawout"] / "i1" / "invocations.jsonl").read_text().splitlines()) == 2


def test_script_form_runs_under_isolated_mode():
    """CLI-a: ``python -I arc/realplay/verify.py`` finds ``arc`` without the working dir."""
    script = Path(V.__file__).resolve()
    done = subprocess.run([sys.executable, "-I", str(script), "--help"], cwd=script.anchor,
                          capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr
    assert "--run-id" in done.stdout


def test_git_info_reads_this_repository():
    g = V.git_info()
    assert len(g["git_commit"]) >= 40 and isinstance(g["git_dirty"], bool)


# ── no network ───────────────────────────────────────────────────────────────


def test_the_run_makes_no_connection_and_the_guard_is_active(synth, monkeypatch):
    seen = []
    real_connect = socket.socket.connect

    def recorder(sock, address):
        seen.append(address)
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", recorder)
    meta = _run(synth, "n1", pairs_text="0")
    assert seen == [] and meta["network_guard"]["main_blocked"] == 0

    real_make_env = replay.make_env
    outcomes = []

    def probing_make_env(game_id):
        try:
            socket.create_connection(("192.0.2.1", 9), timeout=1)
            outcomes.append("connected")
        except netguard.NetworkBlocked:
            outcomes.append("blocked")
        return real_make_env(game_id)

    monkeypatch.setattr(replay, "make_env", probing_make_env)
    meta = _run(synth, "n2", pairs_text="0")
    assert outcomes and set(outcomes) == {"blocked"} and seen == []
    assert meta["exit_reason"] == "completed, network attempts blocked"
    assert _summary(synth, "n2")["network_blocked"] == len(outcomes)


def test_worker_processes_install_the_guard():
    before = socket.socket.connect
    V._worker_init({}, {})
    try:
        with pytest.raises(netguard.NetworkBlocked):
            socket.create_connection(("192.0.2.1", 9), timeout=1)
        assert V._STATE.guard.blocked
    finally:
        V._GUARD_CM.__exit__(None, None, None)
        V._STATE = None
    assert socket.socket.connect is before


# ── the real cache ───────────────────────────────────────────────────────────


@pytest.mark.skipif(not REAL_RAW, reason="PERSISTGYM_RAW_DIR is not set")
def test_real_cache_two_pairs(tmp_path):
    pairs = io.load_pairs()["pairs"]
    nocache = next(i for i, p in enumerate(pairs)
                   if not all(m["in_public_cache"] for m in p["moments"]))
    g50t = next(i for i, p in enumerate(pairs) if p["game_id"].startswith("g50t-"))
    if not all(io.recording_path(pairs[g50t]["game_id"], m["guid"]).exists()
               for m in pairs[g50t]["moments"]):
        pytest.skip("G50T recordings not in the cache")
    meta = V.run("real", f"{g50t},{nocache}", 1, False, out_root=tmp_path / "out",
                 raw_root=tmp_path / "raw", git=CLEAN_GIT, context_games={"g50t-5849a774"},
                 log=lambda *_: None)
    assert meta["exit_reason"] == "completed"
    rows = {r["pair"]: r for r in map(json.loads, (tmp_path / "raw" / "real" / "per_pair.jsonl")
                                      .read_text().splitlines())}
    assert rows[nocache]["skips"][0]["reason"] == "not_in_cache"
    assert rows[g50t]["in_cache"] and isinstance(rows[g50t]["replayed_exactly"], bool)
    s = json.loads((tmp_path / "out" / "real" / "summary.json").read_text(encoding="utf-8"))
    assert s["g50t_scores"]["n_rows"] >= 1
    assert all(not Path(k).is_absolute() for k in meta["inputs_sha256"])

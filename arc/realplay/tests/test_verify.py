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
                                 "n_positions": 2, "n_shown": [1, 1]}
    assert mb["next_action"]["label"] == "ACTION6(5,7)"
    assert mb["next_action"]["class"] == "none"
    assert ma["notes"]["k_source"] == "measured" and ma["notes"]["k"] == 15
    assert ma["notes"]["has_notes"] and not mb["notes"]["has_notes"]

    r1 = rows[1]
    assert [w["shown"] for w in r1["witnesses"]] == [False, True]
    assert r1["witness_class"] == "elsewhere" and r1["verified"]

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
    assert md["next_action"]["class"] == "not asked" and me["next_action"] is None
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

"""analysis/r14_secondary.py on fake run folders ($0)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from analysis import r14_secondary as rs

SYSTEM = {"role": "system", "content": "You are playing a game."}


def _obs(frames: int) -> str:
    body = "".join(f"Frame {i}:\n  [0, 0]\n\n" for i in range(frames))
    return "State: NOT_FINISHED\nLevels completed: 0\n\n" + body + "Available actions:\n- ACTION1"


def _step(n: int, action: str, messages: list[dict] | None = None, call: bool = True) -> dict:
    return {"step": n, "messages_sent": messages if messages is not None else [SYSTEM],
            "assistant_response": f"notes for step {n}\n{action}" if call else None,
            "parsed_action": action,
            "usage": {"prompt_tokens": 100 if call else 0}}


def _write_run(raw: Path, run_id: str, steps: list[dict], comps: list[dict] = ()) -> None:
    h = raw / run_id / "harness"
    h.mkdir(parents=True)
    for s in steps:
        (h / f"step_{int(s['step']):03d}.json").write_text(json.dumps(s), encoding="utf-8")
    for c in comps:
        (h / f"compaction_{int(c['compaction']):03d}.json").write_text(json.dumps(c),
                                                                       encoding="utf-8")


def _r14(tmp: Path, runs: dict[str, list[str]], status: str = "FINAL") -> Path:
    d = tmp / "r14"
    d.mkdir()
    rows = [{"run_id": rid, "arm": arm, "counted": True} for arm, ids in runs.items()
            for rid in ids]
    rows.append({"run_id": "X-S0-g50t-s2", "arm": "S0", "counted": False})
    (d / "summary.json").write_text(json.dumps({"status": status, "runs": rows}),
                                    encoding="utf-8")
    return d


# ── reading 1 ──────────────────────────────────────────────────────────────────


def test_mentions_leave_out_legend_lines():
    text = ("- **Controls**:\n  - `ACTION1`: UP\n  - `ACTION2` = DOWN\n"
            "1. ACTION3 -> LEFT\n| `ACTION4` → RIGHT\n"
            "Moves so far: ACTION4, ACTION4, ACTION1\nLast action sent: `ACTION5`")
    assert rs.mentions(text) == ["ACTION4", "ACTION4", "ACTION1", "ACTION5"]


def test_mentions_are_whole_words_and_case_sensitive():
    assert rs.mentions("ACTION12 action1 XACTION1 RESETS ACTION6 RESET") == ["ACTION6", "RESET"]


@pytest.mark.parametrize("log,named,k", [
    (["A", "B", "C"], ["A", "B", "C"], 3),
    (["A", "B", "C"], ["X", "B", "C", "Y"], 2),
    (["A", "B", "C"], ["C", "B"], 1),
    (["A", "B", "C"], ["A", "B"], 0),
    ([], ["A"], 0),
    (["A", "A", "A"], ["A", "A"], 2),
])
def test_kept_suffix(log, named, k):
    assert rs.kept_suffix(log, named) == k


def test_summary_rows_log_new_moves_and_full_log(tmp_path):
    steps = [_step(i, a) for i, a in enumerate(
        ["ACTION1", "ACTION4", "ACTION4", "ACTION2", "ACTION5"], start=1)]
    comps = [
        {"compaction": 1, "before_step": 3, "summary": "- `ACTION1`: UP\nDid ACTION1, ACTION4."},
        {"compaction": 2, "before_step": 5, "summary": "Last: ACTION4 then ACTION2"},
    ]
    _write_run(tmp_path, "R", steps, comps)
    rows = rs.summary_rows(rs.load_run(tmp_path, "R"))
    assert rows[0] == {"compaction": 1, "before_step": 3, "n_log": 2, "n_new": 2,
                       "n_mentions": 2, "kept_suffix": 2, "full_log": True,
                       "keeps_new": True, "summary_chars": len(comps[0]["summary"])}
    # log before step 5 is 1,4,4,2; the summary names 4,2: k = 2, new moves = 2 (steps 3, 4)
    assert rows[1]["n_log"] == 4 and rows[1]["n_new"] == 2
    assert rows[1]["kept_suffix"] == 2 and rows[1]["keeps_new"] and not rows[1]["full_log"]
    s = rs.summarize_summaries(rows)
    assert (s["n_full_log"], s["n_keeps_new"], s["n_newest_label_appears"]) == (1, 2, 2)
    assert s["n_mentions_below_log"] == 1


def test_compactions_are_read_in_before_step_order(tmp_path):
    steps = [_step(i, "ACTION1") for i in range(1, 6)]
    comps = [{"compaction": 1, "before_step": 4, "summary": ""},
             {"compaction": 2, "before_step": 2, "summary": ""}]
    _write_run(tmp_path, "R", steps, comps)
    rows = rs.summary_rows(rs.load_run(tmp_path, "R"))
    assert [r["before_step"] for r in rows] == [2, 4]
    assert [r["n_new"] for r in rows] == [1, 2]


# ── reading 2 ──────────────────────────────────────────────────────────────────


def test_request_counts_and_notes_threshold():
    long_reply = "x" * 40 + "\nACTION1"
    short_reply = "y" * 39 + "\n`ACTION2`"
    step = _step(3, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(7)},
                                {"role": "assistant", "content": short_reply},
                                {"role": "user", "content": _obs(1)}])
    c = rs.request_counts(step)
    assert (c["steps_held"], c["replies_held"], c["frames_held"], c["newest_frames"]) == \
        (2, 1, 8, 1)
    assert c["notes_lengths"] == [39] and c["has_notes"] is False
    step["messages_sent"][2]["content"] = long_reply
    assert rs.request_counts(step)["has_notes"] is True


def test_automatic_reset_is_not_a_call():
    assert rs.is_call(_step(4, "RESET", call=False)) is False
    assert rs.is_call(_step(4, "ACTION1")) is True


def _s0_run(tmp: Path, run_id: str) -> None:
    # step sizes (shown frames): obs 0 = 7, obs 1 = 1, obs 2 = 7, obs 3 = 5
    sizes = [7, 1, 7, 5]
    steps = [
        _step(1, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(sizes[0])}]),
        _step(2, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(sizes[0])},
                             {"role": "assistant", "content": "n" * 50},
                             {"role": "user", "content": _obs(sizes[1])}]),
        _step(3, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(sizes[2])}]),
        _step(4, "RESET", [SYSTEM, {"role": "user", "content": _obs(sizes[3])}], call=False),
        # after the automatic RESET the call holds step 3's observation, then step 4's
        _step(5, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(sizes[3])},
                             {"role": "user", "content": _obs(3)}]),
    ]
    _write_run(tmp, run_id, steps)


def test_window_rows_and_d5(tmp_path):
    _s0_run(tmp_path, "S")
    rows = rs.window_rows(rs.load_run(tmp_path, "S"))
    assert [r["step"] for r in rows] == [1, 2, 3, 5]
    assert [r["steps_held"] for r in rows] == [1, 2, 1, 2]
    assert [r["has_notes"] for r in rows] == [False, True, False, False]
    # D5 at step 2: sizes 1 + 7 = 8 <= 13, two steps; at step 3: 7 + 1 = 8, then + 7 > 13,
    # so two steps, but the request held one
    assert [r["d5_steps"] for r in rows[:3]] == [1, 2, 2]
    assert [r["d5_agrees"] for r in rows[:3]] == [True, True, False]
    # step 5's D5 window reaches step 3, which is no call's newest turn (step 4 is a RESET)
    assert rows[3]["d5_steps"] is None and rows[3]["d5_agrees"] is None
    # with every held turn, step 3 (5 frames) is known from step 5's request: 3 + 5 = 8,
    # and step 2's 7 more would pass 13, so two steps, as held
    assert [r["d5_all_steps"] for r in rows] == [1, 2, 2, 2]
    assert [r["d5_all_agrees"] for r in rows] == [True, True, False, True]
    w = rs.summarize_window(rows)
    assert w["n_calls"] == 4 and w["n_one_step"] == 2 and w["n_notes_in_context"] == 1
    assert w["d5"] == {"n_compared": 3, "n_not_compared": 1, "n_agree": 2,
                       "share_agree": 0.666667, "n_d5_more": 1, "n_d5_fewer": 0}
    assert w["n_replies_not_steps_minus_one"] == 1
    assert w["d5_all"] == {"n_compared": 4, "n_not_compared": 0, "n_agree": 3,
                           "share_agree": 0.75}


def test_a_step_held_with_two_frame_counts_is_refused(tmp_path):
    steps = [
        _step(1, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(7)}]),
        _step(2, "ACTION1", [SYSTEM, {"role": "user", "content": _obs(6)},
                             {"role": "assistant", "content": "n"},
                             {"role": "user", "content": _obs(1)}]),
    ]
    _write_run(tmp_path, "R", steps)
    with pytest.raises(rs.Refused, match="step 0 held with 7 and 6 frames"):
        rs.window_rows(rs.load_run(tmp_path, "R"))


def test_d5_matches_realplay_window_steps():
    sizes = {0: 7, 1: 3, 2: 2, 3: 4, 4: 6}
    # newest 4 (6) + 3 (4) = 10, + 2 (2) = 12, + 1 (3) = 15 > 13: three steps
    assert rs.d5_steps(sizes, 4) == 3
    assert rs.d5_steps({0: 7, 2: 1}, 2) is None   # step 1 unknown and needed


# ── the whole reading ──────────────────────────────────────────────────────────


def _read_file(tmp: Path, rows: list[dict]) -> Path:
    p = tmp / "read.json"
    p.write_text(json.dumps({"who": "test", "rule": {}, "rows": rows}), encoding="utf-8")
    return p


S1_READ = [{"run_id": "B-S1-1", "compaction": 1, "record": "A", "newest": "done"},
           {"run_id": "B-S1-2", "compaction": 1, "record": "C", "newest": "plan"},
           {"run_id": "B-S1-3", "compaction": 1, "record": "D", "newest": "ambiguous"}]


def _full(tmp: Path) -> tuple[Path, Path]:
    raw = tmp / "raw"
    runs = {"S0": ["A-S0-1", "A-S0-2", "A-S0-3"], "S1": ["B-S1-1", "B-S1-2", "B-S1-3"],
            "S4": ["C-S4-1"]}
    for rid in runs["S0"]:
        _s0_run(raw, rid)
    for rid in runs["S1"] + runs["S4"]:
        _write_run(raw, rid, [_step(i, "ACTION4") for i in range(1, 4)],
                   [{"compaction": 1, "before_step": 3, "summary": "ACTION4 ACTION4"}])
    return _r14(tmp, runs), raw


def test_read_counts(tmp_path):
    r14, raw = _full(tmp_path)
    out = rs.build(r14, raw, _read_file(tmp_path, S1_READ))
    p = out["summaries_read"]["pooled"]
    assert p["n"] == 3 and p["record"] == {"A": 1, "B": 0, "C": 1, "D": 1}
    assert p["newest"] == {"done": 1, "plan": 1, "ambiguous": 1}
    assert p["record_n_log_max"] == {"A": 2, "B": None, "C": 2, "D": 2}
    assert p["n_log_over_8"] == 0 and p["n_log_over_8_A_or_B"] == 0
    assert out["summaries_read"]["per_run"]["B-S1-2"]["record"]["C"] == 1
    assert "### Read by meaning" in rs.render_md(out)


@pytest.mark.parametrize("rows,match", [
    (S1_READ[:2], "1 missing, 0 extra"),
    (S1_READ + [{"run_id": "C-S4-1", "compaction": 1, "record": "A", "newest": "done"}],
     "0 missing, 1 extra"),
    (S1_READ + S1_READ[:1], "coded twice"),
    ([{**S1_READ[0], "record": "E"}] + S1_READ[1:], "unknown code"),
])
def test_read_file_must_code_exactly_the_s1_summaries(tmp_path, rows, match):
    r14, raw = _full(tmp_path)
    with pytest.raises(rs.Refused, match=match):
        rs.build(r14, raw, _read_file(tmp_path, rows))


def test_build_reads_counted_runs_only_and_pools(tmp_path):
    r14, raw = _full(tmp_path)
    out = rs.build(r14, raw)
    assert out["counted_runs"]["S0"] == ["A-S0-1", "A-S0-2", "A-S0-3"]
    assert out["summaries"]["s1_pooled"]["n_summaries"] == 3
    assert out["summaries"]["s1_pooled"]["n_full_log"] == 3
    assert out["s0_window"]["pooled"]["n_calls"] == 12
    assert out["s0_window"]["per_run"]["A-S0-1"]["n_no_call"] == 1
    assert len(out["inputs"]["runs"]) == 7
    assert "X-S0-g50t-s2" not in out["inputs"]["runs"]
    md = rs.render_md(out)
    assert "S1 pooled: 3 summaries" in md and "S0 pooled: 12 calls" in md


def test_refusals(tmp_path):
    r14, raw = _full(tmp_path)
    (r14 / "summary.json").write_text(json.dumps({"status": "PROVISIONAL", "runs": []}),
                                      encoding="utf-8")
    with pytest.raises(rs.Refused, match="not FINAL"):
        rs.build(r14, raw)
    (tmp_path / "b").mkdir()
    r14b = _r14(tmp_path / "b", {"S0": ["A-S0-1"], "S1": [], "S4": []})
    with pytest.raises(rs.Refused, match="counted runs"):
        rs.build(r14b, raw)
    (tmp_path / "c").mkdir()
    r14c = _r14(tmp_path / "c", {"S0": ["A-S0-1", "A-S0-2", "Z"],
                                 "S1": ["B-S1-1", "B-S1-2", "B-S1-3"], "S4": ["C-S4-1"]})
    with pytest.raises(rs.Refused, match="no harness folder for Z"):
        rs.build(r14c, raw)


def test_step_numbering_gap_is_refused(tmp_path):
    _write_run(tmp_path, "R", [_step(1, "ACTION1"), _step(3, "ACTION1")])
    with pytest.raises(rs.Refused, match="numbered"):
        rs.load_run(tmp_path, "R")


def test_main_no_write_prints_and_writes_nothing(tmp_path, capsys, monkeypatch):
    r14, raw = _full(tmp_path)
    monkeypatch.setattr(rs, "REPO_ROOT", tmp_path)
    read = _read_file(tmp_path, S1_READ)
    assert rs.main(["--r14", str(r14), "--raw-root", str(raw), "--read", str(read),
                    "--no-write"]) == 0
    assert "S0 pooled" in capsys.readouterr().out
    assert not (tmp_path / "results").exists()


def test_percentages_are_rounded_once():
    assert rs._pct(rs._share(28, 54)) == "51.9%"   # 51.85...%, not 0.5185 -> 51.8%


def test_main_refusal_exits_2(tmp_path, capsys):
    assert rs.main(["--r14", str(tmp_path / "none"), "--raw-root", str(tmp_path),
                    "--no-write"]) == 2
    assert "refused" in capsys.readouterr().err

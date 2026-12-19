"""analysis.v2_arc_checks on fabricated run folders, logs and step files, and one test on the
committed outputs that skips when the raw ARC path folders are not on this machine.

The fabricated H4 output takes its scores from the committed one
(`results/arc_h4/20261012T174002Z/h4.json`), so that it prints the preprint's shares. Its run
names are replaced by the fabricated runs'."""

from __future__ import annotations

import copy
import json
import os
from fractions import Fraction
from pathlib import Path

import pytest

from analysis import checkpoint_c as cc
from analysis import v2_arc_checks as v2
from analysis.tests.test_arc_action_matched import _folder

GAMES = ("FT09", "SB26", "R11L", "CD82")
COMMITTED_H4 = v2.RESULTS / "arc_h4" / "20261012T174002Z"
GIT = {"git_commit": "0" * 40, "git_dirty": False}
MARKER = "REPLY-TEXT-MARKER"


# --- 1. unusable replies -------------------------------------------------------------------

def test_unusable_lines_match_the_whole_pattern():
    lines = [
        "2026-10-08 09:56:47,733 | WARNING | Could not parse action from response (attempt 1/4).",
        "2026-10-08 09:56:48,000 | WARNING | Unusable API response (attempt 2/4).",
        "x | WARNING | Unusable API response (attempt 12/40).",
        "2026-10-08 09:56:49,000 | WARNING | Unusable API response (attempt 1/4).\r\n",
        # these name a phrase but are not one unusable reply
        "2026-10-08 09:56:50,000 | INFO | Could not parse action from response (attempt 1/4).",
        "2026-10-08 09:56:50,000 | WARNING | Could not parse action from response (attempt 1/4)",
        "2026-10-08 09:56:50,000 | WARNING | Unusable API response (attempt 1/4). and more",
        "| WARNING | Unusable API response (attempt 1/4).",
        # neither phrase
        ("2026-10-08 09:56:51,000 | WARNING | Provider returned response status 'incomplete' "
         "(attempt 1/4); discarding provisional state."),
        "2026-10-08 09:56:52,000 | WARNING | Harness summary compaction failed",
        "2026-10-08 09:56:53,000 | INFO | Saved step 3 to recordings/step_003.json",
    ]
    assert v2.unusable(lines) == {"parse": 1, "api": 3, "unmatched_phrase_lines": 4}


def _row(config, counted, steps, bad, run_id=None):
    return {"run_id": run_id or f"{config}-{steps}-{counted}", "config": config,
            "counted": counted, "steps": steps, "unusable": bad, "parse": bad, "api": 0,
            "calls": steps + bad, "log_steps_agree": True, "unmatched_phrase_lines": 0}


def test_unusable_reading_pools_configs_apart_from_replaced_runs_and_checks_v1():
    rows = [_row("S0", True, 100, 1), _row("S0", True, 200, 2), _row("S0", False, 50, 5),
            _row("S1", True, 380, 10), _row("S1", True, 378, 12),
            _row("S2", True, 977, 17), _row("S4", True, 700, 0), _row("S4", True, 37, 0)]
    r = v2.unusable_reading(rows)
    s0 = r["per_config"]["S0"]
    assert (s0["n_runs"], s0["steps"], s0["unusable"], s0["calls"]) == (2, 300, 3, 303)
    assert s0["rate"] == round(3 / 303, 6)
    assert r["replaced_per_config"] == {"S0": {"runs": ["S0-50-False"], "n_runs": 1,
                                               "steps": 50, "unusable": 5, "parse": 5,
                                               "api": 0, "calls": 55,
                                               "rate": round(5 / 55, 6)}}
    assert r["per_config"]["S4"]["rate"] == 0.0
    assert r["v1"]["found"] == {"S1": 22, "S2": 17, "S4": 0, "S4 steps": 737}
    assert r["v1"]["reproduced"] is True
    rows[-1] = _row("S4", True, 36, 0)
    r = v2.unusable_reading(rows)
    assert r["v1"]["each"] == {"S1": True, "S2": True, "S4": True, "S4 steps": False}
    assert r["v1"]["reproduced"] is False
    assert v2.pool([])["rate"] is None


# --- 2. visible reasoning ------------------------------------------------------------------

@pytest.mark.parametrize("reply, fmt", [
    ("thought\nLet me look", True), ("  \n\tthought\r\nx", True), ("thought\rx", True),
    ("thought", True), ("   thought", True),
    ("Thought\nx", False), ("thoughts\nx", False), ("thought: x", False), ("thought x", False),
    ("Context:\nthought\n", False), ("", False), (None, False), (["thought\n"], False),
])
def test_reasoning_format(reply, fmt):
    assert v2.is_reasoning_format(reply) is fmt


@pytest.mark.parametrize("step, none", [
    ({}, True), ({"usage": None}, True), ({"usage": {}}, True),
    ({"usage": {"reasoning_tokens": None}}, True), ({"usage": {"reasoning_tokens": 0}}, True),
    ({"usage": {"reasoning_tokens": 5}}, False),
])
def test_no_reasoning_tokens(step, none):
    assert v2.no_reasoning_tokens(step) is none


class _Run:
    def __init__(self, run_id="r", game="R11L", config="S0", counted=True):
        self.run_id, self.game, self.config, self.counted = run_id, game, config, counted


def _step(n, reply, tokens):
    return {"step": n, "assistant_response": reply, "usage": {"reasoning_tokens": tokens}}


def test_reasoning_row_counts_from_the_first_reasoning_format_step():
    steps = [_step(1, "Context: a", 10), _step(2, "thought\nx", 10), _step(3, "plan", 0),
             _step(4, None, 0), _step(5, "thought\ny", 0), _step(6, "thought", None),
             _step(7, "act", 3)]
    r = v2.reasoning_row(_Run(), steps)
    assert r["steps"] == 7 and r["last_step"] == 7 and r["null_replies"] == 1
    assert r["reasoning_format"] == 3
    assert (r["first_reasoning_format_step"], r["last_reasoning_format_step"]) == (2, 6)
    assert (r["steps_from_first"], r["reasoning_format_from_first"]) == (6, 3)
    assert (r["no_reasoning_tokens"], r["no_reasoning_tokens_from_first"]) == (4, 4)
    assert r["reasoning_format_without_reasoning_tokens"] == 2
    none = v2.reasoning_row(_Run(), [_step(1, "a", 0), _step(2, "b", 4)])
    assert none["first_reasoning_format_step"] is None and none["steps_from_first"] == 0
    assert (none["no_reasoning_tokens"], none["no_reasoning_tokens_from_first"]) == (1, 0)


def test_reasoning_reading_needs_one_counted_r11l_s0_run():
    rows = [v2.reasoning_row(_Run("a", "R11L", "S0"), [_step(1, "thought\n", 0)]),
            v2.reasoning_row(_Run("b", "R11L", "S2"), [_step(1, "thought\n", 0)]),
            v2.reasoning_row(_Run("c", "FT09", "S0"), [_step(1, "x", 0)]),
            v2.reasoning_row(_Run("d", "R11L", "S0", counted=False), [_step(1, "x", 0)])]
    r = v2.reasoning_reading(rows)
    assert r["r11l_s0"]["run_id"] == "a"
    assert [x["run_id"] for x in r["other_counted"]] == ["b", "c"]
    assert r["other_counted_all_zero"] is False and r["other_counted_nonzero"] == ["b"]
    assert [x["run_id"] for x in r["replaced"]] == ["d"]
    with pytest.raises(cc.Refusal):
        v2.reasoning_reading(rows[1:])


# --- 3. R11L's part in sigma_loss ----------------------------------------------------------

def _h4_hand(g=25.0, loo_g=88 / 3):
    # S4 - S0 per game: 40, 40, 12, 8 (sum 100, G = 25). S1 - S0: 20, 40, 8, 4 (sum 72).
    rhae = {"FT09": (0.0, 20.0, 20.0, 40.0), "SB26": (0.0, 40.0, 40.0, 40.0),
            "R11L": (8.0, 16.0, 16.0, 20.0), "CD82": (0.0, 4.0, 4.0, 8.0)}
    per_game = [{"game": k, "rhae": dict(zip(v2.CONFIGS, v, strict=True))}
                for k, v in rhae.items()]
    return {"primary": {"per_game": per_game, "G": g, "shares": {"sigma_loss": 0.72},
                        "leave_one_out": [{"left_out": "FT09", "G": 20.0},
                                          {"left_out": "R11L", "G": loo_g}]}}


def test_loss_share_against_a_hand_worked_case():
    s = v2.loss_share(_h4_hand())
    assert s["G"] == 25.0 and s["sigma_loss"] == 0.72
    assert s["terms"] == {"FT09": 0.2, "SB26": 0.4, "R11L": 0.08, "CD82": 0.04}
    assert s["r11l_term"] == 0.08 and s["r11l_rhae"] == {"S0": 8.0, "S1": 16.0}
    assert s["sigma_loss_without_r11l_term"] == pytest.approx(0.64, abs=1e-15)
    # the other three: S1 - S0 sums to 64, S4 - S0 to 88, so G' = 88/3 and sigma = 8/11
    assert s["G_r11l_left_out"] == float(Fraction(88, 3))
    assert s["sigma_loss_r11l_left_out"] == float(Fraction(8, 11))
    assert all(s["checks"].values())
    bad = v2.loss_share(_h4_hand(g=25.5, loo_g=29.0))["checks"]
    assert bad == {"G": False, "sigma_loss": True, "terms_sum": True, "G_left_out": False}


# --- the H4 output -------------------------------------------------------------------------

def _committed_h4() -> dict:
    return json.loads((COMMITTED_H4 / "h4.json").read_text(encoding="utf-8"))


def test_h4_matches_only_the_preprints_output():
    h = _committed_h4()
    assert v2.h4_matches(h)
    for change in ({"status": cc.PROVISIONAL}, {"with_s1": False}):
        assert not v2.h4_matches({**h, **change})
    other = copy.deepcopy(h)
    other["primary"]["shares"]["sigma_notes"] = -0.4256
    assert not v2.h4_matches(other)
    other["primary"]["shares"]["sigma_notes"] = None
    assert not v2.h4_matches(other)
    other = copy.deepcopy(h)
    other["primary"]["G"] = 62.596
    assert not v2.h4_matches(other)


def test_committed_h4_reproduces_r11l_term():
    s = v2.loss_share(_committed_h4())
    assert all(s["checks"].values())
    p = _committed_h4()["primary"]
    r = {g["game"]: g["rhae"] for g in p["per_game"]}["R11L"]
    assert s["r11l_term"] == pytest.approx((r["S1"] - r["S0"]) / (4 * p["G"]), rel=1e-12)
    assert round(s["r11l_term"], 3) == 0.019
    assert round(s["sigma_loss_without_r11l_term"], 3) == 0.841
    assert round(s["sigma_loss_r11l_left_out"], 3) == 0.868
    assert round(s["G_r11l_left_out"], 2) == 80.84


def _write_h4(root: Path, name: str, h: dict) -> Path:
    d = root / "arc_h4" / name
    d.mkdir(parents=True)
    (d / "h4.json").write_text(json.dumps(h), encoding="utf-8")
    return d


def test_find_h4_needs_exactly_one_match(tmp_path):
    h = _committed_h4()
    with pytest.raises(cc.Refusal):
        v2.find_h4(tmp_path)
    _write_h4(tmp_path, "a", {**h, "status": cc.PROVISIONAL})
    want = _write_h4(tmp_path, "b", h)
    assert v2.find_h4(tmp_path) == want
    _write_h4(tmp_path, "c", h)
    with pytest.raises(cc.Refusal):
        v2.find_h4(tmp_path)


# --- the whole reading on fabricated folders -----------------------------------------------

class Fixture:
    """Fabricated arc_path folders, their raw harness files and an H4 output naming them.

    FT09 S0's original is replaced by its D19 re-run, and FT09 S2's original by an R7
    replacement. R11L S0 has reasoning-format replies from step 3 on, and R11L S2 has one."""

    def __init__(self, root: Path):
        self.root, self.raw = root, root / "raw"
        self.arc_path = root / cc.EXPERIMENT
        self.arc_path.mkdir(parents=True)
        self.runs: dict[tuple[str, str], str] = {}
        self.n = 0
        for g in GAMES:
            for c in v2.CONFIGS:
                if (g, c) == ("FT09", "S0"):
                    first = self.add(g, c, 1, steps=4, bad=2)
                    self.runs[(g, c)] = self.add(g, c, 101, steps=5, bad=1, rerun_of=first)
                elif (g, c) == ("FT09", "S2"):
                    first = self.add(g, c, 1, steps=3, bad=0)
                    self.runs[(g, c)] = self.add(g, c, 201, steps=6, bad=3,
                                                 meta_extra={"r7_replaces": first})
                elif (g, c) == ("R11L", "S0"):
                    self.runs[(g, c)] = self.add(g, c, 1, steps=6, bad=1, thought_from=3)
                elif (g, c) == ("R11L", "S2"):
                    self.runs[(g, c)] = self.add(g, c, 1, steps=4, bad=0, thought_at=(2,))
                else:
                    self.runs[(g, c)] = self.add(g, c, 1, steps=3, bad=1 if c == "S1" else 0)
        h = _committed_h4()
        h["primary"]["runs"] = {g: {c: self.runs[(g, c)] for c in v2.CONFIGS} for g in GAMES}
        self.h4 = _write_h4(root, "20261012T174002Z", h)

    def add(self, game, config, seed, *, steps, bad, rerun_of=None, meta_extra=None,
            thought_from=None, thought_at=()):
        self.n += 1
        run_id = f"202610{self.n:02d}T000000Z-{config}-{game.lower()}-s{seed}"
        _folder(self.arc_path, run_id, config=config, game=game.lower(), seed=seed,
                rerun_of=rerun_of, meta_extra=meta_extra)
        raw = self.raw / cc.EXPERIMENT / run_id
        (raw / "harness").mkdir(parents=True)
        log = ["2026-10-01 00:00:00,000 | INFO | Created new scorecard: x"]
        for n in range(1, steps + 1):
            if n == 2:
                log += ["2026-10-01 00:00:01,000 | WARNING | Could not parse action from "
                        f"response (attempt {i}/4)." for i in range(1, bad + 1)]
            thought = n in thought_at or (thought_from is not None and n >= thought_from)
            reply = (f"thought\n{MARKER} {n}" if thought else f"{MARKER} {n}\nACTION1")
            step = {"step": n, "assistant_response": reply,
                    "usage": {"reasoning_tokens": 0 if thought else 50}}
            (raw / "harness" / f"step_{n:03d}.json").write_text(json.dumps(step),
                                                                encoding="utf-8")
            log.append(f"2026-10-01 00:00:02,000 | INFO | Saved step {n} to "
                       f"recordings/step_{n:03d}.json")
        (raw / "harness" / "compaction_001.json").write_text(json.dumps({"before_step": 2}),
                                                             encoding="utf-8")
        (raw / "harness" / "diagnostic_step_2_1.json").write_text(json.dumps({"x": MARKER}),
                                                                  encoding="utf-8")
        (raw / "harness.log").write_text("\n".join(log) + "\n", encoding="utf-8")
        return run_id


def test_compute_on_fabricated_folders(tmp_path):
    f = Fixture(tmp_path)
    o = v2.compute(tmp_path, f.raw, None, "2026-12-18T00:00:00+00:00", GIT)
    assert o["path_games"] == list(GAMES)
    assert o["inputs"]["h4_output"].endswith("arc_h4/20261012T174002Z")
    assert sorted(o["replaced_runs"]) == sorted(
        r for r in o["inputs"]["runs"] if r not in {x for x in f.runs.values()})
    assert len(o["replaced_runs"]) == 2 and len(o["inputs"]["runs"]) == 18
    u = o["unusable"]
    # S0: FT09's re-run 5 steps and 1, SB26 3 and 0, R11L 6 and 1, CD82 3 and 0
    assert (u["per_config"]["S0"]["steps"], u["per_config"]["S0"]["unusable"]) == (17, 2)
    assert u["per_config"]["S0"]["calls"] == 19
    assert (u["per_config"]["S1"]["steps"], u["per_config"]["S1"]["unusable"]) == (12, 4)
    assert (u["per_config"]["S2"]["steps"], u["per_config"]["S2"]["unusable"]) == (16, 3)
    assert u["replaced_per_config"]["S0"]["unusable"] == 2
    assert u["replaced_per_config"]["S2"]["steps"] == 3
    assert u["checks"] == {"log_steps_agree": True, "unmatched_phrase_lines": 0}
    assert u["v1"]["reproduced"] is False
    v = o["reasoning"]
    t = v["r11l_s0"]
    assert (t["steps"], t["reasoning_format"], t["first_reasoning_format_step"]) == (6, 4, 3)
    assert (t["steps_from_first"], t["no_reasoning_tokens_from_first"]) == (4, 4)
    assert v["other_counted_nonzero"] == [f.runs[("R11L", "S2")]]
    assert len(v["other_counted"]) == 15 and len(v["replaced"]) == 2
    assert all(o["loss_share"]["checks"].values())


def test_compute_refuses(tmp_path):
    f = Fixture(tmp_path)
    args = (tmp_path, f.raw, None, "t", GIT)
    rid = f.runs[("SB26", "S4")]
    log = f.raw / cc.EXPERIMENT / rid / "harness.log"
    log.rename(log.with_suffix(".bak"))
    with pytest.raises(cc.Refusal, match="harness.log"):
        v2.compute(*args)
    log.with_suffix(".bak").rename(log)
    step = f.raw / cc.EXPERIMENT / rid / "harness" / "step_002.json"
    kept = step.read_text(encoding="utf-8")
    step.write_text(json.dumps({**json.loads(kept), "step": 9}), encoding="utf-8")
    with pytest.raises(cc.Refusal, match="numbered"):
        v2.compute(*args)
    step.write_text(kept, encoding="utf-8")
    v2.compute(*args)
    h = json.loads((f.h4 / "h4.json").read_text(encoding="utf-8"))
    h["primary"]["runs"]["FT09"]["S0"] = "20261099T000000Z-S0-ft09-s1"
    (f.h4 / "h4.json").write_text(json.dumps(h), encoding="utf-8")
    with pytest.raises(cc.Refusal, match="not the runs the H4 output used"):
        v2.compute(*args)


def test_main_writes_counts_and_never_a_reply(tmp_path):
    f = Fixture(tmp_path)
    out = tmp_path / "out"
    assert v2.main(["--results-root", str(tmp_path), "--raw-root", str(f.raw),
                    "--out-dir", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == sorted(v2.OUTPUTS)
    for name in v2.OUTPUTS:
        text = (out / name).read_text(encoding="utf-8")
        assert MARKER not in text and "ACTION1" not in text
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["experiment"] == v2.EXPERIMENT and meta["paid_calls"] == 0
    assert meta["cost_usd"] == 0.0 and len(meta["runs"]) == 18
    for name in v2.OUTPUTS:
        text = (out / name).read_text(encoding="utf-8")
        assert tmp_path.as_posix() not in text and json.dumps(str(tmp_path))[1:-1] not in text
    assert v2.main(["--results-root", str(tmp_path), "--raw-root", str(tmp_path / "none"),
                    "--no-write"]) == 2


# --- the committed outputs -----------------------------------------------------------------

RAW = Path(os.environ.get("PERSISTGYM_RAW_DIR") or v2.RESULTS / "raw")


@pytest.mark.skipif(not (RAW / cc.EXPERIMENT).is_dir(),
                    reason="the raw ARC path folders are not on this machine")
def test_committed_outputs():
    o = v2.compute(v2.RESULTS, RAW, None, "t", GIT)
    u = o["unusable"]
    assert u["v1"]["reproduced"] is True
    assert {c: (u["per_config"][c]["unusable"], u["per_config"][c]["calls"])
            for c in v2.CONFIGS} == {"S0": (21, 1073), "S1": (22, 780), "S2": (17, 994),
                                     "S4": (0, 737)}
    assert u["checks"] == {"log_steps_agree": True, "unmatched_phrase_lines": 0}
    t = o["reasoning"]["r11l_s0"]
    assert t["run_id"] == "20261008T134155Z-S0-r11l-s1"
    assert (t["steps"], t["reasoning_format"]) == (365, 326)
    assert (t["first_reasoning_format_step"], t["last_reasoning_format_step"]) == (36, 365)
    assert (t["steps_from_first"], t["reasoning_format_from_first"]) == (330, 326)
    assert (t["no_reasoning_tokens"], t["no_reasoning_tokens_from_first"]) == (329, 329)
    assert o["reasoning"]["other_counted_nonzero"] == ["20261010T103451Z-S2-r11l-s101"]
    s = o["loss_share"]
    assert all(s["checks"].values()) and round(s["r11l_term"], 3) == 0.019

"""Tests of arc/realplay/repeats.py (``arc/realplay/REPEATS.md``) on small fabricated recordings.

The definition tests build lines by hand: 64 x 64 frames whose play area carries a marker, so a
screen is named by an integer. The pipeline test writes a small cache to tmp, with runs from
``test_context.simulate`` (a simulated Standard harness whose token counts D10 recovers exactly)
whose frames are then edited to make no-op tries and returns. Frame edits keep every grid's shape
and digit count, so the D10 inputs are unchanged.
"""

from __future__ import annotations

import copy
import csv
import json
from fractions import Fraction

import numpy as np
import pytest

from arc.realplay import context
from arc.realplay import repeats as R
from arc.realplay.tests.test_context import LIMIT, simulate

CLEAN_GIT = {"git_commit": "0" * 40, "git_dirty": False, "git_dirty_paths": 0}
DIRTY_GIT = {"git_commit": "0" * 40, "git_dirty": True, "git_dirty_paths": 3}
META = json.dumps({"output": "Trying it.\nACTION1", "usage": {"input_tokens": 10}})


def frame(screen: int, *, edge: int = 0, at_row: int = 10) -> list[list[int]]:
    """A 64 x 64 frame: ``screen`` in the play area (row ``at_row``), ``edge`` in row 0."""
    g = [[0] * 64 for _ in range(64)]
    g[at_row][5] = screen
    g[0][0] = edge
    return g


def ln(action: str = "ACTION1", screen: int = 0, *, level: int = 0, state: str = "NOT_FINISHED",
       meta: bool = True, frames: list | None = None, xy: tuple[int, int] | None = None) -> dict:
    ai = {"id": action, "data": {"x": xy[0], "y": xy[1]} if xy else {},
          "reasoning": META if meta else None}
    return {"data": {"state": state, "levels_completed": level, "available_actions": [1, 2, 6],
                     "frame": frames if frames is not None else [frame(screen)],
                     "action_input": ai}}


def start(screen: int = 0) -> dict:
    return ln("RESET", screen, meta=False)


def run_of(lines: list[dict], game: str = "g1", guid: str = "r1",
           config: str = "cfg") -> R.RunLines:
    return R.RunLines.from_lines(lines, game, guid, config)


def row(game: str, margin: int, repeated: bool, *, screen: int = 0, action: str = "ACTION1",
        guid: str = "r1", config: str = "cfg", line: int = 10) -> R.Row:
    return R.Row(game, guid, config, 0, screen, f"s{screen}", action, line, 5, 3, margin,
                 repeated)


# ── Definitions ───────────────────────────────────────────────────────────────


def test_calls():
    lines = [start(1), ln("ACTION1", 2),                     # 1: call
             ln("RESET", 1),                                 # 2: a model RESET, not a call
             ln("ACTION2", 3, state="GAME_OVER"),            # 3: call
             ln("RESET", 1, meta=False),                     # 4: forced RESET, no metadata
             ln("ACTION1", 2, meta=False),                   # 5: no metadata
             ln("ACTION1", 2, state="WIN"),                  # 6: call
             ln("ACTION1", 2)]                               # 7: after WIN, not a call
    run = run_of(lines)
    assert [i for i in range(len(lines)) if R.is_call(run, i)] == [1, 3, 6]
    assert R.events(run).calls == [1, 3, 6]


def test_screen_is_rows_2_to_61_of_the_last_frame():
    base = frame(4)
    edge = copy.deepcopy(base)
    for r in (0, 1, 62, 63):
        edge[r][7] = 9                     # outside the screen
    inner_top, inner_bottom = copy.deepcopy(base), copy.deepcopy(base)
    inner_top[2][7] = 9
    inner_bottom[61][7] = 9
    run = run_of([start(), ln(frames=[base]), ln(frames=[edge]), ln(frames=[inner_top]),
                  ln(frames=[inner_bottom]), ln(frames=[inner_top, base]), ln(frames=[])])
    s = run.screen
    assert s[1] == s[2] == s[5]           # rows 0, 1, 62, 63 ignored, the last frame counts
    assert len({s[1], s[3], s[4]}) == 3   # rows 2 and 61 count
    assert s[6] is None                   # RP-a: no frame, no screen
    assert R.screen_text(base) == json.dumps(base[2:62], separators=(",", ":"))
    assert all(len(h) == R.SCREEN_ID_HEX for h in run.screen_hash)


def test_action_keeps_click_coordinates():
    lines = [start(1), ln("ACTION6", 1, xy=(40, 33)),        # 1: no-op try of (40,33)
             ln("ACTION1", 2), ln("ACTION1", 1),             # away and back
             ln("ACTION6", 3, xy=(40, 34)),                  # 4: return, other click
             ln("ACTION1", 1), ln("ACTION6", 4, xy=(40, 33))]  # 6: return, same click
    run = run_of(lines)
    assert run.action[1] == "ACTION6(40,33)" != run.action[4]
    ev = R.events(run)
    assert ev.returns[4] == {"ACTION6(40,33)": 1}
    assert ev.returns[6] == {"ACTION6(40,33)": 1}
    rc = R.count_run(run, {i: i for i in ev.calls})
    rep = {(r.line, r.action): r.repeated for r in rc.rows}
    assert rep == {(4, "ACTION6(40,33)"): False, (6, "ACTION6(40,33)"): True}


def test_noop_tries_and_animation():
    lines = [start(1),
             ln("ACTION1", frames=[frame(7), frame(8), frame(1)]),   # 1: animation, back on 1
             ln("ACTION2", 2),                                        # 2: moves
             ln("ACTION3", 2, level=1),                               # 3: same screen, level up
             ln("ACTION4", 2, level=1, state="GAME_OVER"),            # 4: same screen, ends
             ln("RESET", 2, level=1, meta=False),                     # 5: forced RESET
             ln("ACTION1", 2, level=1, frames=[frame(2, edge=5)])]    # 6: edge rows only
    run = run_of(lines)
    assert R.events(run).tries == [1, 6]


def test_return_across_a_reset_and_the_latest_try():
    lines = [start(1),
             ln("ACTION1", 1),                    # 1: try A1 on (0, 1)
             ln("ACTION2", 1),                    # 2: try A2, return (A1 at 1)
             ln("ACTION1", 1),                    # 3: try A1 again, return (A1 at 1, A2 at 2)
             ln("ACTION3", 5, state="GAME_OVER"),  # 4: return, moves, game over
             ln("RESET", 1, meta=False),          # 5: forced RESET back to screen 1
             ln("ACTION1", 6),                    # 6: return after the reset
             ln("ACTION1", 1, level=1)]           # 7: screen 6, nothing known there
    ev = R.events(run_of(lines))
    assert ev.tries == [1, 2, 3]
    assert ev.returns == {2: {"ACTION1": 1}, 3: {"ACTION1": 1, "ACTION2": 2},
                          4: {"ACTION1": 3, "ACTION2": 2}, 6: {"ACTION1": 3, "ACTION2": 2}}


def test_level_is_part_of_the_key():
    lines = [start(1), ln("ACTION1", 1),          # try on (0, 1)
             ln("ACTION2", 1, level=1),           # level up, same screen
             ln("ACTION1", 1, level=1)]           # 3: observation (1, 1): nothing known
    ev = R.events(run_of(lines))
    assert 3 not in ev.returns and ev.returns == {2: {"ACTION1": 1}}


def test_distance_1_left_out_and_margins():
    lines = [start(1), ln("ACTION1", 1), ln("ACTION2", 1)] + [ln("ACTION3", 2 + j)
                                                           for j in range(6)]
    lines += [ln("ACTION4", 1), ln("ACTION1", 9)]   # line 9 back on 1, line 10 repeats A1
    run = run_of(lines)
    ev = R.events(run)
    assert ev.returns[2] == {"ACTION1": 1} and ev.returns[10] == {"ACTION1": 1, "ACTION2": 2}
    for k, want in ((1, -9), (5, -5), (6, -4), (7, -3), (9, -1), (10, 0)):
        assert R.margin_of(10, k, 1) == want
        rc = R.count_run(run, {2: 2, 10: k})
        got = {r.action: r for r in rc.rows}
        assert got["ACTION1"].margin == want and got["ACTION1"].distance == 9
        assert got["ACTION1"].repeated and not got["ACTION2"].repeated
        assert got["ACTION2"].margin == want + 1 and got["ACTION2"].distance == 8
        assert rc.counts["pairs_distance_1"] == 1         # line 2: A1 at distance 1 (R2)
        assert all(r.line == 10 for r in rc.rows)
    assert [R.side_of(m) for m in range(-5, 5)] == [
        None, None, R.SIDE_DROPPED, R.SIDE_DROPPED, R.SIDE_DROPPED,       # -5 .. -1
        R.SIDE_IN_VIEW, R.SIDE_IN_VIEW, R.SIDE_IN_VIEW, None, None]       # 0 .. 4
    # the try's resulting line in view but its observation dropped: m = -1, dropped
    assert R.margin_of(i=10, k=9, t_a=1) == -1 and R.side_of(-1) == R.SIDE_DROPPED


def test_unmeasured_returns_are_counted_apart_r1():
    lines = [start(1), ln("ACTION1", 1), ln("ACTION2", 2), ln("ACTION3", 1), ln("ACTION1", 3)]
    run = run_of(lines)
    rc = R.count_run(run, {1: 1, 2: 2, 3: 3, 4: None})
    assert rc.rows == []
    c = rc.counts
    assert c["returns"] == 2 and c["returns_not_measured"] == 1 and c["returns_measured"] == 1
    assert c["pairs_distance_1"] == 1                    # line 2, measured, distance 1
    assert c["pairs_not_measured_d2"] == 1 and c["calls_not_measured"] == 1
    assert c["calls"] == 4 and c["calls_measured"] == 3
    rc = R.count_run(run, {4: 4})            # absent from k_of: not measured either
    assert rc.counts["calls_not_measured"] == 3 and len(rc.rows) == 1


def test_h5_numerator_and_unmeasured_calls_apart():
    lines = [start(1),
             ln("ACTION1", 1),     # 1: try A1
             ln("ACTION2", 1),     # 2: try A2, return, not a repeat call
             ln("ACTION1", 1),     # 3: repeat A1 (t 1), k 1: dropped
             ln("ACTION3", 2),     # 4: moves
             ln("ACTION4", 1),     # 5: back, observation of line 4 is screen 2
             ln("ACTION1", 1),     # 6: repeat A1 (t 3), not measured
             ln("ACTION1", 1),     # 7: repeat A1 (t 6, distance 1), k 1: dropped
             ln("ACTION2", 1)]     # 8: repeat A2 (t 2), k 8: in view
    k_of = {1: 1, 2: 2, 3: 1, 4: 4, 5: 5, 6: None, 7: 1, 8: 8}
    c = R.count_run(run_of(lines), k_of).counts
    assert c["calls"] == 8 and c["calls_not_measured"] == 1
    assert c["h5_numerator"] == 2                       # lines 3 and 7
    assert c["h5_repeat_calls"] == 4 and c["h5_repeat_calls_in_view"] == 1
    assert c["h5_repeat_calls_not_measured"] == 1
    s = R.summarize([R.count_run(run_of(lines), k_of)], _cache())
    assert s["h5"]["share"] == pytest.approx(2 / 8)
    assert s["h5"]["calls"] == 8 and s["h5"]["calls_not_measured"] == 1


def _cache() -> dict:
    return {"recordings_in_cache": 1, "n_adapter": 0, "n_unknown": 0, "fits_brief": {}}


# ── H1 to H4 on rows ─────────────────────────────────────────────────────────


def hand_rows() -> list[R.Row]:
    """G1: stratum s0 2 dropped (1 repeat) vs 2 in view (0), s1 1 (1) vs 3 (1).
    G2: s0 1 (0) vs 1 (1). G3: dropped rows only. Plus rows at other margins."""
    return [row("G1", -1, True), row("G1", -2, False), row("G1", 0, False), row("G1", 2, False),
            row("G1", -3, True, screen=1), row("G1", 0, True, screen=1),
            row("G1", 1, False, screen=1), row("G1", 1, False, screen=1),
            row("G2", -1, False), row("G2", 0, True),
            row("G3", -1, True), row("G3", -2, True),
            row("G1", 3, True), row("G1", -4, True), row("G2", 7, False)]


def test_h1_rates():
    h1 = R.rates(hand_rows())
    assert h1[R.SIDE_DROPPED] == {"rows": 6, "repeats": 4, "rate": 4 / 6}
    assert h1[R.SIDE_IN_VIEW] == {"rows": 6, "repeats": 2, "rate": 2 / 6}


def test_mantel_haenszel_against_a_hand_worked_case():
    terms = R.game_terms(hand_rows())
    assert sorted(terms) == ["G1", "G2"]                 # G3 has no stratum on both sides
    # s0: w = 2*2/4 = 1, p1 - p0 = 1/2 - 0. s1: w = 1*3/4, p1 - p0 = 1 - 1/3.
    assert terms["G1"]["weight"] == Fraction(7, 4)
    assert terms["G1"]["term"] == 1 * Fraction(1, 2) + Fraction(3, 4) * Fraction(2, 3)
    assert terms["G2"] == {"term": Fraction(-1, 2), "weight": Fraction(1, 2), "n_strata": 1,
                           "n_rows": 2}
    est = R.mh_estimate(terms)
    assert est == Fraction(1, 2) / Fraction(9, 4) == Fraction(2, 9)
    h2 = R.h2(hand_rows())
    assert h2["estimate_pp"] == pytest.approx(200 / 9)
    assert h2["n_games"] == 2 and h2["games"] == ["G1", "G2"] and h2["n_strata"] == 3
    assert h2["n_rows_in_strata"] == 10


def test_bootstrap_is_deterministic_and_resamples_the_paired_games():
    terms = R.game_terms(hand_rows())
    a, b = R.bootstrap(terms), R.bootstrap(terms)
    assert a == b and a["games"] == ["G1", "G2"] and a["n_games"] == 2
    t = np.array([1.0, -0.5])
    w = np.array([1.75, 0.5])
    idx = np.random.default_rng(R.SEED).integers(0, 2, size=(R.RESAMPLES, 2))
    est = t[idx].sum(axis=1) / w[idx].sum(axis=1) * 100
    assert a["ci95_pp"] == pytest.approx(list(np.percentile(est, [2.5, 97.5])))
    one = R.bootstrap({"G1": terms["G1"]})
    assert one["ci95_pp"] == pytest.approx([100 * 1 / 1.75] * 2)
    assert R.bootstrap({})["ci95_pp"] is None


def test_h3_signs():
    rows = hand_rows() + [row("G4", -1, True), row("G4", -2, False), row("G4", 0, True),
                          row("G4", 1, False)]       # p1 = p0: exactly 0
    h3 = R.h3(rows)
    assert (h3["above_0"], h3["below_0"], h3["exactly_0"]) == (1, 1, 1)
    assert h3["per_game"]["G1"]["estimate_pp"] == pytest.approx(100 * 1 / 1.75)
    assert h3["per_game"]["G2"]["estimate_pp"] == pytest.approx(-100)
    assert h3["per_game"]["G4"]["estimate_pp"] == 0
    assert h3["per_game"]["G1"][R.SIDE_DROPPED] == {"rows": 3, "repeats": 2, "rate": 2 / 3}


def test_h4_cut_and_tie_rule():
    reps = {"A": 5, "B": 3, "C": 3, "F": 2, "E": 2, "D": 2, "G": 1, "H": 0}
    rows = []
    for g, n in reps.items():
        rows += [row(g, -1, True, line=j) for j in range(n)]
        rows += [row(g, -2, False), row(g, 0, False)]
    assert R.heaviest_games(rows) == [("A", 5), ("B", 3), ("C", 3), ("D", 2), ("E", 2)]
    h4 = R.h4(rows)
    assert [g["game_id"] for g in h4["removed"]] == ["A", "B", "C", "D", "E"]
    rest = [r for r in rows if r.game_id in {"F", "G", "H"}]
    assert h4["h1"] == R.rates(rest)
    assert h4["h2"] == R.h2(rest)          # a new generator with the same seed
    assert h4["h2"]["games"] == ["F", "G", "H"]


def test_h6_per_configuration():
    rows = [row("G1", -1, True, config="a"), row("G1", 0, False, config="a"),
            row("G2", -2, False, config="b")]
    counts = {"a": {"runs": 1, "calls": 9, "calls_measured": 8, "rows": 2},
              "b": {"runs": 2, "calls": 4, "calls_measured": 4, "rows": 1}}
    h6 = R.h6(rows, counts)
    assert h6["a"][R.SIDE_DROPPED]["rate"] == 1.0 and h6["a"][R.SIDE_IN_VIEW]["rate"] == 0.0
    assert h6["b"][R.SIDE_DROPPED]["rows"] == 1 and h6["b"][R.SIDE_IN_VIEW]["rate"] is None
    assert h6["b"]["runs"] == 2


# ── The pipeline on a small cache ─────────────────────────────────────────────

SCREEN_COPIES = (6, 12, 20, 30)      # lines whose last frame becomes line 5's


def _edited_run(seed: int) -> tuple[list[dict], dict]:
    lines, true_k, _ = simulate(40, seed=seed)
    src = lines[5]["data"]["frame"][-1]
    for t in SCREEN_COPIES:
        lines[t]["data"]["frame"][-1] = copy.deepcopy(src)
    lines[21]["data"]["action_input"]["id"] = "ACTION2"       # a return that does not repeat
    return lines, true_k


@pytest.fixture
def cache(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    rec = raw / "arc_public" / "recordings"
    ses = raw / "arc_public" / "sessions"
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    runs = {}
    for n, seed in enumerate(range(10, 14)):
        lines, true_k = _edited_run(seed)
        game = "toy-0" if n < 3 else "toy-1"
        guid = f"{n:08d}-0000-4000-8000-000000000000"
        runs[guid] = (game, lines, true_k)
    adapter = ("toy-0", _edited_run(20)[0], {})
    for guid, (game, lines, _), config in (
            [(g, v, "cfg") for g, v in runs.items()]
            + [("99999999-0000-4000-8000-000000000000", adapter, "cfg-provider-adapter")]):
        (rec / game).mkdir(parents=True, exist_ok=True)
        ses.mkdir(parents=True, exist_ok=True)
        (rec / game / f"{guid}.ndjson").write_text(
            "".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        (ses / f"{guid}.json").write_text(json.dumps({"config": config}), encoding="utf-8")
    return {"raw": raw, "runs": runs, "out": tmp_path / "out"}


def test_pipeline_uses_route_a_d10_and_matches_count_run(cache):
    res = R.compute(cap=LIMIT, resamples=200, log=lambda *_: None)
    cov = res["summary"]["coverage"]
    assert cov["recordings_in_cache"] == 5 and cov["recordings_read"] == 4
    assert cov["recordings_provider_adapter_not_read"] == 1 and cov["games"] == 2
    fit = res["fits"]["cfg"]
    assert fit.ok and fit.unit == "chars"
    want = []
    for guid, (game, lines, true_k) in cache["runs"].items():
        run = context.run_calls_from_lines(lines, game, guid, "cfg", cap=LIMIT)
        for i, k in true_k.items():
            assert context.measured_steps(fit, run, i) == k     # D10 recovers the true window
        want += R.count_run(R.RunLines.from_lines(lines, game, guid, "cfg"), true_k).rows
    got = res["rows"]
    strip = [(r.game_id, r.guid, r.line, r.action, r.k, r.distance, r.margin, r.repeated,
              r.screen) for r in got]
    assert strip == sorted((r.game_id, r.guid, r.line, r.action, r.k, r.distance, r.margin,
                            r.repeated, r.screen) for r in want)
    assert {r.line for r in got} == {13, 21, 31}               # line 7 is at distance 1
    assert [r.repeated for r in got if r.line == 21] == [False] * 4
    for r in got:
        assert r.margin == (r.line - r.distance - 1) - (r.line - r.k)
    assert res["summary"]["rules"]["r2"]["pairs_distance_1_left_out"] == 4
    assert set(res["inputs"]) == (
        {f"arc_public/recordings/{g}/{u}.ndjson" for u, (g, _, _) in cache["runs"].items()}
        | {f"arc_public/sessions/{u}.json" for u in cache["runs"]}
        | {"arc_public/sessions/99999999-0000-4000-8000-000000000000.json"})


def _walk(obj, found: list) -> None:
    if isinstance(obj, dict):
        for v in obj.values():
            _walk(v, found)
    elif isinstance(obj, list):
        if obj and all(isinstance(x, list) for x in obj):
            found.append(obj)                                   # a grid-like nested list
        for v in obj:
            _walk(v, found)


def test_outputs_hold_no_screen_or_row(cache):
    out = R.run("t1", out_root=cache["out"], git=CLEAN_GIT, cap=LIMIT, resamples=200,
                log=lambda *_: None)
    d = cache["out"] / "results" / R.EXPERIMENT / "t1"
    rows_path = cache["out"] / "results" / "raw" / R.EXPERIMENT / "t1" / "rows.csv"
    assert sorted(p.name for p in d.iterdir()) == ["meta.json", "summary.json", "summary.md"]
    with rows_path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == out["meta"]["n_rows"] > 0 and list(rows[0]) == list(R.ROW_FIELDS)
    summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    assert summary == out["summary"]
    texts = {p.name: p.read_text(encoding="utf-8") for p in d.iterdir()}
    guids = {r["guid"] for r in rows}
    screens = {r["screen"] for r in rows}
    for name, text in texts.items():
        assert not any(s in text for s in screens), name          # no screen
        for r in rows:
            assert f"{r['guid']},{r['config']},{r['level']},{r['screen']}" not in text
        if name != "meta.json":
            assert not any(g in text for g in guids), name        # no run, so no row
    meta = json.loads(texts["meta.json"])
    found: list = []
    _walk(summary, found)
    _walk(meta, found)
    assert found == []                                          # no frame-like grid
    assert not any("cost" in k or "token" in k for k in meta)
    assert all(k.startswith("arc_public/") for k in meta["inputs_sha256"])
    assert meta["allow_dirty"] is False and meta["git_dirty"] is False
    assert meta["exit_reason"] == "completed" and meta["network_guard"]["blocked"] == 0
    md = texts["summary.md"]
    for head in ("## Coverage", "## H1.", "## H2.", "## H3.", "## H4.", "## H5.", "## H6.",
                 "## What it does not show"):
        assert head in md
    assert "; " not in md


def test_dirty_tree_existing_run_and_no_write(cache):
    kw = {"out_root": cache["out"], "cap": LIMIT, "resamples": 50, "log": lambda *_: None}
    with pytest.raises(R.Refused, match="dirty"):
        R.run("t2", git=DIRTY_GIT, **kw)
    assert not cache["out"].exists()
    out = R.run("t2", git=DIRTY_GIT, no_write=True, **kw)
    assert out["paths"] == {} and not cache["out"].exists()
    out = R.run("t2", git=DIRTY_GIT, allow_dirty=True, **kw)
    assert out["meta"]["allow_dirty"] is True and out["meta"]["git_dirty"] is True
    with pytest.raises(R.Refused, match="exist"):
        R.run("t2", git=CLEAN_GIT, **kw)
    with pytest.raises(R.Refused, match="run-id"):
        R.run("../x", git=CLEAN_GIT, **kw)


def test_summary_is_the_same_on_a_rerun(cache):
    kw = {"git": CLEAN_GIT, "cap": LIMIT, "resamples": 100, "log": lambda *_: None,
          "no_write": True}
    a, b = R.run("a", **kw), R.run("b", **kw)
    assert a["summary"] == b["summary"]
    assert R.summary_markdown(a["summary"]) == R.summary_markdown(b["summary"])


def test_edge_checks_by_margin_and_at_the_same_distance():
    """The rate at each margin, and in view against dropped matched on (game, distance)."""
    def row(game, distance, margin, repeated):
        return R.Row(game_id=game, guid="g", config="c", level=0, screen_id=0, screen="s",
                      action="ACTION1", line=10, k=5, distance=distance, margin=margin,
                      repeated=repeated)
    rows = [row("aaaa", 3, 1, False), row("aaaa", 3, 1, False), row("aaaa", 3, -1, True),
            row("aaaa", 3, -1, False), row("bbbb", 5, 0, False), row("bbbb", 5, -2, True),
            row("bbbb", 20, -9, True)]
    e = R.edge_checks(rows, resamples=200)
    assert e["by_margin"]["1"] == {"rows": 2, "repeats": 0, "rate": 0.0}
    assert e["by_margin"]["-1"]["repeats"] == 1 and e["by_margin"]["-6"]["rows"] == 0
    sd = e["same_distance"]
    assert sd["just_in_view"]["rows"] == 3 and sd["just_dropped"]["rows"] == 3   # 20 is out
    # (aaaa, 3): n1=2 r1=1, n0=2 r0=0, w=1, term 1/2. (bbbb, 5): n1=1 r1=1, n0=1 r0=0, w=1/2,
    # term 1/2. Estimate (1/2 + 1/2) / (1 + 1/2) = 2/3.
    assert sd["estimate_pp"] == pytest.approx(200 / 3)
    assert sd["n_games"] == 2 and sd["n_strata"] == 2

"""Tests for analysis/arc_run_options.py ($0): the costs, hours and tokens against the committed
files, the calendar worked by hand, and the odds against truths whose answer is known."""

from __future__ import annotations

import csv
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pytest

from analysis import arc_run_options as ao
from analysis import r16 as reading
from analysis import r16_forecast as rf
from arc import r16

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "results"
PUBLIC = RESULTS / "arc_public_ops" / "20261001T185155Z"
SMALL = {"chains": 60, "steps": 60, "reps": 1}
NEW = ["ar25", "vc33", "su15", "sp80", "tn36"]
S1_RUNS = {                             # October's counted S1 runs
    "ft09": "20261010T071105Z-S1-ft09-s1", "sb26": "20261010T005046Z-S1-sb26-s1",
    "cd82": "20261011T053855Z-S1-cd82-s101", "r11l": "20261011T205715Z-S1-r11l-s1"}


def _metas(name: str) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((RESULTS / name).glob("*/meta.json"))]


def _csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def small():
    return ao.options(**SMALL)


@pytest.fixture(scope="module")
def october():
    return rf.october_runs()


# --- the new games ---------------------------------------------------------------------------

def test_the_five_new_games_follow_from_the_rule(small):
    assert small["new_games"]["games"] == NEW
    assert small["new_games"]["held_out"] == ["vc33", "sp80", "tn36"]
    rows = {r["game"].lower(): r for r in _csv(PUBLIC / "eligibility.csv")}
    costs = [float(rows[g]["pa_cost_usd"]) for g in NEW]
    assert costs == sorted(costs)
    for g, r in rows.items():           # each cheaper game outside the five fails the rule
        if g not in NEW and float(r["pa_cost_usd"]) < costs[-1]:
            assert (g in rf.GAMES or float(r["gap"]) < 20
                    or r["std_ending"] == "ERROR_OR_CLOSED"), g


def test_the_rule_on_made_up_games():
    def row(game, gap, ending, cost):
        return {"game": game, "gap": gap, "std_ending": ending, "pa_cost_usd": cost}

    fit = [row(f"G{i}", "20", "TIME_BUDGET", str(10 - i)) for i in range(6)]
    out = [row("FT09", "80", "ACTION_BUDGET", "1"), row("X1", "19.9", "ACTION_BUDGET", "1"),
           row("X2", "80", "ERROR_OR_CLOSED", "1")]
    assert ao.choose_new_games([*fit, *out]) == ["g5", "g4", "g3", "g2", "g1"]
    with pytest.raises(ao.Refusal, match="only 4 games"):
        ao.choose_new_games([*fit[:4], *out])


def test_the_held_out_games_are_preregs():
    prereg = (REPO / "PREREG.md").read_text(encoding="utf-8")
    assert ao.prereg_roles(prereg) == {
        **dict.fromkeys(rf.GAMES, "path"), **dict.fromkeys(("sp80", "vc33", "tn36"), "held out")}
    ao.check_held_out(NEW, prereg)
    with pytest.raises(ao.Refusal, match="not all among"):
        ao.check_held_out(NEW[:4], prereg)
    with pytest.raises(ao.Refusal, match="other games than expected"):
        ao.check_held_out(NEW, prereg.replace("| VC33 | held out |", "| RE86 | held out |"))
    with pytest.raises(ao.Refusal, match="other games than expected"):
        ao.check_held_out(NEW, "")


# --- the sets, their cost and their hours ----------------------------------------------------

def test_the_sets(small):
    sets = {s.key: s for s in ao.run_sets(NEW)}
    assert {k: len(s.cells) for k, s in sets.items()} == {
        "A": 18, "A21": 21, "B": 24, "C": 18, "D": 18, "E": 18, "F": 5, "G": 3}
    assert {k: s.steps for k, s in sets.items()} == {
        "A": ["notes", "replay"], "A21": ["notes", "replay"], "B": ["loss", "notes", "replay"],
        "C": ["loss"], "D": ["loss", "notes"], "E": ["replay"], "F": [], "G": []}
    # A21 is R16's design, and A its first six passes.
    r16_cells = [(g, a) for g, a, _ in r16.ORDER]
    assert sorted(sets["A21"].cells) == sorted(r16_cells)
    assert sorted(sets["A"].cells) == sorted(r16_cells[:18])
    assert list(sets["G"].runs) == ["vc33", "sp80", "tn36"]
    assert {k: s["runs"] for k, s in small["sets"].items()} == {
        k: len(s.cells) for k, s in sets.items()}


def test_the_path_games_cost_what_r16s_forecast_says(small, october):
    for (g, c), x in rf.cell_costs(october).items():
        ours = small["per_run"][f"{g} {c}"]
        assert {k: ours[k] for k in x} == x
    share = rf.rerun_share(october)
    design = rf.design_cost(rf.cell_costs(october), share)
    a21 = small["sets"]["A21"]
    assert a21["usd"]["now"] == pytest.approx(design["total"]["usd"])
    assert a21["usd"]["now_with_reruns"] == pytest.approx(design["with_reruns"]["usd"])
    assert a21["hours"]["with_reruns"] == pytest.approx(design["with_reruns"]["hours"])


def test_the_standard_runs_are_the_counted_ones(small):
    metas = {m["run_id"]: m for m in _metas("arc_path")}
    s0 = {"ft09": metas["20261009T030646Z-S0-ft09-s101"],
          "cd82": metas["20261008T013832Z-S0-cd82-s1"]}
    added = 3 * sum(m["cost_usd"]["billed_est"] for m in s0.values())
    hours = 3 * sum(m["wall_clock_s"] for m in s0.values()) / 3600
    a, b = small["sets"]["A"], small["sets"]["B"]
    assert b["usd"]["now"] - a["usd"]["now"] == pytest.approx(added)
    assert b["hours"]["counted"] - a["hours"]["counted"] == pytest.approx(hours)


def test_every_cost_is_given_at_both_prices(small):
    share = small["rerun_share"]["usd"]
    assert share == pytest.approx(0.141, abs=0.001)
    for s in small["sets"].values():
        usd = s["usd"]
        assert usd["now_with_reruns"] == pytest.approx(usd["now"] * (1 + share))
        assert usd["from_2027"] == 2 * usd["now"]
        assert usd["from_2027_with_reruns"] == pytest.approx(2 * usd["now_with_reruns"])


def test_the_price_factor_is_the_one_in_the_background():
    text = (REPO / "docs" / "background.md").read_text(encoding="utf-8")
    assert ('| Gemini 3.8 Flash | $0.75 in / $3.75 out per M "through December 31, 2026", then '
            "$1.50 / $7.50; cached $0.075 (then $0.15).") in text
    assert {1.50 / 0.75, 7.50 / 3.75, 0.15 / 0.075} == {ao.PRICE_FACTOR_2027}


def test_s1_on_a_new_game_is_the_published_run_scaled(small):
    metas = {m["run_id"]: m for m in _metas("arc_path")}
    s1 = {g: metas[r] for g, r in S1_RUNS.items()}
    listed = {r["game"].lower(): float(r["pa_cost_usd"]) for r in _csv(PUBLIC / "eligibility.csv")}
    billed = {r["game"].lower(): float(r["S4"])
              for r in _csv(RESULTS / "cost_model" / "20261001T203318Z" / "optA_arc_run_costs.csv")
              if r["basis"] == "billed_standard"}
    hours = {r["game"].lower(): float(r["duration_h"]) for r in _csv(PUBLIC / "per_run.csv")
             if (r["effort"], r["harness"]) == ("high", "provider_adapter")}
    our_usd = sum(m["cost_usd"]["billed_est"] for m in s1.values())
    cost_ratio = our_usd / sum(billed[g] for g in s1)
    hours_ratio = sum(m["wall_clock_s"] / 3600 for m in s1.values()) / sum(hours[g] for g in s1)
    from_list = sum(billed.values()) / sum(listed[g] for g in billed)
    new = small["new_games"]
    assert cost_ratio == pytest.approx(1.285, abs=0.001)
    assert hours_ratio == pytest.approx(3.44, abs=0.005)
    assert from_list == pytest.approx(0.657, abs=0.001) and len(billed) == 7
    assert new["s1_over_published_adapter"]["usd"]["ratio"] == pytest.approx(cost_ratio)
    assert new["s1_over_published_adapter"]["hours"]["ratio"] == pytest.approx(hours_ratio)
    assert new["billed_over_list"] == pytest.approx(from_list)
    for g in NEW:
        x = small["per_run"][f"{g} S1"]
        base = billed[g] if g in billed else listed[g] * from_list
        assert x["usd"] == pytest.approx(base * cost_ratio)
        assert x["hours"] == pytest.approx(min(12, hours[g] * hours_ratio))
        cut = x["usd"] * x["hours"] / (hours[g] * hours_ratio)
        assert x["usd_cut_at_the_clock"] == pytest.approx(cut)
        assert new["published_adapter"][g]["billed_is_estimated_from_list"] == (
            g in ("ar25", "su15"))
        tokens = sum(m["tokens"]["input_tokens"] for m in s1.values()) * x["usd"] / our_usd
        assert x["input_tokens"] == pytest.approx(tokens)
    assert [g for g in NEW if small["per_run"][f"{g} S1"]["hours"] == 12] == [
        "su15", "sp80", "tn36"]
    cut = {k: (s["usd"]["now"], s["usd"]["now_cut_at_the_clock"]) for k, s in small["sets"].items()}
    assert all(now == pytest.approx(c) for k, (now, c) in cut.items() if k not in "FG")
    assert [round(c) for k, (_, c) in cut.items() if k in "FG"] == [185, 122]


def test_counted_runs_needs_one_run_per_cell():
    metas = _metas("arc_path")
    with pytest.raises(ao.Refusal, match="two counted runs"):
        ao.counted_runs([*metas, {**metas[0], "run_id": "again"}])
    with pytest.raises(ao.Refusal, match="not one per game and config"):
        ao.counted_runs(metas[1:])      # CD82 S4 is missing


# --- elapsed time ----------------------------------------------------------------------------

def test_streams_worked_by_hand():
    passes = [[1, 2], [5, 4], [6, 1], [3, 1]]       # 3, 9, 7 and 4 hours
    assert ao.streams(passes, 1) == [[5, 4, 6, 1, 3, 1, 1, 2]]
    # 9 | 7, then 4 to the second (11) and 3 to the first (12)
    assert ao.streams(passes, 2) == [[5, 4, 1, 2], [6, 1, 3, 1]]
    assert ao.streams(passes, 3) == [[5, 4], [6, 1], [3, 1, 1, 2]]
    assert ao.streams(passes[:1], 2) == [[1, 2], []]


def test_schedule_worked_by_hand():
    got = ao.schedule([[1, 2], [5, 4], [6, 1], [3, 1]], {"even": 1.0, "slow": 2.0})["2"]
    assert (got["busiest_hours"], got["shortest_run_hours"]) == (12, 1)
    assert got["pace"]["slow"]["elapsed_h"] == 24 and got["pace"]["slow"]["elapsed_days"] == 1
    for name, hours in (("even", 11), ("slow", 22)):
        start = datetime.fromisoformat(got["pace"][name]["latest_first_start_utc"])
        assert start == r16.LAST_START - timedelta(hours=hours)


def test_the_calendar_of_every_set(small):
    assert small["pace"] == {"october": pytest.approx(1.406, abs=0.005),
                             "r14": pytest.approx(2.24, abs=0.005)}
    runs = small["per_run"]
    for s in ao.run_sets(NEW):
        at_once = small["sets"][s.key]["at_once"]
        assert list(at_once) == ["1", "2", "3"]
        hours = [[runs[f"{g} {c}"]["hours"] for g, c in one] for one in s.passes]
        for k, x in at_once.items():
            assert math.fsum(x["stream_hours"]) == pytest.approx(
                small["sets"][s.key]["hours"]["counted"])
            # No other stream has a later last start than the busiest one, at any pace.
            split = ao.streams(hours, int(k))
            before_last = [sum(one) - min(one) for one in split if one]
            assert max(before_last) == pytest.approx(x["busiest_hours"] - x["shortest_run_hours"])
        longest = [at_once[k]["busiest_hours"] for k in ("1", "2", "3")]
        assert longest == sorted(longest, reverse=True)
    # One stream of A21 ends as R16's forecast says, which puts its real last run last.
    a21 = small["sets"]["A21"]["at_once"]["1"]
    assert a21["busiest_hours"] == pytest.approx(87.0, abs=0.05)
    assert a21["pace"]["october"]["latest_first_start_utc"] < "2026-12-25T09:56"


# --- capacity --------------------------------------------------------------------------------

def test_capacity_adds_up_the_counted_runs(small):
    metas = {m["run_id"]: m for m in _metas("arc_path")}
    cells = [metas[x["run_id"]] for k, x in small["per_run"].items()
             if k.split()[0] in ("ft09", "cd82") and k.split()[1] in ("S0", "S1", "S4")]
    assert len(cells) == 6
    got = small["sets"]["C"]["capacity"]
    assert got["calls"] == 3 * sum(m["n_calls"] for m in cells)
    for k in ao.TOKENS:
        assert got[k] == 3 * sum(m["tokens"][k] for m in cells)


def test_the_peak_and_the_throttling_are_the_files_own(small):
    metas = {name: _metas(name) for name in ("arc_path", "arc_g50t")}
    every = [m for some in metas.values() for m in some]
    replaced = {m.get(k) for m in every for k in ("rerun_of", "r7_replaces")}
    rate = {m["run_id"]: m["tokens"]["input_tokens"] / m["wall_clock_s"] * 60
            for m in every if m["run_id"] not in replaced}
    top = small["capacity"]["peak"]
    assert top["input_tokens_per_minute"] == pytest.approx(max(rate.values()))
    assert rate[top["run_id"]] == max(rate.values())
    assert small["sets"]["F"]["capacity"]["peak"]["config"] == "S1"
    c = small["capacity"]
    assert c["all"] == {
        "runs": len(every), "calls": sum(m["n_calls"] for m in every),
        "http_requests": sum(m["n_http_requests"] for m in every),
        "throttled_responses": sum(m["transport_retry"]["throttled_responses"] for m in every)}
    assert {k: v["runs"] for k, v in c["by_config"].items()} == {
        "S0": 10, "S1": 8, "S2": 7, "S4": 5}
    s4 = [m for m in every if m["cell_or_config"] == "S4"]
    assert c["by_config"]["S4"]["median_s_per_call"] == sorted(
        m["latency"]["median_s"] for m in s4)[2]
    assert c["by_config"]["S4"]["output_tokens_per_call"] == pytest.approx(
        sum(m["tokens"]["output_tokens"] for m in s4) / sum(m["n_calls"] for m in s4))


# --- r16_forecast's model on another list of games -------------------------------------------

def test_the_default_games_are_r16s(october):
    runs = rf.october_evidence(october)
    assert rf.published_evidence() == rf.published_evidence(games=rf.GAMES)
    a, b = rf.Evidence(runs), rf.Evidence(runs, rf.GAMES)
    assert a.games == b.games == rf.GAMES
    x, y = (rf.draw_truths(ev, None, 20, 20, np.random.default_rng(1)) for ev in (a, b))
    assert all((p == q).all() for p, q in zip(x, y, strict=True))


def test_evidence_on_more_games(october):
    games = (*rf.GAMES, *NEW)
    published = rf.published_evidence(games=games)
    assert sorted((r.game, r.arm) for r in published) == sorted(
        (g, a) for g in games for a in ("S0", "S4"))
    scores = ao.published_scores()
    for r in published:
        levels = [*r.scores, *[0.0] * (r.levels - len(r.scores))]
        assert rf.am.game_score(levels) == pytest.approx(scores[r.game][r.arm], abs=1e-3)
    ev = rf.Evidence([*rf.october_evidence(october), *published], games)
    logit, _, _ = rf.draw_truths(ev, None, 5, 5, np.random.default_rng(2))
    assert ev.runs == 21 + 18 and logit.shape == (5, 9, 4, max(ev.levels))
    assert rf.Play(ev, "su15", "S1").levels == 9
    with pytest.raises(ValueError, match="level count"):
        rf.Evidence(rf.october_evidence(october), games)


# --- the odds --------------------------------------------------------------------------------

def _truth(monkeypatch, ev, chains=40, **clears):
    """Make every drawn truth one in which the configs in `clears` clear (or never clear) each
    level."""
    logit = np.full((chains, len(ev.games), len(rf.ARMS), max(ev.levels)), 20.0)
    for config, always in clears.items():
        logit[:, :, rf.ARMS.index(config)] = 20 if always else -20
    monkeypatch.setattr(rf, "draw_truths", lambda *a: (logit, logit, np.ones(chains)))
    monkeypatch.setattr(ao, "_settled", lambda *a: {})


def test_step_odds_under_a_sure_truth(october, monkeypatch):
    ev = rf.Evidence(rf.october_evidence(october))
    _truth(monkeypatch, ev, S0=False, S2=False)
    got = ao.step_odds(ev, np.random.default_rng(3), chains=40, reps=2)["steps"]
    for step in ("loss", "notes", "replay"):    # S1 and S4 always clear, S0 and S2 never do
        assert got[step]["above_0"]["p"] == got[step]["shown"]["p"] == 1
        assert got[step]["true_step"]["mean"] > 50
    _truth(monkeypatch, ev, S1=False, S4=False)
    got = ao.step_odds(ev, np.random.default_rng(3), chains=40, reps=2)["steps"]
    for step in ("loss", "notes", "replay"):    # the other way round
        assert got[step]["above_0"]["p"] == got[step]["shown"]["p"] == 0
        assert got[step]["true_step"]["mean"] < -50


def test_step_odds_use_the_single_exact_test(october, monkeypatch):
    """The share of p values at or below 5% is what `analysis.r16.exact_p` gives, on three runs
    per config and game."""
    ev, seen = rf.Evidence(rf.october_evidence(october)), []

    def exact_p(a, b):
        assert list(a) == list(b) == ["ft09", "cd82"]
        assert all(len(x) == 3 for x in (*a.values(), *b.values()))
        seen.append(0.05 if len(seen) % 4 == 0 else 0.0501)
        return seen[-1]

    monkeypatch.setattr(reading, "exact_p", exact_p)
    got = ao.step_odds(ev, np.random.default_rng(4), chains=20, steps=10, reps=2)
    assert len(seen) == 3 * 20 * 2
    assert all(x["shown"]["p"] == 0.25 for x in got["steps"].values())


def test_the_true_steps_match_r16s_forecast(october, small):
    """The notes and replay steps come from the same model as R16's forecast. Its committed
    numbers and a longer run of this module agree within the simulation's noise."""
    folder = RESULTS / rf.OUT_NAME / "20261216T222646Z"         # the forecast of all 21 runs
    committed = json.loads((folder / "forecast.json").read_text(encoding="utf-8"))
    want = committed["simulation"]["sets"][1]           # without the published runs
    assert not want["published"]
    got = ao.step_odds(rf.Evidence(rf.october_evidence(october)), np.random.default_rng(5),
                       chains=500, steps=400, reps=1)["steps"]
    for step in ("notes", "replay"):
        a, b = got[step]["above_0"], want["true_step"][step]["above_0"]
        assert abs(a["p"] - b["p"]) <= 4 * math.hypot(a["se"], b["se"])


def test_gap_odds_under_a_sure_truth(october, monkeypatch):
    games = (*rf.GAMES, *NEW)
    ev = rf.Evidence([*rf.october_evidence(october), *rf.published_evidence(games=games)], games)
    sets = [s for s in ao.run_sets(NEW) if s.key in "FG"]
    published = ao.published_scores()
    _truth(monkeypatch, ev, S0=False)
    got = ao.gap_odds(ev, sets, published, np.random.default_rng(6), chains=40, reps=2)["sets"]
    for key, names in (("F", NEW), ("G", ["vc33", "sp80", "tn36"])):
        low, high = (sum(published[g][c] for g in names) / len(names) for c in ("S0", "S4"))
        x = got[key]
        assert (x["games"], x["published_standard"], x["published_adapter"]) == (
            names, pytest.approx(low), pytest.approx(high))
        # S1 clears every level of every game, and a new Standard run clears none.
        assert x["S1"]["above_published_standard"]["p"] == 1
        assert x["S1"]["share"]["q05"] > 0.5
        assert x["S0"]["above_published_standard"]["p"] == 0
        assert x["S0"]["share"] == dict.fromkeys(("q05", "median", "q95"),
                                                 pytest.approx(-low / (high - low)))


def test_the_ranges_are_over_with_and_without_the_published_runs(small):
    path = small["odds"]["path_games"]
    assert [(x["published"], x["runs_as_evidence"]) for x in path["evidence"]] == [
        (True, 29), (False, 21)]
    for step, r in path["ranges"].items():
        for k, (low, high) in r.items():
            values = [x["steps"][step][k]["p"] for x in path["evidence"]]
            assert (low, high) == (min(values), max(values))
    assert small["odds"]["new_games"]["runs_as_evidence"] == 39
    assert list(small["odds"]["new_games"]["sets"]) == ["F", "G"]
    assert not small["odds"]["precise_enough"]          # a small run says so
    assert "above the 0.015 asked for" in "\n".join(ao.summary_lines(small))


@pytest.mark.parametrize("jobs", [1, 3])
def test_the_odds_are_the_same_every_time_and_side_by_side(october, small, jobs):
    again = ao.odds(october, ao.run_sets(NEW), NEW, jobs=jobs, **SMALL)
    assert json.dumps(again) == json.dumps(small["odds"])


def test_g50ts_repeats_are_named_as_left_out(small):
    assert small["not_in_evidence"]["cleared"] == {"S0": {"runs": 3, "cleared": 0},
                                                   "S1": {"runs": 3, "cleared": 3}}
    text = "\n".join(ao.summary_lines(small))
    assert "**Not in this evidence:** the repeats of G50T's level 1" in text
    assert "S0 cleared the level in 0 of 3 runs and S1 in 3 of 3." in text


# --- output ----------------------------------------------------------------------------------

def test_the_summary_has_every_set_in_every_table(small):
    text = "\n".join(ao.summary_lines(small))
    assert "This page approves nothing." in text
    assert "| A21 | 21 | 344 | 392 | 687 | 784 |" in text           # the cost table
    assert "| A21 | 87.0 | 100.0 |" in text                          # the run hours
    assert "with re-runs in brackets: F $185 ($211) and G $122 ($139)." in text
    for k in small["sets"]:
        lines = [x for x in text.splitlines() if x.startswith(f"| {k} | ")]
        # sets, cost, hours, three streams and capacity, and the odds of the new games
        assert len(lines) == 7 + 2 * (k in "FG")
    widths: dict[str, int] = {}
    for block in text.split("\n\n"):                                 # every table is well formed
        rows = [x for x in block.splitlines() if x.startswith("|")]
        if rows:
            widths[rows[0]] = len({x.count("|") for x in rows})
    assert len(widths) == 9 and set(widths.values()) == {1}


def _git(monkeypatch, dirty):
    monkeypatch.setattr(ao.runmeta, "git_state",
                        lambda *a, **k: {"git_commit": "0" * 40, "git_dirty": dirty})


def test_main_writes_the_three_files(tmp_path, monkeypatch, small, capsys):
    monkeypatch.setattr(ao, "RESULTS", tmp_path / "repo")
    monkeypatch.setattr(ao, "options", lambda jobs: small)
    _git(monkeypatch, False)
    assert ao.main(["--no-write"]) == 0 and not list(tmp_path.iterdir())
    assert ao.main([]) == 0 and ao.main(["--out-root", str(tmp_path / "trial")]) == 0
    for root in (tmp_path / "repo", tmp_path / "trial" / "results"):
        (out,) = (root / "arc_run_options").iterdir()
        assert sorted(p.name for p in out.iterdir()) == ["meta.json", "options.json",
                                                         "summary.md"]
        assert json.loads((out / "options.json").read_text(encoding="utf-8")) == json.loads(
            json.dumps(small))
        meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
        assert (meta["experiment"], meta["paid_calls"], meta["cost_usd"]) == (
            "arc_run_options", 0, 0.0)
        assert meta["seeds"] == {"rng": ao.SEED} and not meta["allow_dirty"]


def test_main_refuses_to_write_from_a_dirty_tree(tmp_path, monkeypatch, small, capsys):
    monkeypatch.setattr(ao, "RESULTS", tmp_path)
    monkeypatch.setattr(ao, "options", lambda jobs: small)
    _git(monkeypatch, True)
    assert ao.main([]) == 2 and not list(tmp_path.iterdir())
    assert "the tree is dirty" in capsys.readouterr().err
    assert ao.main(["--no-write"]) == 0 and not list(tmp_path.iterdir())
    assert ao.main(["--allow-dirty"]) == 0
    (out,) = (tmp_path / "arc_run_options").iterdir()
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["git_dirty"] and meta["allow_dirty"]

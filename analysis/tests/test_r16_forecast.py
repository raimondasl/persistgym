"""Tests for analysis/r16_forecast.py ($0): the cost arithmetic against the runs' own meta.json
files, the truth model against exact answers, and the simulation's determinism and null case."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from analysis import arc_action_matched as am
from analysis import r16 as reading
from analysis import r16_forecast as rf
from arc import r16
from common import costs

REPO = Path(__file__).resolve().parents[2]
PATH = REPO / "results" / "arc_path"
COUNTED = {                             # October's counted runs of R16's six cells (D19 and R7)
    ("ft09", "S1"): "20261010T071105Z-S1-ft09-s1",
    ("ft09", "S2"): "20261010T202129Z-S2-ft09-s201",
    ("ft09", "S4"): "20261009T020602Z-S4-ft09-s1",
    ("cd82", "S1"): "20261011T053855Z-S1-cd82-s101",
    ("cd82", "S2"): "20261011T105637Z-S2-cd82-s1",
    ("cd82", "S4"): "20261006T144656Z-S4-cd82-s1",
}
SMALL = {"chains": 60, "steps": 60, "reps": 1}


def _meta(run_id: str) -> dict:
    return json.loads((PATH / run_id / "meta.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def october():
    return rf.october_runs()


@pytest.fixture(scope="module")
def small():
    return rf.forecast(**SMALL)


# --- cost, time and money --------------------------------------------------------------------

def test_the_design_costs_what_the_counted_runs_did(small):
    metas = {cell: _meta(run_id) for cell, run_id in COUNTED.items()}
    c = small["cost"]
    for (game, arm), m in metas.items():
        assert c["per_run"][f"{game} {arm}"] == {
            "run_id": m["run_id"], "usd": m["cost_usd"]["billed_est"],
            "hours": m["wall_clock_s"] / 3600}
    times = {"ft09": 4, "cd82": 3}      # R16's seeds per config
    usd = sum(m["cost_usd"]["billed_est"] * times[g] for (g, _), m in metas.items())
    hours = sum(m["wall_clock_s"] / 3600 * times[g] for (g, _), m in metas.items())
    assert c["runs"] == 21
    assert c["total"] == {"usd": pytest.approx(usd), "hours": pytest.approx(hours)}
    assert c["total"]["usd"] == pytest.approx(343.67, abs=0.01)
    assert c["total"]["hours"] == pytest.approx(87.0, abs=0.05)
    passes = c["per_pass"]
    for k in ("usd", "hours"):
        assert 4 * passes["ft09"][k] + 3 * passes["cd82"][k] == pytest.approx(c["total"][k])


def test_the_allowances(small):
    c = small["cost"]
    # What the two October runs replaced for another reason than the summarizer failure cost.
    lost = [_meta(x) for x in ("20261006T171726Z-S0-ft09-s1", "20261011T030015Z-S1-cd82-s1")]
    every = [json.loads(p.read_text(encoding="utf-8")) for p in PATH.glob("*/meta.json")]
    replaced = {m["rerun_of"] for m in every} | {m.get("r7_replaces") for m in every}
    counted = [m for m in every if m["run_id"] not in replaced]
    assert len(every) == 21 and len(counted) == 16
    usd = (sum(m["cost_usd"]["billed_est"] for m in lost)
           / sum(m["cost_usd"]["billed_est"] for m in counted))
    hours = sum(m["wall_clock_s"] for m in lost) / sum(m["wall_clock_s"] for m in counted)
    assert c["rerun_share"] == {"usd": pytest.approx(usd), "hours": pytest.approx(hours)}
    assert c["with_reruns"]["usd"] == pytest.approx(c["total"]["usd"] * (1 + usd))
    assert c["with_reruns"]["hours"] == pytest.approx(c["total"]["hours"] * (1 + hours))
    assert c["bad_case"]["usd"] == pytest.approx(1.33 * c["total"]["usd"])
    # The last run of the order is FT09 S1.
    before = c["total"]["usd"] - c["per_run"]["ft09 S1"]["usd"]
    assert c["before_last_run_usd"] == {
        "total": pytest.approx(before), "with_reruns": pytest.approx(before * (1 + usd)),
        "bad_case": pytest.approx(before * 1.33)}


def test_the_summary_failures_are_every_s2_error_ending(october):
    errors = [r.run_id for r in october if r.config == "S2" and r.agent_exit_reason
              == "AGENT_ERROR"]
    assert sorted(errors) == sorted(rf.SUMMARY_FAILURES)


def test_cell_costs_needs_one_counted_run_per_cell(october):
    def without(run_id):
        return [r for r in october if r.run_id != run_id]

    with pytest.raises(ValueError, match=r"no counted October run of \[\('cd82', 'S4'\)\]"):
        rf.cell_costs(without(COUNTED["cd82", "S4"]))
    twice = next(r for r in october if r.run_id == COUNTED["cd82", "S4"])
    with pytest.raises(ValueError, match="two counted runs"):
        rf.cell_costs([*october, replace(twice, run_id="again")])


def test_pace_worked_by_hand():
    def run(run_id, start, end, seconds, **links):
        return {"run_id": run_id, "started_utc": f"2026-12-01T{start}:00+00:00",
                "finished_utc": f"2026-12-01T{end}:00+00:00", "wall_clock_s": seconds, **links}

    runs = [run("a", "00:00", "02:00", 7200),
            run("b", "03:00", "04:00", None),                       # killed, and replaced by c
            run("c", "05:00", "06:00", 3600, rerun_of="b"),
            run("d", "06:00", "07:00", 3600),                       # replaced by e
            run("e", "07:00", "09:00", 7200, r7_replaces="d")]
    # 9 hours from the first start to the last finish, and 2 + 1 + 2 counted hours
    assert rf.pace(runs) == {"runs": 5, "elapsed_h": 9.0, "counted_h": 5.0, "ratio": 1.8}


def test_the_paces_of_october_and_r14(small):
    october, r14 = small["pace"]["october"], small["pace"]["r14"]
    blocks = october["blocks"]
    assert [b["runs"] for b in blocks.values()] == [9, 12]          # all 21 path runs
    assert blocks["2-arc-seed1"]["ratio"] == pytest.approx(1.39, abs=0.005)
    assert blocks["3-arc"]["ratio"] == pytest.approx(1.42, abs=0.005)
    assert october["ratio"] == pytest.approx(
        sum(b["elapsed_h"] for b in blocks.values()) / sum(b["counted_h"]
                                                           for b in blocks.values()))
    assert r14["runs"] == 9
    assert r14["ratio"] == pytest.approx(2.24, abs=0.005)


def test_the_calendar_puts_the_last_start_at_the_limit(small):
    c = small["cost"]
    for name, x in small["calendar"].items():
        ratio = small["pace"][name]["ratio"]
        assert x["elapsed_h"] == pytest.approx(c["total"]["hours"] * ratio)
        before_last = (c["total"]["hours"] - c["per_run"]["ft09 S1"]["hours"]) * ratio
        last_start = datetime.fromisoformat(x["latest_first_start_utc"]) + timedelta(
            hours=before_last)
        assert abs((last_start - r16.LAST_START).total_seconds()) <= 60


def test_money(tmp_path):
    blank = dict.fromkeys(costs.COLUMNS, "")
    for experiment, billed in (("arc_path", "500.5"), ("arc_g50t", "20"), ("toggle_pilot", "3")):
        costs.append_row({**blank, "experiment": experiment, "cost_usd_list": billed,
                          "cost_usd_billed_est": billed}, tmp_path / "costs.csv")
    m = rf.money(tmp_path)
    assert (m["spent_usd"], m["after_block_usd"]) == (520.5, 1100.5)
    assert (m["project_spent_usd"], m["project_after_block_usd"]) == (523.5, 1103.5)
    assert m["cap_room_usd"] == costs.PHASE_CAPS["1b"] - 520.5
    assert m["most_before_last_run_usd"] == 460 and m["block_fits"]


def test_the_block_is_the_one_in_the_plan():
    plan = (REPO / "PLAN.md").read_text(encoding="utf-8")
    assert f"**Block `{r16.BLOCK}`:** ${rf.BLOCK_USD:.0f} in phase {rf.PHASE}." in plan


# --- the evidence ----------------------------------------------------------------------------

def _cell(game: str, arm: str) -> tuple[int, int]:
    return rf.GAMES.index(game), rf.ARMS.index(arm)


def test_octobers_endings_as_evidence(october):
    ev = rf.Evidence(rf.october_evidence(october))
    assert ev.runs == 21 and ev.levels == [6, 6, 8, 6]
    # CD82 S1: both error endings count, after 2 and after 4 cleared levels.
    assert ev.cleared[_cell("cd82", "S1")].tolist() == [2, 2, 1, 1, 0, 0, 0, 0]
    assert ev.failed[_cell("cd82", "S1")].tolist() == [0, 0, 1, 0, 1, 0, 0, 0]
    # FT09 S2: three runs cleared 3, 5 and 3 levels. Only the last one's ending counts.
    assert ev.cleared[_cell("ft09", "S2")].tolist() == [3, 3, 3, 1, 1, 0, 0, 0]
    assert ev.failed[_cell("ft09", "S2")].tolist() == [0, 0, 0, 1, 0, 0, 0, 0]
    # FT09 S4 cleared the game.
    assert ev.cleared[_cell("ft09", "S4")].tolist() == [1, 1, 1, 1, 1, 1, 0, 0]
    assert ev.failed[_cell("ft09", "S4")].sum() == 0
    assert sorted(ev.pool[_cell("cd82", "S1")[0], 5]) == [(3, 115.0)]       # only S4 cleared it


def test_the_published_runs_have_their_published_scores():
    runs = {(r.game, r.arm): r for r in rf.published_evidence()}
    assert sorted(runs) == sorted((g, a) for g in rf.GAMES for a in ("S0", "S4"))
    published = {("cd82", "S0"): 4.7619, ("cd82", "S4"): 39.9306, ("ft09", "S0"): 14.2857,
                 ("ft09", "S4"): 100, ("r11l", "S0"): 22.6136, ("r11l", "S4"): 89.6824,
                 ("sb26", "S0"): 2.77778, ("sb26", "S4"): 100}
    for cell, score in published.items():
        r = runs[cell]
        levels = [*r.scores, *[0.0] * (r.levels - len(r.scores))]
        assert am.game_score(levels) == pytest.approx(score, abs=1e-4)
        assert r.failed == (len(r.scores) < r.levels)


def test_evidence_needs_every_game_with_one_level_count():
    runs = [rf.Observed("x", g, "S1", 6, (), False) for g in rf.GAMES]
    with pytest.raises(ValueError, match="level count"):
        rf.Evidence(runs[:3])
    with pytest.raises(ValueError, match="level count"):
        rf.Evidence([*runs, rf.Observed("y", "ft09", "S1", 7, (), False)])


# --- the truth model -------------------------------------------------------------------------

def _evidence(*extra: rf.Observed) -> rf.Evidence:
    """Runs that say nothing (no level cleared, and an ending that does not count), and
    `extra`."""
    return rf.Evidence([*(rf.Observed("x", g, "S1", 6, (), False) for g in rf.GAMES), *extra])


def test_without_evidence_the_draws_follow_the_prior():
    rng = np.random.default_rng(1)
    logit, _, scale = rf.draw_truths(_evidence(), 1.0, 1500, 400, rng)
    assert (scale == 1).all()
    sd = np.sqrt(1.5 ** 2 + 1.5 ** 2 + 1.2 ** 2)        # config, level and config x game
    assert logit.mean((1, 2, 3)).std() > 0.5            # each chain has its own truth
    assert logit[:, 0, 1, 0].mean() == pytest.approx(1, abs=4 * sd / np.sqrt(1500))
    assert logit[:, 0, 1, 0].std() == pytest.approx(sd, rel=0.08)
    # Two levels of one cell share the config effect and the config-by-game effect.
    shared = np.corrcoef(logit[:, 0, 1, 0], logit[:, 0, 1, 1])[0, 1]
    assert shared == pytest.approx((1.5 ** 2 + 1.2 ** 2) / sd ** 2, abs=0.08)


def test_with_one_informed_level_the_draws_follow_the_exact_posterior():
    """One level of one cell has 3 successes and 1 failure. Its logit is a sum of three normal
    effects, so its posterior is one integral."""
    runs = [rf.Observed(str(k), "cd82", "S4", 6, (50.0,), False) for k in range(3)]
    ev = _evidence(*runs, rf.Observed("f", "cd82", "S4", 6, (), True))
    logit, _, _ = rf.draw_truths(ev, 0.5, 2000, 500, np.random.default_rng(2))
    got = logit[(slice(None), *_cell("cd82", "S4"), 0)]
    x = np.linspace(-15, 15, 20_001)
    var = 0.25 * (1.5 ** 2 + 1.5 ** 2 + 1.2 ** 2)
    density = np.exp(-(x - 1) ** 2 / (2 * var) + 3 * x - 4 * np.log1p(np.exp(x)))
    density /= density.sum()
    mean = (x * density).sum()
    sd = np.sqrt(((x - mean) ** 2 * density).sum())
    assert mean > 1.1                                   # the evidence moved it from the prior
    assert got.mean() == pytest.approx(mean, abs=4 * sd / np.sqrt(2000))
    assert got.std() == pytest.approx(sd, rel=0.08)


def test_without_evidence_the_learned_scale_follows_its_prior():
    """Log-uniform from 0.25 to 4: its log is flat, and every chain's effects follow its scale."""
    logit, _, scale = rf.draw_truths(_evidence(), None, 2000, 600, np.random.default_rng(4))
    u = (np.log(scale) - np.log(0.25)) / np.log(16)
    assert 0 <= u.min() and u.max() <= 1
    assert u.mean() == pytest.approx(0.5, abs=4 / np.sqrt(12 * 2000))
    assert u.std() == pytest.approx(1 / np.sqrt(12), rel=0.08)
    z = (logit[:, 0, 1, 0] - 1) / (scale * np.sqrt(1.5 ** 2 + 1.5 ** 2 + 1.2 ** 2))
    assert z.mean() == pytest.approx(0, abs=4 / np.sqrt(2000))
    assert z.std() == pytest.approx(1, rel=0.08)


def test_the_learned_scale_and_logit_follow_the_exact_posterior():
    """One level of one cell has 12 successes and no failure. The scale and that level's logit
    then have an exact two-dimensional posterior, which a grid gives."""
    runs = [rf.Observed(str(k), "cd82", "S4", 6, (50.0,), False) for k in range(12)]
    logit, _, scale = rf.draw_truths(_evidence(*runs), None, 3000, 900, np.random.default_rng(5))
    got = logit[(slice(None), *_cell("cd82", "S4"), 0)]
    log_s = np.linspace(np.log(0.25), np.log(4), 301)[:, None]
    x = np.linspace(-60, 80, 14_001)
    sd = np.exp(log_s) * np.sqrt(1.5 ** 2 + 1.5 ** 2 + 1.2 ** 2)
    density = np.exp(-((x - 1) / sd) ** 2 / 2 - 12 * np.logaddexp(0, -x)) / sd
    density[[0, -1]] /= 2                               # the trapezoid's ends
    density /= density.sum()
    s_mean = (log_s[:, 0] * density.sum(1)).sum()
    x_mean = (x * density.sum(0)).sum()
    s_sd = np.sqrt(((log_s[:, 0] - s_mean) ** 2 * density.sum(1)).sum())
    x_sd = np.sqrt(((x - x_mean) ** 2 * density.sum(0)).sum())
    assert s_mean > 0.05                                # the evidence moved it from the prior's 0
    assert np.log(scale).mean() == pytest.approx(s_mean, abs=4 * s_sd / np.sqrt(3000))
    assert got.mean() == pytest.approx(x_mean, abs=4 * x_sd / np.sqrt(3000))
    assert got.std() == pytest.approx(x_sd, rel=0.08)


def test_game_scores_are_arcs():
    rng = np.random.default_rng(3)
    scores, n = rng.uniform(0.1, 115, (50, 6)), rng.integers(0, 7, 50)
    cleared = np.arange(6) < n[:, None]
    want = [am.game_score((s * c).tolist()) for s, c in zip(scores, cleared, strict=True)]
    assert rf.game_scores(scores, cleared) == pytest.approx(want)


def test_the_expected_score_is_the_mean_of_simulated_runs(october):
    ev = rf.Evidence(rf.october_evidence(october))
    rng = np.random.default_rng(4)
    play = rf.Play(ev, "cd82", "S1")
    logit = np.tile(rng.normal(1, 1, (1, 4, 4, 8)), (4000, 1, 1, 1))        # one truth
    runs = play.runs(logit, 5, 3, rng)
    assert runs.shape == (4000, 5, 3)
    want = play.expected(logit[:1], play.mean_by_cleared(rng))[0]
    assert runs.mean() == pytest.approx(want, abs=4 * runs.std() / np.sqrt(runs.size) + 0.2)


def test_level_scores_come_half_from_the_configs_own():
    seen = [rf.Observed("a", "ft09", "S1", 6, (10.0,), False),
            rf.Observed("b", "ft09", "S4", 6, (90.0,), False)]
    rng = np.random.default_rng(5)
    own = rf.Play(_evidence(*seen), "ft09", "S1").level_scores((20_000,), rng)
    assert set(np.unique(own[:, 0])) == {10.0, 90.0}
    # Half from its own (10), and half from both (10 or 90 at even odds).
    assert (own[:, 0] == 10).mean() == pytest.approx(0.75, abs=0.015)
    none_of_its_own = rf.Play(_evidence(*seen), "ft09", "S2").level_scores((20_000,), rng)
    assert (none_of_its_own[:, 0] == 10).mean() == pytest.approx(0.5, abs=0.015)
    assert (own[:, 1] == rf.NO_SCORE_SEEN).all()        # nobody cleared the second level


# --- the simulation --------------------------------------------------------------------------

def test_read_all_is_the_analysis_own_reading():
    rng = np.random.default_rng(6)
    level = {"S1": 60, "S2": 20, "S4": 80}
    scores = {(g, a): np.clip(rng.normal(level[a], 15, (8, 2, len(r16.SEEDS[g]))), 0, 100)
              for g in r16.GAMES for a in r16.ARMS}
    scores["ft09", "S1"][0, 0] = scores["cd82", "S1"][0, 0] = 100
    scores["ft09", "S2"][0, 0] = scores["cd82", "S2"][0, 0] = 0     # no spread at all
    outcomes, ends = rf.read_all(scores, intervals=True)
    assert outcomes[0, 0] in (reading.BOTH, reading.ONLY_NOTES)
    assert np.isnan(ends["notes"][0, 0]).all() and not np.isnan(ends["replay"][0, 0]).any()
    for c, r in ((1, 0), (7, 1)):
        cells = {a: {g: scores[g, a][c, r].tolist() for g in r16.GAMES} for a in r16.ARMS}
        assert outcomes[c, r] == reading.read_tests(cells)["outcome"]
        i = reading.step(cells["S4"], cells["S2"])["interval"]
        assert ends["replay"][c, r].tolist() == [i["low"], i["high"]]


def test_interval_check_worked_by_hand():
    nan = [np.nan, np.nan]
    ends = np.array([[[0, 10], [5, 9]], [[0, 4], nan], [[-2, 2], [8, 10]]], dtype=float)
    got = rf._interval_check(ends, np.array([4.0, 4.0, 9.0]))
    # Chain 1: yes, no. Chain 2: yes (at its end), none. Chain 3: no, yes.
    assert got["coverage"]["p"] == pytest.approx(3 / 5)
    assert got["none"]["p"] == pytest.approx(1 / 6)
    assert got["half_width"]["median"] == 2         # of 5, 2, 2, 2 and 1


def test_the_simulation_is_deterministic(october, small):
    again = rf.simulation(october, **SMALL)
    assert json.dumps(again) == json.dumps(small["simulation"])


def test_a_strong_truth_and_a_null(october):
    """When S2 never clears a level and the others always do, both steps repeat. When all three
    configs play alike, a step "repeats" in at most 5% of the sets, plus noise."""
    ev = rf.Evidence(rf.october_evidence(october))
    plays = {(g, a): rf.Play(ev, g, a) for g in r16.GAMES for a in r16.ARMS}
    n = {g: len(r16.SEEDS[g]) for g in r16.GAMES}
    rng = np.random.default_rng(7)
    logit = np.full((50, 4, 4, 8), 20.0)
    logit[:, :, rf.ARMS.index("S2")] = -20
    sure, _ = rf.read_all({k: p.runs(logit, 1, n[k[0]], rng) for k, p in plays.items()},
                          intervals=False)
    assert (sure == reading.BOTH).all()
    even = np.full((1500, 4, 4, 8), 1.0)
    null, _ = rf.read_all({(g, a): plays[g, "S2"].runs(even, 1, n[g], rng) for g, a in plays},
                          intervals=False)
    wrong = (null != reading.NEITHER).mean()
    assert 0 < wrong <= 0.05 + 3 * np.sqrt(0.05 * 0.95 / 1500)


def test_simulate_plays_the_design_and_gives_the_null_one_truth(october, monkeypatch):
    """With a truth in which S2 never clears a level and S1 and S4 always do, both steps always
    repeat. When all three configs play as one of them does, almost no set shows a step."""
    logit = np.full((40, 4, 4, 8), 20.0)
    logit[:, :, rf.ARMS.index("S2")] = -20
    monkeypatch.setattr(rf, "draw_truths", lambda *a: (logit, logit, np.ones(40)))
    monkeypatch.setattr(rf, "mixing", lambda *a: {})
    played, read_all = [], rf.read_all
    monkeypatch.setattr(rf, "read_all", lambda scores, **k: (
        played.append({cell: x.shape for cell, x in scores.items()}), read_all(scores, **k))[1])
    got = rf.simulate(rf.Evidence(rf.october_evidence(october)), 1.0, np.random.default_rng(8),
                      reps=2)
    runs = {"ft09": 4, "cd82": 3}
    assert played == [{(g, a): (40, 2, runs[g]) for g in r16.GAMES for a in r16.ARMS}] * 4
    assert got["outcomes"][reading.BOTH]["p"] == 1
    assert got["true_step"]["notes"]["above_0"]["p"] == 1
    assert got["false_positive_all_configs_equal"]["S2"]["p"] == 0      # every score is 0
    assert all(x["p"] <= 0.15 for x in got["false_positive_all_configs_equal"].values())


def test_a_start_of_the_order_plays_only_its_runs(october, monkeypatch):
    """--first-runs 15: three runs per config on FT09 and two on CD82, in the simulation, the
    cost and the calendar alike."""
    logit = np.zeros((20, 4, 4, 8))
    monkeypatch.setattr(rf, "draw_truths", lambda *a: (logit, logit, np.ones(20)))
    monkeypatch.setattr(rf, "mixing", lambda *a: {})
    played, read_all = [], rf.read_all
    monkeypatch.setattr(rf, "read_all", lambda scores, **k: (
        played.append({cell: x.shape[2] for cell, x in scores.items()}), read_all(scores, **k))[1])
    runs = rf.first_runs(15)
    rf.simulate(rf.Evidence(rf.october_evidence(october)), 1.0, np.random.default_rng(9),
                reps=1, runs=runs)
    want = {(g, a): {"ft09": 3, "cd82": 2}[g] for g in r16.GAMES for a in r16.ARMS}
    assert played == [want] * 4
    cells = rf.cell_costs(october)
    cost = rf.design_cost(cells, {"usd": 0.0, "hours": 0.0}, runs)
    assert cost["runs"] == 15
    assert cost["total"]["usd"] == pytest.approx(3 * cost["per_pass"]["ft09"]["usd"]
                                                 + 2 * cost["per_pass"]["cd82"]["usd"])
    p = {"r14": {"ratio": 2.0}}
    hours = cost["total"]["hours"] - cells["ft09", "S4"]["hours"]       # the last run's start
    assert rf.calendar(cells, p, runs)["r14"]["latest_first_start_utc"] == (
        r16.LAST_START - timedelta(hours=2 * hours)).isoformat(timespec="minutes")


@pytest.mark.parametrize("n", [0, 5, 22])
def test_a_start_that_leaves_a_cell_without_a_run_is_refused(n):
    with pytest.raises(ValueError, match="from 6 to 21"):
        rf.first_runs(n)


def test_the_sets_and_their_ranges(small):
    sim = small["simulation"]
    assert [(s["published"], s["scale"], s["runs_as_evidence"]) for s in sim["sets"]] == [
        (True, None, 29), (False, None, 21)]
    assert [(s["published"], s["scale"]) for s in sim["fixed_scales"]] == [
        (p, x) for x in (0.5, 1.0, 2.0) for p in (True, False)]
    for s in (*sim["sets"], *sim["fixed_scales"]):
        drawn = s["scale_drawn"]
        assert 0.25 <= drawn["q05"] <= drawn["median"] <= drawn["q95"] <= 4
        assert s["scale"] is None or drawn["q05"] == drawn["q95"] == s["scale"]
        assert sum(x["p"] for x in s["outcomes"].values()) == pytest.approx(1)
        both = s["outcomes"][reading.BOTH]["p"]
        assert s["repeated"]["notes"]["p"] == pytest.approx(
            both + s["outcomes"][reading.ONLY_NOTES]["p"])
    for outcome, (low, high) in sim["ranges"]["outcomes"].items():
        values = [s["outcomes"][outcome]["p"] for s in sim["sets"]]
        assert (low, high) == (min(values), max(values))
    null = [x["p"] for s in sim["sets"] for x in s["false_positive_all_configs_equal"].values()]
    assert sim["ranges"]["false_positive_all_configs_equal"] == [min(null), max(null)]


def test_the_registered_size_is_precise_enough():
    """The standard error over chains is at most 0.5 / sqrt(chains), whatever the truth."""
    assert 0.5 / np.sqrt(rf.CHAINS) <= rf.MAX_SE
    assert rf._share(np.repeat([[True], [False]], rf.CHAINS // 2, axis=0))["se"] <= rf.MAX_SE


def test_a_small_run_says_that_it_is_imprecise(small):
    sim = small["simulation"]
    every = [x for s in (*sim["sets"], *sim["fixed_scales"]) for x in rf.standard_errors(s)]
    # Per set: 4 outcomes, 2 steps, 2 x 2 interval shares, 3 nulls and 2 signs of a true step
    assert len(every) == 8 * 15
    assert sim["largest_standard_error"] == max(every) and not sim["precise_enough"]
    assert "above the 0.015 asked for" in "\n".join(rf.summary_lines(small))


# --- output ----------------------------------------------------------------------------------

def test_summary_reports_ranges_and_says_what_they_rest_on(small):
    text = "\n".join(rf.summary_lines(small))
    for s in (*rf.SETS, *rf.FIXED):
        assert s.label in text
    assert "The odds depend on the model" in text
    assert "| **all counted runs** | 343.67 | 87.0 |" in text
    assert "With the scale fixed instead" in text


def test_main_writes_the_three_files(tmp_path, monkeypatch, small, capsys):
    monkeypatch.setattr(rf, "RESULTS", tmp_path)
    asked = []
    monkeypatch.setattr(rf, "forecast", lambda runs: asked.append(runs) or small)
    monkeypatch.setattr(rf.runmeta, "git_state",
                        lambda *a, **k: {"git_commit": "0" * 40, "git_dirty": False})
    assert rf.main(["--no-write"]) == 0 and not list(tmp_path.iterdir())
    assert rf.main([]) == 0
    (out,) = (tmp_path / "r16_forecast").iterdir()
    assert sorted(p.name for p in out.iterdir()) == ["forecast.json", "meta.json", "summary.md"]
    assert json.loads((out / "forecast.json").read_text(encoding="utf-8")) == json.loads(
        json.dumps(small))
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert (meta["experiment"], meta["paid_calls"], meta["cost_usd"]) == ("r16_forecast", 0, 0.0)
    assert meta["seeds"] == {"rng": rf.SEED} and meta["config"]["chains"] == rf.CHAINS
    assert meta["config"]["first_runs"] == 21 and asked == [r16.ORDER] * 2
    assert rf.main(["--first-runs", "15", "--no-write"]) == 0 and asked[-1] == r16.ORDER[:15]
    with pytest.raises(SystemExit):
        rf.main(["--first-runs", "5", "--no-write"])


def test_percent_and_points():
    assert rf.percent([0.041, 0.149]) == "4% to 15%"
    assert rf.percent([0.201, 0.204]) == "20%"
    assert rf.percent([0.0204, 0.0496], 1) == "2.0% to 5.0%"
    assert rf.points([28.4, 32.1]) == "28 to 32"


def test_rerun_share_leaves_out_only_the_summary_failures():
    def run(run_id, counted, usd, seconds):
        return SimpleNamespace(run_id=run_id, counted=counted, cost_billed_usd=usd,
                               wall_clock_s=seconds)

    runs = [run("a", True, 10, 100), run("b", True, 30, 300), run("c", False, 4, 200),
            run(rf.SUMMARY_FAILURES[0], False, 1000, 1000)]
    assert rf.rerun_share(runs) == {"usd": 0.1, "hours": 0.5}


# --- PREREG §17.16 ---------------------------------------------------------------------------

def test_the_preregistered_numbers_are_the_committed_forecasts():
    """PREREG §17.16 and the committed output give the same cost, hours and odds."""
    prereg = (rf.runmeta.REPO_ROOT / "PREREG.md").read_text(encoding="utf-8")
    text = prereg[prereg.index("### 17.16 Amendment R16"):]
    (f,) = [f for f in (json.loads((x / "forecast.json").read_text(encoding="utf-8"))
                        for x in (rf.RESULTS / rf.OUT_NAME).iterdir())
            if f["design"].get("first_runs", len(r16.ORDER)) == len(r16.ORDER)]
    total, sim = f["cost"]["total"], f["simulation"]
    assert f"cost ${total['usd']:.0f} and take {total['hours']:.0f} run hours" in text
    assert f"in October ({100 * f['cost']['rerun_share']['usd']:.0f}%)" in text
    assert round(f["cost"]["with_reruns"]["usd"], -1) == 390
    rows = {"Both repeated": reading.BOTH, "Only replay": reading.ONLY_REPLAY,
            "Only notes": reading.ONLY_NOTES, "Neither": reading.NEITHER}
    for label, outcome in rows.items():
        assert f"| {label} | {rf.percent(sim['ranges']['outcomes'][outcome])} |" in text
    fixed = rf.percent(sim["fixed_scale_ranges"]["outcomes"][reading.NEITHER])
    assert f'"neither" ranges from {fixed}' in text
    widths = sim["ranges"]["interval_half_width_median"].values()
    assert (f"about ±{min(w[0] for w in widths):.0f} to {max(w[1] for w in widths):.0f} points"
            in text)

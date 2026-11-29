"""Tests for analysis/g50t_forecast.py ($0)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from analysis import g50t_forecast as gf


def _run(root: Path, run_id: str, config: str, actions: int, billed: float, list_usd: float,
         wall_s: float) -> None:
    d = root / "results" / "arc_path" / run_id
    d.mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps({
        "run_id": run_id, "cell_or_config": config, "exit_reason": "GAME_WIN",
        "cost_usd": {"billed_est": billed, "list": list_usd}, "wall_clock_s": wall_s}),
        encoding="utf-8")
    (d / "scorecard.json").write_text(json.dumps(
        {"environments": [{"runs": [{"actions": actions}]}]}), encoding="utf-8")


def test_per_action_low_central_high(tmp_path):
    _run(tmp_path, "a", "S0", 100, 10.0, 12.0, 10_000)
    _run(tmp_path, "b", "S0", 200, 40.0, 44.0, 40_000)
    _run(tmp_path, "c", "S0", 100, 30.0, 33.0, 30_000)
    _run(tmp_path, "d", "S1", 50, 5.0, 6.0, 2_500)
    pa = gf.per_action(gf.arc_runs(tmp_path))
    assert pa["S0"]["runs"] == 3
    assert pa["S0"]["billed_usd"] == {"low": 0.1, "central": 0.2, "high": 0.3}
    assert pa["S0"]["seconds"] == {"low": 100.0, "central": 200.0, "high": 300.0}
    assert pa["S1"]["list_usd"]["central"] == pytest.approx(0.12)


def test_run_without_actions_is_skipped(tmp_path):
    _run(tmp_path, "a", "S0", 0, 0.0, 0.0, 10)
    assert gf.arc_runs(tmp_path) == []


def test_run_forecast_clock_bound_and_stop():
    rate = {"billed_usd": {"low": 0.1, "central": 0.2, "high": 0.3},
            "list_usd": {"low": 0.1, "central": 0.2, "high": 0.3},
            "seconds": {"low": 100.0, "central": 200.0, "high": 300.0}}
    f = gf.run_forecast(rate, 390)
    # 43,200 s / 200 s = 216 actions before the clock, in the central case
    assert f["central"]["actions"] == 216 and f["central"]["clock_bound"]
    assert f["central"]["billed_usd"] == pytest.approx(216 * 0.2)
    assert f["low"]["actions"] == 390 and not f["low"]["clock_bound"]
    # the stop: the most actions that can fit (fastest rate) plus one, at the highest cost
    assert f["stop_billed_usd"] == pytest.approx(391 * 0.3)
    f150 = gf.run_forecast(rate, 150)
    assert not f150["low"]["clock_bound"] and not f150["central"]["clock_bound"]
    # at 300 s per action, 150 actions take 45,000 s, past the 43,200 s clock: 144 fit
    assert f150["high"]["actions"] == 144 and f150["high"]["clock_bound"]


def test_score_level_sums_runs_and_arms():
    rate = {"billed_usd": {"low": 0.1, "central": 0.2, "high": 0.3},
            "list_usd": {"low": 0.1, "central": 0.2, "high": 0.3},
            "seconds": {"low": 10.0, "central": 10.0, "high": 10.0}}
    d = gf.score_level({"S0": rate, "S1": rate}, 100, 3, ("S0", "S1"))
    assert d["central_billed_usd"] == pytest.approx(2 * 3 * 100 * 0.2)
    assert d["block_billed_usd"] == pytest.approx(2 * 3 * 101 * 0.3)
    assert d["central_hours_in_sequence"] == pytest.approx(2 * 3 * 100 * 10 / 3600)
    per = gf.score_level({"S0": rate, "S1": rate}, 100, {"S0": 3, "S1": 1}, ("S0", "S1"))
    assert per["runs_per_arm"] == {"S0": 3, "S1": 1}
    assert per["central_billed_usd"] == pytest.approx(4 * 100 * 0.2)


def test_s0nk_adds_the_block_share():
    pa = {"S0": {"runs": 1, "billed_usd": {"low": 1.0, "central": 1.0, "high": 1.0},
                 "list_usd": {"low": 2.0, "central": 2.0, "high": 2.0},
                 "seconds": {"low": 5.0, "central": 5.0, "high": 5.0}}}
    r = gf.arm_rates(pa)
    assert r["S0nk"]["billed_usd"]["high"] == pytest.approx(1 + gf.S0NK_BLOCK_SHARE)
    assert r["S0nk"]["seconds"] == pa["S0"]["seconds"]


def test_requery_uses_the_long_context_rate_above_272k():
    short = gf.requery(1, 1, 100_000, 1, "openai-gpt-6-1-sol", "list")
    # arm A 100k at $2/M, arm B 200k at $2/M, and 8k output tokens each at $10/M
    assert short["usd"] == pytest.approx((100_000 * 2 + 200_000 * 2 + 2 * 8000 * 10) / 1e6)
    long = gf.requery(1, 1, 100_000, 3, "openai-gpt-6-1-sol", "list")
    # arm B 400k passes 272k, so its input is billed at $4/M
    assert long["usd"] == pytest.approx((100_000 * 2 + 400_000 * 4 + 2 * 8000 * 10) / 1e6)
    opus = gf.requery(1, 1, 100_000, 3, "anthropic-claude-opus-5", "batch")
    assert opus["usd"] == pytest.approx((500_000 * 2.5 + 2 * 8000 * 12.5) / 1e6)


def test_forecast_on_the_committed_records():
    root = gf.REPO_ROOT
    if not list((root / "results" / "arc_path").glob("*/meta.json")) or not list(
            (root / "results" / "realplay_verify").glob("*/summary.json")):
        pytest.skip("committed ARC path runs or real-play summary not present")
    f = gf.forecast(150, 3)
    assert set(f["per_action"]) >= {"S0", "S1", "S4"}
    assert f["score_level"]["minimal"]["arms"] == ["S0", "S1"]
    assert f["score_level"]["recommended"]["runs_per_arm"] == {"S0": 3, "S1": 3, "S4": 1}
    assert f["phase_1b"]["cap_usd"] == 900.0
    assert 0 < f["phase_1b"]["headroom_usd"] < 900
    assert gf.markdown(f).startswith("# G50T causal test")

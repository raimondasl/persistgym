"""Tests for analysis/g50t_forecast.py ($0)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from analysis import g50t_forecast as gf
from arc import pricing
from common import costs

RATE = {"billed_usd": {"low": 0.1, "central": 0.2, "high": 0.3},
        "list_usd": {"low": 0.1, "central": 0.25, "high": 0.4},
        "seconds": {"low": 100.0, "central": 200.0, "high": 300.0}}


def _run(root: Path, run_id: str, config: str, actions: int, billed: float, list_usd: float,
         wall_s: float, calls: int = 0, output: int = 0, inputs: int = 0,
         cached: int = 0) -> None:
    d = root / "results" / "arc_path" / run_id
    d.mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps({
        "run_id": run_id, "cell_or_config": config, "exit_reason": "GAME_WIN",
        "cost_usd": {"billed_est": billed, "list": list_usd}, "wall_clock_s": wall_s,
        "n_calls": calls, "tokens": {"input_tokens": inputs, "cached_input_tokens": cached,
                                     "output_tokens": output}}), encoding="utf-8")
    (d / "scorecard.json").write_text(json.dumps(
        {"environments": [{"runs": [{"actions": actions}]}]}), encoding="utf-8")


def test_per_action_low_central_high(tmp_path):
    _run(tmp_path, "a", "S0", 100, 10.0, 12.0, 10_000, calls=100, output=1_000_000)
    _run(tmp_path, "b", "S0", 200, 40.0, 44.0, 40_000, calls=210, output=4_200_000)
    _run(tmp_path, "c", "S0", 100, 30.0, 33.0, 30_000, calls=102, output=3_060_000)
    _run(tmp_path, "d", "S1", 50, 5.0, 6.0, 2_500, calls=60, output=60_000, inputs=1000,
         cached=400)
    pa = gf.per_action(gf.arc_runs(tmp_path))
    assert pa["S0"]["runs"] == 3
    assert pa["S0"]["billed_usd"] == {"low": 0.1, "central": 0.2, "high": 0.3}
    assert pa["S0"]["seconds"] == {"low": 100.0, "central": 200.0, "high": 300.0}
    assert pa["S0"]["calls_per_action"] == pytest.approx(1.02)
    assert pa["S0"]["output_per_call"] == {"central": 20_000, "high": 30_000}
    assert pa["S1"]["list_usd"]["central"] == pytest.approx(0.12)
    assert pa["S1"]["cached_share"] == pytest.approx(0.4)


def test_run_without_actions_is_skipped(tmp_path):
    _run(tmp_path, "a", "S0", 0, 0.0, 0.0, 10)
    assert gf.arc_runs(tmp_path) == []


def test_run_forecast_clock_bound_stop_and_guard():
    f = gf.run_forecast(RATE, 390)
    # 43,200 s / 200 s = 216 actions before the clock, in the central case
    assert f["central"]["actions"] == 216 and f["central"]["clock_bound"]
    assert f["central"]["billed_usd"] == pytest.approx(216 * 0.2)
    assert f["low"]["actions"] == 390 and not f["low"]["clock_bound"]
    # the stop and the guard: the most actions that fit (fastest rate) plus one, at the highest
    # billed and list cost per action
    assert f["stop_billed_usd"] == pytest.approx(391 * 0.3)
    assert f["guard_list_usd"] == pytest.approx(gf.GUARD_MARGIN * 391 * 0.4)
    f150 = gf.run_forecast(RATE, 150)
    assert not f150["low"]["clock_bound"] and not f150["central"]["clock_bound"]
    # at 300 s per action, 150 actions take 45,000 s, past the 43,200 s clock: 144 fit
    assert f150["high"]["actions"] == 144 and f150["high"]["clock_bound"]


def test_score_level_sums_runs_arms_and_the_reserve():
    fast = {**RATE, "seconds": {"low": 10.0, "central": 10.0, "high": 10.0}}
    dear = {**fast, "list_usd": {"low": 0.1, "central": 0.25, "high": 0.5}}
    d = gf.score_level({"S0": fast, "S1": dear}, 100, 3, ("S0", "S1"))
    m = gf.GUARD_MARGIN
    assert d["central_billed_usd"] == pytest.approx(2 * 3 * 100 * 0.2)
    assert d["stops_billed_usd"] == pytest.approx(2 * 3 * 101 * 0.3)
    assert d["guards_list_usd"] == pytest.approx(3 * m * 101 * 0.4 + 3 * m * 101 * 0.5)
    # the reserve is the largest arm guard (here S1's), for one re-run of any arm
    assert d["rerun_reserve_list_usd"] == pytest.approx(m * 101 * 0.5)
    assert d["block_usd"] == pytest.approx(d["guards_list_usd"] + m * 101 * 0.5)
    assert d["central_hours_in_sequence"] == pytest.approx(2 * 3 * 100 * 10 / 3600)
    per = gf.score_level({"S0": fast, "S1": fast}, 100, {"S0": 3, "S1": 1}, ("S0", "S1"))
    assert per["runs_per_arm"] == {"S0": 3, "S1": 1}
    assert per["central_billed_usd"] == pytest.approx(4 * 100 * 0.2)


def _row(calls_per_action=1.0, out_central=10_000, out_high=20_000, cached=0.0):
    return {"runs": 2, "billed_usd": {"low": 0.01, "central": 0.02, "high": 0.03},
            "list_usd": {"low": 0.01, "central": 0.02, "high": 0.03},
            "seconds": {"low": 10.0, "central": 20.0, "high": 30.0},
            "calls_per_action": calls_per_action,
            "output_per_call": {"central": out_central, "high": out_high},
            "cached_share": cached}


def test_g50t_estimate_token_arithmetic():
    p = pricing.price_for("gemini-3.8-flash")
    step = 88_000
    s0 = gf.g50t_estimate("S0", _row(), step)
    assert s0["calls_per_action"] == gf.S0_RETRY_CALLS_PER_ACTION
    want = (1.02 * step * p.input + 1.02 * 10_000 * p.output) / 1e6
    assert s0["central"]["list_usd"] == pytest.approx(want)
    s1 = gf.g50t_estimate("S1", _row(cached=0.5), step)
    assert s1["calls_per_action"] == 1.5
    inputs = 8000 + 1.5 * step + 0.5 * (8000 + 2 * step)
    assert s1["input_tokens_per_action"] == pytest.approx(inputs)
    assert s1["high"]["list_usd"] == pytest.approx(
        (inputs * p.input + 1.5 * 20_000 * p.output) / 1e6)
    assert s1["central"]["billed_usd"] == pytest.approx(
        (inputs * (0.5 * p.input + 0.5 * p.cached) + 1.5 * 10_000 * p.output) / 1e6)
    nk = gf.g50t_estimate("S0nk", _row(), step)
    assert nk["input_tokens_per_action"] == pytest.approx(1.02 * (step + 8000))


def test_arm_rates_raise_to_the_g50t_estimate_and_scale_seconds():
    pa = {"S0": _row(calls_per_action=1.02), "S1": _row(calls_per_action=1.2)}
    r = gf.arm_rates(pa, 88_000)
    est = gf.g50t_estimate("S1", pa["S1"], 88_000)
    assert r["S1"]["billed_usd"]["central"] == pytest.approx(est["central"]["billed_usd"])
    assert r["S1"]["list_usd"]["high"] == pytest.approx(est["high"]["list_usd"])
    assert r["S1"]["seconds"]["central"] == pytest.approx(20.0 * 1.5 / 1.2)
    assert r["S0"]["seconds"]["central"] == pytest.approx(20.0)  # 1.02 / 1.02, never below 1
    assert set(r) == {"S0", "S1", "S0nk"}
    plain = gf.arm_rates(pa)
    assert plain["S0nk"]["billed_usd"]["high"] == pytest.approx(0.03 * (1 + gf.S0NK_BLOCK_SHARE))


def test_requery_uses_the_long_context_rates_above_272k():
    short = gf.requery(1, 1, 100_000, 1, "openai-gpt-6-1-sol", "list")
    # window 100k and restored 200k at $2/M, and 8k output tokens each at $10/M
    assert short["usd"] == pytest.approx((100_000 * 2 + 200_000 * 2 + 2 * 8000 * 10) / 1e6)
    long = gf.requery(1, 1, 100_000, 3, "openai-gpt-6-1-sol", "list")
    # the restored 400k passes 272k: its input at $4/M and its output at $15/M
    assert long["usd"] == pytest.approx(
        (100_000 * 2 + 8000 * 10 + 400_000 * 4 + 8000 * 15) / 1e6)
    opus = gf.requery(1, 1, 100_000, 3, "anthropic-claude-opus-5", "batch")
    assert opus["usd"] == pytest.approx((500_000 * 2.5 + 2 * 8000 * 12.5) / 1e6)


def test_steps_per_price_key():
    own = {"openai-gpt-6-1-sol-low": 57, "openai-gpt-6-1-sol-medium": 78,
           "anthropic-claude-opus-5-high": 57}
    assert gf._steps(own, "openai-gpt-6-1-sol") == 135
    assert gf._steps(own, "openai-gpt-6-astra") == 0


def test_forecast_on_the_committed_records():
    root = gf.REPO_ROOT
    if not list((root / "results" / "arc_path").glob("*/meta.json")) or not list(
            (root / "results" / "realplay_verify").glob("*/summary.json")):
        pytest.skip("committed ARC path runs or real-play summary not present")
    f = gf.forecast(150, 3)
    assert set(f["per_action"]) >= {"S0", "S1", "S4"}
    assert f["score_level"]["recommended"]["runs_per_arm"] == {"S0": 3, "S1": 3, "S4": 1}
    assert f["score_level"]["without_control"]["arms"] == ["S0", "S1"]
    for arm in ("S0", "S1", "S4"):
        assert (f["g50t_rates"][arm]["billed_usd"]["central"]
                >= f["per_action"][arm]["billed_usd"]["central"])
        # billed stays billed: the high billed case never exceeds the high list case
        assert (f["g50t_rates"][arm]["billed_usd"]["high"]
                <= f["g50t_rates"][arm]["list_usd"]["high"] + 1e-12)
    assert f["pilots"]["actions"] == gf.PILOT_ACTIONS < 17
    assert f["pilots"]["arms"] == list(gf.PILOT_ARMS)
    cap = costs.PHASE_CAPS["1b"]              # the live cap: $1,210 since A17 (§32.1)
    assert f["phase_1b"]["cap_usd"] == cap
    assert 0 < f["phase_1b"]["headroom_usd"] < cap
    assert gf.markdown(f).startswith("# G50T causal test")

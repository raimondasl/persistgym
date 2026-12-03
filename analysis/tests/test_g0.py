"""G0 gate metrics (analysis/g0.py, PREREG §10.1)."""

import json
from types import SimpleNamespace

import pandas as pd
import pytest

from analysis import g0


def _model(rows, reserve=0.2, cap=900.0):
    frame = pd.DataFrame(rows)
    frame["midpoint"] = (frame.S0 + frame.S4) / 2
    return SimpleNamespace(arc_rows=lambda basis, role: frame, reserve=reserve,
                           caps={"1b": cap})


def _ratios(b):
    return {c: {"run_id": f"r-{c}", "b": b[c]} for c in g0.CONFIGS}


def test_cost_rule_is_d27_rule_1_with_measured_ratios():
    """F = Σ_g 2 × [L_S0 b_S0 + L_mid (b_S1 + b_S2) + L_S4 b_S4], times 1 + reserve."""
    m = _model([{"game": "a", "S0": 10.0, "S4": 30.0}, {"game": "b", "S0": 4.0, "S4": 2.0}])
    r = g0.cost_rule(m, _ratios({"S0": 0.5, "S1": 0.6, "S2": 0.7, "S4": 0.8}))
    a = 2 * (10 * 0.5 + 20 * 0.6 + 20 * 0.7 + 30 * 0.8)
    b = 2 * (4 * 0.5 + 3 * 0.6 + 3 * 0.7 + 2 * 0.8)
    assert r["F_billed"] == pytest.approx(a + b)
    assert r["F_with_reserve"] == pytest.approx(1.2 * (a + b))
    assert r["go"] and r["headroom"] == pytest.approx(900 - 1.2 * (a + b))


def test_cost_rule_fails_above_the_cap():
    m = _model([{"game": "a", "S0": 500.0, "S4": 500.0}])
    assert not g0.cost_rule(m, _ratios(dict.fromkeys(g0.CONFIGS, 1.0)))["go"]


def test_pilot_ratios_need_every_config(tmp_path):
    p = tmp_path / "costs.csv"
    p.write_text("run_id,experiment,cell_or_config,cost_usd_list,cost_usd_billed_est\n"
                 "x,arc_pilot,S0,10,8\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no arc_pilot row"):
        g0.pilot_ratios(p)


def test_the_repositorys_toggle_results():
    """Block 1's fork probe (PREREG §17.1): sol verified (20/20 vs 0/20), luna not."""
    t = g0.toggle(g0.REPO_ROOT / "results")
    assert t["gpt-6.1-sol"]["verified"] and not t["gpt-6-luna"]["verified"]


def test_pilot_ratios_leave_out_r14s_g50t_pilots(tmp_path):
    """R14's pilots (block 10-r14-pilots, PREREG §17.14) are not G0's pilots: their rows are
    skipped, so a second S4 row from them neither overwrites G0's nor is refused."""
    p = tmp_path / "costs.csv"
    rows = ["run_id,experiment,cell_or_config,cost_usd_list,cost_usd_billed_est,notes"]
    rows += [f"p-{c},arc_pilot,{c},10,8,approved_block=1-pilots;" for c in g0.CONFIGS]
    rows += ["r14-S4,arc_pilot,S4,2,1,approved_block=10-r14-pilots; seed 1"]
    p.write_text("\n".join(rows) + "\n", encoding="utf-8")
    got = g0.pilot_ratios(p)
    assert {c: got[c]["run_id"] for c in g0.CONFIGS} == {c: f"p-{c}" for c in g0.CONFIGS}


def test_gemini_leaves_out_r14s_g50t_pilot_folders(tmp_path):
    """A G50T pilot folder of R14 (sorted after G0's) does not replace G0's pilot of its
    config in the S0-S2 check."""
    def folder(name, config, block):
        d = tmp_path / "arc_pilot" / name
        d.mkdir(parents=True)
        meta = {"run_id": name, "experiment": "arc_pilot", "cell_or_config": config,
                "approved_block": block, "exit_reason": "NORMAL_ENDING_BLINDED",
                "service_tiers_served": {"standard": 3}, "n_compactions": 1,
                "reasoning_effort": {"thinking_level": "high"}}
        (d / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    for c in ("S0", "S1", "S2"):
        folder(f"20261002T000000Z-{c}-r11l-s1", c, "1-pilots")
    folder("20261203T000000Z-S1-g50t-s1", "S1", "10-r14-pilots")
    got = g0.gemini(tmp_path)
    assert got["configs"]["S1"]["run_id"] == "20261002T000000Z-S1-r11l-s1"
    assert got["go"]

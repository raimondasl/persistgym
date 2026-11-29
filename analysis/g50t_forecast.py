"""What a causal test of G50T's memory loss would cost and take ($0; docs/g50t-causal-design.md).

Two kinds of design are costed. Every input is a committed record, or a price with its source
and date.

**1. Score-level runs** of this study's own ARC configurations (S0, S1, S2, S4, and a planned
S0 variant with a pinned block of dropped replies, "S0nk") on G50T with Gemini 3.8 Flash at
high thinking.
- **Path figures.** Per action, cost and wall-clock time come from the ARC path runs:
  `meta.json` (`cost_usd`, `wall_clock_s`, `tokens`, `n_calls`) and `scorecard.json`
  (`environments[0].runs[0].actions`) under `results/arc_path/`. Per configuration, the low,
  central and high cases are the minimum, median and maximum over runs.
- **G50T-specific token arithmetic** raises any case the path games understate. A G50T step
  shows 7 frames, about 88k tokens (7 x the Gemini fit's tokens per frame in
  `results/realplay_verify/<run>/summary.json`).
  - S0 holds that one step per call, because two such steps pass its 175,000-character cap.
  - S1, S2 and S4 summarize, or compact, once a call's total passes 175k tokens. After a
    summary the next call holds one step, and the call after that holds two and trips the
    trigger. So on G50T a summary call (about two steps of input) comes about every second
    action: 1.5 calls per action, against about 1.2 on the path games.
  - The output per call, and the cached share of the input, are the path runs' own (median
    for the central case, maximum for the high case). The prices are `arc/pricing.py`'s.
  - Each arm's central and high cost per action is the larger of the path figure and this
    estimate. Its seconds per action are scaled by G50T's calls per action against the path
    runs'.
- **Scopes.** A run ends at the first of these:
  - the scope's action limit (`--actions`). Level 1's budget is 390, and 150 is the earlier
    secondary reading of amendment R5;
  - the 12-hour clock;
  - clearing level 1.

  The forecast assumes that every run uses all the actions that fit. That is the costliest
  case. A run that clears level 1 early costs less.
- **The stop and the guard.** The registered ARC cost guard counts list cost with no cache
  discount (patch 0010), and it checks after each step, so a run can pass its stop by one
  action. A run's stop is its arm's highest billed cost per action x (actions + 1). Its guard
  is `GUARD_MARGIN` x the same at the highest list cost, so a run near its costliest case is
  not cut short. The block is the sum of every run's guard, plus the largest guard as a
  reserve for one error re-run (D19).
- **Pilots** play `PILOT_ACTIONS` actions per arm, fewer than the shortest level-1 solution
  (17, found by option C's scratch probe), so no pilot can clear level 1. They are costed by
  the same rules.

**2. A decision-level re-query** of the published runs' own model settings at their matched
steps. The window arm is the recorded one-step window, and the restored arm adds dropped
steps.
- Each setting is priced at its own matched steps (`matched_steps.per_config`, all 9 games).
- Tokens per call: one 7-frame step is about 7 x the fitted tokens per frame.
- Prices are list and Batch prices, with their URLs and the date they were checked
  (`REQUERY_PRICES`). Above 272k input tokens, OpenAI charges a higher input and output rate.
- The output allowance per call is `REQUERY_OUTPUT_TOKENS`.

    uv run python -I analysis/g50t_forecast.py [--actions 150] [--runs 3] [--no-write]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):  # script form under -I: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arc import pricing
from common import costs, runmeta

REPO_ROOT = Path(__file__).resolve().parents[1]
CLOCK_S = 12 * 3600
LEVEL1_BUDGET = 390  # 5 x G50T's level-1 baseline of 78 (the harness's multiplier)
ARMS = ("S0", "S1", "S2", "S4", "S0nk")
S0NK_BLOCK_SHARE = 0.035  # a 2-8k-token block on a context of about 165k input tokens
SUMMARY_ARMS = ("S1", "S2", "S4")  # summarize or compact once a call's total passes 175k
G50T_FRAMES_PER_STEP = 7
G50T_SUMMARY_CALLS_PER_ACTION = 0.5
BRIDGE_TOKENS = 8000  # a summary bridge or a pinned block, at most about this size
S0_RETRY_CALLS_PER_ACTION = 1.02  # the path S0 runs' calls per action (retries)
GUARD_MARGIN = 1.2  # a run's guard sits 20% above its costliest case
PILOT_ACTIONS = 15  # below the 17-action shortest level-1 solution, so a pilot cannot clear
PILOT_ARMS = ("S4", "S0", "S1")
PUBLISHED_G50T = {  # docs/background.md §4, Gemini 3.8 Flash high, public set, list (no cache)
    "standard": {"list_usd": 73.30, "actions": 390},
    "adapter": {"list_usd": 181.49, "actions": 929},
}
GEMINI_DEADLINE = "2026-12-31"  # https://aistudio.google.com/docs/pricing, checked 2026-11-29
REQUERY_OUTPUT_TOKENS = 8000
REQUERY_PRICES = {  # USD per 1M tokens: (input, input above 272k, output, output above 272k)
    # https://developers.openai.com/api/docs/pricing and ?latest-pricing=batch, checked 2026-11-29
    "openai-gpt-6-1-sol": {"list": (2.0, 4.0, 10.0, 15.0), "batch": (1.0, 2.0, 5.0, 7.5)},
    "openai-gpt-6-astra": {"list": (10.0, 20.0, 50.0, 75.0), "batch": (5.0, 10.0, 25.0, 37.5)},
    # https://platform.claude.com/docs/en/about-claude/pricing, checked 2026-11-29 (no 272k tier)
    "anthropic-claude-opus-5": {"list": (5.0, 5.0, 25.0, 25.0),
                                "batch": (2.5, 2.5, 12.5, 12.5)},
}
REQUERY_SETTINGS = {  # price key -> the published settings it covers (summary.json config ids)
    "openai-gpt-6-1-sol": ("openai-gpt-6-1-sol-low", "openai-gpt-6-1-sol-medium"),
    "openai-gpt-6-astra": ("openai-gpt-6-astra-high", "openai-gpt-6-astra-low"),
    "anthropic-claude-opus-5": ("anthropic-claude-opus-5-high",),
}
LONG_CONTEXT_TOKENS = 272_000


def arc_runs(root: Path = REPO_ROOT) -> list[dict]:
    """ARC path runs: configuration, actions, cost, wall clock, calls and token profile."""
    out = []
    for meta_path in sorted((root / "results" / "arc_path").glob("*/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        card = json.loads((meta_path.parent / "scorecard.json").read_text(encoding="utf-8"))
        actions = card["environments"][0]["runs"][0]["actions"]
        if not actions:
            continue
        tokens = meta.get("tokens") or {}
        calls = meta.get("n_calls") or 0
        out.append({
            "run_id": meta["run_id"], "config": meta["cell_or_config"], "actions": actions,
            "billed_usd": meta["cost_usd"]["billed_est"], "list_usd": meta["cost_usd"]["list"],
            "wall_s": meta["wall_clock_s"], "exit_reason": meta["exit_reason"], "calls": calls,
            "output_per_call": tokens.get("output_tokens", 0) / calls if calls else 0.0,
            "cached_share": (tokens.get("cached_input_tokens", 0) / tokens["input_tokens"]
                             if tokens.get("input_tokens") else 0.0)})
    return out


def per_action(runs: list[dict]) -> dict:
    """Per configuration: cost and seconds per action (low / central / high) and the profile."""
    out = {}
    for config in sorted({r["config"] for r in runs}):
        rs = [r for r in runs if r["config"] == config]
        row = {"runs": len(rs)}
        for key, field in (("billed_usd", "billed_usd"), ("list_usd", "list_usd"),
                           ("seconds", "wall_s")):
            vals = [r[field] / r["actions"] for r in rs]
            row[key] = {"low": min(vals), "central": statistics.median(vals),
                        "high": max(vals)}
        row["calls_per_action"] = statistics.median(r["calls"] / r["actions"] for r in rs)
        row["output_per_call"] = {"central": statistics.median(r["output_per_call"] for r in rs),
                                  "high": max(r["output_per_call"] for r in rs)}
        row["cached_share"] = statistics.median(r["cached_share"] for r in rs)
        out[config] = row
    return out


def g50t_estimate(arm: str, row: dict, step_tokens: float) -> dict:
    """One arm's G50T cost per action and calls per action, by token arithmetic."""
    p = pricing.price_for("gemini-3.8-flash")
    if arm in SUMMARY_ARMS:
        calls = 1 + G50T_SUMMARY_CALLS_PER_ACTION
        action_in = BRIDGE_TOKENS + 1.5 * step_tokens  # one step, then two
        summary_in = BRIDGE_TOKENS + 2 * step_tokens
        inputs = action_in + G50T_SUMMARY_CALLS_PER_ACTION * summary_in
    else:
        calls = S0_RETRY_CALLS_PER_ACTION
        inputs = calls * (step_tokens + (BRIDGE_TOKENS if arm == "S0nk" else 0))
    cached = row["cached_share"]
    out = {"calls_per_action": calls, "input_tokens_per_action": inputs}
    for case in ("central", "high"):
        output = calls * row["output_per_call"][case]
        listed = (inputs * p.input + output * p.output) / 1e6
        billed = (inputs * ((1 - cached) * p.input + cached * p.cached)
                  + output * p.output) / 1e6
        out[case] = {"list_usd": listed, "billed_usd": billed}
    return out


def arm_rates(pa: dict, step_tokens: float | None = None) -> dict:
    """Per arm: the path figures, raised by the G50T estimate where it is higher."""
    base = {arm: pa[arm] for arm in ("S0", "S1", "S2", "S4") if arm in pa}
    if "S0" in pa:
        s0 = pa["S0"]
        base["S0nk"] = {**s0, **{k: {c: v * (1 + S0NK_BLOCK_SHARE) for c, v in s0[k].items()}
                                 for k in ("billed_usd", "list_usd")}}
    if step_tokens is None:
        return base
    rates = {}
    for arm, row in base.items():
        est = g50t_estimate(arm, row, step_tokens)
        scale = max(est["calls_per_action"] / row["calls_per_action"], 1.0)
        rates[arm] = {
            "runs": row["runs"], "g50t_estimate": est,
            "billed_usd": {"low": row["billed_usd"]["low"],
                           "central": max(row["billed_usd"]["central"],
                                          est["central"]["billed_usd"]),
                           "high": max(row["billed_usd"]["high"], est["high"]["billed_usd"])},
            "list_usd": {"low": row["list_usd"]["low"],
                         "central": max(row["list_usd"]["central"], est["central"]["list_usd"]),
                         "high": max(row["list_usd"]["high"], est["high"]["list_usd"])},
            "seconds": {c: v * scale for c, v in row["seconds"].items()},
        }
    return rates


def run_forecast(rate: dict, actions: int) -> dict:
    """One run that uses all its actions: what fits before the clock, its cost and its stop."""
    out = {}
    for case in ("low", "central", "high"):
        seconds = rate["seconds"][case]
        played = min(actions, int(CLOCK_S // seconds))
        out[case] = {"actions": played, "clock_bound": played < actions,
                     "hours": played * seconds / 3600,
                     "billed_usd": played * rate["billed_usd"][case],
                     "list_usd": played * rate["list_usd"][case]}
    # The costliest case per run: the fastest rate lets the most actions fit.
    most = min(actions, int(CLOCK_S // rate["seconds"]["low"]))
    out["stop_billed_usd"] = (most + 1) * rate["billed_usd"]["high"]
    out["guard_list_usd"] = GUARD_MARGIN * (most + 1) * rate["list_usd"]["high"]
    return out


def score_level(rates: dict, actions: int, runs: int | dict, arms: tuple[str, ...]) -> dict:
    """A design: `runs` is one count for every arm, or a count per arm."""
    n = runs if isinstance(runs, dict) else {arm: runs for arm in arms}
    per_arm = {arm: run_forecast(rates[arm], actions) for arm in arms}
    guards = sum(n[arm] * per_arm[arm]["guard_list_usd"] for arm in arms)
    reserve = max(per_arm[arm]["guard_list_usd"] for arm in arms)  # one re-run, any arm
    return {"actions": actions, "runs_per_arm": n, "arms": list(arms), "per_arm": per_arm,
            "central_billed_usd": sum(n[a] * per_arm[a]["central"]["billed_usd"] for a in arms),
            "stops_billed_usd": sum(n[a] * per_arm[a]["stop_billed_usd"] for a in arms),
            "guards_list_usd": guards, "rerun_reserve_list_usd": reserve,
            "block_usd": guards + reserve,
            "central_hours_in_sequence": sum(n[a] * per_arm[a]["central"]["hours"]
                                             for a in arms)}


def requery(steps: int, samples: int, step_tokens: float, extra_steps: int,
            setting: str, tier: str = "batch") -> dict:
    """The window arm: the recorded one-step window. The restored arm: plus `extra_steps`."""
    p_in, p_in_long, p_out, p_out_long = REQUERY_PRICES[setting][tier]

    def call(tokens: float) -> float:
        long = tokens > LONG_CONTEXT_TOKENS
        return (tokens * (p_in_long if long else p_in)
                + REQUERY_OUTPUT_TOKENS * (p_out_long if long else p_out)) / 1e6

    window, restored = step_tokens, step_tokens * (1 + extra_steps)
    return {"setting": setting, "tier": tier, "steps": steps, "samples": samples,
            "window_tokens": window, "restored_tokens": restored,
            "usd": steps * samples * (call(window) + call(restored))}


def phase_1b(root: Path = REPO_ROOT) -> dict:
    rows = costs.read_rows(root / "results" / "costs.csv")
    spent = costs.spend_by_phase(rows)["1b"]
    return {"cap_usd": costs.PHASE_CAPS["1b"], "spent_usd": spent,
            "headroom_usd": costs.PHASE_CAPS["1b"] - spent}


def step_tokens(root: Path = REPO_ROOT) -> dict:
    """Tokens of one 7-frame step per configuration, and matched steps per configuration."""
    runs = sorted((root / "results" / "realplay_verify").glob("*/summary.json"))
    summary = json.loads(runs[-1].read_text(encoding="utf-8"))
    fits = summary["measured_context"]["configurations"]
    return {"source": str(runs[-1].relative_to(root)).replace("\\", "/"),
            "per_config": {c: G50T_FRAMES_PER_STEP * v["fit"]["per_frame"] + v["fit"]["overhead"]
                           for c, v in fits.items() if v.get("fit")},
            "matched_steps_per_config": summary["matched_steps"]["per_config"]}


def _steps(own: dict, price_key: str) -> int:
    return sum(own.get(c, 0) for c in REQUERY_SETTINGS[price_key])


def forecast(actions: int, runs: int, root: Path = REPO_ROOT) -> dict:
    pa = per_action(arc_runs(root))
    tokens = step_tokens(root)
    rates = arm_rates(pa, tokens["per_config"]["google-gemini-3-8-flash-high"])
    sol = tokens["per_config"]["openai-gpt-6-1-sol-medium"]
    own = tokens["matched_steps_per_config"]
    recommended = {"S0": runs, "S1": runs, "S4": 1}
    return {
        "per_action": pa,
        "g50t_rates": rates,
        "published_g50t": {k: {**v, "list_usd_per_action": v["list_usd"] / v["actions"]}
                           for k, v in PUBLISHED_G50T.items()},
        "score_level": {
            "recommended": score_level(rates, actions, recommended, ("S0", "S1", "S4")),
            "without_control": score_level(rates, actions, runs, ("S0", "S1")),
            "control_x3": score_level(rates, actions, runs, ("S0", "S1", "S4")),
            "with_pinned": score_level(rates, actions, {**recommended, "S0nk": runs},
                                       ("S0", "S1", "S4", "S0nk")),
            "level1_budget": score_level(rates, LEVEL1_BUDGET, recommended, ("S0", "S1", "S4")),
        },
        "requery": {
            "step_tokens": tokens,
            "sol_one_step_back": requery(_steps(own, "openai-gpt-6-1-sol"), 5, sol, 1,
                                         "openai-gpt-6-1-sol"),
            "sol_three_steps_back": requery(_steps(own, "openai-gpt-6-1-sol"), 5, sol, 3,
                                            "openai-gpt-6-1-sol"),
            "each_setting_own_steps_three_back": {
                s: requery(_steps(own, s), 5, sol, 3, s) for s in REQUERY_PRICES},
        },
        "pilots": score_level(rates, PILOT_ACTIONS, 1, PILOT_ARMS),
        "phase_1b": phase_1b(root),
        "gemini_deadline": GEMINI_DEADLINE,
    }


def markdown(f: dict) -> str:
    lines = ["# G50T causal test: cost and time forecast ($0)", "",
             "Per action, from this study's ARC path runs (low / central / high over runs):", "",
             "| Config | Runs | Billed $/action | Seconds/action | Calls/action |",
             "|---|---:|---|---|---:|"]
    for c, r in f["per_action"].items():
        b, s = r["billed_usd"], r["seconds"]
        lines.append(f"| {c} | {r['runs']} | {b['low']:.3f} / {b['central']:.3f} / "
                     f"{b['high']:.3f} | {s['low']:.0f} / {s['central']:.0f} / "
                     f"{s['high']:.0f} | {r['calls_per_action']:.2f} |")
    lines += ["", "G50T rates per arm (path figures raised by the G50T token arithmetic):", "",
              ("| Arm | Billed $/action (central / high) | List $/action high | "
               "Seconds/action central |"), "|---|---|---:|---:|"]
    for a, r in f["g50t_rates"].items():
        lines.append(f"| {a} | {r['billed_usd']['central']:.3f} / {r['billed_usd']['high']:.3f}"
                     f" | {r['list_usd']['high']:.3f} | {r['seconds']['central']:.0f} |")
    lines += ["", "Score-level designs (every run uses all the actions that fit, 12-hour clock):",
              "",
              ("| Design | Runs per arm | Actions | Central billed $ | Stops billed $ | "
               "Block (guards + re-run reserve) $ | Central hours in sequence |"),
              "|---|---|---:|---:|---:|---:|---:|"]
    for name, d in f["score_level"].items():
        n = ", ".join(f"{a} x{d['runs_per_arm'][a]}" for a in d["arms"])
        lines.append(f"| {name} | {n} | {d['actions']} | {d['central_billed_usd']:.0f} | "
                     f"{d['stops_billed_usd']:.0f} | {d['block_usd']:.0f} | "
                     f"{d['central_hours_in_sequence']:.0f} |")
    lines += ["", "Actions that fit before the clock, central case:", ""]
    for name, d in f["score_level"].items():
        fits = ", ".join(f"{a} {v['central']['actions']}"
                         + (" (clock)" if v["central"]["clock_bound"] else "")
                         for a, v in d["per_arm"].items())
        lines.append(f"- {name}: {fits}")
    pl = f["pilots"]
    lines += ["", (f"Pilots ({pl['actions']} actions each, {', '.join(pl['arms'])}): "
                   f"${pl['central_billed_usd']:.1f} central, ${pl['stops_billed_usd']:.1f} by "
                   f"their stops, guards ${pl['guards_list_usd']:.1f} (list).")]
    rq = f["requery"]
    lines += ["", ("Decision-level re-query (Batch prices, 8k output tokens per call, every step "
                   "priced as one 7-frame window):"), ""]
    for name in ("sol_one_step_back", "sol_three_steps_back"):
        r = rq[name]
        lines.append(f"- {name}: the two GPT-6.1 Sol settings' {r['steps']} matched steps "
                     f"(all 9 games) x {r['samples']} samples, restored arm "
                     f"{r['restored_tokens'] / 1000:.0f}k tokens: ${r['usd']:.0f}")
    total = 0.0
    for s, r in rq["each_setting_own_steps_three_back"].items():
        total += r["usd"]
        lines.append(f"- {s}, its own {r['steps']} matched steps, three steps back: "
                     f"${r['usd']:.0f}")
    lines.append(f"- all three, each at its own steps: ${total:.0f}")
    p = f["phase_1b"]
    lines += ["", (f"Phase 1b: ${p['spent_usd']:.2f} spent of ${p['cap_usd']:.0f}, headroom "
                   f"${p['headroom_usd']:.2f}. Gemini runs must finish before "
                   f"{f['gemini_deadline']}.")]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--actions", type=int, default=150)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.now(UTC)
    f = forecast(a.actions, a.runs)
    print(markdown(f))
    if a.no_write:
        return 0
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    out = REPO_ROOT / "results" / "g50t_forecast" / run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "forecast.json").write_text(json.dumps(f, indent=2) + "\n", encoding="utf-8",
                                       newline="\n")
    (out / "forecast.md").write_text(markdown(f), encoding="utf-8", newline="\n")
    runmeta.write_meta(
        out, git=runmeta.git_state(), experiment="g50t_forecast", run_id=run_id,
        cell_or_config="R14 draft",
        config={"actions": a.actions, "runs_per_arm": a.runs, "clock_s": CLOCK_S,
                "s0nk_block_share": S0NK_BLOCK_SHARE, "bridge_tokens": BRIDGE_TOKENS,
                "guard_margin": GUARD_MARGIN, "pilot_actions": PILOT_ACTIONS,
                "g50t_summary_calls_per_action": G50T_SUMMARY_CALLS_PER_ACTION,
                "requery_prices": REQUERY_PRICES,
                "requery_output_tokens": REQUERY_OUTPUT_TOKENS,
                "price_source_date": "2026-11-29"},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=None,
        repeat_index=0, seeds={}, started_utc=now.isoformat(timespec="seconds"),
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=None, outputs=["forecast.json", "forecast.md", "meta.json"],
        paid_calls=0)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

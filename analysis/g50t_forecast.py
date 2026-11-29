"""What a causal test of G50T's memory loss would cost and take ($0; docs/g50t-causal-design.md).

Two kinds of design are costed. Every input is a committed record, or a price with its source
and date.

**1. Score-level runs** of this study's own ARC configurations (S0, S1, S2, S4, and a planned
S0 variant with a pinned block of dropped replies, "S0nk") on G50T with Gemini 3.8 Flash at
high thinking.
- Per action, cost and wall-clock time come from the counted ARC path runs: `meta.json`
  (`cost_usd`, `wall_clock_s`) and `scorecard.json` (`environments[0].runs[0].actions`) under
  `results/arc_path/`.
- Per configuration, the low, central and high cases are the minimum, median and maximum over
  runs. G50T's published Standard and Adapter runs cost about the same per action as the path
  games' published runs, so the path games stand in for G50T. Those published figures are
  $73.30 for 390 actions and $181.49 for 929, in `docs/background.md` §4.
- S0nk is S0 plus a block of at most `S0NK_BLOCK_SHARE` of the input.
- A run ends at the first of these:
  - the scope's action limit (`--actions`; level 1's budget is 390, and 150 is the earlier
    secondary reading of amendment R5);
  - the 12-hour clock;
  - clearing level 1, if level 1 is the scope.
- The forecast assumes every run fails, so each run plays all the actions that fit. That is
  the worst case. A run that clears level 1 early costs less.
- The block is every run's high cost, plus one action's high cost per run, because the cost
  guard checks after each step.

**2. A decision-level re-query** of the published runs' own model settings at G50T's matched
steps. Arm A is the recorded one-step window. Arm B adds the dropped steps.
- Tokens per call: one 7-frame step is about 7 x the fitted tokens per frame
  (`results/realplay_verify/<run>/summary.json`, `measured_context.configurations[*].fit`).
- Prices are list and Batch prices with their URLs and the date they were checked
  (`REQUERY_PRICES`).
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

from common import costs, runmeta

REPO_ROOT = Path(__file__).resolve().parents[1]
CLOCK_S = 12 * 3600
LEVEL1_BUDGET = 390  # 5 x G50T's level-1 baseline of 78 (the harness's multiplier)
ARMS = ("S0", "S1", "S2", "S4", "S0nk")
S0NK_BLOCK_SHARE = 0.035  # a 2-8k-token block on a context of about 165k input tokens
PUBLISHED_G50T = {  # docs/background.md §4, Gemini 3.8 Flash high, public set, list (no cache)
    "standard": {"list_usd": 73.30, "actions": 390},
    "adapter": {"list_usd": 181.49, "actions": 929},
}
GEMINI_DEADLINE = "2026-12-31"  # https://aistudio.google.com/docs/pricing, checked 2026-11-29
REQUERY_OUTPUT_TOKENS = 8000
REQUERY_PRICES = {  # USD per 1M tokens: input up to 272k, input above 272k, output
    # https://developers.openai.com/api/docs/pricing and ?latest-pricing=batch, checked 2026-11-29
    "openai-gpt-6-1-sol": {"list": (2.0, 4.0, 10.0), "batch": (1.0, 2.0, 5.0)},
    "openai-gpt-6-astra": {"list": (10.0, 20.0, 50.0), "batch": (5.0, 10.0, 25.0)},
    # https://platform.claude.com/docs/en/about-claude/pricing, checked 2026-11-29 (no 272k tier)
    "anthropic-claude-opus-5": {"list": (5.0, 5.0, 25.0), "batch": (2.5, 2.5, 12.5)},
}
LONG_CONTEXT_TOKENS = 272_000


def arc_runs(root: Path = REPO_ROOT) -> list[dict]:
    """Counted and uncounted ARC path runs: configuration, actions, cost and wall clock."""
    out = []
    for meta_path in sorted((root / "results" / "arc_path").glob("*/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        card = json.loads((meta_path.parent / "scorecard.json").read_text(encoding="utf-8"))
        actions = card["environments"][0]["runs"][0]["actions"]
        if not actions:
            continue
        out.append({"run_id": meta["run_id"], "config": meta["cell_or_config"],
                    "actions": actions, "billed_usd": meta["cost_usd"]["billed_est"],
                    "list_usd": meta["cost_usd"]["list"],
                    "wall_s": meta["wall_clock_s"], "exit_reason": meta["exit_reason"]})
    return out


def per_action(runs: list[dict]) -> dict:
    """Per configuration: billed $, list $ and seconds per action, as low / central / high."""
    out = {}
    for config in sorted({r["config"] for r in runs}):
        rs = [r for r in runs if r["config"] == config]
        row = {"runs": len(rs)}
        for key, field in (("billed_usd", "billed_usd"), ("list_usd", "list_usd"),
                           ("seconds", "wall_s")):
            vals = [r[field] / r["actions"] for r in rs]
            row[key] = {"low": min(vals), "central": statistics.median(vals),
                        "high": max(vals)}
        out[config] = row
    return out


def arm_rates(pa: dict) -> dict:
    rates = {arm: pa[arm] for arm in ("S0", "S1", "S2", "S4") if arm in pa}
    if "S0" in pa:
        s0 = pa["S0"]
        rates["S0nk"] = {"runs": s0["runs"], "seconds": s0["seconds"],
                         **{k: {c: v * (1 + S0NK_BLOCK_SHARE) for c, v in s0[k].items()}
                            for k in ("billed_usd", "list_usd")}}
    return rates


def run_forecast(rate: dict, actions: int) -> dict:
    """One failing run: the actions that fit before the clock, and its cost, per case."""
    out = {}
    for case in ("low", "central", "high"):
        seconds = rate["seconds"][case]
        played = min(actions, int(CLOCK_S // seconds))
        out[case] = {"actions": played, "clock_bound": played < actions,
                     "hours": played * seconds / 3600,
                     "billed_usd": played * rate["billed_usd"][case],
                     "list_usd": played * rate["list_usd"][case]}
    # The costliest case per run: the cheapest-time rate lets the most actions fit.
    worst_actions = min(actions, int(CLOCK_S // rate["seconds"]["low"]))
    out["stop_billed_usd"] = (worst_actions + 1) * rate["billed_usd"]["high"]
    return out


def score_level(rates: dict, actions: int, runs: int | dict, arms: tuple[str, ...]) -> dict:
    """A design: `runs` is one count for every arm, or a count per arm."""
    n = runs if isinstance(runs, dict) else {arm: runs for arm in arms}
    per_arm = {arm: run_forecast(rates[arm], actions) for arm in arms}
    block = sum(n[arm] * per_arm[arm]["stop_billed_usd"] for arm in arms)
    central = sum(n[arm] * per_arm[arm]["central"]["billed_usd"] for arm in arms)
    hours = sum(n[arm] * per_arm[arm]["central"]["hours"] for arm in arms)
    return {"actions": actions, "runs_per_arm": n, "arms": list(arms), "per_arm": per_arm,
            "central_billed_usd": central, "block_billed_usd": block,
            "central_hours_in_sequence": hours}


def requery(steps: int, samples: int, step_tokens: float, extra_steps: int,
            setting: str, tier: str = "batch") -> dict:
    """Arm A: the recorded one-step window. Arm B: plus `extra_steps` dropped steps."""
    p_in, p_in_long, p_out = REQUERY_PRICES[setting][tier]

    def call(tokens: float) -> float:
        rate = p_in_long if tokens > LONG_CONTEXT_TOKENS else p_in
        return (tokens * rate + REQUERY_OUTPUT_TOKENS * p_out) / 1e6

    a_tokens, b_tokens = step_tokens, step_tokens * (1 + extra_steps)
    per_step = samples * (call(a_tokens) + call(b_tokens))
    return {"setting": setting, "tier": tier, "steps": steps, "samples": samples,
            "arm_a_tokens": a_tokens, "arm_b_tokens": b_tokens,
            "usd": steps * per_step}


def phase_1b(root: Path = REPO_ROOT) -> dict:
    rows = costs.read_rows(root / "results" / "costs.csv")
    spent = costs.spend_by_phase(rows)["1b"]
    return {"cap_usd": costs.PHASE_CAPS["1b"], "spent_usd": spent,
            "headroom_usd": costs.PHASE_CAPS["1b"] - spent}


def step_tokens(root: Path = REPO_ROOT) -> dict:
    """Tokens of one 7-frame step per G50T configuration, from the latest real-play summary."""
    runs = sorted((root / "results" / "realplay_verify").glob("*/summary.json"))
    summary = json.loads(runs[-1].read_text(encoding="utf-8"))
    fits = summary["measured_context"]["configurations"]
    return {"source": str(runs[-1].relative_to(root)).replace("\\", "/"),
            "per_config": {c: 7 * v["fit"]["per_frame"] + v["fit"]["overhead"]
                           for c, v in fits.items() if v.get("fit")}}


def forecast(actions: int, runs: int, root: Path = REPO_ROOT) -> dict:
    pa = per_action(arc_runs(root))
    rates = arm_rates(pa)
    tokens = step_tokens(root)
    sol_tokens = tokens["per_config"]["openai-gpt-6-1-sol-medium"]
    return {
        "per_action": pa,
        "published_g50t": {k: {**v, "list_usd_per_action": v["list_usd"] / v["actions"]}
                           for k, v in PUBLISHED_G50T.items()},
        "score_level": {
            "recommended": score_level(rates, actions, {"S0": runs, "S1": runs, "S4": 1},
                                       ("S0", "S1", "S4")),
            "minimal": score_level(rates, actions, runs, ("S0", "S1")),
            "with_control": score_level(rates, actions, runs, ("S0", "S1", "S4")),
            "with_pinned": score_level(rates, actions, runs, ("S0", "S1", "S0nk")),
            "level1_budget": score_level(rates, LEVEL1_BUDGET, runs, ("S0", "S1")),
        },
        "requery": {
            "step_tokens": tokens,
            "sol_one_step_back": requery(135, 5, sol_tokens, 1, "openai-gpt-6-1-sol"),
            "sol_three_steps_back": requery(135, 5, sol_tokens, 3, "openai-gpt-6-1-sol"),
            "all_g50t_settings_three_steps_back": {
                s: requery(336, 5, sol_tokens, 3, s) for s in REQUERY_PRICES},
        },
        "phase_1b": phase_1b(root),
        "gemini_deadline": GEMINI_DEADLINE,
    }


def markdown(f: dict) -> str:
    lines = ["# G50T causal test: cost and time forecast ($0)", "",
             "Per action, from this study's ARC path runs (low / central / high over runs):", "",
             "| Config | Runs | Billed $/action | Seconds/action |", "|---|---:|---|---|"]
    for c, r in f["per_action"].items():
        b, s = r["billed_usd"], r["seconds"]
        lines.append(f"| {c} | {r['runs']} | {b['low']:.3f} / {b['central']:.3f} / "
                     f"{b['high']:.3f} | {s['low']:.0f} / {s['central']:.0f} / {s['high']:.0f} |")
    lines += ["", "Score-level designs (every run assumed to fail, 12-hour clock):", "",
              ("| Design | Runs per arm | Actions | Central billed $ | Block (stops) $ | "
               "Central hours in sequence |"),
              "|---|---|---:|---:|---:|---:|"]
    for name, d in f["score_level"].items():
        n = ", ".join(f"{a} x{d['runs_per_arm'][a]}" for a in d["arms"])
        lines.append(f"| {name} | {n} | {d['actions']} | {d['central_billed_usd']:.0f} | "
                     f"{d['block_billed_usd']:.0f} | {d['central_hours_in_sequence']:.0f} |")
    lines += ["", "Actions that fit before the clock, central case, at each scope:", ""]
    for name, d in f["score_level"].items():
        fits = ", ".join(f"{a} {v['central']['actions']}"
                         + (" (clock)" if v["central"]["clock_bound"] else "")
                         for a, v in d["per_arm"].items())
        lines.append(f"- {name}: {fits}")
    rq = f["requery"]
    lines += ["", "Decision-level re-query (Batch prices, 8k output tokens per call):", ""]
    for name in ("sol_one_step_back", "sol_three_steps_back"):
        r = rq[name]
        lines.append(f"- {name}: the two GPT-6.1 Sol settings' {r['steps']} matched steps "
                     f"(all 9 games) x {r['samples']} samples, arm B "
                     f"{r['arm_b_tokens'] / 1000:.0f}k tokens: ${r['usd']:.0f}")
    for s, r in rq["all_g50t_settings_three_steps_back"].items():
        lines.append(f"- 336 steps (G50T's count) at {s}'s price, three steps back: "
                     f"${r['usd']:.0f}")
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
                "s0nk_block_share": S0NK_BLOCK_SHARE, "requery_prices": REQUERY_PRICES,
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

"""Gemini 3.8 Flash's own G50T Standard window, measured from its published recording ($0).

A precondition of amendment R14 (docs/g50t-causal-design.md, "$0 checks before any paid
run"). Route A measured the window at G50T's matched steps in five other model settings'
published runs. R14 tests Gemini 3.8 Flash, so this script asks whether Gemini's own published
G50T Standard run also held one step.

- **Input.** The high-thinking G50T recordings, Standard (session 0d230966) and Provider
  Adapter (323ceca8). The researcher approved fetching them on 2026-11-30. They were fetched
  once through `arc.public.client.PoliteClient` and cached under `$PERSISTGYM_RAW_DIR`.
- **The fit.** Gemini 3.8 Flash high's token fit from the route A run
  (`results/realplay_verify/<run>/summary.json`, `measured_context.configurations`): tokens
  per shown frame, per reply unit, and an overhead, fitted on its other 10 Standard recordings.
  The fit is not refitted here.
- **The method.** Each call of the Standard recording is measured with
  `arc.realplay.context.measure_run`: the number of newest steps whose predicted tokens match
  the call's recorded input within a quarter frame (SPEC D10). The Adapter recording has no
  Standard window and is only summarized (its actions and levels).

    PERSISTGYM_RAW_DIR=<raw dir with the cache> uv run python -I analysis/g50t_gemini_window.py
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):  # script form under -I: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arc.realplay import context, io
from common import runmeta

REPO_ROOT = Path(__file__).resolve().parents[1]
GAME = "g50t-5849a774"
STANDARD = "0d230966-f913-4751-9154-7ae73ad4102b"
ADAPTER = "323ceca8-0839-49a8-b26f-6a41b65bcd29"
CONFIG = "google-gemini-3-8-flash-high"


def _route_a_summary(root: Path) -> tuple[dict, Path]:
    runs = sorted((root / "results" / "realplay_verify").glob("*/summary.json"))
    return json.loads(runs[-1].read_text(encoding="utf-8")), runs[-1]


def other_runs_max_frames(root: Path = REPO_ROOT) -> int:
    """The most frames any call held in route A's other G50T Standard runs."""
    summary, _ = _route_a_summary(root)
    return max(r["frames_held"]["max"]
               for r in summary["measured_context"]["g50t_runs"].values()
               if r["config"] != CONFIG)


def stored_fit(root: Path = REPO_ROOT) -> tuple[context.Fit, str]:
    summary, path = _route_a_summary(root)
    f = summary["measured_context"]["configurations"][CONFIG]["fit"]
    fit = context.Fit(config=f["config"], unit=f["unit"], overhead=f["overhead"],
                      per_frame=f["per_frame"], per_unit=f["per_unit"],
                      tolerance=f["tolerance"], max_context_chars=f["max_context_chars"],
                      n_runs=f["n_runs"], n_calls=f["n_calls"], n_fit_calls=f["n_fit_calls"],
                      n_within=f["n_within"], ok=f["ok"], reason=f["reason"], by_unit={})
    return fit, str(path.relative_to(root)).replace("\\", "/")


def _stats(values: list[int]) -> dict | None:
    if not values:
        return None
    s = sorted(values)
    return {"median": statistics.median(s), "p90": s[max(0, -(-9 * len(s) // 10) - 1)],
            "max": s[-1], "min": s[0], "n": len(s)}


def measure(fit: context.Fit, other_max: int) -> dict:
    run = context.load_run(GAME, STANDARD, CONFIG)
    calls = context.measure_run(fit, run)
    measured = [c for c in calls if c.reason == "measured"]
    reasons: dict[str, int] = {}
    for c in calls:
        reasons[c.reason] = reasons.get(c.reason, 0) + 1
    steps = [c.k for c in measured]
    frames = [c.frames_held for c in measured]
    return {
        "n_calls": len(calls), "n_measured": len(measured), "reasons": reasons,
        "steps_held": _stats(steps), "frames_held": _stats(frames),
        "steps_held_counts": {str(k): steps.count(k) for k in sorted(set(steps))},
        "frames_held_counts": {str(k): frames.count(k) for k in sorted(set(frames))},
        "steps_frames_counts": {f"{k} steps, {f} frames": n for (k, f), n in sorted(
            Counter((c.k, c.frames_held) for c in measured).items())},
        "n_one_step": sum(1 for k in steps if k == 1),
        "share_one_step": (sum(1 for k in steps if k == 1) / len(steps)) if steps else None,
        "n_non_monotone": sum(1 for c in measured if c.monotone is False),
        # Calls holding more frames than any call of route A's other G50T Standard runs
        # (measured_context.g50t_runs), listed for inspection.
        "other_runs_max_frames": other_max,
        "above_other_runs_max": [
            {"i": c.i, "steps": c.k, "frames": c.frames_held, "monotone": c.monotone,
             "residual": round(c.residual, 1)}
            for c in measured if c.frames_held > other_max],
    }


def adapter_summary() -> dict:
    lines = io.load_lines(GAME, ADAPTER)
    last = lines[-1]["data"]
    return {"lines": len(lines), "levels_completed": last.get("levels_completed"),
            "state": last.get("state")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.now(UTC)
    fit, fit_source = stored_fit()
    out = {"game": GAME, "config": CONFIG, "standard_session": STANDARD,
           "adapter_session": ADAPTER, "fit_source": fit_source,
           "fit": {k: getattr(fit, k) for k in ("unit", "overhead", "per_frame", "per_unit",
                                                "tolerance")},
           "standard": measure(fit, other_runs_max_frames()), "adapter": adapter_summary(),
           "inputs_sha256": {g: io.sha256_file(io.recording_path(GAME, g))
                             for g in (STANDARD, ADAPTER)}}
    print(json.dumps({k: out[k] for k in ("standard", "adapter")}, indent=1))
    if a.no_write:
        return 0
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    d = REPO_ROOT / "results" / "g50t_gemini_window" / run_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8",
                                    newline="\n")
    runmeta.write_meta(
        d, git=runmeta.git_state(), experiment="g50t_gemini_window", run_id=run_id,
        cell_or_config=CONFIG, config={"fit_source": fit_source, "game": GAME},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=None,
        repeat_index=0, seeds={}, started_utc=now.isoformat(timespec="seconds"),
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=None, outputs=["summary.json", "meta.json"], paid_calls=0)
    print(f"wrote {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

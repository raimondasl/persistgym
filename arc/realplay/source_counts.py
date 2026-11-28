"""Copy the source analysis's committed counts into ``arc/realplay/data/source_counts_v1.json``.

The verifier (``verify.py``) never reads this file. ``compare.py`` reads it afterwards and
sets every verified count beside the count the source analysis committed, so the two
derivations can be checked against each other. The source is a separate, unpublished
analysis of the same public recordings, by the same author. Its committed outputs are read
from a directory given on the command line, and each value is stored with its file, its
field and the commit that file records.

    uv run python -I arc/realplay/source_counts.py --source-dir <dir with the five files> \\
        --out arc/realplay/data/source_counts_v1.json

The five files are the source's ``results/step0/natural_kinds_summary.json``,
``results/step0/natural_window_summary.json``, ``results/step0/model_decisions_summary.json``,
``results/step0/run_windows.json`` and ``results/plan/difference_cells.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

CAT = "standard window identical, actions included, 13 frames"
FILES = {
    "kinds": "results/step0/natural_kinds_summary.json",
    "window": "results/step0/natural_window_summary.json",
    "decisions": "results/step0/model_decisions_summary.json",
    "run_windows": "results/step0/run_windows.json",
    "cells": "results/plan/difference_cells.json",
}


def load(src: Path, key: str) -> tuple[dict, dict]:
    path = src / Path(FILES[key]).name
    data = json.loads(path.read_text(encoding="utf-8"))
    code = data.get("code") or {}
    info = {"file": FILES[key], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "commit": code.get("commit"), "dirty": code.get("dirty"),
            "run_utc": data.get("run_utc")}
    return data, info


def short(name: str) -> str:
    """g50t-5849a774 -> g50t; other keys (such as 'total') unchanged."""
    return name.split("-", 1)[0] if "-" in name else name


def build(src: Path) -> dict:
    kinds, k_info = load(src, "kinds")
    window, w_info = load(src, "window")
    decisions, d_info = load(src, "decisions")
    runw, r_info = load(src, "run_windows")
    cells, c_info = load(src, "cells")

    episodes = {short(g): v for g, v in kinds["selected_episodes_with_difference"][CAT].items()}
    tot = window["totals"][CAT]
    dgames = decisions["categories"][CAT]["games"]
    per_game = {
        short(g): {k: v.get(k) for k in (
            "pairs", "lost_moments", "lost_moments_context_measured",
            "lost_moments_with_notes_in_window", "lost_moment_notes_chars_median",
            "lost_moment_next_action_tried", "lost_moment_next_action_reveals",
            "lost_moments_by_config", "by_found")}
        for g, v in dgames.items()
    }
    configs = {c: {k: v.get(k) for k in ("runs", "moments", "moments_fitting", "window_frames",
                                          "window_steps")}
               for c, v in runw["configs"].items() if v.get("fit")}
    g50t_runs = [{k: r.get(k) for k in ("config", "file", "steps", "window_frames", "window_steps")}
                 for r in runw["runs"]
                 if r["game_id"].startswith("g50t") and r["harness"] == "standard"]
    return {
        "format": "realplay-source-counts-v1",
        "what": ("Counts the source analysis committed for the strictest window (Standard "
                 "harness, action labels included, 13 frames), for comparison only"),
        "category": CAT,
        "sources": {"kinds": k_info, "window": w_info, "decisions": d_info,
                    "run_windows": r_info, "cells": c_info},
        "episodes_with_difference_by_game": {
            "source": "kinds: selected_episodes_with_difference[category][game]",
            "values": episodes},
        "window_totals": {
            "source": "window: totals[category]",
            "values": {k: tot.get(k) for k in ("group_pairs", "episodes", "distinctions",
                                               "distinction_episodes", "games_with_distinctions",
                                               "distinction_runs", "distinction_run_pairs")}},
        "matched_moments_by_game": {
            "source": "decisions: categories[category].games[game]", "values": per_game},
        "witness_classes": {"source": "cells: witness", "values": cells["witness"]},
        "next_action_classes": {"source": "cells: matched_moment_next_action",
                                "values": cells["matched_moment_next_action"]},
        "context_by_config": {"source": "run_windows: configs[config]", "values": configs},
        "context_g50t_standard_runs": {"source": "run_windows: runs[] of g50t, standard",
                                       "values": g50t_runs},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = build(args.source_dir)
    args.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()

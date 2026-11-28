"""Check the verifier's per-pair rows against the source analysis's own per-pair rows.

``compare.py`` sets aggregate counts side by side. This script goes pair by pair. For every
verified pair it asks whether the verifier and the source agree on:
- the depth (with labels and frames only, SPEC D4);
- each moment's matched-moment flag (D5);
- the witness class (D7), for probe pairs;
- the next-action class at each matched moment (D9).

The source keeps its per-pair rows in local, uncommitted files. This script reads two of
them, read-only, and writes only agreement counts and the inputs' SHA-256
(``source_rows_check.json`` next to the run's summary), never the source's rows themselves.

Class names are normalised first. The source's raw rows write "edge rows only" with a
``one_cell`` flag, and they have no "game status differs" class for next actions. Where
the verifier says "game status differs" and the source says "elsewhere" (or, for
witnesses, "frame count only"), the row is counted as a class-precedence difference
(SPEC D7 checks the status first), not as a disagreement.

    uv run python -I arc/realplay/check_source_rows.py --run results/realplay_verify/<run_id> \\
        --rows results/raw/realplay_verify/<run_id>/per_pair.jsonl \\
        --source-moments <source>/results/raw/step0/model_decisions/moments.jsonl \\
        --source-rows <source>/results/raw/plan/difference_cells/rows.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):  # script form under -I: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arc.realplay import io

CATEGORY = "standard window identical, actions included, 13 frames"
PRECEDENCE = {("game status differs", "elsewhere"), ("game status differs", "frame count only")}


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def norm(comparison: dict | None) -> str:
    """A source raw-row class in the verifier's names."""
    if comparison is None:
        return "not asked"
    cls = comparison.get("class")
    if cls == "edge rows only":
        return "edge rows only, one cell" if comparison.get("one_cell") else "edge rows, several"
    return cls


def tally(found: Counter, verified: str, source: str) -> None:
    if verified == source:
        found["agree"] += 1
    elif (verified, source) in PRECEDENCE:
        found["class precedence (SPEC D7)"] += 1
    else:
        found[f"differ: verified {verified!r}, source {source!r}"] += 1


def check(rows: list[dict], pairs: list[dict], s_moments: list[dict], s_rows: list[dict]) -> dict:
    by_pair = {r["pair"]: r for r in rows}
    moments = {(m["pair"]["screen"], frozenset(m["pair"]["state_hashes"])): m
               for m in s_moments if CATEGORY in m["categories"]}
    src_rows = {}
    for r in s_rows:
        _game, screen, a, b = json.loads(r["key"])
        src_rows[(screen, frozenset((a, b)))] = r
    out = {"depth": Counter(), "depth_frames": Counter(), "matched_moment": Counter(),
           "witness_class": Counter(), "next_action_class": Counter()}
    n_checked = 0
    for p in pairs:
        row = by_pair.get(p["pair"])
        if row is None or not row["verified"]:
            continue
        key = (p["source_key"]["screen"], frozenset(p["source_key"]["state_hashes"]))
        m, r = moments[key], src_rows[key]
        n_checked += 1
        ex = m["example_depth"]
        out["depth"]["agree" if row["depth"] == ex["depth"] else "differ"] += 1
        out["depth_frames"]["agree" if row["depth_frames"] == ex["depth_frames"] else "differ"] += 1
        for j, (vm, sm) in enumerate(zip(row["moments"], m["moments"], strict=True)):
            if vm["s"] != sm["s"] or vm["guid"] not in sm["file"]:
                raise SystemExit(f"pair {p['pair']}: moment {j} does not line up with the source")
            source_matched = bool(sm["lost"].get(CATEGORY)) and sm["harness"] == "standard"
            out["matched_moment"]["agree" if vm["matched_moment"] == source_matched
                                  else "differ"] += 1
            if vm["matched_moment"]:
                tally(out["next_action_class"], vm["next_action"]["class"],
                      norm(r["comparisons"].get("next action " + "ab"[j])))
        if p["found_by"] == "probes":
            tally(out["witness_class"], row["witness_class"],
                  norm(r["comparisons"].get("witness")))
    return {"n_pairs_checked": n_checked, **{k: dict(sorted(v.items())) for k, v in out.items()}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--source-moments", type=Path, required=True)
    ap.add_argument("--source-rows", type=Path, required=True)
    args = ap.parse_args()
    result = check(read_jsonl(args.rows), io.load_pairs()["pairs"],
                   read_jsonl(args.source_moments), read_jsonl(args.source_rows))
    result = {
        "what": ("Per-pair agreement between the verifier's rows and the source analysis's own "
                 "per-pair rows, for every verified pair. Counts only."),
        "inputs_sha256": {"rows": io.sha256_file(args.rows),
                          "pairs": io.sha256_file(io.PAIRS_PATH),
                          "source_moments": io.sha256_file(args.source_moments),
                          "source_rows": io.sha256_file(args.source_rows)},
        **result,
    }
    out = args.run / "source_rows_check.json"
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k != "inputs_sha256"}, indent=1))


if __name__ == "__main__":
    main()

"""Set the verifier's counts beside the source analysis's committed counts.

Reads a run's ``results/realplay_verify/<run_id>/summary.json``, the source's committed
counts (``arc/realplay/data/source_counts_v1.json``, written by ``source_counts.py``) and the
pair list. Writes ``comparison.json`` and ``comparison.md`` next to the summary. Every row
gives the quantity, the source's value, the verified value, whether they agree and, where
they differ, the reason, together with the arithmetic that accounts for it where the
committed files allow one.

    uv run python -I arc/realplay/compare.py --run results/realplay_verify/<run_id>

Known reasons for a difference:
- **not in cache:** two listed pairs (one SB26 episode) use a recording that was downloaded
  by hand for the source and is not in this repository's cache. Their moments cannot be
  verified here.
- **D7 precedence:** SPEC D7 classes a step whose game status differs as "game status
  differs" before it looks at cells. The source's committed next-action counts have no such
  class, so a move that ended the game in one state only, and also changed the play area,
  is "elsewhere" there.
- **not classified by the source:** the source did not classify the witnesses of its
  proposed-sequence pairs ("not asked").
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

GAMES_ORDER = ("bp35", "dc22", "g50t", "re86", "sb26", "sc25", "sp80", "su15", "tn36")


def short(game_id: str) -> str:
    return game_id.split("-", 1)[0]


def row(quantity: str, source, verified, note: str = "") -> dict:
    agree = source == verified
    return {"quantity": quantity, "source": source, "verified": verified, "agree": agree,
            "note": "" if agree else note}


def excluded(pairs: list[dict]) -> dict:
    """Pairs, episodes and games that cannot be verified here (a moment not in the cache)."""
    out = [p for p in pairs if not all(m["in_public_cache"] for m in p["moments"])]
    out_ids = {p["pair"] for p in out}
    game_of = {tuple(p["episode"]): short(p["game_id"]) for p in pairs}
    eps_out = {tuple(p["episode"]) for p in out}
    eps_kept = {tuple(p["episode"]) for p in pairs if p["pair"] not in out_ids}
    lost_eps = eps_out - eps_kept
    return {"pairs": sorted(out_ids),
            "pairs_by_game": Counter(short(p["game_id"]) for p in out),
            "episodes_lost": len(lost_eps),
            "episodes_lost_by_game": Counter(game_of[e] for e in lost_eps)}


def compare(summary: dict, source: dict, pairs: list[dict]) -> dict:
    ex = excluded(pairs)
    rows: list[dict] = []
    nic = "not in cache"

    # Episodes with a hidden difference, per game and in total.
    src_eps = source["episodes_with_difference_by_game"]["values"]
    ver_eps = {short(g): v["with_verified_pair"] for g, v in summary["episodes"]["per_game"].items()}
    for g in GAMES_ORDER:
        lost = ex["episodes_lost_by_game"].get(g, 0)
        rows.append(row(f"episodes with a difference: {g}", src_eps[g]["either"], ver_eps.get(g, 0),
                        f"{nic}: {lost} episode(s); {src_eps[g]['either']} - {lost} = "
                        f"{src_eps[g]['either'] - lost}"))
    total_src = src_eps["total"]["either"]
    rows.append(row("episodes with a difference: total", total_src,
                    summary["episodes"]["with_verified_pair"],
                    f"{nic}: {ex['episodes_lost']} episode(s); {total_src} - {ex['episodes_lost']}"
                    f" = {total_src - ex['episodes_lost']}"))
    rows.append(row("games with a verified difference",
                    len(source["window_totals"]["values"]["games_with_distinctions"]),
                    summary["episodes"]["n_games_with_verified_pair"]))

    # Pairs per game.
    src_pairs = {g: v["pairs"] for g, v in source["matched_moments_by_game"]["values"].items()}
    ver_pairs = {short(g): v["verified"] for g, v in summary["pairs"]["per_game"].items()}
    for g in GAMES_ORDER:
        n_out = ex["pairs_by_game"].get(g, 0)
        rows.append(row(f"verified pairs: {g}", src_pairs[g], ver_pairs.get(g, 0),
                        f"{nic}: {n_out} pair(s); {src_pairs[g]} - {n_out} = {src_pairs[g] - n_out}"))

    # Matched moments and notes per game.
    src_mm = source["matched_moments_by_game"]["values"]
    ver_mm = {short(g): n for g, n in summary["matched_moments"]["per_game"].items()}
    ver_notes = {short(g): v for g, v in summary["notes_in_context"].items()}
    for g in GAMES_ORDER:
        note = f"{nic}: the {ex['pairs_by_game'].get(g, 0)} pair(s) not in cache" \
            if ex["pairs_by_game"].get(g) else ""
        rows.append(row(f"matched moments: {g}", src_mm[g]["lost_moments"], ver_mm.get(g, 0), note))
        rows.append(row(f"matched moments with notes in context: {g}",
                        src_mm[g]["lost_moments_with_notes_in_window"],
                        ver_notes.get(g, {}).get("has_notes", 0), note))
    # Matched moments per configuration.
    src_cfg = Counter()
    for v in src_mm.values():
        src_cfg.update(v["lost_moments_by_config"])
    ver_cfg = summary["matched_moments"]["per_config"]
    for c in sorted(set(src_cfg) | set(ver_cfg)):
        rows.append(row(f"matched moments: {c}", src_cfg.get(c, 0), ver_cfg.get(c, 0),
                        f"{nic}: the SB26 pairs that pair a hand-downloaded run's moment with "
                        "this configuration's"))

    # Next-action classes, per game and overall.
    src_na = source["next_action_classes"]["values"]
    ver_na = {short(g): v for g, v in summary["next_action_classes"].items()}
    for g in GAMES_ORDER:
        s = src_na.get(g, {})
        v = ver_na.get(g, {})
        for cls in sorted(set(s) | set(v)):
            note = ""
            if cls in ("elsewhere", "game status differs") and g == "g50t":
                note = ("D7 precedence: the source's 'elsewhere' "
                        f"({s.get('elsewhere', 0)}) = verified 'elsewhere' "
                        f"({v.get('elsewhere', 0)}) + 'game status differs' "
                        f"({v.get('game status differs', 0)})")
            elif ex["pairs_by_game"].get(g):
                note = f"{nic}: the {ex['pairs_by_game'][g]} pair(s) not in cache"
            rows.append(row(f"next action, {cls}: {g}", s.get(cls, 0), v.get(cls, 0), note))

    # Witness classes per game.
    src_w = source["witness_classes"]["values"]
    ver_w = {short(g): v for g, v in summary["witness_classes"]["probes"].items()}
    for g, v in summary["witness_classes"]["proposed_sequence"].items():
        for cls, n in v.items():
            ver_w.setdefault(short(g), {})
            ver_w[short(g)][f"proposed: {cls}"] = n
    for g in GAMES_ORDER:
        s = src_w.get(g, {})
        v = ver_w.get(g, {})
        for cls in sorted(set(s) | set(v)):
            note = ""
            if cls == "not asked" or cls.startswith("proposed: "):
                note = "not classified by the source: its proposed-sequence pairs"
            elif cls == "not run" or ex["pairs_by_game"].get(g):
                note = f"{nic}: the {ex['pairs_by_game'].get(g, 0)} pair(s) not in cache"
            rows.append(row(f"witness, {cls}: {g}", s.get(cls, 0), v.get(cls, 0), note))

    # Measured context per configuration and per G50T Standard run.
    src_ctx = source["context_by_config"]["values"]
    ver_ctx = summary["measured_context"]["configurations"]
    for c in sorted(src_ctx):
        if c not in ver_ctx:
            rows.append(row(f"context: {c}", "measured", "not in cache",
                            f"{nic}: this configuration's two runs were downloaded by hand"))
            continue
        for what, skey, vkey in (("frames held", "window_frames", "frames_held"),
                                 ("steps held", "window_steps", "steps_held")):
            for stat in ("median", "p90", "max"):
                rows.append(row(f"context, {what} {stat}: {c}", src_ctx[c][skey][stat],
                                ver_ctx[c][vkey][stat],
                                "the two token fits differ for this configuration (its tokens "
                                "per frame depend on the frame's content)"))
        rows.append(row(f"context, calls measured: {c}", src_ctx[c]["moments_fitting"],
                        ver_ctx[c]["n_measured"],
                        "the two token fits differ for this configuration"))
    src_g = {Path(r["file"]).stem: r for r in source["context_g50t_standard_runs"]["values"]}
    for guid, v in summary["measured_context"]["g50t_runs"].items():
        s = src_g.get(guid)
        if s is None:
            continue
        for what, skey, vkey in (("frames held", "window_frames", "frames_held"),
                                 ("steps held", "window_steps", "steps_held")):
            rows.append(row(f"G50T run {guid[:8]} ({v['config']}), {what} median",
                            s[skey]["median"], v[vkey]["median"]))

    n_agree = sum(r["agree"] for r in rows)
    unexplained = [r for r in rows if not r["agree"] and not r["note"]]
    return {"n_rows": len(rows), "n_agree": n_agree, "n_differ": len(rows) - n_agree,
            "n_differ_unexplained": len(unexplained), "excluded_pairs": ex["pairs"],
            "rows": rows}


def markdown(cmp: dict) -> str:
    lines = [
        "# Verified counts beside the source analysis's committed counts",
        "",
        (f"{cmp['n_rows']} quantities: {cmp['n_agree']} agree, {cmp['n_differ']} differ, "
         f"{cmp['n_differ_unexplained']} of them without a stated reason. Pairs that could not "
         f"be verified here: {cmp['excluded_pairs']}."),
        "",
        "| Quantity | Source | Verified | Agree | Why they differ |",
        "|---|---:|---:|:---:|---|",
    ]
    for r in cmp["rows"]:
        lines.append(f"| {r['quantity']} | {r['source']} | {r['verified']} | "
                     f"{'yes' if r['agree'] else 'no'} | {r['note']} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--source", type=Path,
                    default=io.PAIRS_PATH.parent / "source_counts_v1.json")
    args = ap.parse_args()
    summary = json.loads((args.run / "summary.json").read_text(encoding="utf-8"))
    source = json.loads(args.source.read_text(encoding="utf-8"))
    cmp = compare(summary, source, io.load_pairs()["pairs"])
    (args.run / "comparison.json").write_text(json.dumps(cmp, indent=1) + "\n", encoding="utf-8",
                                              newline="\n")
    (args.run / "comparison.md").write_text(markdown(cmp), encoding="utf-8", newline="\n")
    print(f"{cmp['n_rows']} rows: {cmp['n_agree']} agree, {cmp['n_differ']} differ, "
          f"{cmp['n_differ_unexplained']} unexplained")


if __name__ == "__main__":
    main()

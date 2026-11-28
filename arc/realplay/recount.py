"""An independent recount of a real-play verifier run's summary (``arc/realplay/SPEC.md``).

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I arc/realplay/recount.py \\
        --run results/realplay_verify/<run_id> \\
        --rows results/raw/realplay_verify/<run_id>/per_pair.jsonl

It recomputes the headline counts of ``summary.json`` from the per-pair rows, the committed
pair list and (for the G50T scores) the cached session records, and compares every value with
the one in ``<run>/summary.json``. It shares no code with ``verify.py``: from ``arc.realplay``
it imports only ``io`` (paths, the pair list loader and sha256). Where a row carries both a
primitive (``matched``, ``lost``, ``shown``, ``notes_lengths``, ...) and a flag derived from it
(``matched_moment``, ``counts``, ``verified``, ``has_notes``, ...), the recount uses the
primitives and checks the flag separately ("row checks").

Definitions used here (from the spec, restated so they can be checked):

- a moment is a *matched moment* when its run is Standard (``harness == "standard"``), matched
  and lost (D5); a pair *counts* when it has one; it is *verified* when it counts and its
  difference is shown (D8); it is *replayed exactly* when both moments replayed exactly (D6);
- an episode is the pair list's ``episode`` triple within a game;
- a matched moment *has notes in context* when some reply in its context has at least 40
  characters of notes (D11), recomputed from ``notes_lengths``; the median notes length of a
  game is the median over every reply length recorded at its matched moments;
- a matched moment has a recorded next action when its ``next_action.label`` is not null (D9);
- a probe pair's witness class is its one witness's first-difference class (``not run`` when
  it has no witness result);
- the G50T scores are ``environments[0].runs[0].score`` of each session record of a G50T guid
  in the pair list; the harness is read from the record's ``config`` (suffix
  ``-provider-adapter``) and checked against the pair list.

Values the summary does not hold directly (G50T against the other games, the next-action totals,
the G50T scores keyed by configuration and harness) are derived from the summary's own fields
and marked ``derived`` in the table.

The summary's D12 rows cover every G50T recording in the cache, the recount only the G50T guids
of the pair list, so summary rows for other guids are listed (``g50t_summary_rows_not_recounted``)
and show up as disagreements in the G50T counts, not hidden.

Writes ``<run>/recount.json`` (recomputed values, row checks and the comparison; counts, classes
and identifiers only, no frames and no reply text). Exit status 0 when every value agrees and
every row check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arc.realplay import io

FORMAT = "realplay-recount-v1"
STANDARD = "standard"
ADAPTER_SUFFIX = "-provider-adapter"
NOTES_MIN_CHARS = 40
G50T_PREFIX = "g50t-"
SCORE_FIELD = "environments[0].runs[0].score"
PAIR_FIELDS = ("listed", "in_cache", "replayed_exactly", "counted", "shown", "verified")
NOTES_FIELDS = ("matched_moments", "has_notes", "measured_context", "window_context",
                "k_reasons", "median_notes_length", "n_replies")
NOTES_SPLIT_FIELDS = ("matched_moments", "has_notes")
STATUS_CLASSES = ("elsewhere", "game status differs")
KEYED_NODES = ("pairs/per_game", "episodes/per_game", "matched_moments/per_game",
               "notes_in_context", "next_action_classes", "witness_classes/probes",
               "witness_classes/proposed_sequence")


# --------------------------------------------------------------------------------------------
# inputs


def load_rows(path: Path) -> list[dict]:
    text = Path(path).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def harness_of_config(config: str) -> tuple[str, str]:
    """(base configuration, harness) from a session record's ``config``."""
    if config.endswith(ADAPTER_SUFFIX):
        return config[: -len(ADAPTER_SUFFIX)], "provider_adapter"
    return config, STANDARD


def read_score(record: dict) -> Any:
    return record["environments"][0]["runs"][0]["score"]


# --------------------------------------------------------------------------------------------
# per-moment and per-pair primitives


def is_matched_moment(m: dict) -> bool:
    return m.get("harness") == STANDARD and m.get("matched") is True and m.get("lost") is True


def pair_counted(row: dict) -> bool:
    return any(is_matched_moment(m) for m in row["moments"])


def pair_replayed(row: dict) -> bool:
    return all((m.get("replay") or {}).get("exact") is True for m in row["moments"])


def pair_verified(row: dict) -> bool:
    return pair_counted(row) and row.get("shown") is True


def notes_lengths(m: dict) -> list:
    return list((m.get("notes") or {}).get("notes_lengths") or [])


def has_notes(m: dict) -> bool:
    return max(notes_lengths(m), default=0) >= NOTES_MIN_CHARS


def probe_class(row: dict) -> str:
    ws = row.get("witnesses") or []
    return ws[0]["first_class"] if ws else "not run"


def median_or_none(xs: list) -> Any:
    return statistics.median(xs) if xs else None


# --------------------------------------------------------------------------------------------
# the recount


def _matched(rows: list[dict]):
    for row in rows:
        for m in row["moments"]:
            if is_matched_moment(m):
                yield row, m


def recount_values(rows: list[dict], pairs: dict, sessions_root: Path) -> dict[str, Any]:
    """Flat ``path -> value``. Paths mirror summary.json; ``derived/...`` and ``keys/...`` do not
    exist there and are compared with values derived from it (``summary_side``)."""
    v: dict[str, Any] = {}
    games = sorted({r["game_id"] for r in rows})

    # pairs
    def pair_counts(rs: list[dict]) -> dict[str, int]:
        return {"listed": len(rs),
                "in_cache": sum(r.get("in_cache") is True for r in rs),
                "replayed_exactly": sum(r.get("in_cache") is True and pair_replayed(r)
                                        for r in rs),
                "counted": sum(pair_counted(r) for r in rs),
                "shown": sum(r.get("shown") is True for r in rs),
                "verified": sum(pair_verified(r) for r in rs)}

    for k, x in pair_counts(rows).items():
        v[f"pairs/overall/{k}"] = x
    for g in games:
        for k, x in pair_counts([r for r in rows if r["game_id"] == g]).items():
            v[f"pairs/per_game/{g}/{k}"] = x
    v["keys/pairs/per_game"] = games

    # episodes
    listed_eps = {(p["game_id"], tuple(p["episode"])) for p in pairs["pairs"]}
    verified_eps = {(r["game_id"], tuple(r["episode"])) for r in rows if pair_verified(r)}
    v["episodes/listed"] = len(listed_eps)
    v["episodes/with_verified_pair"] = len(verified_eps)
    ep_games = sorted({g for g, _ in listed_eps})
    for g in ep_games:
        v[f"episodes/per_game/{g}/listed"] = sum(eg == g for eg, _ in listed_eps)
        v[f"episodes/per_game/{g}/with_verified_pair"] = sum(eg == g for eg, _ in verified_eps)
    v["keys/episodes/per_game"] = ep_games
    v["episodes/n_games_listed"] = len(ep_games)
    v["episodes/n_games_with_verified_pair"] = len({g for g, _ in verified_eps})

    # matched moments
    mm = list(_matched(rows))
    v["matched_moments/total"] = len(mm)
    v["matched_moments/distinct_moments"] = len({(m["guid"], m["s"]) for _, m in mm})
    per_game = Counter(r["game_id"] for r, _ in mm)
    for g, n in sorted(per_game.items()):
        v[f"matched_moments/per_game/{g}"] = n
    v["keys/matched_moments/per_game"] = sorted(per_game)
    v["matched_moments/per_config"] = dict(sorted(Counter(m["config"] for _, m in mm).items()))
    v["matched_moments/per_harness"] = dict(Counter(m["harness"] for _, m in mm))
    any_h = Counter(m["harness"] for r in rows for m in r["moments"]
                    if m.get("matched") is True and m.get("lost") is True)
    v["matched_moments/matched_and_lost_any_harness"] = dict(sorted(any_h.items()))

    # notes in context
    split = {"g50t": Counter(), "other_games": Counter()}
    for g in sorted(per_game):
        ms = [m for r, m in mm if r["game_id"] == g]
        notes = [m.get("notes") or {} for m in ms]
        lengths = [x for m in ms for x in notes_lengths(m)]
        vals = {"matched_moments": len(ms),
                "has_notes": sum(has_notes(m) for m in ms),
                "measured_context": sum(n.get("k_source") == "measured" for n in notes),
                "window_context": sum(n.get("k_source") == "window" for n in notes),
                "k_reasons": dict(sorted(Counter(n.get("k_reason") for n in notes).items())),
                "median_notes_length": median_or_none(lengths),
                "n_replies": sum(int(n.get("n_replies") or 0) for n in notes)}
        for k, x in vals.items():
            v[f"notes_in_context/{g}/{k}"] = x
        side = "g50t" if g.startswith(G50T_PREFIX) else "other_games"
        for k in NOTES_SPLIT_FIELDS:
            split[side][k] += vals[k]
    v["keys/notes_in_context"] = sorted(per_game)
    for side, c in split.items():
        for k in NOTES_SPLIT_FIELDS:
            v[f"derived/notes_in_context/{side}/{k}"] = c[k]

    # next actions
    tot_status = tot_recorded = 0
    for g in sorted(per_game):
        ms = [m for r, m in mm if r["game_id"] == g]
        cls = Counter((m.get("next_action") or {}).get("class", "not asked") for m in ms)
        v[f"next_action_classes/{g}"] = dict(sorted(cls.items()))
        status = sum(cls[c] for c in STATUS_CLASSES)
        recorded = sum((m.get("next_action") or {}).get("label") is not None for m in ms)
        v[f"derived/next_action/elsewhere_plus_status_differs/{g}"] = status
        v[f"derived/next_action/with_recorded_next_action/{g}"] = recorded
        tot_status += status
        tot_recorded += recorded
    v["keys/next_action_classes"] = sorted(per_game)
    v["derived/next_action/elsewhere_plus_status_differs/total"] = tot_status
    v["derived/next_action/with_recorded_next_action/total"] = tot_recorded

    # witnesses
    probes = [r for r in rows if r["found_by"] == "probes"]
    seqs = [r for r in rows if r["found_by"] != "probes"]
    for name, rs, fn in (("probes", probes, probe_class),
                         ("proposed_sequence", seqs, lambda r: r.get("witness_class"))):
        gs = sorted({r["game_id"] for r in rs})
        for g in gs:
            c = Counter(fn(r) for r in rs if r["game_id"] == g)
            v[f"witness_classes/{name}/{g}"] = dict(sorted(c.items()))
        v[f"keys/witness_classes/{name}"] = gs
    v["witness_classes/proposed_sequence_witnesses"] = [
        {"pair": r["pair"], "game_id": r["game_id"], "counted": pair_counted(r),
         "witnesses": [{k: w.get(k) for k in ("witness", "n_steps", "shown", "first_step",
                                               "first_class", "last_class")}
                       for w in r.get("witnesses") or []]}
        for r in sorted(seqs, key=lambda r: r["pair"])]

    # skips (tabulated as recorded in the rows)
    skips = [s for r in rows for s in r.get("skips") or []]
    v["skipped/n"] = len(skips)
    v["skipped/by_reason"] = dict(sorted(Counter(s["reason"] for s in skips).items()))

    # G50T scores
    g50t = g50t_records(pairs, sessions_root)
    v["g50t_scores/n_recordings"] = len(g50t)
    v["g50t_scores/rows_per_harness"] = dict(sorted(Counter(x["harness"] for x in g50t).items()))
    by_base: dict[str, set] = {}
    for x in g50t:
        v[f"derived/g50t_scores/{x['base_config']}/{x['harness']}"] = x["score"]
        by_base.setdefault(x["base_config"], set()).add(x["harness"])
    v["g50t_scores/configs_with_both_harnesses"] = sorted(
        b for b, hs in by_base.items() if {STANDARD, "provider_adapter"} <= hs)
    return v


def g50t_records(pairs: dict, sessions_root: Path) -> list[dict]:
    """One entry per G50T guid of the pair list whose session record is cached."""
    listed: dict[str, dict] = {}
    for p in pairs["pairs"]:
        if p["game_id"].startswith(G50T_PREFIX):
            for m in p["moments"]:
                listed.setdefault(m["guid"], {"config": m["config"], "harness": m["harness"]})
    out = []
    for guid in sorted(listed):
        path = Path(sessions_root) / f"{guid}.json"
        if not path.exists():
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        base, harness = harness_of_config(record["config"])
        out.append({"guid": guid, "config": record["config"], "base_config": base,
                    "harness": harness, "score": read_score(record),
                    "pair_list_config": listed[guid]["config"],
                    "pair_list_harness": listed[guid]["harness"]})
    return out


# --------------------------------------------------------------------------------------------
# row checks (flags in the rows against their primitives, rows against the pair list)


def _identity(p: dict) -> tuple:
    """A pair's identifiers, as the pair list and a row both hold them."""
    ms = [(m["guid"], m["s"], m["config"], m["harness"]) for m in p["moments"]]
    return p["game_id"], list(p["episode"]), p["found_by"], ms


def row_checks(rows: list[dict], pairs: dict, sessions_root: Path) -> dict[str, list]:
    """Each check maps to the list of offenders (pair index, or [pair, moment]); empty = pass."""
    bad: dict[str, list] = {k: [] for k in (
        "rows_match_pair_list", "counts_flag", "verified_flag", "replayed_exactly_flag",
        "matched_moment_flag", "has_notes_flag", "probe_witness_class", "g50t_config_harness")}
    listed = {p["pair"]: p for p in pairs["pairs"]}
    seen = [r["pair"] for r in rows]
    if sorted(seen) != sorted(listed) or len(set(seen)) != len(seen):
        bad["rows_match_pair_list"].append("pair indices differ from the pair list")
    for r in rows:
        p = listed.get(r["pair"])
        if p is None or _identity(p) != _identity(r):
            bad["rows_match_pair_list"].append(r["pair"])
        if bool(r.get("counts")) != pair_counted(r):
            bad["counts_flag"].append(r["pair"])
        if bool(r.get("verified")) != pair_verified(r):
            bad["verified_flag"].append(r["pair"])
        if r.get("in_cache") and bool(r.get("replayed_exactly")) != pair_replayed(r):
            bad["replayed_exactly_flag"].append(r["pair"])
        if r["found_by"] == "probes" and r.get("witness_class") != probe_class(r):
            bad["probe_witness_class"].append(r["pair"])
        for i, m in enumerate(r["moments"]):
            if bool(m.get("matched_moment")) != is_matched_moment(m):
                bad["matched_moment_flag"].append([r["pair"], i])
            if is_matched_moment(m) and bool((m.get("notes") or {}).get("has_notes")) != \
                    has_notes(m):
                bad["has_notes_flag"].append([r["pair"], i])
    for x in g50t_records(pairs, sessions_root):
        pl_harness = x["pair_list_harness"].replace(" ", "_")
        if x["pair_list_config"] != x["config"] or pl_harness != x["harness"]:
            bad["g50t_config_harness"].append(x["guid"])
    return bad


# --------------------------------------------------------------------------------------------
# the summary side and the comparison


_MISSING = object()


def lookup(tree: Any, path: str) -> Any:
    node = tree
    for part in path.split("/"):
        if not isinstance(node, dict) or part not in node:
            return _MISSING
        node = node[part]
    return node


def summary_side(summary: dict, path: str) -> tuple[Any, str]:
    """The summary's value for a recount path: (value or _MISSING, 'field' | 'derived')."""
    if path.startswith("keys/"):
        node = lookup(summary, path[len("keys/"):])
        return (sorted(node) if isinstance(node, dict) else _MISSING), "derived"
    if not path.startswith("derived/"):
        return lookup(summary, path), "field"
    parts = path.split("/")
    if parts[1] == "notes_in_context":
        side, field = parts[2], parts[3]
        nic = summary.get("notes_in_context") or {}
        gs = [g for g in nic if g.startswith(G50T_PREFIX) == (side == "g50t")]
        return sum(nic[g].get(field, 0) for g in gs), "derived"
    if parts[1] == "next_action":
        nac = summary.get("next_action_classes") or {}
        gs = list(nac) if parts[3] == "total" else [parts[3]]
        if any(g not in nac for g in gs):
            return _MISSING, "derived"
        if parts[2] == "elsewhere_plus_status_differs":
            return sum(nac[g].get(c, 0) for g in gs for c in STATUS_CLASSES), "derived"
        return sum(n for g in gs for c, n in nac[g].items() if c != "not asked"), "derived"
    if parts[1] == "g50t_scores":
        base, harness = parts[2], parts[3]
        hits = [r.get("score") for r in (summary.get("g50t_scores") or {}).get("rows", [])
                if r.get("base_config") == base and r.get("harness") == harness]
        return (hits[0] if len(hits) == 1 else _MISSING), "derived"
    return _MISSING, "derived"


def same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def compare(values: dict[str, Any], summary: dict) -> list[dict]:
    out = []
    for path, ours in values.items():
        theirs, source = summary_side(summary, path)
        missing = theirs is _MISSING
        out.append({"value": path, "source": source, "recount": ours,
                    "summary": None if missing else theirs,
                    "result": "missing" if missing else
                    ("agree" if same(ours, theirs) else "disagree")})
    return out


def run_recount(rows: list[dict], pairs: dict, summary: dict, sessions_root: Path) -> dict:
    values = recount_values(rows, pairs, sessions_root)
    comparison = compare(values, summary)
    checks = row_checks(rows, pairs, sessions_root)
    tally = Counter(c["result"] for c in comparison)
    failed = sorted(k for k, offenders in checks.items() if offenders)
    recounted = {x["guid"] for x in g50t_records(pairs, sessions_root)}
    not_recounted = [{k: r.get(k) for k in ("guid", "config", "harness")}
                     for r in (summary.get("g50t_scores") or {}).get("rows", [])
                     if r.get("guid") not in recounted]
    return {"format": FORMAT,
            "g50t_summary_rows_not_recounted": not_recounted,
            "n_values": len(comparison),
            "n_agree": tally["agree"], "n_disagree": tally["disagree"],
            "n_missing": tally["missing"],
            "row_checks_failed": failed,
            "all_agree": tally["agree"] == len(comparison) and not failed,
            "values": values, "row_checks": checks, "comparison": comparison}


# --------------------------------------------------------------------------------------------
# CLI


def _short(x: Any, width: int = 38) -> str:
    s = json.dumps(x, sort_keys=False)
    return s if len(s) <= width else s[: width - 3] + "..."


def format_table(result: dict) -> str:
    lines = [f"{'result':<9} {'src':<7} {'value':<64} {'recount':<38} summary"]
    for c in result["comparison"]:
        lines.append(f"{c['result']:<9} {c['source'][:7]:<7} {c['value']:<64} "
                     f"{_short(c['recount']):<38} {_short(c['summary'])}")
    lines.append("")
    for k, offenders in result["row_checks"].items():
        lines.append(f"row check {k}: {'pass' if not offenders else _short(offenders, 80)}")
    for r in result["g50t_summary_rows_not_recounted"]:
        lines.append(f"summary G50T row not recounted (guid not in the pair list): "
                     f"{r['guid']} {r['config']} {r['harness']}")
    lines.append("")
    lines.append(f"{result['n_agree']} agree, {result['n_disagree']} disagree, "
                 f"{result['n_missing']} missing, of {result['n_values']} values; "
                 f"row checks failed: {result['row_checks_failed'] or 'none'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True, type=Path, help="results/realplay_verify/<run_id>")
    ap.add_argument("--rows", required=True, type=Path, help="the run's per_pair.jsonl")
    ap.add_argument("--pairs", type=Path, default=io.PAIRS_PATH)
    ap.add_argument("--out", type=Path, default=None, help="default: <run>/recount.json")
    args = ap.parse_args(argv)

    summary_path = args.run / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    rows = load_rows(args.rows)
    pairs = io.load_pairs(args.pairs)
    result = run_recount(rows, pairs, summary, io.sessions_dir())
    result["inputs"] = {
        "summary_sha256": io.sha256_file(summary_path),
        "rows_sha256": io.sha256_file(args.rows),
        "pairs_sha256": io.sha256_file(args.pairs),
        "sessions": "PERSISTGYM_RAW_DIR/arc_public/sessions/<guid>.json, field " + SCORE_FIELD,
    }
    out = args.out or args.run / "recount.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(format_table(result))
    print(f"wrote {out}")
    return 0 if result["all_agree"] else 1


if __name__ == "__main__":
    sys.exit(main())

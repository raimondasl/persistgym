"""Compare the first implementation's option-C rows with ``search_b``'s, per pair.

Written without reading the first implementation, so its rows are read defensively:

- **Files.** JSONL (one object per line; a line that does not parse is counted, not used), or
  one JSON document holding a list of rows, or an object with the rows under ``rows``,
  ``pairs``, ``results`` or ``per_pair`` (the first that holds a list). When a pair has
  several rows, the last one counts (a re-run appends).
- **Pair index.** The first of ``PAIR_KEYS`` present in a row.
- **Moments.** A list under one of ``MOMENT_LIST_KEYS``, or two objects under
  ``a``/``b``-style keys (``MOMENT_PAIR_KEYS``). A row with none of those but with a length or
  a set of its own is one moment (rows per moment, grouped by pair).
- **Per moment.** The length is the first of ``LENGTH_KEYS`` holding an integer, the first set
  the first of ``SET_KEYS`` holding a list, tuple or string of action names (a string is split
  on commas, ``|``, ``+`` or spaces; a set written as integers maps 0 to RESET and n to
  ACTIONn). Moments are matched by (guid, s) when both sides have them, else by position.
  ``status`` is carried along when present; a moment whose status contains one of
  ``BAD_STATUS_WORDS`` (a timeout, an error, a failed check) has its length and set set
  aside (``excluded_by_status``), so they are not comparable.
- **Nested results.** When a moment lacks a length, a set or a status at its top level and
  holds an object under one of ``NESTED_KEYS`` (the first implementation keeps them under
  ``solve``: ``solve.length``, ``solve.first_actions``, ``solve.status``), they are read
  from there; the schema report names such keys ``solve.length`` and so on.
- **Empty sets.** An empty set of first actions is never a valid optimal set (a state with
  a shortest solution has at least one optimal first action), and a timed-out search may
  write ``[]``, so an empty set counts as no set.
- **Usable.** ``report`` says whether each side has at least one moment with a comparable
  length (``usable``); the CLI exits with status 2 when either side has none, so a schema
  that was not understood cannot pass as an empty list of disagreements.

The report records the schema actually found (row and moment keys seen, and which keys gave
the pair index, moments, length and set, with counts) before any comparison, so a reader can
see whether the guesses fit. Per pair it gives each moment's two lengths and sets with
agreement flags, the two pairs' set relations (``equal``, ``overlap``, ``disjoint``, as
``search_b.set_relation``) and whether they agree. A moment with a missing or non-integer
value on either side is ``not comparable`` for that value, never counted as agreement.

CLI:

    uv run python -I arc/realplay/indep/compare.py --first <rows.jsonl> \
        --second <out>/per_pair.jsonl --out <report.json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

FORMAT = "indep-compare-v1"
PAIR_KEYS = ("pair", "pair_index", "pair_idx", "pair_id", "index", "idx")
MOMENT_LIST_KEYS = ("moments", "states", "sides", "moment_results", "results")
MOMENT_PAIR_KEYS = (("a", "b"), ("moment_a", "moment_b"), ("first", "second"),
                    ("left", "right"), ("m0", "m1"))
LENGTH_KEYS = ("length", "shortest", "shortest_length", "optimal_length", "opt_length",
               "opt_len", "best_length", "best_len", "min_length", "len", "d", "dist",
               "distance", "steps", "value")
SET_KEYS = ("first_set", "first_actions", "optimal_first", "optimal_first_actions",
            "optimal_actions", "opt_first", "best_first", "best_actions", "first_moves",
            "optimal_moves", "best_moves", "argmin", "first")
GUID_KEYS = ("guid", "recording", "run", "run_guid")
STEP_KEYS = ("s", "step", "moment", "line", "index_in_run")
ROW_LIST_KEYS = ("rows", "pairs", "results", "per_pair")
NESTED_KEYS = ("solve", "result", "search", "solution")
BAD_STATUS_WORDS = ("timeout", "error", "mismatch", "unverified", "memory", "fail", "abort",
                    "incomplete", "skip", "not_in")
_SPLIT = re.compile(r"[,|+\s]+")
_LABEL = re.compile(r"^(RESET|ACTION[1-7])$")


# ── Reading ───────────────────────────────────────────────────────────────────


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_any(path: Path) -> tuple[list[dict], int]:
    """(rows, number of lines or items that were not JSON objects)."""
    text = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        doc = None
    if isinstance(doc, list):
        rows = [r for r in doc if isinstance(r, dict)]
        return rows, len(doc) - len(rows)
    if isinstance(doc, dict):
        for k in ROW_LIST_KEYS:
            if isinstance(doc.get(k), list):
                rows = [r for r in doc[k] if isinstance(r, dict)]
                return rows, len(doc[k]) - len(rows)
        return [doc], 0
    rows, bad = [], 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if isinstance(obj, dict):
            rows.append(obj)
        else:
            bad += 1
    return rows, bad


def _first_key(d: dict, keys: Sequence[str], ok: Any) -> str | None:
    for k in keys:
        if k in d and ok(d[k]):
            return k
    return None


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def normalize_set(v: Any) -> list[str] | None:
    """A first set as sorted action labels, or None when it cannot be read."""
    if isinstance(v, str):
        items: list[Any] = [x for x in _SPLIT.split(v.strip()) if x]
    elif isinstance(v, (list, tuple, set, frozenset)):
        items = list(v)
    elif isinstance(v, dict):   # {"ACTION4": true, ...} or {"ACTION4": 14, ...}
        items = [k for k, x in v.items() if x not in (False, None, 0)]
    else:
        return None
    out = set()
    for x in items:
        if _is_int(x):
            x = "RESET" if x == 0 else f"ACTION{x}"
        if not isinstance(x, str):
            return None
        x = x.strip().upper()
        if x.startswith("GAMEACTION."):
            x = x.split(".", 1)[1]
        if not _LABEL.match(x):
            return None
        out.add(x)
    return sorted(out) if out else None


class Schema:
    """What was found in one input, for the report."""

    def __init__(self) -> None:
        self.row_keys: Counter = Counter()
        self.moment_keys: Counter = Counter()
        self.pair_key: Counter = Counter()
        self.moments_key: Counter = Counter()
        self.length_key: Counter = Counter()
        self.set_key: Counter = Counter()
        self.rows_without_pair = 0
        self.moments_without_length = 0
        self.moments_without_set = 0
        self.moment_status: Counter = Counter()
        self.excluded_by_status = 0

    def report(self) -> dict:
        return {"row_keys": dict(sorted(self.row_keys.items())),
                "moment_keys": dict(sorted(self.moment_keys.items())),
                "pair_key": dict(self.pair_key), "moments_key": dict(self.moments_key),
                "length_key": dict(self.length_key), "set_key": dict(self.set_key),
                "rows_without_pair": self.rows_without_pair,
                "moments_without_length": self.moments_without_length,
                "moments_without_set": self.moments_without_set,
                "moment_status": dict(sorted(self.moment_status.items())),
                "excluded_by_status": self.excluded_by_status}


def _find(m: dict, keys: Sequence[str], ok: Any) -> tuple[str | None, Any]:
    """(name, value) of the first of ``keys`` at the top level, else under a nested result."""
    k = _first_key(m, keys, ok)
    if k is not None:
        return k, m[k]
    for nk in NESTED_KEYS:
        sub = m.get(nk)
        if isinstance(sub, dict):
            k = _first_key(sub, keys, ok)
            if k is not None:
                return f"{nk}.{k}", sub[k]
    return None, None


def _moment(m: dict, schema: Schema) -> dict:
    schema.moment_keys.update(m.keys())
    lk, length = _find(m, LENGTH_KEYS, _is_int)
    sk, first = _find(m, SET_KEYS, lambda v: normalize_set(v) is not None)
    if lk:
        schema.length_key[lk] += 1
    else:
        schema.moments_without_length += 1
    if sk:
        schema.set_key[sk] += 1
    else:
        schema.moments_without_set += 1
    gk = _first_key(m, GUID_KEYS, lambda v: isinstance(v, str))
    stk = _first_key(m, STEP_KEYS, _is_int)
    _, status = _find(m, ("status",), lambda v: isinstance(v, str))
    schema.moment_status[str(status)] += 1
    bad = status is not None and any(w in status.lower() for w in BAD_STATUS_WORDS)
    if bad and (lk or sk):
        schema.excluded_by_status += 1
    return {"guid": m.get(gk) if gk else None, "s": m.get(stk) if stk else None,
            "length": length if lk and not bad else None,
            "first_set": normalize_set(first) if sk and not bad else None,
            "status": status}


def _row_moments(row: dict, schema: Schema) -> list[dict] | None:
    mk = _first_key(row, MOMENT_LIST_KEYS,
                    lambda v: isinstance(v, list) and all(isinstance(x, dict) for x in v))
    if mk:
        schema.moments_key[mk] += 1
        return [_moment(m, schema) for m in row[mk]]
    for ka, kb in MOMENT_PAIR_KEYS:
        if isinstance(row.get(ka), dict) and isinstance(row.get(kb), dict):
            schema.moments_key[f"{ka}/{kb}"] += 1
            return [_moment(row[ka], schema), _moment(row[kb], schema)]
    if (_first_key(row, LENGTH_KEYS, _is_int) is not None
            or _first_key(row, SET_KEYS, lambda v: normalize_set(v) is not None) is not None):
        schema.moments_key["(row is one moment)"] += 1
        return None
    schema.moments_key["(none found)"] += 1
    return []


def load(path: Path) -> tuple[dict[Any, dict], Schema, dict]:
    """{pair: {"status", "moments": [...]}} with the schema found and input facts."""
    rows, bad = read_any(path)
    schema = Schema()
    pairs: dict[Any, dict] = {}
    for row in rows:
        schema.row_keys.update(row.keys())
        pk = _first_key(row, PAIR_KEYS, _is_int)
        if pk is None:
            schema.rows_without_pair += 1
            continue
        schema.pair_key[pk] += 1
        idx = row[pk]
        moments = _row_moments(row, schema)
        status = row.get("status") if isinstance(row.get("status"), str) else None
        if moments is None:   # one moment per row: group by pair, in file order
            entry = pairs.setdefault(idx, {"status": None, "moments": [], "per_moment": True})
            entry["moments"].append(_moment(row, schema))
            continue
        pairs[idx] = {"status": status, "moments": moments, "per_moment": False}
    facts = {"path": str(path), "sha256": _sha256(path), "rows": len(rows),
             "unreadable": bad, "pairs": len(pairs)}
    return pairs, schema, facts


# ── Comparing ─────────────────────────────────────────────────────────────────


def set_relation(a: Sequence[str] | None, b: Sequence[str] | None) -> str | None:
    """``equal``, ``overlap`` (differ but share a move) or ``disjoint``; None if unknown."""
    if a is None or b is None:
        return None
    sa, sb = set(a), set(b)
    if sa == sb:
        return "equal"
    return "overlap" if sa & sb else "disjoint"


def _agree(x: Any, y: Any) -> bool | None:
    if x is None or y is None:
        return None
    return x == y


def _match(first: list[dict], second: list[dict]) -> tuple[list[tuple], str]:
    keyed = all(m["guid"] is not None and m["s"] is not None for m in first + second)
    if keyed:
        idx = {(m["guid"], m["s"]): m for m in first}
        out = [(idx.get((m["guid"], m["s"])), m) for m in second]
        used = {(m["guid"], m["s"]) for m in second}
        out += [(m, None) for m in first if (m["guid"], m["s"]) not in used]
        return out, "guid_s"
    n = max(len(first), len(second))
    return [(first[i] if i < len(first) else None, second[i] if i < len(second) else None)
            for i in range(n)], "position"


def compare(first: dict[Any, dict], second: dict[Any, dict]) -> tuple[list[dict], dict]:
    per_pair = []
    summary: Counter = Counter()
    for idx in sorted(set(first) | set(second), key=lambda x: (str(type(x)), x)):
        f, s = first.get(idx), second.get(idx)
        entry: dict[str, Any] = {"pair": idx, "in_first": f is not None,
                                 "in_second": s is not None}
        if f is None or s is None:
            summary["pairs_in_one_only"] += 1
            per_pair.append(entry)
            continue
        summary["pairs_in_both"] += 1
        matched, how = _match(f["moments"], s["moments"])
        moments = []
        for a, b in matched:
            la = None if a is None else a["length"]
            lb = None if b is None else b["length"]
            sa = None if a is None else a["first_set"]
            sb = None if b is None else b["first_set"]
            rec = {"guid": (b or a)["guid"], "s": (b or a)["s"],
                   "first": None if a is None else {k: a[k] for k in
                                                    ("length", "first_set", "status")},
                   "second": None if b is None else {k: b[k] for k in
                                                     ("length", "first_set", "status")},
                   "length_agree": _agree(la, lb), "set_agree": _agree(sa, sb)}
            for what in ("length", "set"):
                v = rec[f"{what}_agree"]
                summary[f"moment_{what}_" + ("not_comparable" if v is None
                                             else "agree" if v else "disagree")] += 1
            moments.append(rec)
        rf = set_relation(*[m["first_set"] for m in f["moments"]]) \
            if len(f["moments"]) == 2 else None
        rs = set_relation(*[m["first_set"] for m in s["moments"]]) \
            if len(s["moments"]) == 2 else None
        ra = _agree(rf, rs)
        summary["pair_relation_" + ("not_comparable" if ra is None
                                    else "agree" if ra else "disagree")] += 1
        if ra is not None:
            summary[f"relation_both_{rf}"] += int(ra)
        entry.update(matched_by=how, status_first=f["status"], status_second=s["status"],
                     moments=moments, relation_first=rf, relation_second=rs,
                     relation_agree=ra)
        per_pair.append(entry)
    return per_pair, dict(sorted(summary.items()))


def disagreements(per_pair: Sequence[dict]) -> list[dict]:
    out = []
    for p in per_pair:
        for m in p.get("moments", []):
            for what in ("length", "set"):
                if m[f"{what}_agree"] is False:
                    out.append({"pair": p["pair"], "guid": m["guid"], "s": m["s"],
                                "what": what, "first": m["first"], "second": m["second"]})
        if p.get("relation_agree") is False:
            out.append({"pair": p["pair"], "what": "relation",
                        "first": p["relation_first"], "second": p["relation_second"]})
    return out


def _usable(pairs: dict[Any, dict]) -> bool:
    """Whether any moment has a comparable length (else the schema was not understood)."""
    return any(m["length"] is not None for p in pairs.values() for m in p["moments"])


def report(first_path: Path, second_path: Path) -> dict:
    first, schema_f, facts_f = load(first_path)
    second, schema_s, facts_s = load(second_path)
    per_pair, summary = compare(first, second)
    return {"format": FORMAT,
            "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "inputs": {"first": facts_f, "second": facts_s},
            "usable": {"first": _usable(first), "second": _usable(second)},
            "schema_found": {"first": schema_f.report(), "second": schema_s.report()},
            "summary": summary, "disagreements": disagreements(per_pair),
            "per_pair": per_pair}


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--first", required=True, type=Path,
                    help="the first implementation's per-pair rows")
    ap.add_argument("--second", required=True, type=Path, help="search_b's per_pair.jsonl")
    ap.add_argument("--out", required=True, type=Path, help="the JSON report to write")
    args = ap.parse_args(argv)
    rep = report(args.first, args.second)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rep, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                        newline="\n")
    print(json.dumps(rep["summary"], sort_keys=True))
    unusable = [side for side, ok in rep["usable"].items() if not ok]
    if unusable:
        print(f"no moment with a comparable length in: {', '.join(unusable)} "
              "(see schema_found in the report)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

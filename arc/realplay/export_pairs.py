"""Export the list of real-play pairs that route A verifies (decisions entry of 2026-11-28).

The pairs were found by a separate, unpublished analysis of the same public recordings (by
the same author). That analysis keeps its per-pair rows in local, uncommitted files. This
script reads two of them, read-only, and writes the committed list
``arc/realplay/data/pairs_v1.json``. The list holds identifiers and action names only: per
pair, the game, the two moments (recording GUID, model configuration, harness, step number),
the episode key, and the action sequences said to show the difference. It holds no frames,
no model replies and none of the source's per-pair results, so the verifier
(``arc/realplay/verify.py``) works them out itself.

Only the pairs of the strictest window are exported: Standard harness, action labels
included, 13 frames. They are the source's ``standard window identical, actions included,
13 frames`` category.

    uv run python -I arc/realplay/export_pairs.py \\
        --moments <source>/results/raw/step0/model_decisions/moments.jsonl \\
        --rows <source>/results/raw/plan/difference_cells/rows.jsonl \\
        --tries <source>/results/raw/step0/all_games/false_equiv/tries.jsonl \\
        --out arc/realplay/data/pairs_v1.json

The SHA-256 of each input is recorded in the output. Two of the inputs' hashes are also
named in the source's committed outputs (``model_decisions_summary.json`` ``moments.sha256``
and ``difference_cells.json`` ``inputs_sha256``), so the list can be tied to them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath

CATEGORY = "standard window identical, actions included, 13 frames"
FORMAT = "realplay-pairs-v1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


HAND_DOWNLOAD_DIR = "fable52_recordings"


def recording_id(file: str) -> tuple[str, str, bool]:
    """(game, guid, in_public_cache) from a source path.

    Public recordings sit at .../arc_public_recordings/<game_id>/<guid>.ndjson. Two recordings
    of the source were downloaded by hand from the replay pages and sit at
    .../fable52_recordings/<game>-<guid>.json. They are not in this repository's cache.
    """
    p = PurePosixPath(file.replace("\\", "/"))
    if p.parent.name == HAND_DOWNLOAD_DIR:
        game, guid = p.stem.split("-", 1)
        return game, guid, False
    return p.parent.name, p.stem, True


def pair_key(game_id: str, screen: str, hashes) -> tuple[str, str, frozenset]:
    return (game_id, screen, frozenset(hashes))


def build(moments_path: Path, rows_path: Path, tries_path: Path) -> dict:
    moments = [m for m in read_jsonl(moments_path) if CATEGORY in m["categories"]]
    rows = {}
    for r in read_jsonl(rows_path):
        game_id, screen, a, b = json.loads(r["key"])
        rows[pair_key(game_id, screen, (a, b))] = r
    tries: dict[tuple, list[list[str]]] = {}
    for t in read_jsonl(tries_path):
        if not t.get("separates"):
            continue
        game_id, screen, a, b = t["pair_key"]
        tries.setdefault(pair_key(game_id, screen, (a, b)), []).append(list(t["actions"]))

    pairs = []
    for i, m in enumerate(sorted(moments, key=lambda m: (m["pair"]["game_id"], m["episode"][0],
                                                         m["episode"][1], m["episode"][2],
                                                         [mm["s"] for mm in m["moments"]]))):
        p = m["pair"]
        key = pair_key(p["game_id"], p["screen"], p["state_hashes"])
        if m["found_by"] == "probes":
            witness = rows[key]["comparisons"].get("witness")
            if witness is None:
                raise SystemExit(f"probe pair without a witness: {key}")
            witnesses = [list(witness["actions"])]
        elif m["found_by"] == "proposed sequence":
            witnesses = tries.get(key, [])
            if not witnesses:
                raise SystemExit(f"proposed-sequence pair without a separating try: {key}")
        else:
            raise SystemExit(f"unknown found_by: {m['found_by']}")
        ep_a, ep_b, offset = m["episode"]
        moment_ids = []
        for mm in m["moments"]:
            game, guid, in_cache = recording_id(mm["file"])
            if game != (p["game_id"] if in_cache else p["game_id"].split("-", 1)[0]):
                raise SystemExit(f"game mismatch in {mm['file']}")
            moment_ids.append({"guid": guid, "config": mm["config"], "harness": mm["harness"],
                               "s": mm["s"], "in_public_cache": in_cache})
        pairs.append({
            "pair": i,
            "game_id": p["game_id"],
            "found_by": m["found_by"],
            "episode": [recording_id(ep_a)[1], recording_id(ep_b)[1], offset],
            "moments": moment_ids,
            "witnesses": witnesses,
            "source_key": {"screen": p["screen"], "state_hashes": sorted(p["state_hashes"])},
        })
    return {"pairs": pairs}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--moments", type=Path, required=True)
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--tries", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    body = build(args.moments, args.rows, args.tries)
    out = {
        "format": FORMAT,
        "what": ("Real-play pairs of the strictest window (Standard harness, action labels "
                 "included, 13 frames), as listed by a separate, unpublished analysis of the "
                 "same public recordings. Identifiers and action names only."),
        "category": CATEGORY,
        "label_format": "RESET, ACTION1..ACTION7, and ACTION6(x,y) for a click at column x, row y",
        "episode": ("[guid_a, guid_b, step offset]: the source's grouping of moment pairs that "
                    "share a screen at the same step offset between the same two runs"),
        "witnesses": ("action sequences said to show the difference: one probe witness, or for "
                      "'proposed sequence' pairs every sequence the source found to separate them"),
        "source_key": "the source's screen and state hashes, for tracing only (not used to verify)",
        "inputs_sha256": {"moments": sha256(args.moments), "rows": sha256(args.rows),
                          "tries": sha256(args.tries)},
        "n_pairs": len(body["pairs"]),
        **body,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {args.out}: {out['n_pairs']} pairs")


if __name__ == "__main__":
    main()

"""Shared input helpers for the real-play verifier (``arc/realplay/SPEC.md``).

Paths, the committed pair list, cached recordings and action labels. Every other module of
``arc/realplay`` reads its inputs through these functions, so the cache location is set in
one place. Nothing here touches the network or the game engine.
"""

from __future__ import annotations

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PAIRS_PATH = Path(__file__).resolve().parent / "data" / "pairs_v1.json"
PAIRS_FORMAT = "realplay-pairs-v1"


def raw_dir() -> Path:
    """The gitignored raw-data root (``PERSISTGYM_RAW_DIR``, else ``<repo>/results/raw``).

    A worktree has no cache of its own, so runs from a worktree set PERSISTGYM_RAW_DIR to
    the main checkout's ``results/raw``. It is only read.
    """
    env = os.environ.get("PERSISTGYM_RAW_DIR")
    return Path(env) if env else REPO / "results" / "raw"


def recordings_dir() -> Path:
    return raw_dir() / "arc_public" / "recordings"


def sessions_dir() -> Path:
    return raw_dir() / "arc_public" / "sessions"


def games_dir() -> Path:
    """The game files, laid out as ``<game>/<version>/<game>.py`` plus ``metadata.json``."""
    return raw_dir() / "arc_games"


def recording_path(game_id: str, guid: str) -> Path:
    return recordings_dir() / game_id / f"{guid}.ndjson"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_pairs(path: Path = PAIRS_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("format") != PAIRS_FORMAT:
        raise ValueError(f"{path}: format {data.get('format')!r}, expected {PAIRS_FORMAT!r}")
    if data["n_pairs"] != len(data["pairs"]):
        raise ValueError(f"{path}: n_pairs {data['n_pairs']} != {len(data['pairs'])} pairs")
    return data


@lru_cache(maxsize=64)
def _load_lines_cached(path_str: str) -> tuple[dict, ...]:
    text = Path(path_str).read_text(encoding="utf-8")
    return tuple(json.loads(line) for line in text.splitlines() if line.strip())


def load_lines(game_id: str, guid: str) -> list[dict]:
    """The recording's NDJSON lines (line 0 is the opening RESET). Raises if not cached."""
    path = recording_path(game_id, guid)
    if not path.exists():
        raise FileNotFoundError(f"recording not in the cache: {path}")
    return list(_load_lines_cached(str(path)))


def action_input(line: dict) -> dict:
    return line["data"]["action_input"]


def label(line: dict) -> str:
    """The action label of a recording line: RESET, ACTION1..ACTION7, or ACTION6(x,y)."""
    ai = action_input(line)
    name = ai["id"]
    if isinstance(name, int):
        name = "RESET" if name == 0 else f"ACTION{name}"
    if name == "ACTION6":
        data = ai.get("data") or {}
        return f"ACTION6({data['x']},{data['y']})"
    return name


def metadata(line: dict) -> dict | None:
    """The harness's action metadata of a line (``output``, ``usage``, ...), or None.

    It is None for the opening RESET and for forced RESETs, which make no model call.
    """
    raw = action_input(line).get("reasoning")
    if raw is None:
        return None
    return json.loads(raw) if isinstance(raw, str) else raw

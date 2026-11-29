"""The real-play verifier CLI (``arc/realplay/SPEC.md``, last section): every listed pair, D4-D12.

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I arc/realplay/verify.py \\
        --run-id <UTC stamp> [--pairs 0-9] [--workers 4] [--allow-dirty]

(``uv run python -m arc.realplay.verify ...`` works too; see CLI-a below.)

For each selected pair of ``arc/realplay/data/pairs_v1.json`` it checks the cache, computes the
D4 depths and the D5 window, matched, lost and counts flags (``history.py``), replays both
moments with the D6 frame check (``replay.py``), applies every witness to both exactly replayed
states and classifies the outcomes (D7, D8: ``observe.py``), applies each matched moment's next
action (D9) and measures its notes in context (D10, D11: ``context.py``). The D10 tables and the
D12 G50T scores (``sessions.py``) go into the summary, and so do the D13 counts without repeats
(matched steps, runs, notes and next actions at matched steps, episodes with a play-area
difference, and the D13 addition's ``matched_steps_extra``). The D12 scores cover every G50T
recording in the cache, whether or not the pair list has it (D13, last item):
``sessions.g50t_scores()`` lists the cache folder itself and never looks at the selection.
Everything runs offline inside ``netguard.no_network()``, in the main process and in every
worker process.

**Row fields of the D7 addition** (definitions ``realplay-spec-2026-11-28.2``): each
``witnesses[i]`` holds ``first_status`` (``[[state_a, levels_a], [state_b, levels_b]]`` at the
first differing step) and ``first_n_positions_play``; each ``moments[j].next_action`` holds
``status`` and ``n_positions_play`` of its one step. All four are null when no step differs or
the branch did not run (``not asked``, ``not run``, ``engine error``).

**Outputs.**

- ``results/raw/realplay_verify/<run_id>/per_pair.jsonl`` (gitignored): one row per finished
  pair, appended as it finishes, so a restart skips the pairs already done. Rows hold
  identifiers, booleans, counts and classes only: no frames and no reply text. When every
  selected pair is done the file is rewritten sorted by pair index, so its bytes do not depend
  on the worker count or on restarts. ``run_inputs.json`` beside it fingerprints the run's
  inputs; ``timing.jsonl`` holds the seconds per pair (timing is the only thing that differs
  between worker counts, so it is kept out of the rows and the summary); ``invocations.jsonl``
  holds one record per invocation of the run id (Resume-b).
- ``results/realplay_verify/<run_id>/meta.json``, ``summary.json``, ``summary.md``. meta.json
  holds the git commit and dirty flag, ``--allow-dirty``, the PREREG.md version, the package
  versions, the sha256 of the pair list, of the spec and of every cached input read (paths
  relative to ``PERSISTGYM_RAW_DIR``), the definitions' version, start and end timestamps, the
  exit reason, the timing, the network-guard record and every invocation (Resume-b). No token
  or cost fields: nothing is paid.
  summary.json and summary.md hold no run id, timestamp or timing, so they are identical for
  any worker count.

**Choices where the spec leaves room** (reported to the caller):

- CLI-a. The spec's ``python -I -m arc.realplay.verify`` cannot import ``arc``: ``-I`` drops
  the working directory from ``sys.path`` and the project is not installed
  (``[tool.uv] package = false``). The script form ``python -I arc/realplay/verify.py`` puts
  the repository root on ``sys.path`` itself (as ``arc/run_path.py`` does), and
  ``python -m arc.realplay.verify`` (without ``-I``) works as usual. No code here can fix the
  spec's form (the module is never found), so run instructions and decisions entries must give
  the script form shown at the top of this docstring.
- Cache-a. A pair is *in cache* when both moments have ``in_public_cache`` true and their
  recording file exists. Moment skip reasons: ``not_in_cache`` (``in_public_cache`` false, never
  fetched), ``recording missing from cache`` (listed as cached, file absent), ``moment outside
  the recording``, ``game file missing``.
- D5-c. Matched moments are counted per (pair, moment) occurrence; the count of distinct
  (game, guid, s) moments is reported beside it. A matched moment's configuration is the pair
  list's. By D5 every matched moment is Standard-harness, so "per harness" also reports, as an
  extra, the matched-and-lost moments of either harness (the Standard requirement dropped).
- D5-d. The status-line check is reported over the pairs in cache, the counted pairs and the
  verified pairs.
- D8-a. The witnesses run for every pair whose two moments replayed exactly, whether or not
  the pair counts; *verified* is then ``counts and shown``. Every listed witness is tried for
  every pair (``probes`` pairs list one).
- D8-b. A pair's witness class is the D7 class at the first difference of the first listed
  witness that shows a difference, ``none`` when none does, and ``not run`` when the witnesses
  could not run (the reason is in ``skipped``). The class of every witness is kept in the rows,
  and the proposed-sequence pairs are reported per witness.
- D8-c. A witness on which the engine fails (``replay.EngineError``) on either side gets the
  class ``engine error``, does not show the difference, and is listed in ``skipped``.
- Branch-a. The replay that checked a moment's exactness (D6) is a replay from scratch, so
  it serves as that moment's first branch and is then dropped; every later branch replays from
  scratch (``replay.branch_lines``). No state is shared between two branches.
- D9-a. A matched moment's next action is applied only when both moments replayed exactly;
  otherwise its class is ``not run: replay mismatch``. With no line ``s + 1`` it is
  ``not asked``. The class is the D7 class of that single step.
- D10-f. The D10 fits and tables are computed once per run in the main process, over every
  Standard recording in the cache (``context.standard_runs_in_cache`` with the pair list as the
  configuration fallback), whatever ``--pairs`` selects, so a pair's row does not depend on the
  selection. The fitted parameters are passed to the workers.
- D11-b. A matched moment's fit is the one of its run's D10-d configuration. A moment whose
  run has no fit uses the D5 window (``k_reason`` says why). A measured k that D10-e flags as
  non-monotone is still a measured context (``context.context_steps`` returns it); its
  ``k_reason`` says so and the summary counts those reasons.
- Episodes-a. A pair's episode key is its ``episode`` field. *Episodes* counts the distinct
  keys with at least one verified pair; *the number of games* is the number of games with
  such an episode, reported with the number of games listed.
- Dirty-a. The tree is dirty when ``git status --porcelain --untracked-files=all`` lists
  anything outside ``results/realplay_verify/`` (the run's own committed outputs). That is
  stricter than ``common.runmeta.git_state``, which ignores untracked files: an untracked
  verifier module would otherwise look clean.
- Resume-a. A restart must have the same inputs: pair list, selection, definitions version,
  code (the sha256 of every ``arc/realplay/*.py``), cached-input hashes, D10 fits, git commit
  and package versions (``versions()``, Python included). If ``run_inputs.json`` differs, the
  run is refused. The commit covers committed code outside ``arc/realplay`` that the run
  imports (``arc/public``, ``common``) and ``uv.lock``. A final line cut off by a crash is
  dropped.
- Resume-b. Each invocation appends a record to ``invocations.jsonl`` (start and end times,
  commit, dirty flag and dirty path count, ``--allow-dirty``, versions, workers, rows added,
  exit reason), and meta.json lists them all under ``invocations``. meta.json's
  ``started_utc`` is the first invocation's start, so with Resume-a its commit and versions
  hold for every row. An uncommitted change made between invocations under ``--allow-dirty``
  is not fingerprinted; the per-invocation dirty flags show it.
- Prereg-a. meta.json's ``prereg_version`` is ``common.runmeta.prereg_version()`` (None when
  PREREG.md is absent), as in the repository's other $0 analysis scripts.
- Memory-a. Recordings are large (up to about 170 MB of JSON), so each process keeps at most
  four loaded recordings and clears ``io.load_lines``'s cache after each load.
- D13-a. A step's occurrences are its matched moments in *verified* pairs only (the spec
  defines matched steps over verified pairs), and every D13 count over a step's pairs reads
  those occurrences only. ``g50t`` is game ``g50t-5849a774``; ``other_games`` sums every other
  game.
- D13-b. ``per_config`` counts a step (or run) under the configuration the pair list gives its
  moment. Should two occurrences of one step name different configurations, the step counts
  once under each, so ``per_config`` would then sum to more than ``total``.
- D13-c. Notes: a step ``has_notes`` when every occurrence has notes in context (D11), so an
  inconsistent step does not count in ``has_notes`` (the recount uses the same rule). It is
  ``inconsistent`` when its occurrences disagree; such steps are listed (game, guid, s) under
  the top-level ``notes_inconsistent_steps`` as well as counted, since the spec asks to report
  them.
- D13-d. Next action. ``with_next_action``: the step's own recording has line ``s + 1``.
  Only occurrences whose next action ran (a D7 class, not ``engine error`` or ``not run``)
  are read. ``play_area``: ``n_positions_play > 0`` in at least one occurrence.
  ``ends_game_one_state``: ``observe.ends_game_one_state`` of ``status`` in at least one.
  ``edge_cell_only``: the next action differs in at least one occurrence, and every
  occurrence where it differs is ``edge rows only, one cell``. ``no_difference``: ``none`` in
  every occurrence. A step with an occurrence whose next action did not run counts in neither
  of the last two (they claim something of every pair); the skip is in ``skipped``.
- D13-e. An episode has a play-area difference when one of its verified pairs has a shown
  witness with ``first_n_positions_play > 0``.
- D13-f. ``matched_steps_extra`` (definitions ``realplay-spec-2026-11-29.3``) reads the same
  occurrences as D13-a (matched moments of verified pairs). ``witness_play_area``: any shown
  witness of the occurrence's pair counts, not only the first shown one (as in D13-e).
  ``measured``: ``notes.k_source == "measured"`` in every occurrence, a k that D10-e flags as
  non-monotone included (D11-b). ``measured_equals_window``: a ``measured`` step whose
  ``notes.k`` equals the occurrence's own ``window_steps`` in every occurrence. Both k and the
  D5 window depend only on the recording and the step, so every occurrence of a step should
  agree; checking each occurrence guards against a row that does not.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import statistics
import sys
import time
from collections import Counter, OrderedDict
from collections.abc import Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arc.realplay import context, history, io, netguard, observe, replay, sessions
from common import runmeta

EXPERIMENT = "realplay_verify"
DEFINITIONS_VERSION = "realplay-spec-2026-11-29.3"
SPEC_PATH = Path(__file__).resolve().parent / "SPEC.md"
CODE_DIR = Path(__file__).resolve().parent
OUT_ROOT = io.REPO / "results" / EXPERIMENT
RAW_OUT_ROOT = io.REPO / "results" / "raw" / EXPERIMENT
MAX_WORKERS = 4
LINES_KEPT = 4
CHUNK = 4
PACKAGES = ("arc-agi", "arcengine", "numpy", "statsmodels")
STANDARD = history.STANDARD
PROPOSED = "proposed sequence"
G50T = sessions.G50T

NOT_IN_CACHE = "not_in_cache"
MISSING = "recording missing from cache"
OUTSIDE = "moment outside the recording"
NO_GAME = "game file missing"
REPLAY_MISMATCH = "replay mismatch"
NOT_ASKED = "not asked"
NOT_RUN = "not run"
ENGINE_ERROR = "engine error"

_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class Refused(RuntimeError):
    """The run was refused before anything was written (dirty tree, changed inputs, ...)."""


# ── Selection ─────────────────────────────────────────────────────────────────


def parse_pairs(text: str | None, n: int) -> list[int]:
    """``--pairs``: ``"0-9"``, ``"3"`` or ``"0-4,10,20-22"`` (inclusive); None = all ``n``."""
    if text is None:
        return list(range(n))
    out: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise ValueError(f"--pairs: not a range: {part!r}")
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) is not None else lo
        if lo > hi or hi >= n:
            raise ValueError(f"--pairs: {part!r} outside 0-{n - 1} or reversed")
        out.update(range(lo, hi + 1))
    return sorted(out)


# ── Worker state ──────────────────────────────────────────────────────────────


@dataclass
class _State:
    fits: dict[str, context.Fit]
    config_of: dict[tuple[str, str], str]
    guard: netguard.Guard | None = None
    lines: OrderedDict = field(default_factory=OrderedDict)
    runs: dict = field(default_factory=dict)


_STATE: _State | None = None
_GUARD_CM = None


def _worker_init(fits: dict, config_of: dict) -> None:
    """A worker process: its own network guard for its whole life, and the D10 fits."""
    global _STATE, _GUARD_CM
    _GUARD_CM = netguard.no_network()
    guard = _GUARD_CM.__enter__()
    _STATE = _State(fits, config_of, guard)


def _lines(game_id: str, guid: str) -> list[dict]:
    st = _STATE
    key = (game_id, guid)
    if key in st.lines:
        st.lines.move_to_end(key)
        return st.lines[key]
    lines = io.load_lines(game_id, guid)
    io._load_lines_cached.cache_clear()          # Memory-a
    st.lines[key] = lines
    while len(st.lines) > LINES_KEPT:
        st.lines.popitem(last=False)
    return lines


def _run_calls(game_id: str, guid: str, lines: list[dict]) -> context.RunCalls:
    key = (game_id, guid)
    if key not in _STATE.runs:
        _STATE.runs[key] = context.run_calls_from_lines(lines, game_id, guid)
    return _STATE.runs[key]


# ── One pair ──────────────────────────────────────────────────────────────────


def _branch(game_id: str, m: dict, lines: list, actions: Sequence[str],
            fresh: dict[str, Any]) -> list[observe.Outcome]:
    """One D6 branch: the moment's unused checked replay if there is one, else a new replay.

    Branch-a: the replay that checked the moment's exactness is itself a replay from scratch,
    so it serves exactly one branch (and is then dropped); every other branch replays from
    scratch (``replay.branch_lines``). No state is ever shared between two branches.
    """
    env = fresh.pop(m["guid"] + f"@{m['s']}", None)
    if env is not None:
        for label in actions:
            replay.parse_label(label)
        return replay.apply_actions(env, actions)
    return replay.branch_lines(game_id, m["guid"], lines, m["s"], actions)


def _compare(game_id: str, ma: dict, la: list, mb: dict, lb: list,
             actions: Sequence[str], fresh: dict[str, Any]) -> dict:
    """D7 on ``actions`` applied to both moments' fresh replays (D6 branches)."""
    try:
        oa = _branch(game_id, ma, la, actions, fresh)
        ob = _branch(game_id, mb, lb, actions, fresh)
    except replay.EngineError:
        return {"n_steps": len(actions), "first_step": None, "first_class": ENGINE_ERROR,
                "last_class": ENGINE_ERROR, "classes": None, "first_n_positions": None,
                "first_n_shown": None, "first_status": None, "first_n_positions_play": None}
    c = observe.compare_outcomes(oa, ob)
    return {k: c[k] for k in ("n_steps", "first_step", "first_class", "last_class", "classes",
                              "first_n_positions", "first_n_shown", "first_status",
                              "first_n_positions_play")}


def verify_pair(index: int, pair: dict) -> dict:
    """The per-pair row (identifiers, booleans, counts and classes only)."""
    st = _STATE
    blocked0 = len(st.guard.blocked) if st.guard is not None else 0
    game_id = pair["game_id"]
    witnesses = [list(w) for w in pair["witnesses"]]
    moments = [{k: m[k] for k in ("guid", "config", "harness", "s", "in_public_cache")}
               for m in pair["moments"]]
    row: dict[str, Any] = {
        "pair": index, "game_id": game_id, "found_by": pair["found_by"],
        "episode": list(pair["episode"]), "n_witnesses": len(witnesses),
        "in_cache": False, "depth": None, "depth_frames": None, "counts": None,
        "counts_faithful": None, "status_equal": None, "status_parts_equal": None,
        "replayed_exactly": None, "shown": None, "verified": False,
        "verified_faithful": False, "witnesses": [], "witness_class": NOT_RUN,
        "moments": moments, "skips": [], "network_blocked": 0,
    }

    def skip(reason: str, moment: int | None = None, **extra: Any) -> None:
        row["skips"].append({"pair": index, "moment": moment, "reason": reason, **extra})

    # Cache-a
    lines: list[list[dict] | None] = [None, None]
    for j, m in enumerate(moments):
        if not m["in_public_cache"]:
            m["in_cache"] = False
            skip(NOT_IN_CACHE, j)
        elif not io.recording_path(game_id, m["guid"]).exists():
            m["in_cache"] = False
            skip(MISSING, j)
        else:
            m["in_cache"] = True
    if not all(m["in_cache"] for m in moments):
        return _finish(row, blocked0)
    for j, m in enumerate(moments):
        lines[j] = _lines(game_id, m["guid"])
        m["n_lines"] = len(lines[j])
        if not 0 <= m["s"] < len(lines[j]):
            skip(OUTSIDE, j)
    if row["skips"]:
        return _finish(row, blocked0)
    row["in_cache"] = True
    la, lb = lines
    ma, mb = moments

    # D4, D5 and the status-line check
    mal = history.matched_and_lost(la, ma["s"], lb, mb["s"],
                                   harnesses=(ma["harness"], mb["harness"]))
    row.update(depth=mal["depth"], depth_frames=mal["depth_frames"], counts=mal["counts"],
               counts_faithful=mal["counts_faithful"], status_equal=mal["status_equal"])
    sa, sb = mal["status"]
    row["status_parts_equal"] = {k: sa[k] == sb[k] for k in ("state", "levels_completed",
                                                             "actions")}
    for m, w, stat in zip(moments, mal["moments"], mal["status"], strict=True):
        m.update({k: w[k] for k in ("window_steps", "window_items", "window_label_items",
                                    "history_items", "matched", "matched_faithful", "lost",
                                    "matched_moment", "matched_moment_faithful")})
        m["status"] = stat

    # D6
    fresh: dict[str, Any] = {}      # Branch-a: each moment's checked replay, used once
    for j, m in enumerate(moments):
        try:
            rep = replay.replay_lines(game_id, m["guid"], lines[j], m["s"])
        except FileNotFoundError:
            m["replay"] = None
            skip(NO_GAME, j)
            continue
        rec = rep.record()
        m["replay"] = {k: rec[k] for k in ("exact", "lines_checked", "first_mismatch",
                                           "mismatch_kind", "first_status_mismatch")}
        if not rep.exact:
            skip(REPLAY_MISMATCH, j, line=rep.first_mismatch, kind=rep.mismatch_kind)
        else:
            fresh[m["guid"] + f"@{m['s']}"] = rep.env
    replayed = all(m.get("replay") and m["replay"]["exact"] for m in moments)
    row["replayed_exactly"] = replayed

    # D8
    if replayed:
        for w_index, w in enumerate(witnesses):
            c = _compare(game_id, ma, la, mb, lb, w, fresh)
            c["witness"] = w_index
            c["shown"] = c["first_step"] is not None
            row["witnesses"].append(c)
            if c["first_class"] == ENGINE_ERROR:
                skip(f"witness {w_index}: {ENGINE_ERROR}")
        shown = [c for c in row["witnesses"] if c["shown"]]
        row["shown"] = bool(shown)
        row["witness_class"] = shown[0]["first_class"] if shown else observe.NONE
    row["verified"] = bool(row["counts"] and row["shown"])
    row["verified_faithful"] = bool(row["counts_faithful"] and row["shown"])

    # D9 and D11 at each matched moment
    for j, m in enumerate(moments):
        m["next_action"] = None
        m["notes"] = None
        if not m["matched_moment"]:
            continue
        own = lines[j]
        s = m["s"]
        if s + 1 >= len(own):
            m["next_action"] = {"label": None, "class": NOT_ASKED, "status": None,
                                "n_positions_play": None}
            skip(f"next action: {NOT_ASKED} (no line s+1)", j)
        else:
            label = io.label(own[s + 1])
            if replayed:
                c = _compare(game_id, ma, la, mb, lb, [label], fresh)
                m["next_action"] = {"label": label, "class": c["first_class"],
                                    "n_positions": c["first_n_positions"],
                                    "n_shown": c["first_n_shown"],
                                    "status": c["first_status"],
                                    "n_positions_play": c["first_n_positions_play"]}
                if c["first_class"] == ENGINE_ERROR:
                    skip(f"next action: {ENGINE_ERROR}", j)
            else:
                m["next_action"] = {"label": label, "class": f"{NOT_RUN}: {REPLAY_MISMATCH}",
                                    "status": None, "n_positions_play": None}
                skip(f"next action: {NOT_RUN} ({REPLAY_MISMATCH})", j)
        config = st.config_of.get((game_id, m["guid"]))
        fit = st.fits.get(config) if config is not None else None
        k, reason = context.context_steps(fit, own, s, _run_calls(game_id, m["guid"], own))
        if fit is None and s + 1 < len(own) and io.metadata(own[s + 1]) is not None:
            reason = "no fit for the run's configuration"
        notes = context.notes_in_context(own, s, k, reason)
        m["notes"] = {key: notes[key] for key in ("k", "k_source", "k_reason", "n_replies",
                                                  "notes_lengths", "max_notes_length",
                                                  "has_notes")}
        m["notes"]["config"] = config
    return _finish(row, blocked0)


def _finish(row: dict, blocked0: int) -> dict:
    if _STATE.guard is not None:
        row["network_blocked"] = len(_STATE.guard.blocked) - blocked0
    return row


def _verify_chunk(items: list[tuple[int, dict]]) -> list[tuple[dict, float]]:
    out = []
    for index, pair in items:
        t0 = time.perf_counter()
        row = verify_pair(index, pair)
        out.append((row, time.perf_counter() - t0))
    return out


# ── Inputs, fingerprint, git ──────────────────────────────────────────────────


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(io.raw_dir().resolve()).as_posix()
    except ValueError:
        return path.name


def _game_files(game_id: str) -> list[Path]:
    name, _, version = game_id.partition("-")
    folder = io.games_dir() / name / version
    return sorted(p for p in folder.glob("*") if p.is_file()) if folder.is_dir() else []


def input_files(pairs: Sequence[dict], context_entries: Sequence[dict]) -> list[Path]:
    """Every cached file the run reads: recordings, session records and game files."""
    files: set[Path] = set()
    for p in pairs:
        for m in p["moments"]:
            path = io.recording_path(p["game_id"], m["guid"])
            if m["in_public_cache"] and path.exists():
                files.add(path)
        files.update(_game_files(p["game_id"]))
    for e in context_entries:
        files.add(io.recording_path(e["game_id"], e["guid"]))
    # standard_runs_in_cache reads the session record of every cached recording; D12 those
    # of the G50T recordings.
    for path in io.recordings_dir().glob("*/*.ndjson"):
        sp = io.sessions_dir() / f"{path.stem}.json"
        if sp.exists():
            files.add(sp)
    return sorted(files, key=_rel)


def _sha_text(obj: Any) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def code_sha256() -> dict[str, str]:
    return {p.name: io.sha256_file(p) for p in sorted(CODE_DIR.glob("*.py"))}


def git_info(repo: Path = io.REPO) -> dict:
    """Dirty-a: the commit and whether anything outside results/realplay_verify/ changed."""
    commit = runmeta.run_git("rev-parse", "HEAD", repo=repo)
    status = runmeta.run_git("status", "--porcelain", "--untracked-files=all", "--", ".",
                             f":(exclude)results/{EXPERIMENT}", repo=repo)
    return {"git_commit": commit, "git_dirty": bool(status),
            "git_dirty_paths": len(status.splitlines()) if status else 0}


def versions() -> dict:
    out = {"python": platform.python_version()}
    for name in PACKAGES:
        try:
            out[name] = importlib_metadata.version(name)
        except importlib_metadata.PackageNotFoundError:
            out[name] = None
    return out


# ── D10 once per run ──────────────────────────────────────────────────────────


def compute_context(pairs_data: dict, games: Iterable[str] | None = None) -> dict:
    """D10-f: the fits and tables over the cache's Standard recordings.

    ``games`` restricts the recordings to those games (tests only; the CLI never passes it).
    """
    found = context.standard_runs_in_cache(pairs_data)
    entries = found["standard"]
    if games is not None:
        keep = set(games)
        entries = [e for e in entries if e["game_id"] in keep]
    table = context.context_table(entries)
    fits = table.pop("fits")
    return {
        "entries": entries,
        "fits": fits,
        "config_of": {(e["game_id"], e["guid"]): e["config"] for e in entries},
        "scope": ("every Standard recording in the cache" if games is None
                  else f"Standard recordings of {sorted(set(games))} only (test scope)"),
        "table": {"n_standard_runs": len(entries), "n_adapter_runs": found["n_adapter"],
                  "unknown_config": found["unknown_config"], **table},
    }


# ── Summary ───────────────────────────────────────────────────────────────────


def _clean(obj: Any) -> Any:
    """JSON-safe: NaN and infinities become None, tuples lists, keys strings."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


def _sorted_counter(c: Counter) -> dict:
    return dict(sorted(c.items()))


def _pair_counts(rows: Sequence[dict]) -> dict:
    def n(pred) -> int:
        return sum(1 for r in rows if pred(r))
    return {
        "listed": len(rows),
        "in_cache": n(lambda r: r["in_cache"]),
        "replayed_exactly": n(lambda r: r["replayed_exactly"] is True),
        "counted": n(lambda r: r["counts"] is True),
        "shown": n(lambda r: r["shown"] is True),
        "verified": n(lambda r: r["verified"]),
    }


def _extra_counts(rows: Sequence[dict]) -> dict:
    def n(pred) -> int:
        return sum(1 for r in rows if pred(r))
    return {
        "counted_faithful": n(lambda r: r["counts_faithful"] is True),
        "verified_faithful": n(lambda r: r["verified_faithful"]),
        "status_equal_in_cache": n(lambda r: r["status_equal"] is True),
        "status_equal_counted": n(lambda r: r["counts"] is True and r["status_equal"] is True),
        "status_equal_verified": n(lambda r: r["verified"] and r["status_equal"] is True),
        "status_parts_differ_in_cache": {
            part: n(lambda r, p=part: r["status_parts_equal"] is not None
                    and not r["status_parts_equal"][p])
            for part in ("state", "levels_completed", "actions")},
    }


def _by_game(rows: Sequence[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(r["game_id"], []).append(r)
    return dict(sorted(out.items()))


def _episodes(rows: Sequence[dict], key: str) -> set[tuple]:
    return {tuple(r["episode"]) for r in rows if r[key]}


def _matched(rows: Sequence[dict], key: str = "matched_moment") -> list[tuple[dict, dict]]:
    return [(r, m) for r in rows for m in r["moments"] if m.get(key)]


# ── D13: distinct steps, runs and episodes ────────────────────────────────────

NOTES_KEYS = ("steps", "has_notes", "inconsistent")
NEXT_KEYS = ("steps", "with_next_action", "play_area", "ends_game_one_state", "edge_cell_only",
             "no_difference")


EXTRA_KEYS = ("steps", "witness_play_area", "measured", "measured_equals_window")


def matched_step_pairs(rows: Sequence[dict]) -> dict[tuple[str, str, int],
                                                    list[tuple[dict, dict]]]:
    """D13-a: each distinct (game_id, guid, s) of a verified pair's matched moment, mapped to
    its occurrences as (pair row, moment record), sorted by key."""
    steps: dict[tuple[str, str, int], list[tuple[dict, dict]]] = {}
    for r in rows:
        if not r["verified"]:
            continue
        for m in r["moments"]:
            if m.get("matched_moment"):
                steps.setdefault((r["game_id"], m["guid"], m["s"]), []).append((r, m))
    return dict(sorted(steps.items()))


def matched_steps(rows: Sequence[dict]) -> dict[tuple[str, str, int], list[dict]]:
    """D13-a: each distinct (game_id, guid, s) of a verified pair's matched moment, mapped to
    its occurrences (the moment records), sorted by key."""
    return {k: [m for _, m in occ] for k, occ in matched_step_pairs(rows).items()}


def _split(per_game: dict[str, int]) -> dict:
    g50t = per_game.get(G50T, 0)
    return {"g50t": g50t, "other_games": sum(per_game.values()) - g50t}


def _distinct(keys_configs: set[tuple[tuple, str]]) -> dict:
    """``total``, ``per_game``, ``per_config``, ``g50t``, ``other_games`` of distinct keys
    (D13-b: a key counts once under each configuration it is listed with)."""
    keys = {k for k, _ in keys_configs}
    per_game = _sorted_counter(Counter(k[0] for k in keys))
    return {"total": len(keys), "per_game": per_game,
            "per_config": _sorted_counter(Counter(c for _, c in keys_configs)),
            **_split(per_game)}


def _sum_dicts(dicts: Iterable[dict], keys: Sequence[str]) -> dict:
    out = dict.fromkeys(keys, 0)
    for d in dicts:
        for k in keys:
            out[k] += d[k]
    return out


def _with_split(per_game: dict[str, dict], keys: Sequence[str]) -> dict:
    return {"per_game": per_game,
            "g50t": _sum_dicts([d for g, d in per_game.items() if g == G50T], keys),
            "other_games": _sum_dicts([d for g, d in per_game.items() if g != G50T], keys)}


def _next_action_flags(occurrences: Sequence[dict]) -> dict:
    """D13-d for one step."""
    first = occurrences[0]
    has_next = first["s"] + 1 < first["n_lines"]
    nas = [m["next_action"] for m in occurrences]
    ran = [na for na in nas if na is not None and na["class"] in observe.CLASSES]
    all_ran = len(ran) == len(nas)
    differs = [na for na in ran if na["class"] != observe.NONE]
    return {
        "steps": 1,
        "with_next_action": int(has_next),
        "play_area": int(any((na.get("n_positions_play") or 0) > 0 for na in ran)),
        "ends_game_one_state": int(any(observe.ends_game_one_state(na.get("status"))
                                       for na in ran)),
        "edge_cell_only": int(has_next and all_ran and bool(differs)
                              and all(na["class"] == observe.EDGE_ONE_CELL for na in differs)),
        "no_difference": int(has_next and all_ran and not differs),
    }


def _play_witness(row: dict) -> bool:
    return any(c["shown"] and (c.get("first_n_positions_play") or 0) > 0
               for c in row["witnesses"])


def _extra_flags(occurrences: Sequence[tuple[dict, dict]]) -> dict:
    """D13-f for one step."""
    notes = [m["notes"] or {} for _, m in occurrences]
    measured = all(n.get("k_source") == "measured" for n in notes)
    return {
        "steps": 1,
        "witness_play_area": int(any(_play_witness(r) for r, _ in occurrences)),
        "measured": int(measured),
        "measured_equals_window": int(measured and all(
            n.get("k") == m.get("window_steps") for n, (_, m) in zip(notes, occurrences,
                                                                     strict=True))),
    }


def matched_steps_extra(rows: Sequence[dict]) -> dict:
    """The D13 addition's ``matched_steps_extra`` section (D13-f)."""
    per_game: dict[str, dict] = {}
    for key, occ in matched_step_pairs(rows).items():
        d = per_game.setdefault(key[0], dict.fromkeys(EXTRA_KEYS, 0))
        for k, v in _extra_flags(occ).items():
            d[k] += v
    return _with_split(dict(sorted(per_game.items())), EXTRA_KEYS)


def distinct_counts(rows: Sequence[dict]) -> dict:
    """The D13 summary sections (``matched_steps`` ... ``matched_steps_extra``)."""
    steps = matched_steps(rows)
    step_cfg = {(k, m["config"]) for k, occ in steps.items() for m in occ}
    run_cfg = {(k[:2], c) for k, c in step_cfg}

    notes: dict[str, dict] = {}
    inconsistent: list[list] = []
    nxt: dict[str, dict] = {}
    for key, occ in steps.items():
        g = key[0]
        flags = [bool(m["notes"]["has_notes"]) for m in occ]
        bad = len(set(flags)) > 1
        if bad:
            inconsistent.append(list(key))
        d = notes.setdefault(g, dict.fromkeys(NOTES_KEYS, 0))
        d["steps"] += 1
        d["has_notes"] += int(all(flags))
        d["inconsistent"] += int(bad)
        f = _next_action_flags(occ)
        d = nxt.setdefault(g, dict.fromkeys(NEXT_KEYS, 0))
        for k in NEXT_KEYS:
            d[k] += f[k]

    play_eps = {(r["game_id"], tuple(r["episode"])) for r in rows
                if r["verified"] and _play_witness(r)}
    eps_game = _sorted_counter(Counter(g for g, _ in play_eps))
    return {
        "matched_steps": _distinct(step_cfg),
        "runs_with_matched_step": _distinct(run_cfg),
        "notes_at_matched_steps": _with_split(dict(sorted(notes.items())), NOTES_KEYS),
        "notes_inconsistent_steps": inconsistent,
        "next_action_at_matched_steps": _with_split(dict(sorted(nxt.items())), NEXT_KEYS),
        "episodes_play_area": {"total": len(play_eps), "per_game": eps_game,
                               **_split(eps_game)},
        "matched_steps_extra": matched_steps_extra(rows),
    }


def summarize(rows: Sequence[dict], selection: Sequence[int], ctx: dict, d12: dict) -> dict:
    rows = sorted(rows, key=lambda r: r["pair"])
    games = _by_game(rows)

    pairs = {"overall": _pair_counts(rows),
             "per_game": {g: _pair_counts(rs) for g, rs in games.items()}}
    extra = {"overall": _extra_counts(rows),
             "per_game": {g: _extra_counts(rs) for g, rs in games.items()}}

    ep_v = _episodes(rows, "verified")
    ep_vf = _episodes(rows, "verified_faithful")
    episodes = {
        "listed": len({tuple(r["episode"]) for r in rows}),
        "with_verified_pair": len(ep_v),
        "with_verified_pair_faithful": len(ep_vf),
        "per_game": {g: {"listed": len({tuple(r["episode"]) for r in rs}),
                         "with_verified_pair": len(_episodes(rs, "verified")),
                         "with_verified_pair_faithful": len(_episodes(rs, "verified_faithful"))}
                     for g, rs in games.items()},
        "n_games_listed": len(games),
        "n_games_with_verified_pair": sum(1 for rs in games.values()
                                          if any(r["verified"] for r in rs)),
    }

    mm = _matched(rows)
    mm_f = _matched(rows, "matched_moment_faithful")
    any_harness = Counter(m["harness"] for r in rows for m in r["moments"]
                          if m.get("matched") and m.get("lost"))
    matched = {
        "total": len(mm),
        "distinct_moments": len({(r["game_id"], m["guid"], m["s"]) for r, m in mm}),
        "per_game": _sorted_counter(Counter(r["game_id"] for r, _ in mm)),
        "per_config": _sorted_counter(Counter(m["config"] for _, m in mm)),
        "per_harness": _sorted_counter(Counter(m["harness"] for _, m in mm)),
        "matched_and_lost_any_harness": _sorted_counter(any_harness),
        "faithful_total": len(mm_f),
        "faithful_per_game": _sorted_counter(Counter(r["game_id"] for r, _ in mm_f)),
    }

    notes: dict[str, dict] = {}
    next_action: dict[str, dict] = {}
    for g, rs in games.items():
        ms = [m for _, m in _matched(rs)]
        if not ms:
            continue
        nd = [m["notes"] for m in ms]
        lengths = [x for d in nd for x in d["notes_lengths"]]
        notes[g] = {
            "matched_moments": len(ms),
            "has_notes": sum(d["has_notes"] for d in nd),
            "measured_context": sum(d["k_source"] == "measured" for d in nd),
            "window_context": sum(d["k_source"] == "window" for d in nd),
            "k_reasons": _sorted_counter(Counter(d["k_reason"] for d in nd)),
            "median_notes_length": statistics.median(lengths) if lengths else None,
            "n_replies": len(lengths),
        }
        next_action[g] = _sorted_counter(Counter(m["next_action"]["class"] for m in ms))

    witness = {"probes": {}, "proposed_sequence": {}, "proposed_sequence_witnesses": []}
    for g, rs in games.items():
        for kind, sel in (("probes", [r for r in rs if r["found_by"] != PROPOSED]),
                          ("proposed_sequence", [r for r in rs if r["found_by"] == PROPOSED])):
            if sel:
                witness[kind][g] = _sorted_counter(Counter(r["witness_class"] for r in sel))
    for r in rows:
        if r["found_by"] == PROPOSED:
            witness["proposed_sequence_witnesses"].append({
                "pair": r["pair"], "game_id": r["game_id"], "counted": r["counts"],
                "witnesses": [{"witness": c["witness"], "n_steps": c["n_steps"],
                               "shown": c["shown"], "first_step": c["first_step"],
                               "first_class": c["first_class"], "last_class": c["last_class"]}
                              for c in r["witnesses"]]})

    skipped = [s for r in rows for s in r["skips"]]
    return _clean({
        "definitions_version": DEFINITIONS_VERSION,
        "pairs_selected": _ranges(selection),
        "n_pairs_selected": len(selection),
        "pairs": pairs,
        "episodes": episodes,
        "matched_moments": matched,
        "notes_in_context": notes,
        "next_action_classes": next_action,
        "witness_classes": witness,
        **distinct_counts(rows),
        "extra": {"what": "D5 harness-faithful variant and the status-line check "
                          "(extra counts, never in place of the primary definition)",
                  **extra},
        "measured_context": {"scope": ctx["scope"], **ctx["table"]},
        "g50t_scores": d12,
        "skipped": {"n": len(skipped),
                    "by_reason": _sorted_counter(Counter(s["reason"] for s in skipped)),
                    "items": skipped},
        "network_blocked": sum(r["network_blocked"] for r in rows),
    })


def _ranges(idx: Sequence[int]) -> str:
    parts, idx = [], sorted(idx)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        parts.append(str(idx[i]) if i == j else f"{idx[i]}-{idx[j]}")
        i = j + 1
    return ",".join(parts)


def _table(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows]
    return out


def summary_markdown(s: dict) -> str:
    keys = ("listed", "in_cache", "replayed_exactly", "counted", "shown", "verified")
    lines = ["# Real-play verifier summary", "",
             (f"Definitions: `{s['definitions_version']}`. Pairs selected: "
              f"{s['pairs_selected']} ({s['n_pairs_selected']}). Numbers come from "
              "`summary.json`; nothing here is compared with the source's counts."), "",
             "## Pairs", ""]
    per = s["pairs"]["per_game"]
    lines += _table(["game", *keys], [[g, *(c[k] for k in keys)] for g, c in per.items()]
                    + [["**all**", *(s["pairs"]["overall"][k] for k in keys)]])
    e = s["episodes"]
    lines += ["", "## Episodes with a verified pair", ""]
    lines += _table(["game", "listed", "with verified pair", "faithful variant"],
                    [[g, c["listed"], c["with_verified_pair"], c["with_verified_pair_faithful"]]
                     for g, c in e["per_game"].items()]
                    + [["**all**", e["listed"], e["with_verified_pair"],
                        e["with_verified_pair_faithful"]]])
    lines += ["", (f"Games listed: {e['n_games_listed']}; games with a verified pair: "
                   f"{e['n_games_with_verified_pair']}."), "", "## Matched moments", ""]
    mm = s["matched_moments"]
    lines += [(f"Total {mm['total']} (pair-moment occurrences), {mm['distinct_moments']} "
               f"distinct; faithful variant {mm['faithful_total']}."), ""]
    lines += _table(["game", "matched moments"], mm["per_game"].items())
    lines += [""] + _table(["configuration", "matched moments"], mm["per_config"].items())
    lines += [""] + _table(["harness", "matched moments", "matched and lost, any harness"],
                           [[h, mm["per_harness"].get(h, 0), n]
                            for h, n in mm["matched_and_lost_any_harness"].items()])
    lines += ["", "## Notes in context at matched moments", ""]
    lines += _table(["game", "moments", "has notes", "measured k", "D5 window",
                     "median notes length"],
                    [[g, c["matched_moments"], c["has_notes"], c["measured_context"],
                      c["window_context"], c["median_notes_length"]]
                     for g, c in s["notes_in_context"].items()])
    lines += ["", "## Next-action classes at matched moments", ""]
    lines += _table(["game", "classes"], [[g, ", ".join(f"{k}: {v}" for k, v in c.items())]
                                          for g, c in s["next_action_classes"].items()])
    lines += _d13_markdown(s)
    w = s["witness_classes"]
    lines += ["", "## Witness classes per pair", "", "Probe pairs:", ""]
    lines += _table(["game", "classes"], [[g, ", ".join(f"{k}: {v}" for k, v in c.items())]
                                          for g, c in w["probes"].items()])
    lines += ["", "Proposed-sequence pairs (reported separately):", ""]
    lines += _table(["game", "classes"], [[g, ", ".join(f"{k}: {v}" for k, v in c.items())]
                                          for g, c in w["proposed_sequence"].items()])
    lines += [""] + _table(["pair", "witness", "steps", "shown", "first class"],
                           [[p["pair"], c["witness"], c["n_steps"], c["shown"], c["first_class"]]
                            for p in w["proposed_sequence_witnesses"] for c in p["witnesses"]])
    x = s["extra"]["overall"]
    lines += ["", "## Extra counts (not the primary definition)", "",
              (f"- Harness-faithful D5: counted {x['counted_faithful']}, verified "
               f"{x['verified_faithful']}."),
              (f"- Status lines equal: {x['status_equal_in_cache']} of the pairs in cache, "
               f"{x['status_equal_counted']} of the counted, {x['status_equal_verified']} of "
               "the verified."), "", "## Measured context (D10)", "",
              f"Scope: {s['measured_context']['scope']}.", ""]
    cfg = s["measured_context"]["configurations"]

    def stat(d: dict | None, k: str) -> str:
        return "" if not d else str(d[k])
    lines += _table(["configuration", "unit", "calls", "measured", "not measured",
                     "frames held med/p90/max", "steps held med/p90/max"],
                    [[c, v["fit"]["unit"], v["n_calls"], v["n_measured"], v["n_not_measured"],
                      "/".join(stat(v["frames_held"], k) for k in ("median", "p90", "max")),
                      "/".join(stat(v["steps_held"], k) for k in ("median", "p90", "max"))]
                     for c, v in cfg.items()])
    lines += [""] + _table(["G50T run", "configuration", "measured", "not measured",
                            "frames held med/p90/max", "steps held med/p90/max"],
                           [[g[:8], v["config"], v["n_measured"], v["n_not_measured"],
                             "/".join(stat(v["frames_held"], k) for k in ("median", "p90", "max")),
                             "/".join(stat(v["steps_held"], k) for k in ("median", "p90", "max"))]
                            for g, v in s["measured_context"]["g50t_runs"].items()])
    d = s["g50t_scores"]
    lines += ["", "## G50T scores (D12, copied from the session records)", "",
              (f"Every G50T recording in the cache ({d['n_recordings']}), whether or not the "
               "pair list has it (D13)."), "",
              f"Field `{d['score_field']}`: {d['score_meaning']}.", ""]
    lines += _table(["run", "configuration", "harness", "score", "state"],
                    [[r["guid"][:8], r["config"], r["harness"], r["score"], r["state"]]
                     for r in d["rows"]])
    sk = s["skipped"]
    lines += ["", f"## Skipped ({sk['n']})", ""]
    lines += _table(["reason", "count"], sk["by_reason"].items())
    lines += [""] + _table(["pair", "moment", "reason"],
                           [[i["pair"], i["moment"], i["reason"]] for i in sk["items"]])
    lines += ["", f"Network connections blocked: {s['network_blocked']}.", ""]
    return "\n".join(lines)


def _d13_markdown(s: dict) -> list[str]:
    """summary.md lines of the D13 sections."""
    st, ru = s["matched_steps"], s["runs_with_matched_step"]
    na, nt = s["next_action_at_matched_steps"], s["notes_at_matched_steps"]
    ep = s["episodes_play_area"]
    lines = ["", "## Distinct matched steps, runs and episodes (D13)", "",
             (f"Matched steps of verified pairs, each (game, run, s) once: {st['total']} "
              f"(G50T {st['g50t']}, other games {st['other_games']}), in "
              f"{ru['total']} runs (G50T {ru['g50t']}, other games {ru['other_games']})."), ""]
    games = sorted(set(st["per_game"]) | set(ep["per_game"]))
    lines += _table(["game", "matched steps", "runs with a matched step",
                     "episodes with a play-area difference"],
                    [[g, st["per_game"].get(g, 0), ru["per_game"].get(g, 0),
                      ep["per_game"].get(g, 0)] for g in games]
                    + [["**G50T**", st["g50t"], ru["g50t"], ep["g50t"]],
                       ["**other games**", st["other_games"], ru["other_games"],
                        ep["other_games"]],
                       ["**all**", st["total"], ru["total"], ep["total"]]])
    lines += [""] + _table(["configuration", "matched steps", "runs with a matched step"],
                           [[c, n, ru["per_config"].get(c, 0)]
                            for c, n in st["per_config"].items()])
    lines += ["", "Notes in context at matched steps (D11, one value per step):", ""]
    lines += _table(["game", *NOTES_KEYS],
                    [[g, *(d[k] for k in NOTES_KEYS)] for g, d in nt["per_game"].items()]
                    + [["**G50T**", *(nt["g50t"][k] for k in NOTES_KEYS)],
                       ["**other games**", *(nt["other_games"][k] for k in NOTES_KEYS)]])
    bad = s.get("notes_inconsistent_steps") or []
    listed = ", ".join(f"{g} {u[:8]} s={k}" for g, u, k in bad)
    lines += ["", f"Steps whose occurrences disagree on notes: {len(bad)}"
              + (f": {listed}." if bad else "."),
              "", "Next action at matched steps (a step counts once):", ""]
    lines += _table(["game", *NEXT_KEYS],
                    [[g, *(d[k] for k in NEXT_KEYS)] for g, d in na["per_game"].items()]
                    + [["**G50T**", *(na["g50t"][k] for k in NEXT_KEYS)],
                       ["**other games**", *(na["other_games"][k] for k in NEXT_KEYS)]])
    lines += ["", ("play_area: the play area (rows 2-61) differs in at least one of the step's "
                   "pairs; ends_game_one_state: exactly one state is GAME_OVER in at least one; "
                   "edge_cell_only: it differs only in one cell of rows 0, 1, 62 or 63 wherever "
                   "it differs; no_difference: no difference in any pair.")]
    ex = s["matched_steps_extra"]
    lines += ["", "More counts at matched steps (D13 addition, a step counts once):", ""]
    lines += _table(["game", *EXTRA_KEYS],
                    [[g, *(d[k] for k in EXTRA_KEYS)] for g, d in ex["per_game"].items()]
                    + [["**G50T**", *(ex["g50t"][k] for k in EXTRA_KEYS)],
                       ["**other games**", *(ex["other_games"][k] for k in EXTRA_KEYS)]])
    lines += ["", ("witness_play_area: a matched moment of a verified pair with a shown witness "
                   "whose first differing step differs in the play area; measured: the notes "
                   "context (D11) was measured in every occurrence; measured_equals_window: "
                   "measured, and the measured k equals the D5 window's step count in every "
                   "occurrence.")]
    return lines


# ── The run ───────────────────────────────────────────────────────────────────


def _read_rows(path: Path) -> list[dict]:
    """Finished rows; a last line cut off by a crash is dropped (Resume-a)."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    rows = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            if i == len(lines) - 1:
                break
            raise
    good = "".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in rows)
    if good != text:
        path.write_text(good, encoding="utf-8", newline="\n")
    return rows


def _write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(_clean(obj), indent=2, ensure_ascii=False, allow_nan=False)
                    + "\n", encoding="utf-8", newline="\n")


def run(run_id: str, pairs_text: str | None = None, workers: int = 1,
        allow_dirty: bool = False, *, pairs_path: Path = io.PAIRS_PATH,
        out_root: Path = OUT_ROOT, raw_root: Path = RAW_OUT_ROOT, git: dict | None = None,
        context_games: Iterable[str] | None = None, log=print) -> dict:
    """Run the verifier; returns meta.json's content. Raises ``Refused`` before writing."""
    global _STATE
    if not _RUN_ID.match(run_id):
        raise Refused(f"--run-id {run_id!r}: use letters, digits, '.', '_' and '-'")
    if not 1 <= workers <= MAX_WORKERS:
        raise Refused(f"--workers {workers}: 1 to {MAX_WORKERS}")
    git = git_info() if git is None else git
    if git["git_dirty"] and not allow_dirty:
        raise Refused("the tree is dirty (git status lists changes outside "
                      f"results/{EXPERIMENT}/); commit first or pass --allow-dirty")
    pairs_data = io.load_pairs(pairs_path)
    all_pairs = pairs_data["pairs"]
    selection = parse_pairs(pairs_text, len(all_pairs))
    started = runmeta.utc_now()
    t_start = time.perf_counter()

    with netguard.no_network() as guard:
        t0 = time.perf_counter()
        ctx = compute_context(pairs_data, context_games)
        t_context = time.perf_counter() - t0
        t0 = time.perf_counter()
        files = input_files([all_pairs[i] for i in selection], ctx["entries"])
        inputs = {_rel(p): io.sha256_file(p) for p in files}
        t_hash = time.perf_counter() - t0
        fingerprint = {
            "definitions_version": DEFINITIONS_VERSION,
            "pairs_sha256": io.sha256_file(pairs_path),
            "spec_sha256": io.sha256_file(SPEC_PATH),
            "selection": _ranges(selection),
            "code_sha256": code_sha256(),
            "context_scope": ctx["scope"],
            "fits_sha256": _sha_text(_clean({c: f.as_dict() for c, f in ctx["fits"].items()})),
            "inputs_sha256": _sha_text(inputs),
            "git_commit": git["git_commit"],
            "versions": versions(),
        }
        raw_dir = raw_root / run_id
        out_dir = out_root / run_id
        raw_dir.mkdir(parents=True, exist_ok=True)
        fp_path = raw_dir / "run_inputs.json"
        if fp_path.exists():
            old = json.loads(fp_path.read_text(encoding="utf-8"))
            if old != _clean(fingerprint):
                diff = sorted(k for k in set(old) | set(fingerprint)
                              if old.get(k) != _clean(fingerprint).get(k))
                raise Refused(f"run {run_id} exists with other inputs ({', '.join(diff)}); "
                              "use a new --run-id")
        else:
            _write_json(fp_path, fingerprint)

        rows_path = raw_dir / "per_pair.jsonl"
        done = {r["pair"]: r for r in _read_rows(rows_path) if r["pair"] in set(selection)}
        todo = [i for i in selection if i not in done]
        n_resumed = len(done)
        log(f"realplay verify {run_id}: {len(selection)} pairs selected, {n_resumed} done, "
            f"{len(todo)} to run, {workers} worker(s); D10 {t_context:.1f} s, "
            f"hashes {t_hash:.1f} s")
        exit_reason = "completed"
        timings: list[float] = []
        worker_blocked = 0
        try:
            with rows_path.open("a", encoding="utf-8", newline="\n") as rows_fh, \
                    (raw_dir / "timing.jsonl").open("a", encoding="utf-8",
                                                    newline="\n") as time_fh:
                def keep(row: dict, seconds: float) -> None:
                    nonlocal worker_blocked
                    rows_fh.write(json.dumps(_clean(row), ensure_ascii=False,
                                             allow_nan=False) + "\n")
                    rows_fh.flush()
                    time_fh.write(json.dumps({"pair": row["pair"],
                                              "seconds": round(seconds, 3)}) + "\n")
                    time_fh.flush()
                    done[row["pair"]] = _clean(row)
                    timings.append(seconds)
                    worker_blocked += row["network_blocked"]
                    log(f"  pair {row['pair']}: {seconds:.1f} s"
                        + (f" ({'; '.join(s['reason'] for s in row['skips'])})"
                           if row["skips"] else ""))

                chunks = _chunks([(i, all_pairs[i]) for i in todo])
                if workers == 1:
                    _STATE = _State(ctx["fits"], ctx["config_of"], guard)
                    for chunk in chunks:
                        for row, sec in _verify_chunk(chunk):
                            keep(row, sec)
                else:
                    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init,
                                             initargs=(ctx["fits"], ctx["config_of"])) as ex:
                        futures = [ex.submit(_verify_chunk, c) for c in chunks]
                        for fut in as_completed(futures):
                            for row, sec in fut.result():
                                keep(row, sec)
        except KeyboardInterrupt:
            exit_reason = "interrupted"
        except BaseException as exc:
            exit_reason = f"error: {type(exc).__name__}: {exc}"
            raise
        finally:
            blocked = list(guard.blocked)
            inv_path = raw_dir / "invocations.jsonl"
            invocations = _read_rows(inv_path)
            meta = {
                "experiment": EXPERIMENT, "run_id": run_id,
                "definitions_version": DEFINITIONS_VERSION,
                "prereg_version": runmeta.prereg_version(io.REPO),
                "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                "allow_dirty": allow_dirty, "versions": fingerprint["versions"],
                "pairs_file": pairs_path.name, "pairs_sha256": fingerprint["pairs_sha256"],
                "spec_sha256": fingerprint["spec_sha256"],
                "code_sha256": fingerprint["code_sha256"],
                "pairs_selected": _ranges(selection), "n_pairs_selected": len(selection),
                "workers": workers, "n_rows_resumed": n_resumed, "n_rows_new": len(timings),
                "context_scope": ctx["scope"], "fits_sha256": fingerprint["fits_sha256"],
                "inputs_root": "PERSISTGYM_RAW_DIR", "n_inputs": len(inputs),
                "inputs_sha256": inputs,
                # main_blocked: the main process's guard (with --workers 1 it also guards
                # the pairs); during_pairs: the sum of the rows' counts, from whichever
                # process ran each pair.
                "network_guard": {"active": True, "main_blocked": len(blocked),
                                  "during_pairs": worker_blocked},
                "timing_s": {"context_d10": round(t_context, 1), "hash_inputs": round(t_hash, 1),
                             "pairs_total": round(sum(timings), 1),
                             "per_pair_median": (round(statistics.median(timings), 2)
                                                 if timings else None),
                             "per_pair_max": round(max(timings), 2) if timings else None,
                             "wall": round(time.perf_counter() - t_start, 1)},
                "raw_rows": f"results/raw/{EXPERIMENT}/{run_id}/per_pair.jsonl",
                "started_utc": invocations[0]["started_utc"] if invocations else started,
                "finished_utc": runmeta.utc_now(),
                "exit_reason": exit_reason,
            }
            out_dir.mkdir(parents=True, exist_ok=True)
            complete = exit_reason == "completed" and len(done) == len(selection)
            if complete:
                rows = [done[i] for i in selection]
                tmp = rows_path.with_suffix(".jsonl.tmp")
                tmp.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False)
                                       + "\n" for r in rows), encoding="utf-8", newline="\n")
                os.replace(tmp, rows_path)
                d12 = sessions.g50t_scores()
                for item in d12["skipped"]:
                    item["path"] = _rel(Path(item["path"]))
                summary = summarize(rows, selection, ctx, d12)
                _write_json(out_dir / "summary.json", summary)
                (out_dir / "summary.md").write_text(summary_markdown(summary),
                                                    encoding="utf-8", newline="\n")
                if blocked or worker_blocked:
                    meta["exit_reason"] = exit_reason = "completed, network attempts blocked"
            this = {"started_utc": started, "finished_utc": meta["finished_utc"],
                    "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
                    "git_dirty_paths": git.get("git_dirty_paths"), "allow_dirty": allow_dirty,
                    "versions": fingerprint["versions"], "workers": workers,
                    "n_rows_new": len(timings), "exit_reason": exit_reason}
            with inv_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(_clean(this), ensure_ascii=False, allow_nan=False) + "\n")
            invocations.append(_clean(this))
            meta["n_invocations"] = len(invocations)
            meta["invocations"] = invocations
            _write_json(out_dir / "meta.json", meta)
    return meta


def _chunks(items: list[tuple[int, dict]]) -> list[list[tuple[int, dict]]]:
    """Consecutive pairs of one game, at most CHUNK per chunk (so recordings are reused)."""
    out: list[list[tuple[int, dict]]] = []
    for item in items:
        if out and len(out[-1]) < CHUNK and out[-1][-1][1]["game_id"] == item[1]["game_id"]:
            out[-1].append(item)
        else:
            out.append([item])
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="arc.realplay.verify", description=__doc__.split("\n")[0])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--pairs", default=None, help="e.g. 0-9 or 0-4,10 (inclusive)")
    ap.add_argument("--workers", type=int, default=1, help=f"1 to {MAX_WORKERS}")
    ap.add_argument("--allow-dirty", action="store_true")
    args = ap.parse_args(argv)
    try:
        meta = run(args.run_id, args.pairs, args.workers, args.allow_dirty)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"exit: {meta['exit_reason']}")
    return 0 if meta["exit_reason"] == "completed" else 1


if __name__ == "__main__":
    # Run the imported module's main, so workers pickle arc.realplay.verify's functions.
    import importlib
    sys.exit(importlib.import_module("arc.realplay.verify").main())

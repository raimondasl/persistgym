"""Option C breakdown: where the decision results come from (``docs/g50t-causal-design.md``).

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I \\
        arc/realplay/decisions_breakdown.py [--decisions-run-id <id>] [--second <rows.jsonl>] \\
        [--out-dir <dir>] [--allow-dirty] [--overwrite]

It reads a finished ``decisions.py`` run (by default the latest under
``results/realplay_decisions/``), its raw rows, the second implementation's rows
(``indep/search_b.py --cross``), the pair list and the cached recordings and game files
(read only, through ``PERSISTGYM_RAW_DIR``), and writes ``breakdown.json``, ``breakdown.md``
and ``meta.json`` to ``results/realplay_decisions/breakdown/<decisions run id>/``
(``--out-dir`` for a trial elsewhere). One process, offline inside ``netguard.no_network()``.
Every number of ``breakdown.md`` comes from this script.

**Definitions** (version ``DEFINITIONS_VERSION``; C0-C7 are ``decisions.py``'s, S1-S6
``solver.py``'s, B1-B9 ``indep/search_b.py``'s):

- BD0. *Inputs, checked before anything is written.* The decisions run's ``meta.json`` must
  say ``exit_reason`` ``completed`` exactly; the pair list and every cached input it lists
  must still have the sha256 it records; every row must match the pair list (the pair's
  game, its ``episode`` field and each moment's guid, s, config and harness), since sections
  2, 4 and 6 key on those fields; and ``decisions.summarize`` on its raw rows must give its
  ``summary.json`` exactly (the rows' own sha256 is not in meta.json, so this ties them to the
  committed summary). The code: every file of the run's ``code_sha256`` but
  ``solver_check.py`` is compared with the current file; a difference in ``CODE_MUST_MATCH``
  (solver.py, replay.py, decisions.py, io.py, history.py) refuses the run, any other is
  listed in meta.json and in the markdown header. The second implementation's ``meta.json``
  (beside its rows) must say ``cross`` and ``completed`` and name the same pair list, and a
  dirty tree there refuses the run unless ``--allow-dirty``; its commit, dirty flag, time
  limit and pairs written are copied to meta.json; its last row per pair counts. A failed
  check refuses the run. The sha256 of every file read goes to meta.json.
- BD1. *Units and scope.* Pairs, and episodes, for relations; D13 matched steps (C7: the
  distinct ``(game, run, s)`` of the matched moments of verified pairs) for anything about
  the runs' decisions; never occurrences. Only verified pairs (C0) count. A *moment* is a
  distinct ``(run, s)`` state; a *pair-moment* is one of the two moment slots of a verified
  pair (2 per pair, so a moment in several pairs is counted once per pair). The step-level
  sections (4, 5, 6, 7a, 8, 9) cover the runs that hold matched steps (D5: Standard harness);
  the pair-level sections (0-3, 4b's pair counts, 7b, 7c) cover every verified pair, whose
  other moment can come from any recording (a Provider Adapter one included) and need not be
  a matched moment. The scope sentence of breakdown.md is built from these counts and from
  each step run's levels cleared (section 6).
- BD2. *Progress.* A moment, or a step, makes **progress** when its shortest length L is below
  the cap (``1 + L(start)`` = 18, C1) and makes **no progress** when L equals the cap: RESET
  and then the start's 17 actions is a shortest way. ``unknown`` when its root search timed
  out. A pair's *pattern* is the sorted pair of its moments' classes.
- BD3. *Agreement with the second implementation* (section 0). Per pair-moment: L and the
  optimal first-action set F (as sets) against search_b's ``length`` and ``first_set``; per
  pair: the relation (C2) of search_b's two sets, and its own ``sets`` field. search_b's
  action lengths give ``e_X(m) = length_X(m) - L_X``: exact for the actions in
  ``action_lengths`` (with ``--cross``: F, RESET and the other moment's F), else the interval
  ``[at_least - L_X, 2 + d(S) - L_X]`` (any action, then RESET, then the start's d(S)
  actions). (a) is ``min over m in F(other) of e_X(m)`` and (b) ``min over m of
  max(e_A(m), e_B(m))``, as intervals (C6); a value is *pinned* when the interval is a
  point. Agreement needs both sides pinned and equal; a disagreement is a pinned difference
  or two disjoint intervals; the rest is ``not pinned`` (search_b did not search far enough
  to fix it, B7), with whether the decisions value lies inside search_b's interval.
- BD4. *Relation by progress pattern* (section 1): verified pairs per relation and pattern;
  every disjoint pair should be progress against no progress (others are listed). A
  non-disjoint pair has *a second move tying RESET* when at least one of its moments has
  RESET and at least one other move in F.
- BD5. *Episodes* (section 2): the rows' ``episode`` field ``[guid_a, guid_b, offset]`` (a pair
  of runs at a fixed step offset) as one key; counted over verified pairs, with the number
  of distinct run pairs ``(guid_a, guid_b)`` they cover.
- BD6. *Replayed states* (sections 3, 7 and 8). Each recording is replayed once, from line 0
  to its largest needed moment, with D6's check at every line (the engine's frames equal
  the line's ``data.frame``; an engine error is a mismatch), exactly the steps
  ``replay.replay_to`` makes for each moment; a deep copy (S2) of the game is kept at every
  moment of a verified pair. Read from it: the timer counter ``ucorwtereb``; the move log
  ``areahjypvy`` (the successful moves since the last rewind or RESET: the script a rewind
  would give the next ghost); the ghosts ``rloltuowth``; the slots used ``rlazdofsxb``; the
  player cell; ``solver.fingerprint`` (S3: everything but the timer, the action count and
  per-action fields); S5's bound (``solver.bound_value``), which must equal the row's
  ``h_root`` (checked).
- BD7. *Hidden difference at disjoint pairs* (section 3): for each disjoint pair, both
  moments' log lengths, ghosts, slots and counters, and whether the player cells and slots
  are equal; the tallies count pairs (a state that is a side of several pairs is counted in
  each), and the distinct states on each side are counted too.
  *Log swap* (a behaviour test): the no-progress state is copied, its move log
  ``areahjypvy`` replaced by the progress side's, and solved with the run's budget (S6);
  likewise the progress state with the no-progress side's log. A swap *reproduces* when L
  and F (as sets) become the other side's row values. Everything else is left as it is
  (the counter, the sprite list, ``uocsatwnyt`` and the rest).
  *Field walk* (names only): the fields a walk of the two game objects finds different,
  besides the move log, with what S3 leaves out skipped (the timer counter and bar x, the
  action count, per-action fields, the clean and other levels). Attribute paths, list and
  dict positions written ``[]``/``{}``. Lists, tuples and dicts of equal size are compared
  position by position; one of another size is one difference and is not walked (its common
  prefix neither); sets are compared by size only; an object with no ``__dict__`` that is
  not an atom, array or container stops the walk (``TypeError``, as ``solver.fingerprint``).
  A ``_sprites`` list whose sprites have unique keys ``(_name, _x, _y, _layer)`` and the same
  keys on both sides in another order is one item, ``<path> (drawing order)``, and its
  sprites are then compared by key; otherwise it is walked by position. The walk does not
  say whether a field can change any future. Two of the fields it can name are written
  before they are read: ``uocsatwnyt``, the copy of the log taken when a rewind starts
  (``g50t.py`` L2721) and read only when that rewind makes a ghost (L2771); and a button
  connector's ``flzkzvlsvl``, set at L2160 just before its only read in that class (L2161).
- BD8. *Steps* (section 4): matched steps by progress and per run (guid, config). A step is
  *disjoint in some pair* when one of its pairs is disjoint and *in every pair* when all
  are; the same for (a) > 0 (C3, C6's ``positive``). A step's own L must agree over its
  occurrences (C7, checked).
- BD9. *Next action* (section 5): C5's label of line s + 1 at each matched step (``not
  asked`` without one), by progress class; at no-progress steps how often it is RESET; at
  progress steps how often it is in F, and the sets F.
- BD10. *RESET lines* (section 6), in each Standard run that holds a matched step, from the
  recording alone: every RESET line after the opening line 0 is *issued by the harness after
  GAME_OVER* when it carries no action metadata (``io.metadata`` None: no model call) and the
  previous line's state is ``GAME_OVER`` (the harness forces RESET on a GAME_OVER frame,
  ``arc/upstream/benchmarking/base.py`` ``_forced_action_for_frame``); *chosen by the model*
  when it carries metadata and the previous state is not ``GAME_OVER``; ``unclear``
  otherwise (listed). The matched steps whose next line is a RESET are classed the same way.
  A run *spent the budget* when it has ``budget + 1`` lines (BD13).
- BD11. *Timer* (section 7). The level is lost when the counter reaches ``2 * (bar width +
  1)`` = 130 (S3), and only non-RESET actions raise it, so the timer *can bind* at a state
  only when ``counter + L >= 130``: below that every sequence of L actions fits (whether it
  does bind is what (b) asks). (a) Matched steps where it can bind. (b) *Sensitivity, not a
  reading*: every moment of a verified pair where it can bind, and both moments of every
  pair that holds one, is solved again from a copy whose counter and bar are set as at the
  level-1 start (counter 0, bar x 0; S3's residual stays 0), with the run's budget; a
  *control* solve of the unchanged copy must give the row's L and F. Pairs whose relation
  would change are listed. At a moment where the timer cannot bind, setting it back changes
  neither L nor F (a shorter or new sequence of at most L actions would fit the real timer
  too), so the other moments keep their rows' sets. (c) Pairs whose two states *differ only
  in the timer counter*: equal fingerprints (S3) and different counters.
- BD12. *History-proof no progress* (section 8), from S5's bound: a level-1 state is
  history-proof when the bound is ``1 + H0`` (``H0 = db(start) + 1 + ds``; 18, the cap, here)
  for every move log the player could carry at its cell. That holds (i) at a GAME_OVER state
  (``bound_value`` returns ``1 + H0`` there), and (ii) in the bound's no-ghost case, when its
  conditions hold (every ``Layout`` check, so the strong bound applies; level 1; the player
  neither on the goal side nor on a door cell; one button cell; the log's walk ending at the
  player, which every real log does; no ghost; no slot used; nothing but the player in the
  button's entity set) and ``db(pos) + 1 + ds >= 1 + H0``, i.e. ``db(pos) >= H0 - ds``
  (5 here: the button at least 5 moves from the player's cell): there the bound is
  ``min(db(pos) + 1 + ds, 1 + H0)``, which reads the player's cell and not the log. Every
  other state, a ghost state with bound ``1 + H0`` included (whose value depends on the
  ghost's hidden script), is not history-proof. ``H0``, ``ds``, ``db(start)`` and the
  threshold come from the layout and are written to breakdown.json.
- BD13. *Level budget* (section 9): the harness's level-1 budget is
  ``arc.public.sessions.level_budget(baseline_actions[0])`` = ``ceil(78 * 5.0)`` = 390 actions
  (``baseline_actions`` from the cached game's metadata.json; the multiplier is
  ``sessions.BUDGET_MULTIPLIER``, which its docstring confirms by data checks only: the
  published runs predate the pin and their configs are not in the repo). Per that
  docstring, forced RESETs count against the budget and the opening RESET does not
  (agent.py L678-679, L767-768). So a Standard run that spends it on level 1 has 391 lines,
  the opening RESET and then 390 actions, and after line s ``390 - s`` actions are left; a
  step *cannot clear level 1 in the budget* when ``390 - s < L``. Only steps of runs that
  have exactly ``budget + 1`` lines and cleared no level count; the others are listed apart.
- BD14. *Size of (a) and (b)* (section 4b), from the rows alone. At the moments with L = cap,
  ``solver.move_value`` values every non-optimal move at ``remaining = cap`` with no search
  (``how`` = ``cap``), so its extra length is exactly 1; the section counts those move values
  by ``how`` and extra length, as pair-moments and as distinct moments. At disjoint pairs:
  F on the no-progress side; (a) there by value and by the ``how`` of the move(s) of the
  other side's F that attain it; how often (a) on the progress side equals ``cap - L``
  (RESET, then the start's actions); and how often (b)'s moves include a move optimal in
  neither state. (b) per pair by relation and value. Per matched step, the largest (a) over
  its pairs, by progress class and by whether the step is disjoint in some pair.

**Choices.** Dirty-a as ``decisions.py`` (``--allow-dirty`` to run on a dirty tree, for
trials, and only with ``--out-dir``, so a trial never writes over the committed outputs);
outputs go only to ``--out-dir`` (default ``results/realplay_decisions/breakdown/<run id>/``);
an existing output folder whose meta.json names another commit or other code (or that holds
outputs without a meta.json) is refused unless ``--overwrite``. ``breakdown.json`` and
``breakdown.md`` hold no timestamp or timing, so a re-run gives the same bytes; meta.json
holds the git state, the PREREG.md version, the versions, every input's sha256, the
invocation (argv), the config (run id, second rows, output folder, flags, re-solve budget)
and its sha256, the network guard and timing. Cache: one recording is loaded at a time and
``io.load_lines``'s cache is cleared.

**What it does not show.** Everything here is exploratory. The step counts come from the
runs that hold matched steps (5 Standard runs that never cleared level 1, in this run); the
pair counts come from every verified pair, in recordings that include Provider Adapter runs.
The game was chosen after the real-play counts, and the pairs were found by a search for
aliasing. It does not show what the models would do with the hidden state, other histories
that share a window, later levels, or anything about other games.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import sys
import time
from collections import Counter
from collections.abc import Iterable, Sequence
from enum import Enum
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np

from arc.public.sessions import BUDGET_MULTIPLIER, level_budget
from arc.realplay import decisions, io, netguard, replay, solver
from arc.realplay.decisions import DISJOINT, EQUAL, OVERLAP, UNKNOWN
from common import runmeta

EXPERIMENT = "realplay_decisions_breakdown"
DEFINITIONS_VERSION = "realplay-decisions-breakdown-2026-11-30.2"
G50T = solver.GAME_ID
OUT_ROOT = decisions.OUT_ROOT / "breakdown"
SECOND_DIR = "indep_b"
CODE_MUST_MATCH = ("solver.py", "replay.py", "decisions.py", "io.py", "history.py")
CODE_NOT_COMPARED = ("solver_check.py",)
STANDARD = "standard"
DRAWING_ORDER = "(drawing order)"
PROGRESS, NO_PROGRESS = "progress", "no progress"
PATTERNS = ("no progress + no progress", "progress + no progress", "progress + progress",
            UNKNOWN)
RELATION_ORDER = (EQUAL, OVERLAP, DISJOINT, UNKNOWN)
HP_GAME_OVER, HP_FAR = "game over", "no ghost, far from the button"
MODEL, HARNESS, UNCLEAR = "chosen by the model", "issued by the harness after GAME_OVER", \
    "unclear"


class Refused(RuntimeError):
    """The run was refused before anything was written (dirty tree, changed inputs, ...)."""


# ── Small helpers ─────────────────────────────────────────────────────────────


def _counter(c: Counter) -> dict:
    return decisions._counter(c)


def _length(m: dict) -> int | None:
    sv = m.get("solve") or {}
    return sv.get("length") if sv.get("status") == solver.SOLVED else None


def _first(m: dict) -> list[str] | None:
    sv = m.get("solve") or {}
    return list(sv["first_actions"]) if sv.get("status") == solver.SOLVED else None


def set_key(first: Sequence[str] | None) -> str:
    return "+".join(first) if first is not None else UNKNOWN


def progress_of(length: int | None, cap: int) -> str:
    """BD2: progress (L < cap), no progress (L == cap) or unknown."""
    if length is None:
        return UNKNOWN
    if length > cap:
        raise ValueError(f"length {length} above the cap {cap} (C1 proves L <= cap)")
    return PROGRESS if length < cap else NO_PROGRESS


def pattern(rels: Sequence[str]) -> str:
    """BD2: a pair's sorted progress pattern."""
    if UNKNOWN in rels:
        return UNKNOWN
    n = sum(r == PROGRESS for r in rels)
    return PATTERNS[n]


def _verified(rows: Iterable[dict]) -> list[dict]:
    return sorted((r for r in rows if r["verified"]), key=lambda r: r["pair"])


def _short(guid: str) -> str:
    return guid[:8]


def _key(m: dict) -> tuple[str, int]:
    return (m["guid"], m["s"])


def _steps(rows: Sequence[dict]) -> dict[tuple[str, str, int], list[tuple[dict, dict]]]:
    return decisions.matched_steps(rows)


def _step_own(occ: list[tuple[dict, dict]]) -> dict:
    """A step's own values (BD8: checked equal over its occurrences)."""
    vals = {json.dumps([_length(m), _first(m), (m.get("next_action") or {}).get("label")])
            for _, m in occ}
    if len(vals) > 1:
        raise ValueError(f"step {_key(occ[0][1])}: its own values differ between occurrences")
    return occ[0][1]


def _runs_of(rows: Sequence[dict]) -> dict[str, str]:
    return {m["guid"]: m["config"] for r in rows for m in r["moments"]}


def _plural(n: int, word: str, words: str | None = None) -> str:
    return f"{n} {word if n == 1 else (words or word + 's')}"


# ── Scope (BD1) ────────────────────────────────────────────────────────────────


def scope(rows: Sequence[dict], s6: dict) -> dict:
    """BD1: what the step-level and the pair-level counts cover."""
    ver = _verified(rows)
    other_h = [r for r in ver if any(m["harness"] != STANDARD for m in r["moments"])]
    unmatched = [r for r in ver if any(not m.get("matched_moment") for m in r["moments"])]
    other_ids = {r["pair"] for r in other_h}
    unmatched_std = [r for r in unmatched if r["pair"] not in other_ids]
    other_guids = {m["guid"] for r in other_h for m in r["moments"] if m["harness"] != STANDARD}
    return {
        "pairs": len(ver),
        "recordings": len({m["guid"] for r in ver for m in r["moments"]}),
        "moments": len({_key(m) for r in ver for m in r["moments"]}),
        "pair_moments": sum(len(r["moments"]) for r in ver),
        "pairs_with_other_harness": len(other_h),
        "pairs_with_other_harness_disjoint": sum(r["relation"] == DISJOINT for r in other_h),
        "pairs_with_two_other_harness": sum(all(m["harness"] != STANDARD for m in r["moments"])
                                           for r in other_h),
        "other_harnesses": sorted({m["harness"] for r in other_h for m in r["moments"]
                                   if m["harness"] != STANDARD}),
        "other_harness_recordings": len(other_guids),
        "pairs_with_unmatched_moment": len(unmatched),
        "pairs_with_unmatched_moment_other_harness": len(unmatched) - len(unmatched_std),
        "pairs_with_unmatched_standard_moment_only": len(unmatched_std),
        "step_runs": s6["runs"],
        "step_runs_all_standard": s6["all_standard"],
        "step_runs_that_cleared_a_level": sum(x["max_levels_completed"] > 0
                                              for x in s6["per_run"]),
    }


def runs_phrase(sc: dict) -> str:
    """BD1: the step runs, from section 6's facts (never typed in)."""
    n = sc["step_runs"]
    kind = ("Standard run" if n == 1 else "Standard runs") if sc["step_runs_all_standard"] \
        else ("run" if n == 1 else "runs") + " (not all Standard)"
    cleared = sc["step_runs_that_cleared_a_level"]
    tail = ("that never cleared level 1" if cleared == 0
            else f"({cleared} of them cleared level 1)")
    return f"{n} {kind} {tail}"


def _harness_names(sc: dict) -> str:
    return " or ".join(h.title() if h == "provider adapter" else h
                       for h in sc["other_harnesses"]) or "another harness"


def pairs_phrase(sc: dict) -> str:
    """BD1: the pairs, their recordings and the moments from other harnesses."""
    out = (f"{_plural(sc['pairs'], 'verified pair')} in "
           f"{_plural(sc['recordings'], 'recording')}")
    if sc["pairs_with_other_harness"]:
        names = _harness_names(sc)
        out += (f"; {sc['pairs_with_other_harness']} of those pairs "
                f"({sc['pairs_with_other_harness_disjoint']} of them disjoint) have "
                + ("one moment" if sc["pairs_with_two_other_harness"] == 0 else "a moment")
                + f" from a {names} run ({_plural(sc['other_harness_recordings'], 'recording')})")
    out += (f"; {sc['pairs_with_unmatched_moment']} pairs have a moment that is not a matched "
            f"moment ({sc['pairs_with_unmatched_moment_other_harness']} with a moment from "
            f"another harness, {sc['pairs_with_unmatched_standard_moment_only']} with only "
            f"Standard moments)")
    return out


# ── Section 0: agreement with search_b (BD3) ───────────────────────────────────


def _b_extra(mb: dict, label: str, length: int, top: int) -> dict:
    exact = mb.get("action_lengths") or {}
    lower = mb.get("action_lengths_at_least") or {}
    if label in exact:
        v = exact[label] - length
        return decisions.interval(v, v)
    if label in lower:
        return decisions.interval(lower[label] - length, top - length)
    return decisions.interval(0, top - length)


def _compare(mine: dict | None, theirs: dict | None) -> str:
    """BD3: agree / disagree / not pinned / not comparable for two intervals."""
    if mine is None or theirs is None:
        return "not comparable"
    hi_m = math.inf if mine["hi"] is None else mine["hi"]
    hi_t = math.inf if theirs["hi"] is None else theirs["hi"]
    if mine["lo"] > hi_t or theirs["lo"] > hi_m:
        return "disagree"
    if mine["exact"] and theirs["exact"]:
        return "agree" if mine["value"] == theirs["value"] else "disagree"
    return "not pinned"


def agreement(rows: Sequence[dict], rows_b: dict[int, dict], top: int) -> dict:
    """Section 0 (BD3). ``rows_b``: search_b's last row per pair; ``top = 2 + d(S)``."""
    tally: Counter = Counter()
    status_b: Counter = Counter()
    issues: list[dict] = []
    not_pinned_a: list[dict] = []
    not_pinned_b: list[dict] = []
    for r in _verified(rows):
        rb = rows_b.get(r["pair"])
        if rb is None:
            tally["pairs_missing_in_second"] += 1
            issues.append({"pair": r["pair"], "what": "pair missing in the second rows"})
            continue
        by_key = {(m["guid"], m["s"]): m for m in rb.get("moments", [])}
        mbs = [by_key.get(_key(m)) for m in r["moments"]]
        solved_b = [mb is not None and mb.get("status") == "solved" for mb in mbs]
        for mb in mbs:
            status_b[(mb or {}).get("status", "missing")] += 1
            if mb is not None and mb.get("status") == "solved":
                tally["second_verified"] += bool(mb.get("verified"))
                tally["second_copy_check_equal"] += bool((mb.get("copy_check") or {})
                                                         .get("equal"))
                tally["second_cross_errors"] += "cross_error" in mb
        for j, (m, mb) in enumerate(zip(r["moments"], mbs, strict=True)):
            ok = solved_b[j]
            for what, mine, theirs in (
                    ("length", _length(m), mb.get("length") if ok else None),
                    ("set", sorted(_first(m) or []) or None,
                     sorted(mb.get("first_set") or []) if ok else None)):
                if mine is None or theirs is None:
                    tally[f"moment_{what}_not_comparable"] += 1
                elif mine == theirs:
                    tally[f"moment_{what}_agree"] += 1
                else:
                    tally[f"moment_{what}_disagree"] += 1
                    issues.append({"pair": r["pair"], "moment": j, "what": what,
                                   "decisions": mine, "second": theirs})
        firsts_b = [mb.get("first_set") if ok else None for mb, ok in zip(mbs, solved_b,
                                                                           strict=True)]
        rel_b = decisions.relation(*firsts_b) if all(solved_b) else UNKNOWN
        for what, theirs in (("relation", rel_b), ("relation_field", rb.get("sets"))):
            if r["relation"] in (None, UNKNOWN) or theirs in (None, UNKNOWN):
                tally[f"pair_{what}_not_comparable"] += 1
            elif r["relation"] == theirs:
                tally[f"pair_{what}_agree"] += 1
            else:
                tally[f"pair_{what}_disagree"] += 1
                issues.append({"pair": r["pair"], "what": what, "decisions": r["relation"],
                               "second": theirs})
        if not all(solved_b):
            tally["moment_a_not_comparable"] += 2
            tally["pair_b_not_comparable"] += 1
            continue
        lens_b = [mb["length"] for mb in mbs]
        for j, m in enumerate(r["moments"]):
            mb, o = mbs[j], 1 - j
            a_b = decisions.interval_min(_b_extra(mb, lab, lens_b[j], top)
                                         for lab in mbs[o]["first_set"])
            verdict = _compare(m.get("extra_other"), a_b)
            tally[f"moment_a_{verdict.replace(' ', '_')}"] += 1
            if verdict == "disagree":
                issues.append({"pair": r["pair"], "moment": j, "what": "(a)",
                               "decisions": m.get("extra_other"), "second": a_b})
            elif verdict == "not pinned":
                not_pinned_a.append({"pair": r["pair"], "moment": j,
                                     "decisions": decisions.value_key(m.get("extra_other")),
                                     "second": [a_b["lo"], a_b["hi"]]})
        per = {lab: decisions.interval_max([_b_extra(mbs[0], lab, lens_b[0], top),
                                            _b_extra(mbs[1], lab, lens_b[1], top)])
               for lab in solver.ACTIONS}
        b_b = decisions.interval_min(per.values())
        mine_b = r.get("regret_safe")
        verdict = _compare(mine_b, b_b)
        tally[f"pair_b_{verdict.replace(' ', '_')}"] += 1
        if verdict == "disagree":
            issues.append({"pair": r["pair"], "what": "(b)", "decisions": mine_b,
                           "second": b_b})
        elif verdict == "not pinned":
            not_pinned_b.append({"pair": r["pair"],
                                 "decisions": decisions.value_key(mine_b),
                                 "second": [b_b["lo"], b_b["hi"]]})
    keys = ("moment_length", "moment_set", "pair_relation", "pair_relation_field",
            "moment_a", "pair_b")
    out = {k: {v: tally[f"{k}_{v}"] for v in ("agree", "disagree", "not_pinned",
                                                "not_comparable")
               if not (k in keys[:4] and v == "not_pinned")} for k in keys}
    return {
        "counts": out, "second_statuses": _counter(status_b),
        "second_checks": {k: tally[k] for k in ("second_verified", "second_copy_check_equal",
                                                "second_cross_errors")},
        "pairs_missing_in_second": tally["pairs_missing_in_second"],
        "disagreements": issues,
        "a_not_pinned": not_pinned_a, "b_not_pinned": not_pinned_b,
        "top": top,
    }


# ── Section 1: relation by progress pattern (BD4) ──────────────────────────────


def relation_by_progress(rows: Sequence[dict], cap: int) -> dict:
    ver = _verified(rows)
    table: dict[str, Counter] = {k: Counter() for k in (EQUAL, OVERLAP, DISJOINT, UNKNOWN,
                                                         "non-disjoint")}
    counter_examples = []
    tie_pairs, tie_both, tie_sets = 0, 0, Counter()
    for r in ver:
        pat = pattern([progress_of(_length(m), cap) for m in r["moments"]])
        rel = r["relation"] if r["relation"] in RELATION_ORDER else UNKNOWN
        table[rel][pat] += 1
        if rel in (EQUAL, OVERLAP):
            table["non-disjoint"][pat] += 1
            ties = [f for f in (_first(m) for m in r["moments"])
                    if f is not None and "RESET" in f and len(f) >= 2]
            if ties:
                tie_pairs += 1
                tie_both += len(ties) == 2
                for f in {set_key(f) for f in ties}:
                    tie_sets[f] += 1
        if rel == DISJOINT and pat != "progress + no progress":
            counter_examples.append({"pair": r["pair"], "pattern": pat})
    nd = sum(table["non-disjoint"].values())
    return {
        "pairs": len(ver),
        "table": {k: {p: c[p] for p in PATTERNS} for k, c in table.items()},
        "disjoint_counter_examples": counter_examples,
        "non_disjoint_pairs": nd,
        "second_move_ties_reset": {"pairs": tie_pairs, "both_moments": tie_both,
                                   "by_set": _counter(tie_sets)},
    }



# ── Section 2: episodes (BD5) ──────────────────────────────────────────────────


def episodes(rows: Sequence[dict]) -> dict:
    eps: dict[tuple, list[str]] = {}
    for r in _verified(rows):
        eps.setdefault(tuple(r["episode"]), []).append(r["relation"])
    with_dis = [v for v in eps.values() if DISJOINT in v]
    return {
        "episodes": len(eps),
        "run_pairs": len({e[:2] for e in eps}),
        "with_disjoint_pair": len(with_dis),
        "with_differing_sets": sum(1 for v in eps.values() if DISJOINT in v or OVERLAP in v),
        "disjoint_pairs_per_such_episode": _counter(Counter(v.count(DISJOINT)
                                                            for v in with_dis)),
        "pairs_per_episode": _counter(Counter(len(v) for v in eps.values())),
    }


# ── Section 4: matched steps (BD8) ─────────────────────────────────────────────


def step_breakdown(rows: Sequence[dict], cap: int) -> dict:
    steps = _steps(rows)
    runs = _runs_of(rows)
    by_prog: Counter = Counter()
    per_run: dict[str, Counter] = {}
    dis_some: Counter = Counter()
    dis_some_run: dict[str, Counter] = {}
    flags: Counter = Counter()
    for (_, guid, _s), occ in steps.items():
        own = _step_own(occ)
        prog = progress_of(_length(own), cap)
        by_prog[prog] += 1
        pr = per_run.setdefault(guid, Counter())
        pr["steps"] += 1
        pr[prog] += 1
        rels = [r["relation"] for r, _ in occ]
        signs = [decisions.sign(m.get("extra_other")) for _, m in occ]
        some, every = DISJOINT in rels, all(x == DISJOINT for x in rels)
        flags["disjoint_some"] += some
        flags["disjoint_every"] += every
        flags["a_positive_some"] += "positive" in signs
        flags["a_positive_every"] += all(x == "positive" for x in signs)
        flags["more_than_one_pair"] += len(occ) > 1
        if some:
            dis_some[prog] += 1
            dis_some_run.setdefault(guid, Counter())[prog] += 1
            pr["disjoint_some"] += 1
            pr["disjoint_every"] += every
    table = []
    for guid in sorted(per_run):
        c = per_run[guid]
        d = dis_some_run.get(guid, Counter())
        table.append({"guid": guid, "config": runs[guid], "steps": c["steps"],
                      NO_PROGRESS: c[NO_PROGRESS], PROGRESS: c[PROGRESS],
                      UNKNOWN: c[UNKNOWN],
                      "disjoint_some": c["disjoint_some"],
                      "disjoint_some_no_progress": d[NO_PROGRESS],
                      "disjoint_some_progress": d[PROGRESS],
                      "disjoint_every": c["disjoint_every"]})
    return {
        "steps": len(steps), "runs": len(per_run),
        "by_progress": {k: by_prog[k] for k in (NO_PROGRESS, PROGRESS, UNKNOWN)},
        "disjoint_some_pair": flags["disjoint_some"],
        "disjoint_every_pair": flags["disjoint_every"],
        "disjoint_some_by_progress": {k: dis_some[k] for k in (NO_PROGRESS, PROGRESS,
                                                                UNKNOWN)},
        "a_positive_some_pair": flags["a_positive_some"],
        "a_positive_every_pair": flags["a_positive_every"],
        "steps_in_more_than_one_pair": flags["more_than_one_pair"],
        "per_run": table,
    }


# ── Section 4b: size of (a) and (b) (BD14) ─────────────────────────────────────

DIS_SOME, DIS_NONE = "disjoint in some pair", "disjoint in no pair"


def _move_key(v: dict) -> str:
    """A first move's value as ``<how>, extra <value>`` (C6: ``unknown`` unless pinned)."""
    x = decisions.interval(v["extra_lo"], v["extra_hi"])
    return f"{v.get('how')}, extra {decisions.value_key(x)}"


def _attaining_hows(m: dict, first_other: Sequence[str] | None) -> str:
    """The ``how`` of the moves of the other side's F that attain (a) at ``m``."""
    a = m.get("extra_other")
    if a is None or not a["exact"] or first_other is None:
        return UNKNOWN
    hows = {str(m["moves"][lab].get("how")) for lab in first_other
            if m["moves"][lab]["extra_lo"] == a["value"] == m["moves"][lab]["extra_hi"]}
    return "+".join(sorted(hows)) or UNKNOWN


def regret_sizes(rows: Sequence[dict], cap: int) -> dict:
    """Section 4b (BD14), from the rows alone."""
    ver = _verified(rows)
    cap_pm: Counter = Counter()
    cap_distinct: dict[tuple, str] = {}
    cap_moments: set[tuple[str, int]] = set()
    n_cap_pm = 0
    for r in ver:
        for m in r["moments"]:
            if _length(m) != cap:
                continue
            n_cap_pm += 1
            cap_moments.add(_key(m))
            f = set(_first(m) or [])
            for lab in solver.ACTIONS:
                if lab in f:
                    continue
                k = _move_key(m["moves"][lab])
                cap_pm[k] += 1
                if cap_distinct.setdefault((*_key(m), lab), k) != k:
                    raise ValueError(f"moment {_key(m)}: {lab} is valued differently in "
                                     "two pairs")
    f_np: Counter = Counter()
    a_np: Counter = Counter()
    a_p_cap, n_dis, b_neither, b_moves_known = 0, 0, 0, 0
    for r in ver:
        sides = progress_sides(r, cap) if r["relation"] == DISJOINT else None
        if sides is None:
            continue                                  # other patterns: listed in section 1
        n_dis += 1
        p, n = sides
        f_np[set_key(_first(n))] += 1
        a_np[f"{decisions.value_key(n.get('extra_other'))} "
             f"({_attaining_hows(n, _first(p))})"] += 1
        a_p = p.get("extra_other")
        a_p_cap += bool(a_p and a_p["exact"] and a_p["value"] == cap - _length(p))
        safe = (r.get("regret_safe") or {}).get("moves")
        if safe is not None:
            b_moves_known += 1
            b_neither += any(x not in _first(p) and x not in _first(n) for x in safe)
    b_by_rel = {rel: Counter() for rel in RELATION_ORDER}
    for r in ver:
        rel = r["relation"] if r["relation"] in RELATION_ORDER else UNKNOWN
        b_by_rel[rel][decisions.value_key(r.get("regret_safe"))] += 1
    step_max = {k: {DIS_SOME: Counter(), DIS_NONE: Counter()}
                for k in (NO_PROGRESS, PROGRESS, UNKNOWN)}
    for occ in _steps(rows).values():
        prog = progress_of(_length(_step_own(occ)), cap)
        vals = [m.get("extra_other") for _, m in occ]
        top = (decisions.value_key(decisions.interval_max(vals))
               if all(v is not None for v in vals) else UNKNOWN)
        dis = DIS_SOME if any(r["relation"] == DISJOINT for r, _ in occ) else DIS_NONE
        step_max[prog][dis][top] += 1
    return {
        "cap_pair_moments": n_cap_pm, "cap_moments": len(cap_moments),
        "cap_non_optimal_by_how_extra": {"pair_moments": _counter(cap_pm),
                                         "moments": _counter(Counter(cap_distinct.values()))},
        "disjoint_pairs": n_dis,
        "disjoint_no_progress_first": _counter(f_np),
        "disjoint_no_progress_a": _counter(a_np),
        "disjoint_progress_a_is_cap_minus_length": a_p_cap,
        "disjoint_b_moves_known": b_moves_known,
        "disjoint_b_has_move_optimal_in_neither": b_neither,
        "b_by_relation": {k: _counter(c) for k, c in b_by_rel.items()},
        "step_max_a": {k: {d: _counter(c) for d, c in v.items()} for k, v in step_max.items()},
    }


# ── Section 5: next actions (BD9) ──────────────────────────────────────────────


def next_actions(rows: Sequence[dict], cap: int) -> dict:
    out: dict[str, Any] = {}
    acc = {k: Counter() for k in (NO_PROGRESS, PROGRESS, UNKNOWN)}
    labels = {k: Counter() for k in acc}
    firsts = {k: Counter() for k in acc}
    pairs_fl = {k: Counter() for k in acc}
    for occ in _steps(rows).values():
        m = _step_own(occ)
        prog = progress_of(_length(m), cap)
        c = acc[prog]
        c["steps"] += 1
        f = _first(m)
        firsts[prog][set_key(f)] += 1
        na = m.get("next_action") or {}
        label = na.get("label")
        if label is None:
            c["not_asked"] += 1
            continue
        c["asked"] += 1
        labels[prog][label] += 1
        c["reset"] += label == "RESET"
        c["optimal"] += bool(na.get("optimal"))
        pairs_fl[prog][f"{set_key(f)} -> {label}"] += 1
    for k in acc:
        out[k] = {"steps": acc[k]["steps"], "asked": acc[k]["asked"],
                  "not_asked": acc[k]["not_asked"], "next_is_reset": acc[k]["reset"],
                  "next_is_optimal": acc[k]["optimal"],
                  "next_labels": _counter(labels[k]),
                  "optimal_sets": _counter(firsts[k]),
                  "set_and_next": _counter(pairs_fl[k])}
    return out


# ── Section 9: level budget (BD13) ─────────────────────────────────────────────


def budget_ok(fact: dict, budget: int) -> bool:
    """BD13: the run spent exactly its level-1 budget (``budget + 1`` lines) and cleared no
    level, so ``budget - s`` actions are left after line s."""
    return fact["n_lines"] == budget + 1 and fact["max_levels_completed"] == 0


def budget_section(rows: Sequence[dict], cap: int, budget: int, facts: dict) -> dict:
    """Section 9 (BD13). ``facts``: guid -> ``reset_lines`` of each step run's recording."""
    runs = _runs_of(rows)
    items = []
    by_prog: Counter = Counter()
    flagged = sorted({guid for _, guid, _ in _steps(rows)
                      if not budget_ok(facts[guid], budget)})
    excluded = 0
    for (_, guid, s), occ in _steps(rows).items():
        m = _step_own(occ)
        length = _length(m)
        if length is None:
            continue
        if guid in flagged:
            excluded += 1
            continue
        left = budget - s
        if left < length:
            prog = progress_of(length, cap)
            by_prog[prog] += 1
            items.append({"guid": guid, "config": runs[guid], "s": s, "left": left,
                          "length": length, "progress": prog,
                          "disjoint_some": any(r["relation"] == DISJOINT for r, _ in occ)})
    return {"budget": budget, "steps": len(items),
            "by_progress": {k: by_prog[k] for k in (NO_PROGRESS, PROGRESS)},
            "per_run": _counter(Counter(_short(i["guid"]) for i in items)),
            "disjoint_some": sum(i["disjoint_some"] for i in items),
            "runs_not_spending_exactly_the_budget": [
                {"guid": g, "lines": facts[g]["n_lines"],
                 "max_levels_completed": facts[g]["max_levels_completed"]} for g in flagged],
            "steps_excluded": excluded,
            "items": items}


# ── Replayed states (BD6) ──────────────────────────────────────────────────────


def history_proof(layout: solver.Layout, game: Any) -> str | None:
    """BD12: the category of a history-proof no-progress state, or None."""
    if game._score >= 1 or not (layout.strong and game._current_level_index == 0):
        return None
    if solver.kind_of(game) == solver.DEAD:
        return HP_GAME_OVER
    c = game.vgwycxsxjz
    player = c.dzxunlkwxt
    pos = (player.x, player.y)
    if pos in layout.goal_side or pos in layout.door_cells or len(layout.button_cells) != 1:
        return None
    if c.rloltuowth or c.rlazdofsxb != 0:
        return None
    if any(e is not player for e in c.hamayflsib[0].vbqvjbxkfm):
        return None
    if solver._cells_of(layout, c.areahjypvy)[-1] != pos:
        return None
    to_button = layout.dist_button.get(pos, solver.INF)
    return HP_FAR if to_button + 1 + layout.ds >= 1 + layout.h0 else None


def k12_numbers(layout: solver.Layout) -> dict:
    """BD12's numbers, from the layout (never typed in)."""
    return {"h0": layout.h0, "ds": layout.ds, "db_start": layout.db,
            "bound_cap": 1 + layout.h0, "db_threshold": layout.h0 - layout.ds,
            "layout_strong": layout.strong}


_DIFF_SKIP = frozenset({"_clean_levels", "_action", "_action_count", "_full_reset",
                        "ucorwtereb", "_levels"})
_ATOMS = (bool, int, float, str, type(None), Enum, np.generic)


def field_diff(game_a: Any, game_b: Any, skip_log: bool = True) -> list[str]:
    """BD7: the attribute paths where two games differ, S3's left-out fields skipped."""
    out: set[str] = set()
    seen: set[tuple[int, int]] = set()
    timers = (id(game_a.twyixucrqi), id(game_b.twyixucrqi))
    timer_ids = set(timers)

    def sprite_keys(xs: Sequence[Any]) -> list[tuple] | None:
        try:            # the timer bar's x is S3's, left out (as in the walk)
            return [(x._name, None if id(x) in timer_ids else x._x, x._y, x._layer)
                    for x in xs]
        except AttributeError:
            return None

    def drawing_order(a: Sequence[Any], b: Sequence[Any], path: str) -> bool:
        """A ``_sprites`` list with the same unique keys in another order: one item, and the
        sprites compared by key."""
        ka, kb = sprite_keys(a), sprite_keys(b)
        if (ka is None or kb is None or ka == kb or len(set(ka)) != len(ka)
                or len(set(kb)) != len(kb) or set(ka) != set(kb)):
            return False
        out.add(f"{path} {DRAWING_ORDER}")
        at = {k: i for i, k in enumerate(kb)}
        for x, k in zip(a, ka, strict=True):
            walk(x, b[at[k]], path + "[]")
        return True

    def walk(a: Any, b: Any, path: str) -> None:
        if isinstance(a, _ATOMS) or isinstance(b, _ATOMS):
            if type(a) is not type(b) or a != b:
                out.add(path)
            return
        if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
            if not (isinstance(a, np.ndarray) and isinstance(b, np.ndarray)
                    and a.shape == b.shape and np.array_equal(a, b)):
                out.add(path)
            return
        if (id(a), id(b)) in seen:
            return
        seen.add((id(a), id(b)))
        if type(a) is not type(b):
            out.add(path)
            return
        if isinstance(a, (list, tuple, dict, set, frozenset)):
            if len(a) != len(b):
                out.add(path)                        # not walked, not even its prefix
            elif isinstance(a, (list, tuple)):
                if path.rsplit(".", 1)[-1] == "_sprites" and drawing_order(a, b, path):
                    return
                for x, y in zip(a, b, strict=True):
                    walk(x, y, path + "[]")
            elif isinstance(a, dict):
                for (ka, va), (kb, vb) in zip(a.items(), b.items(), strict=True):
                    walk(ka, kb, path + "{}")
                    walk(va, vb, path + "{}")
            return                                   # a set: its size only
        da, db = getattr(a, "__dict__", None), getattr(b, "__dict__", None)
        if da is None or db is None:
            raise TypeError(f"field_diff: no rule for {type(a).__qualname__} at "
                            f"{path or 'the game'}")
        if set(da) != set(db):
            out.add(path)
            return
        for k in sorted(da):
            if a is game_a and k in _DIFF_SKIP:
                continue
            if (id(a), id(b)) == timers and k == "_x":
                continue
            if skip_log and k == "areahjypvy" and path == "vgwycxsxjz":
                continue
            walk(da[k], db[k], f"{path}.{k}" if path else k)

    walk(game_a, game_b, "")
    walk(game_a._levels[game_a._current_level_index],
         game_b._levels[game_b._current_level_index], "level")
    return sorted(out)


def features(game: Any, layout: solver.Layout) -> dict:
    """BD6: what the sections read from one replayed state."""
    c = game.vgwycxsxjz
    p = c.dzxunlkwxt
    pos = (int(p.x), int(p.y))
    return {
        "level": int(game._current_level_index), "score": int(game._score),
        "state": game._state.name, "counter": int(game.ucorwtereb),
        "timer_residual": int(solver.timer_residual(game)),
        "bar_x": int(game.twyixucrqi.x),
        "log": len(c.areahjypvy), "ghosts": len(c.rloltuowth), "slots": int(c.rlazdofsxb),
        "pos": list(pos), "db": layout.dist_button.get(pos),
        "bound": int(solver.bound_value(layout, game)),
        "history_proof": history_proof(layout, game),
        "fingerprint": solver.fingerprint(game),
    }


def needed_moments(rows: Sequence[dict]) -> dict[str, set[int]]:
    out: dict[str, set[int]] = {}
    for r in _verified(rows):
        for m in r["moments"]:
            out.setdefault(m["guid"], set()).add(m["s"])
    return out


def reset_lines(lines: Sequence[dict]) -> dict:
    """BD10's inputs from one recording: its RESET lines, GAME_OVER lines and size."""
    resets = []
    for i in range(1, len(lines)):
        if io.label(lines[i]) != "RESET":
            continue
        resets.append({"line": i, "metadata": io.metadata(lines[i]) is not None,
                       "previous_state": lines[i - 1]["data"].get("state")})
    return {"n_lines": len(lines), "resets": resets,
            "game_over_lines": sum(1 for ln in lines if ln["data"].get("state") == "GAME_OVER"),
            "max_levels_completed": max(int(ln["data"].get("levels_completed") or 0)
                                        for ln in lines),
            "labels": [io.label(ln) for ln in lines]}


def reset_class(has_metadata: bool, previous_state: str | None) -> str:
    """BD10."""
    after_go = previous_state == "GAME_OVER"
    if not has_metadata and after_go:
        return HARNESS
    if has_metadata and not after_go:
        return MODEL
    return UNCLEAR


def replay_moments(needed: dict[str, set[int]], runs_for_lines: set[str],
                   log=print) -> tuple[dict, dict, list]:
    """BD6: one D6-checked replay per recording; game copies at the needed moments, and BD10's
    recording facts for ``runs_for_lines``. Returns (games, recording facts, mismatches)."""
    games: dict[tuple[str, int], Any] = {}
    facts: dict[str, dict] = {}
    mismatches: list[dict] = []
    for guid in sorted(needed):
        ss = needed[guid]
        lines = io.load_lines(G50T, guid)
        io._load_lines_cached.cache_clear()
        if guid in runs_for_lines:
            facts[guid] = reset_lines(lines)
        if io.label(lines[0]) != "RESET":
            raise ValueError(f"{guid}: line 0 is not the opening RESET")
        env = replay.make_env(G50T)
        t0 = time.perf_counter()
        for i in range(max(ss) + 1):
            try:
                frame = env.reset() if i == 0 else env.step(*replay.line_action(lines[i]))
            except replay.EngineError as exc:
                mismatches.append({"guid": guid, "line": i, "kind": f"engine error: {exc}"})
                break
            if not replay.frames_equal(frame, lines[i]):
                mismatches.append({"guid": guid, "line": i, "kind": "frames"})
                break
            if i in ss:
                games[(guid, i)] = solver.copy_game(env.wrapper._game)
        log(f"  replayed {_short(guid)} to line {max(ss)} "
            f"({len(ss)} moments, {time.perf_counter() - t0:.1f} s)")
        del lines, env
    return games, facts, mismatches


# ── Section 3: hidden difference at disjoint pairs (BD7) ───────────────────────


def progress_sides(r: dict, cap: int) -> tuple[dict, dict] | None:
    """A disjoint pair's (progress, no-progress) moments, or None for another pattern."""
    sides = sorted(r["moments"], key=lambda m: (_length(m) is None, _length(m) or 0))
    if [progress_of(_length(m), cap) for m in sides] != [PROGRESS, NO_PROGRESS]:
        return None
    return sides[0], sides[1]


def with_log(game: Any, donor: Any) -> Any:
    """BD7's log swap: a copy of ``game`` whose move log is ``donor``'s; nothing else changes."""
    g = solver.copy_game(game)
    g.vgwycxsxjz.areahjypvy = copy.deepcopy(donor.vgwycxsxjz.areahjypvy)
    return g


def log_swap(rows: Sequence[dict], games: dict, cap: int, budget: dict,
             log=print) -> dict[int, dict]:
    """BD7's behaviour test: pair -> the solves of both states with the other side's log."""
    out: dict[int, dict] = {}
    for r in _verified(rows):
        sides = progress_sides(r, cap) if r["relation"] == DISJOINT else None
        if sides is None:
            continue
        gp, gn = (games[_key(m)] for m in sides)
        out[r["pair"]] = {NO_PROGRESS: _solve_brief(with_log(gn, gp), budget),
                          PROGRESS: _solve_brief(with_log(gp, gn), budget)}
    log(f"  log swap: {2 * len(out)} solves over {len(out)} disjoint pairs")
    return out


def _reproduces(res: dict, m: dict) -> bool:
    """A solve gives the row's L and F (as sets) of moment ``m``."""
    return (res["status"] == solver.SOLVED and res["length"] == _length(m)
            and sorted(res["first_actions"] or []) == sorted(_first(m) or []))


def hidden_difference(rows: Sequence[dict], states: dict, cap: int,
                      other_fields: dict[int, list[str]], swaps: dict[int, dict]) -> dict:
    """Section 3 (BD7). ``other_fields``: pair -> ``field_diff`` of its two states;
    ``swaps``: pair -> ``log_swap``'s two solves (keyed by the side that was solved)."""
    items = []
    fields: Counter = Counter()
    logs = {PROGRESS: Counter(), NO_PROGRESS: Counter()}
    ghosts = {PROGRESS: Counter(), NO_PROGRESS: Counter()}
    distinct: dict[str, set] = {PROGRESS: set(), NO_PROGRESS: set()}
    tally: Counter = Counter()
    counter_diff: Counter = Counter()
    max_counter_plus_length = None
    for r in _verified(rows):
        if r["relation"] != DISJOINT:
            continue
        sides = progress_sides(r, cap)
        if sides is None:
            tally["not_progress_vs_no_progress"] += 1
            continue
        mp, mn = sides
        fp, fn = states[_key(mp)], states[_key(mn)]
        item = {"pair": r["pair"]}
        for name, m, f in ((PROGRESS, mp, fp), (NO_PROGRESS, mn, fn)):
            item[name] = {"guid": m["guid"], "s": m["s"], "length": _length(m),
                          "log": f["log"], "ghosts": f["ghosts"], "slots": f["slots"],
                          "counter": f["counter"], "matched": m.get("matched_moment"),
                          "harness": m["harness"]}
            logs[name][f["log"]] += 1
            ghosts[name][f["ghosts"]] += 1
            distinct[name].add(_key(m))
        item["pos_equal"] = fp["pos"] == fn["pos"]
        item["slots_equal"] = fp["slots"] == fn["slots"]
        item["ghosts_equal"] = fp["ghosts"] == fn["ghosts"]
        item["counter_diff"] = fn["counter"] - fp["counter"]
        item["bar_equal"] = fp["bar_x"] == fn["bar_x"]
        counter_diff[item["counter_diff"]] += 1
        for m, f in ((mp, fp), (mn, fn)):
            if _length(m) is not None:
                v = f["counter"] + _length(m)
                max_counter_plus_length = v if max_counter_plus_length is None else max(
                    max_counter_plus_length, v)
        item["other_fields"] = other_fields[r["pair"]]
        item["no_progress_log_longer"] = fn["log"] > fp["log"]
        sw = swaps[r["pair"]]
        item["log_swap"] = {
            "no_progress_with_progress_log": {**sw[NO_PROGRESS],
                                              "as_other_side": _reproduces(sw[NO_PROGRESS], mp)},
            "progress_with_no_progress_log": {**sw[PROGRESS],
                                              "as_other_side": _reproduces(sw[PROGRESS], mn)}}
        ok_n = item["log_swap"]["no_progress_with_progress_log"]["as_other_side"]
        ok_p = item["log_swap"]["progress_with_no_progress_log"]["as_other_side"]
        tally["swap_no_progress_reproduces"] += ok_n
        tally["swap_progress_reproduces"] += ok_p
        tally["swap_both_reproduce"] += ok_n and ok_p
        fields.update(item["other_fields"])
        for k in ("pos_equal", "slots_equal", "ghosts_equal", "no_progress_log_longer",
                  "bar_equal"):
            tally[k] += item[k]
        tally["pairs"] += 1
        tally["progress_side_other_harness"] += mp["harness"] != STANDARD
        items.append(item)
    return {
        "pairs": tally["pairs"],
        "not_progress_vs_no_progress": tally["not_progress_vs_no_progress"],
        "distinct_states": {k: len(v) for k, v in distinct.items()},
        "progress_side_other_harness": tally["progress_side_other_harness"],
        "pos_equal": tally["pos_equal"], "slots_equal": tally["slots_equal"],
        "ghosts_equal": tally["ghosts_equal"],
        "counter_diff": _counter(counter_diff),
        "counter_equal": counter_diff[0],
        "bar_equal": tally["bar_equal"],
        "max_counter_plus_length": max_counter_plus_length,
        "log_swap": {"no_progress_with_progress_log": tally["swap_no_progress_reproduces"],
                     "progress_with_no_progress_log": tally["swap_progress_reproduces"],
                     "both": tally["swap_both_reproduce"]},
        "other_fields": dict(sorted(fields.items())),
        "no_progress_log_longer": tally["no_progress_log_longer"],
        "log_lengths": {k: _counter(v) for k, v in logs.items()},
        "ghosts": {k: _counter(v) for k, v in ghosts.items()},
        "items": items,
    }


# ── Section 7: timer (BD11) ────────────────────────────────────────────────────


def timer_moments(rows: Sequence[dict], states: dict, lose: int) -> list[tuple[str, int]]:
    """BD11 (b): moments where the timer can bind, plus both moments of their pairs."""
    bind = {_key(m) for r in _verified(rows) for m in r["moments"]
            if _length(m) is not None and states[_key(m)]["counter"] + _length(m) >= lose}
    out = set(bind)
    for r in _verified(rows):
        keys = [_key(m) for m in r["moments"]]
        if any(k in bind for k in keys):
            out.update(keys)
    return sorted(out)


def zeroed_copy(game: Any, start: Any) -> Any:
    """BD11 (b): a copy with the counter and the bar as at the level-1 start."""
    g = solver.copy_game(game)
    g.ucorwtereb = start.ucorwtereb
    g.twyixucrqi.set_position(start.twyixucrqi.x, g.twyixucrqi.y)
    if solver.timer_residual(g) != 0:
        raise ValueError("the zeroed timer bar is not where the counter puts it")
    return g


def _solve_brief(game: Any, budget: dict) -> dict:
    res = solver.solve(game, max_seconds=None, max_nodes=budget["max_nodes"],
                       max_layer=budget["max_layer"])
    return {"status": res.status, "length": res.length,
            "first_actions": list(res.first_actions) if res.status == solver.SOLVED else None,
            "reason": res.reason}


def resolve_zeroed(keys: Sequence[tuple[str, int]], games: dict, budget: dict,
                   log=print) -> dict:
    """BD11 (b): control and zeroed-timer solves of ``keys``."""
    start = solver.start_state()
    out = {}
    for k in keys:
        out[k] = {"control": _solve_brief(games[k], budget),
                  "zeroed": _solve_brief(zeroed_copy(games[k], start), budget)}
    log(f"  re-solved {len(keys)} moments (control and zeroed timer)")
    return out


def timer_section(rows: Sequence[dict], states: dict, solved: dict, lose: int,
                  cap: int) -> dict:
    ver = _verified(rows)
    runs = _runs_of(rows)
    # (a)
    bind_steps = []
    for (_, guid, s), occ in _steps(rows).items():
        m = _step_own(occ)
        length = _length(m)
        ctr = states[(guid, s)]["counter"]
        if length is not None and ctr + length >= lose:
            bind_steps.append({"guid": guid, "config": runs[guid], "s": s, "counter": ctr,
                               "length": length, "first_actions": _first(m),
                               "progress": progress_of(length, cap)})
    # (b)
    moments = []
    control_ok = 0
    matched = {(guid, s) for _, guid, s in _steps(rows)}
    row_of = {_key(m): m for r in ver for m in r["moments"]}
    for k in sorted(solved):
        v = solved[k]
        row_m = row_of[k]
        same_control = (v["control"]["status"] == solver.SOLVED
                        and v["control"]["length"] == _length(row_m)
                        and v["control"]["first_actions"] == _first(row_m))
        control_ok += same_control
        z = v["zeroed"]
        changed = (z["status"] != solver.SOLVED or z["length"] != _length(row_m)
                   or z["first_actions"] != _first(row_m))
        moments.append({"guid": k[0], "s": k[1], "counter": states[k]["counter"],
                        "matched": k in matched,
                        "length": _length(row_m), "first_actions": _first(row_m),
                        "control_reproduces_row": same_control,
                        "zeroed_status": z["status"], "zeroed_length": z["length"],
                        "zeroed_first_actions": z["first_actions"], "changed": changed})
    zf = {k: v["zeroed"]["first_actions"] for k, v in solved.items()}
    changed_pairs = []
    touched = 0
    for r in ver:
        keys = [_key(m) for m in r["moments"]]
        if not any(k in solved for k in keys):
            continue
        touched += 1
        f0 = [zf[k] if k in solved else _first(m) for k, m in zip(keys, r["moments"],
                                                                  strict=True)]
        rel0 = decisions.relation(*f0)
        if rel0 != r["relation"]:
            changed_pairs.append({"pair": r["pair"], "relation": r["relation"],
                                  "zeroed_relation": rel0,
                                  "moments": [[_short(k[0]), k[1]] for k in keys]})
    forced = [mm for mm in moments if mm["matched"] and mm["changed"]]
    # (c)
    timer_only = []
    same_state = []
    for r in ver:
        a, b = (states[_key(m)] for m in r["moments"])
        if a["fingerprint"] == b["fingerprint"]:
            entry = {"pair": r["pair"], "relation": r["relation"],
                     "counters": [a["counter"], b["counter"]]}
            (timer_only if a["counter"] != b["counter"] else same_state).append(entry)
    return {
        "lose_count": lose,
        "a_steps": len(bind_steps),
        "a_by_progress": _counter(Counter(x["progress"] for x in bind_steps)),
        "a_per_run": _counter(Counter(_short(x["guid"]) for x in bind_steps)),
        "a_items": bind_steps,
        "b_moments_resolved": len(moments),
        "b_control_reproduces_row": control_ok,
        "b_moments_changed": sum(m["changed"] for m in moments),
        "b_matched_steps_changed": [{"guid": m["guid"], "s": m["s"], "counter": m["counter"],
                                     "first_actions": m["first_actions"],
                                     "zeroed_length": m["zeroed_length"],
                                     "zeroed_first_actions": m["zeroed_first_actions"]}
                                    for m in forced],
        "b_pairs_touched": touched,
        "b_pairs_changed": changed_pairs,
        "b_changed_to": _counter(Counter(p["zeroed_relation"] for p in changed_pairs)),
        "b_moments": moments,
        "c_timer_only_pairs": timer_only,
        "c_timer_only_by_relation": {k: sum(p["relation"] == k for p in timer_only)
                                     for k in RELATION_ORDER},
        "c_same_fingerprint_same_counter": same_state,
    }


# ── Section 8: history-proof no progress (BD12) ────────────────────────────────


def history_section(rows: Sequence[dict], states: dict, cap: int) -> dict:
    tally: Counter = Counter()
    np_rest_h: Counter = Counter()
    np_rest_ghosts: Counter = Counter()
    violations = []
    for (_, guid, s), occ in _steps(rows).items():
        m = _step_own(occ)
        st = states[(guid, s)]
        length = _length(m)
        prog = progress_of(length, cap)
        hp = st["history_proof"]
        h_root = (m.get("solve") or {}).get("h_root")
        rels = [r["relation"] for r, _ in occ]
        non_disjoint = DISJOINT not in rels
        if hp is not None and (h_root != cap or length != cap):
            violations.append({"guid": guid, "s": s, "h_root": h_root, "length": length})
        tally["steps"] += 1
        tally["h_root_cap"] += h_root == cap
        if non_disjoint:
            tally["non_disjoint"] += 1
            tally["non_disjoint_history_proof"] += hp is not None
            tally["non_disjoint_h_root_cap"] += h_root == cap
        else:
            tally["disjoint_some_history_proof"] += hp is not None
        if prog == NO_PROGRESS:
            tally["no_progress"] += 1
            tally[f"np_{hp}"] += 1
            if hp is None:
                np_rest_h[h_root] += 1
                np_rest_ghosts[st["ghosts"]] += 1
    return {
        "steps": tally["steps"],
        "no_progress_steps": tally["no_progress"],
        "no_progress_history_proof": {HP_GAME_OVER: tally[f"np_{HP_GAME_OVER}"],
                                      HP_FAR: tally[f"np_{HP_FAR}"],
                                      "rest": tally["np_None"]},
        "no_progress_rest_h_root": _counter(np_rest_h),
        "no_progress_rest_ghosts": _counter(np_rest_ghosts),
        "non_disjoint_steps": tally["non_disjoint"],
        "non_disjoint_history_proof": tally["non_disjoint_history_proof"],
        "non_disjoint_h_root_cap": tally["non_disjoint_h_root_cap"],
        "disjoint_some_history_proof": tally["disjoint_some_history_proof"],
        "all_steps_h_root_cap": tally["h_root_cap"],
        "violations": violations,
    }


# ── Section 6: RESET lines (BD10) ──────────────────────────────────────────────


def reset_section(rows: Sequence[dict], facts: dict, budget: int) -> dict:
    steps = _steps(rows)
    runs = _runs_of(rows)
    std = sorted({guid for _, guid, _ in steps})
    per_run = []
    unclear = []
    for guid in std:
        f = facts[guid]
        c: Counter = Counter()
        lines_by = {MODEL: [], HARNESS: [], UNCLEAR: []}
        for x in f["resets"]:
            k = reset_class(x["metadata"], x["previous_state"])
            c[k] += 1
            lines_by[k].append(x["line"])
            if k == UNCLEAR:
                unclear.append({"guid": guid, **x})
        per_run.append({"guid": guid, "config": runs[guid], "lines": f["n_lines"],
                        "spent_budget": f["n_lines"] == budget + 1,
                        "max_levels_completed": f["max_levels_completed"],
                        "game_over_lines": f["game_over_lines"],
                        "resets": len(f["resets"]), MODEL: c[MODEL], HARNESS: c[HARNESS],
                        UNCLEAR: c[UNCLEAR], "lines_by_class": lines_by})
    nxt: Counter = Counter()
    for _, guid, s in steps:
        labels = facts[guid]["labels"]
        if s + 1 < len(labels) and labels[s + 1] == "RESET":
            x = next(r for r in facts[guid]["resets"] if r["line"] == s + 1)
            nxt[reset_class(x["metadata"], x["previous_state"])] += 1
    harness_of = {m["guid"]: m["harness"] for r in rows for m in r["moments"]}
    return {
        "runs": len(std),
        "all_standard": all(harness_of[g] == "standard" for g in std),
        "per_run": per_run,
        "totals": {k: sum(p[k] for p in per_run) for k in ("resets", MODEL, HARNESS,
                                                            UNCLEAR, "game_over_lines")},
        "matched_steps_next_reset": {k: nxt[k] for k in (MODEL, HARNESS, UNCLEAR)},
        "unclear": unclear,
    }


# ── Inputs (BD0) ───────────────────────────────────────────────────────────────


def latest_run_id(root: Path = decisions.OUT_ROOT) -> str:
    ids = sorted(p.name for p in root.iterdir() if p.is_dir()
                 and decisions._RUN_ID.match(p.name) and (p / "summary.json").exists()
                 and (p / "meta.json").exists()) if root.is_dir() else []
    if not ids:
        raise Refused(f"no finished decisions run under {root}")
    return ids[-1]


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip()]


def _repo_rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(io.REPO.resolve()).as_posix()
    except ValueError:
        return path.name


def rows_against_pairs(rows: Sequence[dict], pairs: Sequence[dict]) -> list[dict]:
    """BD0: rows whose game, episode or moments (guid, s, config, harness) differ from the
    pair list's entry."""
    bad = []
    for r in rows:
        i = r["pair"]
        p = pairs[i] if isinstance(i, int) and 0 <= i < len(pairs) else None
        if p is None or p.get("pair", i) != i:
            bad.append({"pair": i, "what": "not in the pair list"})
            continue
        if p["game_id"] != r["game_id"]:
            bad.append({"pair": i, "what": "game_id"})
        if list(p["episode"]) != list(r["episode"]):
            bad.append({"pair": i, "what": "episode"})
        if len(p["moments"]) != len(r["moments"]):
            bad.append({"pair": i, "what": "moments"})
            continue
        for j, (pm, rm) in enumerate(zip(p["moments"], r["moments"], strict=True)):
            for k in ("guid", "s", "config", "harness"):
                if pm.get(k) != rm.get(k):
                    bad.append({"pair": i, "what": f"moment {j} {k}"})
    return bad


def code_against_run(run_code: dict | None, now: dict | None = None) -> list[str]:
    """BD0: the files of the run's ``code_sha256`` (but ``CODE_NOT_COMPARED``) that differ
    now; refuses when one of them is in ``CODE_MUST_MATCH``."""
    if not run_code:
        raise Refused("the decisions run's meta.json records no code_sha256")
    now = decisions.code_sha256() if now is None else now
    differ = sorted(f for f, sha in run_code.items()
                    if f not in CODE_NOT_COMPARED and now.get(f) != sha)
    must = [f for f in differ if f in CODE_MUST_MATCH]
    if must:
        raise Refused(f"code changed since the decisions run: {', '.join(must)}")
    return differ


def load_inputs(run_id: str, *, decisions_root: Path, rows_root: Path, second: Path,
                pairs_path: Path, allow_dirty: bool = False) -> dict:
    """BD0: the decisions run, its rows and the second implementation's rows, checked."""
    run_dir = decisions_root / run_id
    rows_path = rows_root / run_id / "per_pair.jsonl"
    second_meta_path = second.parent / "meta.json"
    for p in (run_dir / "meta.json", run_dir / "summary.json", rows_path, second,
              second_meta_path):
        if not p.exists():
            raise Refused(f"missing input: {p}")
    meta = _read_json(run_dir / "meta.json")
    summary = _read_json(run_dir / "summary.json")
    rows = _read_jsonl(rows_path)
    if meta.get("exit_reason") != "completed":
        raise Refused(f"decisions run {run_id} did not complete: {meta.get('exit_reason')!r}")
    pairs_sha = io.sha256_file(pairs_path)
    if meta["pairs_sha256"] != pairs_sha:
        raise Refused("the pair list changed since the decisions run")
    pairs = io.load_pairs(pairs_path)["pairs"]
    try:
        selection = decisions.parse_pairs(meta["pairs_selected"], pairs)
    except ValueError as exc:
        raise Refused(f"the run's selection: {exc}") from exc
    bad = rows_against_pairs(rows, pairs)
    if bad:
        raise Refused(f"rows that do not match the pair list: {bad[:5]}"
                      + (f" and {len(bad) - 5} more" if len(bad) > 5 else ""))
    code_differs = code_against_run(meta.get("code_sha256"))
    redo = json.loads(decisions._json(decisions.summarize(rows, selection, summary["start"],
                                                          meta["budget"])))
    if redo != summary:
        diff = sorted(k for k in set(redo) | set(summary) if redo.get(k) != summary.get(k))
        raise Refused(f"the raw rows do not reproduce summary.json ({', '.join(diff)})")
    changed = []
    for rel, sha in sorted(meta["inputs_sha256"].items()):
        path = io.raw_dir() / rel
        if not path.exists() or io.sha256_file(path) != sha:
            changed.append(rel)
    if changed:
        raise Refused(f"cached inputs differ from the decisions run: {', '.join(changed)}")
    second_meta = _read_json(second_meta_path)
    if not second_meta.get("cross") or second_meta.get("exit_reason") != "completed":
        raise Refused("the second implementation's run is not a completed --cross run")
    if second_meta.get("pairs_sha256") != pairs_sha:
        raise Refused("the second implementation used another pair list")
    if second_meta.get("git_dirty") and not allow_dirty:
        raise Refused("the second implementation ran on a dirty tree; pass --allow-dirty "
                      "(with --out-dir) to use it for a trial")
    rows_b: dict[int, dict] = {}
    for r in _read_jsonl(second):
        if "pair" in r:
            rows_b[r["pair"]] = r            # the last row per pair counts (search_b)
    start_b = (second_meta.get("level_start") or {}).get("length")
    if start_b is None:
        raise Refused("the second implementation's meta has no level-start length")
    files = {"decisions_meta": run_dir / "meta.json",
             "decisions_summary": run_dir / "summary.json",
             "decisions_rows": rows_path, "second_rows": second,
             "second_meta": second_meta_path, "pairs": pairs_path}
    checks = {"summary_reproduced": True, "pairs_sha256_as_in_run": True,
              "rows_match_pair_list": len(rows),
              "cached_inputs_as_in_run": len(meta["inputs_sha256"]),
              "code_must_match": list(CODE_MUST_MATCH),
              "code_not_compared": list(CODE_NOT_COMPARED),
              "code_differs_from_run": code_differs,
              "second_cross_completed": True}
    second_run = {k: second_meta.get(k) for k in ("git_commit", "git_dirty", "time_limit_s",
                                                  "pairs_written", "definitions")}
    return {"meta": meta, "summary": summary, "rows": rows, "pairs": pairs, "checks": checks,
            "selection": selection, "rows_b": rows_b, "second_meta": second_meta,
            "second_run": second_run, "start_b": start_b,
            "files_sha256": {k: {"path": _repo_rel(p), "sha256": io.sha256_file(p)}
                             for k, p in files.items()}}


def lose_count(game: Any) -> int:
    """BD11: the counter at which the level-1 timer runs out (S3)."""
    return 2 * (int(game.twyixucrqi.width) + 1)


def level1_budget() -> int:
    """BD13: ``sessions.level_budget(baseline_actions[0])`` from the cached game metadata."""
    name, _, version = G50T.partition("-")
    meta = _read_json(io.games_dir() / name / version / "metadata.json")
    return level_budget(meta["baseline_actions"][0])


# ── The breakdown ─────────────────────────────────────────────────────────────


def breakdown(inputs: dict, states: dict, solved: dict, facts: dict, mismatches: list,
              lose: int, budget: int, run_id: str, other_fields: dict, swaps: dict,
              bd12: dict) -> dict:
    rows = inputs["rows"]
    cap = inputs["summary"]["start"]["cap"]
    if bd12["bound_cap"] != cap:
        raise ValueError(f"1 + H0 = {bd12['bound_cap']} is not the cap {cap}: BD12 needs both")
    bound_mismatch = []
    for r in _verified(rows):
        for m in r["moments"]:
            h = (m.get("solve") or {}).get("h_root")
            if states[_key(m)]["bound"] != h:
                bound_mismatch.append({"pair": r["pair"], "guid": m["guid"], "s": m["s"]})
    second_counts: Counter = Counter()
    second_moments: dict[tuple, set] = {}
    for r in _verified(rows):
        rb = inputs["rows_b"].get(r["pair"]) or {}
        for mb in rb.get("moments", []):
            k = (mb.get("guid"), mb.get("s"))
            if k in states and "count" in mb:
                same = mb["count"] == states[k]["counter"]
                second_counts["agree" if same else "disagree"] += 1
                second_moments.setdefault(k, set()).add(same)
    s6 = reset_section(rows, facts, budget)
    return {
        "definitions_version": DEFINITIONS_VERSION,
        "decisions_run_id": run_id,
        "decisions_definitions_version": inputs["meta"]["definitions_version"],
        "solver_definitions_version": inputs["meta"]["solver_definitions_version"],
        "second_definitions": inputs["second_meta"].get("definitions"),
        "pairs_selected": inputs["meta"]["pairs_selected"],
        "cap": cap, "lose_count": lose, "level1_budget": budget,
        "budget_multiplier": BUDGET_MULTIPLIER, "bd12": bd12,
        "input_checks": inputs["checks"],
        "scope": scope(rows, s6),
        "replay": {"moments": len(states), "recordings": len({k[0] for k in states}),
                   "mismatches": mismatches, "bound_differs_from_h_root": bound_mismatch,
                   "counter_vs_second": {
                       "pair_moments": {k: second_counts[k] for k in ("agree", "disagree")},
                       "moments": {"agree": sum(v == {True} for v in second_moments.values()),
                                   "disagree": sum(False in v
                                                   for v in second_moments.values())}}},
        "s0_agreement": agreement(rows, inputs["rows_b"], 2 + inputs["start_b"]),
        "s1_relation_by_progress": relation_by_progress(rows, cap),
        "s2_episodes": episodes(rows),
        "s3_hidden_difference": hidden_difference(rows, states, cap, other_fields, swaps),
        "s4_steps": step_breakdown(rows, cap),
        "s4b_regret_sizes": regret_sizes(rows, cap),
        "s5_next_action": next_actions(rows, cap),
        "s6_resets": s6,
        "s7_timer": timer_section(rows, states, solved, lose, cap),
        "s8_history_proof": history_section(rows, states, cap),
        "s9_budget": budget_section(rows, cap, budget, facts),
    }


# ── Markdown ──────────────────────────────────────────────────────────────────


def _table(header: Sequence[str], rows: Iterable[Sequence[Any]]) -> list[str]:
    return decisions._table(header, rows)


def _items(d: dict) -> str:
    return ", ".join(f"{k}: {v}" for k, v in d.items()) if d else "none"


def _fmt_interval(x: Any) -> str:
    if isinstance(x, dict):
        return str(x["value"]) if x.get("exact") else f"[{x['lo']}, {x['hi']}]"
    return str(x)


def breakdown_markdown(b: dict) -> str:
    s0, s1, s2 = b["s0_agreement"], b["s1_relation_by_progress"], b["s2_episodes"]
    s3, s4, s5 = b["s3_hidden_difference"], b["s4_steps"], b["s5_next_action"]
    s4b = b["s4b_regret_sizes"]
    s6, s7, s8, s9 = b["s6_resets"], b["s7_timer"], b["s8_history_proof"], b["s9_budget"]
    sc, bd12, rp, cap = b["scope"], b["bd12"], b["replay"], b["cap"]
    chk = b["input_checks"]
    cv = rp["counter_vs_second"]
    c0 = s0["counts"]
    np5, p5 = s5[NO_PROGRESS], s5[PROGRESS]
    hp = s8["no_progress_history_proof"]
    sw = s3["log_swap"]
    budget = b["level1_budget"]
    lines = [
        "# Option C breakdown (G50T level 1)", "",
        (f"Decisions run `{b['decisions_run_id']}` (definitions "
         f"`{b['decisions_definitions_version']}`, solver `{b['solver_definitions_version']}`),"
         f" second implementation `{b['second_definitions']}`, breakdown "
         f"`{b['definitions_version']}`. Pairs {b['pairs_selected']}. Code files that differ "
         f"from the decisions run's (BD0; {', '.join(chk['code_not_compared'])} not compared): "
         f"{', '.join(chk['code_differs_from_run']) or 'none'}."), "",
        ("**Every count here is exploratory.** Step counts (sections 4, 5, 6, 7a, 8, 9 and "
         f"the last line of 4b) come from {runs_phrase(sc)}. Pair counts (sections 0-3, 4b, "
         f"7b and 7c) come from {pairs_phrase(sc)}. The game was chosen after the real-play "
         "counts were seen, and the pairs were found by a search for aliasing. Units: pairs "
         "(and episodes) for relations, D13 matched steps for the runs' decisions, never "
         "occurrences."), "",
        "## Definitions", "",
        (f"- **Progress** (BD2): a moment's shortest length L is below the cap {cap} "
         f"(RESET, then the start's {cap - 1} actions); **no progress**: L = {cap}."),
        ("- **Moment** (BD1): a distinct (run, s) state. **Pair-moment**: one of the two "
         "moments of a verified pair (2 per pair, so a moment in several pairs counts once "
         "per pair)."),
        ("- **Matched step** (C7, D13): a distinct (game, run, s) among the matched moments "
         "of verified pairs."),
        ("- **Episode** (BD5): the rows' `episode` field `[guid_a, guid_b, offset]`, a pair of "
         "runs at a fixed step offset."),
        ("- **Move log** (BD6): the successful moves since the last rewind or RESET, the "
         "script a rewind would give the next ghost (`areahjypvy`)."),
        ("- **Field walk** (BD7): lists, tuples and dicts of equal size are compared position "
         "by position; one of another size is one difference and is not walked (not even its "
         "common prefix); sets are compared by size only; a `_sprites` list holding the same "
         "sprites (by name, x, y and layer) in another order is one item, `(drawing order)`, "
         "and its sprites are then compared by key."),
        (f"- **Timer** (BD11): the level is lost when the counter reaches {b['lose_count']}; "
         f"it can bind only when counter + L >= {b['lose_count']}."),
        (f"- **History-proof no progress** (BD12): the solver's bound (S5 in `solver.py`) is 1 + H0 = {bd12['bound_cap']} "
         f"(H0 = db(start) + 1 + ds = {bd12['db_start']} + 1 + {bd12['ds']}) for every move log "
         "the player could carry at its cell: a GAME_OVER state, or the bound's no-ghost case "
         "(every layout check passes, level 1, the player neither on the goal side nor on a "
         "door cell, one button cell, no ghost, no slot used, nothing but the player in the "
         "button's entity set) with db(pos) + 1 + ds >= 1 + H0, i.e. the button at least "
         f"{bd12['db_threshold']} moves from the player's cell (db(pos): the player's "
         "distance to the button)."),
        ("- **RESET lines** (BD10): a RESET line after line 0 is *issued by the harness after "
         "GAME_OVER* when the previous line's state is GAME_OVER and the line carries no "
         "harness metadata (no model call); *chosen by the model* when it carries metadata "
         "and the previous state is not GAME_OVER; *unclear* otherwise."),
        (f"- **Level budget** (BD13): {budget} actions after the opening RESET "
         f"(`arc.public.sessions.level_budget`: ceil(baseline x {b['budget_multiplier']}); "
         "forced RESETs count, the opening RESET does not). A run *spent the budget* when it "
         f"has {budget + 1} lines (the opening RESET and {budget} actions); in such a run "
         f"that cleared no level, {budget} - s actions are left after line s."),
        ("- The full definitions BD0-BD14 are in the docstring of "
         "`arc/realplay/decisions_breakdown.py`."), "",
        (f"Replay (BD6): {rp['moments']} moments in {rp['recordings']} recordings "
         f"({sc['pair_moments']} pair-moments), {len(rp['mismatches'])} replay mismatches; "
         f"the solver's bound (S5) differs from the row's `h_root` at "
         f"{len(rp['bound_differs_from_h_root'])} moments; timer counters agree with "
         f"search_b's `count` at {cv['pair_moments']['agree']} pair-moments "
         f"({cv['moments']['agree']} moments) and differ at "
         f"{cv['pair_moments']['disagree']} ({cv['moments']['disagree']} moments)."), "",
        "## 0. Agreement with the second implementation", "",
        *_table(["value", "agree", "disagree", "not pinned", "not comparable"],
                [[k, v["agree"], v["disagree"], v.get("not_pinned", "-"),
                  v["not_comparable"]] for k, v in c0.items()]), "",
        (f"Rows: `moment_length`, `moment_set` and `moment_a` count pair-moments "
         f"({sc['pair_moments']}: 2 per verified pair), the `pair_*` rows pairs. "
         "`moment_length`/`moment_set`: L and F; `pair_relation` from search_b's two sets and "
         "`pair_relation_field` its own `sets` field; `moment_a` (a); `pair_b` (b) (BD3; "
         "search_b's action lengths, unsearched actions as intervals up to "
         f"{s0['top']} - L)."),
        (f"search_b statuses (pair-moments): {_items(s0['second_statuses'])}; its own checks: "
         f"{_items(s0['second_checks'])}."),
        (f"(a) not pinned by search_b: {len(s0['a_not_pinned'])} pair-moments; (b) not "
         f"pinned: {len(s0['b_not_pinned'])} pairs"
         + (f", decisions' value inside search_b's interval in "
            f"{sum(1 for x in s0['b_not_pinned'] if _inside(x))} of them"
            if s0["b_not_pinned"] else "") + "."),
        f"Disagreements: {len(s0['disagreements'])}.", "",
    ]
    if s0["disagreements"]:
        lines += [*_table(["pair", "moment", "what", "decisions", "search_b"],
                          [[d["pair"], d.get("moment", "-"), d["what"],
                            _fmt_interval(d["decisions"]), _fmt_interval(d["second"])]
                           for d in s0["disagreements"]]), ""]
    t1 = s1["table"]
    ld = s3["log_lengths"]
    lines += [
        "## 1. Relation by progress pattern (pairs)", "",
        *_table(["relation", *PATTERNS],
                [[k, *t1[k].values()] for k in (EQUAL, OVERLAP, DISJOINT, UNKNOWN,
                                                "non-disjoint")]), "",
        (f"Disjoint pairs that are not progress against no progress: "
         f"{len(s1['disjoint_counter_examples'])}"
         + (f" ({', '.join(str(x['pair']) for x in s1['disjoint_counter_examples'])})"
            if s1["disjoint_counter_examples"] else "") + "."),
        (f"Non-disjoint pairs where a second move ties RESET at some moment: "
         f"{s1['second_move_ties_reset']['pairs']} of {s1['non_disjoint_pairs']} (at both "
         f"moments: {s1['second_move_ties_reset']['both_moments']}; tying sets: "
         f"{_items(s1['second_move_ties_reset']['by_set'])})."), "",
        "## 2. Episodes", "",
        (f"{s2['episodes']} episodes (over {s2['run_pairs']} run pairs) hold a verified "
         f"pair; {s2['with_disjoint_pair']} hold a disjoint pair and "
         f"{s2['with_differing_sets']} a pair whose sets differ. Disjoint pairs per such "
         f"episode: {_items(s2['disjoint_pairs_per_such_episode'])}. Pairs per episode: "
         f"{_items(s2['pairs_per_episode'])}."), "",
        "## 3. The hidden difference at disjoint pairs (replayed states; pairs)", "",
        (f"{s3['pairs']} disjoint pairs, each progress against no progress "
         f"({s3['not_progress_vs_no_progress']} are not), with "
         f"{s3['distinct_states'][PROGRESS]} distinct progress-side and "
         f"{s3['distinct_states'][NO_PROGRESS]} distinct no-progress-side states; "
         f"{s3['progress_side_other_harness']} progress sides come from another harness. "
         f"The player cell is equal in {s3['pos_equal']} pairs, the slots used in "
         f"{s3['slots_equal']}, the number of ghosts in {s3['ghosts_equal']}. The "
         f"no-progress side's move log is the longer in {s3['no_progress_log_longer']}. "
         f"The timer counter is equal in {s3['counter_equal']} pairs. Its difference, "
         "no-progress side minus progress side, by pairs: "
         f"{_items(s3['counter_diff'])}. The timer bar stands in the same place in "
         f"{s3['bar_equal']} pairs. Over both sides, the counter plus L is at most "
         f"{s3['max_counter_plus_length']} (the level is lost at {b['lose_count']})."),
        (f"**Log swap** (BD7, a behaviour test): with the progress side's move log put into "
         f"the no-progress state, L and F become the progress side's in "
         f"{sw['no_progress_with_progress_log']} of {s3['pairs']} pairs; with the "
         f"no-progress side's log put into the progress state, they become the no-progress "
         f"side's in {sw['progress_with_no_progress_log']} of {s3['pairs']}; both in "
         f"{sw['both']}. The counter, the sprite list and every other field are left as they "
         "are."),
        ("- Other fields that differ (BD7; pairs per field, from a field walk that names "
         "fields and does not say whether one can change any future): "
         f"{_items(s3['other_fields'])}. A `{DRAWING_ORDER}` item is the same sprites in "
         "another order (a field in which matched sprites differ would be listed as "
         "`..._sprites[].<field>`). `uocsatwnyt` (the copy of the log a rewind takes when it "
         "starts, `g50t.py` L2721, read only when that rewind makes a ghost, L2771) and a "
         "button connector's `flzkzvlsvl` (set at L2160, just before its only read there) "
         "are written before they are read."),
        (f"- Move-log length (pairs), progress side: {_items(ld[PROGRESS])}."),
        (f"- Move-log length (pairs), no-progress side: {_items(ld[NO_PROGRESS])}."),
        (f"- Ghosts (pairs): progress side {_items(s3['ghosts'][PROGRESS])}; no-progress "
         f"side {_items(s3['ghosts'][NO_PROGRESS])}."), "",
        *_table(["pair", "progress side (run s: L, log, ghosts, slots, counter)",
                 "no-progress side", "cell equal", "log swap (no-progress, progress)",
                 "other fields"],
                [[x["pair"], _side(x[PROGRESS]), _side(x[NO_PROGRESS]), x["pos_equal"],
                  _swap_cell(x["log_swap"]), "; ".join(x["other_fields"]) or "none"]
                 for x in s3["items"]]), "",
        "## 4. Matched steps (D13)", "",
        (f"{s4['steps']} steps in {s4['runs']} runs: no progress "
         f"{s4['by_progress'][NO_PROGRESS]}, progress {s4['by_progress'][PROGRESS]}, unknown "
         f"{s4['by_progress'][UNKNOWN]}."),
        (f"Disjoint in some pair: {s4['disjoint_some_pair']} steps (no progress "
         f"{s4['disjoint_some_by_progress'][NO_PROGRESS]}, progress "
         f"{s4['disjoint_some_by_progress'][PROGRESS]}); disjoint in every pair: "
         f"{s4['disjoint_every_pair']}. (a) > 0 in some pair: {s4['a_positive_some_pair']}; "
         f"in every pair: {s4['a_positive_every_pair']} (their size: 4b). Steps in more than "
         f"one pair: {s4['steps_in_more_than_one_pair']}."), "",
        *_table(["run", "config", "steps", "no progress", "progress", "disjoint (some pair)",
                 "of which no progress", "of which progress", "disjoint (every pair)"],
                [[_short(x["guid"]), x["config"], x["steps"], x[NO_PROGRESS], x[PROGRESS],
                  x["disjoint_some"], x["disjoint_some_no_progress"],
                  x["disjoint_some_progress"], x["disjoint_every"]]
                 for x in s4["per_run"]]), "",
        "## 4b. Size of (a) and (b)", "",
        (f"At the {s4b['cap_pair_moments']} pair-moments with L = {cap} "
         f"({s4b['cap_moments']} distinct moments), the values of the non-optimal first moves "
         f"by (`how`, extra length), over pair-moments: "
         f"{_items(s4b['cap_non_optimal_by_how_extra']['pair_moments'])}; over distinct "
         f"moments: {_items(s4b['cap_non_optimal_by_how_extra']['moments'])}. "
         f"`solver.move_value` gives any non-optimal move at a state with L = {cap} the "
         f"remaining length {cap} with no search (`how` = cap), so its extra length is "
         f"exactly 1 + {cap} - {cap} = 1: a no-progress state's non-optimal moves are valued "
         "at exactly 1 by the cap."),
        (f"Disjoint pairs ({s4b['disjoint_pairs']}): F on the no-progress side: "
         f"{_items(s4b['disjoint_no_progress_first'])}; (a) on the no-progress side (value "
         f"and the `how` of the moves that attain it): "
         f"{_items(s4b['disjoint_no_progress_a'])}; on the progress side (a) = {cap} - L "
         f"(RESET, then the start's {cap - 1} actions) in "
         f"{s4b['disjoint_progress_a_is_cap_minus_length']} of {s4b['disjoint_pairs']}. The "
         f"moves that attain (b) include a move optimal in neither state in "
         f"{s4b['disjoint_b_has_move_optimal_in_neither']} of "
         f"{s4b['disjoint_b_moves_known']} disjoint pairs with those moves known."),
        ("(b) per pair, by relation: "
         + "; ".join(f"{k} {_items(v)}" for k, v in s4b["b_by_relation"].items()) + "."),
        ("Largest (a) per matched step: "
         + "; ".join(f"{k}, {d}: {_items(c)}" for k, v in s4b["step_max_a"].items()
                     for d, c in v.items() if c) + "."), "",
        "## 5. The runs' next action at matched steps", "",
        (f"- No-progress steps ({np5['steps']}; asked {np5['asked']}, not asked "
         f"{np5['not_asked']}): the next action is RESET at {np5['next_is_reset']} and "
         f"optimal at {np5['next_is_optimal']}. Next actions: {_items(np5['next_labels'])}. "
         f"Optimal sets: {_items(np5['optimal_sets'])}."),
        (f"- Progress steps ({p5['steps']}; asked {p5['asked']}, not asked "
         f"{p5['not_asked']}): the next action is optimal at {p5['next_is_optimal']}. "
         f"Optimal sets: {_items(p5['optimal_sets'])}. Set -> next action: "
         f"{_items(p5['set_and_next'])}."), "",
        "## 6. RESET in the Standard runs", "",
        (f"{s6['runs']} runs hold matched steps (all Standard: {s6['all_standard']}). RESET "
         f"lines after the opening one: {s6['totals']['resets']}; {MODEL}: "
         f"{s6['totals'][MODEL]}; {HARNESS}: {s6['totals'][HARNESS]}; unclear: "
         f"{s6['totals'][UNCLEAR]}. Matched steps whose next line is a RESET: "
         f"{_items(s6['matched_steps_next_reset'])}."), "",
        *_table(["run", "config", "lines", "spent the budget", "levels cleared",
                 "GAME_OVER lines", "RESETs", "by the model", "by the harness", "unclear"],
                [[_short(x["guid"]), x["config"], x["lines"], x["spent_budget"],
                  x["max_levels_completed"], x["game_over_lines"], x["resets"], x[MODEL],
                  x[HARNESS], x[UNCLEAR]] for x in s6["per_run"]]), "",
        "## 7. The level timer", "",
        (f"(a) Matched steps where the timer can bind (counter + L >= {s7['lose_count']}): "
         f"{s7['a_steps']} ({_items(s7['a_by_progress'])}; per run "
         f"{_items(s7['a_per_run'])})."), "",
        ("(b) **Sensitivity, not a reading.** With the counter and bar set as at the level-1 "
         f"start, {s7['b_moments_resolved']} moments re-solved (the control re-solve gives "
         f"the row's L and F at {s7['b_control_reproduces_row']}); {s7['b_moments_changed']} "
         f"change L or F, {len(s7['b_matched_steps_changed'])} of them matched steps "
         f"(the row's optimal set -> L and optimal set with the timer set back): "
         + (", ".join(f"{_short(x['guid'])} s={x['s']} (counter {x['counter']}: "
                      f"{set_key(x['first_actions'])} -> {x['zeroed_length']} "
                      f"{set_key(x['zeroed_first_actions'])})"
                      for x in s7["b_matched_steps_changed"]) or "none")
         + f". Of {s7['b_pairs_touched']} pairs touched, {len(s7['b_pairs_changed'])} would "
         f"change relation ({_items(s7['b_changed_to'])}): "
         + (", ".join(f"{p['pair']} ({p['relation']} -> {p['zeroed_relation']})"
                      for p in s7["b_pairs_changed"]) or "none") + "."), "",
        (f"(c) Pairs whose two states differ only in the timer counter: "
         f"{len(s7['c_timer_only_pairs'])} ({_items(s7['c_timer_only_by_relation'])}): "
         + (", ".join(f"{p['pair']} (counters {p['counters'][0]}, {p['counters'][1]})"
                      for p in s7["c_timer_only_pairs"]) or "none")
         + f". Pairs with equal fingerprints and equal counters: "
         f"{len(s7['c_same_fingerprint_same_counter'])}."), "",
        "## 8. History-proof no-progress steps", "",
        (f"Of {s8['no_progress_steps']} no-progress matched steps, {hp[HP_FAR]} are "
         f"history-proof with no ghost and the button at least {bd12['db_threshold']} moves "
         f"from the player's cell, {hp[HP_GAME_OVER]} at GAME_OVER, and {hp['rest']} are not "
         f"history-proof (their `h_root`: {_items(s8['no_progress_rest_h_root'])}; ghosts: "
         f"{_items(s8['no_progress_rest_ghosts'])})."),
        (f"Of the {s8['non_disjoint_steps']} steps disjoint in no pair, "
         f"{s8['non_disjoint_history_proof']} are history-proof; "
         f"{s8['non_disjoint_h_root_cap']} have `h_root` = {cap}. History-proof steps "
         f"among those disjoint in some pair: {s8['disjoint_some_history_proof']}. "
         f"Steps with `h_root` = {cap} overall: {s8['all_steps_h_root_cap']}. "
         f"History-proof steps whose `h_root` or L is not {cap}: "
         f"{len(s8['violations'])}."), "",
        "## 9. Steps that cannot clear level 1 within the run's budget", "",
        (f"Matched steps with fewer than L actions left of the {s9['budget']}: {s9['steps']} "
         f"({_items(s9['by_progress'])}; per run {_items(s9['per_run'])}; disjoint in some "
         f"pair: {s9['disjoint_some']}). Runs not counted because they do not have exactly "
         f"{s9['budget'] + 1} lines or cleared a level: "
         + (", ".join(f"{_short(x['guid'])} ({x['lines']} lines, "
                      f"{x['max_levels_completed']} levels)"
                      for x in s9["runs_not_spending_exactly_the_budget"]) or "none")
         + f" ({s9['steps_excluded']} steps)."), "",
        "## What this does not show", "",
        (f"Everything above is exploratory and descriptive. The step counts come from "
         f"{runs_phrase(sc)}; the pair counts come from {_plural(sc['pairs'], 'verified pair')}"
         f" in {_plural(sc['recordings'], 'recording')}, "
         f"{sc['pairs_with_other_harness']} of them ({sc['pairs_with_other_harness_disjoint']} "
         f"disjoint) with a moment from a {_harness_names(sc)} run. The "
         "game was chosen after the real-play counts, and the pairs were found by a search "
         "for aliasing. It does not show what the models would have done with the hidden "
         "state or whether it would raise their score, other histories that share the same "
         "window, the role of history in learning the rules, later levels, or other games. "
         "The timer sensitivity (7b) and the log swap (3) describe states the runs never had. "
         "The search_b agreement checks the two implementations against each other, not "
         "against the game's intent."), "",
    ]
    return "\n".join(lines)


def _swap_cell(x: dict) -> str:
    return " / ".join("yes" if x[k]["as_other_side"] else
                      f"no ({x[k]['length']} {set_key(x[k]['first_actions'])})"
                      for k in ("no_progress_with_progress_log",
                                "progress_with_no_progress_log"))


def _inside(x: dict) -> bool:
    try:
        v = int(x["decisions"])
    except (TypeError, ValueError):
        return False
    return x["second"][0] <= v <= x["second"][1]


def _side(x: dict) -> str:
    return (f"{_short(x['guid'])} {x['s']}: {x['length']}, {x['log']}, {x['ghosts']}, "
            f"{x['slots']}, {x['counter']}")


# ── The run ───────────────────────────────────────────────────────────────────


def _path_text(path: Path) -> str:
    """A path for meta.json: repo-relative when inside the repo, else as given (posix)."""
    try:
        return path.resolve().relative_to(io.REPO.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def check_out_dir(out_dir: Path, git_commit: str, code: dict, overwrite: bool) -> None:
    """Choices: never write over outputs of another commit or other code unasked."""
    if overwrite or not out_dir.exists():
        return
    meta_path = out_dir / "meta.json"
    if meta_path.exists():
        try:
            old = _read_json(meta_path)
        except (OSError, ValueError):
            old = {}
        if old.get("git_commit") == git_commit and old.get("code_sha256") == code:
            return
        raise Refused(f"{out_dir} holds outputs of another commit or other code; pass "
                      "--overwrite to replace them")
    if any((out_dir / n).exists() for n in ("breakdown.json", "breakdown.md")):
        raise Refused(f"{out_dir} holds outputs without a meta.json; pass --overwrite to "
                      "replace them")


def run(decisions_run_id: str | None = None, *, out_dir: Path | None = None,
        allow_dirty: bool = False, overwrite: bool = False, second: Path | None = None,
        decisions_root: Path = decisions.OUT_ROOT, rows_root: Path = decisions.RAW_OUT_ROOT,
        pairs_path: Path = io.PAIRS_PATH, git: dict | None = None,
        argv: Sequence[str] | None = None, log=print) -> dict:
    """Write the breakdown; returns meta.json's content. Raises ``Refused`` before writing."""
    if allow_dirty and out_dir is None:
        raise Refused("--allow-dirty needs --out-dir (a trial never writes over the "
                      "committed outputs)")
    git = decisions.git_info() if git is None else git
    if git["git_dirty"] and not allow_dirty:
        raise Refused("the tree is dirty (git status lists changes outside "
                      "results/realplay_decisions/); commit first or pass --allow-dirty")
    run_id = decisions_run_id or latest_run_id(decisions_root)
    if not decisions._RUN_ID.match(run_id):
        raise Refused(f"--decisions-run-id {run_id!r}")
    second_given = second
    second = second or rows_root / SECOND_DIR / run_id / "per_pair.jsonl"
    out_dir = out_dir or OUT_ROOT / run_id
    code = decisions.code_sha256()
    check_out_dir(out_dir, git["git_commit"], code, overwrite)
    started = runmeta.utc_now()
    t_start = time.perf_counter()
    timing: dict[str, float] = {}
    with netguard.no_network() as guard:
        t0 = time.perf_counter()
        inputs = load_inputs(run_id, decisions_root=decisions_root, rows_root=rows_root,
                             second=second, pairs_path=pairs_path, allow_dirty=allow_dirty)
        timing["inputs"] = time.perf_counter() - t0
        rows = inputs["rows"]
        cap = inputs["summary"]["start"]["cap"]
        log(f"decisions breakdown of {run_id}: {len(rows)} rows, "
            f"{len(inputs['rows_b'])} second rows")
        t0 = time.perf_counter()
        start_game = solver.start_state()
        lose = lose_count(start_game)
        budget = level1_budget()
        std = {guid for _, guid, _ in _steps(rows)}
        games, facts, mismatches = replay_moments(needed_moments(rows), std, log=log)
        timing["replay"] = time.perf_counter() - t0
        if mismatches:
            raise Refused(f"replay mismatches: {mismatches}")
        t0 = time.perf_counter()
        layout = solver.layout_for(start_game)
        states = {k: features(g, layout) for k, g in games.items()}
        timing["features"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        solve_budget = {k: inputs["meta"]["budget"][k] for k in ("max_nodes", "max_layer")}
        solved = resolve_zeroed(timer_moments(rows, states, lose), games, solve_budget,
                                log=log)
        timing["resolve"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        swaps = log_swap(rows, games, cap, solve_budget, log=log)
        timing["log_swap"] = time.perf_counter() - t0
        other = {r["pair"]: field_diff(*(games[_key(m)] for m in r["moments"]))
                 for r in _verified(rows) if r["relation"] == DISJOINT}
        del games
        b = breakdown(inputs, states, solved, facts, mismatches, lose, budget, run_id,
                      other, swaps, k12_numbers(layout))
        md = breakdown_markdown(b)
        blocked = list(guard.blocked)
    config = {"decisions_run_id": run_id, "second": _path_text(second),
              "out_dir": _path_text(out_dir), "allow_dirty": allow_dirty,
              "overwrite": overwrite, "resolve_budget": solve_budget}
    out_dir.mkdir(parents=True, exist_ok=True)
    decisions._write_json(out_dir / "breakdown.json", b)
    (out_dir / "breakdown.md").write_text(md, encoding="utf-8", newline="\n")
    sel_pairs = [inputs["pairs"][i] for i in inputs["selection"]]
    meta = {
        "experiment": EXPERIMENT, "decisions_run_id": run_id,
        "definitions_version": DEFINITIONS_VERSION,
        "decisions_definitions_version": inputs["meta"]["definitions_version"],
        "solver_definitions_version": solver.DEFINITIONS_VERSION,
        "prereg_version": runmeta.prereg_version(io.REPO),
        "git_commit": git["git_commit"], "git_dirty": git["git_dirty"],
        "git_dirty_paths": git.get("git_dirty_paths"), "allow_dirty": allow_dirty,
        "versions": decisions.versions(), "code_sha256": code,
        "code_differs_from_run": inputs["checks"]["code_differs_from_run"],
        "code_not_compared": list(CODE_NOT_COMPARED),
        "invocation": {"argv": list(argv) if argv is not None else None,
                       "second_given": (_path_text(second_given) if second_given is not None
                                        else None)},
        "config": config, "config_sha256": decisions._sha_text(config),
        "second_run": inputs["second_run"],
        "files_sha256": inputs["files_sha256"],
        "inputs_root": "PERSISTGYM_RAW_DIR",
        "inputs_sha256": inputs["meta"]["inputs_sha256"],     # checked equal (BD0)
        "inputs_cover_selection": sorted(decisions._rel(q) for q in
                                         decisions.input_files(sel_pairs))
        == sorted(inputs["meta"]["inputs_sha256"]),
        "resolve_budget": solve_budget, "n_resolved": len(solved),
        "n_log_swap_solves": 2 * len(swaps),
        "network_guard": {"active": True, "blocked": len(blocked)},
        "timing_s": {k: round(v, 1) for k, v in timing.items()}
        | {"wall": round(time.perf_counter() - t_start, 1)},
        "outputs": ["breakdown.json", "breakdown.md"],
        "started_utc": started, "finished_utc": runmeta.utc_now(),
        "exit_reason": "completed" if not blocked else "completed, network attempts blocked",
    }
    decisions._write_json(out_dir / "meta.json", meta)
    return meta


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(prog="arc.realplay.decisions_breakdown",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--decisions-run-id", default=None,
                    help="the decisions run to break down (default: the latest)")
    ap.add_argument("--second", type=Path, default=None,
                    help="search_b's per_pair.jsonl (default: results/raw/realplay_decisions/"
                         "indep_b/<run id>/per_pair.jsonl)")
    ap.add_argument("--out-dir", type=Path, default=None,
                    help="output directory (default: results/realplay_decisions/breakdown/"
                         "<run id>/)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="run on a dirty tree (a trial; needs --out-dir)")
    ap.add_argument("--overwrite", action="store_true",
                    help="replace outputs of another commit or other code in the out dir")
    args = ap.parse_args(argv)
    try:
        meta = run(args.decisions_run_id, out_dir=args.out_dir, allow_dirty=args.allow_dirty,
                   overwrite=args.overwrite, second=args.second, argv=argv)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"exit: {meta['exit_reason']}")
    return 0 if meta["exit_reason"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())

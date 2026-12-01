"""Option C edits, second implementation: the breakdown's log swap and timer reset, re-solved.

The option-C breakdown reports two results on states the runs never had (its section 3, the
log swap, and section 7b, the timer reset), solved only by the first implementation. This
module builds the same edited states, solves them with the second implementation
(``search_b``: its bound, search and checks) and compares item by item. It was written
without reading the first implementation or the breakdown's code: only ``search_b``,
``compare``, ``replay``, ``io``, ``netguard``, ``SPEC.md``, the game source
(``arc_games/g50t/5849a774/g50t.py``, cited as L<n>), arcengine's ``base_game.py`` (cited as
``base_game`` L<n>), the decisions rows, ``search_b``'s rows, and the breakdown's OUTPUT
(``breakdown.json`` and the ``meta.json`` next to it).

**E0. Units and inputs.** A *pair* is a verified row (``verified`` true) of the decisions run's
``per_pair.jsonl``; a *moment* is a distinct (guid, s), the state after recording line s
(SPEC D1, D6); a *pair-moment* is one of a pair's two moments (a moment in several pairs counts
once per pair). From the rows, per pair-moment: guid, s, harness, matched flag, the length L
and the optimal first set F (``solve.length``, ``solve.first_actions``); per pair its relation.
The level start S has ``d(S)`` = ``search_b.level_start().length`` (17), and the **cap** is
``1 + d(S)`` (RESET, then S's solution): *progress* is L < cap, *no progress* L = cap. The
pair list (``arc/realplay/data/pairs_v1.json``) must list the same moments as the rows.
``--pairs`` restricts every count to a subset of pairs.

**E1. The log swap.** The **move log** is ``qxlodtievc.areahjypvy``, a field of the game's logic
object ``G50t.vgwycxsxjz`` (declared L2499, L2781). It starts empty in a new logic object
(L2540), which every level entry makes (``on_set_level`` L2796-2798; RESET reaches it through
``base_game`` L305-329 ``handle_reset`` / ``level_reset`` / ``full_reset`` -> ``set_level``
L148-164). A successful player move appends (dx, dy) (L2677-2680), and its index selects each
ghost's scripted move (L2681-2687). ACTION5 (L2824-2825, ``pmlawcgvcp`` L2720-2726) first copies
the log into ``uocsatwnyt`` (L2721), then rewinds: ``tqzseunaxh`` pops and undoes the last move
(L2698-2718), once at once and then once per animation step while moves remain (L2752-2756),
until the log is empty; the rewind then puts the player on the start and makes a ghost whose
script is ``list(uocsatwnyt)`` (L2760, L2766-2773; with all indicator slots used it removes the
ghosts instead, L2761-2765). So the log is the player's successful moves since the last rewind
or RESET. For each disjoint pair, P is its moment with L < cap and N its moment with L = cap
(the run refuses if a disjoint pair is not one of each). **N'** is a deep copy of N whose move log
is replaced by a deep copy of P's; **P'** is P with a deep copy of N's. Nothing else changes: not
the stale copy ``uocsatwnyt``, the counter, the bar, sprites or any other field. Reported per
pair: N''s and P''s (L, F), and whether N' has P's (L, F) and P' has N's, as the rows give them.

**E2. The timer reset.** The **counter** is ``G50t.ucorwtereb`` (L2782): 0 on level entry (L2799)
and raised by every non-RESET action, which always starts with no animation pending
(L2826-2828; ``complete_action`` runs only then, L2829-2836). The **bar** is ``G50t.twyixucrqi``
(L2783), the level's sprite tagged ``ofihnvwckg`` (L2800); ``tmwgfkaqxj`` moves it one pixel left
at every even count (L2844-2846). The level is **lost** when ``-bar.x > bar.width``
(``abjneovbvx`` L2848-2849, part of ``ptayayjhqx`` L2841-2842): checked after each counted action
before the win (L2829-2835), it sets ``hctlyapjnq`` and the next engine step calls ``lose()``
within the same action (L2809-2811, ``base_game`` L224-231). The **loss threshold** is derived
from the game, not taken as a constant: on a copy of a fresh level-1 start, raise the counter one
at a time, call the game's own ``tmwgfkaqxj`` and ``abjneovbvx``, and take the first count at
which it is lost (130 for this game). **T** is every distinct moment of a selected pair with
``counter + L >= threshold`` (the counter read from the replayed state, L from the rows), plus
both moments of every pair that holds such a moment (the *touched* pairs). Each moment of T is
edited: the counter is set to a fresh level-1 start's counter, and the bar to the fresh start's
bar position (``Sprite.set_position``), both read from a fresh level-start game object; the
bar's other attributes are then checked equal to the fresh bar's (pixels, size, layer, name,
tags...), and nothing else changes (not ``_action_count``, the move log or any sprite).
Reported per moment: the rows' (L, F), the edited (L, F), changed or not; per touched pair: the
relation of the two edited first sets (``equal``: equal sets, ``overlap``: different sets that
share a move, ``disjoint``: sets that share none, as decisions defines them) against the rows'
relation.

**E3. Solving a state.** A root is restored by the D6 replay (``replay.replay_to``, exact or
status ``replay_mismatch``), then edited in place. It is solved with ``search_b``'s own parts and
semantics for moments (its ``solve_moment``, B1-B9, re-done here on a given game): a
``G50TProblem`` whose root factory returns a fresh deep copy of the edited game, with S's bound
(B5) and copies for children (B6); ``reset_is_start`` (the state after the root's RESET has S's
key; RESET's length is then ``1 + d(S)``, else searched); ``optimal_first`` with the cap ``d(S)``
(B2, B7), giving the shortest length L and the first set F. Then the checks of B6 and B8 with the
edit re-applied to a fresh replay as the reference: ``search_b.copy_check`` (frames, state and
key of copies equal those of a fresh replay plus the same edit, along every first-set solution
and a probe sequence), and each first-set solution, applied to a fresh replay plus edit, clears
level 1 at its last action and not before. Statuses: ``solved``; ``timeout`` /
``memory_limit`` (B9, per solve); ``memory_limit_total`` (the process working set was over the
limit before the solve, which is then not run); ``copy_mismatch``; ``unverified``;
``replay_mismatch``; ``edit_error`` (the bar check of E2 failed); ``not_in_level_1``;
``not_in_cache``; ``error``. Anything but ``solved`` is **unknown**: it makes every comparison that
needs it ``not comparable`` and the run fail, never a silent pass.

**E4. Controls.** (1) *Unedited*: every moment that is edited is also solved unedited by the same
code path (E3 with the identity edit); for each of its pair-moments in E1 or T, the result must
equal ``search_b``'s row for that pair-moment and the decisions row (length and set). (2) *No-op*:
on the first ``--noop-states`` (3) moments of E1 and of T (sorted by guid and s; all when fewer),
the move log is replaced by a deep copy of itself, and the counter and the bar by their own
values; the result must equal the unedited one (status, L, F, the action lengths and bounds) and
no part of ``search_b``'s state key may change. (3) *Edit scope*: for every real edit, the parts
of ``search_b.key_tuple`` that change are within the intended ones (the move log for E1, the time
part for E2), and the edit took effect: after a log edit the move log equals the donor's
(``log_is_donor``); after a timer edit the counter and the bar position equal a fresh level-1
start's and the key has no time part (``timer_is_fresh``).

**E5. Comparison with the breakdown.** Items, each with fields compared one by one: per disjoint
pair (section 3 ``s3_hidden_difference.items``): which moment is P and which N, their rows' L,
log lengths, ghost counts and counters, N''s and P''s L and F and the two ``as_other_side`` flags;
per moment of T (section 7b ``s7_timer.b_moments``): counter, matched flag, rows' L and F, the
control, the edited L and F, changed; per touched pair: the edited relation and whether it
changed; and the breakdown's list of matched moments that change (``b_matched_steps_changed``,
with their edited L and F) against ours. The breakdown lists only the pairs whose relation
changes (``b_pairs_changed``) and the number touched, so its touched pairs are reconstructed as
the verified pairs holding a moment of ``b_moments`` (their number is checked against
``b_pairs_touched``), plus every selected pair it lists in ``b_pairs_changed`` (so a changed pair
whose moments are missing from ``b_moments`` is still compared, as ``missing in edits_b`` when
edits_b does not touch it); a touched pair it does not list keeps the rows' relation by its
account. Verdicts per field: ``agree``, ``disagree``, or
``not comparable`` (a value unknown on either side); per item the worst of its fields, or
``missing in breakdown`` / ``missing in edits_b`` when only one side has the item. With every
verified pair selected, totals are compared too (pairs, log-swap counts, moments re-solved,
changed, pairs touched and changed, the loss threshold against ``lose_count``); with a subset
only items of the selected pairs are compared and totals are skipped (the threshold always).

**E6. Outputs, refusals, exit.** ``results/realplay_decisions/indep_edits/<run_id>/``:
``report.json`` and ``report.md`` (no timestamps, no timings: byte-identical on a re-run) and
``meta.json`` (git commit and dirty flag, definitions version, PREREG version, package versions,
code sha256 of this file and ``search_b.py``, input sha256s, the config and its sha256
(``runmeta.config_hash``), per-phase and per-solve timing, the limits, peak memory, the network
guard, ``exit_reason``). Once every refusal has passed and before the first solve, the old
``report.json``, ``report.md`` and ``solves_partial.json`` are removed and ``meta.json`` is written
with ``exit_reason`` ``running`` (so a hard kill leaves a record marked incomplete). A run that
stops early rewrites ``meta.json`` with ``interrupted`` (Ctrl-C) or ``error: <type>: <text>``,
the timings and the number of solves so far, and writes the solves done so far to
``solves_partial.json`` as a record only (nothing resumes from it); it writes no report. A
completed run writes ``report.md``, then ``meta.json`` (``completed``), then ``report.json`` last,
each through a temporary file, so ``report.json`` exists only for a completed run. The whole run
is inside ``netguard.no_network()``; a blocked attempt fails the run. Refusals (exit 1, nothing
written): a dirty tree without
``--allow-dirty`` (files under ``results/realplay_decisions/`` do not count: the rule of
``decisions.git_info``, re-implemented here because importing ``decisions`` would import the first
implementation); a sha256 of the rows, ``search_b``'s rows, the pair list or a cached game or
recording file that differs from what the breakdown's ``meta.json`` records; a run id that differs
from the breakdown's; rows that do not match the pair list; a disjoint pair that is not progress
against no progress; an existing report without ``--overwrite``. Exit 0 only when every solve is
known, every control passes, nothing was blocked and every compared item agrees; else 1 with the
reasons.

**What it does not check.** It re-solves the breakdown's edited states with a second search; it
does not check the breakdown's other sections, its field walk (``other_fields``), the first
implementation's search, or whether the edited states could occur in play. Both searches read
the same game source, so an error in reading the game the same way in both would not show. The
edits are behaviour tests of states the runs never had.

CLI:

    PERSISTGYM_RAW_DIR=<main checkout>/results/raw uv run python -I \
        arc/realplay/indep/edits_b.py --breakdown <dir>/breakdown.json [--pairs 22,48] \
        [--out-dir <dir>] [--allow-dirty] [--overwrite]
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import numpy as np

from arc.realplay import io, netguard, replay
from arc.realplay.indep import search_b as B
from common import runmeta

DEFINITIONS = "realplay-indep-edits-2026-12-01.1"
EXPERIMENT = "realplay_decisions"
SUBDIR = "indep_edits"
DEFAULT_RUN_ID = "20261130T180539Z"
G50T = B.G50T
NOOP_STATES = 3
PARTIAL = "solves_partial.json"   # the solves of a run that stopped early (E6), a record only

AGREE, DISAGREE, NOT_COMPARABLE = "agree", "disagree", "not comparable"
MISSING_BREAKDOWN, MISSING_MINE = "missing in breakdown", "missing in edits_b"
_WORST = (MISSING_MINE, MISSING_BREAKDOWN, DISAGREE, NOT_COMPARABLE, AGREE)

# The parts of search_b.key_tuple, by name (E4 (3)).
KEY_PARTS = ("game", "time", "player", "move_log", "stale_log", "indicator_index",
             "logic_flags", "animations", "ghosts", "enemies", "doors", "switches",
             "indicators", "cursor")
INTENDED = {"none": frozenset(), "log": frozenset({"move_log"}), "log_noop": frozenset(),
            "timer": frozenset({"time"}), "timer_noop": frozenset()}


class Refusal(RuntimeError):
    """The run cannot start on these inputs (E6)."""


class EditError(RuntimeError):
    """An edit could not be made as E2 defines it."""


# ── Small pure parts (unit-tested without the engine) ─────────────────────────


def relation(a: Sequence[str] | None, b: Sequence[str] | None) -> str | None:
    """``equal``, ``overlap`` (differ but share a move) or ``disjoint``; None when unknown.

    An empty set counts as unknown: a state with a shortest solution has an optimal first
    action, so an empty set can only be a failed search.
    """
    if not a or not b:
        return None
    sa, sb = set(a), set(b)
    if sa == sb:
        return "equal"
    return "overlap" if sa & sb else "disjoint"


@dataclass(frozen=True)
class Edit:
    """One edit of E1/E2/E4: ``none``, ``log`` (with the donor moment), ``log_noop``,
    ``timer``, ``timer_noop``."""

    kind: str
    donor: tuple[str, int] | None = None

    def __post_init__(self) -> None:
        if self.kind not in INTENDED:
            raise ValueError(f"unknown edit {self.kind!r}")
        if (self.kind == "log") != (self.donor is not None):
            raise ValueError("a donor goes with the log edit only")

    @property
    def label(self) -> str:
        if self.kind == "log":
            return f"log<-{self.donor[0]}:{self.donor[1]}"
        return self.kind


NONE = Edit("none")


def key_parts(kt: tuple) -> dict[str, Any]:
    """``search_b.key_tuple`` split into named parts (fails loudly if its layout changes)."""
    if len(kt) != 9 or len(kt[2]) != 8:
        raise ValueError("search_b.key_tuple has another layout than this module reads")
    logic = kt[2]
    return {"game": kt[0], "time": kt[1], "player": logic[0], "move_log": logic[1],
            "stale_log": logic[2], "indicator_index": logic[3], "logic_flags": logic[4:7],
            "animations": logic[7], "ghosts": kt[3], "enemies": kt[4], "doors": kt[5],
            "switches": kt[6], "indicators": kt[7], "cursor": kt[8]}


def parts_changed(before: tuple, after: tuple) -> list[str]:
    a, b = key_parts(before), key_parts(after)
    return [k for k in KEY_PARTS if a[k] != b[k]]


def moves(seq: Iterable) -> list[list[int]]:
    return [[int(dx), int(dy)] for dx, dy in seq]


def answer(res: dict | None) -> tuple[int, list[str]] | None:
    """(L, F) of a solved result, else None (unknown)."""
    if not res or res.get("status") != "solved":
        return None
    return int(res["length"]), sorted(res["first_set"])


def same(x: tuple | None, y: tuple | None) -> bool | None:
    if x is None or y is None:
        return None
    return x == y


def field(mine: Any, theirs: Any) -> dict:
    """One compared field (E5): None on either side is not comparable."""
    if mine is None or theirs is None:
        v = NOT_COMPARABLE
    else:
        v = AGREE if mine == theirs else DISAGREE
    return {"edits_b": mine, "breakdown": theirs, "verdict": v}


def item_verdict(fields: dict[str, dict]) -> str:
    vs = {f["verdict"] for f in fields.values()}
    for v in (DISAGREE, NOT_COMPARABLE):
        if v in vs:
            return v
    return AGREE


def make_item(section: str, key: Any, fields: dict[str, dict] | None,
              missing: str | None = None) -> dict:
    if missing is not None:
        return {"section": section, "key": key, "verdict": missing, "fields": fields or {}}
    return {"section": section, "key": key, "verdict": item_verdict(fields or {}),
            "fields": fields or {}}


def _norm_set(v: Any) -> list[str] | None:
    return sorted(v) if isinstance(v, list) and v else None


# ── Backends: the engine, or a fake in the tests ──────────────────────────────


class Backend(Protocol):
    def start(self) -> dict:
        """start_length, loss_threshold, fresh_counter, fresh_bar, ... (E0, E2)."""

    def facts(self, wanted: dict[str, list[int]]) -> dict[tuple[str, int], dict]:
        """Per moment: replay status, counter, bar, log length, ... (E1, E2)."""

    def solve(self, guid: str, s: int, edit: Edit) -> tuple[dict, dict]:
        """(deterministic result, timing) of one edited state (E3)."""

    def input_files(self) -> dict[str, Path]:
        """Cached files read, by a name relative to the raw directory (for meta.json)."""


def _sprite_diffs(a: Any, b: Any) -> list[str]:
    out = []
    for k in sorted(set(vars(a)) | set(vars(b))):
        va, vb = getattr(a, k, None), getattr(b, k, None)
        if isinstance(va, np.ndarray) or isinstance(vb, np.ndarray):
            eq = (isinstance(va, np.ndarray) and isinstance(vb, np.ndarray)
                  and va.shape == vb.shape and bool(np.array_equal(va, vb)))
        else:
            eq = va == vb
        if not eq:
            out.append(k)
    return out


class RealBackend:
    """The engine: D6 replays from the cache, ``search_b`` for the search (E3)."""

    def __init__(self, *, time_limit: float, mem_limit_mb: float, memo_cap: int) -> None:
        self.time_limit = time_limit
        self.mem_limit_mb = mem_limit_mb
        self.memo_cap = memo_cap
        self._logs: dict[tuple[str, int], list] = {}
        self._fresh: Any = None
        self._read: set[str] = set()

    # E0, E2
    def start(self) -> dict:
        st = B.level_start(G50T)
        env = replay.make_env(G50T)
        env.reset()
        self._fresh = env.wrapper._game
        fresh = self._fresh
        bar = fresh.twyixucrqi
        probe = B.deep_copy_game(fresh)
        count, threshold = int(probe.ucorwtereb), None
        for _ in range(100_000):   # L2826-2828, L2844-2849, on the game's own methods
            count += 1
            probe.ucorwtereb = count
            probe.tmwgfkaqxj()
            if probe.abjneovbvx():
                threshold = count
                break
        if threshold is None:
            raise RuntimeError("the timer never runs out from a fresh start")
        self._read.update(("arc_games/g50t/5849a774/g50t.py",
                           "arc_games/g50t/5849a774/metadata.json"))
        return {"start_length": int(st.length), "start_solution": list(st.solution),
                "start_verified": bool(st.verified),
                "start_copy_check_equal": bool(st.copy_check["equal"]),
                "fresh_counter": int(fresh.ucorwtereb), "fresh_bar": [int(bar.x), int(bar.y)],
                "bar_width": int(bar.width),
                "bar_in_level": any(sp is bar for sp in fresh.current_level.get_sprites()),
                "loss_threshold": threshold}

    def _moment_facts(self, game: Any) -> dict:
        v = game.vgwycxsxjz
        bar = game.twyixucrqi
        return {"replay": "exact", "counter": int(game.ucorwtereb),
                "bar": [int(bar.x), int(bar.y)],
                "bar_in_level": any(sp is bar for sp in game.current_level.get_sprites()),
                "log_len": len(v.areahjypvy), "stale_len": len(v.uocsatwnyt),
                "ghosts": len(v.rloltuowth),
                "player": [int(v.dzxunlkwxt.x), int(v.dzxunlkwxt.y)],
                "level_index": int(game._current_level_index),
                "levels_completed": int(game._score), "state": game._state.name}

    def facts(self, wanted: dict[str, list[int]]) -> dict[tuple[str, int], dict]:
        """One D6 pass per recording (``replay_lines``' steps and frame check, reading the
        wanted moments on the way); the move logs are kept as donors (E1)."""
        out: dict[tuple[str, int], dict] = {}
        for guid in sorted(wanted):
            ss = sorted(set(wanted[guid]))
            try:
                lines = io.load_lines(G50T, guid)
            except FileNotFoundError:
                for s in ss:
                    out[(guid, s)] = {"replay": "not_in_cache"}
                continue
            self._read.add(f"arc_public/recordings/{G50T}/{guid}.ndjson")
            if io.label(lines[0]) != "RESET":
                for s in ss:
                    out[(guid, s)] = {"replay": "error: line 0 is not RESET"}
                continue
            want = set(ss)
            last = min(max(ss), len(lines) - 1)
            env = replay.make_env(G50T)
            bad: tuple[int, str] | None = None
            for i in range(last + 1):
                try:
                    if i == 0:
                        frame = env.reset()
                    else:
                        frame = env.step(*replay.line_action(lines[i]))
                except replay.EngineError:
                    bad = (i, "engine error")
                    break
                if not replay.frames_equal(frame, lines[i]):
                    bad = (i, "frames")
                    break
                if i in want:
                    game = env.wrapper._game
                    out[(guid, i)] = self._moment_facts(game)
                    self._logs[(guid, i)] = copy.deepcopy(game.vgwycxsxjz.areahjypvy)
            for s in ss:
                if (guid, s) in out:
                    continue
                if s >= len(lines):
                    out[(guid, s)] = {"replay": "error: s outside the recording"}
                else:
                    out[(guid, s)] = {"replay": "replay_mismatch", "first_mismatch": bad}
            io._load_lines_cached.cache_clear()
        return out

    # E1, E2, E4: the edits
    def _apply(self, game: Any, edit: Edit) -> None:
        v = game.vgwycxsxjz
        if edit.kind == "none":
            return
        if edit.kind == "log":
            if edit.donor not in self._logs:
                raise EditError(f"no move log read for donor {edit.donor}")
            v.areahjypvy = copy.deepcopy(self._logs[edit.donor])
        elif edit.kind == "log_noop":
            v.areahjypvy = copy.deepcopy(v.areahjypvy)
        elif edit.kind == "timer":
            fresh_bar = self._fresh.twyixucrqi
            game.ucorwtereb = copy.deepcopy(self._fresh.ucorwtereb)
            bar = game.twyixucrqi
            bar.set_position(fresh_bar.x, fresh_bar.y)
            diffs = _sprite_diffs(bar, fresh_bar)
            if diffs:
                raise EditError(f"the bar differs from a fresh start's in {diffs}")
            if not any(sp is bar for sp in game.current_level.get_sprites()):
                raise EditError("the bar is not a sprite of the current level")
        elif edit.kind == "timer_noop":
            game.ucorwtereb = int(game.ucorwtereb)
            bar = game.twyixucrqi
            bar.set_position(bar.x, bar.y)

    def _fresh_env(self, guid: str, s: int, edit: Edit) -> tuple[Any, list[str]]:
        rep = replay.replay_to(G50T, guid, s)
        if not rep.exact:
            raise replay.ReplayMismatch(rep)
        game = rep.env.wrapper._game
        before = B.key_tuple(game)
        self._apply(game, edit)
        return rep.env, parts_changed(before, B.key_tuple(game))

    def _verify(self, make_fresh: Callable[[], Any], actions: Sequence[str]) -> bool:
        outs = replay.apply_actions(make_fresh(), list(actions))
        levels = [o.status[1] for o in outs]
        return bool(levels) and levels[-1] >= 1 and all(x < 1 for x in levels[:-1])

    def _solve(self, guid: str, s: int, edit: Edit) -> dict:
        """``search_b.solve_moment`` (L958-1017 of search_b.py) on an edited root (E3)."""
        start = B.level_start(G50T)
        env, changed = self._fresh_env(guid, s, edit)
        snapshot = env.wrapper._game
        v = snapshot.vgwycxsxjz
        out: dict[str, Any] = {"key_parts_changed": changed, "count": int(snapshot.ucorwtereb),
                               "bar": [int(snapshot.twyixucrqi.x), int(snapshot.twyixucrqi.y)],
                               "log_len": len(v.areahjypvy),
                               "time_in_key": bool(B.key_tuple(snapshot)[1])}
        if edit.kind == "log":
            out["log_is_donor"] = moves(v.areahjypvy) == moves(self._logs[edit.donor])
        if int(snapshot._current_level_index) != 0 or B.levels_completed(snapshot) >= 1:
            out["status"] = "not_in_level_1"
            return out

        def make_fresh() -> Any:
            return self._fresh_env(guid, s, edit)[0]

        problem = B.G50TProblem(lambda: B.deep_copy_game(snapshot), start.bound,
                                restore="copy")
        root = B.Live(B.deep_copy_game(snapshot))
        after_reset = problem.step(problem.fork(root), B.RESET)
        out["reset_is_start"] = B.state_key(after_reset.game) == start.key
        stats = B.Stats()
        memo = B.FailMemo(self.memo_cap)
        guard = B.Guard(self.time_limit, self.mem_limit_mb)
        partial: dict = {}
        try:
            if out["reset_is_start"]:
                reset_len, reset_sol = 1 + start.length, (B.RESET,) + start.solution
            else:
                d, sol = B.shortest(problem, after_reset, start.length, memo, stats, guard)
                if d is None:
                    raise RuntimeError("no level-1 solution after the root's RESET")
                reset_len, reset_sol = 1 + d, (B.RESET,) + sol
            res = B.optimal_first(problem, root, reset_len, reset_sol, start.length, memo,
                                  stats, guard, partial=partial)
        except B.SearchAbort as e:
            lengths = partial.get("lengths", {})
            out.update(status=e.status, abort=str(e),
                       length_at_most=min(lengths.values()) if lengths else None,
                       action_lengths={a: lengths[a] for a in (*B.ACTIONS, B.RESET)
                                       if a in lengths},
                       action_lengths_at_least=dict(partial.get("at_least", {})))
            self._stats(out, stats, memo, problem, start)
            return out
        out.update(status="solved", length=res.best, first_set=list(res.first),
                   action_lengths={a: res.lengths[a] for a in (*B.ACTIONS, B.RESET)
                                   if a in res.lengths},
                   action_lengths_at_least=dict(res.at_least),
                   solutions={a: list(res.solutions[a]) for a in res.first})
        seqs = [list(res.solutions[a]) for a in res.first]
        seqs.append(B.probe_sequence(f"{guid}:{s}:{edit.label}"))
        cc = B.copy_check(make_fresh, snapshot, seqs)
        out["copy_check"] = cc
        out["verified"] = all(self._verify(make_fresh, res.solutions[a]) for a in res.first)
        if not cc["equal"]:
            out["status"] = "copy_mismatch"
        elif not out["verified"]:
            out["status"] = "unverified"
        self._stats(out, stats, memo, problem, start)
        return out

    @staticmethod
    def _stats(out: dict, stats: B.Stats, memo: B.FailMemo, problem: B.G50TProblem,
               start: B.Start) -> None:
        out.update(nodes=stats.nodes, generated=stats.generated, iterations=stats.iterations,
                   memo_size=len(memo), memo_full=memo.full, forks=problem.forks,
                   bound_fallbacks=dict(sorted(start.bound.fallbacks.items())))
        start.bound.fallbacks.clear()

    def solve(self, guid: str, s: int, edit: Edit) -> tuple[dict, dict]:
        t0 = time.perf_counter()
        out: dict[str, Any] = {"guid": guid, "s": s, "edit": edit.label}
        try:
            out.update(self._solve(guid, s, edit))
        except replay.ReplayMismatch as e:
            out.update(status="replay_mismatch", detail=str(e))
        except EditError as e:
            out.update(status="edit_error", detail=str(e))
        except FileNotFoundError as e:
            out.update(status="not_in_cache", detail=str(e))
        except Exception as e:  # noqa: BLE001  (reported per solve, never silent)
            out.update(status="error", detail=f"{type(e).__name__}: {e}")
        finally:
            io._load_lines_cached.cache_clear()
        _, peak = B.memory_mb()
        return out, {"seconds": round(time.perf_counter() - t0, 3),
                     "peak_rss_mb": None if peak is None else round(peak, 1)}

    def input_files(self) -> dict[str, Path]:
        return {name: io.raw_dir() / name for name in sorted(self._read)}


# ── Inputs ────────────────────────────────────────────────────────────────────


def default_paths(run_id: str) -> dict[str, Path]:
    return {"rows": io.REPO / "results" / "raw" / EXPERIMENT / run_id / "per_pair.jsonl",
            "second": io.REPO / "results" / "raw" / EXPERIMENT / "indep_b" / run_id
            / "per_pair.jsonl",
            "breakdown": io.REPO / "results" / EXPERIMENT / "breakdown" / run_id
            / "breakdown.json",
            "pairs": io.PAIRS_PATH,
            "out": io.REPO / "results" / EXPERIMENT / SUBDIR / run_id}


def git_info(repo: Path = io.REPO) -> dict:
    """The commit and whether anything outside ``results/realplay_decisions/`` changed (the
    rule of ``decisions.git_info``, re-implemented: E6)."""
    commit = runmeta.run_git("rev-parse", "HEAD", repo=repo)
    status = runmeta.run_git("status", "--porcelain", "--untracked-files=all", "--", ".",
                             f":(exclude)results/{EXPERIMENT}", repo=repo)
    return {"git_commit": commit, "git_dirty": bool(status),
            "git_dirty_paths": len(status.splitlines()) if status else 0}


def _rel(path: Path) -> str:
    for root in (io.REPO, io.raw_dir()):
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
    return path.resolve().as_posix()


def check_breakdown_inputs(meta: dict | None, run_id: str, files: dict[str, Path]) -> dict:
    """E6: the sha256s the breakdown's meta.json records against ours; refuses a mismatch."""
    out: dict[str, Any] = {"meta": "absent" if meta is None else "read", "checked": {}}
    if meta is None:
        return out
    if meta.get("decisions_run_id") not in (None, run_id):
        raise Refusal(f"the breakdown is of run {meta.get('decisions_run_id')}, not {run_id}")
    recorded = meta.get("files_sha256") or {}
    bad = []
    for name, path in files.items():
        rec = recorded.get(name)
        want = rec.get("sha256") if isinstance(rec, dict) else None
        if want is None:
            out["checked"][name] = "not recorded"
            continue
        got = io.sha256_file(path)
        out["checked"][name] = "equal" if got == want else "differs"
        if got != want:
            bad.append(f"{name} (differs)")
    for rel, want in sorted((meta.get("inputs_sha256") or {}).items()):
        path = io.raw_dir() / rel
        got = io.sha256_file(path) if path.exists() else None
        state = "equal" if got == want else ("absent" if got is None else "differs")
        out["checked"][rel] = state
        if state != "equal":
            bad.append(f"{rel} ({state})")
    if bad:
        raise Refusal(f"sha256 differs from the breakdown's meta.json for: {bad}")
    return out


def load_rows(path: Path) -> dict[int, dict]:
    return {int(k): v for k, v in B.last_rows(B.read_rows(path)).items()}


def row_moments(row: dict) -> list[dict]:
    out = []
    for m in row.get("moments", []):
        sv = m.get("solve") or {}
        ok = sv.get("status") == "solved"
        out.append({"guid": m["guid"], "s": int(m["s"]), "harness": m.get("harness"),
                    "matched": m.get("matched_moment"),
                    "length": int(sv["length"]) if ok else None,
                    "first_set": sorted(sv["first_actions"]) if ok else None})
    return out


def second_answers(rows: dict[int, dict]) -> dict[tuple[int, str, int], tuple | None]:
    out = {}
    for p, r in rows.items():
        for m in r.get("moments", []):
            ok = m.get("status") == "solved" and m.get("first_set")
            out[(p, m["guid"], int(m["s"]))] = ((int(m["length"]), sorted(m["first_set"]))
                                               if ok else None)
    return out


def select_pairs(rows: dict[int, dict], pair_list: dict, wanted: Sequence[int] | None
                 ) -> tuple[list[int], list[int], dict[int, list[dict]]]:
    """(selected verified pairs, all verified pairs, moments per selected pair); refuses rows
    that do not match the pair list or requested pairs not in the rows."""
    verified = sorted(p for p, r in rows.items() if r.get("verified") is True)
    if wanted is not None:
        unknown = sorted(set(wanted) - set(rows))
        if unknown:
            raise Refusal(f"pairs not in the decisions rows: {unknown}")
        selected = sorted(set(wanted) & set(verified))
    else:
        selected = verified
    by_index = {p["pair"]: p for p in pair_list["pairs"]}
    moments = {}
    for p in selected:
        lst = by_index.get(p)
        rm = row_moments(rows[p])
        if lst is None or lst["game_id"] != G50T or len(rm) != 2:
            raise Refusal(f"pair {p}: not a two-moment G50T pair in the pair list")
        want = [(m["guid"], int(m["s"])) for m in lst["moments"]]
        if want != [(m["guid"], m["s"]) for m in rm]:
            raise Refusal(f"pair {p}: the rows' moments differ from the pair list's")
        for m, lm in zip(rm, lst["moments"], strict=True):
            m["in_public_cache"] = lm.get("in_public_cache", True)
        moments[p] = rm
    return selected, verified, moments


def plan_log_swaps(rows: dict[int, dict], moments: dict[int, list[dict]], cap: int
                   ) -> list[dict]:
    """E1: per disjoint pair, P (L < cap) and N (L = cap); refuses any other pattern."""
    out = []
    for p in sorted(moments):
        if rows[p].get("relation") != "disjoint":
            continue
        ms = moments[p]
        prog = [m for m in ms if m["length"] is not None and m["length"] < cap]
        nop = [m for m in ms if m["length"] == cap]
        if len(prog) != 1 or len(nop) != 1:
            raise Refusal(f"pair {p}: disjoint but its lengths {[m['length'] for m in ms]} "
                          f"are not one progress (< {cap}) and one no progress (= {cap})")
        out.append({"pair": p, "P": prog[0], "N": nop[0]})
    return out


# ── The run ───────────────────────────────────────────────────────────────────


class Solves:
    """Every solve once per (guid, s, edit), with a total memory guard (E3)."""

    def __init__(self, backend: Backend, mem_limit_mb: float | None,
                 memory: Callable[[], tuple[float | None, float | None]] = B.memory_mb
                 ) -> None:
        self.backend = backend
        self.mem_limit_mb = mem_limit_mb
        self.memory = memory
        self.results: dict[str, dict] = {}
        self.timing: list[dict] = []

    def get(self, guid: str, s: int, edit: Edit, phase: str) -> dict:
        key = f"{guid}:{s}:{edit.label}"
        if key in self.results:
            return self.results[key]
        cur, _ = self.memory()
        if self.mem_limit_mb is not None and cur is not None and cur > self.mem_limit_mb:
            res = {"guid": guid, "s": s, "edit": edit.label, "status": "memory_limit_total"}
            timing = {"seconds": 0.0, "peak_rss_mb": None}
        else:
            res, timing = self.backend.solve(guid, s, edit)
        self.results[key] = res
        self.timing.append({"solve": key, "phase": phase, **timing})
        return res


def _summ(res: dict | None) -> dict:
    a = answer(res)
    return {"status": None if res is None else res.get("status"),
            "length": None if a is None else a[0], "first_set": None if a is None else a[1]}


def run_log_swaps(plan: list[dict], facts: dict, solves: Solves) -> list[dict]:
    out = []
    for item in plan:
        P, N = item["P"], item["N"]
        kp, kn = (P["guid"], P["s"]), (N["guid"], N["s"])
        fp, fn = facts.get(kp, {}), facts.get(kn, {})
        ok = fp.get("replay") == "exact" and fn.get("replay") == "exact"
        n_ed = solves.get(*kn, Edit("log", kp), "e1") if ok else None
        p_ed = solves.get(*kp, Edit("log", kn), "e1") if ok else None
        p_row = (P["length"], P["first_set"])
        n_row = (N["length"], N["first_set"])
        n_as, p_as = same(answer(n_ed), p_row), same(answer(p_ed), n_row)
        side = {}
        for name, m, f in (("progress", P, fp), ("no_progress", N, fn)):
            side[name] = {"guid": m["guid"], "s": m["s"], "harness": m["harness"],
                          "matched": m["matched"], "length": m["length"],
                          "first_set": m["first_set"], "replay": f.get("replay"),
                          "log_len": f.get("log_len"), "stale_len": f.get("stale_len"),
                          "ghosts": f.get("ghosts"), "counter": f.get("counter"),
                          "player": f.get("player")}
        out.append({"pair": item["pair"], **side,
                    "player_equal": (fp.get("player") == fn.get("player")
                                     if ok else None),
                    "n_edited": _summ(n_ed), "p_edited": _summ(p_ed),
                    "n_edited_as_progress_row": n_as, "p_edited_as_no_progress_row": p_as,
                    "both": None if n_as is None or p_as is None else (n_as and p_as)})
    return out


def plan_timer(moments: dict[int, list[dict]], facts: dict, threshold: int
               ) -> tuple[list[tuple[str, int]], list[int], list[dict]]:
    """E2: (T sorted, touched pairs, moments whose condition is unknown)."""
    core, unknown = set(), []
    for p, ms in sorted(moments.items()):
        for m in ms:
            c = facts.get((m["guid"], m["s"]), {}).get("counter")
            if c is None or m["length"] is None:
                unknown.append({"pair": p, "guid": m["guid"], "s": m["s"], "counter": c,
                                "length": m["length"]})
            elif c + m["length"] >= threshold:
                core.add((m["guid"], m["s"]))
    touched = sorted(p for p, ms in moments.items()
                     if any((m["guid"], m["s"]) in core for m in ms))
    t = set(core)
    for p in touched:
        t.update((m["guid"], m["s"]) for m in moments[p])
    return sorted(t), touched, unknown


def run_timer(t: list[tuple[str, int]], touched: list[int], moments: dict[int, list[dict]],
              rows: dict[int, dict], facts: dict, threshold: int, solves: Solves
              ) -> tuple[list[dict], list[dict]]:
    first_row: dict[tuple[str, int], dict] = {}
    for p in sorted(moments):
        for m in moments[p]:
            first_row.setdefault((m["guid"], m["s"]), m)
    per_moment, edited = [], {}
    for key in t:
        m, f = first_row[key], facts.get(key, {})
        ed = solves.get(*key, Edit("timer"), "e2") if f.get("replay") == "exact" else None
        edited[key] = ed
        row = (m["length"], m["first_set"])
        a = answer(ed)
        c = f.get("counter")
        per_moment.append({"guid": key[0], "s": key[1], "harness": m["harness"],
                           "matched": m["matched"], "counter": c, "bar": f.get("bar"),
                           "in_core": (c is not None and m["length"] is not None
                                       and c + m["length"] >= threshold),
                           "row_length": m["length"], "row_first_set": m["first_set"],
                           "edited": _summ(ed),
                           "changed": None if a is None else a != row})
    per_pair = []
    for p in touched:
        ms = moments[p]
        sets = [None if answer(edited.get((m["guid"], m["s"]))) is None
                else answer(edited[(m["guid"], m["s"])])[1] for m in ms]
        rel = relation(*sets)
        row_rel = rows[p].get("relation")
        per_pair.append({"pair": p, "moments": [[m["guid"], m["s"]] for m in ms],
                         "row_relation": row_rel,
                         "row_relation_from_sets": relation(*[m["first_set"] for m in ms]),
                         "edited_first_sets": sets, "edited_relation": rel,
                         "changed": None if rel is None else rel != row_rel})
    return per_moment, per_pair


def timer_is_fresh(res: dict, g: dict) -> bool:
    """E4 (3): after a timer edit the counter and the bar equal a fresh start's (``g``, from
    ``Backend.start``) and the state key has no time part."""
    return (res.get("count") == int(g["fresh_counter"])
            and res.get("bar") == [int(x) for x in g["fresh_bar"]]
            and res.get("time_in_key") is False)


def run_controls(plan: list[dict], t: list[tuple[str, int]], touched: list[int],
                 moments: dict[int, list[dict]], facts: dict, second: dict,
                 solves: Solves, noop_states: int, g: dict) -> dict:
    # (1) unedited, per pair-moment of E1 and T
    pm: list[tuple[int, dict]] = []
    for item in plan:
        pm += [(item["pair"], item["P"]), (item["pair"], item["N"])]
    for p in touched:
        pm += [(p, m) for m in moments[p]]
    unique = {(p, m["guid"], m["s"]): (p, m) for p, m in pm}   # a pair in both E1 and T
    unedited = []
    for _, (p, m) in sorted(unique.items()):
        key = (m["guid"], m["s"])
        res = (solves.get(*key, NONE, "control")
               if facts.get(key, {}).get("replay") == "exact" else None)
        mine = answer(res)
        sb = second.get((p, m["guid"], m["s"]))
        rw = (m["length"], m["first_set"]) if m["length"] is not None else None
        ok = mine is not None and mine == sb == rw
        unedited.append({"pair": p, "guid": m["guid"], "s": m["s"],
                         "edits_b": None if mine is None else list(mine),
                         "search_b_row": None if sb is None else list(sb),
                         "decisions_row": None if rw is None else list(rw), "ok": ok})
    # (2) no-op
    e1_moments = sorted({(i["P"]["guid"], i["P"]["s"]) for i in plan}
                        | {(i["N"]["guid"], i["N"]["s"]) for i in plan})
    noop = []
    for kind, keys in (("log_noop", e1_moments), ("timer_noop", t)):
        keys = [k for k in keys if facts.get(k, {}).get("replay") == "exact"]
        for key in keys[:noop_states]:
            base = solves.get(*key, NONE, "control")
            res = solves.get(*key, Edit(kind), "noop")
            fields = ("status", "length", "first_set", "action_lengths",
                      "action_lengths_at_least")
            equal = (base.get("status") == "solved"
                     and all(base.get(f) == res.get(f) for f in fields)
                     and res.get("key_parts_changed") == [])
            noop.append({"edit": kind, "guid": key[0], "s": key[1], "unedited": _summ(base),
                         "noop": _summ(res), "key_parts_changed": res.get("key_parts_changed"),
                         "ok": equal})
    need = {kind: min(noop_states, len([k for k in keys
                                        if facts.get(k, {}).get("replay") == "exact"]))
            for kind, keys in (("log_noop", e1_moments), ("timer_noop", t))}
    # (3) edit scope
    scope = []
    for key, res in sorted(solves.results.items()):
        kind = res.get("edit", "").split("<-")[0]
        if kind not in ("log", "timer"):
            continue
        changed = res.get("key_parts_changed")
        ok = changed is not None and set(changed) <= INTENDED[kind]
        fresh = None
        if kind == "log":
            ok = ok and res.get("log_is_donor") is True
        else:   # the edit took effect (E4 (3))
            fresh = timer_is_fresh(res, g)
            ok = ok and fresh
        scope.append({"solve": key, "key_parts_changed": changed,
                      "log_is_donor": res.get("log_is_donor"), "timer_is_fresh": fresh,
                      "ok": ok})
    return {
        "unedited": {"items": unedited, "pair_moments": len(unedited),
                     "ok": sum(x["ok"] for x in unedited),
                     "failures": [x for x in unedited if not x["ok"]]},
        "noop": {"items": noop, "required": need,
                 "ok": all(x["ok"] for x in noop)
                 and all(sum(1 for x in noop if x["edit"] == k) >= n for k, n in need.items()),
                 "fewer_than_requested": {k: n for k, n in need.items() if n < noop_states}},
        "edit_scope": {"items": scope, "ok": all(x["ok"] for x in scope),
                       "failures": [x for x in scope if not x["ok"]]},
    }


# ── Comparison with the breakdown (E5) ────────────────────────────────────────


def _bd_answer(x: dict | None) -> tuple[int | None, list[str] | None]:
    if not isinstance(x, dict) or x.get("status") != "solved":
        return None, None
    return x.get("length"), _norm_set(x.get("first_actions"))


def compare_log_swaps(mine: list[dict], bd: dict, selected: set[int]) -> list[dict]:
    theirs = {int(i["pair"]): i for i in (bd.get("s3_hidden_difference") or {}).get("items", [])
              if int(i["pair"]) in selected}
    ours = {i["pair"]: i for i in mine}
    items = []
    for p in sorted(set(ours) | set(theirs)):
        if p not in theirs:
            items.append(make_item("e1", p, None, MISSING_BREAKDOWN))
            continue
        if p not in ours:
            items.append(make_item("e1", p, None, MISSING_MINE))
            continue
        o, b = ours[p], theirs[p]
        bp, bn = b.get("progress") or {}, b.get("no progress") or {}
        swap = b.get("log_swap") or {}
        bn_ed = swap.get("no_progress_with_progress_log")
        bp_ed = swap.get("progress_with_no_progress_log")
        nl, nf = _bd_answer(bn_ed)
        pl, pf = _bd_answer(bp_ed)
        f = {
            "progress_moment": field([o["progress"]["guid"], o["progress"]["s"]],
                                     [bp.get("guid"), bp.get("s")]),
            "no_progress_moment": field([o["no_progress"]["guid"], o["no_progress"]["s"]],
                                        [bn.get("guid"), bn.get("s")]),
            "progress_length": field(o["progress"]["length"], bp.get("length")),
            "no_progress_length": field(o["no_progress"]["length"], bn.get("length")),
            "progress_log_len": field(o["progress"]["log_len"], bp.get("log")),
            "no_progress_log_len": field(o["no_progress"]["log_len"], bn.get("log")),
            "progress_ghosts": field(o["progress"]["ghosts"], bp.get("ghosts")),
            "no_progress_ghosts": field(o["no_progress"]["ghosts"], bn.get("ghosts")),
            "progress_counter": field(o["progress"]["counter"], bp.get("counter")),
            "no_progress_counter": field(o["no_progress"]["counter"], bn.get("counter")),
            "n_edited_length": field(o["n_edited"]["length"], nl),
            "n_edited_first_set": field(o["n_edited"]["first_set"], nf),
            "n_edited_as_progress_row": field(o["n_edited_as_progress_row"],
                                              (bn_ed or {}).get("as_other_side")
                                              if nl is not None else None),
            "p_edited_length": field(o["p_edited"]["length"], pl),
            "p_edited_first_set": field(o["p_edited"]["first_set"], pf),
            "p_edited_as_no_progress_row": field(o["p_edited_as_no_progress_row"],
                                                 (bp_ed or {}).get("as_other_side")
                                                 if pl is not None else None),
        }
        items.append(make_item("e1", p, f))
    return items


def breakdown_touched(bd: dict, rows: dict[int, dict]) -> list[int]:
    """The breakdown's touched pairs, reconstructed: verified pairs holding a b_moments moment."""
    bm = {(m["guid"], int(m["s"])) for m in (bd.get("s7_timer") or {}).get("b_moments", [])}
    return sorted(p for p, r in rows.items() if r.get("verified") is True
                  and any((m["guid"], int(m["s"])) in bm for m in r.get("moments", [])))


def compare_timer(per_moment: list[dict], per_pair: list[dict], controls: dict, bd: dict,
                  rows: dict[int, dict], moments: dict[int, list[dict]]) -> list[dict]:
    s7 = bd.get("s7_timer") or {}
    in_scope = {(m["guid"], m["s"]) for ms in moments.values() for m in ms}
    theirs = {(m["guid"], int(m["s"])): m for m in s7.get("b_moments", [])
              if (m["guid"], int(m["s"])) in in_scope}
    ours = {(m["guid"], m["s"]): m for m in per_moment}
    ctrl: dict[tuple[str, int], bool] = {}
    for x in controls["unedited"]["items"]:
        k = (x["guid"], x["s"])
        ctrl[k] = ctrl.get(k, True) and x["ok"]
    items = []
    for key in sorted(set(ours) | set(theirs)):
        if key not in theirs:
            items.append(make_item("e2_moment", list(key), None, MISSING_BREAKDOWN))
            continue
        if key not in ours:
            items.append(make_item("e2_moment", list(key), None, MISSING_MINE))
            continue
        o, b = ours[key], theirs[key]
        zl, zf = (b.get("zeroed_length"), _norm_set(b.get("zeroed_first_actions"))) \
            if b.get("zeroed_status") == "solved" else (None, None)
        f = {"counter": field(o["counter"], b.get("counter")),
             "matched": field(o["matched"], b.get("matched")),
             "row_length": field(o["row_length"], b.get("length")),
             "row_first_set": field(o["row_first_set"], _norm_set(b.get("first_actions"))),
             "control_reproduces_row": field(ctrl.get(key), b.get("control_reproduces_row")),
             "edited_length": field(o["edited"]["length"], zl),
             "edited_first_set": field(o["edited"]["first_set"], zf),
             "changed": field(o["changed"], b.get("changed") if zl is not None else None)}
        items.append(make_item("e2_moment", list(key), f))
    changed_bd = {int(x["pair"]): x for x in s7.get("b_pairs_changed", [])}
    # touched by the breakdown (E5): the pairs holding a b_moments moment, plus every pair it
    # lists as changed, so that such a pair is compared even when b_moments lacks its moments
    bd_touched = (set(breakdown_touched(bd, rows)) | set(changed_bd)) & set(moments)
    ours_p = {x["pair"]: x for x in per_pair}
    for p in sorted(set(ours_p) | bd_touched):
        if p not in bd_touched:
            items.append(make_item("e2_pair", p, None, MISSING_BREAKDOWN))
            continue
        if p not in ours_p:
            items.append(make_item("e2_pair", p, None, MISSING_MINE))
            continue
        o = ours_p[p]
        if p in changed_bd:
            b_rel, b_changed = changed_bd[p].get("zeroed_relation"), True
            b_row_rel = changed_bd[p].get("relation")
        else:   # not listed as changed: by the breakdown's account it keeps the rows' relation
            b_rel, b_changed, b_row_rel = rows[p].get("relation"), False, rows[p].get("relation")
        f = {"row_relation": field(o["row_relation"], b_row_rel),
             "edited_relation": field(o["edited_relation"], b_rel),
             "changed": field(o["changed"], b_changed)}
        items.append(make_item("e2_pair", p, f))
    # the breakdown's list of matched moments that change, against ours (in scope)
    mine_ch = None if any(m["matched"] and m["changed"] is None for m in per_moment) else sorted(
        [m["guid"], m["s"], m["edited"]["length"], m["edited"]["first_set"]]
        for m in per_moment if m["matched"] and m["changed"] is True)
    theirs_ch = sorted([x["guid"], int(x["s"]), x.get("zeroed_length"),
                        _norm_set(x.get("zeroed_first_actions"))]
                       for x in s7.get("b_matched_steps_changed", [])
                       if (x["guid"], int(x["s"])) in in_scope)
    items.append(make_item("e2_changed_list", "matched moments that change",
                           {"moments": field(mine_ch, theirs_ch)}))
    return items


def compare_totals(e1: list[dict], per_moment: list[dict], per_pair: list[dict],
                   controls: dict, threshold: int, bd: dict, rows: dict[int, dict],
                   full: bool) -> list[dict]:
    s3, s7 = bd.get("s3_hidden_difference") or {}, bd.get("s7_timer") or {}
    items = [make_item("total", "loss_threshold",
                       {"value": field(threshold, s7.get("lose_count", bd.get("lose_count")))})]
    if not full:
        return items
    swap = s3.get("log_swap") or {}
    items.append(make_item("total", "e1", {
        "pairs": field(len(e1), s3.get("pairs")),
        "no_progress_with_progress_log": field(
            sum(1 for x in e1 if x["n_edited_as_progress_row"] is True),
            swap.get("no_progress_with_progress_log")),
        "progress_with_no_progress_log": field(
            sum(1 for x in e1 if x["p_edited_as_no_progress_row"] is True),
            swap.get("progress_with_no_progress_log")),
        "both": field(sum(1 for x in e1 if x["both"] is True), swap.get("both"))}))
    t_keys = {(x["guid"], x["s"]) for x in per_moment}
    ctrl: dict[tuple[str, int], bool] = {}
    for x in controls["unedited"]["items"]:   # a T moment counts when all its pair-moments pass
        k = (x["guid"], x["s"])
        if k in t_keys:
            ctrl[k] = ctrl.get(k, True) and x["ok"]
    changed_to = Counter(x["edited_relation"] for x in per_pair if x["changed"] is True)
    items.append(make_item("total", "e2", {
        "moments_resolved": field(len(per_moment), s7.get("b_moments_resolved")),
        "control_reproduces_row": field(sum(ctrl.values()),
                                        s7.get("b_control_reproduces_row")),
        "moments_changed": field(sum(1 for x in per_moment if x["changed"] is True),
                                 s7.get("b_moments_changed")),
        "pairs_touched": field(len(per_pair), s7.get("b_pairs_touched")),
        "pairs_changed": field(sorted(x["pair"] for x in per_pair if x["changed"] is True),
                               sorted(int(x["pair"]) for x in s7.get("b_pairs_changed", []))),
        "changed_to": field(dict(sorted(changed_to.items())),
                            dict(sorted((s7.get("b_changed_to") or {}).items()))),
        "breakdown_touched_reconstructed": field(len(breakdown_touched(bd, rows)),
                                                 s7.get("b_pairs_touched"))}))
    return items


# ── Reports ───────────────────────────────────────────────────────────────────


def _write_text(path: Path, text: str) -> None:
    """Through a temporary file and ``os.replace``, so no reader sees half a file (E6)."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def write_json(path: Path, data: Any) -> None:
    _write_text(path, json.dumps(data, indent=1, sort_keys=True) + "\n")


def _solve_timing(timing: list[dict]) -> dict:
    secs = [x["seconds"] for x in timing]
    by_phase: dict[str, list[float]] = defaultdict(list)
    for x in timing:
        by_phase[x["phase"]].append(x["seconds"])
    return {"n": len(secs), "total": round(sum(secs), 3),
            "median": round(statistics.median(secs), 3) if secs else None,
            "max": max(secs) if secs else None,
            "by_phase": {k: {"n": len(v), "total": round(sum(v), 3),
                             "median": round(statistics.median(v), 3)}
                         for k, v in sorted(by_phase.items())},
            "per_solve": list(timing)}


def _fmt(a: Any) -> str:
    if a is None:
        return "unknown"
    if isinstance(a, list):
        return "+".join(str(x) for x in a) if a else "-"
    return str(a)


def _lf(x: dict) -> str:
    return (f"{_fmt(x.get('length'))} {_fmt(x.get('first_set'))}"
            if x.get("status") == "solved" else _fmt(x.get("status")))


def render_md(rep: dict) -> str:
    g, e1, e2, c, cmp_ = (rep["game"], rep["e1_log_swap"], rep["e2_timer"], rep["controls"],
                          rep["comparison"])
    verdict = "PASS" if rep["verdict"]["exit_code"] == 0 else "FAIL"
    reasons = "; ".join(rep["verdict"]["reasons"]) or (
        "Every control passes and every compared item agrees.")
    scope = "all" if rep["scope_full"] else "a subset: totals not compared"
    out = ["# Option C edits re-solved by the second implementation (G50T level 1)", ""]
    out += [(f"Decisions run `{rep['decisions_run_id']}`, definitions `{rep['definitions']}`, "
             f"search_b `{rep['search_b_definitions']}`, breakdown "
             f"`{rep['breakdown']['definitions_version']}`. Pairs selected: "
             f"{len(rep['pairs_selected'])} of {rep['verified_pairs']} verified ({scope})."), ""]
    out += [f"**Verdict: {verdict}.** {reasons}", ""]
    out += [("Units: pairs (verified rows) and moments (distinct run, s). The edited states "
             "never occurred in play; definitions E0-E6 are in the docstring of "
             "`arc/realplay/indep/edits_b.py`."), ""]
    out += [(f"Level start: d(S) = {g['start_length']}, cap = {g['cap']}. Timer: counter "
             f"`ucorwtereb`, bar `twyixucrqi` (fresh start: counter {g['fresh_counter']}, bar "
             f"at {g['fresh_bar']}, width {g['bar_width']}); loss threshold "
             f"{g['loss_threshold']} (derived on a fresh start with the game's own methods)."),
            ""]
    s1 = e1["summary"]
    out += ["## E1. Log swap (disjoint pairs)", "",
            (f"{s1['pairs']} pairs; N' (the no-progress state with the progress side's log) has "
             f"the progress row's (L, F) in {s1['n_as_progress']}; P' has the no-progress "
             f"row's in {s1['p_as_no_progress']}; both in {s1['both']}; unknown "
             f"{s1['unknown']}."), "",
            ("| pair | progress P (run s: L F, log) | no progress N (run s: L F, log) "
             "| N' | P' | N' = P | P' = N |"),
            "|---|---|---|---|---|---|---|"]
    for x in e1["pairs"]:
        P, N = x["progress"], x["no_progress"]
        out.append(f"| {x['pair']} | {P['guid'][:8]} {P['s']}: {P['length']} "
                   f"{_fmt(P['first_set'])}, {_fmt(P['log_len'])} | {N['guid'][:8]} {N['s']}: "
                   f"{N['length']} {_fmt(N['first_set'])}, {_fmt(N['log_len'])} | "
                   f"{_lf(x['n_edited'])} | {_lf(x['p_edited'])} | "
                   f"{_fmt(x['n_edited_as_progress_row'])} | "
                   f"{_fmt(x['p_edited_as_no_progress_row'])} |")
    s2 = e2["summary"]
    out += ["", "## E2. Timer reset", "",
            (f"T: {s2['moments']} moments ({s2['core']} with counter + L >= "
             f"{g['loss_threshold']}), {s2['pairs_touched']} pairs touched; "
             f"{s2['changed']} moments change L or F, {s2['pairs_changed']} pairs change "
             f"relation (to: {json.dumps(s2['changed_to'], sort_keys=True)}); unknown: "
             f"{s2['unknown']} moments, condition unknown at "
             f"{len(e2['condition_unknown'])} pair-moments."), "",
            "| run | s | counter | rows L F | edited L F | changed |",
            "|---|---|---|---|---|---|"]
    for m in e2["moments"]:
        out.append(f"| {m['guid'][:8]} | {m['s']} | {_fmt(m['counter'])} | {m['row_length']} "
                   f"{_fmt(m['row_first_set'])} | {_lf(m['edited'])} | {_fmt(m['changed'])} |")
    out += ["", "| pair | rows relation | edited relation | changed |", "|---|---|---|---|"]
    for p in e2["pairs"]:
        out.append(f"| {p['pair']} | {p['row_relation']} | {_fmt(p['edited_relation'])} | "
                   f"{_fmt(p['changed'])} |")
    u, n, sc = c["unedited"], c["noop"], c["edit_scope"]
    line1 = (f"- (1) Unedited, same code path: {u['ok']} of {u['pair_moments']} pair-moments "
             "equal search_b's row and the decisions row.")
    if u["failures"]:
        line1 += f" Failures: {json.dumps(u['failures'], sort_keys=True)}"
    line2 = (f"- (2) No-op edits: {sum(x['ok'] for x in n['items'])} of {len(n['items'])} give "
             f"the unedited answer (required per kind: "
             f"{json.dumps(n['required'], sort_keys=True)}).")
    if n["fewer_than_requested"]:
        line2 += (" Fewer states than requested: "
                  f"{json.dumps(n['fewer_than_requested'], sort_keys=True)}.")
    line3 = (f"- (3) Edit scope: {sum(x['ok'] for x in sc['items'])} of {len(sc['items'])} "
             "edits change only the intended key parts and take effect.")
    if sc["failures"]:
        line3 += f" Failures: {json.dumps(sc['failures'], sort_keys=True)}"
    out += ["", "## E4. Controls", "", line1, line2, line3, "",
            "## E5. Comparison with the breakdown", "",
            "| section | " + " | ".join(_WORST) + " |", "|---|" + "---|" * len(_WORST)]
    for sec, counts in cmp_["counts"].items():
        out.append(f"| {sec} | " + " | ".join(str(counts.get(v, 0)) for v in _WORST) + " |")
    out += ["", f"Items not agreeing: {len(cmp_['not_agreeing'])}."]
    for it in cmp_["not_agreeing"]:
        out.append(f"- {it['section']} {json.dumps(it['key'])}: {it['verdict']}")
        for name, f in it["fields"].items():
            if f["verdict"] != AGREE:
                out.append(f"  - {name}: edits_b {json.dumps(f['edits_b'], sort_keys=True)}, "
                           f"breakdown {json.dumps(f['breakdown'], sort_keys=True)} "
                           f"({f['verdict']})")
    out += ["", "## What this does not check", "",
            ("It re-solves the breakdown's edited states with a second search and compares. "
             "It does not check the breakdown's other sections or its field walk, the first "
             "implementation's search, or whether such states could occur in play. Both "
             "searches read the same game source, so a misreading of the game shared by both "
             "would not show. The edited states are behaviour tests, not states the runs had."),
            ""]
    return "\n".join(out)


def _versions() -> dict:
    return B.versions()


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(**kw: Any) -> tuple[int, dict, dict]:
    """The whole check, inside ``netguard.no_network()`` from its first input read to its
    last write; returns (exit code, report, meta). Raises ``Refusal`` (E6)."""
    with netguard.no_network() as guard:
        return _run(guard, **kw)


def _run(guard: netguard.Guard, *, run_id: str = DEFAULT_RUN_ID,
         breakdown: Path | None = None, pairs: Sequence[int] | None = None,
         out_dir: Path | None = None, allow_dirty: bool = False, overwrite: bool = False,
         time_limit: float = B.TIME_LIMIT_S, mem_limit_mb: float = B.MEM_LIMIT_MB,
         memo_cap: int = B.MEMO_CAP, noop_states: int = NOOP_STATES,
         backend: Backend | None = None, rows_path: Path | None = None,
         second_path: Path | None = None, pairs_path: Path | None = None,
         argv: Sequence[str] | None = None) -> tuple[int, dict, dict]:
    """``run``'s body; ``guard`` records blocked network attempts."""
    t_wall = time.perf_counter()
    started = _now()
    dp = default_paths(run_id)
    rows_path = rows_path or dp["rows"]
    second_path = second_path or dp["second"]
    pairs_path = pairs_path or dp["pairs"]
    breakdown = breakdown or dp["breakdown"]
    out_dir = out_dir or dp["out"]
    for name, path in (("rows", rows_path), ("search_b rows", second_path),
                       ("pair list", pairs_path), ("breakdown", breakdown)):
        if not path.exists():
            raise Refusal(f"{name} not found: {path}")
    if (out_dir / "report.json").exists() and not overwrite:
        raise Refusal(f"{out_dir / 'report.json'} exists (use --overwrite)")
    git = git_info()
    if git["git_dirty"] and not allow_dirty:
        raise Refusal(f"the tree is dirty ({git['git_dirty_paths']} paths outside "
                      f"results/{EXPERIMENT}/); commit first or pass --allow-dirty")
    bd = json.loads(breakdown.read_text(encoding="utf-8"))
    if bd.get("decisions_run_id") not in (None, run_id):
        raise Refusal(f"breakdown.json is of run {bd.get('decisions_run_id')}, not {run_id}")
    bd_meta_path = breakdown.parent / "meta.json"
    bd_meta = (json.loads(bd_meta_path.read_text(encoding="utf-8"))
               if bd_meta_path.exists() else None)
    bd_check = check_breakdown_inputs(bd_meta, run_id, {"decisions_rows": rows_path,
                                                        "second_rows": second_path,
                                                        "pairs": pairs_path})
    rows = load_rows(rows_path)
    second = second_answers(load_rows(second_path))
    pair_list = io.load_pairs(pairs_path)
    selected, verified, moments = select_pairs(rows, pair_list, pairs)
    scope_full = selected == verified
    timing: dict[str, float] = {"inputs": round(time.perf_counter() - t_wall, 3)}

    backend = backend or RealBackend(time_limit=time_limit, mem_limit_mb=mem_limit_mb,
                                     memo_cap=memo_cap)
    solves = Solves(backend, mem_limit_mb)
    t0 = time.perf_counter()
    g = backend.start()
    cap = 1 + g["start_length"]
    g["cap"] = cap
    plan = plan_log_swaps(rows, moments, cap)   # the last refusal: before any solve or write
    timing["start"] = round(time.perf_counter() - t0, 3)

    inputs = {"decisions_rows": rows_path, "search_b_rows": second_path, "pairs": pairs_path,
              "breakdown": breakdown}
    if bd_meta is not None:
        inputs["breakdown_meta"] = bd_meta_path
    inputs_sha = {k: {"path": _rel(v), "sha256": io.sha256_file(v)}
                  for k, v in sorted(inputs.items())}
    config = {"decisions_run_id": run_id, "pairs": selected, "out_dir": out_dir.as_posix(),
              "breakdown": breakdown.as_posix(), "allow_dirty": allow_dirty,
              "time_limit_s": time_limit, "mem_limit_mb": mem_limit_mb, "memo_cap": memo_cap,
              "noop_states": noop_states, "horizon": B.HORIZON}
    meta: dict[str, Any] = {
        "experiment": f"{EXPERIMENT}/{SUBDIR}", "definitions": DEFINITIONS,
        "search_b_definitions": B.DEFINITIONS, "decisions_run_id": run_id,
        "prereg_version": runmeta.prereg_version(io.REPO), **git,
        "allow_dirty": allow_dirty, "versions": _versions(),
        "code_sha256": {"edits_b.py": io.sha256_file(Path(__file__)),
                        "search_b.py": io.sha256_file(Path(B.__file__))},
        "inputs_root": "PERSISTGYM_RAW_DIR",
        "invocation": {"argv": list(argv) if argv is not None else None},
        "config": config, "config_sha256": runmeta.config_hash(config),
        "started_utc": started, "exit_reason": "running", "exit_code": None,
        "outputs": ["meta.json"]}

    def record() -> None:   # the parts of meta.json that grow during the run
        blocked_ = list(guard.blocked)
        timing["wall"] = round(time.perf_counter() - t_wall, 3)
        _, peak = B.memory_mb()
        cached = {k: {"path": k, "sha256": io.sha256_file(v)}
                  for k, v in backend.input_files().items() if v.exists()}
        meta.update(inputs_sha256={**inputs_sha, **cached},
                    network_guard={"active": True, "blocked": len(blocked_),
                                   "attempts": blocked_},
                    timing_s=dict(timing), solve_timing=_solve_timing(solves.timing),
                    solves_done=len(solves.results),
                    peak_rss_mb=None if peak is None else round(peak, 1))

    # E6: from here on the run leaves a record. An old report goes first, so that a run that
    # stops early never leaves a finished-looking directory.
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("report.json", "report.md", PARTIAL):
        (out_dir / name).unlink(missing_ok=True)
    record()
    write_json(out_dir / "meta.json", meta)
    try:
        t0 = time.perf_counter()
        wanted: dict[str, list[int]] = defaultdict(list)
        facts: dict[tuple[str, int], dict] = {}
        for ms in moments.values():
            for m in ms:
                if m["in_public_cache"]:
                    wanted[m["guid"]].append(m["s"])
                else:
                    facts[(m["guid"], m["s"])] = {"replay": "not_in_cache"}
        facts.update(backend.facts(dict(wanted)))
        timing["facts"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        e1 = run_log_swaps(plan, facts, solves)
        timing["e1"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        threshold = int(g["loss_threshold"])
        t, touched, cond_unknown = plan_timer(moments, facts, threshold)
        per_moment, per_pair = run_timer(t, touched, moments, rows, facts, threshold, solves)
        timing["e2"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        controls = run_controls(plan, t, touched, moments, facts, second, solves, noop_states,
                                g)
        timing["controls"] = round(time.perf_counter() - t0, 3)

        sel = set(selected)
        items = (compare_log_swaps(e1, bd, sel)
                 + compare_timer(per_moment, per_pair, controls, bd, rows, moments)
                 + compare_totals(e1, per_moment, per_pair, controls, threshold, bd, rows,
                                  scope_full))
        counts: dict[str, Counter] = defaultdict(Counter)
        for it in items:
            counts[it["section"]][it["verdict"]] += 1
        not_agreeing = [it for it in items if it["verdict"] != AGREE]
        unknown = sorted(k for k, r in solves.results.items() if r.get("status") != "solved")
        not_exact = sorted(f"{g_}:{s_}" for (g_, s_), f in facts.items()
                           if f.get("replay") != "exact")
        blocked = list(guard.blocked)

        reasons = []
        if not_exact:
            reasons.append(f"{len(not_exact)} moments not replayed exactly: {not_exact}")
        if unknown:
            reasons.append(f"{len(unknown)} solves not solved (unknown): {unknown}")
        if cond_unknown:
            reasons.append(f"timer condition unknown at {len(cond_unknown)} pair-moments")
        if controls["unedited"]["failures"]:
            reasons.append(f"control (1) unedited fails at "
                           f"{len(controls['unedited']['failures'])} pair-moments")
        if not controls["noop"]["ok"]:
            reasons.append("control (2) no-op fails")
        if not controls["edit_scope"]["ok"]:
            reasons.append(f"control (3) edit scope fails at "
                           f"{len(controls['edit_scope']['failures'])} edits")
        if not (g.get("start_verified") and g.get("start_copy_check_equal")):
            reasons.append("the level start's solution or copy check failed")
        if blocked:
            reasons.append(f"network guard blocked {len(blocked)} attempts")
        if not_agreeing:
            c = Counter(it["verdict"] for it in not_agreeing)
            reasons.append("comparison: " + ", ".join(f"{n} {v}"
                                                      for v, n in sorted(c.items())))
        exit_code = 0 if not reasons else 1

        report = {
            "definitions": DEFINITIONS, "search_b_definitions": B.DEFINITIONS,
            "decisions_run_id": run_id,
            "breakdown": {"definitions_version": bd.get("definitions_version"),
                          "pairs_selected": bd.get("pairs_selected"),
                          "inputs_check": bd_check},
            "inputs": inputs_sha,
            "pairs_selected": selected, "verified_pairs": len(verified),
            "scope_full": scope_full,
            "game": g,
            "e1_log_swap": {"pairs": e1, "summary": {
                "pairs": len(e1),
                "n_as_progress": sum(1 for x in e1 if x["n_edited_as_progress_row"] is True),
                "p_as_no_progress": sum(1 for x in e1
                                        if x["p_edited_as_no_progress_row"] is True),
                "both": sum(1 for x in e1 if x["both"] is True),
                "unknown": sum(1 for x in e1 if x["both"] is None)}},
            "e2_timer": {"moments": per_moment, "pairs": per_pair,
                         "condition_unknown": cond_unknown, "summary": {
                             "moments": len(per_moment),
                             "core": sum(1 for x in per_moment if x["in_core"]),
                             "pairs_touched": len(per_pair),
                             "changed": sum(1 for x in per_moment if x["changed"] is True),
                             "unknown": sum(1 for x in per_moment if x["changed"] is None),
                             "pairs_changed": sum(1 for x in per_pair if x["changed"] is True),
                             "changed_to": dict(sorted(Counter(
                                 x["edited_relation"] for x in per_pair
                                 if x["changed"] is True).items()))}},
            "controls": controls,
            "solves": dict(sorted(solves.results.items())),
            "comparison": {"items": items,
                           "counts": {k: dict(sorted(v.items()))
                                      for k, v in sorted(counts.items())},
                           "not_agreeing": not_agreeing},
            "verdict": {"exit_code": exit_code, "reasons": reasons},
        }
        md = render_md(report)
        record()
        meta.update(finished_utc=_now(), exit_reason="completed", exit_code=exit_code,
                    outputs=["report.json", "report.md", "meta.json"])
        # report.json last: it is the file the existing-report refusal looks for (E6)
        _write_text(out_dir / "report.md", md)
        write_json(out_dir / "meta.json", meta)
        write_json(out_dir / "report.json", report)
    except BaseException as e:
        meta["exit_reason"] = ("interrupted" if isinstance(e, KeyboardInterrupt)
                               else f"error: {type(e).__name__}: {e}")
        for name in ("report.json", "report.md"):
            (out_dir / name).unlink(missing_ok=True)
        write_json(out_dir / PARTIAL, dict(sorted(solves.results.items())))
        record()
        meta.update(finished_utc=_now(), exit_code=None, outputs=["meta.json", PARTIAL])
        write_json(out_dir / "meta.json", meta)
        raise
    return exit_code, report, meta


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-id", default=DEFAULT_RUN_ID, help="the decisions run id")
    ap.add_argument("--breakdown", type=Path, default=None,
                    help="breakdown.json to compare with (default: results/realplay_decisions/"
                         "breakdown/<run_id>/breakdown.json)")
    ap.add_argument("--pairs", default=None, help="restrict to these pairs, e.g. 22,48,102")
    ap.add_argument("--out-dir", type=Path, default=None, help="output directory")
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--overwrite", action="store_true", help="replace an existing report")
    ap.add_argument("--time-limit", type=float, default=B.TIME_LIMIT_S,
                    help="seconds per solve before status timeout")
    ap.add_argument("--mem-limit-mb", type=float, default=B.MEM_LIMIT_MB,
                    help="working-set limit in MB, per solve and for the whole run")
    ap.add_argument("--memo-cap", type=int, default=B.MEMO_CAP)
    ap.add_argument("--noop-states", type=int, default=NOOP_STATES,
                    help="states per no-op control (E4 (2))")
    args = ap.parse_args(argv)
    raw = list(sys.argv[1:] if argv is None else argv)
    try:
        code, rep, meta = run(run_id=args.run_id, breakdown=args.breakdown,
                              pairs=None if args.pairs is None else B.parse_pairs(args.pairs),
                              out_dir=args.out_dir, allow_dirty=args.allow_dirty,
                              overwrite=args.overwrite, time_limit=args.time_limit,
                              mem_limit_mb=args.mem_limit_mb, memo_cap=args.memo_cap,
                              noop_states=args.noop_states, argv=raw)
    except Refusal as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted: meta.json records it (exit_reason interrupted) if the run had "
              "passed its refusals; no report was written", file=sys.stderr)
        return 1
    print(json.dumps({"exit_code": code, "reasons": rep["verdict"]["reasons"],
                      "counts": rep["comparison"]["counts"], "timing_s": meta["timing_s"]},
                     sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

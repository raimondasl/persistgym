"""Guarded launcher for paid ARC runs: Gemini 3.8 Flash in the patched ARC harness, played
online through ARC's scorecard. One invocation is one run.

    uv run --env-file .env python -m arc.run_path --approved-block <block> \\
        --experiment arc_pilot --config S0 --game ft09 --seed 1 --planned-usd 15 \\
        --max-actions 50
    uv run --env-file .env python -m arc.run_path --approved-block <block> \\
        --experiment gemini_probe --acceptance-check --planned-usd 1
    uv run --env-file .env python -m arc.run_path --approved-block 10-r14-pilots \\
        --experiment arc_pilot --config S4 --game g50t-5849a774 --seed 1 --planned-usd 4.04 \\
        --max-actions 15
    uv run --env-file .env python -m arc.run_path --approved-block 10-r14 \\
        --experiment arc_g50t --config S4 --game g50t-5849a774 --seed 1 --planned-usd 38.1
    uv run --env-file .env python -m arc.run_path --approved-block 11-r16 \\
        --experiment arc_repeat --config S2 --game ft09 --seed 11 --planned-usd 120

It spends money only after every check below passes, in this order:
1. The arguments make sense (`make_plan`): a plain block name, a known profile (S0, S1, S2,
   S4), a path game (FT09, SB26, R11L, CD82; never a held-out game), truncation only for
   the pilot, the experiment's mode, the price table valid today, the frozen profile asks
   for the standard tier, and GOOGLE_API_KEY (plus ARC_API_KEY for a game) is set. Keys
   are never printed. Amendment R14 (PREREG §17.14, from docs/g50t-causal-design.md;
   `g50t_rules`) lifts the path-game and truncation refusals for its own runs only:
   experiment arc_g50t plays g50t-5849a774 under S0, S1 or S4, stops at level 1 cleared or
   at 150 actions, has its arm's guard (S0 $42.2, S1 $46.1, S4 $38.1 list) as its harness
   cost guard and planned spend, and runs under block 10-r14 only
   (`common.approval.block_pin_refusal`). Its pilots are arc_pilot runs of 15 actions on
   that game under those profiles, under block 10-r14-pilots only (which funds nothing
   else), with their arm's pilot guard (S0 $4.48, S1 $4.89, S4 $4.04 list) as harness cost
   guard and planned spend; their committed exit status is reduced to error or no error. A
   counted run without a readable scorecard.json counts as UNKNOWN (PREREG §0.3 line 2), so
   it is re-run as an error is. The seven counted runs go in the order S4, S0, S1, S1, S0, S0, S1
   (`check_g50t_files`, run again under the lock), with at most `G50T_RERUNS` D19 re-runs
   in all (one under R14, two since amendment R15, PREREG §17.15), each right after the run
   it replaces. An R7 replacement (`--r7-replaces`, amendment R7) is a counted S1 or S2 run
   with seed 201 or 202 under R7's summary budget, replacing its unit's counted run,
   which ended AGENT_ERROR by the summarizer failure (its meta.json and harness log are
   read, `check_r7_files`); its own D19 re-run is `--rerun-of` it with seed 301 or 302. A
   counted run's `--rerun-of` names a run that no run has re-run or replaced yet, and a plain
   D19 re-run of an S1 or S2 run that played under the pre-R7 budget is refused (it would
   play under R7's config without being an R7 replacement). These file checks run again
   under the lock, after steps 2-7 (`check_paid`).
   Amendment R16 (PREREG §17.16; `repeat_rules`) adds experiment arc_repeat: S1, S2 and S4
   again on FT09 and CD82 (requested without a version, as October's runs were) under the
   frozen profiles, never truncated, with D22's $120 guard and at least that planned, under
   block 11-r16 only. The run must be exactly the one arc/r16.py's `next_run` names, read
   from this checkout's files: the next in R16's order, or the one re-run of the latest run
   if an outside cause ended it. It must not start after `r16.LAST_START`
   (`check_repeat_files`, run again under the lock like the other file checks).
   arc/r16_queue.py starts these runs one after another through this launcher.
2. No other ARC run holds the ARC stream's lock (`common.paidlock`): one paid run at a time
   per stream, so one PersistGym run may go beside it (PREREG §0.3 line 15, §12). The lock
   is taken before the spend checks, so two ARC runs cannot both pass them. A run that
   could not write its costs row leaves the lock held, and the costs row of each stream's
   last paid run must be in this checkout's results/costs.csv (each checkout has its own
   ledger).
3. No hold stands (`common.hold`, PREREG §0.3 line 12, §7.7): every paid run that ended
   COST_CAP has its line `cleared_hold: <run_id>` in results/decisions.md on origin/main
   (fetched now), HEAD and the working tree.
4. The paid guard (`common.approval.require_paid_approval`): PERSISTGYM_ALLOW_PAID=1, the
   researcher's line `approved_block: <name> | experiments: <list> | max_usd: <n>` on
   origin/main (fetched now), HEAD and the working tree, the experiment listed, block spend
   + planned spend <= max_usd, and phase headroom.
5. PREREG.md frozen (`common.prereg.prereg_state`, the rule draw_games.py uses) and the
   same blob in HEAD and on origin/main (read after the guard's fetch), then the run's
   spend reservation: block and phase room counting the planned spend of a PersistGym run
   that is going, and this run's own planned spend reserved until its costs row is written
   (`common.approval.reserve_spend`). Steps 2-5 are `common.approval.require_paid_run`,
   which the PersistGym launcher (harnesses/cli.py) runs too; steps 6-8 are this
   launcher's own.
6. arc/config_freeze.json the same blob in HEAD and on origin/main, the record this run
   loaded equal to it, and its four profile hashes, patch-series SHA-256 and pin (and the
   patched commit and tree, where listed) equal to the config freeze table in that frozen
   PREREG.md's §7.1 (`arc.prereg_freeze`). A §7.1 without a filled table is a refusal.
7. arc/patches the same tree in HEAD and on origin/main, and the patch files this run
   applies exactly its committed .patch files, byte for byte: an untracked, uncommitted or
   unmerged patch cannot run, even under a merged record that names it.
8. The patched harness matches arc/config_freeze.json: the patch files' SHA-256, the patched
   commit and tree, and each resolved profile's config hash.

Then it runs arc/run_path_inner.py in the patched harness with a sanitized environment
(only the needed keys added), in a short scratch directory. An arc_repeat run whose harness
writes nothing there for `r16.STALL_S` is stopped (`StallWatch`): it ends UNKNOWN, an outside
cause, and its meta.json (`stalled`, seconds or null) and costs row say so. Its meta.json also
says how long the PC slept during the run (`slept`, seconds), since the harness's 12 h clock
runs on while it sleeps (`r16.SLEPT_S`). Whatever happens:
* if the run's `exit_reason` or `agent_exit_reason` is COST_CAP, or a game run's no-cache
  list spend passed its harness cost guard whatever its ending (the guard is checked only
  before each action, so the step that crosses it can still fail, or the process can die
  before the agent records COST_CAP), places a hold (`common.hold`) before anything else,
  while it still holds the lock and inside the accounting's guard, so a run whose
  accounting fails, or that is interrupted, still places it or keeps the lock. Pilots too,
  whose guard is their planned spend. If the hold cannot be written, the lock stays held
  with the reason, and a later reason is added to it. A lock kept with a hold that may not
  be recorded (not written, or the accounting stopped before it could rule one out) is
  marked, and stops PersistGym runs too, as the hold would
  (`common.paidlock.unrecorded_hold`);
* copies the harness files to results/raw/<experiment>/<run_id>/ (gitignored);
* appends ONE results/costs.csv row tagged `approved_block=<name>;`, with the list and
  billed estimates priced from the run's per-step usage (arc/pricing.py), records it as the
  ARC stream's last paid run and removes the run's spend reservation (a run whose
  accounting fails keeps both its lock and its reservation);
* writes results/<experiment>/<run_id>/meta.json via common.runmeta.

The costs row and meta.json record the git state read once, before the harness starts
(common/runmeta.py): no git process runs after the run's model calls.

The harness cost guard (patch 0010, ARC's no-cache list accounting) stops a run at
`--planned-usd` for pilots and probes, at D22's $120 for counted path runs and R16's repeat
runs (which therefore need `--planned-usd` >= 120), and at its arm's R14 guard for arc_g50t
runs (whose `--planned-usd` is that guard). Since list >= billed, a run's spend exceeds its
planned spend by at most one model call. Pilot outcomes stay in results/raw/ only (pilot
blinding, PREREG §11): the committed meta.json and costs.csv row of an `arc_pilot` run show
errors, tokens (no reasoning tokens), latency and cost, not how the game went.

Exit codes: 0 the run (or check) completed; 1 it ran but failed or was interrupted;
2 refused before spending.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arc import apply_patches as ap
from arc import config_hash as freeze
from arc import prereg_freeze, pricing, r16
from arc import run_path_inner as inner
from common import approval, costs, hold, paidlock, runmeta
from common.approval import MAIN, PaidCallsNotAllowed, RemoteRef

STREAM = paidlock.ARC                              # PREREG §0.3 line 15: its own lock
PATH_GAMES = ("ft09", "sb26", "r11l", "cd82")      # D14: the path (dev) games
HELD_OUT_GAMES = ("sp80", "vc33", "tn36")          # D14: never played by this launcher yet
PLAY_EXPERIMENTS = {"arc_pilot": "M0", "arc_path": "M1",   # experiment -> default milestone
                    "arc_g50t": "M1", r16.EXPERIMENT: "M1"}
ACCEPT_EXPERIMENTS = {"gemini_probe": "M0"}
BLINDED_EXPERIMENTS = frozenset({"arc_pilot"})     # PREREG §11 pilot blinding
COUNTED_RUN_COST_GUARD_USD = 120.0                 # D22: harness cost guard, list accounting
NORMAL_ENDINGS = frozenset({"GAME_WIN", "ACTION_BUDGET"})
BLINDED_ENDING = "NORMAL_ENDING_BLINDED"
BLINDED_LOG = "inner_output.log"   # a blinded run's harness output, under results/raw/ only
WITHHELD_NOTE = "pilot blinding (PREREG §11): reasoning tokens and game outcome withheld"
WORK_NAME = "paid"
INTERRUPT_GRACE_S = 120.0
STALL_POLL_S = 60.0                # how often `StallWatch` looks at the scratch folder
ARC_KEY = "ARC_API_KEY"
GAME_RE = re.compile(r"(?P<base>[a-z0-9]{4})(?:-(?P<version>[0-9a-f]{4,64}))?")
# A game run's ID as make_plan builds it: <UTC>-<profile>-<game>-s<seed>.
RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-(?P<label>S\d+)-(?P<game>[a-z0-9]{4})-s(?P<seed>\d+)")
REPLICATES = (1, 2)                                # PREREG §7.4
RERUN_SEED_OFFSET = 100                            # PREREG §7.4: a re-run of seed s is s + 100
# Amendment R7 (the researcher's decision of 2026-10-10, option B): a unit whose counted S1 or
# S2 run ended by the summarizer failure gets ONE replacement under R7's summary budget
# (patch 0018), with seed replicate + 200; its own D19 re-run has that seed + 100.
R7_CONFIGS = ("S1", "S2")
R7_SEED_OFFSET = 200
R7_SEEDS = frozenset(r + R7_SEED_OFFSET for r in REPLICATES)                  # 201, 202
R7_RERUN_SEEDS = frozenset(s + RERUN_SEED_OFFSET for s in R7_SEEDS)           # 301, 302
R7_SUMMARY_BUDGET = 65_536          # runtime.compaction.summary_max_output_tokens under R7
PRE_R7_SUMMARY_BUDGET = 8_192       # ... before R7 (patches 0007-0017)
# The harness's CompactionFailureError (benchmarking/compaction.py), in harness.log.
SUMMARIZER_FAILURE = ("Harness summary compaction failed to produce a completed, non-empty "
                      "summary")
# Amendment R14 (PREREG §17.14, from docs/g50t-causal-design.md, "Option B" and its appendix;
# numbers from results/g50t_forecast/20261129T234440Z/forecast.json): G50T's level 1 under
# S0, S1 and S4, with no new harness patch. Its own experiment; its pilots are arc_pilot runs.
G50T_EXPERIMENT = "arc_g50t"
G50T_GAME = "g50t-5849a774"
G50T_BASE = "g50t"
G50T_CONFIGS = ("S0", "S1", "S4")
# The per-run guard at ARC's no-cache list accounting: 1.2 x 151 actions at the arm's highest
# list cost per action (score_level.recommended.per_arm.<arm>.guard_list_usd, rounded as R14
# states it). For these runs it replaces D22's $120, as the harness cost guard and as the
# planned spend, so a run needs its guard of room in block 10-r14 and under the 1b cap.
G50T_GUARD_USD = {"S0": 42.2, "S1": 46.1, "S4": 38.1}
G50T_MAX_ACTIONS = 150                  # R14's stop: 150 actions ...
G50T_STOP_LEVELS = 1                    # ... or level 1 cleared (levels_completed >= 1)
# Its pilots: 15 actions, fewer than the 17 of the shortest level-1 solution option C's
# scratch probe found (its bound is not yet verified, so a pilot is not expected to clear
# level 1; if one does, the level stop ends it and its outcome stays blinded).
G50T_PILOT_ACTIONS = 15
# The pilots' guards (forecast pilots.per_arm.<arm>.guard_list_usd, rounded up to the cent;
# $13.4 in all): their harness cost guard and planned spend, under block 10-r14-pilots
# (phase 0), which funds R14's pilots only (common/approval.py PINNED_BLOCKS).
G50T_PILOT_GUARD_USD = {"S0": 4.48, "S1": 4.89, "S4": 4.04}
G50T_PILOT_BLOCK = "10-r14-pilots"
# The run order (R14): S4 first, as the check of the setup, then a balanced order of S0 and
# S1. Seeds label each arm's replicates, 1 to 3; a D19 re-run of seed s has seed s + 100.
G50T_ORDER = (("S4", 1), ("S0", 1), ("S1", 1), ("S1", 2), ("S0", 2), ("S0", 3), ("S1", 3))
# R14 change 5 held one reserve for one re-run in all. Amendment R15 (PREREG §17.15, the
# researcher's decision of 2026-12-05) allows two in all, after a machine restart killed a run.
G50T_RERUNS = 2                         # the block's re-runs in all (R15)
# Endings D19 makes final: R14 re-runs an error ending once, and D20 decides a clock ending.
FINAL_ENDINGS = frozenset({"GAME_WIN", "ACTION_BUDGET", "COST_CAP"})
# R14's pilots: their committed exit status is reduced to error or no error (PREREG §11).
PILOT_NO_ERROR = "NO_ERROR_BLINDED"
PILOT_ERROR = "ERROR_BLINDED"
PILOT_NO_ERROR_ENDINGS = FINAL_ENDINGS
# Experiments whose run order is read from results/<experiment>/: `execute` makes the run's
# folder before the run starts, so a run that is never accounted for leaves it behind without
# meta.json, which stops the block until someone looks (`check_g50t_files`, `r16.next_run`).
ORDERED_EXPERIMENTS = frozenset({G50T_EXPERIMENT, r16.EXPERIMENT})
RESULTS = runmeta.REPO_ROOT / "results"
PREREG_GIT_PATH = "PREREG.md"
FREEZE_GIT_PATH = "arc/config_freeze.json"       # freeze.FREEZE_PATH, as git names it
PATCHES_GIT_PATH = "arc/patches"                 # ap.PATCH_DIR, as git names it


class Refused(RuntimeError):
    pass


@dataclass(frozen=True)
class Paths:
    """Where the launcher reads and writes; tests point these at temporary copies."""
    repo: Path = runmeta.REPO_ROOT
    costs: Path = costs.COSTS_CSV
    results: Path = RESULTS
    raw: Path = RESULTS / "raw"
    freeze: Path = freeze.FREEZE_PATH
    lock: Path | None = None             # default: the git common directory
    remote: RemoteRef = MAIN


@dataclass(frozen=True)
class Plan:
    experiment: str
    approved_block: str
    planned_usd: float
    milestone: str
    run_id: str
    labels: tuple[str, ...]              # profiles: one for a game run, 1-4 for the check
    acceptance: bool
    game: str | None = None
    seed: int | None = None
    rerun_of: str | None = None
    r7_replaces: str | None = None       # amendment R7: the counted run this one replaces
    max_actions: int | None = None
    after_summary_turns: int | None = None
    stop_at_levels_completed: int | None = None   # R14: stop once this many levels are done
    cost_cap_usd: float = 0.0            # the harness guard (list accounting)
    model: str = ""
    key_names: tuple[str, ...] = ()
    profiles: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    @property
    def blinded(self) -> bool:
        return self.experiment in BLINDED_EXPERIMENTS

    @property
    def g50t(self) -> bool:
        """An R14 run on G50T: a counted arc_g50t run or one of its pilots."""
        base = (GAME_RE.fullmatch(self.game or "") or {"base": None})["base"]
        return not self.acceptance and base == G50T_BASE

    @property
    def cell(self) -> str:
        return "+".join(self.labels)

    def describe(self) -> str:
        if self.acceptance:
            return f"{self.experiment}: acceptance check of {self.cell}"
        return f"{self.experiment}: {self.cell} on {self.game}, seed {self.seed}"


@dataclass(frozen=True)
class Harness:
    worktree: Path
    commit: str
    tree: str
    series_sha256: str


# ── Arguments and plan ─────────────────────────────────────────────────


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--approved-block", required=True,
                   help="the researcher-approved block (its approval line lists the experiment)")
    p.add_argument("--experiment", required=True,
                   choices=sorted({*PLAY_EXPERIMENTS, *ACCEPT_EXPERIMENTS}))
    p.add_argument("--planned-usd", required=True, type=float,
                   help="planned spend of this run in USD; the run stops near it")
    p.add_argument("--acceptance-check", action="store_true",
                   help="one minimal request per profile, no game (experiment gemini_probe)")
    p.add_argument("--config", help="profile label for a game run: S0, S1, S2 or S4")
    p.add_argument("--configs", default=",".join(freeze.PROFILES),
                   help="profiles for --acceptance-check (default: all four)")
    p.add_argument("--game", help="path game, e.g. ft09 or ft09-<version>; g50t-5849a774 for "
                                  "arc_g50t and its pilots (amendment R14); ft09 or cd82 for "
                                  "arc_repeat (amendment R16)")
    p.add_argument("--seed", type=int, help="replicate label (not sent to the model)")
    p.add_argument("--rerun-of", help="run_id this run re-runs (PREREG §7.5)")
    p.add_argument("--r7-replaces", metavar="RUN_ID",
                   help="arc_path S1 or S2 with seed 201 or 202 only: the unit's counted run, "
                        "ended by the summarizer failure, that this R7 replacement replaces")
    p.add_argument("--max-actions", type=int,
                   help="arc_pilot only: stop after N actions (15 on G50T); arc_g50t runs "
                        "stop at 150 and accept only that value")
    p.add_argument("--after-summary-turns", type=int,
                   help="arc_pilot only: stop M turns after the first harness summary")
    p.add_argument("--milestone", help="costs.csv milestone (default by experiment)")
    p.add_argument("--keep-worktree", action="store_true",
                   help="keep the patched harness in arc/.work/paid")
    return p.parse_args(argv)


def _label(value: str) -> str:
    label = value.strip().upper()
    if label not in freeze.PROFILES:
        raise Refused(f"unknown profile {value!r}; use one of {', '.join(freeze.PROFILES)}")
    return label


def make_plan(args: argparse.Namespace, record: Mapping[str, Any], *,
              today: date | None = None, environ: Mapping[str, str] | None = None,
              now: datetime | None = None) -> Plan:
    """Check the arguments against the rules above; no network, no spend."""
    environ = os.environ if environ is None else environ
    today = today or datetime.now(UTC).date()
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    exp = args.experiment
    # Exactly a block name: the guard strips whitespace before it looks up the approval,
    # but the costs row is tagged with this string, so " 1-pilots" would pass the guard
    # and then be missing from the block's spend.
    if not approval.NAME_RE.fullmatch(args.approved_block):
        raise Refused(f"--approved-block {args.approved_block!r} is not a block name "
                      "([A-Za-z0-9._-]+, no spaces)")
    if not (math.isfinite(args.planned_usd) and args.planned_usd > 0):
        raise Refused("--planned-usd must be a positive, finite number of dollars")
    truncating = args.max_actions is not None or args.after_summary_turns is not None
    max_actions, stop_levels = args.max_actions, None    # R14 sets its own stops below
    g50t = False                                         # an R14 run or pilot on G50T
    if args.acceptance_check != (exp in ACCEPT_EXPERIMENTS):
        raise Refused("--acceptance-check goes with --experiment gemini_probe, and "
                      "gemini_probe only with --acceptance-check")
    if args.acceptance_check:
        if (args.config or args.game or args.seed is not None or truncating or args.rerun_of
                or args.r7_replaces):
            raise Refused("--acceptance-check plays no game: drop --config, --game, --seed, "
                          "--rerun-of, --r7-replaces and the truncation options")
        labels = tuple(dict.fromkeys(_label(x) for x in args.configs.split(",") if x.strip()))
        if not labels:
            raise Refused("--configs names no profile")
        run_id = f"{stamp}-accept"
        cap = args.planned_usd
        game = seed = None
    else:
        if not args.config or not args.game or args.seed is None:
            raise Refused("a game run needs --config, --game and --seed")
        labels = (_label(args.config),)
        m = GAME_RE.fullmatch(args.game.strip().lower())
        if m is None:
            raise Refused(f"--game {args.game!r} is not a game ID like ft09 or ft09-<version>")
        game = m.group(0)
        g50t = exp == G50T_EXPERIMENT or (exp == "arc_pilot" and m["base"] == G50T_BASE)
        if g50t:
            g50t_rules(args, label=labels[0], game=game)
        elif exp == r16.EXPERIMENT:
            repeat_rules(args, label=labels[0], game=game)
        elif m["base"] not in PATH_GAMES:
            held = m["base"] in HELD_OUT_GAMES
            raise Refused(f"{m['base']} is {'a held-out game' if held else 'not a path game'}; "
                          f"{exp} runs only on {', '.join(PATH_GAMES)} (D14; no pilot on a "
                          "held-out game)")
        if args.seed < 0:
            raise Refused("--seed must be >= 0")
        seed = args.seed
        for name, value in (("--max-actions", args.max_actions),
                            ("--after-summary-turns", args.after_summary_turns)):
            if value is not None and value < 1:
                raise Refused(f"{name} must be >= 1")
        if exp == G50T_EXPERIMENT:
            # R14 lifts the refusal of a truncated counted run for these runs only: they stop
            # at level 1 cleared or at 150 actions, and at their arm's guard, not D22's $120.
            cap = G50T_GUARD_USD[labels[0]]
            max_actions, stop_levels = G50T_MAX_ACTIONS, G50T_STOP_LEVELS
        elif g50t:                       # R14's pilot: 15 actions, with the level stop too
            cap = G50T_PILOT_GUARD_USD[labels[0]]
            stop_levels = G50T_STOP_LEVELS
        elif exp == r16.EXPERIMENT:      # R16: D22's guard, as for a counted path run
            cap = COUNTED_RUN_COST_GUARD_USD
        elif exp == "arc_path":
            if truncating:
                raise Refused("counted arc_path runs are never truncated; --max-actions and "
                              "--after-summary-turns are for the arc_pilot experiment")
            if args.planned_usd < COUNTED_RUN_COST_GUARD_USD:
                raise Refused(f"a counted run can spend up to the D22 cost guard of "
                              f"${COUNTED_RUN_COST_GUARD_USD:.0f} (list), so --planned-usd "
                              f"must be at least that")
            cap = COUNTED_RUN_COST_GUARD_USD
        else:
            if args.after_summary_turns is not None and args.max_actions is None:
                raise Refused("--after-summary-turns needs --max-actions as a hard limit")
            cap = args.planned_usd
        run_id = f"{stamp}-{labels[0]}-{m['base']}-s{seed}"
    pinned = approval.block_pin_refusal(args.approved_block, exp)
    if pinned is not None:
        raise Refused(pinned)
    # R14's pilots run under their own block only, and that block funds nothing else. The
    # paid guard pins the block to arc_pilot; the game is checked here.
    pilot_block = args.approved_block == G50T_PILOT_BLOCK
    if g50t and exp != G50T_EXPERIMENT and not pilot_block:
        raise Refused(f"R14's pilots on G50T run under block {G50T_PILOT_BLOCK} only "
                      f"(amendment R14), not under block {args.approved_block!r}")
    if pilot_block and not (g50t and exp != G50T_EXPERIMENT):
        raise Refused(f"block {G50T_PILOT_BLOCK} funds R14's pilots on {G50T_GAME} only "
                      f"(amendment R14), not this {exp} run")
    if args.rerun_of is not None:
        try:
            plain_name(args.rerun_of)
        except Refused:
            raise Refused("--rerun-of must be a run_id") from None
    if args.r7_replaces is not None:
        try:
            plain_name(args.r7_replaces)
        except Refused:
            raise Refused("--r7-replaces must be a run_id") from None
    profiles = record.get("profiles") or {}
    missing = [lb for lb in labels if lb not in profiles]
    if missing:
        raise Refused(f"the freeze record has no profile {missing}")
    if not args.acceptance_check:
        r7_rules(args, label=labels[0], game=game, seed=seed, profile=profiles[labels[0]])
    models = {profiles[lb]["config"]["request"]["model"] for lb in labels}
    if len(models) != 1:
        raise Refused(f"the profiles request different models: {sorted(models)}")
    (model,) = models
    key_names = []
    for lb in labels:
        cfg = profiles[lb]["config"]
        tier = cfg["request"].get("service_tier")
        if tier != pricing.TIER:
            raise Refused(f"{lb} requests service tier {tier!r}, not {pricing.TIER!r} (D21)")
        try:
            price = pricing.price_for(model, tier, on=today)
        except pricing.PriceError as e:
            raise Refused(str(e)) from None
        if (cfg.get("pricing") or {}) != {"input": price.input, "output": price.output}:
            raise Refused(f"{lb}'s configured pricing {cfg.get('pricing')} differs from "
                          f"arc/pricing.py ({price.input}/{price.output})")
        key_names.append(cfg["client"].get("api_key_env", "GOOGLE_API_KEY"))
    if not args.acceptance_check:
        key_names.append(ARC_KEY)
    key_names = list(dict.fromkeys(key_names))
    unset = [k for k in key_names if not (environ.get(k) or "").strip()]
    if unset:
        raise Refused(f"{', '.join(unset)} not set; run with `uv run --env-file .env ...`")
    milestone = args.milestone or {**PLAY_EXPERIMENTS, **ACCEPT_EXPERIMENTS}[exp]
    return Plan(experiment=exp, approved_block=args.approved_block,
                planned_usd=float(args.planned_usd), milestone=milestone, run_id=run_id,
                labels=labels, acceptance=args.acceptance_check, game=game, seed=seed,
                rerun_of=args.rerun_of, r7_replaces=args.r7_replaces,
                max_actions=max_actions, after_summary_turns=args.after_summary_turns,
                stop_at_levels_completed=stop_levels,
                cost_cap_usd=cap, model=model,
                key_names=tuple(key_names), profiles={lb: profiles[lb] for lb in labels})


def plain_name(name: str) -> str:
    """`name` must be one plain path component (it becomes a folder name)."""
    if (not name or name in (".", "..") or name != name.strip()
            or any(ch in name for ch in '/\\:\0')):
        raise Refused(f"{name!r} is not a plain folder name")
    return name


# ── Amendment R7: the replacement of a run ended by the summarizer failure ──


def run_id_parts(run_id: str | None) -> tuple[str, str, int] | None:
    """(profile, game, seed) of a game run's ID as `make_plan` builds it, else None."""
    m = RUN_ID_RE.fullmatch(run_id or "")
    return None if m is None else (m["label"], m["game"], int(m["seed"]))


def _summary_budget(config: Any) -> Any:
    """runtime.compaction.summary_max_output_tokens of a profile's config, or None."""
    runtime = config.get("runtime") if isinstance(config, dict) else None
    compaction = runtime.get("compaction") if isinstance(runtime, dict) else None
    return compaction.get("summary_max_output_tokens") if isinstance(compaction, dict) else None


def r7_rules(args: argparse.Namespace, *, label: str, game: str, seed: int,
             profile: Mapping[str, Any]) -> None:
    """The argument rules of amendment R7 for a game run (no I/O). An R7 replacement
    (`--r7-replaces`) is a counted (arc_path) S1 or S2 run with seed replicate + 200 (201,
    202), never also a re-run; the run it names is a run of the same profile and game with
    seed replicate or replicate + 100 (the unit's counted run: an original or its D19 re-run);
    and the frozen profile has R7's summary budget. Seeds 201 and 202 of arc_path are only for
    R7 replacements. An R7 replacement's own D19 re-run has seed 301 or 302 and `--rerun-of`
    that replacement; nothing re-runs it ("there is no further run")."""
    base = (GAME_RE.fullmatch(game) or {"base": game})["base"]
    replaced = args.r7_replaces
    if replaced is not None:
        if args.rerun_of is not None:
            raise Refused("--r7-replaces and --rerun-of do not go together: an R7 replacement "
                          "replaces a counted run (--r7-replaces, seed 201 or 202), and its "
                          "own D19 re-run is --rerun-of <the replacement> with seed 301 or 302")
        if args.experiment != "arc_path":
            raise Refused("--r7-replaces is for counted arc_path runs only (amendment R7)")
        if label not in R7_CONFIGS:
            raise Refused(f"--r7-replaces is for S1 and S2 only, whose summary budget R7 "
                          f"raised; not {label}")
        if seed not in R7_SEEDS:
            raise Refused(f"an R7 replacement of replicate r has seed r + {R7_SEED_OFFSET} "
                          f"({' or '.join(map(str, sorted(R7_SEEDS)))}), not {seed}")
        replicate = seed - R7_SEED_OFFSET
        allowed = (replicate, replicate + RERUN_SEED_OFFSET)
        parts = run_id_parts(replaced)
        if parts is None or parts[:2] != (label, base) or parts[2] not in allowed:
            raise Refused(f"--r7-replaces {replaced} is not a run of this unit: an R7 "
                          f"replacement of {label} on {base}, replicate {replicate}, replaces "
                          f"the unit's counted run, a run ID ending -{label}-{base}-s{allowed[0]} "
                          f"(the original) or -s{allowed[1]} (its D19 re-run)")
        budget = _summary_budget(profile.get("config"))
        if budget != R7_SUMMARY_BUDGET:
            raise Refused(f"{label}'s frozen profile has summary_max_output_tokens {budget}, "
                          f"not R7's {R7_SUMMARY_BUDGET}: an R7 replacement runs only once "
                          f"patch 0018 and its freeze record are merged and in PREREG §7.1")
    elif args.experiment == "arc_path" and seed in R7_SEEDS:
        raise Refused(f"seed {seed} labels an R7 replacement: add --r7-replaces <the counted "
                      f"run it replaces>")
    if args.experiment != "arc_path":
        return
    target = run_id_parts(args.rerun_of)
    if target is not None and target[2] in R7_RERUN_SEEDS:
        raise Refused(f"--rerun-of {args.rerun_of} is the D19 re-run of an R7 replacement; "
                      f"there is no further run (amendment R7)")
    reruns_r7 = target is not None and target[2] in R7_SEEDS
    if (seed in R7_RERUN_SEEDS or reruns_r7) and not (
            reruns_r7 and target[:2] == (label, base)
            and seed == target[2] + RERUN_SEED_OFFSET):
        raise Refused(f"seed {seed} with --rerun-of {args.rerun_of}: the D19 re-run of an R7 "
                      f"replacement (seed 201 or 202) has that seed + {RERUN_SEED_OFFSET} and "
                      f"--rerun-of that replacement, of the same profile and game")


# ── Amendment R14: G50T's level 1 ─────────────────────────────────────


def g50t_rules(args: argparse.Namespace, *, label: str, game: str) -> None:
    """The argument rules of amendment R14 (PREREG §17.14) for a game run on G50T, the one
    game outside D14's path games that R14 lifts the path-game refusal for (no I/O):
    * the game is exactly g50t-5849a774, and the profile S0, S1 or S4, whose frozen payloads
      R14 plays unchanged (no new harness patch);
    * an R14 pilot (arc_pilot) plays 15 actions (`--max-actions 15`, no
      `--after-summary-turns`), under arc_pilot's blinding, is no re-run or R7 replacement,
      and has `--planned-usd` equal to its arm's pilot guard, which is also its harness cost
      guard (`make_plan` keeps it to block 10-r14-pilots);
    * a counted run (arc_g50t) has its arm's replicate seed in R14's order (S4: 1; S0 and S1:
      1 to 3), or that seed + 100 with `--rerun-of` a run of the same arm and replicate (a D19
      re-run); no `--after-summary-turns`, and `--max-actions` only as its own stop of 150;
      and `--planned-usd` equal to its arm's guard, which is also its harness cost guard."""
    exp = args.experiment
    if game != G50T_GAME:
        raise Refused(f"--game {game}: on G50T, {exp} plays {G50T_GAME} only (amendment R14)")
    if label not in G50T_CONFIGS:
        raise Refused(f"{exp} on G50T plays {', '.join(G50T_CONFIGS)} only (amendment R14), "
                      f"not {label}")
    if exp != G50T_EXPERIMENT:
        if args.max_actions != G50T_PILOT_ACTIONS or args.after_summary_turns is not None:
            raise Refused(f"R14's pilots on G50T play {G50T_PILOT_ACTIONS} actions: "
                          f"--max-actions {G50T_PILOT_ACTIONS} and no --after-summary-turns")
        if args.rerun_of is not None or args.r7_replaces is not None:
            raise Refused("R14's pilots on G50T are never re-runs or R7 replacements: drop "
                          "--rerun-of and --r7-replaces")
        guard = G50T_PILOT_GUARD_USD[label]
        if not math.isclose(args.planned_usd, guard, rel_tol=0, abs_tol=1e-9):
            raise Refused(f"R14's {label} pilot plans its pilot guard, ${guard} (list): its "
                          f"harness cost guard and its planned spend (amendment R14), so "
                          f"--planned-usd {guard}")
        return
    if args.after_summary_turns is not None or args.max_actions not in (None, G50T_MAX_ACTIONS):
        raise Refused(f"{G50T_EXPERIMENT} runs stop at level 1 cleared or at "
                      f"{G50T_MAX_ACTIONS} actions (amendment R14): no --after-summary-turns, "
                      f"and --max-actions only as {G50T_MAX_ACTIONS}")
    seeds = sorted(s for lb, s in G50T_ORDER if lb == label)
    if args.rerun_of is None:
        if args.seed not in seeds:
            raise Refused(f"{G50T_EXPERIMENT} {label} runs have seed "
                          f"{' or '.join(map(str, seeds))} (R14's order), not {args.seed}; a "
                          f"D19 re-run has seed s + {RERUN_SEED_OFFSET} and --rerun-of")
    else:
        parts = run_id_parts(args.rerun_of)
        replicate = args.seed - RERUN_SEED_OFFSET
        if replicate not in seeds or parts != (label, G50T_BASE, replicate):
            raise Refused(f"--rerun-of {args.rerun_of} with seed {args.seed}: the D19 re-run "
                          f"of {G50T_EXPERIMENT} {label} seed s has seed s + "
                          f"{RERUN_SEED_OFFSET} and --rerun-of that run, a run ID ending "
                          f"-{label}-{G50T_BASE}-s<s> (s one of {', '.join(map(str, seeds))})")
    guard = G50T_GUARD_USD[label]
    if not math.isclose(args.planned_usd, guard, rel_tol=0, abs_tol=1e-9):
        raise Refused(f"a {G50T_EXPERIMENT} {label} run plans its arm's guard, ${guard} (list): "
                      f"its harness cost guard and its planned spend (amendment R14), so "
                      f"--planned-usd {guard}")


def scorecard_problem(run_dir: Path) -> str | None:
    """Why the scorecard.json in `run_dir` cannot be read, or None: the rule of
    analysis/r14.py (`load_run`, `level1`), which this calls, so the launcher and R14's
    analysis agree on which runs are UNKNOWN. A scorecard of another game raises Refused."""
    from analysis import r14

    path = run_dir / "scorecard.json"
    if not path.is_file():
        return "no scorecard.json"
    try:
        card = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return f"scorecard.json is not readable JSON ({type(e).__name__})"
    if not isinstance(card, dict):
        return "scorecard.json is not a JSON object"
    try:
        return r14.level1(card)[2]
    except r14.Refusal as e:
        raise Refused(f"{path}: {e}: stop and ask the researcher") from None


def _ending(meta: Mapping[str, Any], run_dir: Path | None = None) -> str:
    """The ending R14's re-run rule reads: `agent_exit_reason`, UNKNOWN if missing (D19,
    PREREG §0.3 line 1). A run that ended GAME_WIN, ACTION_BUDGET or TIME_BUDGET but whose
    scorecard.json in `run_dir` cannot be read (`scorecard_problem`) is UNKNOWN too, re-run
    once (§0.3 line 2, §7.5). A guard stop (COST_CAP in either exit field, as analysis/r14.py
    reads it) stays final: R14 never re-runs one automatically, and its hold stops the block."""
    agent = str(meta.get("agent_exit_reason") or "UNKNOWN")
    if hold.COST_CAP in (meta.get("exit_reason"), agent):
        return hold.COST_CAP
    if (run_dir is not None and agent in (FINAL_ENDINGS | {"TIME_BUDGET"})
            and scorecard_problem(run_dir) is not None):
        return "UNKNOWN"
    return agent


def check_g50t_files(plan: Plan, paths: Paths) -> None:
    """R14's order and re-run rule on this checkout's results/arc_g50t/ (each run's meta.json,
    read in run-ID order, which is start-time order), for counted arc_g50t runs. `main` runs it
    before the lock and again under it, after `check_paid`, so a run that landed in between is
    seen. Raises Refused.

    * The runs that are not re-runs (seed below 100) are a start of R14's order, S4, S0, S1,
      S1, S0, S0, S1 with seeds as `G50T_ORDER` gives them, and this run is the next one. After
      the seventh, no further run starts (a new dated amendment is needed).
    * A run that ended in an error (API_ERROR, AGENT_ERROR, SCORECARD_CLOSED or UNKNOWN, an
      unreadable scorecard included, `_ending`; a re-run that errors is counted as is) is
      re-run once (D19) before the next run starts,
      right after it (PREREG §0.3 line 16). The block allows `G50T_RERUNS` re-runs in all (one
      under R14, two since amendment R15): once they are used, a further run that needs one
      stops the block until the researcher decides.
    * A re-run (`--rerun-of T`) names the latest run, T, which ended in an error or on the
      clock (TIME_BUDGET: re-run only in a provider-latency incident, D20, which the operator
      checks), not GAME_WIN, ACTION_BUDGET or COST_CAP, which D19 makes final (a guard stop is
      not re-run). T is not itself a re-run and has no re-run yet (D19 re-runs a run once),
      and fewer than `G50T_RERUNS` runs have been re-run.
    * Every folder there holds its run's meta.json (a JSON object whose `run_id` is the
      folder's name), and every arc_g50t row of this checkout's costs.csv has its run's
      folder: a run the launcher could not account for, or a stray folder or row, stops the
      block until the researcher looks, rather than being left out of the order. `execute`
      creates the run's folder before the run starts, so a run whose accounting fails leaves
      a folder without meta.json behind."""
    if plan.acceptance or plan.experiment != G50T_EXPERIMENT:
        return
    folder = paths.results / plan.experiment
    runs, unreadable = [], []
    for run_dir in sorted(p for p in folder.glob("*") if p.is_dir()):
        meta = _run_meta(paths, plan.experiment, run_dir.name)
        if meta is None:
            unreadable.append(run_dir.name)
        else:
            runs.append(meta)
    if unreadable:
        raise Refused(f"{folder} has run folders without a readable meta.json of that run "
                      f"({', '.join(unreadable)}), so R14's order cannot be read: stop and ask "
                      f"the researcher")
    try:
        rows = costs.read_rows(paths.costs)
    except (OSError, ValueError) as e:
        raise Refused(f"cannot read {paths.costs} for R14's runs: {e}") from None
    known = {m["run_id"] for m in runs}
    lost = sorted({str(r.get("run_id") or "") for r in rows
                   if r.get("experiment") == G50T_EXPERIMENT} - known)
    if lost:
        raise Refused(f"{paths.costs} has {G50T_EXPERIMENT} rows of runs with no folder in "
                      f"{folder} ({', '.join(repr(x) for x in lost)}), so R14's order cannot "
                      f"be read: stop and ask the researcher")
    runs.sort(key=lambda m: m["run_id"])
    ending = {m["run_id"]: _ending(m, folder / m["run_id"]) for m in runs}
    (label,) = plan.labels
    reruns = [m["run_id"] for m in runs if m.get("rerun_of")]
    latest = runs[-1] if runs else None
    order = ", ".join(f"{lb} seed {s}" for lb, s in G50T_ORDER)
    if plan.rerun_of is None:
        done = [(str(m.get("cell_or_config")), (m.get("seeds") or {}).get("replicate_seed"))
                for m in runs if not m.get("rerun_of")]
        if done != list(G50T_ORDER[:len(done)]):
            raise Refused(f"{folder} holds the runs {done}, which are not a start of R14's order "
                          f"({order}): stop and ask the researcher")
        # An errored latest run comes first, so an errored seventh run points to its re-run
        # or to the stop rule, not to the end of the order.
        last = None if latest is None else ending[latest["run_id"]]
        if latest is not None and not latest.get("rerun_of") and last not in (
                FINAL_ENDINGS | {"TIME_BUDGET"}):
            if len(reruns) < G50T_RERUNS:
                raise Refused(f"the latest run, {latest['run_id']}, ended {last}: "
                              f"its D19 re-run comes next, right after it (--rerun-of "
                              f"{latest['run_id']} --seed "
                              f"{((latest.get('seeds') or {}).get('replicate_seed') or 0) + 100})")
            raise Refused(f"the latest run, {latest['run_id']}, ended {last} and "
                          f"needs a re-run, but {_reruns_used(reruns)}: a further re-run "
                          f"stops the block until the researcher decides (amendments R14 "
                          f"and R15)")
        if len(done) >= len(G50T_ORDER):
            raise Refused(f"R14's {len(G50T_ORDER)} runs are done ({folder}): no further paid "
                          f"run is made without a new dated amendment")
        wanted = G50T_ORDER[len(done)]
        if (label, plan.seed) != wanted:
            raise Refused(f"the next run in R14's order ({order}) is {wanted[0]} seed "
                          f"{wanted[1]}, not {label} seed {plan.seed}")
        return
    target = next((m for m in runs if m["run_id"] == plan.rerun_of), None)
    if target is None:
        raise Refused(f"--rerun-of {plan.rerun_of}: no meta.json of that run in {folder}")
    if target.get("rerun_of"):
        raise Refused(f"--rerun-of {plan.rerun_of}: it is itself the D19 re-run of "
                      f"{target['rerun_of']}, and D19 never re-runs a re-run")
    taken = [m["run_id"] for m in runs if m.get("rerun_of") == plan.rerun_of]
    if taken:
        raise Refused(f"--rerun-of {plan.rerun_of}: it was re-run already by "
                      f"{', '.join(taken)}, and D19 re-runs a run once")
    if latest is not target:
        raise Refused(f"--rerun-of {plan.rerun_of}: a D19 re-run starts right after the run it "
                      f"replaces (PREREG §0.3 line 16), and the latest run is "
                      f"{latest['run_id'] if latest else None}")
    if (str(target.get("cell_or_config")), target.get("experiment")) != (label, plan.experiment):
        raise Refused(f"--rerun-of {plan.rerun_of}: it is {target.get('experiment')} "
                      f"{target.get('cell_or_config')}, not {plan.experiment} {label}")
    if ending[target["run_id"]] in FINAL_ENDINGS:
        raise Refused(f"--rerun-of {plan.rerun_of}: it ended {ending[target['run_id']]}, which "
                      f"D19 makes final (a guard stop is not re-run; amendment R14)")
    # Last, so that a re-run the rules above refuse anyway is not told the block stopped.
    if len(reruns) >= G50T_RERUNS:
        raise Refused(f"--rerun-of {plan.rerun_of}: {_reruns_used(reruns)}. A further re-run "
                      f"stops the block until the researcher decides (amendments R14 and R15)")


def _reruns_used(reruns: Sequence[str]) -> str:
    """The refusal's words for R14's re-runs, all used."""
    return (f"the block's {G50T_RERUNS} re-runs in all (amendment R15) were used by "
            f"{', '.join(reruns)}")


# ── Amendment R16: S1, S2 and S4 again on FT09 and CD82 ───────────────


def repeat_rules(args: argparse.Namespace, *, label: str, game: str) -> None:
    """The argument rules of amendment R16 (PREREG §17.16) for an arc_repeat run (no I/O;
    the design is arc/r16.py's):
    * the game is one of `r16.GAMES`, without a version, as October's runs were requested,
      and the profile one of `r16.ARMS`, whose frozen payloads play unchanged;
    * the run is never truncated, and never an R7 replacement;
    * `--planned-usd` is at least D22's $120, which is its harness cost guard;
    * the seed is one of the game's seeds in `r16.ORDER`, or that seed + 100 with
      `--rerun-of` a run of the same game, profile and seed."""
    exp = args.experiment
    if game not in r16.GAMES:
        raise Refused(f"--game {game}: {exp} plays {' or '.join(r16.GAMES)} only, without a "
                      f"version, as October's runs were requested (amendment R16)")
    if label not in r16.ARMS:
        raise Refused(f"{exp} plays {', '.join(r16.ARMS)} only (amendment R16), not {label}")
    if args.max_actions is not None or args.after_summary_turns is not None:
        raise Refused(f"{exp} runs are never truncated (amendment R16): drop --max-actions and "
                      f"--after-summary-turns")
    if args.r7_replaces is not None:
        raise Refused(f"--r7-replaces is for counted arc_path runs only (amendment R7), not "
                      f"{exp}: a run that an outside cause ended is re-run with --rerun-of")
    if args.planned_usd < COUNTED_RUN_COST_GUARD_USD:
        raise Refused(f"an {exp} run can spend up to the D22 cost guard of "
                      f"${COUNTED_RUN_COST_GUARD_USD:.0f} (list), so --planned-usd must be at "
                      f"least that")
    seeds = sorted(s for g, arm, s in r16.ORDER if (g, arm) == (game, label))
    known = " or ".join(map(str, seeds))
    if args.rerun_of is None:
        if args.seed not in seeds:
            raise Refused(f"{exp} {label} runs on {game} have seed {known} (R16's order), not "
                          f"{args.seed}. A re-run has seed s + {r16.RERUN_SEED_OFFSET} and "
                          f"--rerun-of")
        return
    original = args.seed - r16.RERUN_SEED_OFFSET
    if original not in seeds or run_id_parts(args.rerun_of) != (label, game, original):
        raise Refused(f"--rerun-of {args.rerun_of} with seed {args.seed}: the re-run of {exp} "
                      f"{label} on {game}, seed s, has seed s + {r16.RERUN_SEED_OFFSET} and "
                      f"--rerun-of that run, a run ID ending -{label}-{game}-s<s> (s one of "
                      f"{', '.join(map(str, seeds))}). A re-run is never re-run")


def run_start(run_id: str) -> datetime:
    """The UTC time in a run's ID (`make_plan`): when its launcher made its plan."""
    return datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)


def check_repeat_files(plan: Plan, paths: Paths) -> None:
    """R16's order, its re-run rule and its last start time, for arc_repeat runs. `main` runs
    it before the lock and again under it, after `check_paid`, so a run that landed in between
    is seen. Raises Refused.

    * The run's start, the time in its run ID, is not after `r16.LAST_START`. (Not the time
      now: arc/account_killed.py asks this later about a run that started in time.)
    * The run is exactly the one `r16.next_run` names from this checkout's
      results/arc_repeat/, results/raw/arc_repeat/ (the harness log of a run that ended
      AGENT_ERROR) and costs.csv: the next in R16's order, or the one re-run of the latest
      run if an outside cause ended it. A launch that got no reply from the model is not a
      run (`r16.no_reply`), so the same run is accepted again after it.
    * Where those files do not say what comes next (`r16.Stop`: a run folder without its
      meta.json, a costs row without its folder, runs out of order), no run starts until the
      researcher has looked."""
    if plan.acceptance or plan.experiment != r16.EXPERIMENT:
        return
    started = run_start(plan.run_id)
    if started > r16.LAST_START:
        raise Refused(f"no {plan.experiment} run starts after {r16.LAST_START:%Y-%m-%d %H:%M} UTC "
                      f"(amendment R16): every Gemini ARC run finishes before 2026-12-31, when "
                      f"the prices double. This one would start at {started:%Y-%m-%d %H:%M} UTC")
    try:
        coming = r16.next_run(paths.results, paths.raw, paths.costs)
    except r16.Stop as e:
        raise Refused(str(e)) from None
    if coming is None:
        raise Refused(f"R16's {len(r16.ORDER)} runs are done ({paths.results / plan.experiment}): "
                      f"no further paid run is made without a new dated amendment")
    (label,) = plan.labels
    if (plan.game, label, plan.seed, plan.rerun_of) != (coming.game, coming.arm, coming.seed,
                                                        coming.rerun_of):
        this = f"{label} on {plan.game}, seed {plan.seed}" + (
            f", re-running {plan.rerun_of}" if plan.rerun_of else "")
        raise Refused(f"the run that comes next is {coming.arm} on {coming.game}, seed "
                      f"{coming.seed} ({coming.why}), not {this}: --config {coming.arm} --game "
                      f"{coming.game} --seed {coming.seed}"
                      + (f" --rerun-of {coming.rerun_of}" if coming.rerun_of else ""))


def shown_ending(plan: Plan, reason: str | None) -> str | None:
    """An ending as the committed files, the costs row, the hold and the summary show it: as
    is, or for a blinded pilot (PREREG §11) without the game outcome. A path pilot shows
    GAME_WIN and ACTION_BUDGET as one blinded ending; an R14 pilot on G50T shows only error or
    no error (no error: GAME_WIN, ACTION_BUDGET or COST_CAP, whose hold still says it reached
    its guard)."""
    if not plan.blinded:
        return reason
    if plan.g50t:
        return PILOT_NO_ERROR if reason in PILOT_NO_ERROR_ENDINGS else PILOT_ERROR
    return blind_ending(reason)


def _run_meta(paths: Paths, experiment: str, run_id: str) -> dict | None:
    meta = _read_json(paths.results / experiment / run_id / "meta.json")
    return meta if isinstance(meta, dict) and meta.get("run_id") == run_id else None


def _unit(meta: Mapping[str, Any]) -> tuple[str, str, int | None]:
    """(profile, game, replicate) of a run's meta.json."""
    m = GAME_RE.fullmatch(str(meta.get("game_requested") or "").lower())
    seed = (meta.get("seeds") or {}).get("replicate_seed")
    replicate = seed % RERUN_SEED_OFFSET if isinstance(seed, int) else None
    return str(meta.get("cell_or_config")), m["base"] if m else "", replicate


def _metas(paths: Paths, experiment: str) -> list[dict]:
    """Every run's meta.json in results/<experiment>/ (unreadable ones left out)."""
    found = (_read_json(p) for p in sorted((paths.results / experiment).glob("*/meta.json")))
    return [m for m in found if isinstance(m, dict)]


def check_r7_files(plan: Plan, paths: Paths) -> None:
    """Amendment R7's checks and D19's re-run checks on this checkout's files (`r7_rules` has
    checked the arguments), for counted (arc_path) runs. `main` runs them before the lock and
    again under it, after `check_paid`, so a run that landed in between is seen.

    For a re-run (`--rerun-of T`), no run in results/arc_path/ already names T as its
    `rerun_of` or `r7_replaces`: D19 allows one re-run, an R7 replacement's re-run is the
    last run of its unit, and a run R7 replaced is not re-run. For the D19 re-run of an R7
    replacement (seed 301 or 302), T has its meta.json there and is an R7 replacement. A
    plain D19 re-run of an S1 or S2 run while the frozen profile has R7's summary budget
    needs T's meta.json there with that budget: a re-run of a pre-R7 run (8,192) would play
    under R7's config without being an R7 replacement (if T ended by the summarizer failure,
    `--r7-replaces` it instead).

    For an R7 replacement, the run it replaces has its meta.json in results/arc_path/: the
    same profile and game, ended AGENT_ERROR (`agent_exit_reason`), under the pre-R7 summary
    budget of 8,192; its harness log (results/raw/arc_path/<run_id>/harness.log) shows the
    summarizer failure; no run there re-runs it (a D19 re-run would be the unit's counted run
    instead); and its unit has no R7 replacement yet. Raises Refused."""
    if plan.acceptance or plan.experiment != "arc_path":
        return
    metas = _metas(paths, plan.experiment)
    if plan.rerun_of is not None:
        _check_rerun_files(plan, paths, metas)
    replaced = plan.r7_replaces
    if replaced is None:
        return
    folder = paths.results / plan.experiment / replaced
    meta = _run_meta(paths, plan.experiment, replaced)
    if meta is None:
        raise Refused(f"--r7-replaces {replaced}: no meta.json of that run in {folder}")
    (label,) = plan.labels
    unit = (label, (GAME_RE.fullmatch(plan.game or "") or {"base": ""})["base"],
            plan.seed - R7_SEED_OFFSET if plan.seed is not None else None)
    problems = []
    if meta.get("experiment") != plan.experiment or _unit(meta) != unit:
        problems.append(f"it is {meta.get('experiment')} {_unit(meta)}, not this unit "
                        f"{plan.experiment} {unit}")
    if meta.get("agent_exit_reason") != "AGENT_ERROR":
        problems.append(f"its agent_exit_reason is {meta.get('agent_exit_reason')}, not "
                        f"AGENT_ERROR")
    budget = _summary_budget(meta.get("config"))
    if budget != PRE_R7_SUMMARY_BUDGET:
        problems.append(f"it ran with summary_max_output_tokens {budget}, not the pre-R7 "
                        f"{PRE_R7_SUMMARY_BUDGET}")
    log = paths.raw / plan.experiment / replaced / "harness.log"
    try:
        failed = SUMMARIZER_FAILURE in log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        problems.append(f"its harness log {log} cannot be read, so the summarizer failure "
                        f"cannot be confirmed")
    else:
        if not failed:
            problems.append(f"its harness log {log} does not show the summarizer failure "
                            f"({SUMMARIZER_FAILURE!r})")
    for other in metas:
        if other.get("run_id") == replaced:
            continue
        if other.get("rerun_of") == replaced:
            problems.append(f"{other.get('run_id')} re-runs it (D19), so that re-run is the "
                            f"unit's counted run")
        if other.get("r7_replaces") and _unit(other) == unit:
            problems.append(f"the unit already has an R7 replacement, {other.get('run_id')} "
                            f"(R7 allows one)")
    if problems:
        raise Refused(f"--r7-replaces {replaced} is not a run R7 replaces: "
                      + "; ".join(problems))


def _check_rerun_files(plan: Plan, paths: Paths, metas: list[dict]) -> None:
    """`check_r7_files` for a re-run (`--rerun-of`)."""
    target_id = plan.rerun_of
    folder = paths.results / plan.experiment / target_id
    taken = []
    for other in metas:
        if other.get("rerun_of") == target_id:
            taken.append(f"{other.get('run_id')} re-runs it (D19 allows one re-run)")
        elif other.get("r7_replaces") == target_id:
            taken.append(f"{other.get('run_id')} replaces it under R7 (a run R7 replaced is "
                         f"not re-run)")
    if taken:
        raise Refused(f"--rerun-of {target_id}: it is already replaced: " + "; ".join(taken))
    target = _run_meta(paths, plan.experiment, target_id)
    if plan.seed in R7_RERUN_SEEDS:
        if target is None or not target.get("r7_replaces"):
            raise Refused(f"--rerun-of {target_id}: seed {plan.seed} re-runs an R7 "
                          f"replacement, but {folder} has no meta.json of an R7 replacement "
                          f"(r7_replaces)")
        return
    (label,) = plan.labels
    frozen = _summary_budget((plan.profiles.get(label) or {}).get("config"))
    if label not in R7_CONFIGS or frozen != R7_SUMMARY_BUDGET:
        return
    budget = None if target is None else _summary_budget(target.get("config"))
    if budget == R7_SUMMARY_BUDGET:
        return
    played = (f"no meta.json of it in {folder}, so the summary budget it played under is "
              f"unknown" if target is None
              else f"it played under summary_max_output_tokens {budget}")
    r7_seed = plan.seed % RERUN_SEED_OFFSET + R7_SEED_OFFSET if plan.seed is not None else None
    raise Refused(f"--rerun-of {target_id}: {played}, and the frozen {label} profile now has "
                  f"R7's {R7_SUMMARY_BUDGET}, so this D19 re-run would play under R7's config "
                  f"without being an R7 replacement (amendment R7). If it ended by the "
                  f"summarizer failure, launch its R7 replacement instead (--r7-replaces "
                  f"{target_id} --seed {r7_seed})")


# ── Checks that need git ───────────────────────────────────────────────


# PREREG.md in HEAD, the blob on origin/main, is frozen (the rule of common/prereg.py, which
# draw_games.py uses too). Kept under this name for the launcher's callers and tests.
prereg_not_frozen = approval.prereg_not_frozen


def _blob(repo: Path, rev: str, path: str) -> str | None:
    try:
        r = approval._git(repo, "rev-parse", "--verify", "--quiet", f"{rev}:{path}")
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def merged_text(repo: Path, path: str, remote: RemoteRef = MAIN) -> tuple[str | None, str]:
    """(text, "") if `path` is the same blob in HEAD as on `remote`, else (None, why not).
    Reads the remote-tracking ref, so call it after the guard's fetch."""
    head, merged = _blob(repo, "HEAD", path), _blob(repo, remote.tracking, path)
    if head is None:
        return None, f"{path} is not in the HEAD commit"
    if merged is None:
        return None, f"{path} is not on {remote.label}"
    if head != merged:
        return None, f"{path} in HEAD differs from {path} on {remote.label}"
    r = approval._git(repo, "cat-file", "blob", head)
    if r.returncode != 0:
        return None, f"cannot read {path} from HEAD: {r.stderr.strip()}"
    return r.stdout, ""


def freeze_record_not_merged(repo: Path, record: Mapping[str, Any],
                             remote: RemoteRef = MAIN) -> str | None:
    """None if arc/config_freeze.json in HEAD is the same blob as on `remote` and `record`
    (what this run loaded and planned with) is its content; otherwise why not."""
    text, why = merged_text(repo, FREEZE_GIT_PATH, remote)
    if text is None:
        return why
    try:
        merged = json.loads(text)
    except ValueError as e:
        return f"{FREEZE_GIT_PATH} in HEAD is not valid JSON: {e}"
    if merged != record:
        return (f"the freeze record this run loaded differs from {FREEZE_GIT_PATH} in HEAD and "
                f"on {remote.label} (an uncommitted change?)")
    return None


def freeze_record_not_preregistered(repo: Path, record: Mapping[str, Any],
                                    remote: RemoteRef = MAIN) -> str | None:
    """None if `record` gives the values of the config freeze table in PREREG.md §7.1 (the
    blob in HEAD and on `remote`); otherwise why not."""
    text, why = merged_text(repo, PREREG_GIT_PATH, remote)
    if text is None:
        return why
    problems = prereg_freeze.problems(text, record)
    return "; ".join(problems) if problems else None


def _git_blob_id(data: bytes, object_id: str) -> str:
    """The id git gives a blob of `data`, in the hash of `object_id` (SHA-1 or SHA-256)."""
    algo = hashlib.sha256 if len(object_id) == 64 else hashlib.sha1
    return algo(b"blob %d\0" % len(data) + data).hexdigest()


def patches_not_merged(repo: Path, patches: Sequence[Path],
                       remote: RemoteRef = MAIN) -> str | None:
    """None if arc/patches is the same tree in HEAD as on `remote` and `patches` (the files
    this run applies) are exactly its committed .patch files, byte for byte; otherwise why
    not. The freeze record's series SHA-256 binds the files' bytes, not that they are merged:
    without this, a patch left out of the merged commit (untracked, so not even `git_dirty`)
    could run under a merged record and §7.1 that name it."""
    head = _blob(repo, "HEAD", PATCHES_GIT_PATH)
    merged = _blob(repo, remote.tracking, PATCHES_GIT_PATH)
    if head is None:
        return f"{PATCHES_GIT_PATH} is not in the HEAD commit"
    if merged is None:
        return f"{PATCHES_GIT_PATH} is not on {remote.label}"
    if head != merged:
        return (f"{PATCHES_GIT_PATH} in HEAD differs from {PATCHES_GIT_PATH} on {remote.label} "
                f"(an unmerged patch?)")
    r = approval._git(repo, "ls-tree", "-z", head)
    if r.returncode != 0:
        return f"cannot list {PATCHES_GIT_PATH} in HEAD: {r.stderr.strip()}"
    committed: dict[str, tuple[str, str]] = {}
    for entry in filter(None, r.stdout.split("\0")):
        info, _, name = entry.partition("\t")
        _, kind, oid = info.split()
        if name.endswith(".patch"):
            committed[name] = (kind, oid)
    names = [p.name for p in patches]
    if sorted(names) != sorted(committed):
        return (f"the patch files this run would apply ({', '.join(names) or 'none'}) are not "
                f"the .patch files committed in {PATCHES_GIT_PATH} "
                f"({', '.join(sorted(committed)) or 'none'})")
    for patch in patches:
        kind, oid = committed[patch.name]
        try:
            data = patch.read_bytes()
        except OSError as e:
            return f"cannot read {patch}: {e}"
        if kind != "blob" or _git_blob_id(data, oid) != oid:
            return (f"{PATCHES_GIT_PATH}/{patch.name} differs from the committed file (an "
                    f"uncommitted change?)")
    return None


def check_paid(plan: Plan, paths: Paths, lock: paidlock.HeldLock,
               record: Mapping[str, Any]) -> approval.PaidApproval:
    """Steps 2-7 of the module docstring. Steps 2-5 are shared with the PersistGym launcher
    (`common.approval.require_paid_run`): the ARC stream's lock is held by this run, this
    checkout's costs.csv holds each stream's last paid run's row, no hold stands, the paid
    guard, a frozen, merged PREREG, and the run's spend reservation (which releasing the
    lock removes if a later step refuses). Steps 6-7 are ARC's own and run after that
    guard's fetch: the merged freeze record (`record` is what this run loaded) equal to the
    frozen PREREG §7.1 table, and the merged patch series."""
    granted = approval.require_paid_run(
        lock=lock, approved_block=plan.approved_block, experiment=plan.experiment,
        planned_usd=plan.planned_usd, costs_path=paths.costs, repo=paths.repo,
        remote=paths.remote)
    reason = freeze_record_not_merged(paths.repo, record, paths.remote)
    if reason is not None:
        raise PaidCallsNotAllowed(f"paid ARC runs need the merged config freeze record: "
                                  f"{reason}")
    reason = freeze_record_not_preregistered(paths.repo, record, paths.remote)
    if reason is not None:
        raise PaidCallsNotAllowed(
            f"{FREEZE_GIT_PATH} does not match the config freeze table in the frozen "
            f"PREREG.md §{prereg_freeze.SECTION} (a config change after the freeze needs "
            f"amendment A-cfg to put the new values in that table; `uv run python -m "
            f"arc.prereg_freeze` compares the two files): {reason}")
    reason = patches_not_merged(paths.repo, ap.patch_files(), paths.remote)
    if reason is not None:
        raise PaidCallsNotAllowed(f"paid ARC runs need the merged patch series: {reason}")
    return granted


# ── Patched harness ────────────────────────────────────────────────────


def prepare_harness(plan: Plan, record: Mapping[str, Any], *, name: str = WORK_NAME) -> Harness:
    """Build the patched harness in arc/.work/<name> and check it against the freeze record."""
    env = ap.sanitized_env()
    ap.check_pin(env)
    patches = ap.patch_files()
    problems = freeze.record_problems(record, patches)
    if problems:
        raise Refused("arc/config_freeze.json does not match arc/patches: "
                      + "; ".join(problems) + ". Regenerate it (`uv run python -m "
                      "arc.config_hash`) and get it merged before a paid run")
    worktree = ap.WORK_DIR / name
    try:
        ap.create_worktree(worktree, env)
        ap.apply_series(worktree, patches, env)
        commit = ap._git(["rev-parse", "HEAD"], worktree, env)
        tree = ap._git(["rev-parse", "HEAD^{tree}"], worktree, env)
        if (commit, tree) != (record.get("patched_commit"), record.get("patched_tree")):
            raise Refused(f"the patched harness is commit {commit} / tree {tree}, not the "
                          f"frozen {record.get('patched_commit')} / "
                          f"{record.get('patched_tree')}")
        ap.sync_environment(worktree, env)
        ids = [plan.profiles[lb]["config_id"] for lb in plan.labels]
        resolved = freeze.resolve_profiles(worktree, env, ids)
        for lb in plan.labels:
            got = runmeta.config_hash(resolved.get(plan.profiles[lb]["config_id"]))
            if got != plan.profiles[lb]["sha256"]:
                raise Refused(f"{lb} resolves to config hash {got}, not the frozen "
                              f"{plan.profiles[lb]['sha256']}")
    except BaseException:
        try:
            ap.remove_worktree(worktree, env)
        except ap.PatchError as e:
            print(f"warning: could not remove {worktree}: {e}", file=sys.stderr)
        raise
    return Harness(worktree, commit, tree, ap.series_digest(patches))


def inner_env(plan: Plan, harness: Harness, scratch: Path,
              environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """The inner process's environment: sanitized (no keys, no provider or ARC settings),
    then only the keys this run needs."""
    environ = os.environ if environ is None else environ
    env = ap.sanitized_env(environ)
    for name in ("OPERATION_MODE", "ENVIRONMENTS_DIR"):
        env.pop(name, None)
    env.update({
        "PYTHONPATH": os.pathsep.join([str(harness.worktree), str(ap.ARC_DIR)]),
        "PYTHONUTF8": "1",
        "ARC_HARNESS_COMMIT_SHA": harness.commit,
        "RECORDINGS_DIR": str(scratch / "rec"),
    })
    for name in plan.key_names:
        env[name] = environ[name]
    return env


def inner_command(plan: Plan, harness: Harness, out: Path) -> list[str]:
    base = ["uv", "run", "--no-sync", "--project", str(harness.worktree), "python",
            str(freeze.INNER)]
    if plan.acceptance:
        hashes = {plan.profiles[lb]["config_id"]: plan.profiles[lb]["sha256"]
                  for lb in plan.labels}
        return [*base, "accept", "--configs",
                ",".join(plan.profiles[lb]["config_id"] for lb in plan.labels),
                "--out", str(out), "--expect-config-hashes", json.dumps(hashes),
                "--cost-cap-usd", repr(plan.cost_cap_usd)]
    (lb,) = plan.labels
    tags = ["persistgym", plan.experiment, lb, f"seed-{plan.seed}", plan.run_id]
    command = [*base, "play", "--config", plan.profiles[lb]["config_id"], "--game", plan.game,
               "--out", str(out), "--expect-config-hash", plan.profiles[lb]["sha256"],
               "--cost-cap-usd", repr(plan.cost_cap_usd), "--tags", ",".join(tags)]
    if plan.max_actions is not None:
        command += ["--max-actions", str(plan.max_actions)]
    if plan.after_summary_turns is not None:
        command += ["--after-summary-turns", str(plan.after_summary_turns)]
    if plan.stop_at_levels_completed is not None:
        command += ["--stop-at-levels-completed", str(plan.stop_at_levels_completed)]
    return command


def _folder_state(folder: Path) -> tuple[int, int, int]:
    """(files, newest modification time in ns, bytes) under `folder`. Any write changes it,
    even one after the system clock was set back. Each file is asked for by its path: on
    Windows a folder listing can give the old time of a file that is still open. Never
    raises: what cannot be read is left out."""
    files = newest = size = 0
    for where, _dirs, names in os.walk(folder):
        for name in names:
            try:
                st = os.stat(os.path.join(where, name))
            except OSError:
                continue
            files, newest, size = files + 1, max(newest, st.st_mtime_ns), size + st.st_size
    return files, newest, size


class StallWatch:
    """Whether a run has stalled (amendment R16): its harness has written nothing under
    `folder` for `limit_s`. R14's run 4 waited 11 hours on a request that never got a reply.
    `run_inner` asks about every `poll_s` seconds, and `stalled_s` then says how long nothing
    was written, None if the run was not stopped.

    It adds up the time between its own looks, at most two polls each, so the hours a sleeping
    PC was away do not count: a run that was working before the PC slept gets its full hour
    after it wakes. The time beyond two polls goes to `slept_s`."""

    def __init__(self, folder: Path, limit_s: float, *, poll_s: float = STALL_POLL_S,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.folder, self.limit_s, self.poll_s = folder, limit_s, poll_s
        self.stalled_s: float | None = None
        self.slept_s = 0.0
        self._clock = clock
        self._quiet_s = 0.0
        self._state, self._looked = _folder_state(folder), clock()

    def tick(self) -> float:
        """The time since the last look, at most two polls of it. `slept_s` gets the rest:
        looks come about a poll apart, so one that is much later means that the PC slept."""
        now = self._clock()
        passed, self._looked = now - self._looked, now
        awake = min(passed, 2 * self.poll_s)
        self.slept_s += passed - awake
        return awake

    def stalled(self) -> bool:
        """Look at the folder once, and say whether to stop the run."""
        state, awake = _folder_state(self.folder), self.tick()
        self._quiet_s = self._quiet_s + awake if state == self._state else 0.0
        self._state = state
        if self._quiet_s < self.limit_s:
            return False
        self.stalled_s = round(self._quiet_s, 1)
        return True


def _wait_watched(proc: subprocess.Popen, watch: StallWatch) -> int:
    """Wait for the inner process, and kill its tree once `watch` says it has stalled."""
    while True:
        try:
            code = proc.wait(timeout=watch.poll_s)
            watch.tick()        # the PC may have slept since the last look
            return code
        except subprocess.TimeoutExpired:
            if not watch.stalled():
                continue
        code = kill_tree(proc)
        print(f"STALLED: the harness wrote nothing for {watch.stalled_s:.0f} s, so the run was "
              f"stopped. It counts as ended by an outside cause (amendment R16)",
              file=sys.stderr, flush=True)
        return code


def run_inner(command: list[str], cwd: Path, env: Mapping[str, str], *,
              grace_s: float = INTERRUPT_GRACE_S, log_path: Path | None = None,
              watch: StallWatch | None = None) -> int:
    """Run the inner process. Its output is shown live, or, with `log_path` (blinded pilots,
    PREREG §11), written only to that file: the harness logs the final scorecard, which shows
    level progress, so a blinded run must not print it. On Ctrl+C (which reaches the child
    too) give it `grace_s` to close the ARC scorecard before killing it. With `watch` (R16's
    runs only) a run that has stalled is killed."""
    print(f"$ {' '.join(command)}  (in {cwd})", flush=True)
    if log_path is None:
        proc = subprocess.Popen(command, cwd=cwd, env=dict(env))
    else:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"blinded run: harness output goes only to {log_path}", flush=True)
        with log_path.open("ab") as log:
            proc = subprocess.Popen(command, cwd=cwd, env=dict(env), stdout=log,
                                    stderr=subprocess.STDOUT)
    try:
        return proc.wait() if watch is None else _wait_watched(proc, watch)
    except KeyboardInterrupt:
        print(f"interrupted: waiting up to {grace_s:.0f} s for the run to close its "
              "scorecard", file=sys.stderr, flush=True)
        try:
            return proc.wait(timeout=grace_s)
        except subprocess.TimeoutExpired:
            return kill_tree(proc)
        except BaseException:  # a second Ctrl+C: stop the run before accounting for it
            kill_tree(proc)
            raise


def kill_tree(proc: subprocess.Popen) -> int:
    """Kill the inner process and everything it started. The inner process is `uv run`,
    which starts python as a child; on Windows, killing uv alone leaves that python running
    (checked 2026-10-01), and it would go on spending after the launcher has accounted for
    the run and released the lock. `taskkill /T` ends the whole tree."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True,
                       check=False)
    proc.kill()
    return proc.wait()


# ── Accounting ─────────────────────────────────────────────────────────


def collect_outputs(scratch: Path, raw_dir: Path) -> None:
    """Copy the inner process's files and the harness run directory into raw_dir (under
    short names: harness/ and recording.jsonl)."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    out = scratch / "out"
    if out.is_dir():
        shutil.copytree(out, raw_dir, dirs_exist_ok=True)
    run_dirs = sorted(p.parent for p in (scratch / "recordings").glob("*/run_meta.json"))
    if len(run_dirs) == 1:
        shutil.copytree(run_dirs[0], raw_dir / "harness", dirs_exist_ok=True)
    elif run_dirs:
        for i, d in enumerate(run_dirs):
            shutil.copytree(d, raw_dir / f"harness_{i}", dirs_exist_ok=True)
    recordings = sorted((scratch / "rec").glob("*.jsonl"))
    for i, rec in enumerate(recordings):
        shutil.copyfile(rec, raw_dir / ("recording.jsonl" if len(recordings) == 1
                                        else f"recording_{i}.jsonl"))


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _calls(raw_dir: Path) -> list[dict]:
    path = raw_dir / inner.CALLS_FILE
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _latency(calls: list[dict]) -> dict[str, Any]:
    ok = sorted(float(c["duration_s"]) for c in calls
                if isinstance(c.get("status"), int) and 200 <= c["status"] < 300)
    if not ok:
        return {"n_ok_calls": 0, "median_s": None, "p90_s": None, "max_s": None}
    return {"n_ok_calls": len(ok), "median_s": round(statistics.median(ok), 3),
            "p90_s": round(ok[max(math.ceil(0.9 * len(ok)) - 1, 0)], 3),
            "max_s": round(ok[-1], 3)}


@dataclass
class Accounting:
    usage: pricing.Usage
    cost_list: float
    cost_billed: float
    n_calls: int
    n_http_requests: int
    latency: dict[str, Any]
    models_returned: list[str]
    tiers_served: dict[str, int]
    exit_reason: str
    agent_exit_reason: str | None
    detail: dict[str, Any]           # committed for every experiment
    outcome: dict[str, Any]          # committed unless blinded
    unrecorded_usage: pricing.Usage | None = None

    @property
    def any_call(self) -> bool:
        return self.n_http_requests > 0 or self.usage != pricing.Usage()


def account_game(plan: Plan, raw_dir: Path, price: pricing.Price) -> Accounting:
    harness_dir = raw_dir / "harness"
    run_meta = _read_json(harness_dir / "run_meta.json") or {}
    result = _read_json(raw_dir / inner.RESULT_FILE) or {}
    steps = [_read_json(p) or {} for p in sorted(harness_dir.glob("step_*.json"))]
    compactions = [_read_json(p) or {} for p in sorted(harness_dir.glob("compaction_*.json"))]
    recorded = sum((pricing.Usage.from_record(r.get("usage")) for r in [*steps, *compactions]),
                   pricing.Usage())
    total = pricing.Usage.from_record(run_meta.get("total_usage"))
    unrecorded = total.minus(recorded)
    usage = recorded + unrecorded
    listed, billed = pricing.cost_usd(usage, price)
    calls = _calls(raw_dir)
    model_calls = [r for r in [*steps, *compactions] if r.get("usage")]
    n_ok = sum(1 for c in calls if isinstance(c.get("status"), int) and 200 <= c["status"] < 300)
    n_calls = n_ok if calls else (len(model_calls) + sum(int(s.get("retries") or 0)
                                                        for s in steps))
    tiers = Counter(str(s["service_tier"]) for s in steps if s.get("service_tier"))
    runtime = run_meta.get("runtime") or {}
    exit_reason = run_meta.get("exit_reason") or result.get("exit_reason") or "UNKNOWN"
    detail = {
        "config_id": plan.profiles[plan.labels[0]]["config_id"],
        "game_requested": plan.game,
        "arc_environment": run_meta.get("arc_environment"),
        "requested_service_tier": run_meta.get("requested_service_tier"),
        "service_tiers_served": dict(tiers),
        "reported_models": run_meta.get("reported_models") or [],
        "n_compactions": len(compactions),
        "context_trims": runtime.get("context_trims"),
        "transport_retry": run_meta.get("transport_retry"),
        "cost_guard": run_meta.get("cost_guard"),
        "wall_clock_s": run_meta.get("duration_seconds"),
        "inner_error": result.get("error"),
        "interrupted": bool(result.get("interrupted")),
        "truncation_limits": {"max_actions": plan.max_actions,
                              "after_summary_turns": plan.after_summary_turns,
                              "stop_at_levels_completed": plan.stop_at_levels_completed},
        "unrecorded_usage": vars(unrecorded) if unrecorded != pricing.Usage() else None,
    }
    outcome = {
        "scorecard_id": result.get("card_id"),
        "game_id_served": result.get("game_id_served"),
        "n_steps": len(steps),
        "action_counter": result.get("action_counter"),
        "levels_completed": result.get("levels_completed"),
        "truncation": result.get("truncation"),
        "outcome": run_meta.get("outcome"),
    }
    return Accounting(usage, listed, billed, n_calls, len(calls), _latency(calls),
                      list(run_meta.get("reported_models") or []), dict(tiers), exit_reason,
                      run_meta.get("agent_exit_reason"), detail, outcome,
                      unrecorded if unrecorded != pricing.Usage() else None)


def account_acceptance(plan: Plan, raw_dir: Path, price: pricing.Price) -> Accounting:
    records = _read_json(raw_dir / inner.ACCEPT_FILE) or []
    usage = sum((pricing.Usage.from_record(r.get("usage")) for r in records), pricing.Usage())
    listed, billed = pricing.cost_usd(usage, price)
    calls = _calls(raw_dir)
    n_ok = sum(1 for c in calls if isinstance(c.get("status"), int) and 200 <= c["status"] < 300)
    tiers = Counter(str(r["service_tier"]) for r in records if r.get("service_tier"))
    models = list(dict.fromkeys(r["reported_model"] for r in records
                                if r.get("reported_model")))
    checked = [r for r in records if "accepted" in r]
    all_ok = len(checked) == len(plan.labels) and all(r["accepted"] for r in checked)
    by_id = {plan.profiles[lb]["config_id"]: lb for lb in plan.labels}
    per_config = {by_id.get(r.get("config_id"), r.get("config_id")): {
        k: r.get(k) for k in ("accepted", "error", "skipped", "reported_model", "service_tier",
                              "latency_s", "request_settings")} for r in records}
    return Accounting(usage, listed, billed, n_ok if calls else len(checked), len(calls),
                      _latency(calls), models, dict(tiers),
                      "ALL_ACCEPTED" if all_ok else "NOT_ALL_ACCEPTED", None,
                      {"acceptance": per_config}, {})


def blind_ending(reason: str | None) -> str | None:
    return BLINDED_ENDING if reason in NORMAL_ENDINGS else reason


# ── The hold after COST_CAP (PREREG §0.3 line 12, §7.7) ────────────────


def _past_guard(guard: Any) -> float | None:
    """The harness's spend estimate if run_meta.json's `cost_guard` (patch 0010: `max_usd` and
    `estimated_cost_usd`, ARC's no-cache list accounting) shows it past the limit, else None.
    The guard stops a run once the estimate exceeds the limit, so equal is not past."""
    if not isinstance(guard, dict):
        return None
    spent, cap = guard.get("estimated_cost_usd"), guard.get("max_usd")
    if not all(isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v)
               for v in (spent, cap)):
        return None
    return float(spent) if spent > cap else None


def cost_cap_ending(scratch: Path) -> dict[str, Any] | None:
    """What places the hold, read straight from what the harness wrote in `scratch`, so it
    does not depend on the accounting: the run's endings if any of them is COST_CAP (each
    run_meta.json's `exit_reason` and `agent_exit_reason`, and result.json's), or else, if a
    run_meta.json's `cost_guard` shows the spend past the guard, the endings plus
    `spent_list_usd`. The guard is checked only before each action, so a run can pass it and
    end otherwise (the step that crossed it failed, or the process died before the agent
    recorded COST_CAP). None if neither. Never raises: what cannot be read is skipped (the
    accounting then checks again)."""
    try:
        metas = [d for d in (_read_json(p)
                             for p in sorted(scratch.glob("recordings/*/run_meta.json")))
                 if isinstance(d, dict)]
        result = _read_json(scratch / "out" / inner.RESULT_FILE)
        result = result if isinstance(result, dict) else {}

        def endings(meta: Mapping[str, Any]) -> dict[str, Any]:
            return {"exit_reason": meta.get("exit_reason") or result.get("exit_reason"),
                    "agent_exit_reason": meta.get("agent_exit_reason")}
        if any(d.get(k) == hold.COST_CAP for d in [*metas, result]
               for k in ("exit_reason", "agent_exit_reason")):
            return endings(metas[0] if metas else {})
        for meta in metas:
            spent = _past_guard(meta.get("cost_guard"))
            if spent is not None:
                return {**endings(meta), "spent_list_usd": spent}
    except Exception:  # noqa: BLE001 - a hold check must not stop the accounting
        return None
    return None


def accounted_cost_cap(plan: Plan, acct: Accounting) -> dict[str, Any] | None:
    """`cost_cap_ending` from the accounting, for a run whose harness files that check could
    not read: a COST_CAP ending, or (for a game run) a no-cache list cost past the harness
    guard, which the accounting prices as the guard does (the same prices, checked by
    `make_plan`). None if neither."""
    ending = {"exit_reason": acct.exit_reason, "agent_exit_reason": acct.agent_exit_reason}
    if hold.COST_CAP in ending.values():
        return ending
    if not plan.acceptance and acct.cost_list > plan.cost_cap_usd:
        return {**ending, "spent_list_usd": acct.cost_list}
    return None


def place_cost_cap_hold(plan: Plan, ending: Mapping[str, Any], *, lock: Path,
                        keep: Callable[..., None]) -> dict | None:
    """Place the hold of run `plan` (common/hold.py), which ended COST_CAP or whose spend
    passed its harness cost guard (`ending`, from `cost_cap_ending` or `accounted_cost_cap`),
    and say so. The record shows a blinded pilot's endings blinded (PREREG §11). If the hold
    cannot be written, the paid-run lock stays held with the reason (`keep`), marked so that
    it stops PersistGym runs too (`paidlock.unrecorded_hold`), so no paid run of either
    stream starts either way, and None is returned. What still escapes (a Ctrl+C) reaches
    the accounting's guard in `execute`, which runs this inside it and then keeps the lock,
    marked the same way."""
    exit_reason = shown_ending(plan, ending.get("exit_reason"))
    agent_exit = shown_ending(plan, ending.get("agent_exit_reason"))
    guard = {"arc_path": "D22's run guard", r16.EXPERIMENT: "D22's run guard",
             G50T_EXPERIMENT: f"R14's guard of {plan.cell}"}.get(plan.experiment,
                                                                 "set at its planned spend")
    if plan.g50t and plan.experiment != G50T_EXPERIMENT:
        guard = f"R14's pilot guard of {plan.cell}"
    limit = f"its harness cost guard of ${plan.cost_cap_usd:.2f} list ({guard})"
    spent = ending.get("spent_list_usd")
    if hold.COST_CAP in (ending.get("exit_reason"), ending.get("agent_exit_reason")):
        reason = f"ended COST_CAP at {limit}"
    else:
        ended = (exit_reason if agent_exit == exit_reason
                 else f"{exit_reason} (the agent's own ending {agent_exit})")
        amount = "an unknown amount" if spent is None else f"${spent:.2f}"
        reason = (f"spent {amount} list, past {limit}, and ended {ended} before the guard "
                  f"stopped it")
    details = {} if spent is None else {"spent_list_usd": round(float(spent), 6)}
    line = approval.format_clear_line(plan.run_id)
    try:
        record = hold.place_hold(lock, run_id=plan.run_id, experiment=plan.experiment,
                                 reason=reason, what=plan.describe(),
                                 approved_block=plan.approved_block,
                                 cost_cap_usd=plan.cost_cap_usd, exit_reason=exit_reason,
                                 agent_exit_reason=agent_exit, **details)
    except Exception as e:  # noqa: BLE001 - the lock stops paid runs instead
        why = (f"run {plan.run_id} ({plan.describe()}) {reason}, and its hold could not be "
               f"written to {hold.holds_path(lock)} ({type(e).__name__}: {e}). Add the hold "
               f"there by hand (one JSON line with run_id {plan.run_id!r}) before deleting "
               f"this lock file; the researcher clears it with the line '{line}' "
               f"(PREREG §7.7)")
        keep(why, hold_not_recorded=True)
        print(f"ERROR: {why}: {lock}", file=sys.stderr, flush=True)
        return None
    print(f"HOLD: run {plan.run_id} {reason}. No further paid run starts in either stream "
          f"until the researcher merges the line '{line}' into {approval.DECISIONS_MD} on "
          f"origin/main (PREREG §0.3 line 12, §7.7). Hold record: {hold.holds_path(lock)}",
          file=sys.stderr, flush=True)
    return record


def costs_row(plan: Plan, acct: Accounting, *, git: dict,
              stalled: float | None = None, slept: int = 0) -> dict[str, Any]:
    """The run's costs.csv row. `stalled`: how long its harness had written nothing when the
    launcher stopped it (`StallWatch`), None if it did not. `slept`: how long the PC slept
    during the run, which the row says from `r16.SLEPT_S` on."""
    tiers_requested = sorted({plan.profiles[lb]["config"]["request"]["service_tier"]
                              for lb in plan.labels})
    exit_reason = shown_ending(plan, acct.exit_reason)
    notes = [f"{approval.spend_tag(plan.approved_block)} arc_run={plan.describe()}",
             f"exit_reason={exit_reason}", f"git_dirty={git['git_dirty']}"]
    if plan.rerun_of:
        notes.append(f"rerun_of={plan.rerun_of}")
    if plan.r7_replaces:
        notes.append(f"r7_replaces={plan.r7_replaces}")
    if stalled is not None:
        notes.append(f"stalled={stalled:.0f}s without a write, so the launcher stopped it")
    if slept >= r16.SLEPT_S:
        notes.append(f"slept={slept}s: the PC slept during the run")
    if acct.unrecorded_usage is not None:
        notes.append("includes usage recorded only in run_meta total_usage")
    if any(t != pricing.TIER for t in acct.tiers_served):
        notes.append(f"served tier differs from {pricing.TIER} on some calls; priced at "
                     f"{pricing.TIER}")
    if plan.blinded:
        notes.append(WITHHELD_NOTE)
    latency = acct.latency.get("median_s")
    return {
        "timestamp_utc": runmeta.utc_now(), "run_id": plan.run_id,
        "milestone": plan.milestone, "experiment": plan.experiment,
        "cell_or_config": plan.cell, "model_requested": plan.model,
        "model_returned": ";".join(acct.models_returned), "provider": "google",
        "api": "interactions", "service_tier": ";".join(tiers_requested),
        "service_tier_served": ";".join(sorted(acct.tiers_served)),
        "n_calls": acct.n_calls, "input_tokens": acct.usage.prompt_tokens,
        "cached_input_tokens": acct.usage.cached_tokens, "cache_write_tokens": "",
        "output_tokens": acct.usage.completion_tokens,
        "reasoning_tokens": "" if plan.blinded else acct.usage.reasoning_tokens,
        "latency_s": "" if latency is None else f"{latency:.3f}",
        "cost_usd_list": f"{acct.cost_list:.6f}",
        "cost_usd_billed_est": f"{acct.cost_billed:.6f}",
        "price_source_date": pricing.PRICE_SOURCE_DATE, "git_commit": git["git_commit"],
        "notes": "; ".join(notes),
    }


def write_meta(plan: Plan, acct: Accounting, harness: Harness, granted: approval.PaidApproval,
               *, out_dir: Path, raw_dir: Path, started: str, row: dict | None,
               record: Mapping[str, Any], hold_placed: bool = False,
               git: dict | None = None, finished: str | None = None,
               added: Mapping[str, Any] | None = None, repo: Path | None = None) -> Path:
    """The run's meta.json (common.runmeta). `finished` (default: now) and `added` (more
    fields) are for arc/account_killed.py, which accounts for a run whose launcher was killed:
    its finished time is the run's last recorded activity, and it says how it was accounted
    for. `execute` uses `added` for an arc_repeat run's `stalled` and `slept`. `repo`
    (default: this checkout) is the checkout the raw paths are given relative to, so the tool
    run from one checkout for a run of another still writes them relative."""
    if plan.acceptance:
        config: Any = {lb: plan.profiles[lb]["config"] for lb in plan.labels}
    else:
        config = plan.profiles[plan.labels[0]]["config"]
    tokens = {"input_tokens": acct.usage.prompt_tokens,
              "cached_input_tokens": acct.usage.cached_tokens,
              "output_tokens": acct.usage.completion_tokens,
              "reasoning_tokens": None if plan.blinded else acct.usage.reasoning_tokens}
    exit_reason = shown_ending(plan, acct.exit_reason)
    agent_exit = shown_ending(plan, acct.agent_exit_reason)
    extra: dict[str, Any] = {}
    if plan.blinded:
        extra["blinding"] = {"rule": WITHHELD_NOTE,
                             "raw_outcome_path": _rel(raw_dir, repo)}
    else:
        extra["outcome"] = acct.outcome
    return runmeta.write_meta(
        out_dir, experiment=plan.experiment, run_id=plan.run_id, cell_or_config=plan.cell,
        config=config, model_requested=plan.model, model_returned=acct.models_returned,
        reasoning_effort={"thinking_level": "high"}, reasoning_context_requested=None,
        reasoning_context_echoed=None, template_id=plan.game,
        repeat_index=plan.seed, seeds={"replicate_seed": plan.seed,
                                       "note": "labels the replicate; not sent to the model"},
        started_utc=started, finished_utc=finished or runmeta.utc_now(),
        exit_reason=exit_reason,
        agent_exit_reason=agent_exit, tokens=tokens,
        cost_usd={"list": round(acct.cost_list, 6), "billed_est": round(acct.cost_billed, 6),
                  "basis": "billed estimate primary (D23); list = ARC's no-cache accounting",
                  "price_source": pricing.PRICE_SOURCE_URL,
                  "price_source_date": pricing.PRICE_SOURCE_DATE,
                  "costs_csv_row_appended": row is not None},
        raw_transcript_path=_rel(raw_dir, repo),
        config_freeze={"labels": list(plan.labels),
                       "sha256": {lb: plan.profiles[lb]["sha256"] for lb in plan.labels},
                       "patch_series_sha256": harness.series_sha256,
                       "patched_commit": harness.commit, "patched_tree": harness.tree,
                       "pinned_commit": record["upstream"]["pinned_commit"]},
        service_tier={"requested": pricing.TIER, "served": acct.tiers_served},
        latency=acct.latency, n_calls=acct.n_calls, n_http_requests=acct.n_http_requests,
        approved_block=plan.approved_block, planned_usd=plan.planned_usd, phase=granted.phase,
        cost_cap_usd=plan.cost_cap_usd, hold_placed=hold_placed, rerun_of=plan.rerun_of,
        r7_replaces=plan.r7_replaces, paid=True, git=git, **acct.detail, **extra,
        **(added or {}))


def redact_keys(path: Path, values: Sequence[str]) -> bool:
    """Replace any key value found in a file meant to be committed. True if one was found.
    A last line of defence: no key should ever reach these files."""
    text = path.read_text(encoding="utf-8")
    found = [v for v in values if len(v) >= 8 and v in text]
    for value in found:
        text = text.replace(value, "[REDACTED]")
    if found:
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"WARNING: a key value was found in {path} and redacted; check how it got "
              "there before committing anything", file=sys.stderr)
    return bool(found)


def _rel(path: Path, root: Path | None = None) -> str:
    """`path` relative to `root` (default: this checkout), or as given if it is outside."""
    try:
        return path.resolve().relative_to((root or runmeta.REPO_ROOT).resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def release_reservation(lock: Path, granted: approval.PaidApproval) -> None:
    """Remove this run's spend reservation (`common.paidlock`), once its costs row is written
    or it made no model call. If that fails the reservation stays, counting against the
    other stream until the operator deletes it, and the next ARC run refuses and says so."""
    if not granted.reservation_id:
        return
    try:
        paidlock.release_reservation(lock, stream=STREAM,
                                     reservation_id=granted.reservation_id)
    except OSError as e:
        print(f"warning: could not remove this run's spend reservation "
              f"{paidlock.reservation_path(lock, STREAM)}: {e}. Delete it by hand: its "
              f"spend is in costs.csv", file=sys.stderr)


def execute(plan: Plan, granted: approval.PaidApproval, harness: Harness, paths: Paths,
            record: Mapping[str, Any], *, lock: Path, held: dict) -> int:
    raw_dir = paths.raw / plan.experiment / plan.run_id
    out_dir = paths.results / plan.experiment / plan.run_id
    price = pricing.price_for(plan.model, pricing.TIER)
    # Once, before the harness makes any model call; the costs row and meta.json use it, so
    # no git process runs after the calls (common/runmeta.py).
    git = runmeta.git_state(paths.repo)
    scratch = Path(tempfile.mkdtemp(prefix="arcrun-"))
    started = runmeta.utc_now()
    code = 1
    if plan.experiment in ORDERED_EXPERIMENTS:
        # R14's and R16's orders are read from these folders: one without meta.json, left by a
        # run whose accounting fails, stops the block until the researcher looks.
        out_dir.mkdir(parents=True, exist_ok=True)
    watch = StallWatch(scratch, r16.STALL_S) if plan.experiment == r16.EXPERIMENT else None
    try:
        command = inner_command(plan, harness, scratch / "out")
        code = run_inner(command, scratch, inner_env(plan, harness, scratch),
                         log_path=raw_dir / BLINDED_LOG if plan.blinded else None, watch=watch)
    finally:
        stalled = None if watch is None else watch.stalled_s
        slept = 0 if watch is None else round(watch.slept_s)
        # Every reason this run keeps the lock for goes into the lock file: a second one is
        # added to the first (`paidlock.keep` returns the file it wrote), not lost.
        kept = {"info": held}

        def keep(why: str, *, hold_not_recorded: bool = False) -> None:
            # hold_not_recorded: the lock then stops PersistGym runs too, as the hold would
            # (`paidlock.unrecorded_hold`; the ARC lock alone stops only ARC runs).
            kept["info"] = paidlock.keep(lock, kept["info"], why,
                                         hold_not_recorded=hold_not_recorded) or kept["info"]
        row = None
        placed = None
        # True once the hold is settled: written, not needed, or its failure is in the lock.
        hold_settled = False
        try:
            # The hold first, while the lock is still held and before the accounting, so
            # that a run whose accounting fails still places it (PREREG §7.7); and inside
            # this guard, so that a Ctrl+C or an error here keeps the lock too.
            ending = cost_cap_ending(scratch)
            if ending is not None:
                placed = place_cost_cap_hold(plan, ending, lock=lock, keep=keep)
                hold_settled = True
            collect_outputs(scratch, raw_dir)
            account = account_acceptance if plan.acceptance else account_game
            acct = account(plan, raw_dir, price)
            if not hold_settled:
                ending = accounted_cost_cap(plan, acct)
                if ending is not None:
                    placed = place_cost_cap_hold(plan, ending, lock=lock, keep=keep)
                hold_settled = True
            if acct.any_call:
                candidate = costs_row(plan, acct, git=git, stalled=stalled, slept=slept)
                costs.append_row(candidate, paths.costs)
                row = candidate
        except BaseException:
            # The run may have spent money the ledger does not show: keep the lock so that
            # no paid run starts until the row is added by hand. If the hold was not settled
            # (the ending could not be read, or a Ctrl+C came first), the operator must
            # check for one too.
            why = (f"run {plan.run_id} ({plan.describe()}) may have spent money that "
                   f"{paths.costs} does not show: add its row by hand (tagged "
                   f"{approval.spend_tag(plan.approved_block)}; harness files in {scratch} "
                   f"and {raw_dir})")
            if not hold_settled:
                why += (f"; and if it ended COST_CAP or its list cost passed its harness cost "
                        f"guard of ${plan.cost_cap_usd:.2f} (run_meta.json: exit_reason, "
                        f"agent_exit_reason, cost_guard), add its hold to "
                        f"{hold.holds_path(lock)} (one JSON line with run_id "
                        f"{plan.run_id!r}; the researcher clears it with the line "
                        f"'{approval.format_clear_line(plan.run_id)}', PREREG §7.7)")
            keep(why + f"; then delete this lock file and the run's spend reservation "
                       f"{paidlock.reservation_path(lock, STREAM)}",
                 hold_not_recorded=not hold_settled)
            print(f"ERROR: could not account for the run. {why}: {lock}", file=sys.stderr)
            raise
        if row is not None:
            try:
                paidlock.record_last_run(lock, stream=STREAM, run_id=plan.run_id,
                                         costs_csv=paths.costs,
                                         timestamp_utc=row["timestamp_utc"])
            except OSError as e:
                print(f"warning: could not record the last paid run next to {lock}: {e}",
                      file=sys.stderr)
        # The run's spend is in costs.csv now (or it made no model call): its reservation
        # stops counting against the PersistGym stream's runs (PREREG §12). After the
        # record, so a run starting in between counts this spend twice, not never.
        release_reservation(lock, granted)
        meta = write_meta(plan, acct, harness, granted, out_dir=out_dir, raw_dir=raw_dir,
                          started=started, row=row, record=record,
                          hold_placed=placed is not None, git=git,
                          added=None if watch is None else {"stalled": stalled, "slept": slept})
        committed = [meta]
        if not plan.blinded and not plan.acceptance:
            scorecard = (_read_json(raw_dir / inner.RESULT_FILE) or {}).get("scorecard")
            if scorecard is not None:  # ARC's scorecard: the counted run's outcome
                path = out_dir / "scorecard.json"
                path.write_text(json.dumps(inner.scrub(scorecard), indent=2) + "\n",
                                encoding="utf-8", newline="\n")
                committed.append(path)
        for path in committed:
            redact_keys(path, [os.environ.get(k, "") for k in plan.key_names])
        shutil.rmtree(scratch, ignore_errors=True)
        print(summary_text(plan, acct, meta, row, hold_placed=placed is not None,
                           stalled=stalled, slept=slept))
    if plan.acceptance:
        return 0 if code == 0 and acct.exit_reason == "ALL_ACCEPTED" else 1
    return code


def summary_text(plan: Plan, acct: Accounting, meta: Path, row: dict | None, *,
                 hold_placed: bool = False, stalled: float | None = None,
                 slept: int = 0) -> str:
    exit_reason = shown_ending(plan, acct.exit_reason)
    lines = [f"\n{plan.describe()} (run {plan.run_id})",
             f"  exit reason: {exit_reason}",
             (f"  cost: list ${acct.cost_list:.4f}, billed estimate "
              f"${acct.cost_billed:.4f} (planned ${plan.planned_usd:.2f})"),
             f"  model calls: {acct.n_calls}; median latency: {acct.latency.get('median_s')} s",
             f"  tiers served: {acct.tiers_served or 'none reported'}",
             f"  meta: {meta}",
             f"  costs.csv row: {'appended' if row else 'none (no model call was made)'}"]
    if plan.r7_replaces:
        lines.insert(1, f"  R7 replacement of {plan.r7_replaces}")
    if stalled is not None:
        lines.append(f"  stalled: nothing was written for {stalled:.0f} s, so the launcher "
                     f"stopped the run")
    if slept >= r16.SLEPT_S:
        lines.append(f"  slept: the PC slept for {slept} s during the run")
    if hold_placed:
        lines.append(f"  HOLD placed: no paid run starts until the researcher merges "
                     f"'{approval.format_clear_line(plan.run_id)}' (PREREG §7.7)")
    if plan.acceptance:
        for lb, r in acct.detail["acceptance"].items():
            lines.append(f"  {lb}: accepted={r.get('accepted')} "
                         f"tier={r.get('service_tier')} model={r.get('reported_model')}"
                         + (f" error={r['error']}" if r.get("error") else ""))
    return "\n".join(lines)


# ── Main ───────────────────────────────────────────────────────────────


def main(argv: Sequence[str] | None = None, *, paths: Paths | None = None) -> int:
    paths = paths or Paths()
    args = parse_args(argv)
    try:
        record = freeze.load_record(paths.freeze)
        plan = make_plan(args, record)
        check_r7_files(plan, paths)
        check_g50t_files(plan, paths)
        check_repeat_files(plan, paths)
        lock = paths.lock or paidlock.lock_path(paths.repo, STREAM)
    except (Refused, freeze.FreezeError, paidlock.LockHeld) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    harness: Harness | None = None
    try:
        with paidlock.paid_run_lock(lock, run_id=plan.run_id, what=plan.describe(),
                                    stream=STREAM) as held:
            granted = check_paid(plan, paths, paidlock.HeldLock(lock, held), record)
            # Again under the lock: a run that landed since the check above is seen now, and
            # no other ARC run can land until this one ends.
            check_r7_files(plan, paths)
            check_g50t_files(plan, paths)
            check_repeat_files(plan, paths)
            print(f"approved: block {plan.approved_block!r} ({granted.phase}), planned "
                  f"${plan.planned_usd:.2f}, block headroom after this run "
                  f"${granted.block_headroom_usd:.2f}"
                  + (f" (counting ${granted.reserved_block_usd:.2f} reserved by the running "
                     f"PersistGym run)" if granted.reserved_block_usd else "")
                  + f"; harness cost guard ${plan.cost_cap_usd:.2f} (list)", flush=True)
            harness = prepare_harness(plan, record)
            return execute(plan, granted, harness, paths, record, lock=lock, held=held)
    except (Refused, PaidCallsNotAllowed, paidlock.LockHeld, ap.PatchError,
            freeze.FreezeError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    finally:
        if harness is not None and not args.keep_worktree:
            try:
                ap.remove_worktree(harness.worktree, ap.sanitized_env())
            except ap.PatchError as e:
                print(f"warning: could not remove {harness.worktree}: {e}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())

"""Account for a paid ARC run whose launcher was killed before it could account for the run
($0: it reads files and makes no call).

    uv run python -m arc.account_killed --run-id <run_id> --scratch <harness scratch folder> \\
        --git-commit <the run's commit> --git-dirty true|false --cause "<what killed it>" \\
        [--started-utc <ISO time>] [--check] [--harness-ended] \\
        -- <the run's own arc.run_path arguments>

A run whose launcher dies (power loss, a restart, a killed terminal) never reaches the
launcher's accounting (arc/run_path.py `execute`): no costs.csv row, no meta.json, no copy of
the harness files in results/raw/, and the paid-run lock and the run's spend reservation are
left in the git common directory. The harness's own files stay in the run's scratch folder
(`arcrun-*` in the temporary folder). Before this tool the operator added the costs row by
hand (arc/README.md). This tool writes what the launcher would have written, with the
launcher's own code, so that no number is typed by hand:
* the plan: `run_path.make_plan` on the run's launcher arguments (given after `--`), with
  the run's start as its clock, so the run ID it builds must be the one given (no key is read:
  the tool makes no call);
* the copy of the scratch folder into results/raw/<experiment>/<run_id>/
  (`run_path.collect_outputs`), and the accounting of its usage (`run_path.account_game`);
* the costs row (`run_path.costs_row`, `common.costs.append_row`), with a note that it was
  accounted after a kill with this tool;
* meta.json (`run_path.write_meta`, `common.runmeta`). The patched commit and tree, the patch
  series SHA-256 and the pinned commit come from the committed freeze record
  (arc/config_freeze.json), which must equal the record at the run's commit, and no harness
  is prepared. The phase is the experiment's budget phase, as the paid guard reads it, and the
  block must have its approval line in results/decisions.md. `finished_utc` is the run's last
  recorded activity (the newest modification time among the scratch folder's files), and
  `accounted_after_kill` says how the run was accounted for, and that a request in flight at the
  kill may be missing from the usage. `exit_reason` is what `account_game` reads (UNKNOWN for
  a run killed mid-play).

The git state is the one the run started from, given as arguments (`--git-commit`,
`--git-dirty`): the checkout may have moved on since the run. `started_utc` is
`--started-utc` if given. Else it is the scratch folder's creation time, where the system
records it (Windows does) and it lies between the run ID's time and the scratch folder's
oldest file: the launcher takes its own start right after it makes that folder (`execute`).
Else it is the paid-run lock's `started_utc` if the lock names this run, else the time in the
run ID. The last two are taken before the paid checks, so a little before the harness
started. `accounted_after_kill.started_utc_from` says which it was. A start earlier than the
run ID's time is refused.

Run it only once no ARC run is still going, the harness's python process included: killing
the launcher (or `uv run`) alone can leave that process running. Writing needs
`--harness-ended`, the operator's word that this was checked. A scratch folder that has been
quiet for 15 minutes does not show it, since a model request with no timeout can stall for
hours. It refuses (exit 2, nothing written) when: the run folder already has meta.json;
costs.csv already has a row of this run;
the scratch folder has no single harness run with step files, or its config is not the
frozen profile's, or its game is not the plan's, or a file in it is older than the run's
start; a file in the scratch folder was written less than 15 minutes ago, unless
`--harness-ended` says the operator checked that the harness has ended; it would write and
`--harness-ended` is not given; the start is earlier
than the run ID's time; the paid-run lock still names this run and its process may still be
running, or the lock names a different run, or it is a lock the launcher kept (the lock's
check covers the launcher's process only); the hold record names this run; the run's spend
reservation disagrees with the arguments; the run would need a hold (it ended COST_CAP or its
list cost passed its harness guard: stop and ask the researcher); for arc_g50t and arc_repeat,
the run folder that the launcher makes before a run is missing, or the order (R14's,
`run_path.check_g50t_files`, or R16's, `run_path.check_repeat_files`, on the other runs only)
would not have let the run start. R16's last start time is compared with the run's own start,
the time in its run ID, not with the time now. A run killed before its first saved step has no
step files, so it is refused: arc/README.md says what to do with one of R16's. The tool reads
the lock, the reservation and
the hold record, and never writes, deletes or updates them or the last-run record. It never
places a hold. The last-run record therefore still names the run before, and the launcher's
check that this checkout's ledger has that run's row does not cover the killed run: its
folder and costs row must stay in the checkout that runs the rest. At the end it says what it
wrote and the operator's remaining steps: check that no run is still going, then delete the
lock file and the run's spend reservation by hand.

`--check` does every check, prints the costs row it would write, and writes nothing. It does
not need `--harness-ended` unless a scratch file is less than 15 minutes old.
Exit codes: 0 done (or checked), 1 failed while writing (it says what was written), 2 refused.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from arc import apply_patches as ap
from arc import config_hash as freeze
from arc import pricing, r16
from arc import run_path as rp
from arc import run_path_inner as inner
from common import approval, costs, hold, paidlock, runmeta

TOOL = "arc/account_killed.py"
START_SLACK_S = 2.0          # a scratch file may not be older than the run's start
QUIET_S = 15 * 60            # a scratch file newer than this: the harness may still be running
IN_FLIGHT = ("a model request in flight when the run was killed has no record in the harness "
             "files, so if the provider billed it, the usage and cost here leave it out")


class Refused(RuntimeError):
    pass


class _NoKeysNeeded(dict):
    """`make_plan` checks that the run's key variables are set. This tool makes no call and
    reads no key, so every name reads as set."""

    def get(self, key, default=None):
        return "not-needed"


def parse_args(argv: Sequence[str]) -> tuple[argparse.Namespace, argparse.Namespace]:
    argv = list(argv)
    if "--" not in argv and not {"-h", "--help"} & set(argv):
        raise Refused("give the run's own arc.run_path arguments after `--`")
    cut = argv.index("--") if "--" in argv else len(argv)
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--run-id", required=True, help="the killed run's run_id")
    p.add_argument("--scratch", required=True, type=Path,
                   help="the run's harness scratch folder (arcrun-* in the temporary folder)")
    p.add_argument("--git-commit", required=True, help="the commit the run started from")
    p.add_argument("--git-dirty", required=True, choices=("true", "false"),
                   help="whether tracked files differed from it when the run started")
    p.add_argument("--cause", required=True, help="what killed the launcher, in a few words")
    p.add_argument("--started-utc", help="the run's start (default: the scratch folder's "
                                         "creation time if plausible, else the lock's if it "
                                         "names this run, else the run ID's time)")
    p.add_argument("--harness-ended", action="store_true",
                   help="the operator checked that no ARC run is still going, the harness's "
                        "python process included (needed to write, and for --check while a "
                        f"scratch file is less than {QUIET_S // 60} minutes old)")
    p.add_argument("--check", action="store_true", help="check and print; write nothing")
    p.add_argument("--repo", type=Path, default=runmeta.REPO_ROOT,
                   help="the checkout the run was started from (default: this one)")
    p.add_argument("--results", type=Path, help="default: <repo>/results")
    p.add_argument("--raw", type=Path, help="default: <results>/raw")
    p.add_argument("--costs", type=Path, help="default: <results>/costs.csv")
    p.add_argument("--freeze", type=Path, help="default: <repo>/arc/config_freeze.json")
    p.add_argument("--lock", type=Path,
                   help="the ARC paid-run lock (default: in the repo's git common directory)")
    opts = p.parse_args(argv[:cut])
    launcher = rp.parse_args(argv[cut + 1:])
    return opts, launcher


def paths_of(opts: argparse.Namespace) -> rp.Paths:
    repo = opts.repo.resolve()
    results = opts.results or repo / "results"
    return rp.Paths(repo=repo, costs=opts.costs or results / "costs.csv", results=results,
                    raw=opts.raw or results / "raw",
                    freeze=opts.freeze or repo / rp.FREEZE_GIT_PATH, lock=opts.lock)


def _utc(value: str, what: str) -> datetime:
    try:
        t = datetime.fromisoformat(value)
    except ValueError:
        raise Refused(f"{what} {value!r} is not an ISO time") from None
    if t.tzinfo is None:
        raise Refused(f"{what} {value!r} has no time zone")
    return t.astimezone(UTC)


def _iso(t: datetime) -> str:
    return t.astimezone(UTC).isoformat(timespec="seconds")


def _git(repo: Path, *args: str) -> str | None:
    try:
        return runmeta.run_git(*args, repo=repo)
    except (OSError, subprocess.CalledProcessError):
        return None


@dataclasses.dataclass
class Accounted:
    """Everything the tool will write, built and checked before anything is written."""
    plan: rp.Plan
    paths: rp.Paths
    scratch: Path
    lock: Path
    lock_info: dict | None
    row: dict
    acct: rp.Accounting
    record: dict
    git: dict
    phase: str
    started: str
    finished: str
    added: dict
    out_dir: Path
    raw_dir: Path
    price: pricing.Price


def build(opts: argparse.Namespace, launcher: argparse.Namespace, paths: rp.Paths, *,
          now: datetime | None = None) -> Accounted:
    """Every check, and what would be written. Raises Refused; writes nothing."""
    run_id = str(opts.run_id)
    if rp.run_id_parts(run_id) is None:
        raise Refused(f"--run-id {run_id!r} is not a game run's ID (<UTC>-<profile>-<game>-"
                      f"s<seed>)")
    cause = " ".join(str(opts.cause).split())
    if not cause or "approved_block" in cause:
        raise Refused("--cause must be a few words on one line, without 'approved_block' (the "
                      "costs row's notes carry the block's tag)")
    if launcher.acceptance_check:
        raise Refused("this tool accounts for game runs only, not an acceptance check")
    run_start = datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)

    # The plan, as the launcher made it at the run's start.
    try:
        record = freeze.load_record(paths.freeze)
        plan = rp.make_plan(launcher, record, today=run_start.date(), environ=_NoKeysNeeded(),
                            now=run_start)
    except (rp.Refused, freeze.FreezeError) as e:
        raise Refused(f"the run's launcher arguments: {e}") from None
    if plan.run_id != run_id:
        raise Refused(f"the launcher arguments give run ID {plan.run_id}, not {run_id}: give "
                      f"the arguments the run was started with")
    problems = freeze.record_problems(record, ap.patch_files())
    if problems:
        raise Refused(f"{paths.freeze} does not match arc/patches: {'; '.join(problems)}")

    # The git state the run started from, and the files at that commit.
    try:
        git = runmeta.check_git_state({"git_commit": opts.git_commit,
                                       "git_dirty": opts.git_dirty == "true"})
    except ValueError as e:
        raise Refused(f"--git-commit / --git-dirty: {e}") from None
    commit = git["git_commit"]
    if _git(paths.repo, "cat-file", "-e", f"{commit}^{{commit}}") is None:
        raise Refused(f"--git-commit {commit} is not a commit of {paths.repo}")
    then = _git(paths.repo, "show", f"{commit}:{rp.FREEZE_GIT_PATH}")
    try:
        if then is None or json.loads(then) != record:
            raise ValueError
    except ValueError:
        raise Refused(f"{rp.FREEZE_GIT_PATH} at the run's commit {commit[:12]} differs from "
                      f"{paths.freeze}: account the run from a checkout whose freeze record "
                      f"is the one the run played") from None
    prereg = _git(paths.repo, "show", f"{commit}:PREREG.md")
    if prereg is None:
        raise Refused(f"cannot read PREREG.md at the run's commit {commit[:12]}")

    # The block and the phase, as the paid guard read them.
    phase = costs.phase_of(plan.experiment)
    if phase not in costs.PHASE_CAPS:
        raise Refused(f"experiment {plan.experiment!r} has no budget phase in common/costs.py")
    try:
        decisions = (paths.repo / approval.DECISIONS_MD).read_text(encoding="utf-8")
    except OSError as e:
        raise Refused(f"cannot read {approval.DECISIONS_MD}: {e}") from None
    if not any(plan.experiment in a.experiments
               for a in approval.approvals_in(decisions, plan.approved_block)):
        raise Refused(f"{approval.DECISIONS_MD} has no approval line of block "
                      f"{plan.approved_block} that lists {plan.experiment}")

    # Nothing of this run is written yet.
    out_dir = paths.results / plan.experiment / run_id
    raw_dir = paths.raw / plan.experiment / run_id
    if (out_dir / "meta.json").exists():
        raise Refused(f"{out_dir / 'meta.json'} exists: the run is accounted for already")
    try:
        rows = costs.read_rows(paths.costs)
    except (OSError, ValueError) as e:
        raise Refused(f"cannot read {paths.costs}: {e}") from None
    if any(r.get("run_id") == run_id for r in rows):
        raise Refused(f"{paths.costs} has a row of run {run_id} already")
    if plan.experiment in rp.ORDERED_EXPERIMENTS:
        if not out_dir.is_dir():
            raise Refused(f"{out_dir} does not exist. The launcher makes an {plan.experiment} "
                          f"run's folder before the run starts, so this run did not start "
                          f"there: stop and ask the researcher")
        _check_order(plan, paths)
    try:
        rp.check_r7_files(plan, paths)
    except rp.Refused as e:
        raise Refused(str(e)) from None

    # The lock directory, read only.
    try:
        lock = paths.lock or paidlock.lock_path(paths.repo, rp.STREAM)
    except paidlock.LockHeld as e:
        raise Refused(str(e)) from None
    lock_info = _lock_info(lock, run_id)
    try:
        holds = [h for h in hold.read_holds(lock) if h.run_id == run_id]
    except (hold.HoldRecordError, OSError) as e:
        raise Refused(f"cannot read the hold record: {e}") from None
    if holds:
        raise Refused(f"the hold record {hold.holds_path(lock)} names run {run_id}: stop and "
                      f"ask the researcher")
    _check_reservation(lock, plan, phase)

    # The harness files, and the run's start.
    scratch = opts.scratch
    oldest, finished = _check_scratch(scratch, plan)
    born = _birth_time(scratch)
    if opts.started_utc:
        started = _utc(opts.started_utc, "--started-utc")
        started_from = "given on the command line (--started-utc)"
    elif born is not None and run_start <= born <= oldest:
        started = born
        started_from = ("the scratch folder's creation time: the launcher takes its own start "
                        "right after it makes that folder")
    elif lock_info is not None:
        started = _utc(str(lock_info.get("started_utc")), f"the lock's started_utc ({lock})")
        started_from = ("the paid-run lock's started_utc, taken before the paid checks, so a "
                        "little before the harness started")
    else:
        # No lock (already deleted): the run ID's own time, when make_plan built it.
        started = run_start
        started_from = ("the run ID's time, when the launcher built the plan, before the paid "
                        "checks, so a little before the harness started (no lock named the run)")
    if started < run_start:
        raise Refused(f"the run's start, {_iso(started)} ({started_from}), is earlier than its "
                      f"run ID's time, {_iso(run_start)}, when the launcher built the plan")
    if oldest < started - timedelta(seconds=START_SLACK_S):
        raise Refused(f"a file in {scratch} is older than the run's start ({_iso(started)}): "
                      f"is this the run's scratch folder?")
    ending = rp.cost_cap_ending(scratch)
    if ending is not None:
        raise Refused(f"the run's harness files show a hold ({ending}): it ended COST_CAP or "
                      f"passed its harness cost guard. Stop and ask the researcher")
    price = pricing.price_for(plan.model, pricing.TIER, on=run_start.date())
    with tempfile.TemporaryDirectory(prefix="arckilled-") as tmp:
        rp.collect_outputs(scratch, Path(tmp))
        acct = rp.account_game(plan, Path(tmp), price)
    if not acct.any_call:
        raise Refused("the harness files record no model call: there is nothing to account")
    if rp.accounted_cost_cap(plan, acct) is not None:
        raise Refused(f"the run's list cost ${acct.cost_list:.2f} passed its harness cost guard "
                      f"of ${plan.cost_cap_usd:.2f}, or it ended COST_CAP: it needs a hold. "
                      f"Stop and ask the researcher")

    now = now or datetime.now(UTC)
    if now - finished < timedelta(seconds=QUIET_S) and not opts.harness_ended:
        raise Refused(f"a file in {scratch} was written at {_iso(finished)}, less than "
                      f"{QUIET_S // 60} minutes ago, so the harness may still be running. Check "
                      f"that no ARC run is still going, the harness's python process included, "
                      f"then give --harness-ended")
    if not opts.check and not opts.harness_ended:
        raise Refused(f"writing needs --harness-ended: check first that no ARC run is still "
                      f"going, the harness's python process included. A scratch folder quiet "
                      f"for {QUIET_S // 60} minutes does not show it, since a model request "
                      f"with no timeout can stall for hours")
    accounted = _iso(now)
    row = rp.costs_row(plan, acct, git=git)
    row["notes"] = (f"{row['notes']}; accounted after a kill by {TOOL} on {accounted[:10]} "
                    f"({cause}); a request in flight at the kill may be missing")
    added = {
        "prereg_version": runmeta.prereg_version_in(prereg),
        "accounted_after_kill": {
            "by": TOOL,
            "cause": cause,
            "accounted_utc": accounted,
            "last_activity_utc": _iso(finished),
            "scratch_folder": scratch.name,
            "what": ("the launcher was killed before its accounting ran, so it wrote no costs "
                     "row and no meta.json. This tool wrote both, and the copy in results/raw/, "
                     "from the harness files in the run's scratch folder, with the launcher's "
                     "own code"),
            "missing": IN_FLIGHT,
            "started_utc_from": started_from,
            "finished_utc_from": ("the newest modification time among the scratch folder's "
                                  "files (the run's last recorded activity)"),
            "git_state_from": "the command line (--git-commit, --git-dirty)",
            "prereg_version_from": "PREREG.md at the run's commit",
            "sdk_versions_from": "this environment's, when the run was accounted for",
            "costs_row_timestamp": "the time of the accounting",
        },
    }
    if plan.experiment == r16.EXPERIMENT:
        # As the launcher's own meta.json of such a run. Its watch died with the launcher, so
        # how long the PC slept is not known.
        added |= {"stalled": None, "slept": None}
    return Accounted(plan=plan, paths=paths, scratch=scratch, lock=lock, lock_info=lock_info,
                     row=row, acct=acct, record=record, git=git, phase=phase,
                     started=_iso(started), finished=_iso(finished), added=added,
                     out_dir=out_dir, raw_dir=raw_dir, price=price)


def _check_order(plan: rp.Plan, paths: rp.Paths) -> None:
    """The order and re-run rule of R14 (`run_path.check_g50t_files`) or R16
    (`run_path.check_repeat_files`) on the other runs: would the launcher have let this run
    start? The run's own folder, without meta.json, is left out, as it was when the run
    started. R16 also reads, from the raw folder as it is, the harness log of the run before."""
    repeat = plan.experiment == r16.EXPERIMENT
    with tempfile.TemporaryDirectory(prefix="arckilled-order-") as tmp:
        for run_dir in (paths.results / plan.experiment).glob("*"):
            if not run_dir.is_dir() or run_dir.name == plan.run_id:
                continue
            copy = Path(tmp) / plan.experiment / run_dir.name
            copy.mkdir(parents=True)
            for name in ("meta.json", "scorecard.json"):
                if (run_dir / name).is_file():
                    shutil.copyfile(run_dir / name, copy / name)
        other_runs = dataclasses.replace(paths, results=Path(tmp))
        try:
            (rp.check_repeat_files if repeat else rp.check_g50t_files)(plan, other_runs)
        except rp.Refused as e:
            raise Refused(f"{'R16' if repeat else 'R14'}'s order would not have let this run "
                          f"start: {e}") from None


def _lock_info(lock: Path, run_id: str) -> dict | None:
    """The lock's contents if it names this run and its process has ended; None if there is no
    lock. Refuses otherwise."""
    if not lock.exists():
        return None
    try:
        info = json.loads(lock.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Refused(f"cannot read the paid-run lock {lock}: {e}") from None
    if not isinstance(info, dict):
        raise Refused(f"the paid-run lock {lock} is not a JSON object")
    if info.get("run_id") != run_id:
        raise Refused(f"the paid-run lock {lock} names run {info.get('run_id')!r}, not "
                      f"{run_id}: stop and ask the researcher")
    alive = paidlock.holder_alive(info)
    if alive is not None:
        raise Refused(f"the paid-run lock {lock} names this run, and {alive}. Account for a run "
                      f"only once its launcher has ended")
    if info.get("kept_because") or info.get(paidlock.HOLD_NOT_RECORDED):
        raise Refused(f"the launcher kept the lock {lock} after its accounting failed "
                      f"({info.get('kept_because')}). That is not a killed launcher: follow "
                      f"the lock's reason, or stop and ask the researcher")
    return info


def _check_reservation(lock: Path, plan: rp.Plan, phase: str) -> None:
    """The run's spend reservation, if it is there, must say what the arguments say."""
    path = paidlock.reservation_path(lock, rp.STREAM)
    if not path.exists():
        return
    try:
        res = json.loads(path.read_text(encoding="utf-8"))
        planned = Decimal(str(res.get("planned_usd")))
    except (OSError, ValueError, InvalidOperation) as e:
        raise Refused(f"cannot read the spend reservation {path}: {e}") from None
    if res.get("run_id") != plan.run_id:
        return
    got = (res.get("approved_block"), res.get("experiment"), res.get("phase"), planned)
    want = (plan.approved_block, plan.experiment, phase, Decimal(str(plan.planned_usd)))
    if got != want:
        raise Refused(f"the run's spend reservation {path} records block, experiment, phase "
                      f"and planned spend {got}, not {want}: check the launcher arguments")


def _birth_time(scratch: Path) -> datetime | None:
    """The scratch folder's creation time, where the system records it (`st_birthtime`:
    Windows, macOS), else None."""
    try:
        born = getattr(scratch.stat(), "st_birthtime", None)
    except OSError:
        return None
    return None if born is None else datetime.fromtimestamp(born, UTC)


def _check_scratch(scratch: Path, plan: rp.Plan) -> tuple[datetime, datetime]:
    """The scratch folder holds this run's harness files: one harness run with step files,
    the plan's game and the frozen profile's config. Returns the oldest and the newest
    modification time of its files (`build` checks the oldest against the run's start)."""
    if not scratch.is_dir():
        raise Refused(f"the scratch folder {scratch} does not exist")
    runs = sorted(p.parent for p in (scratch / "recordings").glob("*/run_meta.json"))
    early = (". If it was killed before its first saved step, see R16 in arc/README.md"
             if plan.experiment == r16.EXPERIMENT else "")
    if len(runs) != 1:
        raise Refused(f"{scratch} holds {len(runs)} harness runs (recordings/*/run_meta.json), "
                      f"not one{early}")
    if not list(runs[0].glob("step_*.json")):
        raise Refused(f"{runs[0]} has no harness step files (step_*.json){early}")
    meta = rp._read_json(runs[0] / "run_meta.json")
    game = meta.get("game_id") if isinstance(meta, dict) else None
    if game is not None and game != plan.game:
        raise Refused(f"the harness run is of game {game}, not {plan.game}")
    config = rp._read_json(scratch / "out" / "config.json")
    (label,) = plan.labels
    if not isinstance(config, dict) or runmeta.config_hash(config) != (
            plan.profiles[label]["sha256"]):
        raise Refused(f"{scratch / 'out' / 'config.json'} is missing or is not the frozen "
                      f"{label} profile")
    files = [p for p in scratch.rglob("*") if p.is_file()]
    times = [p.stat().st_mtime for p in files]
    return datetime.fromtimestamp(min(times), UTC), datetime.fromtimestamp(max(times), UTC)


def write(a: Accounted, done: list[str]) -> None:
    """Write the copy, the costs row, meta.json and the scorecard, in that order, adding each
    to `done`. Raises on failure (the caller then says what was written)."""
    rp.collect_outputs(a.scratch, a.raw_dir)
    done.append(f"the harness files copied to {a.raw_dir}")
    acct = rp.account_game(a.plan, a.raw_dir, a.price)
    if (acct.cost_list, acct.cost_billed, acct.n_calls) != (
            a.acct.cost_list, a.acct.cost_billed, a.acct.n_calls):
        raise RuntimeError(f"the copy in {a.raw_dir} accounts differently from the scratch "
                           f"folder")
    if any(r.get("run_id") == a.plan.run_id for r in costs.read_rows(a.paths.costs)):
        raise RuntimeError(f"{a.paths.costs} got a row of run {a.plan.run_id} meanwhile")
    costs.append_row(a.row, a.paths.costs)
    done.append(f"the costs row appended to {a.paths.costs}")
    harness = rp.Harness(worktree=Path(), commit=a.record["patched_commit"],
                         tree=a.record["patched_tree"],
                         series_sha256=a.record["patch_series"]["sha256"])
    granted: Any = SimpleNamespace(phase=a.phase)   # write_meta reads only the phase
    meta = rp.write_meta(a.plan, acct, harness, granted, out_dir=a.out_dir, raw_dir=a.raw_dir,
                         started=a.started, row=a.row, record=a.record, hold_placed=False,
                         git=a.git, finished=a.finished, added=a.added, repo=a.paths.repo)
    done.append(f"{meta}")
    committed = [meta]
    if not a.plan.blinded:
        scorecard = (rp._read_json(a.raw_dir / inner.RESULT_FILE) or {}).get("scorecard")
        if scorecard is not None:
            path = a.out_dir / "scorecard.json"
            path.write_text(json.dumps(inner.scrub(scorecard), indent=2) + "\n",
                            encoding="utf-8", newline="\n")
            committed.append(path)
            done.append(f"{path}")
    for path in committed:
        rp.redact_keys(path, [os.environ.get(k, "") for k in a.plan.key_names])


def summary(a: Accounted) -> str:
    acct, plan = a.acct, a.plan
    ending = rp.shown_ending(plan, acct.exit_reason)
    return "\n".join([
        f"{plan.describe()} (run {plan.run_id}), killed before its accounting",
        f"  started {a.started}, last activity {a.finished}; exit reason {ending}",
        (f"  cost: list ${acct.cost_list:.6f}, billed estimate ${acct.cost_billed:.6f} "
         f"(planned ${plan.planned_usd:.2f})"),
        (f"  model calls: {acct.n_calls} ({acct.n_http_requests} HTTP requests); median "
         f"latency {acct.latency.get('median_s')} s; tiers served {acct.tiers_served}"),
        f"  git: {a.git['git_commit']} dirty={a.git['git_dirty']}; phase {a.phase}",
        f"  costs row notes: {a.row['notes']}",
        f"  {IN_FLIGHT}"])


def remaining_steps(a: Accounted) -> str:
    reservation = paidlock.reservation_path(a.lock, rp.STREAM)
    last = paidlock.last_run_path(a.lock, rp.STREAM)
    pid = (a.lock_info or {}).get("pid")
    return "\n".join([
        (f"Not touched: the lock {a.lock}, the spend reservation {reservation}, the last-run "
         f"record {last} (this tool does not update it, so keep this run's folder and costs "
         f"row in the checkout that runs the rest) and the hold record."),
        "The operator's remaining steps:",
        ("  1. Check that no ARC run is still going"
         + (f" (process {pid}, which took the lock, has ended)." if pid else ".")),
        (f"  2. Check that {a.paths.costs} has this run's row. Then delete by hand the lock "
         f"file {a.lock} and the run's spend reservation {reservation}, if they are there."),
        (f"  3. Commit the costs row and {a.out_dir} with the run's other results. The scratch "
         f"folder {a.scratch} may be deleted once its copy in {a.raw_dir} is checked.")])


def main(argv: Sequence[str] | None = None, *, now: datetime | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        opts, launcher = parse_args(argv)
        a = build(opts, launcher, paths_of(opts), now=now)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(summary(a))
    if opts.check:
        print("The costs row it would write:\n" + json.dumps(a.row, indent=2))
        print("Before writing, check that no ARC run is still going, the harness's python "
              "process included, then run again with --harness-ended in place of --check.")
        print("--check: nothing written")
        return 0
    done: list[str] = []
    try:
        write(a, done)
    except Exception as e:  # noqa: BLE001 - say what was written before the failure
        print(f"ERROR: {type(e).__name__}: {e}. Written before the failure: "
              f"{'; '.join(done) or 'nothing'}. Stop and ask the researcher", file=sys.stderr)
        return 1
    print("Written:\n" + "\n".join(f"  {x}" for x in done))
    print(remaining_steps(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

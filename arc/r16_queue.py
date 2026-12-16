"""Start amendment R16's repeat runs one after another (PREREG §17.16), each through the guarded
launcher (arc/run_path.py).

    uv run --env-file .env python -m arc.r16_queue [--max-runs N] [--dry-run]

Each round asks `arc.r16.next_run` which run comes next, prints it, and starts
`python -m arc.run_path` for it as a child process. This file checks nothing about money. The
launcher does, for every run: the block's approval line, the caps, the lock, the hold, the
frozen PREREG and the order again. PERSISTGYM_ALLOW_PAID=1 must be set in the environment the
queue is started from. The queue refuses to start without it, and never sets it.

It waits, and says so (Ctrl+C ends a wait, and the queue):
* before a re-run, until `RERUN_WAIT` after the run it replaces ended, so that an outage does
  not use up a run and its only re-run within a minute;
* for `RETRY_WAIT` after a launch that played nothing: the launcher refused (exit 2, for
  instance a fetch from GitHub that failed), or the model sent no reply at all, which is not a
  run (`r16.no_reply`). Then it tries what comes next again, `MAX_RETRIES` times in a row. A
  run that played resets that count.

It stops, and says why and what the operator can do, when:
* the pause file `PAUSE` is in results/raw/ (checked between runs only);
* all runs are done, `--max-runs` runs were played, or the next one could only start after
  `r16.LAST_START`;
* the runs on disk do not say what comes next (`r16.Stop`);
* the last of those tries played nothing either. A run that reached D22's guard places a hold,
  so the queue ends this way unless the researcher clears it in that time;
* the launcher left no new run folder with a meta.json and did not refuse, so it can never loop
  on a failure;
* a re-run was ended by an outside cause too. Something around the runs is then likely broken,
  and going on would use up one seed after another;
* the operator pressed Ctrl+C. It reaches the launcher and the harness too. The queue waits
  for the launcher to account for its run and never kills it.
Which run comes next is read from the files each time, so starting the queue again goes on
where it stopped. Nothing here reads a score, and no result stops it.

While it runs it asks Windows not to sleep. Closing the lid, a restart or a Windows update can
still end a run: arc/account_killed.py then accounts for it before the queue goes on. It also
turns off QuickEdit in its console window, because there a click selects text and freezes every
process that writes to the window, and the launcher's stall stop would kill a working run.

Exit codes: 0 nothing is left to do now (done, `--max-runs`, `--dry-run`); 1 it stopped and
the operator has to look; 2 refused before the first run.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import os
import shlex
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime, timedelta

from arc import r16
from arc import run_path as rp
from common import approval

RERUN_WAIT = timedelta(minutes=30)     # from the end of a run to its re-run
RETRY_WAIT = timedelta(minutes=20)     # after a launch that played nothing
MAX_RETRIES = 3                        # such tries in a row, after the first launch
POLL_S = 1.0                           # for the child process
WAIT_POLL_S = 30.0                     # a wait looks at the clock this often
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001   # SetThreadExecutionState
ENABLE_QUICK_EDIT_MODE, ENABLE_EXTENDED_FLAGS = 0x40, 0x80           # SetConsoleMode
PAUSE = "r16_pause"         # make this file in results/raw/ to stop after the run that is going
AGAIN = "Then start the queue again: it goes on where it stopped."


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--max-runs", type=int, metavar="N",
                   help="stop after N runs that played, re-runs included (default: no limit)")
    p.add_argument("--dry-run", action="store_true",
                   help="print the next run's command and start nothing")
    args = p.parse_args(argv)
    if args.max_runs is not None and args.max_runs < 1:
        p.error("--max-runs must be at least 1")
    return args


def launcher_args(coming: r16.Next) -> list[str]:
    """The arguments after `python` that start `coming` with the guarded launcher."""
    return ["-m", "arc.run_path", "--approved-block", r16.BLOCK, "--experiment",
            r16.EXPERIMENT, "--config", coming.arm, "--game", coming.game, "--seed",
            str(coming.seed), "--planned-usd", f"{rp.COUNTED_RUN_COST_GUARD_USD:g}",
            *(["--rerun-of", coming.rerun_of] if coming.rerun_of else [])]


@contextlib.contextmanager
def keep_awake() -> Iterator[None]:
    """Keep Windows from going to sleep by itself inside the block (the display may turn
    off). Does nothing on other systems."""
    if sys.platform != "win32":
        yield
        return
    set_state = ctypes.WinDLL("kernel32").SetThreadExecutionState
    set_state.argtypes, set_state.restype = [ctypes.c_uint], ctypes.c_uint
    if not set_state(ES_CONTINUOUS | ES_SYSTEM_REQUIRED):
        print("warning: could not keep Windows awake. Check the power settings",
              file=sys.stderr, flush=True)
    try:
        yield
    finally:
        set_state(ES_CONTINUOUS)


@contextlib.contextmanager
def no_quick_edit() -> Iterator[None]:
    """Turn off QuickEdit in this process's console window inside the block, and put the old
    mode back at the end. Does nothing without a console and on other systems."""
    if sys.platform != "win32":
        yield
        return
    import msvcrt
    try:
        console = os.open("CONIN$", os.O_RDWR)
    except OSError:
        yield
        return
    kernel32, old = ctypes.WinDLL("kernel32"), ctypes.c_uint()
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(console))
    try:
        known = kernel32.GetConsoleMode(handle, ctypes.byref(old))
        if known:
            kernel32.SetConsoleMode(handle, ctypes.c_uint(
                (old.value | ENABLE_EXTENDED_FLAGS) & ~ENABLE_QUICK_EDIT_MODE))
        yield
    finally:
        if known:
            kernel32.SetConsoleMode(handle, old)
        os.close(console)


def wait_until(start: datetime, since: str) -> bool:
    """Wait until `start`, if it is still to come, and say so. False if Ctrl+C ended the wait.
    It looks at the clock again and again, so a PC that slept does not make it longer."""
    if start > datetime.now(UTC):
        print(f"queue: waiting until {start:%Y-%m-%d %H:%M} UTC, {since}. Ctrl+C stops the queue",
              flush=True)
    try:
        while (left := (start - datetime.now(UTC)).total_seconds()) > 0:
            time.sleep(min(left, WAIT_POLL_S))
    except KeyboardInterrupt:
        return False
    return True


def run_child(command: list[str], cwd: str) -> tuple[int, bool]:
    """(exit code, whether Ctrl+C was pressed) of `command`, run in `cwd` with this process's
    environment. Ctrl+C reaches the child by itself, so this only keeps waiting for it."""
    interrupted = False
    proc = subprocess.Popen(command, cwd=cwd)
    while True:
        try:
            return proc.wait(timeout=POLL_S), interrupted
        except subprocess.TimeoutExpired:
            continue
        except KeyboardInterrupt:
            interrupted = True
            print("queue: interrupted. Waiting for the launcher to account for its run",
                  file=sys.stderr, flush=True)


def _minutes(wait: timedelta) -> str:
    return f"{wait.total_seconds() / 60:.0f} minutes"


def accounted(paths: rp.Paths) -> dict[str, dict]:
    """The runs with a meta.json in results/arc_repeat/, by run ID."""
    return {m["run_id"]: m for m in r16.metas_in(paths.results / r16.EXPERIMENT)}


def launch(coming: r16.Next, paths: rp.Paths) -> tuple[int, bool, dict | None]:
    """Start `coming` with the launcher and wait for it: (its exit code, whether Ctrl+C was
    pressed, the meta.json of the run it left, None if it left none)."""
    before = accounted(paths)
    code, interrupted = run_child([sys.executable, *launcher_args(coming)], str(paths.repo))
    new = [m for run_id, m in accounted(paths).items() if run_id not in before]
    return code, interrupted, new[-1] if new else None


def stop_after(coming: r16.Next, code: int, interrupted: bool, run: dict | None,
               paths: rp.Paths) -> str | None:
    """Why the queue stops at once after a launch, or None."""
    if interrupted:
        return ("Ctrl+C. " + (f"Run {run['run_id']} is accounted for." if run else
                              "The launcher wrote no meta.json: read its messages above.")
                + " Start the queue again to go on.")
    if run is None and code != 2:
        return (f"the launcher ended with exit code {code} and left no new run with a meta.json. "
                f"Read its messages above. If it was killed, account for its run with "
                f"arc/account_killed.py. {AGAIN}")
    if (run and coming.rerun_of and not r16.no_reply(run)
            and r16.verdict_on_disk(run, paths.results, paths.raw).cause == r16.OUTSIDE):
        return (f"the re-run {run['run_id']} was ended by an outside cause too, so this seed is "
                f"missing. Find out what keeps ending the runs. {AGAIN}")
    return None


def nothing_played(run: dict | None) -> str | None:
    """What happened if the launch played nothing, None if it played."""
    if run is None:
        return "the launcher refused the run (its message is above)"
    if r16.no_reply(run):
        return f"{run['run_id']} got no reply from the model at all, so it does not count as a run"
    return None


def run_queue(paths: rp.Paths, *, max_runs: int | None, dry_run: bool) -> tuple[int, str]:
    """Start runs until something stops the queue. (exit code, why it stopped)."""
    played = tries = 0
    start, since = datetime.now(UTC), ""       # when the next launch may start
    while True:
        coming = r16.next_run(paths.results, paths.raw, paths.costs)
        if coming is None:
            return 0, (f"all {len(r16.ORDER)} runs of R16 are done. Commit their results and read "
                       f"them with analysis/r16.py.")
        print(f"\nqueue: next is {coming.arm} on {coming.game}, seed {coming.seed} "
              f"({coming.why})", flush=True)
        if coming.rerun_of and not tries:      # what ended the run may still be going on
            ended = datetime.fromisoformat(accounted(paths)[coming.rerun_of]["finished_utc"])
            start = ended + RERUN_WAIT
            since = f"{_minutes(RERUN_WAIT)} after the run it re-runs ended"
        if max(start, datetime.now(UTC)) > r16.LAST_START:
            return 1, (f"no run starts after {r16.LAST_START:%Y-%m-%d %H:%M} UTC. The runs not "
                       f"made stay missing (analysis/r16.py --closed).")
        if dry_run:
            print(f"  uv run --env-file .env python {shlex.join(launcher_args(coming))}")
            return 0, "--dry-run starts nothing."
        if (paths.raw / PAUSE).exists():
            return 0, (f"{paths.raw / PAUSE} asks for a pause. Delete that file and start the "
                       f"queue again to go on.")
        if max_runs is not None and played >= max_runs:
            return 0, f"--max-runs {max_runs} reached. Start the queue again to go on."
        if not wait_until(start, since):
            return 1, "Ctrl+C. No run was going. Start the queue again to go on."

        code, interrupted, run = launch(coming, paths)
        why = stop_after(coming, code, interrupted, run, paths)
        if why is not None:
            return 1, why
        nothing = nothing_played(run)
        if nothing is None:
            played, tries = played + 1, 0
            continue
        if tries == MAX_RETRIES:
            return 1, (f"{nothing}. That was try {tries} of {MAX_RETRIES}. Settle what the "
                       f"messages above say (an approval, a hold, a key, the network, ARC's "
                       f"site). {AGAIN}")
        tries += 1
        start = datetime.now(UTC) + RETRY_WAIT
        since = f"{_minutes(RETRY_WAIT)} after the last try"
        print(f"queue: {nothing}. Nothing was played. Try {tries} of {MAX_RETRIES} comes next",
              flush=True)


def main(argv: Sequence[str] | None = None, *, paths: rp.Paths | None = None) -> int:
    args = parse_args(argv)
    if not args.dry_run and os.environ.get(approval.ALLOW_ENV) != "1":
        print(f"refused: paid calls are off. Set {approval.ALLOW_ENV}=1 for this command only, "
              f"once block {r16.BLOCK} is approved", file=sys.stderr)
        return 2
    try:
        with contextlib.ExitStack() as pc:
            if not args.dry_run:
                pc.enter_context(keep_awake())
                pc.enter_context(no_quick_edit())
            code, why = run_queue(paths or rp.Paths(), max_runs=args.max_runs,
                                  dry_run=args.dry_run)
    except r16.Stop as e:
        code, why = 1, (f"{e}. (If a run is going now in another terminal, that folder is its: "
                        f"wait for it to end.)")
    except KeyboardInterrupt:
        code, why = 1, ("Ctrl+C. Check that no launcher is still going before the queue is "
                        "started again.")
    print(f"\nqueue stopped: {why}", file=sys.stderr if code else sys.stdout, flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

"""arc/r16_queue.py, which starts amendment R16's runs one after another. The launcher is never
started for real: its child process is replaced by a fake that leaves a run on disk, or by
`run_path.main` itself with the harness mocked as in arc/test_run_path_r16.py."""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from arc import r16
from arc import r16_queue as q
from arc import run_path as rp
from arc.test_r16_design import NO_REPLY, put_first, put_run, run_id
from arc.test_run_path import _holds, _plan, _Proc, isolated_env  # noqa: F401 - a fixture
from arc.test_run_path_r16 import NOW, Clock, _bare_paths, fake_repeat, repeat_world, set_clock
from common import approval


@pytest.fixture(autouse=True)
def quiet_machine(monkeypatch):
    """No test keeps this PC awake, touches its console, waits or starts a process, and the
    clock is R16's: a sleep moves it on."""
    set_clock(monkeypatch, NOW)
    monkeypatch.setattr(q, "datetime", Clock)
    monkeypatch.setattr(q, "keep_awake", contextlib.nullcontext)
    monkeypatch.setattr(q, "no_quick_edit", contextlib.nullcontext)

    def sleep(seconds):
        assert 0 < seconds <= q.WAIT_POLL_S
        Clock.current += timedelta(seconds=seconds)
    monkeypatch.setattr(q, "time", SimpleNamespace(sleep=sleep))

    def no_child(command, cwd):
        raise AssertionError(f"started {command}")
    monkeypatch.setattr(q, "run_child", no_child)


NO_REPLY_AT_ALL = {"ending": "AGENT_ERROR", "log": NO_REPLY, "n_calls": 0, "code": 1}
OUTAGE = {"ending": "AGENT_ERROR", "log": NO_REPLY, "n_calls": 180, "code": 1}


class Launcher:
    """Stands in for the launcher's process: the i-th call does `outcomes[i]`, the endings a
    finished run can have (a dict for `put_run`; "now" as its finished_utc is the time of these
    tests), or an exit code that leaves no run. `at` has the time of each call."""

    def __init__(self, monkeypatch, paths: rp.Paths, *outcomes) -> None:
        self.paths, self.outcomes, self.started, self.at = paths, list(outcomes), [], []
        self.interrupted = False
        monkeypatch.setattr(q, "run_child", self)

    def __call__(self, command: list[str], cwd: str) -> tuple[int, bool]:
        assert command[0] == sys.executable and cwd == str(self.paths.repo)
        args = rp.parse_args(command[3:])
        self.started.append((args.game, args.config, args.seed, args.rerun_of))
        self.at.append(Clock.current)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, int):
            return outcome, self.interrupted
        outcome = dict(outcome)
        code = outcome.pop("code", 0)
        if outcome.get("finished_utc") == "now":
            outcome["finished_utc"] = Clock.current.isoformat()
        i = len(list((self.paths.results / r16.EXPERIMENT).glob("*")))
        put_run(self.paths.results, self.paths.raw,
                run_id(i, args.game, args.config, args.seed), rerun_of=args.rerun_of, **outcome)
        return code, self.interrupted


def _order(n: int) -> list[tuple]:
    return [(*unit, None) for unit in r16.ORDER[:n]]


# ── Starting ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("value", [None, "0", "true", " 1"])
def test_it_refuses_to_start_without_the_paid_switch(tmp_path, monkeypatch, capsys, value):
    if value is None:
        monkeypatch.delenv(approval.ALLOW_ENV)
    else:
        monkeypatch.setenv(approval.ALLOW_ENV, value)
    assert q.main([], paths=_bare_paths(tmp_path)) == 2
    err = capsys.readouterr().err
    assert "refused: paid calls are off. Set PERSISTGYM_ALLOW_PAID=1" in err
    assert os.environ.get(approval.ALLOW_ENV) == value            # never set by the queue


def test_a_dry_run_prints_the_next_command_and_starts_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv(approval.ALLOW_ENV)                        # it needs no switch
    for name in ("keep_awake", "no_quick_edit"):                  # and does not call these
        monkeypatch.setattr(q, name, None)
    paths = _bare_paths(tmp_path)
    assert q.main(["--dry-run"], paths=paths) == 0
    out = capsys.readouterr().out
    assert "next is S2 on ft09, seed 11 (run 1 of 21 in R16's order)" in out
    assert ("uv run --env-file .env python -m arc.run_path --approved-block 11-r16 --experiment "
            "arc_repeat --config S2 --game ft09 --seed 11 --planned-usd 120\n") in out
    assert "starts nothing" in out and not (paths.results / r16.EXPERIMENT).exists()

    first = run_id(0, *r16.ORDER[0])
    put_run(paths.results, paths.raw, first, ending="API_ERROR")
    assert q.main(["--dry-run"], paths=paths) == 0
    assert f"--seed 111 --planned-usd 120 --rerun-of {first}\n" in capsys.readouterr().out


def test_the_command_is_one_the_launcher_accepts():
    for game, arm, seed in r16.ORDER:
        args = q.launcher_args(r16.Next(game, arm, seed))
        assert args[:2] == ["-m", "arc.run_path"]
        plan = _plan(args[2:])
        assert (plan.approved_block, plan.experiment) == (r16.BLOCK, r16.EXPERIMENT)
        assert (plan.game, *plan.labels, plan.seed, plan.rerun_of) == (game, arm, seed, None)
        assert plan.planned_usd == plan.cost_cap_usd == rp.COUNTED_RUN_COST_GUARD_USD
        rerun = _plan(q.launcher_args(r16.Next(game, arm, seed + 100, plan.run_id))[2:])
        assert rerun.rerun_of == plan.run_id


@pytest.mark.parametrize("value", ["0", "-1", "x"])
def test_max_runs_must_be_a_positive_number(value, capsys):
    with pytest.raises(SystemExit) as e:
        q.main(["--max-runs", value])
    assert e.value.code == 2 and "--max-runs" in capsys.readouterr().err


# ── Going through the runs ─────────────────────────────────────────────


def test_it_starts_all_runs_in_order_and_ends_when_none_is_left(tmp_path, monkeypatch, capsys):
    """Whatever the scores: a run that ended by itself is followed by the next one, also after
    an exit code of 1."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, *[{"code": i % 2} for i in range(21)])
    assert q.main([], paths=paths) == 0
    assert launcher.started == _order(21)
    assert "queue stopped: all 21 runs of R16 are done" in capsys.readouterr().out
    assert q.main([], paths=paths) == 0 and len(launcher.started) == 21      # nothing more


def test_it_re_runs_an_outside_cause_once_and_goes_on(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {}, {"ending": "API_ERROR", "code": 1}, {}, {})
    assert q.main(["--max-runs", "4"], paths=paths) == 0
    killed = run_id(1, "ft09", "S4", 11)
    assert launcher.started == [("ft09", "S2", 11, None), ("ft09", "S4", 11, None),
                                ("ft09", "S4", 111, killed), ("ft09", "S1", 11, None)]
    out = capsys.readouterr().out
    assert f"seed 111 (the re-run of {killed}: it ended API_ERROR)" in out
    assert "next is S1 on cd82, seed 11 (run 4 of 21 in R16's order)" in out
    assert "--max-runs 4 reached" in out


def test_a_failing_machine_uses_one_re_run_not_every_seed(tmp_path, monkeypatch, capsys):
    """A re-run that an outside cause ended too stops the queue. Started again, it goes on
    with the next run of the order."""
    paths = _bare_paths(tmp_path)
    outside = {"ending": "UNKNOWN", "code": 1}
    launcher = Launcher(monkeypatch, paths, outside, outside, {}, 1)
    assert q.main([], paths=paths) == 1
    assert len(launcher.started) == 2
    assert "was ended by an outside cause too, so this seed is missing" in capsys.readouterr().err
    assert q.main([], paths=paths) == 1
    assert launcher.started[2:] == [("ft09", "S4", 11, None), ("ft09", "S1", 11, None)]


# ── Waiting, and trying again ──────────────────────────────────────────


def _minutes_between(launcher: Launcher) -> list[int]:
    return [round((b - a).total_seconds() / 60)
            for a, b in zip(launcher.at, launcher.at[1:], strict=False)]


def test_a_re_run_starts_30_minutes_after_the_run_it_re_runs_ended(tmp_path, monkeypatch, capsys):
    """An outage must not use up a run and its only re-run within a minute. The next run of
    the order follows at once."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {**OUTAGE, "finished_utc": "now"}, {}, {})
    assert q.main(["--max-runs", "3"], paths=paths) == 0
    ended = run_id(0, *r16.ORDER[0])
    assert launcher.started == [("ft09", "S2", 11, None), ("ft09", "S2", 111, ended),
                                ("ft09", "S4", 11, None)]
    assert _minutes_between(launcher) == [30, 0]
    out = capsys.readouterr().out
    assert ("queue: waiting until 2026-12-17 12:30 UTC, 30 minutes after the run it re-runs "
            "ended. Ctrl+C stops the queue") in out
    assert out.count("waiting until") == 1


def test_the_wait_counts_from_the_end_of_the_run_not_from_the_queues_start(tmp_path, monkeypatch):
    """Started again ten minutes after the run ended, the queue waits twenty. Hours later, or
    for a killed run that was accounted for the next day, it does not wait."""
    for minutes, waits in ((10, 20), (31, 0), (600, 0)):
        paths = _bare_paths(_folder(tmp_path / str(minutes)))
        monkeypatch.setattr(Clock, "current", NOW)
        put_run(paths.results, paths.raw, run_id(0, *r16.ORDER[0]), ending="UNKNOWN",
                finished_utc=(NOW - timedelta(minutes=minutes)).isoformat())
        launcher = Launcher(monkeypatch, paths, {})
        assert q.main(["--max-runs", "1"], paths=paths) == 0
        assert round((launcher.at[0] - NOW).total_seconds() / 60) == waits


def _folder(path: Path) -> Path:
    path.mkdir()
    return path


def test_a_refusal_that_passes_does_not_end_the_queue(tmp_path, monkeypatch, capsys):
    """One failed fetch at two in the morning: the same run is tried again after 20 minutes."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {}, 2, {}, {})
    assert q.main(["--max-runs", "3"], paths=paths) == 0
    assert launcher.started == [*_order(2), ("ft09", "S4", 11, None), ("ft09", "S1", 11, None)]
    assert _minutes_between(launcher) == [0, 20, 0]
    out = capsys.readouterr().out
    assert ("queue: the launcher refused the run (its message is above). Nothing was played. Try 1 "
            "of 3 comes next") in out
    assert "UTC, 20 minutes after the last try." in out


def test_four_refusals_in_a_row_stop_it(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {}, 2, 2, 2, 2)
    assert q.main([], paths=paths) == 1
    assert launcher.started == [*_order(1), *[("ft09", "S4", 11, None)] * 4]
    assert _minutes_between(launcher) == [0, 20, 20, 20]
    err = capsys.readouterr().err
    assert ("queue stopped: the launcher refused the run (its message is above). That was try 3 of "
            "3.") in err and "Then start the queue again" in err


def test_a_launch_without_one_reply_uses_up_no_run_and_no_re_run(tmp_path, monkeypatch, capsys):
    """It is not a run: the same run follows after 20 minutes, with its own seed. So does the
    same re-run, and --max-runs counts neither launch."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, NO_REPLY_AT_ALL, OUTAGE, NO_REPLY_AT_ALL, {}, {})
    assert q.main(["--max-runs", "3"], paths=paths) == 0
    ended = run_id(1, *r16.ORDER[0])
    assert launcher.started == [("ft09", "S2", 11, None), ("ft09", "S2", 11, None),
                                ("ft09", "S2", 111, ended), ("ft09", "S2", 111, ended),
                                ("ft09", "S4", 11, None)]
    assert _minutes_between(launcher) == [20, 0, 20, 0]
    first = run_id(0, *r16.ORDER[0])
    assert (f"queue: {first} got no reply from the model at all, so it does not count as a run. "
            f"Nothing was played. Try 1 of 3 comes next") in capsys.readouterr().out


def test_launches_without_a_reply_stop_it_after_three_more_tries(tmp_path, monkeypatch, capsys):
    """Refusals and launches without a reply count together, and a run that played starts the
    count again."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, 2, NO_REPLY_AT_ALL, 2, {},
                        NO_REPLY_AT_ALL, 2, NO_REPLY_AT_ALL, NO_REPLY_AT_ALL)
    assert q.main([], paths=paths) == 1
    assert launcher.started == [*[("ft09", "S2", 11, None)] * 4, *[("ft09", "S4", 11, None)] * 4]
    assert _minutes_between(launcher) == [20, 20, 20, 0, 20, 20, 20]
    err = capsys.readouterr().err
    assert "got no reply from the model at all" in err and "a key, the network, ARC's site" in err
    assert q.main(["--dry-run"], paths=paths) == 0            # no seed was lost
    assert "next is S4 on ft09, seed 11 (run 2 of 21" in capsys.readouterr().out


def test_an_exit_code_of_2_with_a_run_is_not_a_refusal(tmp_path, monkeypatch):
    """The launcher passes on the code of the harness's process, and `uv` uses 2 as well."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {"code": 2}, {"code": 2})
    assert q.main(["--max-runs", "2"], paths=paths) == 0
    assert launcher.started == _order(2) and _minutes_between(launcher) == [0]


@pytest.mark.parametrize("first, minutes", [(2, 20), (NO_REPLY_AT_ALL, 20),
                                            ({**OUTAGE, "finished_utc": "now"}, 30)])
def test_it_does_not_wait_for_a_start_that_would_be_too_late(tmp_path, monkeypatch, capsys, first,
                                                             minutes):
    for early, launches in ((timedelta(minutes=1), 2), (-timedelta(minutes=1), 1)):
        paths = _bare_paths(_folder(tmp_path / str(launches)))
        at = r16.LAST_START - timedelta(minutes=minutes) - early
        monkeypatch.setattr(Clock, "current", at)
        launcher = Launcher(monkeypatch, paths, first, 1)     # (1: the second launch ends it)
        assert q.main([], paths=paths) == 1
        assert len(launcher.started) == launches
        late = "no run starts after 2026-12-30 10:00 UTC" in capsys.readouterr().err
        assert late is (launches == 1)
        if late:
            assert Clock.current < at + timedelta(minutes=1)      # it stopped at once


def test_ctrl_c_ends_a_wait_and_starts_nothing(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, 2)
    naps = []

    def sleep(seconds):
        naps.append(seconds)
        Clock.current += timedelta(seconds=seconds)
        if len(naps) == 3:
            raise KeyboardInterrupt
    monkeypatch.setattr(q, "time", SimpleNamespace(sleep=sleep))
    assert q.main([], paths=paths) == 1
    assert len(launcher.started) == 1 and len(naps) == 3
    assert ("queue stopped: Ctrl+C. No run was going. Start the queue again to go on."
            in capsys.readouterr().err)


def test_the_pause_file_stops_it_between_runs(tmp_path, monkeypatch, capsys):
    """The run that is going ends and is accounted for. Once the file is gone, the queue goes on
    with the next run."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {"ending": "GAME_WIN"}, {"ending": "GAME_WIN"})
    pause = paths.raw / q.PAUSE
    real = q.run_child

    def asked_during_the_run(command, cwd):
        pause.parent.mkdir(parents=True, exist_ok=True)
        pause.touch()
        return real(command, cwd)
    monkeypatch.setattr(q, "run_child", asked_during_the_run)
    assert q.main([], paths=paths) == 0
    assert len(launcher.started) == 1 and "asks for a pause" in capsys.readouterr().out
    assert q.main([], paths=paths) == 0 and len(launcher.started) == 1
    pause.unlink()
    monkeypatch.setattr(q, "run_child", real)
    assert q.main(["--max-runs", "1"], paths=paths) == 0 and len(launcher.started) == 2


def test_a_dry_run_does_not_wait(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    put_run(paths.results, paths.raw, run_id(0, *r16.ORDER[0]), ending="UNKNOWN",
            finished_utc=NOW.isoformat())
    monkeypatch.setattr(q, "time", None)
    assert q.main(["--dry-run"], paths=paths) == 0
    assert "--seed 111" in capsys.readouterr().out


# ── Stopping ───────────────────────────────────────────────────────────


@pytest.mark.parametrize("code", [0, 1, -1073741510])
def test_a_launcher_that_leaves_no_run_stops_it(tmp_path, monkeypatch, capsys, code):
    """Whatever its exit code: the same run would come next for ever."""
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, code)
    assert q.main([], paths=paths) == 1
    assert len(launcher.started) == 1
    assert f"exit code {code} and left no new run with a meta.json" in capsys.readouterr().err


def test_files_that_do_not_say_what_comes_next_stop_it(tmp_path, capsys):
    paths = _bare_paths(tmp_path)
    (paths.results / r16.EXPERIMENT / run_id(0, *r16.ORDER[0])).mkdir(parents=True)
    for argv in ([], ["--dry-run"]):
        assert q.main(argv, paths=paths) == 1
        err = capsys.readouterr().err
        assert "without a readable meta.json" in err and "arc/account_killed.py" in err
        assert "If a run is going now in another terminal" in err


def test_an_agent_error_without_its_log_stops_it(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {"ending": "AGENT_ERROR"})
    assert q.main([], paths=paths) == 1
    assert len(launcher.started) == 1
    assert "its cause cannot be told" in capsys.readouterr().err


def test_nothing_is_started_after_the_last_start(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    put_first(paths.results, paths.raw, 5)
    monkeypatch.setattr(Clock, "current", r16.LAST_START)
    for argv in ([], ["--dry-run"]):
        assert q.main(argv, paths=paths) == 1
        shown = capsys.readouterr()
        assert "no run starts after 2026-12-30 10:00 UTC" in shown.err
        assert "run_path" not in shown.out
    # a run that starts a minute before it and takes three hours is the last one
    monkeypatch.setattr(Clock, "current", r16.LAST_START - timedelta(minutes=1))
    launcher = Launcher(monkeypatch, paths, {}, {})

    def three_hours(*args):
        Clock.current += timedelta(hours=3)
        return launcher(*args)
    monkeypatch.setattr(q, "run_child", three_hours)
    assert q.main([], paths=paths) == 1 and len(launcher.started) == 1


# ── Through the launcher itself ────────────────────────────────────────


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The launcher of arc/test_run_path_r16.py, started by the queue in this process."""
    paths, h = repeat_world(tmp_path, monkeypatch)
    monkeypatch.setattr(q, "run_child",
                        lambda command, cwd: (rp.main(command[3:], paths=paths), False))
    return paths, h


def _units(paths) -> list[tuple]:
    return [r16.unit_of(m) for m in r16.metas_in(paths.results / r16.EXPERIMENT)]


def test_the_queue_and_the_launcher_agree_on_the_runs(world, capsys):
    """Own endings, an outside cause and its re-run, through the launcher's own checks."""
    paths, h = world
    endings = iter([{}, {"exit_reason": "AGENT_ERROR", "log": NO_REPLY}, {},
                    {"exit_reason": "ACTION_BUDGET"}])
    h.inner = lambda command, cwd: fake_repeat(cwd, **next(endings))
    assert q.main(["--max-runs", "4"], paths=paths) == 0
    assert _units(paths) == [("ft09", "S2", 11), ("ft09", "S4", 11), ("ft09", "S4", 111),
                             ("ft09", "S1", 11)]
    shown = capsys.readouterr()
    for key in ("test-google-key", "test-arc-key", "must-not-reach-the-harness"):
        assert key not in shown.out + shown.err


def test_a_hold_stops_the_queue_until_the_researcher_clears_it(world, capsys):
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd, exit_reason="COST_CAP")
    assert q.main([], paths=paths) == 1
    assert h.calls.count("inner") == 1 and len(_holds(paths)) == 1
    err = capsys.readouterr().err
    assert err.count("1 hold stands") == 4 and "the launcher refused the run" in err


def test_a_launcher_that_refuses_spends_nothing(world, monkeypatch, capsys):
    """Block 11-r16's approval is missing on origin/main: exit 2 at the first run."""
    paths, h = world
    decisions = paths.repo / approval.DECISIONS_MD
    decisions.write_text("# Decisions log\n", encoding="utf-8")
    assert q.main([], paths=paths) == 1
    assert h.calls == []
    assert capsys.readouterr().err.count("block '11-r16' is not approved") == 4


def test_one_failed_fetch_does_not_end_the_queue(world, monkeypatch, capsys):
    """GitHub cannot be reached at the second launch, and can twenty minutes later."""
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd)
    real, fetches = approval.fetch_remote, []

    def flaky(*args, **kwargs):
        fetches.append(args)
        return "could not resolve host: github.com" if len(fetches) == 2 else real(*args, **kwargs)
    monkeypatch.setattr(approval, "fetch_remote", flaky)
    assert q.main(["--max-runs", "2"], paths=paths) == 0
    assert _units(paths) == [("ft09", "S2", 11), ("ft09", "S4", 11)]
    assert "could not resolve host" in capsys.readouterr().err


def test_a_model_outage_costs_one_re_run_at_most(world, capsys):
    """Through the launcher: a run dies in an outage, its re-run gets no reply, and the second
    try of the re-run plays. Nothing is lost."""
    paths, h = world

    def no_reply_at_all(cwd):
        fake_repeat(cwd, exit_reason="AGENT_ERROR", log=NO_REPLY)
        for step in cwd.glob("recordings/*/step_*.json"):
            step.unlink()
        calls = cwd / "out" / "calls.jsonl"
        calls.write_text("".join(json.dumps({**json.loads(x), "status": 500}) + "\n"
                                 for x in calls.read_text("utf-8").splitlines()), "utf-8")
        return 1
    plays = iter([lambda cwd: fake_repeat(cwd, exit_reason="AGENT_ERROR", log=NO_REPLY),
                  no_reply_at_all, fake_repeat])
    h.inner = lambda command, cwd: next(plays)(cwd)
    assert q.main(["--max-runs", "2"], paths=paths) == 0
    runs = r16.metas_in(paths.results / r16.EXPERIMENT)
    assert [(*r16.unit_of(m), bool(m["n_calls"])) for m in runs] == [
        ("ft09", "S2", 11, True), ("ft09", "S2", 111, False), ("ft09", "S2", 111, True)]
    assert "does not count as a run" in capsys.readouterr().out


# ── The child process ──────────────────────────────────────────────────

REAL_RUN_CHILD, REAL_KEEP_AWAKE = q.run_child, q.keep_awake
REAL_NO_QUICK_EDIT = q.no_quick_edit


def test_the_child_gets_this_environment_and_the_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("R16_QUEUE_TEST", "inherited")
    child = ("import json, os, sys; json.dump([os.getcwd(), os.environ['R16_QUEUE_TEST'], "
             "os.environ['PERSISTGYM_ALLOW_PAID']], open('seen.json', 'w')); sys.exit(7)")
    assert REAL_RUN_CHILD([sys.executable, "-c", child], str(tmp_path)) == (7, False)
    cwd, inherited, allowed = json.loads((tmp_path / "seen.json").read_text(encoding="utf-8"))
    assert Path(cwd).resolve() == tmp_path.resolve() and (inherited, allowed) == ("inherited", "1")


def test_ctrl_c_waits_for_the_launcher_and_never_kills_it(monkeypatch, tmp_path, capsys):
    expired = subprocess.TimeoutExpired("x", 1)
    proc = _Proc([expired, KeyboardInterrupt(), expired, KeyboardInterrupt(), expired, 1])
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: proc)
    assert REAL_RUN_CHILD(["x"], str(tmp_path)) == (1, True)
    assert not proc.killed and proc.waits == []
    assert capsys.readouterr().err.count("Waiting for the launcher to account") == 2


def test_ctrl_c_stops_the_queue_after_the_run_is_accounted_for(tmp_path, monkeypatch, capsys):
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {"ending": "UNKNOWN", "code": 1}, 2)
    launcher.interrupted = True
    assert q.main([], paths=paths) == 1
    assert len(launcher.started) == 1
    accounted = run_id(0, *r16.ORDER[0])
    assert f"Ctrl+C. Run {accounted} is accounted for." in capsys.readouterr().err
    assert q.main([], paths=paths) == 1                     # this time it left no run
    assert "The launcher wrote no meta.json" in capsys.readouterr().err


def test_ctrl_c_between_runs_stops_the_queue(tmp_path, monkeypatch, capsys):
    def interrupted(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr(r16, "next_run", interrupted)
    assert q.main([], paths=_bare_paths(tmp_path)) == 1
    assert "Ctrl+C. Check that no launcher is still going" in capsys.readouterr().err


# ── Keeping the PC awake ───────────────────────────────────────────────


class _Kernel32:
    def __init__(self, returns: int) -> None:
        self.states: list[int] = []

        def set_state(flags):
            self.states.append(flags)
            return returns
        self.SetThreadExecutionState = set_state


@pytest.mark.parametrize("returns, warned", [(0x80000000, False), (0, True)])
def test_windows_is_kept_awake_and_released_at_the_end(monkeypatch, capsys, returns, warned):
    kernel = _Kernel32(returns)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "WinDLL", lambda name: kernel, raising=False)
    with pytest.raises(RuntimeError), REAL_KEEP_AWAKE():
        assert kernel.states == [0x80000001]            # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        raise RuntimeError("the queue failed")
    assert kernel.states == [0x80000001, 0x80000000]
    assert ("could not keep Windows awake" in capsys.readouterr().err) is warned


def test_other_systems_are_left_alone(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(ctypes, "WinDLL", None, raising=False)
    with REAL_KEEP_AWAKE():
        pass


@pytest.mark.skipif(os.name != "nt", reason="Windows' own call")
def test_the_real_call_works(capsys):
    """It returns the state before, or 0 if it failed, which the queue would warn about."""
    with REAL_KEEP_AWAKE():
        pass
    assert "warning" not in capsys.readouterr().err


# ── A click in a classic console window ────────────────────────────────

LOOK = """
import contextlib, ctypes, json, msvcrt, os, sys
from arc import r16_queue as q

def mode():
    try:
        console = os.open("CONIN$", os.O_RDWR)
    except OSError:
        return None
    seen = ctypes.c_uint()
    ctypes.windll.kernel32.GetConsoleMode(ctypes.c_void_p(msvcrt.get_osfhandle(console)),
                                          ctypes.byref(seen))
    os.close(console)
    return seen.value

def set_mode(value):
    console = os.open("CONIN$", os.O_RDWR)
    ctypes.windll.kernel32.SetConsoleMode(ctypes.c_void_p(msvcrt.get_osfhandle(console)), value)
    os.close(console)

if sys.argv[2] == "None":
    ctypes.windll.kernel32.FreeConsole()
else:
    set_mode(int(sys.argv[2]))
seen = [mode()]
with contextlib.suppress(RuntimeError), q.no_quick_edit():
    seen.append(mode())
    raise RuntimeError("the queue failed")
json.dump([*seen, mode()], open(sys.argv[1], "w"))
"""


@pytest.mark.skipif(os.name != "nt", reason="a Windows console")
@pytest.mark.parametrize("before, inside", [
    (0x1C7, 0x187),            # QuickEdit on, as in a new console window
    (0x187, 0x187),            # off already
    (None, None)])             # no console: nothing to do
def test_quick_edit_is_off_while_the_queue_runs_and_put_back(tmp_path, before, inside):
    """In a real console (without a window) of a process of its own, whose input is redirected,
    as in a script."""
    out = tmp_path / "modes.json"
    subprocess.run([sys.executable, "-c", LOOK, str(out), str(before)], check=True,
                   cwd=rp.runmeta.REPO_ROOT, stdin=subprocess.DEVNULL, timeout=120,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    assert json.loads(out.read_text(encoding="utf-8")) == [before, inside, before]


def test_other_systems_have_no_quick_edit(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(ctypes, "WinDLL", None, raising=False)
    with REAL_NO_QUICK_EDIT():
        pass


def test_the_queue_sets_up_the_pc_for_its_whole_time(tmp_path, monkeypatch):
    events = []

    def during(name):
        @contextlib.contextmanager
        def context():
            events.append(f"{name} on")
            yield
            events.append(f"{name} off")
        return context
    monkeypatch.setattr(q, "keep_awake", during("awake"))
    monkeypatch.setattr(q, "no_quick_edit", during("no clicks"))
    paths = _bare_paths(tmp_path)
    launcher = Launcher(monkeypatch, paths, {}, 1)
    real = launcher.__call__
    monkeypatch.setattr(q, "run_child", lambda *a: events.append("run") or real(*a))
    assert q.main([], paths=paths) == 1
    assert events == ["awake on", "no clicks on", "run", "run", "no clicks off", "awake off"]

"""Amendment R16's launcher support (PREREG §17.16): the arc_repeat experiment, S1, S2 and S4
again on FT09 and CD82, in arc/run_path.py. As in arc/test_run_path_g50t.py, the patched
harness, the inner process and the network are mocked, and the approval checks run against a
throwaway git repository. The stall stop is also tested on real child processes of this test."""

from __future__ import annotations

import dataclasses
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from arc import r16
from arc import run_path as rp
from arc.test_r16_design import NO_REPLY, REPLIED, put_first, put_run, run_id
from arc.test_run_path import (  # noqa: F401 - isolated_env is an autouse fixture
    ACCEPT_ARGS,
    BILLED,
    BLOCK,
    EXPERIMENTS,
    FROZEN,
    GAME_ARGS,
    PILOT_ARGS,
    RECORD,
    FakeHarness,
    _alive,
    _fake_kill_tree,
    _holds,
    _plan,
    _Proc,
    _repo,
    _rows,
    _write,
    fake_accept,
    fake_game,
    isolated_env,
)
from common import approval, costs, paidlock
from common.tests.gitrepo import approval_line

R16_BLOCK = "11-r16"
NOW = datetime(2026, 12, 17, 12, tzinfo=UTC)         # the launcher's clock in these tests


class Clock(datetime):
    """`datetime` with the time of these tests, so that they do not end with 2026. Each look
    is a second later than the one before."""
    current = NOW

    @classmethod
    def now(cls, tz=None):
        Clock.current += timedelta(seconds=1)
        return Clock.current.astimezone(tz)


def set_clock(monkeypatch, at: datetime) -> None:
    monkeypatch.setattr(Clock, "current", at)
    monkeypatch.setattr(rp, "datetime", Clock)
    monkeypatch.setattr(rp.runmeta, "utc_now",        # a run's start and end, in its meta.json
                        lambda: Clock.now(UTC).isoformat(timespec="seconds"))


def repeat_args(config: str = "S2", game: str = "ft09", seed: int = 11, *extra: str,
                planned: str = "120", block: str = R16_BLOCK) -> list[str]:
    return ["--approved-block", block, "--experiment", "arc_repeat", "--config", config,
            "--game", game, "--seed", str(seed), "--planned-usd", planned, *extra]


def _decisions(*, r16_line: bool = True) -> str:
    lines = [approval_line(BLOCK, EXPERIMENTS, "500")]
    if r16_line:
        lines.append(approval_line(R16_BLOCK, ("arc_repeat",), "580"))
    return "# Decisions log\n\n" + "".join(line + "\n" for line in lines)


def repeat_world(tmp_path, monkeypatch, *, r16_line: bool = True):
    repo = _repo(tmp_path, prereg=FROZEN, decisions=_decisions(r16_line=r16_line))
    costs_csv = tmp_path / "costs.csv"
    costs_csv.write_text(",".join(costs.COLUMNS) + "\n", encoding="utf-8")
    paths = rp.Paths(repo=repo, costs=costs_csv, results=tmp_path / "results",
                     raw=tmp_path / "raw", lock=tmp_path / "paid.lock")
    set_clock(monkeypatch, NOW)
    return paths, FakeHarness(monkeypatch, tmp_path)


@pytest.fixture
def world(tmp_path, monkeypatch):
    return repeat_world(tmp_path, monkeypatch)


def fake_repeat(cwd: Path, *, exit_reason="GAME_WIN", agent_exit_reason=None, scorecard=True,
                log: list[str] | None = None) -> int:
    """fake_game's files, with a scorecard that holds a score and the harness's log."""
    fake_game(cwd, exit_reason=exit_reason, agent_exit_reason=agent_exit_reason)
    path = cwd / "out" / "result.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    result["scorecard"] = {"environments": [{"id": "ft09-0d8bbf25", "runs": [
        {"score": 12.5, "levels_completed": 1, "actions": 40}]}]} if scorecard else None
    _write(path, result)
    if log is not None:
        (cwd / "out" / "harness.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return 0


def _refusal(paths, h, capsys, argv, message) -> str:
    """`argv` is refused (exit 2) with `message`, before the inner process runs or a costs
    row or a run folder is written."""
    def state():
        return (h.calls.count("inner"), _rows(paths),
                sorted((paths.results / "arc_repeat").glob("*")))
    before = state()
    capsys.readouterr()
    assert rp.main(argv, paths=paths) == 2
    err = capsys.readouterr().err
    assert re.search(message, err), err
    assert state() == before
    return err


def _meta(paths) -> dict:
    """The meta.json of the latest run in results/arc_repeat/."""
    return r16.metas_in(paths.results / "arc_repeat")[-1]


def _bare_paths(tmp_path) -> rp.Paths:
    """Paths with an empty ledger and no runs, for `check_repeat_files` on its own."""
    ledger = tmp_path / "costs.csv"
    ledger.write_text(",".join(costs.COLUMNS) + "\n", encoding="utf-8")
    return rp.Paths(costs=ledger, results=tmp_path / "results", raw=tmp_path / "raw")


# ── The experiment, its block and its phase ───────────────────────────


def test_arc_repeat_is_a_phase_1b_arc_experiment_pinned_to_block_11_r16():
    assert r16.EXPERIMENT == "arc_repeat" and r16.BLOCK == R16_BLOCK
    assert costs.EXPERIMENT_PHASE["arc_repeat"] == "1b"
    assert paidlock.EXPERIMENT_STREAM["arc_repeat"] == paidlock.ARC
    assert approval.BLOCK_OF_EXPERIMENT["arc_repeat"] == R16_BLOCK
    assert approval.PINNED_BLOCKS[R16_BLOCK] == ("arc_repeat",)
    assert rp.PLAY_EXPERIMENTS["arc_repeat"] == "M1"
    assert "arc_repeat" not in rp.BLINDED_EXPERIMENTS
    assert set(r16.GAMES) <= set(rp.PATH_GAMES)


# ── make_plan ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("game, arm, seed", r16.ORDER)
def test_every_run_of_the_order_has_a_plan(game, arm, seed):
    plan = _plan(repeat_args(arm, game, seed))
    assert (plan.run_id, plan.game, plan.labels) == (f"20261003T120000Z-{arm}-{game}-s{seed}",
                                                     game, (arm,))
    assert plan.cost_cap_usd == plan.planned_usd == 120.0
    assert (plan.max_actions, plan.after_summary_turns, plan.stop_at_levels_completed) == (
        None, None, None)
    assert not plan.blinded and not plan.g50t and plan.milestone == "M1"
    rerun = _plan(repeat_args(arm, game, seed + 100, "--rerun-of", plan.run_id))
    assert (rerun.seed, rerun.rerun_of) == (seed + 100, plan.run_id)


def test_the_inner_command_is_a_path_runs(tmp_path):
    """The same command as a counted path run's but for the tags: the frozen profile, the
    unversioned game and D22's guard, with no stop of its own."""
    harness = rp.Harness(tmp_path, "c", "t", "s")
    plan = _plan(repeat_args("S4", "cd82", 12, planned="125"))
    command = rp.inner_command(plan, harness, tmp_path / "out")
    path_run = rp.inner_command(_plan([*GAME_ARGS[:4], "--config", "S4", "--game", "cd82",
                                       "--seed", "2", "--planned-usd", "125"]),
                                harness, tmp_path / "out")
    tags = command.index("--tags") + 1
    assert command[tags].startswith("persistgym,arc_repeat,S4,seed-12,")
    assert command[:tags] + command[tags + 1:] == path_run[:tags] + path_run[tags + 1:]
    assert command[command.index("--expect-config-hash") + 1] == RECORD["profiles"]["S4"]["sha256"]
    assert float(command[command.index("--cost-cap-usd") + 1]) == 120.0


FT09_S2 = "20261101T000000Z-S2-ft09-s11"


@pytest.mark.parametrize("argv, message", [
    (repeat_args(game="sb26"), "plays ft09 or cd82 only"),
    (repeat_args(game="r11l"), "plays ft09 or cd82 only"),
    (repeat_args(game="sp80"), "plays ft09 or cd82 only"),
    (repeat_args(game="g50t-5849a774"), "plays ft09 or cd82 only"),
    (repeat_args(game="ft09-0d8bbf25"), "plays ft09 or cd82 only, without a version"),
    (repeat_args(game="ft09/../x"), "not a game ID"),
    (repeat_args("S0"), "plays S1, S2, S4 only"),
    (repeat_args("S3"), "unknown profile"),
    (repeat_args("S2", "ft09", 11, "--max-actions", "50"), "never truncated"),
    (repeat_args("S2", "ft09", 11, "--max-actions", "50", "--after-summary-turns", "5"),
     "never truncated"),
    (repeat_args("S2", "ft09", 11, "--after-summary-turns", "5"), "never truncated"),
    (repeat_args("S2", "ft09", 11, "--r7-replaces", FT09_S2), "for counted arc_path runs only"),
    (repeat_args("S2", "ft09", 111, "--rerun-of", FT09_S2, "--r7-replaces", FT09_S2),
     "for counted arc_path runs only"),
    (repeat_args(planned="119.99"), "D22 cost guard"),
    (repeat_args(planned="nan"), "positive, finite"),
    (repeat_args(planned="0"), "positive, finite"),
    # seeds: the game's own, and a re-run's only with --rerun-of
    (repeat_args("S2", "ft09", 1), "have seed 11 or 12 or 13 or 14"),
    (repeat_args("S2", "ft09", 15), "have seed 11 or 12 or 13 or 14"),
    (repeat_args("S2", "cd82", 14), "have seed 11 or 12 or 13 \\(R16's order\\), not 14"),
    (repeat_args("S2", "ft09", 111), "have seed 11 or 12 or 13 or 14"),
    (repeat_args("S2", "ft09", -1), "have seed 11"),
    (repeat_args("S2", "ft09", 11, "--rerun-of", FT09_S2), "has seed s \\+ 100"),
    (repeat_args("S2", "ft09", 112, "--rerun-of", FT09_S2), "has seed s \\+ 100"),
    (repeat_args("S4", "ft09", 111, "--rerun-of", FT09_S2), "has seed s \\+ 100"),
    (repeat_args("S2", "cd82", 111, "--rerun-of", FT09_S2), "has seed s \\+ 100"),
    (repeat_args("S2", "ft09", 211, "--rerun-of", "20261101T000000Z-S2-ft09-s111"),
     "A re-run is never re-run"),
    (repeat_args("S2", "ft09", 111, "--rerun-of", "not-a-run-id"), "has seed s \\+ 100"),
    (repeat_args("S2", "ft09", 111, "--rerun-of", "../x"), "has seed s \\+ 100"),
    # the block: 11-r16 only, and for nothing else
    (repeat_args(block=BLOCK), "runs under block 11-r16 only"),
    (repeat_args(block="10-r14"), "runs under block 11-r16 only"),
    (repeat_args(block=" 11-r16"), "not a block name"),
    ([*GAME_ARGS[:1], R16_BLOCK, *GAME_ARGS[2:]], "funds arc_repeat only"),
    ([*PILOT_ARGS[:1], R16_BLOCK, *PILOT_ARGS[2:]], "funds arc_repeat only"),
    (["--approved-block", R16_BLOCK, "--experiment", "gemini_probe", "--acceptance-check",
      "--planned-usd", "1"], "funds arc_repeat only"),
    ([*repeat_args(), "--acceptance-check"], "goes with --experiment gemini_probe"),
])
def test_plan_refuses_what_r16_does_not_allow(argv, message):
    with pytest.raises(rp.Refused, match=message):
        _plan(argv)


# ── The approval: block 11-r16's line ──


def test_the_paid_guard_refuses_arc_repeat_until_block_11_r16_is_approved(tmp_path, monkeypatch,
                                                                           capsys):
    paths, h = repeat_world(tmp_path, monkeypatch, r16_line=False)
    _refusal(paths, h, capsys, repeat_args(),
             "block '11-r16' is not approved: no valid approval line for block '11-r16'")
    assert h.calls == [] and not paths.lock.exists()
    assert not paidlock.reservation_path(paths.lock, rp.STREAM).exists()


def test_refused_without_the_paid_switch(world, monkeypatch, capsys):
    paths, h = world
    monkeypatch.delenv(approval.ALLOW_ENV)
    _refusal(paths, h, capsys, repeat_args(), "paid calls are off")


def test_a_run_needs_120_dollars_of_room_in_the_block(world, capsys):
    paths, h = world
    (first,) = put_first(paths.results, paths.raw, 1)
    row = {c: "" for c in costs.COLUMNS} | {"notes": "approved_block=11-r16; earlier runs"}
    costs.append_row(row | {"experiment": "arc_repeat", "run_id": first, "cost_usd_list": "470",
                            "cost_usd_billed_est": "460.01"}, paths.costs)
    _refusal(paths, h, capsys, repeat_args("S4"), r"planned \$120.00 would exceed it by \$0.01")


def test_a_run_needs_120_dollars_of_room_under_the_1b_cap(world, capsys):
    paths, h = world
    row = {c: "" for c in costs.COLUMNS} | {"notes": "approved_block=3-arc;"}
    costs.append_row(row | {"experiment": "arc_path", "run_id": "x", "cost_usd_list": "1",
                            "cost_usd_billed_est": "1090.01"}, paths.costs)
    _refusal(paths, h, capsys, repeat_args(), r"exceed the phase 1b cap of \$1210 by \$0.01")


# ── Full runs, with the harness mocked ────────────────────────────────


def test_a_repeat_run_is_accounted_and_recorded(world, capsys):
    paths, h = world
    seen = {}

    def play(command, cwd):
        # the run's folder is there before the run starts, and its watch looks at its scratch
        (folder,) = (paths.results / "arc_repeat").iterdir()
        seen.update(folder=folder.name, empty=not list(folder.iterdir()))
        watch = h.inner_kwargs[-1]["watch"]
        seen["watch"] = (watch.folder, watch.limit_s, watch.poll_s, cwd)
        return fake_repeat(cwd)
    h.inner = play

    assert rp.main(repeat_args(), paths=paths) == 0

    (row,) = _rows(paths)
    assert (row["experiment"], row["cell_or_config"], row["milestone"]) == ("arc_repeat", "S2",
                                                                            "M1")
    assert row["notes"].startswith("approved_block=11-r16; arc_run=arc_repeat: S2 on ft09, "
                                   "seed 11; exit_reason=GAME_WIN")
    assert "stalled" not in row["notes"] and "rerun_of" not in row["notes"]
    meta = _meta(paths)
    assert meta["run_id"] == row["run_id"] == seen["folder"] and seen["empty"]
    assert meta["run_id"].endswith("-S2-ft09-s11")
    assert meta["cost_cap_usd"] == meta["planned_usd"] == 120.0 and meta["phase"] == "1b"
    assert "stalled" in meta and meta["stalled"] is None and meta["slept"] == 0
    assert meta["game_requested"] == "ft09" and meta["truncation_limits"] == {
        "max_actions": None, "after_summary_turns": None, "stop_at_levels_completed": None}
    folder, limit, poll, cwd = seen["watch"]
    assert folder == cwd and (limit, poll) == (r16.STALL_S, rp.STALL_POLL_S) == (3600.0, 60.0)
    assert h.inner_kwargs[-1]["log_path"] is None                 # counted: not blinded
    assert r16.scorecard_problem(paths.results / "arc_repeat" / meta["run_id"]) is None
    out = capsys.readouterr().out
    assert "stalled" not in out and "slept" not in out and "slept" not in row["notes"]
    assert not paths.lock.exists()


def test_the_first_runs_go_in_r16s_order(world, capsys):
    """Three runs through the launcher, one after another: each is the one the last left next."""
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd)
    for game, arm, seed in r16.ORDER[:3]:
        assert rp.main(repeat_args(arm, game, seed), paths=paths) == 0
    assert [r16.unit_of(m) for m in r16.metas_in(paths.results / "arc_repeat")] == list(
        r16.ORDER[:3])
    _refusal(paths, h, capsys, repeat_args("S2", "ft09", 12), "comes next is S1 on cd82, seed 11")


def test_a_repeat_run_that_reaches_d22s_guard_places_the_hold(world, capsys):
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd, exit_reason="COST_CAP")
    assert rp.main(repeat_args(), paths=paths) == 0
    (placed,) = _holds(paths)
    assert (placed.record["experiment"], placed.record["cost_cap_usd"]) == ("arc_repeat", 120.0)
    assert placed.record["reason"] == ("ended COST_CAP at its harness cost guard of $120.00 list "
                                       "(D22's run guard)")
    # its own ending: the next run is the order's, and it waits for the researcher
    _refusal(paths, h, capsys, repeat_args("S4"), "1 hold stands")


# ── The order, the re-run rule and the last start ─────────────────────


def test_the_first_run_is_the_orders_first(world, capsys):
    paths, h = world
    _refusal(paths, h, capsys, repeat_args("S4"),
             r"the run that comes next is S2 on ft09, seed 11 \(run 1 of 21 in R16's order\), not "
             r"S4 on ft09, seed 11: --config S2 --game ft09 --seed 11$")
    _refusal(paths, h, capsys, repeat_args("S2", "ft09", 111, "--rerun-of", FT09_S2),
             f"comes next is S2 on ft09, seed 11 .*not S2 on ft09, seed 111, re-running {FT09_S2}")
    assert h.calls == []


@pytest.mark.parametrize("n", range(len(r16.ORDER)))
def test_only_the_next_run_of_the_order_passes(tmp_path, n):
    """`check_repeat_files` on its own, after each number of runs: the order's next run passes
    and every other one is refused."""
    paths = _bare_paths(tmp_path)
    put_first(paths.results, paths.raw, n)
    for game, arm, seed in r16.ORDER:
        plan = _plan(repeat_args(arm, game, seed))
        if (game, arm, seed) == r16.ORDER[n]:
            rp.check_repeat_files(plan, paths)
            continue
        with pytest.raises(rp.Refused, match="the run that comes next is"):
            rp.check_repeat_files(plan, paths)


def test_no_run_after_the_21st(world, capsys):
    paths, h = world
    put_first(paths.results, paths.raw, 21)
    _refusal(paths, h, capsys, repeat_args("S1", "ft09", 14), "R16's 21 runs are done")


@pytest.mark.parametrize("ending", ["API_ERROR", "UNKNOWN", "SCORECARD_CLOSED", None])
def test_a_run_an_outside_cause_ended_is_re_run_right_after_it(world, capsys, ending):
    paths, h = world
    first = run_id(0, *r16.ORDER[0])
    put_run(paths.results, paths.raw, first, ending=ending)
    # the next run in the order waits for the re-run
    _refusal(paths, h, capsys, repeat_args("S4"),
             f"comes next is S2 on ft09, seed 111 .the re-run of {first}.*"
             f"--config S2 --game ft09 --seed 111 --rerun-of {first}")
    h.inner = lambda command, cwd: fake_repeat(cwd, exit_reason="API_ERROR")
    argv = repeat_args("S2", "ft09", 111, "--rerun-of", first)
    assert rp.main(argv, paths=paths) == 0
    (row,) = _rows(paths)
    assert f"rerun_of={first}" in row["notes"] and _meta(paths)["rerun_of"] == first
    # the re-run ended by an outside cause too: the seed is missing, and nothing re-runs it
    _refusal(paths, h, capsys, argv, "comes next is S4 on ft09, seed 11")
    h.inner = lambda command, cwd: fake_repeat(cwd)
    assert rp.main(repeat_args("S4"), paths=paths) == 0


def test_an_agent_error_is_read_from_the_harness_log(world, capsys):
    """End to end: the launcher copies the run's log to results/raw/, and the next launch
    reads there whether the model replied."""
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd, exit_reason="AGENT_ERROR", log=REPLIED)
    assert rp.main(repeat_args(), paths=paths) == 0
    own = _meta(paths)["run_id"]
    _refusal(paths, h, capsys, repeat_args("S2", "ft09", 111, "--rerun-of", own),
             "comes next is S4 on ft09, seed 11")
    h.inner = lambda command, cwd: fake_repeat(cwd, exit_reason="AGENT_ERROR", log=NO_REPLY)
    assert rp.main(repeat_args("S4"), paths=paths) == 0
    outside = _meta(paths)["run_id"]
    _refusal(paths, h, capsys, repeat_args("S1"),
             f"comes next is S4 on ft09, seed 111 .the re-run of {outside}: its last request got "
             f"no reply")
    (paths.raw / "arc_repeat" / outside / "harness.log").unlink()
    _refusal(paths, h, capsys, repeat_args("S1"), "its cause cannot be told: stop and ask")


def test_a_launch_without_a_reply_is_not_a_run(world, capsys):
    """No model request got through. The launcher records it, with no costs row, and then
    accepts the same run again, and nothing else."""
    paths, h = world

    def no_network(command, cwd):
        fake_repeat(cwd, exit_reason="AGENT_ERROR", log=NO_REPLY)
        for step in cwd.glob("recordings/*/step_*.json"):
            step.unlink()
        (run_meta,) = cwd.glob("recordings/*/run_meta.json")
        _write(run_meta, json.loads(run_meta.read_text("utf-8")) | {"total_usage": {}})
        (cwd / "out" / "calls.jsonl").unlink()
        return 1
    h.inner = no_network
    assert rp.main(repeat_args(), paths=paths) == 1
    meta = _meta(paths)
    assert meta["n_calls"] == 0 and r16.no_reply(meta) and _rows(paths) == []
    _refusal(paths, h, capsys, repeat_args("S4"), "comes next is S2 on ft09, seed 11 .run 1 of 21")
    _refusal(paths, h, capsys, repeat_args("S2", "ft09", 111, "--rerun-of", meta["run_id"]),
             "comes next is S2 on ft09, seed 11 .run 1 of 21")
    h.inner = lambda command, cwd: fake_repeat(cwd)
    assert rp.main(repeat_args(), paths=paths) == 0
    _refusal(paths, h, capsys, repeat_args(), "comes next is S4 on ft09, seed 11")


def test_a_run_past_the_guard_is_not_re_run_once_the_hold_is_cleared(world, capsys):
    """The step that crossed $120 failed at ARC's server. The run placed the hold, and it
    counts as it ended, so clearing the hold does not buy a second attempt."""
    paths, h = world

    def past_the_guard(command, cwd):
        fake_repeat(cwd, exit_reason="API_ERROR")
        (run_meta,) = cwd.glob("recordings/*/run_meta.json")
        _write(run_meta, json.loads(run_meta.read_text("utf-8"))
               | {"cost_guard": {"max_usd": 120.0, "estimated_cost_usd": 121.5}})
        return 1
    h.inner = past_the_guard
    assert rp.main(repeat_args(), paths=paths) == 1
    assert len(_holds(paths)) == 1
    meta = _meta(paths)
    assert meta["hold_placed"] is True and meta["agent_exit_reason"] == "API_ERROR"
    _refusal(paths, h, capsys, repeat_args("S2", "ft09", 111, "--rerun-of", meta["run_id"]),
             "comes next is S4 on ft09, seed 11")
    _refusal(paths, h, capsys, repeat_args("S4"), "1 hold stands")


def test_a_run_without_a_readable_score_is_re_run(world, capsys):
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd, scorecard=False)
    assert rp.main(repeat_args(), paths=paths) == 0
    _refusal(paths, h, capsys, repeat_args("S4"), "its score cannot be read")


@pytest.mark.parametrize("late", [timedelta(seconds=1), timedelta(hours=13)])
def test_no_run_starts_after_the_last_start(world, monkeypatch, capsys, late):
    paths, h = world
    set_clock(monkeypatch, r16.LAST_START + late)
    _refusal(paths, h, capsys, repeat_args(), "no arc_repeat run starts after 2026-12-30 10:00 UTC")
    assert h.calls == []


def test_a_run_may_start_just_before_the_last_start(world, monkeypatch):
    paths, h = world
    set_clock(monkeypatch, r16.LAST_START - timedelta(seconds=5))
    h.inner = lambda command, cwd: fake_repeat(cwd)
    assert rp.main(repeat_args(), paths=paths) == 0


def test_the_last_start_holds_for_re_runs_too(tmp_path):
    paths = _bare_paths(tmp_path)
    put_run(paths.results, paths.raw, FT09_S2, ending="API_ERROR")
    plan = _plan(repeat_args("S2", "ft09", 111, "--rerun-of", FT09_S2))
    for at in ("20261217T000000Z", f"{r16.LAST_START:%Y%m%dT%H%M%SZ}"):
        rp.check_repeat_files(dataclasses.replace(plan, run_id=f"{at}-S2-ft09-s111"), paths)
    late = dataclasses.replace(plan, run_id="20261230T100001Z-S2-ft09-s111")
    with pytest.raises(rp.Refused, match="This one would start at 2026-12-30 10:00 UTC"):
        rp.check_repeat_files(late, paths)


def test_a_run_that_could_not_be_accounted_for_stops_the_block(world, monkeypatch, capsys):
    """Its folder, made before the run, stays without meta.json, and stops the block even
    after the operator has added the row by hand and deleted the lock and the reservation."""
    paths, h = world
    h.inner = lambda command, cwd: fake_repeat(cwd)

    def disk_full(row, path):
        raise OSError("disk full")
    with monkeypatch.context() as m, pytest.raises(OSError, match="disk full"):
        m.setattr(costs, "append_row", disk_full)
        rp.main(repeat_args(), paths=paths)
    (lost,) = (paths.results / "arc_repeat").iterdir()
    assert not (lost / "meta.json").exists()
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "experiment": "arc_repeat", "run_id": lost.name, "cost_usd_list": "20",
        "cost_usd_billed_est": "20", "notes": "approved_block=11-r16; added by hand"},
        paths.costs)
    paths.lock.unlink()
    paidlock.reservation_path(paths.lock, rp.STREAM).unlink(missing_ok=True)
    for argv in (repeat_args(), repeat_args("S4")):
        _refusal(paths, h, capsys, argv, "without a readable meta.json of that run")


def test_a_costs_row_without_its_run_folder_stops_the_block(world, capsys):
    paths, h = world
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "experiment": "arc_repeat", "run_id": FT09_S2, "cost_usd_list": "20",
        "cost_usd_billed_est": "20", "notes": "approved_block=11-r16; elsewhere"}, paths.costs)
    _refusal(paths, h, capsys, repeat_args(), "rows of runs with no folder")


def test_the_order_is_checked_before_the_lock_is_taken(world, monkeypatch, capsys):
    paths, h = world

    def too_late(*args):
        raise AssertionError("the paid checks ran first")
    monkeypatch.setattr(rp, "check_paid", too_late)
    _refusal(paths, h, capsys, repeat_args("S4"), "the run that comes next is S2 on ft09")


def test_the_order_is_checked_again_under_the_lock(world, monkeypatch, capsys):
    paths, h = world
    check_paid = rp.check_paid

    def check_paid_then_a_run_lands(plan, paths_, lock, record):
        granted = check_paid(plan, paths_, lock, record)
        put_first(paths.results, paths.raw, 1)
        return granted
    monkeypatch.setattr(rp, "check_paid", check_paid_then_a_run_lands)
    capsys.readouterr()
    assert rp.main(repeat_args(), paths=paths) == 2
    assert "comes next is S4 on ft09, seed 11" in capsys.readouterr().err
    assert "inner" not in h.calls and _rows(paths) == [] and not paths.lock.exists()
    assert not paidlock.reservation_path(paths.lock, rp.STREAM).exists()


# ── The stall stop ────────────────────────────────────────────────────


class FakeTime:
    def __init__(self):
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def _touch(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(text)


def test_the_watch_stops_a_run_only_after_an_hour_without_any_write(tmp_path):
    clock = FakeTime()
    _touch(tmp_path / "out" / "harness.log")
    watch = rp.StallWatch(tmp_path, 3600.0, clock=clock)

    def looks(n: int) -> list[bool]:
        out = []
        for _ in range(n):
            clock.t += 60
            out.append(watch.stalled())
        return out
    assert not any(looks(59)) and watch.stalled_s is None
    _touch(tmp_path / "recordings" / "run" / "step_001.json")      # a new file, deep inside
    assert not any(looks(60))                         # the look that saw it starts from zero
    _touch(tmp_path / "out" / "harness.log")          # one more line in the log
    assert not any(looks(60))
    assert looks(1) == [True] and watch.stalled_s == 3600.0


def test_the_watch_counts_a_run_that_never_wrote_anything(tmp_path):
    clock = FakeTime()
    watch = rp.StallWatch(tmp_path / "not-there", 120.0, clock=clock)
    clock.t += 60
    assert not watch.stalled()
    clock.t += 60
    assert watch.stalled() and watch.stalled_s == 120.0


def test_a_sleeping_pc_does_not_make_a_run_look_stalled(tmp_path):
    """Nine hours pass between two looks: at most two polls of it count, so a run that was
    working before the PC slept is not killed when it wakes."""
    clock = FakeTime()
    watch = rp.StallWatch(tmp_path, 3600.0, clock=clock)
    clock.t += 9 * 3600
    assert not watch.stalled()
    for _ in range(57):
        clock.t += 60
        assert not watch.stalled()
    clock.t += 60
    assert watch.stalled() and watch.stalled_s == 3600.0
    assert watch.slept_s == 9 * 3600 - 120


def test_the_watch_adds_up_the_time_the_pc_slept(tmp_path):
    """Whatever its looks lost beyond two polls, over every sleep, whether or not the run wrote
    in between. A look that is a little late is not a sleep."""
    clock = FakeTime()
    watch = rp.StallWatch(tmp_path, 3600.0, clock=clock)
    for i, passed in enumerate((60, 61.5, 119, 120, 720, 60, 1320)):
        clock.t += passed
        _touch(tmp_path / f"step_{i}.json")
        assert not watch.stalled()
    assert watch.slept_s == 600 + 1200


def test_a_sleep_just_before_the_run_ends_is_seen_too(monkeypatch, tmp_path):
    """The harness wakes with the PC, finds its clock run out and ends before the next look."""
    clock = FakeTime()
    watch = rp.StallWatch(tmp_path, 3600.0, clock=clock)

    def ends_after_a_sleep(timeout):
        clock.t += 9 * 3600
        return 0
    proc = _Proc([])
    monkeypatch.setattr(proc, "wait", ends_after_a_sleep)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: proc)
    assert rp.run_inner(["x"], tmp_path, {}, watch=watch) == 0
    assert watch.slept_s == 9 * 3600 - 120 and watch.stalled_s is None


def test_any_write_counts_even_after_the_clock_was_set_back(tmp_path):
    log = tmp_path / "harness.log"
    _touch(log)
    newest = time.time() + 7200
    os.utime(log, (newest, newest))
    clock = FakeTime()
    watch = rp.StallWatch(tmp_path, 120.0, clock=clock)
    for name in ("a", "b", "c"):
        clock.t += 60
        _touch(tmp_path / name)                       # older than harness.log's time
        assert not watch.stalled()


def test_the_watch_sees_writes_to_a_file_that_stays_open(tmp_path):
    """The harness keeps harness.log open and flushes each line. Windows may update such a
    file's time in the folder listing only when it is closed."""
    with (tmp_path / "harness.log").open("w", encoding="utf-8") as f:
        f.write("one\n")
        f.flush()
        before = rp._folder_state(tmp_path)
        time.sleep(0.05)
        f.write("two\n")
        f.flush()
        after = rp._folder_state(tmp_path)
    assert after[1] > before[1] and after[2] > before[2]


def test_the_watch_never_raises_on_a_file_that_goes_away(tmp_path, monkeypatch):
    _touch(tmp_path / "gone.json")
    _touch(tmp_path / "here.json", "four")
    real = os.stat

    def stat(path, *args, **kwargs):
        if str(path).endswith("gone.json"):
            raise FileNotFoundError(path)
        return real(path, *args, **kwargs)
    monkeypatch.setattr(os, "stat", stat)
    files, _newest, size = rp._folder_state(tmp_path)
    assert (files, size) == (1, 4)


class _Watch:
    """A watch that says the run has stalled at its `n`-th look."""
    poll_s = 0.01

    def __init__(self, n: int) -> None:
        self.n, self.looks, self.stalled_s = n, 0, None

    def tick(self) -> float:
        return 0.0

    def stalled(self) -> bool:
        self.looks += 1
        if self.looks < self.n:
            return False
        self.stalled_s = 3600.0
        return True


def _expired() -> subprocess.TimeoutExpired:
    return subprocess.TimeoutExpired("x", 0.01)


def test_run_inner_kills_a_stalled_run_and_says_so(monkeypatch, tmp_path, capsys):
    proc = _Proc([_expired(), _expired(), _expired(), 1])
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: proc)
    monkeypatch.setattr(rp, "kill_tree", _fake_kill_tree)
    watch = _Watch(3)
    assert rp.run_inner(["x"], tmp_path, {}, watch=watch) == 1
    assert proc.killed and watch.looks == 3
    assert "STALLED: the harness wrote nothing for 3600 s" in capsys.readouterr().err


def test_run_inner_returns_the_code_of_a_run_that_ends_by_itself(monkeypatch, tmp_path):
    proc = _Proc([_expired(), 0])
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: proc)
    watch = _Watch(99)
    assert rp.run_inner(["x"], tmp_path, {}, watch=watch) == 0
    assert not proc.killed and watch.stalled_s is None


def test_a_watched_run_still_closes_its_scorecard_on_ctrl_c(monkeypatch, tmp_path):
    proc = _Proc([_expired(), KeyboardInterrupt(), 1])
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: proc)
    watch = _Watch(99)
    assert rp.run_inner(["x"], tmp_path, {}, watch=watch) == 1
    assert not proc.killed and watch.looks == 1


def test_a_real_stalled_process_is_stopped_and_a_writing_one_is_not(tmp_path):
    """Real child processes, with a short limit: one that writes a line and then hangs, and
    one that goes on writing for longer than the limit and ends by itself."""
    hangs = "import os, time; open('pid', 'w').write(str(os.getpid())); time.sleep(120)"
    writes = ("import time\nf = open('log', 'w')\n"
              "for i in range(40):\n    f.write('line\\n'); f.flush(); time.sleep(0.1)")
    folders = [tmp_path / "hangs", tmp_path / "writes"]
    for folder in folders:
        folder.mkdir()
    watch = rp.StallWatch(folders[0], 3.0, poll_s=0.2)
    started = time.monotonic()
    assert rp.run_inner([sys.executable, "-c", hangs], folders[0], dict(os.environ),
                        watch=watch) != 0
    assert time.monotonic() - started < 60 and watch.stalled_s >= 3.0
    pid = int((folders[0] / "pid").read_text())
    if os.name == "nt":
        deadline = time.monotonic() + 10
        while _alive(pid) and time.monotonic() < deadline:
            time.sleep(0.2)
        assert not _alive(pid)

    watch = rp.StallWatch(folders[1], 3.0, poll_s=0.2)
    assert rp.run_inner([sys.executable, "-c", writes], folders[1], dict(os.environ),
                        watch=watch) == 0
    assert watch.stalled_s is None


def _stalls(h):
    """The inner process of a run that the launcher's watch stops mid-play."""
    def play(command, cwd):
        fake_repeat(cwd, exit_reason="UNKNOWN")
        (cwd / "out" / "result.json").unlink()                     # it never got that far
        (run_meta,) = cwd.glob("recordings/*/run_meta.json")
        _write(run_meta, json.loads(run_meta.read_text(encoding="utf-8"))
               | {"agent_exit_reason": None})
        h.inner_kwargs[-1]["watch"].stalled_s = 3660.2
        return 1
    return play


def test_a_stalled_run_is_accounted_says_so_and_is_re_run(world, capsys):
    paths, h = world
    h.inner = _stalls(h)
    assert rp.main(repeat_args(), paths=paths) == 1
    out = capsys.readouterr().out
    assert "stalled: nothing was written for 3660 s, so the launcher stopped the run" in out
    (row,) = _rows(paths)
    assert float(row["cost_usd_billed_est"]) == pytest.approx(BILLED)
    assert "stalled=3660s without a write, so the launcher stopped it" in row["notes"]
    meta = _meta(paths)
    assert meta["stalled"] == 3660.2
    assert (meta["exit_reason"], meta["agent_exit_reason"]) == ("UNKNOWN", None)
    assert not _holds(paths) and not paths.lock.exists()
    _refusal(paths, h, capsys, repeat_args("S4"),
             f"comes next is S2 on ft09, seed 111 .the re-run of {meta['run_id']}: it ended "
             f"UNKNOWN")
    h.inner = lambda command, cwd: fake_repeat(cwd)
    assert rp.main(repeat_args("S2", "ft09", 111, "--rerun-of", meta["run_id"]), paths=paths) == 0
    assert _meta(paths)["stalled"] is None


@pytest.mark.parametrize("slept_s, noted, comes_next", [
    (0.0, False, "S4 on ft09, seed 11"), (1799.4, False, "S4 on ft09, seed 11"),
    (1800.2, True, "S2 on ft09, seed 111"), (32280.0, True, "S2 on ft09, seed 111")])
def test_a_run_during_which_the_pc_slept_says_so(world, capsys, slept_s, noted, comes_next):
    """It ended on the harness's 12 h clock, which ran on while the PC slept. From half an hour
    on, the costs row and the summary say so and the run is re-run."""
    paths, h = world

    def play(command, cwd):
        h.inner_kwargs[-1]["watch"].slept_s = slept_s
        return fake_repeat(cwd, exit_reason="TIME_BUDGET")
    h.inner = play
    assert rp.main(repeat_args(), paths=paths) == 0
    out, (row,), slept = capsys.readouterr().out, _rows(paths), round(slept_s)
    assert _meta(paths)["slept"] == slept and _meta(paths)["stalled"] is None
    assert (f"slept={slept}s: the PC slept during the run" in row["notes"]) is noted
    assert ("slept" in row["notes"]) is noted is (f"the PC slept for {slept} s" in out)
    _refusal(paths, h, capsys, repeat_args("S1"), f"comes next is {comes_next} ")


@pytest.mark.parametrize("argv, play", [(GAME_ARGS, fake_game), (PILOT_ARGS, fake_game),
                                        (ACCEPT_ARGS, fake_accept)])
def test_other_experiments_have_no_watch_and_no_new_field(world, argv, play):
    paths, h = world
    h.inner = lambda command, cwd: play(cwd)
    assert rp.main(argv, paths=paths) == 0
    assert h.inner_kwargs[-1]["watch"] is None
    (path,) = paths.results.glob("*/*/meta.json")
    meta, notes = json.loads(path.read_text(encoding="utf-8")), _rows(paths)[0]["notes"]
    for field in ("stalled", "slept"):
        assert field not in meta and field not in notes


def test_other_experiments_are_not_asked_for_r16s_order(tmp_path):
    """No ledger and no folders at all: a check that read them would refuse."""
    paths = rp.Paths(costs=tmp_path / "none.csv", results=tmp_path, raw=tmp_path)
    for argv in (GAME_ARGS, PILOT_ARGS, ACCEPT_ARGS):
        rp.check_repeat_files(_plan(argv), paths)
    with pytest.raises(rp.Refused, match="cannot read"):
        rp.check_repeat_files(_plan(repeat_args()), paths)

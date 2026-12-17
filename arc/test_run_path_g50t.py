"""Amendment R14's launcher support (PREREG §17.14): the arc_g50t experiment on G50T's level 1
and its arc_pilot pilots, in arc/run_path.py. As in arc/test_run_path.py, the patched
harness, the inner process and the network are mocked, and the approval checks run against a
throwaway git repository."""

from __future__ import annotations

import dataclasses
import json
import math
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from arc import offline_smoke
from arc import run_path as rp
from arc import run_path_offline as rpo
from arc.test_run_path import (  # noqa: F401 - isolated_env is an autouse fixture
    BLOCK,
    EXPERIMENTS,
    FROZEN,
    RECORD,
    FakeHarness,
    _holds,
    _plan,
    _repo,
    _rows,
    _write,
    fake_game,
    isolated_env,
)
from common import approval, costs, paidlock
from common.tests.gitrepo import approval_line

R14_BLOCK = "10-r14"
PILOT_BLOCK = rp.G50T_PILOT_BLOCK
GAME = rp.G50T_GAME
PAST = "202611"                      # fabricated earlier runs sort before the real clock's


def g50t_args(config: str = "S4", seed: int = 1, *extra: str,
              planned: float | None = None, block: str = R14_BLOCK) -> list[str]:
    planned = rp.G50T_GUARD_USD.get(config, 40.0) if planned is None else planned
    return ["--approved-block", block, "--experiment", "arc_g50t", "--config", config,
            "--game", GAME, "--seed", str(seed), "--planned-usd", repr(planned), *extra]


def pilot_args(config: str = "S0", *extra: str, actions: str = "15",
               planned: float | None = None, block: str = PILOT_BLOCK) -> list[str]:
    planned = rp.G50T_PILOT_GUARD_USD.get(config, 4.5) if planned is None else planned
    return ["--approved-block", block, "--experiment", "arc_pilot", "--config", config,
            "--game", GAME, "--seed", "1", "--planned-usd", repr(planned), "--max-actions",
            actions, *extra]


def _decisions(*, r14: bool = True) -> str:
    lines = [approval_line(BLOCK, EXPERIMENTS, "500")]
    if r14:
        lines.append(approval_line(R14_BLOCK, ("arc_g50t",), "349"))
        lines.append(approval_line(PILOT_BLOCK, ("arc_pilot",), "13.4"))
    return "# Decisions log\n\n" + "".join(line + "\n" for line in lines)


def _g50t_world(tmp_path, monkeypatch, *, r14: bool = True):
    repo = _repo(tmp_path, prereg=FROZEN, decisions=_decisions(r14=r14))
    costs_csv = tmp_path / "costs.csv"
    costs_csv.write_text(",".join(costs.COLUMNS) + "\n", encoding="utf-8")
    paths = rp.Paths(repo=repo, costs=costs_csv, results=tmp_path / "results",
                     raw=tmp_path / "raw", lock=tmp_path / "paid.lock")
    return paths, FakeHarness(monkeypatch, tmp_path)


@pytest.fixture
def world(tmp_path, monkeypatch):
    return _g50t_world(tmp_path, monkeypatch)


def _card(levels: int = 1, actions: int = 17) -> dict:
    """ARC's scorecard of one G50T play, as analysis/r14.py reads it."""
    return {"environments": [{"id": GAME, "actions": actions, "runs": [
        {"actions": actions, "levels_completed": levels,
         "level_actions": [actions] if levels else []}]}]}


def fake_g50t(cwd: Path, *, levels: int = 1, actions: int = 17, exit_reason="ACTION_BUDGET",
              agent_exit_reason=None, fired: bool = True, scorecard: bool = True) -> int:
    """fake_game's files, with what the inner process records on G50T: the levels completed,
    the level stop in the truncation record and a G50T scorecard (none if not `scorecard`)."""
    fake_game(cwd, exit_reason=exit_reason, agent_exit_reason=agent_exit_reason)
    path = cwd / "out" / "result.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    result.update(levels_completed=levels, action_counter=actions, game_id_served=GAME,
                  scorecard=_card(levels, actions) if scorecard else None,
                  truncation={"max_actions": 150, "after_summary_turns": None,
                              "stop_at_levels_completed": 1, "truncated": fired,
                              "reason": "levels_completed>=1" if fired else None,
                              "level_stop_fired": fired,
                              "stopped_at_action": actions if fired else None})
    _write(path, result)
    return 0


def _past(paths: rp.Paths, run_id: str, *, ending: str = "ACTION_BUDGET",
          rerun_of: str | None = None, scorecard: str | dict | None = "card",
          exit_reason: str | None = None) -> None:
    """A finished arc_g50t run's meta.json and scorecard.json, as the launcher writes them
    (`scorecard`: "card" for a G50T card of 150 actions, None for no file, a dict or other
    text as written)."""
    label, _game, seed = rp.run_id_parts(run_id)
    folder = paths.results / "arc_g50t" / run_id
    _write(folder / "meta.json", {
        "experiment": "arc_g50t", "run_id": run_id, "cell_or_config": label,
        "game_requested": GAME, "seeds": {"replicate_seed": seed},
        "exit_reason": exit_reason or ending, "agent_exit_reason": ending,
        "rerun_of": rerun_of})
    if scorecard == "card":
        _write(folder / "scorecard.json", _card(0, 150))
    elif isinstance(scorecard, dict):
        _write(folder / "scorecard.json", scorecard)
    elif scorecard is not None:
        (folder / "scorecard.json").write_text(scorecard, encoding="utf-8")


def _rid(day: int, label: str, seed: int) -> str:
    return f"{PAST}{day:02d}T000000Z-{label}-g50t-s{seed}"


def _done(paths: rp.Paths, n: int) -> list[str]:
    """The first `n` runs of R14's order, finished normally."""
    ids = [_rid(i + 1, lb, s) for i, (lb, s) in enumerate(rp.G50T_ORDER[:n])]
    for run_id in ids:
        _past(paths, run_id)
    return ids


def _refusal(paths, h, capsys, argv, message) -> str:
    """`argv` is refused (exit 2) with `message`, before the inner process runs or a costs
    row is written."""
    inner_calls, rows = h.calls.count("inner"), _rows(paths)
    capsys.readouterr()
    assert rp.main(argv, paths=paths) == 2
    err = capsys.readouterr().err
    assert re.search(message, err), err
    assert h.calls.count("inner") == inner_calls and _rows(paths) == rows
    return err


# ── The experiment, its block and its phase ───────────────────────────


def test_arc_g50t_is_a_phase_1b_arc_experiment_pinned_to_block_10_r14():
    assert costs.EXPERIMENT_PHASE["arc_g50t"] == "1b"
    assert paidlock.EXPERIMENT_STREAM["arc_g50t"] == paidlock.ARC
    assert approval.BLOCK_OF_EXPERIMENT["arc_g50t"] == R14_BLOCK
    assert rp.G50T_EXPERIMENT in rp.PLAY_EXPERIMENTS and "arc_g50t" not in rp.BLINDED_EXPERIMENTS


def test_r14s_numbers_are_the_forecasts():
    """The guards are the forecast's per-run list guards, rounded as R14 states them, and the
    pilots play fewer actions than the shortest level-1 solution."""
    path = rp.runmeta.REPO_ROOT / "results/g50t_forecast/20261129T234440Z/forecast.json"
    forecast = json.loads(path.read_text(encoding="utf-8"))
    recommended = forecast["score_level"]["recommended"]
    per_arm = recommended["per_arm"]
    assert {lb: round(a["guard_list_usd"], 1) for lb, a in per_arm.items()} == rp.G50T_GUARD_USD
    pilots = forecast["pilots"]["per_arm"]
    assert {lb: math.ceil(a["guard_list_usd"] * 100) / 100
            for lb, a in pilots.items()} == rp.G50T_PILOT_GUARD_USD
    assert round(sum(rp.G50T_PILOT_GUARD_USD.values()), 1) == round(
        forecast["pilots"]["guards_list_usd"], 1) == 13.4
    assert recommended["actions"] == rp.G50T_MAX_ACTIONS
    assert forecast["pilots"]["actions"] == rp.G50T_PILOT_ACTIONS < len(rpo.G50T_SOLUTION) == 17
    runs = recommended["runs_per_arm"]
    assert {lb: sum(1 for x, _ in rp.G50T_ORDER if x == lb) for lb in runs} == runs
    assert [lb for lb, _ in rp.G50T_ORDER] == ["S4", "S0", "S1", "S1", "S0", "S0", "S1"]


def test_prereg_states_the_launchers_blocks_and_guards():
    text = (rp.runmeta.REPO_ROOT / "PREREG.md").read_text(encoding="utf-8")
    sec = text[text.index("### 17.14 Amendment R14"):]
    assert f"`{R14_BLOCK}`" in sec and f"`{PILOT_BLOCK}`" in sec
    for guards in (rp.G50T_GUARD_USD, rp.G50T_PILOT_GUARD_USD):
        assert all(f"{lb} ${g}" in sec for lb, g in guards.items())
    assert "so no pilot can clear level 1" not in sec


# ── make_plan ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("config, seed", [("S4", 1), ("S0", 3), ("S1", 2)])
def test_plan_of_an_r14_run(config, seed):
    plan = _plan(g50t_args(config, seed))

    assert (plan.run_id, plan.game, plan.labels) == (
        f"20261003T120000Z-{config}-g50t-s{seed}", GAME, (config,))
    assert plan.cost_cap_usd == plan.planned_usd == rp.G50T_GUARD_USD[config]
    assert (plan.max_actions, plan.after_summary_turns, plan.stop_at_levels_completed) == (
        150, None, 1)
    assert plan.g50t and not plan.blinded and plan.milestone == "M1"
    assert _plan(g50t_args(config, seed, "--max-actions", "150")).max_actions == 150


def test_the_inner_command_carries_r14s_stops_and_guard(tmp_path):
    plan = _plan(g50t_args("S0", 1))
    command = rp.inner_command(plan, rp.Harness(tmp_path, "c", "t", "s"), tmp_path / "out")

    def value(flag):
        return command[command.index(flag) + 1]
    assert value("--game") == GAME and value("--config") == RECORD["profiles"]["S0"]["config_id"]
    assert value("--expect-config-hash") == RECORD["profiles"]["S0"]["sha256"]
    assert (value("--max-actions"), value("--stop-at-levels-completed")) == ("150", "1")
    assert float(value("--cost-cap-usd")) == 42.2 and "--after-summary-turns" not in command


def test_a_path_runs_inner_command_has_no_level_stop(tmp_path):
    plan = _plan(["--approved-block", BLOCK, "--experiment", "arc_path", "--config", "S0",
                  "--game", "ft09", "--seed", "1", "--planned-usd", "125"])
    command = rp.inner_command(plan, rp.Harness(tmp_path, "c", "t", "s"), tmp_path / "out")
    assert "--stop-at-levels-completed" not in command and "--max-actions" not in command


@pytest.mark.parametrize("argv, message", [
    ([*g50t_args()[:6], "--game", "ft09", *g50t_args()[8:]], "plays g50t-5849a774 only"),
    ([*g50t_args()[:6], "--game", "g50t", *g50t_args()[8:]], "plays g50t-5849a774 only"),
    ([*g50t_args()[:6], "--game", "g50t-00000000", *g50t_args()[8:]],
     "plays g50t-5849a774 only"),
    ([*g50t_args()[:6], "--game", "sp80", *g50t_args()[8:]], "plays g50t-5849a774 only"),
    (g50t_args("S2", 1, planned=46.1), "plays S0, S1, S4 only"),
    (g50t_args("S4", 1, planned=38.2), r"plans its arm's guard, \$38.1"),
    (g50t_args("S0", 1, planned=120.0), r"plans its arm's guard, \$42.2"),
    (g50t_args("S4", 1, "--max-actions", "100"), "stop at level 1 cleared or at 150"),
    (g50t_args("S1", 1, "--max-actions", "150", "--after-summary-turns", "5"),
     "no --after-summary-turns"),
    (g50t_args("S4", 2), "S4 runs have seed 1"),
    (g50t_args("S0", 4), "S0 runs have seed 1 or 2 or 3"),
    (g50t_args("S0", 0), "S0 runs have seed 1 or 2 or 3"),
    (g50t_args("S0", 101), "S0 runs have seed 1 or 2 or 3"),
    (g50t_args("S0", 102, "--rerun-of", _rid(1, "S0", 1)), "has seed s \\+ 100 and --rerun-of"),
    (g50t_args("S0", 101, "--rerun-of", _rid(1, "S1", 1)), "has seed s \\+ 100 and --rerun-of"),
    (g50t_args("S0", 101, "--rerun-of", "not-a-run-id"), "has seed s \\+ 100 and --rerun-of"),
    (g50t_args("S1", 201, "--r7-replaces", _rid(1, "S1", 1)), "S1 runs have seed 1 or 2"),
    (g50t_args("S1", 1, "--r7-replaces", _rid(1, "S1", 1)), "for counted arc_path runs only"),
    (g50t_args("S4", 1, block=BLOCK), "runs under block 10-r14 only"),
])
def test_plan_refuses_what_r14_does_not_allow(argv, message):
    with pytest.raises(rp.Refused, match=message):
        _plan(argv)


@pytest.mark.parametrize("argv, message", [
    # R14 lifts the path-game and truncation refusals for arc_g50t only
    (["--approved-block", BLOCK, "--experiment", "arc_path", "--config", "S0", "--game", GAME,
      "--seed", "1", "--planned-usd", "125"], "not a path game"),
    (["--approved-block", BLOCK, "--experiment", "arc_path", "--config", "S0", "--game", "ft09",
      "--seed", "1", "--planned-usd", "125", "--max-actions", "150"], "never truncated"),
    (["--approved-block", BLOCK, "--experiment", "arc_path", "--config", "S0", "--game", "ft09",
      "--seed", "1", "--planned-usd", "42.2"], "D22 cost guard"),
    # block 10-r14 funds arc_g50t only
    (["--approved-block", R14_BLOCK, "--experiment", "arc_path", "--config", "S0", "--game",
      "ft09", "--seed", "1", "--planned-usd", "125"], "funds arc_g50t only"),
    ([*pilot_args()[:1], R14_BLOCK, *pilot_args()[2:]], "funds arc_g50t only"),
    (["--approved-block", R14_BLOCK, "--experiment", "gemini_probe", "--acceptance-check",
      "--planned-usd", "1"], "funds arc_g50t only"),
])
def test_other_experiments_keep_their_refusals(argv, message):
    with pytest.raises(rp.Refused, match=message):
        _plan(argv)


@pytest.mark.parametrize("config", ["S4", "S0", "S1"])
def test_plan_of_an_r14_pilot(config):
    plan = _plan(pilot_args(config))
    assert plan.blinded and plan.g50t and plan.approved_block == PILOT_BLOCK
    assert plan.cost_cap_usd == plan.planned_usd == rp.G50T_PILOT_GUARD_USD[config]
    assert (plan.max_actions, plan.after_summary_turns, plan.stop_at_levels_completed) == (
        15, None, 1)


@pytest.mark.parametrize("argv, message", [
    (pilot_args(actions="50"), "play 15 actions"),
    (["--approved-block", BLOCK, "--experiment", "arc_pilot", "--config", "S0", "--game", GAME,
      "--seed", "1", "--planned-usd", "4.5"], "play 15 actions"),
    (pilot_args("S0", "--after-summary-turns", "5"), "play 15 actions"),
    (pilot_args("S2"), "plays S0, S1, S4 only"),
    ([*pilot_args()[:6], "--game", "g50t", *pilot_args()[8:]], "plays g50t-5849a774 only"),
    # its own block only, and its pilot guard as its planned spend
    (pilot_args("S0", block=BLOCK), "run under block 10-r14-pilots only"),
    (pilot_args("S4", block="3-arc"), "run under block 10-r14-pilots only"),
    (pilot_args("S0", planned=30.0), r"plans its pilot guard, \$4.48"),
    (pilot_args("S1", planned=4.88), r"plans its pilot guard, \$4.89"),
    (pilot_args("S4", planned=4.5), r"plans its pilot guard, \$4.04"),
    (pilot_args("S0", "--rerun-of", _rid(1, "S0", 1)), "never re-runs"),
    # the block funds R14's pilots on G50T only
    (["--approved-block", PILOT_BLOCK, "--experiment", "arc_pilot", "--config", "S0",
      "--game", "ft09", "--seed", "1", "--planned-usd", "4.48", "--max-actions", "15"],
     "funds R14's pilots on g50t-5849a774 only"),
    (["--approved-block", PILOT_BLOCK, "--experiment", "arc_path", "--config", "S0",
      "--game", "ft09", "--seed", "1", "--planned-usd", "125"], "funds arc_pilot only"),
    (["--approved-block", PILOT_BLOCK, "--experiment", "gemini_probe", "--acceptance-check",
      "--planned-usd", "1"], "funds arc_pilot only"),
    (g50t_args("S4", 1, block=PILOT_BLOCK), "runs under block 10-r14 only"),
])
def test_plan_refuses_an_r14_pilot_off_its_rules(argv, message):
    with pytest.raises(rp.Refused, match=message):
        _plan(argv)


# ── The approval: block 10-r14's line comes with a later pull request ──


def test_the_paid_guard_refuses_arc_g50t_until_block_10_r14_is_approved(tmp_path, monkeypatch,
                                                                         capsys):
    """Without block 10-r14's approval line in results/decisions.md the paid guard refuses
    every arc_g50t run, before anything is built or spent; under another approved block,
    even one that lists arc_g50t, it refuses too."""
    paths, h = _g50t_world(tmp_path, monkeypatch, r14=False)
    err = _refusal(paths, h, capsys, g50t_args("S4", 1),
                   "block '10-r14' is not approved: no valid approval line for block "
                   "'10-r14'")
    assert h.calls == [] and not paths.lock.exists()
    assert not paidlock.reservation_path(paths.lock, rp.STREAM).exists()
    assert "approved_block: 10-r14 | experiments:" in err

    with pytest.raises(approval.PaidCallsNotAllowed, match="runs under block 10-r14 only"):
        approval.require_paid_approval(approved_block=BLOCK, experiment="arc_g50t",
                                       planned_usd=38.1, costs_path=paths.costs,
                                       repo=paths.repo)


def test_r14_pilots_need_their_own_approval_line(tmp_path, monkeypatch, capsys):
    """Block 1-pilots lists arc_pilot and has room, but an R14 pilot runs under block
    10-r14-pilots only, whose approval line comes with a later pull request: until then every
    R14 pilot is refused, and a G50T pilot under 1-pilots is refused before the paid guard."""
    paths, h = _g50t_world(tmp_path, monkeypatch, r14=False)
    _refusal(paths, h, capsys, pilot_args("S4"),
             "block '10-r14-pilots' is not approved: no valid approval line")
    _refusal(paths, h, capsys, pilot_args("S4", block=BLOCK),
             "R14's pilots on G50T run under block 10-r14-pilots only")
    assert h.calls == [] and _rows(paths) == []


# ── Full runs, with the harness mocked ────────────────────────────────


def test_an_r14_run_is_accounted_and_recorded(world):
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd)

    assert rp.main(g50t_args("S4", 1), paths=paths) == 0

    (command,) = h.commands
    assert command[command.index("--stop-at-levels-completed") + 1] == "1"
    assert h.inner_kwargs[-1]["log_path"] is None                 # counted: not blinded
    assert h.inner_kwargs[-1]["watch"] is None                    # R16's stall stop is not R14's
    (row,) = _rows(paths)
    assert row["experiment"] == "arc_g50t" and row["cell_or_config"] == "S4"
    assert "approved_block=10-r14;" in row["notes"] and "exit_reason=ACTION_BUDGET" in row["notes"]
    (meta_path,) = (paths.results / "arc_g50t").glob("*/meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["cost_cap_usd"] == meta["planned_usd"] == 38.1 and meta["phase"] == "1b"
    assert meta["truncation_limits"] == {"max_actions": 150, "after_summary_turns": None,
                                         "stop_at_levels_completed": 1}
    assert meta["outcome"]["levels_completed"] == 1
    assert meta["outcome"]["truncation"]["level_stop_fired"] is True
    assert meta["outcome"]["truncation"]["reason"] == "levels_completed>=1"
    assert (meta_path.parent / "scorecard.json").exists()


def test_an_r14_run_that_reaches_its_guard_places_the_hold(world, capsys):
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd, exit_reason="COST_CAP", fired=False,
                                             levels=0)
    assert rp.main(g50t_args("S4", 1), paths=paths) == 0
    (placed,) = _holds(paths)
    assert (placed.record["experiment"], placed.record["cost_cap_usd"]) == ("arc_g50t", 38.1)
    assert placed.record["reason"] == ("ended COST_CAP at its harness cost guard of $38.10 list "
                                       "(R14's guard of S4)")
    _refusal(paths, h, capsys, g50t_args("S0", 1), "1 hold stands")


def test_a_list_spend_past_the_r14_guard_places_the_hold_whatever_the_ending(world):
    paths, h = world

    def past_guard(command, cwd):
        fake_g50t(cwd)
        path = next((cwd / "recordings").glob("*/run_meta.json"))
        run_meta = json.loads(path.read_text(encoding="utf-8"))
        run_meta["cost_guard"] = {"max_usd": 42.2, "estimated_cost_usd": 42.3}
        _write(path, run_meta)
        return 0
    _done(paths, 1)
    h.inner = past_guard
    assert rp.main(g50t_args("S0", 1), paths=paths) == 0
    (placed,) = _holds(paths)
    assert placed.record["spent_list_usd"] == 42.3


def test_an_r14_run_needs_its_guard_of_room_in_the_block(world, capsys):
    paths, h = world
    (first,) = _done(paths, 1)
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "experiment": "arc_g50t", "run_id": first, "cost_usd_list": "320",
        "cost_usd_billed_est": "320", "notes": "approved_block=10-r14; earlier runs"},
        paths.costs)
    _refusal(paths, h, capsys, g50t_args("S0", 1), r"planned \$42.20 would exceed it")


# ── The order and the re-run rule ─────────────────────────────────────


def test_the_first_run_is_s4(world, capsys):
    paths, h = world
    _refusal(paths, h, capsys, g50t_args("S0", 1), "the next run in R14's order .* is S4 seed 1")


@pytest.mark.parametrize("n", range(len(rp.G50T_ORDER)))
def test_each_run_follows_r14s_order(world, capsys, n):
    paths, h = world
    _done(paths, n)
    label, seed = rp.G50T_ORDER[n]
    wrong = next((lb, s) for lb, s in [("S0", 3), ("S1", 3), ("S4", 1), ("S0", 1)]
                 if (lb, s) != (label, seed))
    _refusal(paths, h, capsys, g50t_args(*wrong), f"is {label} seed {seed}")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args(label, seed), paths=paths) == 0


def test_no_run_after_the_seventh(world, capsys):
    paths, h = world
    _done(paths, len(rp.G50T_ORDER))
    _refusal(paths, h, capsys, g50t_args("S1", 3), "R14's 7 runs are done")


@pytest.mark.parametrize("content", [None, "not json", '{"run_id": "another-run"}'])
def test_a_run_folder_without_its_meta_json_stops_the_block(world, capsys, content):
    """A folder in results/arc_g50t/ whose meta.json is missing, unreadable or of another
    run is not left out of R14's order: the block stops until the researcher looks."""
    paths, h = world
    _done(paths, 1)
    stray = paths.results / "arc_g50t" / _rid(2, "S0", 1)
    stray.mkdir(parents=True)
    if content is not None:
        (stray / "meta.json").write_text(content, encoding="utf-8")
    _refusal(paths, h, capsys, g50t_args("S0", 1), "without a readable meta.json of that run")


def test_runs_out_of_order_on_disk_stop_the_block(world, capsys):
    paths, h = world
    _past(paths, _rid(1, "S0", 1))
    _refusal(paths, h, capsys, g50t_args("S4", 1), "not a start of R14's order")


def test_an_error_is_re_run_once_right_after_it(world, capsys):
    paths, h = world
    first, second = _done(paths, 2)[0], _rid(3, "S1", 1)
    _past(paths, second, ending="AGENT_ERROR")
    # the next run in order waits for the re-run
    _refusal(paths, h, capsys, g50t_args("S1", 2), f"its D19 re-run comes next.*--rerun-of "
                                                   f"{second} --seed 101")
    # a re-run names the latest run only, and never one that ended normally
    _refusal(paths, h, capsys, g50t_args("S4", 101, "--rerun-of", first),
             "starts right after the run it replaces")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S1", 101, "--rerun-of", second), paths=paths) == 0
    (row,) = _rows(paths)
    assert f"rerun_of={second}" in row["notes"] and row["run_id"].endswith("-S1-g50t-s101")


def test_r15_allows_two_re_runs_in_all():
    assert rp.G50T_RERUNS == 2


def test_a_second_re_run_is_allowed_and_a_third_stops_the_block(world, capsys):
    """Amendment R15: two re-runs in all, each of another original and right after it. A
    third run that needs a re-run stops the block until the researcher decides."""
    paths, h = world
    _done(paths, 2)
    _past(paths, _rid(3, "S1", 1), ending="API_ERROR")
    _past(paths, _rid(4, "S1", 101), rerun_of=_rid(3, "S1", 1))
    _past(paths, _rid(5, "S1", 2), ending="AGENT_ERROR")
    # the second re-run: the next run in the order waits for it, and it may start
    _refusal(paths, h, capsys, g50t_args("S0", 2), f"its D19 re-run comes next.*--rerun-of "
                                                   f"{_rid(5, 'S1', 2)} --seed 102")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S1", 102, "--rerun-of", _rid(5, "S1", 2)), paths=paths) == 0
    (second,) = [p.name for p in (paths.results / "arc_g50t").iterdir()
                 if p.name.endswith("-S1-g50t-s102")]
    # the order goes on, and the next run (after the real-clock re-run above) errors
    third = "20991231T000000Z-S0-g50t-s2"
    _past(paths, third, ending="SCORECARD_CLOSED")
    _refusal(paths, h, capsys, g50t_args("S0", 102, "--rerun-of", third),
             f"the block's 2 re-runs in all \\(amendment R15\\) were used by "
             f"{_rid(4, 'S1', 101)}, {second}. A further re-run stops the block")
    _refusal(paths, h, capsys, g50t_args("S0", 3), "needs a re-run, but the block's 2 re-runs "
                                                   "in all .*a further re-run stops the block "
                                                   "until the researcher decides")


def test_once_both_re_runs_are_used_an_invalid_re_run_is_refused_for_its_own_reason(world,
                                                                                    capsys):
    """The count of re-runs is checked last: a re-run of a run that is not the latest, or of
    a final ending, is refused as such, not with "a further re-run stops the block"."""
    paths, h = world
    _done(paths, 2)
    _past(paths, _rid(3, "S1", 1), ending="API_ERROR")
    _past(paths, _rid(4, "S1", 101), rerun_of=_rid(3, "S1", 1))
    _past(paths, _rid(5, "S1", 2), ending="AGENT_ERROR")
    _past(paths, _rid(6, "S1", 102), rerun_of=_rid(5, "S1", 2))
    _past(paths, _rid(7, "S0", 2), ending="ACTION_BUDGET")
    _refusal(paths, h, capsys, g50t_args("S0", 102, "--rerun-of", _rid(7, "S0", 2)),
             "it ended ACTION_BUDGET, which D19 makes final")
    _refusal(paths, h, capsys, g50t_args("S0", 101, "--rerun-of", _rid(2, "S0", 1)),
             "starts right after the run it replaces")


@pytest.mark.parametrize("used", [1, 2])
def test_an_errored_seventh_run_points_to_its_re_run_or_the_stop(world, capsys, used):
    """The latest run's error is checked before the end of R14's order, so an errored seventh
    run asks for its re-run (or, with both re-runs used, stops the block), and does not read
    as "R14's 7 runs are done"."""
    paths, h = world
    _done(paths, 4)
    _past(paths, _rid(5, "S0", 2), ending="API_ERROR")
    _past(paths, _rid(6, "S0", 102), rerun_of=_rid(5, "S0", 2))
    if used == 2:
        _past(paths, _rid(7, "S0", 3), ending="AGENT_ERROR")
        _past(paths, _rid(8, "S0", 103), rerun_of=_rid(7, "S0", 3))
    else:
        _past(paths, _rid(7, "S0", 3))
    seventh = _rid(9, "S1", 3)
    _past(paths, seventh, ending="SCORECARD_CLOSED")
    message = (f"its D19 re-run comes next.*--rerun-of {seventh} --seed 103" if used == 1 else
               "needs a re-run, but the block's 2 re-runs in all .*a further re-run stops")
    for args in (g50t_args("S1", 3), g50t_args("S0", 1)):
        _refusal(paths, h, capsys, args, message)


def test_a_re_run_of_a_re_run_is_refused(world, capsys):
    """The seed rule (`g50t_rules`) already refuses it, and `check_g50t_files` does too."""
    paths, h = world
    _done(paths, 2)
    _past(paths, _rid(3, "S1", 1), ending="API_ERROR")
    _past(paths, _rid(4, "S1", 101), ending="AGENT_ERROR", rerun_of=_rid(3, "S1", 1))
    _refusal(paths, h, capsys, g50t_args("S1", 201, "--rerun-of", _rid(4, "S1", 101)),
             "has seed s \\+ 100 and --rerun-of")
    plan = dataclasses.replace(_plan(g50t_args("S1", 101, "--rerun-of", _rid(3, "S1", 1))),
                                  rerun_of=_rid(4, "S1", 101))
    with pytest.raises(rp.Refused, match="D19 never re-runs a re-run"):
        rp.check_g50t_files(plan, paths)


def test_a_re_run_that_errors_is_counted_as_is(world):
    paths, h = world
    _done(paths, 2)
    _past(paths, _rid(3, "S1", 1), ending="API_ERROR")
    _past(paths, _rid(4, "S1", 101), ending="AGENT_ERROR", rerun_of=_rid(3, "S1", 1))
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S1", 2), paths=paths) == 0


@pytest.mark.parametrize("ending", ["ACTION_BUDGET", "GAME_WIN", "COST_CAP"])
def test_a_final_ending_is_not_re_run(world, capsys, ending):
    paths, h = world
    _done(paths, 1)
    _past(paths, _rid(2, "S0", 1), ending=ending)
    _refusal(paths, h, capsys, g50t_args("S0", 101, "--rerun-of", _rid(2, "S0", 1)),
             f"it ended {ending}, which D19 makes final")


def test_a_clock_ending_may_be_re_run_but_need_not_be(world):
    """TIME_BUDGET is re-run only in a provider-latency incident (D20), which the operator
    checks: the launcher neither forces nor forbids its re-run."""
    paths, h = world
    _done(paths, 1)
    _past(paths, _rid(2, "S0", 1), ending="TIME_BUDGET")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S1", 1), paths=paths) == 0
    assert len(_rows(paths)) == 1


def test_a_missing_ending_counts_as_unknown_and_is_re_run(world, capsys):
    paths, h = world
    _done(paths, 1)
    _past(paths, _rid(2, "S0", 1), ending="")
    _refusal(paths, h, capsys, g50t_args("S1", 1), "ended UNKNOWN: its D19 re-run comes next")


@pytest.mark.parametrize("ending", ["ACTION_BUDGET", "GAME_WIN", "TIME_BUDGET"])
@pytest.mark.parametrize("scorecard", [None, "not json", "[]", {"environments": []}])
def test_an_unreadable_scorecard_counts_as_unknown_and_is_re_run(world, capsys, ending,
                                                                 scorecard):
    """PREREG §0.3 line 2: a run that is final under D19 but whose scorecard cannot be read is
    re-run once, as UNKNOWN, by the rule analysis/r14.py reads (`scorecard_problem`): the
    next run in the order waits for it, and its re-run is allowed."""
    paths, h = world
    _done(paths, 1)
    second = _rid(2, "S0", 1)
    _past(paths, second, ending=ending, scorecard=scorecard)
    _refusal(paths, h, capsys, g50t_args("S1", 1),
             f"{second}, ended UNKNOWN: its D19 re-run comes next")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S0", 101, "--rerun-of", second), paths=paths) == 0


def test_a_guard_stop_without_a_scorecard_stays_final(world, capsys):
    """A guard stop is never re-run automatically (R14 change 5), as analysis/r14.py reads
    it (COST_CAP in either exit field), scorecard or not."""
    paths, h = world
    _done(paths, 1)
    second = _rid(2, "S0", 1)
    _past(paths, second, ending="AGENT_ERROR", exit_reason="COST_CAP", scorecard=None)
    _refusal(paths, h, capsys, g50t_args("S0", 101, "--rerun-of", second),
             "it ended COST_CAP, which D19 makes final")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S1", 1), paths=paths) == 0


def test_a_scorecard_of_another_game_stops_the_block(world, capsys):
    paths, h = world
    (first,) = _done(paths, 1)
    card = _card(0, 150)
    card["environments"][0]["id"] = "ft09-abcd1234"
    _write(paths.results / "arc_g50t" / first / "scorecard.json", card)
    _refusal(paths, h, capsys, g50t_args("S0", 1), "not G50T: stop and ask the researcher")


def test_a_run_without_a_scorecard_after_a_real_run_is_re_run(world, capsys):
    """End to end: the launcher writes no scorecard.json when the scorecard could not be
    fetched (patch 0015), and the next invocation then asks for the run's D19 re-run."""
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd, scorecard=False)
    assert rp.main(g50t_args("S4", 1), paths=paths) == 0
    (run_dir,) = (paths.results / "arc_g50t").iterdir()
    assert not (run_dir / "scorecard.json").exists()
    _refusal(paths, h, capsys, g50t_args("S0", 1), "ended UNKNOWN: its D19 re-run comes next")
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S4", 101, "--rerun-of", run_dir.name), paths=paths) == 0
    assert rp.main(g50t_args("S0", 1), paths=paths) == 0


def test_a_run_that_could_not_be_accounted_for_stops_the_block(world, monkeypatch, capsys):
    """A run whose costs row could not be written leaves its results/arc_g50t/ folder, made
    before the run, without meta.json. After the operator adds the row by hand and deletes
    the lock and the reservation, as the lock says, the block still stops: the run is not
    left out of R14's order."""
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd)

    def disk_full(row, path):
        raise OSError("disk full")
    with monkeypatch.context() as m, pytest.raises(OSError, match="disk full"):
        m.setattr(costs, "append_row", disk_full)
        rp.main(g50t_args("S4", 1), paths=paths)
    (lost,) = (paths.results / "arc_g50t").iterdir()
    assert not (lost / "meta.json").exists()
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "experiment": "arc_g50t", "run_id": lost.name, "cost_usd_list": "20",
        "cost_usd_billed_est": "20", "notes": "approved_block=10-r14; added by hand"},
        paths.costs)
    paths.lock.unlink()
    paidlock.reservation_path(paths.lock, rp.STREAM).unlink(missing_ok=True)
    _refusal(paths, h, capsys, g50t_args("S4", 1), "without a readable meta.json of that run")
    _refusal(paths, h, capsys, g50t_args("S0", 1), "without a readable meta.json of that run")


def test_a_costs_row_without_its_run_folder_stops_the_block(world, capsys):
    """A run accounted in another checkout's ledger, or whose folder was removed, is not left
    out of R14's order either."""
    paths, h = world
    _done(paths, 1)
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "experiment": "arc_g50t", "run_id": _rid(2, "S0", 1), "cost_usd_list": "20",
        "cost_usd_billed_est": "20", "notes": "approved_block=10-r14; elsewhere"}, paths.costs)
    _refusal(paths, h, capsys, g50t_args("S0", 1), "rows of runs with no folder")


def test_the_order_is_checked_again_under_the_lock(world, monkeypatch, capsys):
    paths, h = world
    check_paid = rp.check_paid

    def check_paid_then_a_run_lands(plan, paths_, lock, record):
        granted = check_paid(plan, paths_, lock, record)
        _past(paths, _rid(1, "S4", 1))
        return granted
    monkeypatch.setattr(rp, "check_paid", check_paid_then_a_run_lands)
    _refusal(paths, h, capsys, g50t_args("S4", 1), "is S0 seed 1, not S4 seed 1")
    assert not paths.lock.exists()
    assert not paidlock.reservation_path(paths.lock, rp.STREAM).exists()


# ── R14's pilots: arc_pilot's blinding, the exit status reduced ───────


@pytest.mark.parametrize("ending, agent_ending, shown", [
    ("ACTION_BUDGET", "ACTION_BUDGET", rp.PILOT_NO_ERROR),
    ("GAME_WIN", "GAME_WIN", rp.PILOT_NO_ERROR),
    ("AGENT_ERROR", "AGENT_ERROR", rp.PILOT_ERROR),
    ("SCORECARD_CLOSED", "API_ERROR", rp.PILOT_ERROR),
    ("TIME_BUDGET", "TIME_BUDGET", rp.PILOT_ERROR),
])
def test_an_r14_pilot_shows_only_error_or_no_error(world, ending, agent_ending, shown):
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd, exit_reason=ending, levels=0, actions=15,
                                             agent_exit_reason=agent_ending, fired=False)
    rp.main(pilot_args("S1"), paths=paths)

    (command,) = h.commands
    assert command[command.index("--max-actions") + 1] == "15"
    assert command[command.index("--stop-at-levels-completed") + 1] == "1"
    assert h.inner_kwargs[-1]["log_path"].name == rp.BLINDED_LOG
    (meta_path,) = (paths.results / "arc_pilot").glob("*/meta.json")
    text = meta_path.read_text(encoding="utf-8")
    meta = json.loads(text)
    assert meta["exit_reason"] == meta["agent_exit_reason"] == shown
    assert ending not in text and agent_ending not in text and '"levels_completed"' not in text
    assert "outcome" not in meta and meta["tokens"]["reasoning_tokens"] is None
    (row,) = _rows(paths)
    assert f"exit_reason={shown}" in row["notes"] and ending not in row["notes"]
    assert row["reasoning_tokens"] == ""
    raw = json.loads((paths.raw / "arc_pilot" / meta["run_id"] / "result.json").read_text())
    assert raw["exit_reason"] == ending                       # kept, in raw only


def test_an_r14_pilot_at_its_guard_places_a_blinded_hold(world):
    paths, h = world
    h.inner = lambda command, cwd: fake_g50t(cwd, exit_reason="GAME_WIN", levels=0,
                                             agent_exit_reason="COST_CAP", fired=False)
    rp.main(pilot_args("S0"), paths=paths)
    (placed,) = _holds(paths)
    assert placed.record["exit_reason"] == placed.record["agent_exit_reason"] == rp.PILOT_NO_ERROR
    assert placed.record["reason"] == ("ended COST_CAP at its harness cost guard of $4.48 list "
                                       "(R14's pilot guard of S0)")


def test_a_path_pilot_keeps_its_own_blinding():
    plan = _plan(["--approved-block", BLOCK, "--experiment", "arc_pilot", "--config", "S0",
                  "--game", "ft09", "--seed", "1", "--planned-usd", "15", "--max-actions", "50"])
    assert not plan.g50t and plan.stop_at_levels_completed is None
    assert rp.shown_ending(plan, "GAME_WIN") == rp.BLINDED_ENDING
    assert rp.shown_ending(plan, "AGENT_ERROR") == "AGENT_ERROR"
    assert rp.shown_ending(plan, "COST_CAP") == "COST_CAP"


# ── The offline smoke's G50T checks (arc/run_path_offline.py) ─────────


def _acct(*, levels=1, reason="levels_completed>=1", fired=True, compactions=1, cap=38.1,
          max_actions=150):
    return SimpleNamespace(
        n_http_requests=18, n_calls=18, exit_reason="ACTION_BUDGET",
        agent_exit_reason="ACTION_BUDGET",
        detail={"cost_guard": {"max_usd": cap}, "arc_environment": {"kind": "local"},
                "n_compactions": compactions, "context_trims": 0,
                "truncation_limits": {"max_actions": max_actions, "after_summary_turns": None,
                                      "stop_at_levels_completed": 1}},
        outcome={"levels_completed": levels, "n_steps": 17,
                 "truncation": {"reason": reason, "level_stop_fired": fired}})


def _bodies(actions=17, summaries=1):
    body = {"service_tier": "standard", "generation_config": {"thinking_level": "high"}}
    summary = {**body, "system_instruction": offline_smoke.SUMMARY_SYSTEM_PROMPT}
    return [body] * actions + [summary] * summaries


def _smoke_meta(label="S4", levels=1, fired=True):
    return {"cost_cap_usd": rp.G50T_GUARD_USD[label],
            "truncation_limits": {"max_actions": 150, "after_summary_turns": None,
                                  "stop_at_levels_completed": 1},
            "outcome": {"levels_completed": levels, "truncation": {"level_stop_fired": fired}}}


def test_the_smoke_passes_a_level_1_stop_and_flags_a_missing_one():
    case = next(c for c in rpo.CASES if c["name"] == "g50t-S4")
    plan = _plan(g50t_args("S4", 1))
    assert rpo.check_case(case, 0, _acct(), _bodies(), plan, _smoke_meta()) == []

    problems = rpo.check_case(case, 0, _acct(levels=0, reason="max_actions=150", fired=False),
                              _bodies(), plan,
                              _smoke_meta(levels=0, fired=False))
    assert any("level stop" in p for p in problems)
    assert any("meta.json outcome" in p for p in problems)
    problems = rpo.check_case(case, 0, _acct(cap=120.0), _bodies(), plan, _smoke_meta())
    assert any("cost guard" in p for p in problems)


def _s0_bodies(n: int = 17, *, later_items: int = 1, frame: int = 88_000) -> list[dict]:
    """S0's action requests on G50T as the harness sends them: the first holds one step, the
    second two steps and the reply between them, and each later one `later_items` items."""
    body = {"service_tier": "standard", "generation_config": {"thinking_level": "high"}}

    def step():
        return {"type": "user_input", "content": [{"type": "text", "text": "x" * frame}]}
    reply = {"type": "model_output", "content": [{"type": "text", "text": "turn: ACTION4"}]}
    later = {1: [step()], 2: [reply, step()]}.get(later_items, [step(), reply, step()])
    return ([{**body, "input": [step()]}, {**body, "input": [step(), reply, step()]}]
            + [{**body, "input": later} for _ in range(n - 2)])


def test_the_smoke_checks_that_s0_holds_one_step():
    """R14 change 8's first precondition: from the third action request on, S0 holds one
    step within its 175,000-character cap; two steps, a reply kept, or a larger window fail,
    and the PASS line prints the window's size."""
    cap = RECORD["profiles"]["S0"]["config"]["agent"]["MAX_CONTEXT_LENGTH"]
    assert cap == 175_000
    problems, sizes = rpo.s0_window(_s0_bodies(), cap)
    assert problems == [] and len(sizes) == 15 and len(set(sizes)) == 1
    assert rpo.window_note(sizes) == (f" s0_window=1 step of {sizes[0]:,} chars "
                                      f"(action requests 3-17)")
    assert any("not one step" in p for p in rpo.s0_window(_s0_bodies(later_items=2), cap)[0])
    assert any("not one step" in p for p in rpo.s0_window(_s0_bodies(later_items=3), cap)[0])
    assert any("above its cap" in p for p in rpo.s0_window(_s0_bodies(frame=180_000), cap)[0])
    assert rpo.s0_window(_s0_bodies(2), cap)[0] == ["no S0 action request from the third on"]

    case = next(c for c in rpo.CASES if c["name"] == "g50t-S0")
    plan = _plan(g50t_args("S0", 1))
    acct = _acct(compactions=0, cap=42.2)
    acct.n_http_requests = acct.n_calls = 17
    meta = _smoke_meta("S0")
    assert rpo.check_case(case, 0, acct, _s0_bodies(), plan, meta) == []
    problems = rpo.check_case(case, 0, acct, _s0_bodies(later_items=2), plan, meta)
    assert any("not one step" in p for p in problems)


def test_the_smoke_plans_its_pilot_as_r14_does():
    pilot = next(c for c in rpo.CASES if c.get("r14") == "arc_pilot")
    plan = rpo.r14_plan(pilot, RECORD)
    assert plan.approved_block == PILOT_BLOCK and plan.blinded and plan.g50t
    assert plan.cost_cap_usd == rp.G50T_PILOT_GUARD_USD[pilot["labels"][0]]


def test_the_smoke_cases_are_r14s_first_three_arms_and_a_pilot():
    r14 = [c for c in rpo.CASES if c.get("r14")]
    assert [(c["labels"][0], c["seed"]) for c in r14 if c["r14"] == "arc_g50t"] == list(
        rp.G50T_ORDER[:3])
    assert [c["r14"] for c in r14].count("arc_pilot") == 1
    assert all(c["game"] == GAME and c["script"] == rpo.G50T_SOLUTION for c in r14)
    assert rpo.G50T_SOLUTION == (["ACTION4"] * 4 + ["ACTION5"] + ["ACTION2"] * 7
                                 + ["ACTION4"] * 5)

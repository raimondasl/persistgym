"""arc/account_killed.py: the accounting of a paid ARC run whose launcher was killed. As in
arc/test_run_path_g50t.py, the harness files are fakes, the approval checks run against a
throwaway git repository, and nothing calls a model, ARC or the network."""

from __future__ import annotations

import dataclasses
import json
import os
import re
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from arc import account_killed as ak
from arc import pricing, r16
from arc import run_path as rp
from arc.test_r16_design import NO_REPLY, REPLIED, put_run, run_id
from arc.test_run_path import (  # noqa: F401 - isolated_env is an autouse fixture
    BILLED,
    LIST,
    RECORD,
    _rows,
    _write,
    isolated_env,
)
from arc.test_run_path_g50t import _g50t_world, _past, _rid, fake_g50t, g50t_args
from arc.test_run_path_r16 import NOW, fake_repeat, repeat_args, repeat_world, set_clock
from common import costs, hold, paidlock
from common.tests.gitrepo import git_in, git_out, write_decisions

RUN = "20261201T000000Z-S0-g50t-s3"           # the killed run: S0 seed 3, R14's sixth
START = datetime(2026, 12, 1, tzinfo=UTC)
LAST = datetime(2026, 12, 1, 4, 23, 7, tzinfo=UTC)
CAUSE = "the PC restarted and killed the launcher"
LAUNCHER = g50t_args("S0", 3)


@pytest.fixture
def world(tmp_path, monkeypatch):
    """R14's runs before the killed one (S0 seed 2 ended UNKNOWN and was re-run once, as in
    the real block), the killed run's folder, made by the launcher, and its scratch folder.
    The scratch folder's creation time reads as not recorded, unless a test sets it."""
    paths, h = _g50t_world(tmp_path, monkeypatch)
    monkeypatch.setattr(ak, "_birth_time", lambda scratch: None)
    for day, (label, seed) in enumerate(rp.G50T_ORDER[:4], 1):
        _past(paths, _rid(day, label, seed))
    _past(paths, _rid(5, "S0", 2), ending="", scorecard=None)
    _past(paths, _rid(6, "S0", 102), rerun_of=_rid(5, "S0", 2))
    (paths.results / "arc_g50t" / RUN).mkdir(parents=True)
    return paths, h, _scratch(tmp_path / "arcrun-test")


def _scratch(scratch: Path) -> Path:
    """The harness files of a run killed mid-play: two steps, no result.json, run_meta.json
    with no ending, the frozen S0 config, every file last written at LAST."""
    fake_g50t(scratch)
    (scratch / "out" / "result.json").unlink()
    (run_meta,) = scratch.glob("recordings/*/run_meta.json")
    meta = json.loads(run_meta.read_text(encoding="utf-8"))
    meta.update(exit_reason="UNKNOWN", agent_exit_reason=None, game_id=rp.G50T_GAME,
                duration_seconds=None)
    _write(run_meta, meta)
    _write(scratch / "out" / "config.json", RECORD["profiles"]["S0"]["config"])
    for p in scratch.rglob("*"):
        if p.is_file():
            os.utime(p, (LAST.timestamp(), LAST.timestamp()))
    return scratch


def _argv(paths: rp.Paths, scratch: Path, *extra: str, commit: str | None = None,
          launcher: list[str] = LAUNCHER, run_id: str = RUN, ended: bool = True) -> list[str]:
    """The tool's arguments. `ended` gives --harness-ended, which writing needs."""
    commit = commit or git_out(paths.repo, "rev-parse", "HEAD").strip()
    return ["--run-id", run_id, "--scratch", str(scratch), "--git-commit", commit,
            "--git-dirty", "true", "--cause", CAUSE, "--repo", str(paths.repo),
            "--results", str(paths.results), "--raw", str(paths.raw), "--costs",
            str(paths.costs), "--lock", str(paths.lock), *(["--harness-ended"] if ended else []),
            *extra, "--", *launcher]


def _nothing_written(paths: rp.Paths) -> bool:
    return (not _rows(paths) and not (paths.results / "arc_g50t" / RUN / "meta.json").exists()
            and not (paths.raw / "arc_g50t" / RUN).exists())


def _refused(paths, scratch, capsys, message, *extra, **kwargs) -> None:
    capsys.readouterr()
    assert ak.main(_argv(paths, scratch, *extra, **kwargs)) == 2
    err = capsys.readouterr().err
    assert message in err, err
    assert _nothing_written(paths)


# ── What it writes ─────────────────────────────────────────────────────


def test_it_writes_the_costs_row_and_meta_json_as_the_launcher_would(world, capsys):
    paths, _h, scratch = world
    commit = git_out(paths.repo, "rev-parse", "HEAD").strip()
    assert ak.main(_argv(paths, scratch)) == 0

    (row,) = _rows(paths)
    assert (row["run_id"], row["experiment"], row["cell_or_config"]) == (RUN, "arc_g50t", "S0")
    assert (row["cost_usd_list"], row["cost_usd_billed_est"]) == (f"{LIST:.6f}", f"{BILLED:.6f}")
    assert row["n_calls"] == "2" and row["git_commit"] == commit
    notes = row["notes"]
    assert notes.startswith("approved_block=10-r14; ") and "exit_reason=UNKNOWN" in notes
    assert "git_dirty=True" in notes          # the explicit argument, not the clean test repo
    assert notes.endswith(f"accounted after a kill by arc/account_killed.py on "
                          f"{row['timestamp_utc'][:10]} ({CAUSE}); a request in flight at the "
                          f"kill may be missing")

    meta = json.loads((paths.results / "arc_g50t" / RUN / "meta.json").read_text("utf-8"))
    assert (meta["git_commit"], meta["git_dirty"]) == (commit, True)
    assert (meta["started_utc"], meta["finished_utc"]) == (
        "2026-12-01T00:00:00+00:00", "2026-12-01T04:23:07+00:00")
    assert (meta["exit_reason"], meta["agent_exit_reason"]) == ("UNKNOWN", None)
    assert meta["cost_usd"]["billed_est"] == round(BILLED, 6)
    assert meta["cost_usd"]["costs_csv_row_appended"] is True
    assert (meta["phase"], meta["approved_block"], meta["planned_usd"]) == ("1b", "10-r14", 42.2)
    assert meta["config_hash"] == RECORD["profiles"]["S0"]["sha256"]
    assert meta["config_freeze"]["patched_commit"] == RECORD["patched_commit"]
    assert meta["config_freeze"]["patch_series_sha256"] == RECORD["patch_series"]["sha256"]
    assert meta["hold_placed"] is False and meta["rerun_of"] is None
    killed = meta["accounted_after_kill"]
    assert (killed["by"], killed["cause"]) == ("arc/account_killed.py", CAUSE)
    assert killed["last_activity_utc"] == meta["finished_utc"]
    assert "in flight" in killed["missing"] and "run ID's time" in killed["started_utc_from"]
    assert killed["scratch_folder"] == scratch.name
    assert (paths.raw / "arc_g50t" / RUN / "harness" / "step_001.json").is_file()
    assert not (paths.results / "arc_g50t" / RUN / "scorecard.json").exists()
    out = capsys.readouterr().out
    assert "Written:" in out and "delete by hand the lock" in out
    assert scratch.is_dir()                    # the tool deletes nothing


def test_the_lock_gives_the_start_and_is_left_in_place(world, monkeypatch):
    paths, _h, scratch = world
    paths.lock.write_text(json.dumps({"run_id": RUN, "pid": 4242, "host": "h",
                                      "started_utc": "2026-12-01T00:00:02+00:00"}), "utf-8")
    reservation = paidlock.reservation_path(paths.lock, rp.STREAM)
    reservation.write_text(json.dumps({"run_id": RUN, "approved_block": "10-r14",
                                       "experiment": "arc_g50t", "phase": "1b",
                                       "planned_usd": "42.2"}), "utf-8")
    monkeypatch.setattr(paidlock, "holder_alive", lambda info: None)
    assert ak.main(_argv(paths, scratch)) == 0
    meta = json.loads((paths.results / "arc_g50t" / RUN / "meta.json").read_text("utf-8"))
    assert meta["started_utc"] == "2026-12-01T00:00:02+00:00"
    assert paths.lock.exists() and reservation.exists()       # read, never deleted
    assert not paidlock.last_run_path(paths.lock, rp.STREAM).exists()


@pytest.mark.parametrize("born, started, source", [
    # between the run ID's time and the oldest scratch file: the launcher's own start
    (datetime(2026, 12, 1, 0, 0, 41, 500000, tzinfo=UTC), "2026-12-01T00:00:41+00:00",
     "scratch folder's creation time"),
    # after the oldest scratch file, or before the run ID's time: not the run's, not used
    (datetime(2026, 12, 1, 4, 30, tzinfo=UTC), "2026-12-01T00:00:02+00:00", "paid-run lock"),
    (datetime(2026, 11, 30, 23, 59, tzinfo=UTC), "2026-12-01T00:00:02+00:00", "paid-run lock"),
])
def test_the_scratch_folders_creation_time_gives_the_start(world, monkeypatch, born, started,
                                                           source):
    paths, _h, scratch = world
    paths.lock.write_text(json.dumps({"run_id": RUN, "pid": 4242, "host": "h",
                                      "started_utc": "2026-12-01T00:00:02+00:00"}), "utf-8")
    monkeypatch.setattr(paidlock, "holder_alive", lambda info: None)
    monkeypatch.setattr(ak, "_birth_time", lambda s: born if s == scratch else None)
    assert ak.main(_argv(paths, scratch)) == 0
    meta = json.loads((paths.results / "arc_g50t" / RUN / "meta.json").read_text("utf-8"))
    assert meta["started_utc"] == started
    assert source in meta["accounted_after_kill"]["started_utc_from"]


def test_a_start_before_the_run_ids_time_is_refused(world, capsys):
    paths, _h, scratch = world
    _refused(paths, scratch, capsys, "is earlier than its run ID's time",
             "--started-utc", "2026-11-30T23:59:00+00:00")


def test_the_raw_path_is_relative_to_the_runs_checkout(world):
    """Run from one checkout (this one) for a run of another (`--repo`), meta.json still
    gives the copy of the harness files relative to the run's checkout."""
    paths, _h, scratch = world
    paths = dataclasses.replace(paths, raw=paths.repo / "results" / "raw")
    assert ak.main(_argv(paths, scratch)) == 0
    meta = json.loads((paths.results / "arc_g50t" / RUN / "meta.json").read_text("utf-8"))
    assert meta["raw_transcript_path"] == f"results/raw/arc_g50t/{RUN}"


def test_check_writes_nothing(world, capsys):
    paths, _h, scratch = world
    assert ak.main(_argv(paths, scratch, "--check", ended=False)) == 0
    out = capsys.readouterr().out
    assert "nothing written" in out and "no ARC run is still going" in out
    assert "--harness-ended" in out
    assert f'"run_id": "{RUN}"' in out and '"input_tokens"' in out   # the full costs row
    assert _nothing_written(paths)


def test_help_needs_no_launcher_arguments(capsys):
    with pytest.raises(SystemExit) as e:
        ak.main(["--help"])
    assert e.value.code == 0 and "--harness-ended" in capsys.readouterr().out


def test_a_scratch_file_written_recently_needs_harness_ended(world, capsys):
    """The harness may outlive its launcher, so a scratch file less than 15 minutes old is
    refused unless the operator says the harness has ended."""
    paths, _h, scratch = world
    soon = LAST + timedelta(minutes=5)
    capsys.readouterr()
    for extra in ((), ("--check",)):
        assert ak.main(_argv(paths, scratch, *extra, ended=False), now=soon) == 2
        assert "the harness may still be running" in capsys.readouterr().err
        assert _nothing_written(paths)
    assert ak.main(_argv(paths, scratch), now=soon) == 0
    assert len(_rows(paths)) == 1


def test_writing_needs_harness_ended_even_after_a_quiet_hour(world, capsys):
    """A quiet scratch folder does not show that the harness has ended (a model request with
    no timeout can stall for hours), so writing always needs the operator's --harness-ended."""
    paths, _h, scratch = world
    later = LAST + timedelta(hours=1)
    capsys.readouterr()
    assert ak.main(_argv(paths, scratch, ended=False), now=later) == 2
    assert "writing needs --harness-ended" in capsys.readouterr().err
    assert _nothing_written(paths)
    assert ak.main(_argv(paths, scratch, "--check", ended=False), now=later) == 0
    assert _nothing_written(paths)
    assert ak.main(_argv(paths, scratch), now=later) == 0
    assert len(_rows(paths)) == 1


def test_the_real_creation_time_is_utc(tmp_path):
    folder = tmp_path / "arcrun-born"
    folder.mkdir()
    born = ak._birth_time(folder)
    if getattr(folder.stat(), "st_birthtime", None) is None:   # no creation time recorded
        assert born is None
        return
    assert born is not None and born.utcoffset() == timedelta(0)
    assert abs(datetime.now(UTC) - born) < timedelta(minutes=5)


def test_after_the_accounting_the_launcher_asks_for_the_second_re_run(world, capsys):
    """End to end under R15: the killed run ends UNKNOWN, so the next run in the order waits
    for its D19 re-run, which is the block's second, and that re-run may start."""
    paths, h, scratch = world
    assert ak.main(_argv(paths, scratch)) == 0
    capsys.readouterr()
    assert rp.main(g50t_args("S1", 3), paths=paths) == 2
    assert f"its D19 re-run comes next, right after it (--rerun-of {RUN} --seed 103)" in (
        capsys.readouterr().err)
    h.inner = lambda command, cwd: fake_g50t(cwd)
    assert rp.main(g50t_args("S0", 103, "--rerun-of", RUN), paths=paths) == 0


# ── What it refuses ────────────────────────────────────────────────────


def test_a_run_with_meta_json_is_refused(world, capsys):
    paths, _h, scratch = world
    _write(paths.results / "arc_g50t" / RUN / "meta.json", {"run_id": RUN})
    capsys.readouterr()
    assert ak.main(_argv(paths, scratch)) == 2
    assert "accounted for already" in capsys.readouterr().err
    assert not _rows(paths)


def test_a_run_with_a_costs_row_is_refused(world, capsys):
    paths, _h, scratch = world
    costs.append_row({c: "" for c in costs.COLUMNS} | {
        "run_id": RUN, "experiment": "arc_g50t", "cost_usd_list": "1",
        "cost_usd_billed_est": "1"}, paths.costs)
    capsys.readouterr()
    assert ak.main(_argv(paths, scratch)) == 2
    assert "has a row of run" in capsys.readouterr().err
    assert len(_rows(paths)) == 1 and not (paths.raw / "arc_g50t" / RUN).exists()


def test_a_scratch_folder_without_steps_is_refused(world, capsys):
    paths, _h, scratch = world
    for step in scratch.glob("recordings/*/step_*.json"):
        step.unlink()
    _refused(paths, scratch, capsys, "has no harness step files")


def test_a_scratch_folder_of_another_profile_is_refused(world, capsys):
    paths, _h, scratch = world
    _write(scratch / "out" / "config.json", RECORD["profiles"]["S1"]["config"])
    _refused(paths, scratch, capsys, "is not the frozen S0 profile")


def test_a_scratch_folder_older_than_the_run_is_refused(world, capsys):
    paths, _h, scratch = world
    early = datetime(2026, 11, 30, tzinfo=UTC).timestamp()
    os.utime(scratch / "out" / "config.json", (early, early))
    _refused(paths, scratch, capsys, "is older than the run's start")


def test_a_lock_whose_process_may_still_run_is_refused(world, capsys, monkeypatch):
    paths, _h, scratch = world
    paths.lock.write_text(json.dumps({"run_id": RUN, "pid": 4242,
                                      "started_utc": "2026-12-01T00:00:02+00:00"}), "utf-8")
    monkeypatch.setattr(paidlock, "holder_alive", lambda info: "process 4242 is still running")
    _refused(paths, scratch, capsys, "process 4242 is still running")
    assert paths.lock.exists()


def test_a_lock_of_another_run_is_refused(world, capsys):
    paths, _h, scratch = world
    paths.lock.write_text(json.dumps({"run_id": "another-run", "pid": 1}), "utf-8")
    _refused(paths, scratch, capsys, "names run 'another-run'")


def test_a_lock_the_launcher_kept_is_refused(world, capsys, monkeypatch):
    paths, _h, scratch = world
    paths.lock.write_text(json.dumps({"run_id": RUN, "pid": 1, "kept_because": "disk full"}),
                          "utf-8")
    monkeypatch.setattr(paidlock, "holder_alive", lambda info: None)
    _refused(paths, scratch, capsys, "kept the lock")


def test_a_reservation_that_disagrees_is_refused(world, capsys):
    paths, _h, scratch = world
    paidlock.reservation_path(paths.lock, rp.STREAM).write_text(json.dumps({
        "run_id": RUN, "approved_block": "10-r14", "experiment": "arc_g50t", "phase": "1b",
        "planned_usd": "46.1"}), "utf-8")
    _refused(paths, scratch, capsys, "check the launcher arguments")


@pytest.mark.parametrize("field, value", [("agent_exit_reason", "COST_CAP"),
                                          ("exit_reason", "COST_CAP"),
                                          ("cost_guard", {"max_usd": 42.2,
                                                          "estimated_cost_usd": 42.3})])
def test_a_run_that_needs_a_hold_is_refused(world, capsys, field, value):
    paths, _h, scratch = world
    (run_meta,) = scratch.glob("recordings/*/run_meta.json")
    meta = json.loads(run_meta.read_text(encoding="utf-8"))
    meta[field] = value
    _write(run_meta, meta)
    _refused(paths, scratch, capsys, "Stop and ask the researcher")
    assert not hold.read_holds(paths.lock)                  # it never places a hold


def test_a_run_past_its_guard_by_the_accounting_is_refused(world, capsys, monkeypatch):
    paths, _h, scratch = world
    monkeypatch.setattr(rp, "cost_cap_ending", lambda s: None)
    monkeypatch.setattr(rp, "accounted_cost_cap", lambda plan, acct: {"spent_list_usd": 50})
    _refused(paths, scratch, capsys, "it needs a hold")


def test_a_run_the_hold_record_names_is_refused(world, capsys):
    paths, _h, scratch = world
    hold.place_hold(paths.lock, run_id=RUN, experiment="arc_g50t", reason="test")
    _refused(paths, scratch, capsys, "names run")


def test_an_arc_g50t_run_without_its_folder_is_refused(world, capsys):
    paths, _h, scratch = world
    (paths.results / "arc_g50t" / RUN).rmdir()
    _refused(paths, scratch, capsys, "does not exist. The launcher makes")


def test_a_run_out_of_r14s_order_is_refused(world, capsys):
    paths, _h, scratch = world
    run = "20261201T000000Z-S1-g50t-s3"
    (paths.results / "arc_g50t" / RUN).rmdir()
    (paths.results / "arc_g50t" / run).mkdir()
    capsys.readouterr()
    assert ak.main(_argv(paths, scratch, run_id=run, launcher=g50t_args("S1", 3))) == 2
    assert "R14's order would not have let this run start" in capsys.readouterr().err
    assert not _rows(paths)


@pytest.mark.parametrize("launcher, message", [
    (g50t_args("S0", 2), "give the arguments the run was started with"),
    (g50t_args("S0", 3, planned=46.1), "the run's launcher arguments"),
])
def test_launcher_arguments_of_another_run_are_refused(world, capsys, launcher, message):
    paths, _h, scratch = world
    _refused(paths, scratch, capsys, message, launcher=launcher)


@pytest.mark.parametrize("commit, message", [("not-a-commit", "--git-commit / --git-dirty"),
                                             ("0" * 40, "is not a commit of")])
def test_a_bad_git_commit_is_refused(world, capsys, commit, message):
    paths, _h, scratch = world
    _refused(paths, scratch, capsys, message, commit=commit)


def _two_harness_runs(scratch: Path) -> None:
    (run,) = scratch.glob("recordings/*/")
    shutil.copytree(run, run.with_name(run.name + "-2"))


def _another_game(scratch: Path) -> None:
    (run_meta,) = scratch.glob("recordings/*/run_meta.json")
    _write(run_meta, json.loads(run_meta.read_text(encoding="utf-8")) | {"game_id": "ft09-x"})


@pytest.mark.parametrize("change, message", [
    (lambda s: shutil.rmtree(s), "the scratch folder"),
    (_two_harness_runs, "holds 2 harness runs"),
    (_another_game, "the harness run is of game ft09-x"),
])
def test_a_scratch_folder_that_is_not_the_runs_is_refused(world, capsys, change, message):
    paths, _h, scratch = world
    change(scratch)
    _refused(paths, scratch, capsys, message)


def test_a_cause_with_the_blocks_tag_is_refused(world, capsys):
    paths, _h, scratch = world
    _refused(paths, scratch, capsys, "--cause must be", "--cause", "approved_block=10-r14")


def test_harness_files_without_a_model_call_are_refused(world, capsys, monkeypatch):
    paths, _h, scratch = world
    real = rp.account_game
    monkeypatch.setattr(rp, "account_game", lambda plan, d, price: dataclasses.replace(
        real(plan, d, price), n_http_requests=0, usage=pricing.Usage()))
    _refused(paths, scratch, capsys, "record no model call")


def test_a_freeze_record_that_differs_at_the_runs_commit_is_refused(world, capsys):
    paths, _h, scratch = world
    record = paths.repo / rp.FREEZE_GIT_PATH
    original = record.read_bytes()
    record.write_text(json.dumps(json.loads(original) | {"x": 1}), encoding="utf-8")
    git_in(paths.repo, "commit", "-q", "-am", "another freeze record")
    then = git_out(paths.repo, "rev-parse", "HEAD").strip()
    record.write_bytes(original)
    git_in(paths.repo, "commit", "-q", "-am", "the freeze record back")
    _refused(paths, scratch, capsys, f"at the run's commit {then[:12]} differs from",
             commit=then)


def test_a_block_without_its_approval_line_is_refused(world, capsys):
    paths, _h, scratch = world
    write_decisions(paths.repo, "# Decisions log\n\n")
    _refused(paths, scratch, capsys, "has no approval line of block 10-r14")


def test_the_launcher_arguments_are_required(world, capsys):
    paths, _h, scratch = world
    argv = _argv(paths, scratch)
    assert ak.main(argv[:argv.index("--")]) == 2
    assert "after `--`" in capsys.readouterr().err


# ── PREREG §17.15 ──────────────────────────────────────────────────────


def test_prereg_states_amendment_r15():
    text = (rp.runmeta.REPO_ROOT / "PREREG.md").read_text(encoding="utf-8")
    sec = text[text.index("### 17.15 Amendment R15"):]
    assert '"A: second re-run"' in sec and "`arc/account_killed.py`" in sec
    assert "two re-runs in all" in sec.lower() and rp.G50T_RERUNS == 2
    assert "R15 (dated 2026-12-05" in text[:text.index("### 17.1 Amendment R1")]
    assert ";" not in re.sub(r"`[^`]*`|\(https?://[^)]*\)", "", sec)


@pytest.mark.parametrize("run_id", ["../" + RUN, "not-a-run", RUN + "-x"])
def test_a_run_id_that_is_not_a_game_runs_is_refused(world, capsys, run_id):
    paths, _h, scratch = world
    assert ak.main(_argv(paths, scratch, run_id=run_id)) == 2
    assert "is not a game run's ID" in capsys.readouterr().err
    assert _nothing_written(paths)


# ── Amendment R16's runs (arc_repeat, PREREG §17.16) ───────────────────

KILLED = "20261218T000000Z-S1-ft09-s11"       # the killed run: the third of R16's order
KILLED_AT = datetime(2026, 12, 18, 2, tzinfo=UTC)


def _repeat_scratch(scratch: Path) -> Path:
    """The harness files of an arc_repeat S1 run on FT09, killed mid-play at KILLED_AT."""
    fake_repeat(scratch)
    (scratch / "out" / "result.json").unlink()
    (run_meta,) = scratch.glob("recordings/*/run_meta.json")
    _write(run_meta, json.loads(run_meta.read_text(encoding="utf-8"))
           | {"exit_reason": "UNKNOWN", "agent_exit_reason": None, "game_id": "ft09"})
    _write(scratch / "out" / "config.json", RECORD["profiles"]["S1"]["config"])
    for p in scratch.rglob("*"):
        if p.is_file():
            os.utime(p, (KILLED_AT.timestamp(), KILLED_AT.timestamp()))
    return scratch


@pytest.fixture
def repeat(tmp_path, monkeypatch):
    """R16's first two runs, the third one's folder, made by its launcher, and its scratch."""
    paths, h = repeat_world(tmp_path, monkeypatch)
    monkeypatch.setattr(ak, "_birth_time", lambda scratch: None)
    for i in range(2):
        put_run(paths.results, paths.raw, run_id(i, *r16.ORDER[i]))
    (paths.results / "arc_repeat" / KILLED).mkdir()
    return paths, h, _repeat_scratch(tmp_path / "arcrun-test")


def _account(paths, scratch, *extra, run_id=KILLED, launcher=None) -> int:
    return ak.main(_argv(paths, scratch, *extra, run_id=run_id,
                         launcher=launcher or repeat_args("S1")))


def _repeat_refused(paths, scratch, capsys, message, **kwargs) -> None:
    capsys.readouterr()
    assert _account(paths, scratch, **kwargs) == 2
    err = capsys.readouterr().err
    assert message in err, err
    run = kwargs.get("run_id", KILLED)
    assert not _rows(paths) and not (paths.raw / "arc_repeat" / run).exists()
    assert not (paths.results / "arc_repeat" / run / "meta.json").exists()


def test_a_killed_repeat_run_is_accounted_and_its_re_run_comes_next(repeat, monkeypatch, capsys):
    """End to end: the order on the other runs, the costs row and meta.json, and then the
    launcher asks for the killed run's one re-run, which may start."""
    paths, h, scratch = repeat
    assert _account(paths, scratch, "--check") == 0 and not _rows(paths)
    assert _account(paths, scratch) == 0
    (row,) = _rows(paths)
    assert (row["run_id"], row["experiment"], row["cell_or_config"]) == (KILLED, "arc_repeat",
                                                                         "S1")
    assert row["notes"].startswith("approved_block=11-r16; ") and "stalled" not in row["notes"]
    meta = json.loads((paths.results / "arc_repeat" / KILLED / "meta.json").read_text("utf-8"))
    assert (meta["phase"], meta["planned_usd"], meta["cost_cap_usd"]) == ("1b", 120.0, 120.0)
    assert meta["stalled"] is None and meta["accounted_after_kill"]["cause"] == CAUSE
    assert "slept" in meta and meta["slept"] is None          # its watch died with the launcher
    assert (meta["exit_reason"], meta["agent_exit_reason"]) == ("UNKNOWN", None)

    set_clock(monkeypatch, NOW + timedelta(days=2))            # after the killed run
    capsys.readouterr()
    assert rp.main(repeat_args("S1", "cd82"), paths=paths) == 2
    assert (f"comes next is S1 on ft09, seed 111 (the re-run of {KILLED}: it ended UNKNOWN)"
            in capsys.readouterr().err)
    h.inner = lambda command, cwd: fake_repeat(cwd)
    assert rp.main(repeat_args("S1", "ft09", 111, "--rerun-of", KILLED), paths=paths) == 0


def test_a_repeat_run_without_its_folder_is_refused(repeat, capsys):
    paths, _h, scratch = repeat
    (paths.results / "arc_repeat" / KILLED).rmdir()
    _repeat_refused(paths, scratch, capsys, "The launcher makes an arc_repeat run's folder")


def test_a_repeat_run_out_of_r16s_order_is_refused(repeat, capsys):
    """The run before it ended by an outside cause and was not re-run: the launcher would not
    have let this one start."""
    paths, _h, scratch = repeat
    put_run(paths.results, paths.raw, run_id(1, *r16.ORDER[1]), ending="API_ERROR")
    _repeat_refused(paths, scratch, capsys, "R16's order would not have let this run start: the "
                                            "run that comes next is S4 on ft09, seed 111")


def test_another_unaccounted_repeat_run_is_refused(repeat, capsys):
    paths, _h, scratch = repeat
    (paths.results / "arc_repeat" / run_id(2, *r16.ORDER[2])).mkdir()
    _repeat_refused(paths, scratch, capsys, "without a readable meta.json of that run")


@pytest.mark.parametrize("log, starts", [(REPLIED, True), (NO_REPLY, False)])
def test_the_order_is_read_with_the_raw_logs(repeat, capsys, log, starts):
    """The run before ended AGENT_ERROR. Its harness log, in the raw folder, says whether that
    was its own ending, so that this run could start, or an outside cause."""
    paths, _h, scratch = repeat
    put_run(paths.results, paths.raw, run_id(1, *r16.ORDER[1]), ending="AGENT_ERROR", log=log)
    if starts:
        assert _account(paths, scratch) == 0
    else:
        _repeat_refused(paths, scratch, capsys, "its last request got no reply from the model, or the harness failed")


def test_a_launch_without_a_reply_before_it_does_not_count(repeat):
    """S4's first launch got no reply from the model and was started again. The order check
    leaves it out, as the launcher did."""
    paths, _h, scratch = repeat
    put_run(paths.results, paths.raw, "20261101T003000Z-S4-ft09-s11", ending="AGENT_ERROR",
            n_calls=0)
    assert _account(paths, scratch) == 0


@pytest.mark.parametrize("recording", [True, False])
def test_a_repeat_run_killed_before_its_first_step_points_to_the_readme(repeat, monkeypatch,
                                                                        capsys, recording):
    """There is nothing to account for. arc/README.md says what the operator does: once the
    run's empty folder is deleted, the same run comes next."""
    paths, _h, scratch = repeat
    (run_dir,) = (p.parent for p in scratch.glob("recordings/*/run_meta.json"))
    for p in run_dir.glob("step_*.json") if recording else run_dir.iterdir():
        p.unlink()
    _repeat_refused(paths, scratch, capsys, "If it was killed before its first saved step, see R16 "
                                            "in arc/README.md")
    readme = (rp.runmeta.REPO_ROOT / "arc" / "README.md").read_text(encoding="utf-8")
    assert "**A run killed before its first saved step**" in readme
    with pytest.raises(r16.Stop, match="killed before its first step"):
        r16.next_run(paths.results, paths.raw, paths.costs)
    (paths.results / "arc_repeat" / KILLED).rmdir()
    coming = r16.next_run(paths.results, paths.raw, paths.costs)
    assert (coming.arm, coming.game, coming.seed, coming.rerun_of) == ("S1", "ft09", 11, None)


def test_r16s_last_start_is_compared_with_the_runs_own_start(repeat, monkeypatch, capsys):
    """A run that started in time may be accounted for after the last start, and one that
    started after it is refused, whenever the tool runs."""
    paths, _h, scratch = repeat
    set_clock(monkeypatch, r16.LAST_START + timedelta(hours=12))
    late = "20261230T100001Z-S1-ft09-s11"
    folder = paths.results / "arc_repeat"
    (folder / KILLED).rename(folder / late)
    _repeat_refused(paths, scratch, capsys, "no arc_repeat run starts after 2026-12-30 10:00",
                    run_id=late)
    (folder / late).rename(folder / KILLED)
    assert _account(paths, scratch) == 0

"""analysis.r14 (R14's descriptive reading of G50T's level 1, PREREG §17.14; $0).

Every run here is a fake arc_g50t run folder under tmp_path. The tests cover each of the five
readings, the censoring rule (a censored run that changes the reading, one that does not, and a
guard stop at 150 actions, which is not censored), the S4 gate (failed, censored and missing,
with S0's and S1's outcomes withheld unless --past-gate), D19's re-runs and pending runs, the
closed design, the order check, the scorecard's plays, the refusals, the written files, and
that §17.14's numbers match the committed forecast."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from analysis import r14

GIT = {"git_commit": "0" * 40, "git_dirty": False}
T0 = datetime(2026, 12, 1, tzinfo=UTC)
REPO = Path(__file__).resolve().parents[2]
FORECAST = REPO / "results" / "g50t_forecast" / "20261129T234440Z" / "forecast.json"


class Fixture:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "results"
        self.n = 0

    def run(self, arm: str, *, cleared_at: int | None = None, actions: int | None = None,
            ending: str | None = None, exit_reason: str | None = None,
            rerun_of: str | None = None, scorecard: bool = True,
            plays: list[dict] | None = None, **meta) -> str:
        """One finished arc_g50t run, started an hour after the previous one. `cleared_at`:
        the actions at which level 1 was cleared (None: not cleared). `actions` defaults to
        `cleared_at`, else 150. `ending` defaults to the level-1 stop after a clear and to
        ACTION_BUDGET otherwise."""
        self.n += 1
        started = T0 + timedelta(hours=self.n)
        run_id = f"{started:%Y%m%dT%H%M%SZ}-{arm}-g50t-s{self.n}"
        if actions is None:
            actions = cleared_at if cleared_at is not None else 150
        ending = ending or ("LEVEL_1_CLEARED" if cleared_at is not None else "ACTION_BUDGET")
        folder = self.root / r14.EXPERIMENT / run_id
        folder.mkdir(parents=True)
        body = {"experiment": r14.EXPERIMENT, "run_id": run_id, "cell_or_config": arm,
                "game_requested": "g50t-5849a774", "seeds": {"replicate_seed": self.n},
                "rerun_of": rerun_of, "agent_exit_reason": ending,
                "exit_reason": exit_reason or ending,
                "started_utc": started.isoformat(timespec="seconds"),
                "finished_utc": (started + timedelta(minutes=50)).isoformat(timespec="seconds"),
                "wall_clock_s": 3000.0, "cost_usd": {"billed_est": 20.0, "list": 30.0},
                "truncation_limits": {"max_actions": 150, "after_summary_turns": None},
                "model_returned": ["gemini-3.8-flash"], "approved_block": r14.BLOCK,
                "cost_cap_usd": 42.24, "n_compactions": 3, "paid": True,
                "outcome": {"action_counter": actions, "truncation": {
                    "level_stop_fired": cleared_at is not None and cleared_at <= 150}},
                "hold_placed": False,
                "transcript": "results/raw/x", **meta}
        (folder / "meta.json").write_text(json.dumps(body), encoding="utf-8")
        if scorecard:
            if plays is None:
                levels = [actions] if cleared_at is None else [cleared_at, actions - cleared_at]
                plays = [{"actions": actions, "levels_completed": int(cleared_at is not None),
                          "level_actions": levels}]
            card = {"environments": [{"id": "g50t-0a1b2c3d", "runs": plays,
                                      "actions": sum(p["actions"] for p in plays)}]}
            (folder / "scorecard.json").write_text(json.dumps(card), encoding="utf-8")
        return run_id

    def design(self, s0: list[bool], s1: list[bool],
               s4: bool | None = True) -> dict[str, list[str]]:
        """The registered order (S4, S0, S1, S1, S0, S0, S1), each run clearing as given."""
        it = {"S0": iter(s0), "S1": iter(s1), "S4": iter([s4])}
        ids: dict[str, list[str]] = {"S0": [], "S1": [], "S4": []}
        for arm in r14.ORDER:
            clears = next(it[arm], None)
            if clears is None:
                continue
            ids[arm].append(self.run(arm, cleared_at=40 if clears else None))
        return ids

    def compute(self, **kw) -> dict:
        return r14.compute(self.root, "now", GIT, **kw)

    def main(self, *args: str) -> int:
        return r14.main(["--results-root", str(self.root), *args])


@pytest.fixture
def fx(tmp_path):
    return Fixture(tmp_path)


@pytest.fixture(autouse=True)
def _no_git(monkeypatch):
    monkeypatch.setattr(r14.runmeta, "git_state", lambda *a, **k: dict(GIT))


# --- the five readings ----------------------------------------------------------------------

@pytest.mark.parametrize(("s0", "s1", "number"), [
    ([True, False, False], [False, False, False], 2),
    ([True, True, True], [True, True, True], 2),
    ([False, False, False], [True, True, False], 3),
    ([False, False, False], [True, True, True], 3),
    ([False, False, False], [False, False, False], 4),
    ([False, False, False], [False, True, False], 5),
])
def test_readings_2_to_5(fx, s0, s1, number):
    fx.design(s0, s1)
    s = fx.compute()
    assert s["status"] == r14.FINAL and s["s4_gate"]["state"] == r14.PASSED
    assert s["reading"]["number"] == number and s["reading"]["determined"] is True
    assert s["reading"]["text"] == r14.READINGS[number]
    assert s["counts"]["S0"]["clears"] == sum(s0) and s["counts"]["S1"]["clears"] == sum(s1)
    assert sorted(s["level1_actions"]["S0"]) == [40] * sum(s0)
    assert s["order"]["as_registered"] is True and s["warnings"] == []


def test_reading_1_withholds_s0_and_s1(fx):
    fx.design([True, False, False], [False, True, True], s4=False)
    s = fx.compute()
    assert s["s4_gate"]["state"] == r14.FAILED and s["reading"]["number"] == 1
    assert s["counts"]["S0"] == r14.WITHHELD and s["level1_actions"]["S1"] == r14.WITHHELD
    assert s["counts"]["S4"]["no_clears"] == 1
    assert any("withheld" in w for w in s["warnings"])
    for row in s["runs"]:
        hidden = row["arm"] != "S4"
        assert (row["ending"] == r14.WITHHELD) is hidden
        assert (row["cleared_within_150"] == r14.WITHHELD) is hidden
    text = "\n".join(r14.summary_lines(s))
    assert "Reading 1." in text and "a = " not in text
    shown = fx.compute(past_gate=True)
    assert shown["reading"]["number"] == 1 and shown["counts"]["S0"]["clears"] == 1
    assert "a = 1 of 3 (S0), b = 2 of 3 (S1)" in "\n".join(r14.summary_lines(shown))


def test_failed_gate_alone_is_final_once_closed(fx):
    fx.run("S4")
    open_ = fx.compute()
    assert open_["status"] == r14.PROVISIONAL and open_["reading"]["number"] == 1
    assert fx.main("--no-write") == 2
    closed = fx.compute(closed=True)
    assert closed["status"] == r14.FINAL and closed["reading"]["number"] == 1
    assert fx.main("--no-write", "--closed") == 0


# --- the censoring rule ---------------------------------------------------------------------

def test_censored_run_that_would_change_the_reading_gives_5(fx):
    ids = fx.design([False, False, False], [True, False])
    fx.run("S1", ending="COST_CAP", actions=60)   # the third S1 run: a guard stop at 60
    s = fx.compute()
    assert s["status"] == r14.FINAL
    assert s["reading"]["possible"] == [3, 5] and s["reading"]["number"] == 5
    assert s["reading"]["unknowns"] == {"S1": [r14.CENSORED]}
    assert s["counts"]["S1"] == {"clears": 1, "no_clears": 1, "censored": 1, "pending": 0,
                                 "missing": 0, "registered": 3}
    row = next(r for r in s["runs"] if r["outcome"] == r14.CENSORED)
    assert row["ending"] == r14.GUARD and row["run_id"] not in ids["S1"]
    assert any("censored" in f for f in row["flags"])


def test_censored_run_that_would_not_change_the_reading(fx):
    fx.run("S4", cleared_at=30)
    fx.run("S0", cleared_at=90)
    fx.run("S1", ending="COST_CAP", exit_reason="COST_CAP", actions=20)
    fx.run("S1")
    fx.run("S0", ending="COST_CAP", actions=100)
    fx.run("S0")
    fx.run("S1")
    s = fx.compute()
    assert s["reading"]["number"] == 2 and s["reading"]["possible"] == [2]
    assert s["reading"]["why"] == "every unknown gives this reading"
    assert s["counts"]["S0"]["censored"] == 1 and s["counts"]["S1"]["censored"] == 1


def test_guard_stop_at_150_actions_is_not_censored(fx):
    fx.design([False, False, False], [False, False])
    rid = fx.run("S1", ending="COST_CAP", actions=151)
    s = fx.compute()
    assert s["reading"]["number"] == 4
    row = next(r for r in s["runs"] if r["run_id"] == rid)
    assert row["ending"] == r14.GUARD and row["outcome"] == r14.NO_CLEAR


def test_censored_s4_gives_5_without_showing_s0_and_s1(fx):
    fx.run("S4", ending="COST_CAP", actions=80)
    s = fx.compute(closed=True)
    assert s["s4_gate"]["state"] == r14.CENSORED
    assert s["reading"]["number"] == 5 and s["reading"]["possible"] == r14.WITHHELD
    fx.design([False] * 3, [True] * 3, s4=None)   # S0 and S1, played after the hold
    s = fx.compute()
    assert s["reading"]["number"] == 5 and s["counts"]["S1"] == r14.WITHHELD
    assert any("censored" in w and "withheld" in w for w in s["warnings"])


def test_missing_s4_is_provisional_and_withholds(fx):
    fx.design([True, False, False], [False, False, False], s4=None)
    s = fx.compute()
    assert s["s4_gate"]["state"] == r14.MISSING and s["status"] == r14.PROVISIONAL
    assert s["reading"]["number"] is None and s["counts"]["S0"] == r14.WITHHELD
    assert "Still possible: withheld" in "\n".join(r14.summary_lines(s))


# --- counted runs ---------------------------------------------------------------------------

def test_missing_runs_are_unknowns_once_closed(fx):
    fx.design([False, False], [True, True, False])
    s = fx.compute()
    assert s["status"] == r14.PROVISIONAL and s["reading"]["possible"] == [2, 3]
    assert s["reading"]["number"] is None
    assert any("1 of 3 S0 runs not here" in x for x in s["provisional_reasons"])
    assert fx.compute(closed=True)["reading"]["number"] == 5


def test_error_rerun_replaces_its_original(fx):
    fx.run("S4", cleared_at=25)
    first = fx.run("S0", ending="AGENT_ERROR", actions=12)
    s = fx.compute(closed=True)
    assert s["status"] == r14.PROVISIONAL
    assert any(first in x and "D19" in x for x in s["provisional_reasons"])
    assert s["counts"]["S0"]["pending"] == 1
    again = fx.run("S0", cleared_at=70, rerun_of=first)
    for _ in range(2):
        fx.run("S1")
    s = fx.compute(closed=True)
    assert s["status"] == r14.FINAL and s["reading"]["number"] == 2
    rows = {r["run_id"]: r for r in s["runs"]}
    assert rows[first]["counted"] is False and rows[first]["replaced_by"] == again
    assert rows[again]["counted"] is True and s["level1_actions"]["S0"] == [70]
    assert s["sensitivity"]["reading"]["number"] == 5    # the original as is: a not cleared


def test_final_counts_an_errored_run_as_is(fx):
    fx.run("S4", cleared_at=25)
    errored = fx.run("S0", ending="API_ERROR", actions=5)
    assert fx.compute(closed=True)["status"] == r14.PROVISIONAL
    s = fx.compute(closed=True, final_runs={errored})
    assert s["status"] == r14.FINAL and s["counts"]["S0"]["no_clears"] == 1
    assert any("--final" in w for w in s["warnings"])
    with pytest.raises(r14.Refusal, match="only an original run that ended in an error"):
        fx.compute(final_runs={fx.run("S1")})


def test_rerun_that_errors_again_is_counted_as_is(fx):
    fx.run("S4", cleared_at=25)
    first = fx.run("S0", ending="AGENT_ERROR")
    fx.run("S0", ending="AGENT_ERROR", rerun_of=first)
    s = fx.compute(closed=True)
    assert s["status"] == r14.FINAL and s["counts"]["S0"]["no_clears"] == 1
    assert any("also ended in an error" in w for w in s["warnings"])


def test_unreadable_scorecard_is_an_error(fx):
    fx.run("S4", cleared_at=25)
    rid = fx.run("S0", scorecard=False, ending="ACTION_BUDGET")
    s = fx.compute(closed=True)
    row = next(r for r in s["runs"] if r["run_id"] == rid)
    assert row["ending"] == r14.ERROR and s["counts"]["S0"]["pending"] == 1
    assert any("UNKNOWN" in f for f in row["flags"])


@pytest.mark.parametrize("content", ["not json", "[1, 2]", "\xff"])
def test_malformed_scorecard_is_an_error_not_a_crash(fx, content):
    """A scorecard.json that is not a JSON object is unreadable (§0.3 line 2), as the launcher
    reads it (arc/run_path.py `scorecard_problem`)."""
    fx.run("S4", cleared_at=25)
    rid = fx.run("S0", ending="ACTION_BUDGET")
    (fx.root / r14.EXPERIMENT / rid / "scorecard.json").write_bytes(
        content.encode("latin-1"))
    row = next(r for r in fx.compute(closed=True)["runs"] if r["run_id"] == rid)
    assert row["ending"] == r14.ERROR and any("UNKNOWN" in f for f in row["flags"])


def test_sensitivity_reading_is_withheld_after_a_failed_gate(fx):
    """S4's original cleared level 1 but ended in an error, and its re-run did not clear: the
    gate failed, so the originals' reading, which would count S4 as cleared and so show S0's
    and S1's outcomes (here a = 0 and b = 3, reading 3), is withheld."""
    first = fx.run("S4", cleared_at=30, ending="API_ERROR")
    fx.run("S4", rerun_of=first)
    fx.design([False] * 3, [True] * 3, s4=None)
    s = fx.compute(closed=True)
    assert s["s4_gate"]["state"] == r14.FAILED and s["reading"]["number"] == 1
    assert s["reading"]["why"] == r14.GATE_WHY
    assert s["sensitivity"]["reading"] == {k: r14.WITHHELD for k in
                                           ("number", "text", "determined", "why")}
    text = "\n".join(r14.summary_lines(s))
    assert "reading 3" not in text and r14.READINGS[3] not in text
    assert "**Originals as is**" in text and json.dumps(s).count(r14.READINGS[3]) == 0
    shown = fx.compute(closed=True, past_gate=True)
    assert shown["sensitivity"]["reading"]["number"] == 3


def test_sensitivity_reading_1_is_shown_after_a_failed_gate(fx):
    first = fx.run("S4", ending="AGENT_ERROR")
    fx.run("S4", rerun_of=first)
    fx.design([True] * 3, [False] * 3, s4=None)
    s = fx.compute(closed=True)
    assert s["sensitivity"]["reading"] == {"number": 1, "text": r14.READINGS[1],
                                           "determined": True, "why": r14.GATE_WHY}


def test_clock_ending_is_final_as_is(fx):
    fx.run("S4", cleared_at=25)
    rid = fx.run("S0", ending="TIME_BUDGET", actions=120)
    s = fx.compute(closed=True)
    row = next(r for r in s["runs"] if r["run_id"] == rid)
    assert row["ending"] == r14.CLOCK and row["outcome"] == r14.NO_CLEAR
    assert s["status"] == r14.FINAL and any("D20" in f for f in row["flags"])


# --- the scorecard, the order and the refusals ----------------------------------------------

def test_level_1_counted_across_plays(fx):
    fx.run("S4", actions=150, ending="LEVEL_1_CLEARED",
           plays=[{"actions": 100, "levels_completed": 0, "level_actions": [100]},
                  {"actions": 50, "levels_completed": 1, "level_actions": [45, 5]}])
    late = fx.run("S0", actions=150, plays=[
        {"actions": 140, "levels_completed": 0, "level_actions": [140]},
        {"actions": 20, "levels_completed": 1, "level_actions": [15, 5]}])
    s = fx.compute(closed=True)
    rows = {r["arm"]: r for r in s["runs"]}
    assert rows["S4"]["level1_actions"] == 145 and rows["S4"]["ending"] == r14.CLEARED
    assert rows["S0"]["level1_actions"] == 155 and rows["S0"]["cleared_within_150"] is False
    assert rows["S0"]["ending"] == r14.ACTIONS
    flags = rows["S0"]["flags"]
    assert any("2 plays" in f for f in flags) and any("after 150 actions" in f for f in flags)
    assert any("harness counted 150 actions, the scorecard 160" in f for f in flags)
    assert late == rows["S0"]["run_id"]


def test_order_departures_are_warnings(fx):
    for arm in ("S4", "S1", "S0"):
        fx.run(arm)
    s = fx.compute(closed=True)
    assert s["order"]["as_registered"] is False
    assert s["order"]["observed"] == ["S4", "S1", "S0"]
    assert any("not S4, S0, S1" in w for w in s["warnings"])


def test_rerun_not_right_after_its_original_is_a_warning(fx):
    fx.run("S4", cleared_at=25)
    first = fx.run("S0", ending="AGENT_ERROR")
    other = fx.run("S1")
    fx.run("S0", rerun_of=first)
    s = fx.compute(closed=True)
    assert any("did not start right after" in w and other in w for w in s["warnings"])


@pytest.mark.parametrize(("meta", "match"), [
    ({"experiment": "arc_pilot"}, "not 'arc_g50t'"),
    ({"paid": False}, "not a paid run"),
    ({"cell_or_config": "S2"}, "not one of R14's"),
    ({"game_requested": "ft09"}, "not G50T"),
    ({"game_requested": "g50tx"}, "not G50T"),
    ({"truncation_limits": {"max_actions": 15, "after_summary_turns": None}},
     "truncation limits"),
])
def test_refuses_folders_that_are_not_r14_runs(fx, meta, match):
    fx.run("S4", **meta)
    with pytest.raises(r14.Refusal, match=match):
        fx.compute()
    assert fx.main("--no-write") == 2


@pytest.mark.parametrize(("kw", "match"), [
    ({"ending": "GAME_WIN"}, "ended GAME_WIN"),
    ({"ending": "ACTION_BUDGET", "actions": 90}, "ended ACTION_BUDGET after 90"),
    ({"ending": "LEVEL_1_CLEARED"}, "not one of R14's"),
])
def test_refuses_an_ending_the_scorecard_contradicts(fx, kw, match):
    fx.run("S4", **kw)
    with pytest.raises(r14.Refusal, match=match):
        fx.compute()


def test_refuses_extra_runs_and_broken_links(fx, tmp_path):
    fx.run("S4", cleared_at=20)
    fx.run("S4", cleared_at=20)
    with pytest.raises(r14.Refusal, match="2 original S4 runs"):
        fx.compute()
    other = Fixture(tmp_path / "b")
    first = other.run("S0", ending="AGENT_ERROR")
    other.run("S1", rerun_of=first)
    with pytest.raises(r14.Refusal, match="another arm"):
        other.compute()
    third = Fixture(tmp_path / "c")
    a = third.run("S0", ending="AGENT_ERROR")
    b = third.run("S0", ending="AGENT_ERROR", rerun_of=a)
    third.run("S0", rerun_of=b)
    with pytest.raises(r14.Refusal, match="itself a re-run"):
        third.compute()


def test_two_re_runs_of_two_originals_amendment_r15(fx):
    """R15 (§17.15): two re-runs in all, each of another original. The run killed without an
    ending, a scorecard or an action counter (as accounted for by arc/account_killed.py, with
    only `n_steps` in its outcome) is replaced by its re-run, and the sensitivity reading puts
    it back as a no-clear."""
    fx.run("S4", cleared_at=30)
    fx.run("S0")
    fx.run("S1", cleared_at=35)
    fx.run("S1", cleared_at=34)
    stalled = fx.run("S0", ending="UNKNOWN", agent_exit_reason=None, actions=38,
                     scorecard=False)
    fx.run("S0", rerun_of=stalled)
    killed = fx.run("S0", ending="UNKNOWN", agent_exit_reason=None, scorecard=False,
                    outcome={"n_steps": 74, "action_counter": None, "truncation": None})
    before = fx.compute(closed=True)
    assert before["status"] == r14.PROVISIONAL
    assert any(killed in x for x in before["provisional_reasons"])
    # Option B, no re-run: R14 counts an errored run the researcher decides not to re-run as
    # is (§17.14, Counted runs), a no-clear, so the reading is 3, not 5.
    b = fx.compute(closed=True, final_runs={killed})
    assert b["status"] == r14.FINAL and b["reading"]["number"] == 3
    fx.run("S0", rerun_of=killed)
    fx.run("S1")
    s = fx.compute()
    assert s["status"] == r14.FINAL and s["reading"]["number"] == 3
    rows = {r["run_id"]: r for r in s["runs"]}
    assert rows[killed]["counted"] is False and rows[stalled]["counted"] is False
    assert rows[killed]["actions"] is None          # no scorecard and no action counter
    assert s["sensitivity"]["reading"]["number"] == 3


def test_level_stop_disagreeing_with_the_scorecard_is_flagged(fx):
    rid = fx.run("S4", outcome={"action_counter": 150, "truncation": {"level_stop_fired": True}})
    row = fx.compute()["runs"][0]
    assert row["run_id"] == rid and row["ending"] == r14.ACTIONS
    assert any("level-1 stop fired" in f for f in row["flags"])


def test_folder_without_meta_is_skipped(fx):
    fx.design([False] * 3, [False] * 3)
    (fx.root / r14.EXPERIMENT / "20261201T000000Z-S0-g50t-s9").mkdir()
    s = fx.compute()
    assert s["skipped"][0]["reason"].startswith("no meta.json")
    assert s["reading"]["number"] == 4


# --- outputs --------------------------------------------------------------------------------

def test_main_writes_summary_json_md_and_meta(fx, tmp_path, capsys):
    fx.design([False] * 3, [True, True, False])
    out = tmp_path / "out"
    assert fx.main("--out-dir", str(out)) == 0
    assert "Reading 3." in capsys.readouterr().out
    for name in (*r14.OUTPUTS, "meta.json"):
        data = (out / name).read_bytes()
        assert b"\r\n" not in data and data.endswith(b"\n")
    s = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert tuple(s) == r14.TOP_FIELDS and s["reading"]["number"] == 3
    assert all(tuple(r) == r14.RUN_FIELDS for r in s["runs"])
    assert "transcript" not in (out / "summary.json").read_text(encoding="utf-8")
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["experiment"] == r14.OUT_NAME and meta["paid_calls"] == 0
    assert meta["git_commit"] == GIT["git_commit"] and len(meta["runs"]) == 7
    assert meta["exit_reason"] == "completed"


def test_main_default_folder_and_allow_incomplete(fx, capsys):
    fx.run("S4", cleared_at=30)
    assert fx.main() == 2
    assert "not here" in capsys.readouterr().err
    assert fx.main("--allow-incomplete") == 0
    written = list((fx.root / r14.OUT_NAME).iterdir())
    assert len(written) == 1
    meta = json.loads((written[0] / "meta.json").read_text(encoding="utf-8"))
    assert meta["exit_reason"] == "completed_provisional"


def test_no_run_yet(fx):
    s = fx.compute()
    assert s["status"] == r14.PROVISIONAL and s["runs"] == []
    assert s["s4_gate"]["state"] == r14.MISSING
    assert "(no run yet)" in "\n".join(r14.summary_lines(s))


# --- PREREG §17.14 ---------------------------------------------------------------------------

def _section() -> str:
    text = (REPO / "PREREG.md").read_text(encoding="utf-8")
    start = text.index("### 17.14 Amendment R14")
    end = text.find("\n### 17.15 ", start)          # amendment R15 follows it
    return text[start:end if end >= 0 else len(text)]


def test_prereg_numbers_match_the_forecast():
    """§17.14 states the guards to $0.1 (as the launcher sets them) and the totals to $1 and
    $0.1, as docs/g50t-causal-design.md does."""
    f = json.loads(FORECAST.read_text(encoding="utf-8"))
    rec, pilots = f["score_level"]["recommended"], f["pilots"]
    sec = _section()
    for arm, guard in (("S0", "42.2"), ("S1", "46.1"), ("S4", "38.1")):
        assert f"{rec['per_arm'][arm]['guard_list_usd']:.1f}" == guard
        assert f"{arm} ${guard}" in sec and f"${guard} |" in sec
        assert f"${rec['per_arm'][arm]['stop_billed_usd']:.1f} |" in sec
    for key, shown in (("block_usd", "$349 in phase 1b"), ("central_billed_usd", "$178 "),
                       ("stops_billed_usd", "$204 by")):
        assert f"${rec[key]:.0f}" == shown.split()[0] and shown in sec
    for key, shown in (("guards_list_usd", "303.2"), ("rerun_reserve_list_usd", "46.1")):
        assert f"{rec[key]:.1f}" == shown and f"(${shown})" in sec
    for key, shown in (("central_billed_usd", "7.2"), ("stops_billed_usd", "8.7"),
                       ("guards_list_usd", "13.4")):
        assert f"{pilots[key]:.1f}" == shown and f"${shown}" in sec
    for arm in ("S4", "S0", "S1"):
        central = pilots["per_arm"][arm]["central"]["billed_usd"]
        assert f"{arm} ${central:.2f}" in sec
    assert f"${f['phase_1b']['headroom_usd']:.2f}" in sec
    assert f["gemini_deadline"] in sec


def test_prereg_section_matches_the_script():
    sec = _section()
    assert ", ".join(r14.ORDER) in sec and f"`{r14.BLOCK}`" in sec
    assert f"`{r14.EXPERIMENT}`" in sec and "`analysis/r14.py`" in sec
    assert sec.rstrip().endswith("After these runs no further paid run is made without a new "
                                 "dated amendment.")
    assert ";" not in re.sub(r"`[^`]*`|\(https?://[^)]*\)", "", sec)

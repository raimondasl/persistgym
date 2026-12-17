"""arc/r16.py, the design of amendment R16 (PREREG §17.16): the run order's balance, what ended
a run (every row of its table, on synthetic harness logs with the harness's own lines), what is
not a run at all, and which run comes next, on fake run folders. Reads and writes temporary files
only. arc/test_run_path_r16.py, arc/test_r16_queue.py and arc/test_account_killed.py use the
helpers here."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from arc import r16, run_path
from common import costs

FIRST = datetime(2026, 11, 1, tzinfo=UTC)       # fabricated runs: before any real clock's
CARD = {"environments": [{"id": "ft09-0d8bbf25", "runs": [{"score": 12.5}]}]}

# The harness's own log lines (agent.py, httpx), as October's logs have them.
_T = "2026-12-18 10:00:00,123 | "
STEP = _T + r"INFO | Saved step 41 to recordings\ft09.benchmarkingagent.x\step_041.json"
SUMMARY = _T + "INFO | Saved harness summary compaction 2 before step 42"
OK = (_T + 'INFO | HTTP Request: POST https://generativelanguage.googleapis.com/v1beta/interactions'
           ' "HTTP/1.1 200 OK"')
HTTP_500 = OK.replace("200 OK", "500 Internal Server Error")
TOKENS = _T + "INFO | Tokens: 65057, total: 13255092, messages: 7"
REPLY = _T + "INFO | Assistant response: "
UNPARSED = _T + "WARNING | Could not parse action from response (attempt 1/4)."
UNUSABLE = _T + "WARNING | Unusable API response (attempt 1/4)."
INCOMPLETE = _T + "WARNING | Provider returned response status 'incomplete' (attempt 1/4)."
# The two ways a request can be too long for the provider: an action request, after one summary
# that did not help, and a summary request. The lines are those of the patched harness (patches
# 0001-0018), played offline on its toy game with a stub model that refuses them.
COMPACTED = _T + ("WARNING | Action request exceeded provider capacity; compacted accepted history "
                  "before retrying.")
OVERFLOW = _T + ("ERROR | Action request context overflow could not be recovered: Error code: 400 "
                 "- {'error': {'message': 'The input token count exceeds the maximum number of "
                 "tokens allowed'}} (attempt 2/5).")
SUMMARY_OVERFLOW = _T + ("ERROR | Harness summary compaction failed before step 42 after 0.000s: "
                         "Harness summary compaction reached the protected context boundary and "
                         "still exceeds provider capacity.")
BRIDGE_OVERFLOW = _T + ("ERROR | Harness summary compaction failed before step 42 after 81.200s: "
                        "Harness summary compaction continuation state is estimated to exceed "
                        "provider context capacity.")
HTTP_400 = OK.replace("200 OK", "400 Bad Request")
API_ERROR = _T + "WARNING | API error: ReadTimeout: timed out (attempt 1/4)."
SUMMARY_FAILED = _T + ("ERROR | Harness summary compaction failed before step 42 after 209.360s: "
                       "Harness summary compaction failed to produce a completed, non-empty "
                       "summary after 4 response failures.")
CLOSED = _T + "INFO | Closed scorecard: 53feb698-60ad-4156-a1da-10356a561d67"
EXIT = _T + ("INFO | AGENT EXIT REASON -- Agent: [benchmarkingagent] Game: [ft09] Reason: "
             "[ExitReason.AGENT_ERROR]")

REPLIED = [STEP, OK, TOKENS, REPLY, "", UNPARSED, OK, TOKENS, REPLY, "", UNPARSED, CLOSED, EXIT]
NO_REPLY = [STEP, API_ERROR, HTTP_500, API_ERROR, API_ERROR, CLOSED, EXIT]


def run_id(i: int, game: str, arm: str, seed: int) -> str:
    """The ID of the i-th fabricated run (an hour apart, in start order)."""
    return f"{FIRST + timedelta(hours=i):%Y%m%dT%H%M%SZ}-{arm}-{game}-s{seed}"


def put_run(results: Path, raw: Path, rid: str, *, ending: str | None = "GAME_WIN",
            exit_reason: str | None = None, rerun_of: str | None = None,
            card: dict | str | None = "card", log: list[str] | None = None,
            experiment: str = r16.EXPERIMENT, **more) -> dict:
    """A finished run's meta.json and scorecard.json, and its harness.log if `log` is given, as
    the launcher writes them. It ended 50 minutes after the time in its ID. Returns the meta."""
    label, game, seed = run_path.run_id_parts(rid)
    meta = {"experiment": experiment, "run_id": rid, "cell_or_config": label,
            "game_requested": game, "seeds": {"replicate_seed": seed},
            "exit_reason": exit_reason or ending, "agent_exit_reason": ending,
            "finished_utc": (run_path.run_start(rid) + timedelta(minutes=50)).isoformat(),
            "rerun_of": rerun_of, "latency": {"median_s": 20.0}, "n_calls": 5,
            "hold_placed": False, "stalled": None, "slept": 0, **more}
    folder = results / experiment / rid
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (folder / "scorecard.json").unlink(missing_ok=True)
    if card is not None:
        (folder / "scorecard.json").write_text(
            json.dumps(CARD) if card == "card" else card if isinstance(card, str)
            else json.dumps(card), encoding="utf-8")
    if log is not None:
        (raw / experiment / rid).mkdir(parents=True, exist_ok=True)
        (raw / experiment / rid / "harness.log").write_text("\n".join(log) + "\n",
                                                            encoding="utf-8")
    return meta


def put_first(results: Path, raw: Path, n: int) -> list[str]:
    """The first `n` runs of R16's order, each ended by its own play."""
    ids = [run_id(i, game, arm, seed) for i, (game, arm, seed) in enumerate(r16.ORDER[:n])]
    for rid in ids:
        put_run(results, raw, rid)
    return ids


@pytest.fixture
def disk(tmp_path) -> tuple[Path, Path, Path]:
    """(results, raw, costs.csv) with no run in them."""
    ledger = tmp_path / "costs.csv"
    ledger.write_text(",".join(costs.COLUMNS) + "\n", encoding="utf-8")
    return tmp_path / "results", tmp_path / "raw", ledger


# ── The order ──────────────────────────────────────────────────────────


def test_the_order_is_21_runs_balanced_over_the_arms():
    assert len(r16.ORDER) == len(set(r16.ORDER)) == 21
    assert Counter((g, a) for g, a, _s in r16.ORDER) == {
        **{("ft09", a): 4 for a in r16.ARMS}, **{("cd82", a): 3 for a in r16.ARMS}}
    for game, arm in {(g, a) for g, a, _s in r16.ORDER}:
        assert tuple(s for g, a, s in r16.ORDER if (g, a) == (game, arm)) == r16.SEEDS[game]


def test_the_games_take_turns_and_each_arm_takes_each_position_once():
    assert [g for g, _s, _arms in r16.PASSES] == ["ft09", "cd82"] * 3 + ["ft09"]
    assert all(sorted(arms) == sorted(r16.ARMS) for _g, _s, arms in r16.PASSES)
    for game in r16.GAMES:
        passes = [arms for g, _s, arms in r16.PASSES if g == game]
        for position in range(3):
            assert {arms[position] for arms in passes[:3]} == set(r16.ARMS)
        assert len(set(passes)) == len(passes)          # FT09's fourth order is a new one


def test_the_seeds_are_not_octobers_and_no_re_run_seed_is_a_seed():
    seeds = {s for _g, _a, s in r16.ORDER}
    october = {1, 2, 101, 102, 201, 202, 301, 302}
    reruns = {s + r16.RERUN_SEED_OFFSET for s in seeds}
    assert not seeds & october and not reruns & (seeds | october)
    assert r16.RERUN_SEED_OFFSET == run_path.RERUN_SEED_OFFSET


def test_the_last_start_leaves_a_whole_run_before_the_prices_double():
    """The harness's clock stops a run after 12 hours."""
    assert r16.LAST_START + timedelta(hours=13) < datetime(2026, 12, 31, tzinfo=UTC)


# ── What ended a run: the table ────────────────────────────────────────


def _verdict(disk, ending, **kwargs) -> r16.Verdict:
    results, raw, _ledger = disk
    rid = run_id(30, "ft09", "S1", 11)
    meta = put_run(results, raw, rid, ending=ending, **kwargs)
    return r16.verdict(meta, results / r16.EXPERIMENT / rid, raw / r16.EXPERIMENT / rid)


NO_SCORE = [None, "not json", "[]", {"environments": []},
            {"environments": [{"runs": []}]},
            {"environments": [{"runs": [{"score": 1}, {"score": 2}]}]},
            {"environments": [{"runs": [{"score": None}]}]},
            {"environments": [{"runs": [{"score": True}]}]},
            {"environments": [{"runs": [{"score": 1}]}] * 2}]


@pytest.mark.parametrize("ending, exit_reason", [("COST_CAP", None), ("AGENT_ERROR", "COST_CAP"),
                                                 (None, "COST_CAP"), ("COST_CAP", "UNKNOWN")])
@pytest.mark.parametrize("card", ["card", None])
def test_d22s_guard_is_the_runs_own_ending(disk, ending, exit_reason, card):
    """COST_CAP in either exit field, with or without a scorecard: never re-run."""
    v = _verdict(disk, ending, exit_reason=exit_reason, card=card)
    assert (v.cause, v.why) == (r16.OWN, "it reached D22's run guard")


@pytest.mark.parametrize("ending", ["API_ERROR", "UNKNOWN", "SCORECARD_CLOSED", "AGENT_ERROR",
                                    "TIME_BUDGET", "GAME_WIN", None])
@pytest.mark.parametrize("card", ["card", None])
def test_a_run_past_the_guard_is_its_own_ending_whatever_ended_it(disk, ending, card):
    """The step that crosses $120 can still fail, or the process can die. The run placed the
    hold, and once the researcher clears it nothing spends another $120 on the same seed."""
    v = _verdict(disk, ending, hold_placed=True, card=card, slept=40000)
    assert (v.cause, v.why) == (r16.OWN, "it reached D22's run guard")


@pytest.mark.parametrize("ending", ["GAME_WIN", "ACTION_BUDGET"])
def test_a_run_played_out_is_its_own_unless_its_score_cannot_be_read(disk, ending):
    assert _verdict(disk, ending).cause == r16.OWN
    for card in NO_SCORE:
        v = _verdict(disk, ending, card=card)
        assert v.cause == r16.OUTSIDE and "its score cannot be read" in v.why, card


@pytest.mark.parametrize("ending", ["API_ERROR", "SCORECARD_CLOSED", "UNKNOWN", None, "",
                                    "SOMETHING_NEW"])
def test_other_endings_are_an_outside_cause(disk, ending):
    v = _verdict(disk, ending, log=REPLIED)
    assert v.cause == r16.OUTSIDE and (ending or "UNKNOWN") in v.why


@pytest.mark.parametrize("log", [
    REPLIED,
    [STEP, OK, UNUSABLE, OK, UNUSABLE, EXIT],
    [STEP, OK, TOKENS, REPLY + "half an ans", INCOMPLETE, EXIT],
    [STEP, HTTP_400, SUMMARY, COMPACTED, HTTP_400, OVERFLOW, CLOSED, EXIT],   # too long, though
    [STEP, HTTP_400, HTTP_400, SUMMARY_OVERFLOW, CLOSED, EXIT],               # nothing replied
    [STEP, OK, TOKENS, BRIDGE_OVERFLOW, CLOSED, EXIT],
    [STEP, API_ERROR, API_ERROR, API_ERROR, OK, UNUSABLE, EXIT],   # one reply is enough
    [SUMMARY, OK, UNUSABLE, EXIT],
    [OK, UNPARSED, EXIT],                                          # its very first request
    [STEP, OK, OK, OK, OK, TOKENS, SUMMARY_FAILED, CLOSED, EXIT],  # October's S2 runs
    [STEP, OK, UNUSABLE],                                          # no exit line
])
def test_an_agent_error_after_an_unusable_reply_or_a_too_long_request_is_the_runs_own(disk, log):
    v = _verdict(disk, "AGENT_ERROR", log=log)
    assert v == r16.Verdict(r16.OWN, "its last request got no usable reply from the model, or was "
                                     "too long")


@pytest.mark.parametrize("log", [
    NO_REPLY,
    [STEP, EXIT],
    [],
    [STEP, OK, UNPARSED, OK, STEP, API_ERROR, API_ERROR, EXIT],    # unusable, but an earlier one
    [STEP, OK, UNUSABLE, SUMMARY, API_ERROR, EXIT],                # before the last summary
    [STEP, HTTP_400, SUMMARY, COMPACTED, API_ERROR, EXIT],         # the summary helped
    [STEP, SUMMARY_OVERFLOW, SUMMARY, API_ERROR, EXIT],            # an earlier request
    [STEP, HTTP_500, HTTP_500, SUMMARY_FAILED, EXIT],              # a summary that got no reply
    [STEP, API_ERROR, EXIT, UNPARSED],                             # after the agent's exit
])
def test_an_agent_error_without_a_reply_is_an_outside_cause(disk, log):
    v = _verdict(disk, "AGENT_ERROR", log=log)
    assert v == r16.Verdict(
        r16.OUTSIDE, "its last request got no reply from the model, or the harness failed")


def test_a_failure_of_the_harness_after_a_usable_reply_is_an_outside_cause(disk):
    """The reply was fine, and saving the step was not (a full disk)."""
    log = [STEP, OK, TOKENS, REPLY, _T + "ERROR | [Errno 28] No space left on device", EXIT]
    v = _verdict(disk, "AGENT_ERROR", log=log)
    assert v.cause == r16.OUTSIDE and "the harness failed" in v.why


def test_a_model_text_that_quotes_a_failure_line_changes_nothing(disk):
    """The harness logs the first 200 characters of each reply as they are, line breaks
    included. Words a reply quotes do not count as the harness's own lines, which start with
    its time stamp."""
    quotes = ["WARNING | Could not parse action from response (attempt 1/4).",
              "Unusable API response (attempt 4/4).",
              SUMMARY_OVERFLOW.removeprefix(_T), OVERFLOW.removeprefix(_T),
              "INFO | Saved step 99 to recordings",
              "INFO | AGENT EXIT REASON -- Agent: [x]"]
    outside = [STEP, REPLY + quotes[0], *quotes, API_ERROR, API_ERROR, EXIT]
    assert _verdict(disk, "AGENT_ERROR", log=outside).cause == r16.OUTSIDE
    own = [STEP, OK, UNPARSED, REPLY + "INFO | Saved step 99 to recordings", *quotes, EXIT]
    assert _verdict(disk, "AGENT_ERROR", log=own).cause == r16.OWN


def test_an_agent_error_whose_score_cannot_be_read_is_an_outside_cause(disk):
    assert _verdict(disk, "AGENT_ERROR", log=REPLIED, card="not json").cause == r16.OUTSIDE


def test_an_agent_error_without_its_log_stops(disk):
    with pytest.raises(r16.Stop, match="cannot be read, so its cause cannot be told"):
        _verdict(disk, "AGENT_ERROR")


# ── The clock, and a PC that slept ─────────────────────────────────────


@pytest.mark.parametrize("slept, cause", [
    (0, r16.OWN), (1799, r16.OWN), (1800, r16.OUTSIDE), (32400, r16.OUTSIDE),
    (None, r16.OWN)])                                  # accounted for by arc/account_killed.py
def test_the_clock_is_the_runs_own_unless_the_pc_slept_for_half_an_hour(disk, slept, cause):
    v = _verdict(disk, "TIME_BUDGET", slept=slept)
    assert r16.SLEPT_S == 1800
    assert v.cause == cause and "12 h clock" in v.why
    if cause == r16.OUTSIDE:
        assert f"the PC had slept for {slept // 60} minutes" in v.why


def test_the_clock_is_judged_the_same_in_every_config_however_slow_its_calls_were(disk):
    """D20's latency rule does not apply to these runs: no median call time makes a clock
    ending an outside cause."""
    for median in (None, 20.0, 900.0):
        assert _verdict(disk, "TIME_BUDGET", latency={"median_s": median}).cause == r16.OWN


def test_a_clock_ending_whose_score_cannot_be_read_is_an_outside_cause(disk):
    v = _verdict(disk, "TIME_BUDGET", card="not json")
    assert v.cause == r16.OUTSIDE and "its score cannot be read" in v.why


@pytest.mark.parametrize("ending", ["GAME_WIN", "ACTION_BUDGET", "COST_CAP"])
def test_a_sleeping_pc_changes_no_other_ending(disk, ending):
    assert _verdict(disk, ending, slept=40000).cause == r16.OWN


# ── Which run comes next ───────────────────────────────────────────────


def _key(coming: r16.Next | None) -> tuple | None:
    return coming and (coming.game, coming.arm, coming.seed, coming.rerun_of)


def test_each_run_follows_the_order_and_then_nothing(disk):
    results, raw, ledger = disk
    for i, (game, arm, seed) in enumerate(r16.ORDER):
        coming = r16.next_run(results, raw, ledger)
        assert _key(coming) == (game, arm, seed, None)
        assert coming.why == f"run {i + 1} of 21 in R16's order"
        put_run(results, raw, run_id(i, game, arm, seed))
    assert r16.next_run(results, raw, ledger) is None


def test_an_outside_cause_is_re_run_once_right_after_it(disk):
    results, raw, ledger = disk
    (first,) = put_first(results, raw, 1)
    second = run_id(1, "ft09", "S4", 11)
    put_run(results, raw, second, ending="API_ERROR")
    coming = r16.next_run(results, raw, ledger)
    assert _key(coming) == ("ft09", "S4", 111, second)
    assert coming.why == f"the re-run of {second}: it ended API_ERROR"
    # the re-run ended by an outside cause too: the seed is missing, and the order goes on
    put_run(results, raw, run_id(2, "ft09", "S4", 111), ending="UNKNOWN", rerun_of=second)
    assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S1", 11, None)
    assert first != second


def test_the_last_runs_re_run_still_comes_after_the_21st(disk):
    results, raw, ledger = disk
    put_first(results, raw, 20)
    game, arm, seed = r16.ORDER[-1]
    last = run_id(20, game, arm, seed)
    put_run(results, raw, last, ending=None)
    assert _key(r16.next_run(results, raw, ledger)) == (game, arm, seed + 100, last)
    put_run(results, raw, run_id(21, game, arm, seed + 100), rerun_of=last)
    assert r16.next_run(results, raw, ledger) is None


def test_an_own_error_is_not_re_run(disk):
    """October's S1 runs on CD82: four unusable replies in a row count as they ended."""
    results, raw, ledger = disk
    put_run(results, raw, run_id(0, *r16.ORDER[0]), ending="AGENT_ERROR", log=REPLIED)
    assert _key(r16.next_run(results, raw, ledger)) == (*r16.ORDER[1], None)


@pytest.mark.parametrize("ending", ["AGENT_ERROR", "API_ERROR", "UNKNOWN", None])
def test_a_launch_without_a_reply_is_not_a_run(disk, ending):
    """The same run comes next again, as a first run and not as a re-run, however often that
    happens, and no log is read to tell its cause."""
    results, raw, ledger = disk
    put_first(results, raw, 1)
    for i in (1, 2, 3):
        meta = put_run(results, raw, run_id(i, "ft09", "S4", 11), ending=ending, n_calls=0,
                       card=None)
        assert r16.no_reply(meta)
        coming = r16.next_run(results, raw, ledger)
        assert _key(coming) == ("ft09", "S4", 11, None)
        assert coming.why == "run 2 of 21 in R16's order"
    put_run(results, raw, run_id(4, "ft09", "S4", 11))
    assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S1", 11, None)


def test_a_re_run_without_a_reply_does_not_use_up_the_re_run(disk):
    results, raw, ledger = disk
    first = run_id(0, *r16.ORDER[0])
    put_run(results, raw, first, ending="AGENT_ERROR", log=NO_REPLY, n_calls=180)
    for i in (1, 2):
        put_run(results, raw, run_id(i, "ft09", "S2", 111), ending="AGENT_ERROR", log=NO_REPLY,
                n_calls=0, rerun_of=first)
        assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S2", 111, first)
    put_run(results, raw, run_id(3, "ft09", "S2", 111), rerun_of=first)
    assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S4", 11, None)


def test_one_reply_makes_it_a_run(disk):
    assert not r16.no_reply({"n_calls": 1}) and not r16.no_reply({"n_calls": None})
    results, raw, ledger = disk
    first = run_id(0, *r16.ORDER[0])
    put_run(results, raw, first, ending="API_ERROR", n_calls=1)
    assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S2", 111, first)


@pytest.mark.parametrize("runs, message", [
    # not a start of the order
    ([("ft09", "S4", 11, None)], "are not a start of R16's order"),
    ([("ft09", "S2", 12, None)], "are not a start of R16's order"),
    ([("ft09", "S2", 11, None), ("ft09", "S2", 11, None)], "are not a start of R16's order"),
    # a re-run that does not follow the run it names, or is not of its unit
    ([("ft09", "S2", 111, "20261101T000000Z-S2-ft09-s11")], "not the run right before it"),
    ([("ft09", "S2", 11, None), ("ft09", "S4", 11, None), ("ft09", "S2", 111, 0)],
     "not the run right before it"),
    ([("ft09", "S2", 11, None), ("ft09", "S4", 111, 0)], "not the run right before it"),
    ([("ft09", "S2", 11, None), ("ft09", "S2", 112, 0)], "not the run right before it"),
    # a re-run of a re-run
    ([("ft09", "S2", 11, None), ("ft09", "S2", 111, 0), ("ft09", "S2", 211, 1)],
     "not the run right before it"),
])
def test_runs_on_disk_that_are_not_the_design_stop(disk, runs, message):
    results, raw, ledger = disk
    ids = [run_id(i, g, a, s) for i, (g, a, s, _r) in enumerate(runs)]
    for rid, (_g, _a, _s, rerun_of) in zip(ids, runs, strict=True):
        put_run(results, raw, rid, rerun_of=ids[rerun_of] if isinstance(rerun_of, int)
                else rerun_of)
    with pytest.raises(r16.Stop, match=message):
        r16.next_run(results, raw, ledger)


@pytest.mark.parametrize("content", [None, "not json", '{"run_id": "another-run"}'])
def test_a_run_folder_without_its_meta_json_stops(disk, content):
    results, raw, ledger = disk
    put_first(results, raw, 1)
    stray = results / r16.EXPERIMENT / run_id(1, "ft09", "S4", 11)
    stray.mkdir()
    if content is not None:
        (stray / "meta.json").write_text(content, encoding="utf-8")
    with pytest.raises(r16.Stop, match="without a readable meta.json of that run"):
        r16.next_run(results, raw, ledger)


def test_a_costs_row_without_its_run_folder_stops(disk):
    results, raw, ledger = disk
    (first,) = put_first(results, raw, 1)
    row = {c: "" for c in costs.COLUMNS} | {"experiment": r16.EXPERIMENT, "cost_usd_list": "9",
                                            "cost_usd_billed_est": "9"}
    costs.append_row(row | {"run_id": first}, ledger)
    assert _key(r16.next_run(results, raw, ledger)) == ("ft09", "S4", 11, None)
    costs.append_row(row | {"run_id": run_id(1, "ft09", "S4", 11)}, ledger)
    with pytest.raises(r16.Stop, match="rows of runs with no folder"):
        r16.next_run(results, raw, ledger)


def test_an_unreadable_ledger_stops(disk):
    results, raw, ledger = disk
    ledger.write_text("not,the,columns\n", encoding="utf-8")
    with pytest.raises(r16.Stop, match="cannot read"):
        r16.next_run(results, raw, ledger)


# --- PREREG §17.16 --------------------------------------------------------------------------

def _prereg() -> str:
    text = (run_path.runmeta.REPO_ROOT / "PREREG.md").read_text(encoding="utf-8")
    start = text.index("### 17.16 Amendment R16 (2026-12-16)")
    end = text.find("\n### ", start + 1)
    return text[start:end if end > 0 else None]


def test_the_preregistered_order_is_the_one_played():
    rows = re.findall(r"^ +\| (\d) \| (\w+) \| (\d+) \| (S\d, S\d, S\d) \|$", _prereg(),
                      flags=re.MULTILINE)
    assert [int(n) for n, *_ in rows] == list(range(1, len(r16.PASSES) + 1))
    assert tuple((game.lower(), int(seed), tuple(arms.split(", ")))
                 for _, game, seed, arms in rows) == r16.PASSES


def test_the_preregistered_numbers_are_the_codes():
    text = _prereg()
    assert f"experiment `{r16.EXPERIMENT}`, phase 1b, block `{r16.BLOCK}`" in text
    assert f"{len(r16.ORDER)} counted runs" in text
    assert f"written nothing for {r16.STALL_S / 60:.0f} minutes" in text
    assert f"No run starts after {r16.LAST_START:%Y-%m-%d %H:%M} UTC" in text
    assert f"re-run once,** right after it, with seed + {r16.RERUN_SEED_OFFSET}" in text
    assert f"the PC slept for {r16.SLEPT_S / 60:.0f} minutes or more" in text
    assert costs.PHASE_CAPS["1b"] == 1210 and "from $900 to $1,210" in text

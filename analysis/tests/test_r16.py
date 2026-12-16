"""analysis.r16 (R16's repeat of S1, S2 and S4 on FT09 and CD82, PREREG §17.16; $0).

Every arc_repeat run here is a fake run folder under tmp_path. The tests cover the exact test
(against a brute-force count in exact fractions, a case worked by hand and the design's smallest
p), Holm's correction, the interval (against scipy), the four outcomes (their sentences against
PREREG.md's own table) and the untested case, which run of a seed counts (own endings, re-runs,
pending and missing seeds, launches without a reply), --closed and its reason, the descriptive
readings, every refusal, --status without an outcome, and the written files. October's runs are
read from the committed results/arc_path."""

from __future__ import annotations

import csv
import io
import itertools
import json
import random
import re
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path

import pytest
from scipy import stats

from analysis import arc_action_matched as am
from analysis import r16
from arc import r16 as design
from common import costs

GIT = {"git_commit": "0" * 40, "git_dirty": False}
T0 = datetime(2026, 12, 19, tzinfo=UTC)
REPO = Path(__file__).resolve().parents[2]
BASELINES = [10, 10, 10, 10, 10, 10]
# The score of a run that clears the first n of 6 levels, each at the human baseline.
SCORE = [100 * n * (n + 1) / 2 / 21 for n in range(7)]

WHY = "the dates ran out"                # a --closed reason

STAMP = "2026-12-19 00:00:01,000 | "
STEP_SAVED = STAMP + "INFO | Saved step 3 to recordings/x\n"
BAD_REPLY = STAMP + "WARNING | Could not parse action from response (attempt 1/4)\n"
SUMMARY_FAILED = STAMP + "ERROR | Harness summary compaction failed before step 9: x\n"


class Fixture:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "results"
        self.raw = self.root / "raw"
        self.root.mkdir(parents=True)
        self.n = 0
        self.rows: list[dict] = []
        self.save_costs()

    def save_costs(self) -> None:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=costs.COLUMNS, lineterminator="\n")
        w.writeheader()
        for r in self.rows:
            w.writerow({**dict.fromkeys(costs.COLUMNS, ""), **r})
        (self.root / "costs.csv").write_text(buf.getvalue(), encoding="utf-8")

    def run(self, game: str, arm: str, seed: int, levels: int = 3, *, actions: int | None = None,
            ending: str | None = None, rerun_of: str | None = None, scorecard: bool = True,
            play: dict | None = None, log: str | None = STEP_SAVED, harness: bool = False,
            billed: float = 10.0, row: bool = True, **meta) -> str:
        """One finished arc_repeat run, started an hour after the previous one, that cleared
        the first `levels` levels at the human baseline (score `SCORE[levels]`)."""
        self.n += 1
        started = T0 + timedelta(hours=self.n)
        run_id = f"{started:%Y%m%dT%H%M%SZ}-{arm}-{game}-s{seed}"
        actions = 10 * levels + (0 if levels == 6 else 7) if actions is None else actions
        ending = ending or ("GAME_WIN" if levels == 6 else "ACTION_BUDGET")
        folder = self.root / design.EXPERIMENT / run_id
        folder.mkdir(parents=True)
        version = r16.OCTOBER_VERSIONS.get(game, f"{game}-0")
        body = {"experiment": design.EXPERIMENT, "run_id": run_id, "cell_or_config": arm,
                "config": {"runtime": {"compaction": {
                    "summary_max_output_tokens": 8192 if arm == "S4" else 65536}}},
                "config_hash": f"hash-{arm}", "game_requested": game,
                "seeds": {"replicate_seed": seed}, "rerun_of": rerun_of,
                "agent_exit_reason": ending, "exit_reason": ending,
                "started_utc": started.isoformat(timespec="seconds"),
                "finished_utc": (started + timedelta(minutes=30)).isoformat(timespec="seconds"),
                "wall_clock_s": 1800.0, "cost_usd": {"billed_est": billed, "list": 20.0},
                "latency": {"median_s": 12.5}, "n_calls": 40,
                "truncation_limits": {"max_actions": None, "after_summary_turns": None},
                "model_returned": ["gemini-3.8-flash"], "approved_block": design.BLOCK,
                "paid": True, "hold_placed": False, "stalled": None, "slept": 0,
                "interrupted": False,
                "outcome": {"game_id_served": version, "action_counter": actions},
                "raw_transcript_path": f"results/raw/arc_repeat/{run_id}", **meta}
        (folder / "meta.json").write_text(json.dumps(body), encoding="utf-8")
        if scorecard:
            spent = [10 if i < levels else 0 for i in range(6)]
            if levels < 6:
                spent[levels] = actions - 10 * levels
            scores = [am.level_score(b, a, i < levels)
                      for i, (b, a) in enumerate(zip(BASELINES, spent, strict=True))]
            body = {"score": am.game_score(scores), "levels_completed": levels,
                    "actions": actions, "resets": 0, "level_scores": scores,
                    "level_actions": spent, "level_baseline_actions": BASELINES, **(play or {})}
            card = {"environments": [{"id": version, "runs": [body], "level_count": 6}]}
            (folder / "scorecard.json").write_text(json.dumps(card), encoding="utf-8")
        raw = self.raw / design.EXPERIMENT / run_id
        if log is not None:
            raw.mkdir(parents=True)
            (raw / "harness.log").write_text(log, encoding="utf-8")
        if harness:
            (raw / "harness").mkdir(parents=True)
        if row:
            self.rows.append({"run_id": run_id, "experiment": design.EXPERIMENT,
                              "cost_usd_billed_est": billed, "cost_usd_list": 20.0})
            self.save_costs()
        return run_id

    def design(self, levels: dict, skip: tuple = (), **kw) -> dict[tuple, str]:
        """Every run of the order, except the units in `skip`. `levels[arm][game]` gives the
        levels cleared by seed, in seed order."""
        ids = {}
        for game, arm, seed in design.ORDER:
            if (game, arm, seed) not in skip:
                n = levels[arm][game][design.SEEDS[game].index(seed)]
                ids[(game, arm, seed)] = self.run(game, arm, seed, n, **kw)
        return ids

    def compute(self, **kw) -> dict:
        return r16.compute(self.root, self.raw, kw.pop("now", T0), GIT, **kw)

    def main(self, *args: str) -> int:
        return r16.main(["--results-root", str(self.root), *args])

    def status(self, now: datetime = T0) -> str:
        return "\n".join(r16.status_lines(self.root, self.raw, now))


# S1 and S4 above S2 in every run: both steps at their smallest p.
APART = {"S1": {"ft09": [6, 6, 6, 5], "cd82": [5, 4, 5]},
         "S2": {"ft09": [3, 2, 3, 1], "cd82": [2, 2, 3]},
         "S4": {"ft09": [6, 6, 6, 6], "cd82": [6, 6, 5]}}
SAME = {a: {"ft09": [3, 4, 2, 3], "cd82": [2, 3, 4]} for a in design.ARMS}


@pytest.fixture
def fx(tmp_path):
    return Fixture(tmp_path)


@pytest.fixture(autouse=True)
def _no_git(monkeypatch):
    monkeypatch.setattr(r16.runmeta, "git_state", lambda *a, **k: dict(GIT))


def _text(s: dict) -> str:
    return "\n".join(r16.summary_lines(s))


def _by_run(s: dict) -> dict[str, dict]:
    return {x["run_id"]: x for x in s["runs"]}


def _seed(s: dict, game: str, arm: str, seed: int) -> dict:
    return next(x for x in s["seeds"] if (x["game"], x["arm"], x["seed"]) == (game, arm, seed))


# --- the exact test -------------------------------------------------------------------------

def _brute_force(a: dict, b: dict) -> Fraction:
    """The same p counted the slow way: every relabelling of every game, in exact fractions."""
    def mean(x):
        return sum(x, Fraction(0)) / len(x)

    def diffs(x, y):
        pool = [Fraction(v) for v in (*x, *y)]
        for first in itertools.combinations(range(len(pool)), len(x)):
            yield mean([pool[i] for i in first]) - mean(
                [v for i, v in enumerate(pool) if i not in first])

    games = list(a)
    observed = sum(mean([Fraction(v) for v in a[g]]) - mean([Fraction(v) for v in b[g]])
                   for g in games)
    totals = [sum(x) for x in itertools.product(*(list(diffs(a[g], b[g])) for g in games))]
    return Fraction(sum(t >= observed for t in totals), len(totals))


@pytest.mark.parametrize("sizes", [((4, 4), (3, 3)), ((3, 4), (2, 3)), ((4, 3), (3, 2)),
                                   ((2, 2), (1, 2))])
def test_exact_p_is_the_brute_force_count(sizes):
    rng = random.Random(16)
    for trial in range(12):
        # Few distinct values, so that many arrangements tie with the observed one.
        values = SCORE if trial % 2 else [0, 25, 50, 100]
        a = {g: [rng.choice(values) for _ in range(n)]
             for g, (n, _) in zip(design.GAMES, sizes, strict=True)}
        b = {g: [rng.choice(values) for _ in range(m)]
             for g, (_, m) in zip(design.GAMES, sizes, strict=True)}
        # Exact fractions of the floats themselves would split ties that the tolerance joins,
        # so the brute force counts in units of 1/21 (the scores are 100 k / 21 or whole).
        def exact(x):
            return {g: [Fraction(round(v * 21), 21) for v in vs] for g, vs in x.items()}
        assert r16.exact_p(a, b) == float(_brute_force(exact(a), exact(b)))


def test_exact_p_worked_by_hand():
    """FT09: a = (10, 10), b = (10, 0). Of the 6 ways to pick a's two runs, 3 leave the 0 to b
    (difference 5) and 3 give it to a (difference -5). CD82: a = (4), b = (0): differences 4
    and -4. The estimate is their mean, and the observed one is (5 + 4) / 2. Only the 3 x 1
    arrangements with 5 and 4 reach it, of 12."""
    a, b = {"ft09": [10, 10], "cd82": [4]}, {"ft09": [10, 0], "cd82": [0]}
    assert r16.exact_p(a, b) == 3 / 12
    assert r16._estimates(a, b).size == 12
    # The other way round, the observed estimate is the lowest one, and every arrangement
    # reaches it.
    assert r16.exact_p(b, a) == 1.0


def test_smallest_p_of_the_design():
    a = {"ft09": [90, 91, 92, 93], "cd82": [80, 81, 82]}
    b = {"ft09": [10, 11, 12, 13], "cd82": [20, 21, 22]}
    assert r16._estimates(a, b).size == 1400            # C(8, 4) x C(6, 3)
    assert r16.exact_p(a, b) == 1 / 1400
    assert r16.exact_p(b, a) == 1.0
    flat = {g: [50.0] * len(x) for g, x in a.items()}
    assert r16.exact_p(flat, flat) == 1.0


def test_the_estimate_weighs_the_games_equally():
    """The games' differences are averaged whatever their number of runs, so one CD82 run moves
    the estimate more than one FT09 run."""
    a = {"ft09": [1, 0, 0, 0], "cd82": [1, 0]}
    b = {"ft09": [0, 0, 0, 0], "cd82": [0, 0]}
    assert r16.step(a, b)["estimate"] == pytest.approx((1 / 4 + 1 / 2) / 2)
    # The 1 falls to the first arm in 35 of FT09's 70 arrangements and in 3 of CD82's 6, and
    # only both together reach the observed estimate.
    assert r16.exact_p(a, b) == 35 * 3 / (70 * 6)


@pytest.mark.parametrize("seed", range(6))
def test_the_smallest_p_is_the_lowest_over_every_assignment(seed):
    """Checked against `exact_p` of every assignment of the same scores to the two arms."""
    rng = random.Random(seed)
    cells = {a: {"ft09": [rng.choice(SCORE) for _ in range(3)],
                 "cd82": [rng.choice(SCORE) for _ in range(2)]} for a in design.ARMS}
    got = r16.read_tests(cells)["by_step"]
    for name, (one, two) in r16.STEPS.items():
        ways = {}
        for g in design.GAMES:
            pool, n = [*cells[one][g], *cells[two][g]], len(cells[one][g])
            ways[g] = [([pool[i] for i in first],
                        [v for i, v in enumerate(pool) if i not in first])
                       for first in itertools.combinations(range(len(pool)), n)]
        lowest = min(r16.exact_p({"ft09": f[0], "cd82": c[0]}, {"ft09": f[1], "cd82": c[1]})
                     for f in ways["ft09"] for c in ways["cd82"])
        assert got[name]["smallest_p"] == lowest <= got[name]["p"]


def test_the_smallest_p_counts_the_ties(fx):
    """FT09 at its ceiling: S1 and S2 share seven scores of 100 and one of 71.43. CD82 splits
    fully. The best assignments leave the 71.43 to S2 (35 of 70) and split CD82 (1 of 20), so
    no p is below 35 / 1400."""
    levels = {"S1": {"ft09": [6, 6, 6, 6], "cd82": [5, 5, 5]},
              "S2": {"ft09": [6, 6, 6, 5], "cd82": [1, 1, 1]},
              "S4": {"ft09": [6, 6, 6, 6], "cd82": [6, 5, 5]}}
    fx.design(levels)
    s = fx.compute()
    notes = s["tests"]["by_step"]["notes"]
    assert (notes["smallest_p"], notes["arrangements"]) == (35 / 1400, 1400)
    flat = {a: {g: [50.0] * len(x) for g, x in design.SEEDS.items()} for a in design.ARMS}
    assert r16.read_tests(flat)["by_step"]["replay"]["smallest_p"] == 1.0
    text = _text(s)
    assert ("The smallest p that any assignment of these scores to the two arms could give, "
            "before Holm's correction: notes 0.0250, replay 0.0250.") in text
    assert r16.SAME_S2 in text and "subtract the same S2 runs" in r16.SAME_S2


def test_pure_functions_refuse_unequal_games_and_empty_cells():
    with pytest.raises(ValueError, match="same games"):
        r16.exact_p({"ft09": [1]}, {"cd82": [1]})
    with pytest.raises(ValueError, match="same games"):
        r16.exact_p({}, {})
    with pytest.raises(ValueError, match="no run"):
        r16.exact_p({"ft09": []}, {"ft09": [1]})


# --- Holm and the outcomes ------------------------------------------------------------------

@pytest.mark.parametrize(("p", "adjusted"), [
    ((0.01, 0.04), (0.02, 0.04)),
    ((0.04, 0.01), (0.04, 0.02)),
    ((0.03, 0.04), (0.06, 0.06)),                       # the second never below the first
    ((0.02, 0.02), (0.04, 0.04)),
    ((0.7, 0.9), (1.0, 1.0)),
    ((35 / 1400, 70 / 1400), (0.05, 0.05)),             # exactly at the level
])
def test_holm(p, adjusted):
    assert r16.holm(*p) == pytest.approx(adjusted, abs=1e-15)


@pytest.mark.parametrize(("p_notes", "p_replay", "outcome"), [
    (0.02, 0.05, r16.BOTH), (35 / 1400, 70 / 1400, r16.BOTH), (0.03, 0.04, r16.NEITHER),
    (0.2, 0.025, r16.ONLY_REPLAY), (0.001, 0.051, r16.ONLY_NOTES), (0.5, 0.026, r16.NEITHER),
])
def test_the_four_outcomes(p_notes, p_replay, outcome):
    assert r16.outcome_of(*r16.holm(p_notes, p_replay)) == outcome


def _prereg() -> str:
    """PREREG.md's amendment R16 (§17.16)."""
    text = (REPO / "PREREG.md").read_text(encoding="utf-8")
    return re.split(r"^### ", text.split("\n### 17.16 ")[1], flags=re.MULTILINE)[0]


def test_the_outcome_sentences_are_the_registered_ones():
    """Word for word, without the table's quotation marks."""
    table = _prereg().split("**What each outcome lets the report say,**")[1].split("\n\n")[1]
    rows = [[c.strip() for c in x.strip("|").split("|")] for x in table.splitlines()]
    assert rows[:2] == [["Outcome", "Wording"], ["---", "---"]]
    names = {"Both repeated": r16.BOTH, "Only replay": r16.ONLY_REPLAY,
             "Only notes": r16.ONLY_NOTES, "Neither": r16.NEITHER}
    assert {names[k]: text.replace('"', "") for k, text in rows[2:]} == r16.OUTCOMES


def test_not_shown_is_the_registered_list():
    after = _prereg().split("**What it does not show.**\n")[1].split("\n\n")[0]
    assert tuple(x.removeprefix("- ") for x in after.splitlines()) == r16.NOT_SHOWN
    assert len(r16.NOT_SHOWN) == 8


def test_the_wording_claims_no_more_than_registered():
    for text in (*r16.OUTCOMES.values(), r16.NO_TEST, r16.SAME_S2, *r16.NOT_SHOWN):
        assert "confirm" not in text.lower() and "replicat" not in text.lower()
        assert ";" not in text and "prove" not in text


def _steps(notes: float, replay: float, notes_at=(5.84, 54.06), replay_at=(6.0, 74.9),
           notes_by=(40.0, 20.08), replay_by=(50.0, 30.92)) -> dict:
    def one(estimate, at, by):
        why = "no cell has any spread"
        return {"estimate": estimate, "per_game": dict(zip(("ft09", "cd82"), by, strict=True)),
                "interval": {"level": 0.9, "low": None, "high": None, "why": why} if at is None
                else {"level": 0.9, "low": at[0], "high": at[1], "why": None}}
    return {"notes": one(notes, notes_at, notes_by), "replay": one(replay, replay_at, replay_by)}


BY_GAME = (" By game, the notes step was 40.0 on FT09 and 20.1 on CD82, and the replay step was "
           "50.0 on FT09 and 30.9 on CD82.")


def test_outcome_text_fills_in_the_points_the_intervals_and_each_game():
    steps = _steps(30.04, 40.46)
    assert r16.outcome_text(r16.BOTH, steps) == (
        "In new runs on FT09 and CD82, the two games that carried both steps in the first runs, "
        "both steps repeated: removing the note-taking instruction lowered the score by 30.0 "
        "points, with its 90% interval of 5.8 to 54.1, and native replay with its message format "
        "raised it by 40.5 points, with its 90% interval of 6.0 to 74.9." + BY_GAME)
    assert r16.outcome_text(r16.ONLY_REPLAY, steps) == (
        "Native replay with its message format again raised the score, by 40.5 points, with its "
        "90% interval of 6.0 to 74.9. The cost of removing the note-taking instruction did not "
        "clearly repeat (30.0 points, with its 90% interval of 5.8 to 54.1)." + BY_GAME)
    assert r16.outcome_text(r16.ONLY_NOTES, _steps(30.04, -0.04, replay_at=(-20.0, 19.96))) == (
        "Removing the note-taking instruction again lowered the score, by 30.0 points, with its "
        "90% interval of 5.8 to 54.1. The gain from native replay with its message format did not "
        "clearly repeat (0.0 points, with its 90% interval of -20.0 to 20.0)." + BY_GAME)
    assert r16.outcome_text(r16.NEITHER, steps) == (
        "Neither step clearly repeated in new runs, so we no longer split the gap between them. "
        "The notes step was 30.0 points, with its 90% interval of 5.8 to 54.1, and the replay step "
        "was 40.5 points, with its 90% interval of 6.0 to 74.9. This is not evidence of no effect, "
        "because the runs are few." + BY_GAME)
    assert r16.outcome_text(r16.DESCRIPTIVE, steps) == r16.NO_TEST


def test_outcome_text_says_where_a_repeated_step_did_not_show():
    """A step can repeat on the mean of the two games while FT09 alone carries it (PREREG
    §17.16). That is said of steps that repeated only: the others claim nothing."""
    steps = _steps(35.2, 35.0, notes_by=(76.3, -5.9), replay_by=(76.3, 0.0))
    notes, replay = " The notes step did not show on CD82.", " The replay step did not show on CD82."
    both = r16.outcome_text(r16.BOTH, steps)
    assert "the notes step was 76.3 on FT09 and -5.9 on CD82" in both
    assert both.endswith(f"0.0 on CD82.{notes}{replay}")
    assert r16.outcome_text(r16.ONLY_NOTES, steps).endswith(f"0.0 on CD82.{notes}")
    assert r16.outcome_text(r16.ONLY_REPLAY, steps).endswith(f"0.0 on CD82.{replay}")
    assert r16.outcome_text(r16.NEITHER, steps).endswith("0.0 on CD82.")


def test_one_game_can_carry_a_repeated_step_and_the_report_says_so():
    """The safety net in use: S1 and S4 at 100 on FT09, and no step on CD82."""
    cells = {"S1": {"ft09": [100.0] * 4, "cd82": [10.0, 20.0, 12.0]},
             "S2": {"ft09": [18.0, 28.6, 30.0, 18.0], "cd82": [16.0, 24.0, 20.0]},
             "S4": {"ft09": [100.0] * 4, "cd82": [10.0, 19.0, 12.5]}}
    outcome = r16.read_tests(cells)["outcome"]
    assert outcome == r16.BOTH
    text = r16.outcome_text(outcome, r16.steps_of(cells))
    assert text.endswith("The notes step did not show on CD82. The replay step did not show on CD82.")


def test_outcome_text_says_when_a_step_has_no_interval():
    none = "no interval, because no cell has any spread"
    assert (f"did not clearly repeat (0.0 points, with {none})."
            in r16.outcome_text(r16.ONLY_REPLAY, _steps(0.0, 40.0, notes_at=None)))
    both = r16.outcome_text(r16.BOTH, _steps(90.0, 80.0, notes_at=None, replay_at=None))
    assert both.count(none) == 2


# --- the interval ---------------------------------------------------------------------------

def test_interval_of_one_game_is_scipys_welch_interval():
    a, b = [100.0, 71.4, 85.0, 100.0], [18.0, 28.6, 47.6]
    got = r16.interval({"ft09": a}, {"ft09": b})
    want = stats.ttest_ind(a, b, equal_var=False)
    ci = want.confidence_interval(0.90)
    assert (got["low"], got["high"]) == pytest.approx((ci.low, ci.high))
    assert got["df"] == pytest.approx(want.df) and got["why"] is None
    assert got["half_width"] == pytest.approx((ci.high - ci.low) / 2)


def test_interval_of_two_games_worked_by_hand():
    """Cells (0, 10), (0, 20), (5, 5, 5) and (1, 2, 3): s² / n = 25, 100, 0 and 1/3, each over
    4. The cell without spread adds nothing, its degrees of freedom included."""
    a = {"ft09": [0, 10], "cd82": [5, 5, 5]}
    b = {"ft09": [0, 20], "cd82": [1, 2, 3]}
    v = [25 / 4, 100 / 4, 0, 1 / 12]
    df = sum(v) ** 2 / (v[0] ** 2 / 1 + v[1] ** 2 / 1 + v[3] ** 2 / 2)
    got = r16.interval(a, b)
    assert got["variance"] == pytest.approx(sum(v)) and got["df"] == pytest.approx(df)
    half = stats.t.ppf(0.95, df) * sum(v) ** 0.5
    middle = ((5 - 10) + (5 - 2)) / 2
    assert (got["low"], got["high"]) == pytest.approx((middle - half, middle + half))


def test_interval_says_why_there_is_none():
    one = r16.interval({"ft09": [1.0, 2.0], "cd82": [3.0]}, {"ft09": [1, 2], "cd82": [1, 2]},
                       names=("S1", "S2"))
    assert one["low"] is None and "cd82 S1 has 1" in one["why"]
    third = 100 / 3
    flat = r16.interval({"ft09": [third] * 3}, {"ft09": [100 / 7] * 3})
    assert flat["half_width"] is None and flat["why"] == "no cell has any spread"


def test_step_and_read_tests_agree_with_their_parts():
    cells = {a: {g: [SCORE[n] for n in x] for g, x in by.items()} for a, by in APART.items()}
    got = r16.read_tests(cells)
    assert got["made"] and got["outcome"] == r16.BOTH
    assert got["by_step"]["notes"] == {"p": 1 / 1400, "p_holm": 2 / 1400, "repeated": True,
                                       "arrangements": 1400, "smallest_p": 1 / 1400}
    s = r16.step(cells["S1"], cells["S2"])
    assert s["n"] == {"ft09": [4, 4], "cd82": [3, 3]}
    assert s["estimate"] == pytest.approx(sum(s["per_game"].values()) / 2)
    assert s["per_game"]["ft09"] == pytest.approx(
        (3 * SCORE[6] + SCORE[5]) / 4 - (2 * SCORE[3] + SCORE[2] + SCORE[1]) / 4)


@pytest.mark.parametrize(("game", "least"), [("ft09", 3), ("cd82", 2)])
def test_no_test_with_too_few_runs_in_any_arm(game, least):
    cells = {a: {g: [SCORE[n] for n in x] for g, x in by.items()} for a, by in APART.items()}
    cells["S1"][game] = cells["S1"][game][:least]
    assert r16.read_tests(cells)["made"] is True
    cells["S1"][game] = cells["S1"][game][:least - 1]
    got = r16.read_tests(cells)                          # S1 alone stops both tests
    assert got["made"] is False and got["outcome"] == r16.DESCRIPTIVE
    assert got["by_step"] == {} and f"{game} S1 has {least - 1}" in got["why_not"][0]


# --- the whole design -----------------------------------------------------------------------

def test_complete_design_both_steps(fx):
    fx.design(APART)
    s = fx.compute()
    assert s["status"] == "FINAL" and s["outcome"]["name"] == r16.BOTH
    notes, replay = (s["steps"][k]["estimate"] for k in r16.STEPS)
    assert f"lowered the score by {notes:.1f} points, with its 90% interval" in s["outcome"]["text"]
    assert (f"native replay with its message format raised it by {replay:.1f} points, with its 90% "
            "interval") in s["outcome"]["text"]
    assert s["closed"] is None and s["launches_without_reply"] == []
    assert s["scores"]["S1"]["ft09"] == pytest.approx([SCORE[n] for n in APART["S1"]["ft09"]])
    assert s["order"]["as_registered"] is True and s["warnings"] == []
    assert all(x["state"] == r16.COUNTED for x in s["seeds"]) and len(s["seeds"]) == 21
    assert all(x["counted"] and x["flags"] == [] for x in s["runs"])
    assert s["levels"]["S4"]["both"] == {"cleared": 41, "levels": 42, "share": 41 / 42}
    assert s["levels"]["S2"]["cd82"] == {"cleared": 7, "levels": 18, "share": 7 / 18}
    assert s["totals"]["cost_billed_usd"] == 210.0 and s["totals"]["hours"] == 10.5
    assert s["s4_minus_s1"]["interval"]["low"] is not None and "p" not in s["s4_minus_s1"]
    text = _text(s)
    assert "**Outcome: both.**" in text and "| 0.0007 | 0.0014 | yes |" in text
    assert text.startswith("# R16: S1, S2 and S4 again on FT09 and CD82 (FINAL)\n")
    assert "What this does not show" in text and "| S1 | 100.00, 100.00, 100.00, 71.43 |" in text


def test_complete_design_neither_step(fx):
    fx.design(SAME)
    s = fx.compute()
    assert s["outcome"]["name"] == r16.NEITHER and s["steps"]["notes"]["estimate"] == 0
    assert "not evidence of no effect" in _text(s)


def test_only_one_step(fx):
    levels = {**SAME, "S4": APART["S4"]}
    fx.design(levels)
    assert fx.compute()["outcome"]["name"] == r16.ONLY_REPLAY


def test_without_the_lowest_s2_run(fx):
    fx.design(APART)
    s = fx.compute()
    got = s["without_lowest_s2"]["notes"]
    assert got["n"] == {"ft09": [4, 3], "cd82": [3, 2]} and "interval" not in got
    s1 = (3 * SCORE[6] + SCORE[5]) / 4
    s2 = (SCORE[3] + SCORE[2] + SCORE[3]) / 3           # without the run at 1 level
    assert got["per_game"]["ft09"] == pytest.approx(s1 - s2)
    assert got["per_game"]["cd82"] == pytest.approx(
        (2 * SCORE[5] + SCORE[4]) / 3 - (SCORE[2] + SCORE[3]) / 2)


# --- which run of a seed counts -------------------------------------------------------------

UNIT = ("ft09", "S2", 11)                               # the first run of the order


def _with_first(fx, first: dict, rerun: dict | None) -> tuple[str, str | None]:
    """The design with its first run ended as `first` and, if given, a re-run as `rerun`."""
    a = fx.run(*UNIT, **first)
    b = None if rerun is None else fx.run("ft09", "S2", 111, rerun_of=a, **rerun)
    fx.design(APART, skip=(UNIT,))
    return a, b


def test_a_rerun_counts_when_an_outside_cause_ended_the_original(fx):
    a, b = _with_first(fx, {"ending": "API_ERROR", "levels": 5}, {"levels": 2})
    s = fx.compute()
    assert _seed(s, *UNIT) == {"game": "ft09", "arm": "S2", "seed": 11, "state": r16.COUNTED,
                               "run_id": b, "why": None}
    rows = _by_run(s)
    assert rows[a]["counted"] is False and rows[a]["verdict"] == design.OUTSIDE
    assert rows[a]["score"] == pytest.approx(SCORE[5]) and rows[b]["counted"] is True
    assert s["scores"]["S2"]["ft09"][0] == pytest.approx(SCORE[2])
    assert s["order"]["as_registered"] is True
    # On the original runs, the seed's original stands in, whatever ended it.
    assert s["on_originals"]["changed"] == ["ft09 S2 seed 11"]
    main, orig = s["steps"]["notes"], s["on_originals"]["steps"]["notes"]
    assert orig["per_game"]["ft09"] == pytest.approx(
        main["per_game"]["ft09"] - (SCORE[5] - SCORE[2]) / 4)
    assert "That changes ft09 S2 seed 11." in _text(s)


def test_an_original_without_a_score_leaves_its_rerun_in_the_originals_reading(fx):
    _with_first(fx, {"ending": "UNKNOWN", "scorecard": False}, {"levels": 2})
    s = fx.compute()
    assert s["on_originals"]["changed"] == []
    assert s["on_originals"]["steps"] == s["steps"]


def test_own_error_endings_count_as_they_ended(fx):
    a, _ = _with_first(fx, {"ending": "AGENT_ERROR", "levels": 2,
                            "log": STEP_SAVED + BAD_REPLY}, None)
    s = fx.compute()
    assert _by_run(s)[a]["verdict"] == design.OWN and _seed(s, *UNIT)["run_id"] == a


def test_two_outside_endings_leave_the_seed_missing(fx):
    a, _ = _with_first(fx, {"ending": "UNKNOWN", "levels": 4},
                       {"ending": "AGENT_ERROR", "levels": 1})
    s = fx.compute()
    got = _seed(s, *UNIT)
    assert got["state"] == r16.MISSING and "and its re-run" in got["why"]
    assert len(s["scores"]["S2"]["ft09"]) == 3 and s["tests"]["made"] is True
    assert s["tests"]["by_step"]["notes"]["arrangements"] == 35 * 20
    assert s["on_originals"]["changed"] == ["ft09 S2 seed 11"]       # it has a score: used here
    assert s["on_originals"]["steps"]["notes"]["n"]["ft09"] == [4, 4]
    assert "Missing: ft09 S2 seed 11" in _text(s)
    assert a in _by_run(s)


def test_a_pending_seed_is_refused_until_closed(fx, capsys):
    _with_first(fx, {"ending": "API_ERROR"}, None)
    with pytest.raises(r16.Refusal, match="1 of 21 seeds are not done"):
        fx.compute()
    assert fx.main() == 2 and not (fx.root / "r16").exists()
    err = capsys.readouterr().err
    assert "ft09 S2 seed 11: an outside cause ended its run, and its re-run is not here" in err
    assert "--closed REASON reads the runs there are and always writes the result" in err
    s = fx.compute(closed=WHY)
    assert _seed(s, *UNIT)["state"] == r16.MISSING and s["tests"]["made"] is True
    # Every run of the order is there, and its re-run would have had to come right after the
    # first: no run comes next any more.
    assert s["status"] == r16.FINAL and s["closed"] == {
        "reason": WHY, "early": False, "seeds": 21, "seeds_not_run": 0,
        "seeds_without_rerun": 1, "next_run": None}
    text = _text(s)
    assert f"**Closed.** The reason given: {WHY}" in text and "(FINAL)" in text
    assert "0 were not run and 1 had no re-run after an outside cause ended their run" in text


def test_closing_early_gives_a_descriptive_output(fx):
    """Only the first two passes: one seed per cell. No test, no interval, but the estimates
    and every score are there."""
    for game, arm, seed in design.ORDER[:6]:
        fx.run(game, arm, seed, APART[arm][game][0])
    with pytest.raises(r16.Refusal, match="15 of 21 seeds are not done"):
        fx.compute()
    s = fx.compute(closed=WHY)
    assert s["outcome"] == {"name": r16.DESCRIPTIVE, "text": r16.NO_TEST}
    assert len(s["tests"]["why_not"]) == 6
    assert s["steps"]["replay"]["estimate"] == pytest.approx(
        ((SCORE[6] - SCORE[3]) + (SCORE[6] - SCORE[2])) / 2)
    assert "cd82 S4 has 1" in s["steps"]["replay"]["interval"]["why"]
    assert s["without_lowest_s2"]["replay"]["estimate"] is None
    text = _text(s)
    assert "no test | no test | no test" in text and "none (each cell needs two runs" in text


def test_a_reading_closed_while_a_run_could_start_says_so(fx):
    """15 of the 21 runs: enough for both tests, and the launcher would go on with run 16."""
    for game, arm, seed in design.ORDER[:15]:
        fx.run(game, arm, seed, APART[arm][game][design.SEEDS[game].index(seed)])
    s = fx.compute(closed=WHY, now=design.LAST_START)
    assert s["status"] == r16.CLOSED_EARLY and s["tests"]["made"] is True
    assert s["closed"] == {"reason": WHY, "early": True, "seeds": 21, "seeds_not_run": 6,
                           "seeds_without_rerun": 0, "next_run": "cd82 S2 seed 13"}
    text = _text(s)
    assert text.startswith("# R16: S1, S2 and S4 again on FT09 and CD82 (CLOSED EARLY, 6 of 21 "
                           "seeds not run)\n")
    assert "while a run could still start. The next run: cd82 S2 seed 13." in text
    # No run starts after LAST_START, so the same reading is final then.
    late = fx.compute(closed=WHY, now=design.LAST_START + timedelta(seconds=1))
    assert late["status"] == r16.FINAL and late["closed"]["early"] is False
    assert late["closed"]["seeds_not_run"] == 6 and "EARLY" not in _text(late)
    assert "could still start" not in _text(late) and WHY in _text(late)


def test_closing_before_a_rerun_and_out_of_order(fx):
    a = fx.run(*UNIT, ending="API_ERROR")
    s = fx.compute(closed=WHY)
    assert s["closed"]["next_run"] == "ft09 S2 seed 111"
    assert "(CLOSED EARLY, 20 of 21 seeds not run and 1 without a re-run)" in _text(s)
    # The launcher stops at an order that is not R16's. Nobody can then say that no run comes.
    fx.run("ft09", "S1", 11)
    fx.run("ft09", "S2", 111, rerun_of=a)
    s = fx.compute(closed=WHY)
    assert s["status"] == r16.CLOSED_EARLY and "cannot be told" in s["closed"]["next_run"]
    assert str(fx.root) not in json.dumps(s["closed"])


def test_closing_what_is_done_is_refused(fx, capsys):
    """Also with a seed missing under the rules: there is still nothing to close."""
    _with_first(fx, {"ending": "UNKNOWN"}, {"ending": "API_ERROR"})
    assert fx.compute()["seeds"][0]["state"] == r16.MISSING
    with pytest.raises(r16.Refusal, match="nothing to close"):
        fx.compute(closed=WHY)
    assert fx.main("--closed", WHY) == 2 and not (fx.root / "r16").exists()
    assert "Run it without --closed" in capsys.readouterr().err


def test_closed_needs_a_reason_and_is_always_written(fx, capsys):
    fx.run(*UNIT)
    for args in (("--closed",), ("--closed", ""), ("--closed", " \n"), ("--closed", "--no-write"),
                 ("--closed", WHY, "--no-write")):
        with pytest.raises(SystemExit) as e:
            fx.main(*args)
        assert e.value.code == 2
    assert not (fx.root / "r16").exists() and "Outcome" not in capsys.readouterr().out
    assert fx.main("--closed", "the budget\n ran out") == 0
    out, = (fx.root / "r16").iterdir()
    s, meta = (json.loads((out / n).read_text("utf-8")) for n in ("summary.json", "meta.json"))
    assert s["closed"]["reason"] == meta["config"]["closed"]["reason"] == "the budget ran out"
    assert "the budget ran out" in (out / "summary.md").read_text(encoding="utf-8")


def test_a_reading_that_cannot_be_written_is_not_shown(fx, monkeypatch, capsys):
    fx.run(*UNIT)

    def full(*args):
        raise OSError("no space left")
    monkeypatch.setattr(r16, "write", full)
    with pytest.raises(OSError, match="no space"):
        fx.main("--closed", WHY)
    assert "Outcome" not in capsys.readouterr().out


# --- launches without a reply ---------------------------------------------------------------

def test_a_launch_without_a_reply_is_listed_and_is_not_a_run(fx):
    """One before the first run, with the same seed, and one in place of a re-run. Neither
    breaks the order, uses up the seed or the re-run, or enters a total."""
    dead = {"n_calls": 0, "ending": "API_ERROR", "scorecard": False, "log": None, "billed": 0.0}
    first = fx.run(*UNIT, **dead)
    a = fx.run(*UNIT, ending="API_ERROR", levels=1)
    second = fx.run("ft09", "S2", 111, rerun_of=a, **{**dead, "ending": "AGENT_ERROR"})
    b = fx.run("ft09", "S2", 111, rerun_of=a, levels=2)
    fx.design(APART, skip=(UNIT,))
    s = fx.compute()
    assert _seed(s, *UNIT)["run_id"] == b and s["order"]["as_registered"] is True
    assert s["warnings"] == [] and s["totals"]["runs"] == 22
    assert first not in _by_run(s) and second not in _by_run(s)
    assert [(x["run_id"], x["ending"], x["rerun_of"]) for x in s["launches_without_reply"]] == [
        (first, "API_ERROR", None), (second, "AGENT_ERROR", a)]
    assert all(tuple(x) == r16.LAUNCH_FIELDS for x in s["launches_without_reply"])
    text = _text(s)
    assert f"- {first}: API_ERROR." in text and f"- {second}: AGENT_ERROR." in text
    assert f"| {first} |" not in text
    status = fx.status()
    assert f"which are not runs: {first} (API_ERROR), {second} (AGENT_ERROR)." in status
    assert "21 of 21 runs done and 1 re-runs, $220.00 billed (estimate), 11.0 run hours" in status
    assert f"| {first} |" not in status and "No meta.json yet" not in status


def test_only_launches_without_a_reply_is_no_run(fx):
    fx.run(*UNIT, n_calls=0)
    with pytest.raises(r16.Refusal, match="no run in"):
        fx.compute(closed=WHY)
    assert "Next: ft09 S2 seed 11 (run 1 of 21 in R16's order)." in fx.status()
    fx.run("ft09", "S3", 11, n_calls=0)                  # still checked like any folder
    with pytest.raises(r16.Refusal, match="ft09 S3 seed 11 is not one of R16's runs"):
        fx.compute(closed=WHY)


def test_closing_before_a_cell_has_a_run(fx):
    fx.run(*UNIT)
    s = fx.compute(closed=WHY)
    assert s["steps"]["notes"]["estimate"] is None and s["levels"]["S1"]["both"]["share"] is None
    assert "**Outcome: descriptive.**" in _text(s)


def test_a_guard_stop_without_a_score_is_missing_with_a_warning(fx):
    a, _ = _with_first(fx, {"ending": "COST_CAP", "scorecard": False}, None)
    s = fx.compute()
    assert _by_run(s)[a]["verdict"] == design.OWN and _seed(s, *UNIT)["state"] == r16.MISSING
    assert any("ft09 S2 seed 11 is missing" in w and "no score" in w for w in s["warnings"])


def test_a_guard_stop_with_a_score_counts(fx):
    a, _ = _with_first(fx, {"ending": "COST_CAP", "levels": 4}, None)
    s = fx.compute()
    assert _seed(s, *UNIT)["run_id"] == a
    assert s["scores"]["S2"]["ft09"][0] == pytest.approx(SCORE[4])


def test_a_rerun_of_an_own_ending_is_listed_and_not_counted(fx):
    a, b = _with_first(fx, {"levels": 3}, {"levels": 6})
    s = fx.compute()
    assert _seed(s, *UNIT)["run_id"] == a and _by_run(s)[b]["counted"] is False
    assert any("although its own play ended" in w and b in w for w in s["warnings"])


# --- refusals -------------------------------------------------------------------------------

@pytest.mark.parametrize(("meta", "match"), [
    ({"experiment": "arc_pilot"}, "not 'arc_repeat'"),
    ({"paid": False}, "not a paid run"),
    ({"cell_or_config": "S0"}, "ft09 S0 seed 11 is not one of R16's runs"),
    ({"game_requested": "sb26"}, "sb26 S2 seed 11 is not one of R16's runs"),
    ({"seeds": {"replicate_seed": 15}}, "seed 15 is not one of R16's runs"),
    ({"seeds": None}, "seed None is not one of R16's runs"),
    ({"seeds": {"replicate_seed": 111}}, "seed 111 is not one of R16's runs"),
    ({"truncation_limits": {"max_actions": 15, "after_summary_turns": None}}, "truncated"),
])
def test_refuses_folders_that_are_not_r16_runs(fx, meta, match):
    fx.run(*UNIT, **meta)
    with pytest.raises(r16.Refusal, match=match):
        fx.compute(closed=WHY)
    assert fx.main("--closed", WHY) == 2 and not (fx.root / "r16").exists()


def test_refuses_no_run_and_no_costs_file(fx):
    with pytest.raises(r16.Refusal, match="no run in"):
        fx.compute(closed=WHY)
    fx.run(*UNIT)
    (fx.root / "costs.csv").unlink()
    with pytest.raises(r16.Refusal, match="cannot read"):
        fx.compute(closed=WHY)
    assert not (fx.root / "costs.csv").exists()


def test_refuses_what_the_launcher_would_stop_at(fx):
    """A folder without a meta.json, and a costs row of a run without a folder."""
    fx.run(*UNIT)
    other = fx.root / design.EXPERIMENT / "20261220T000000Z-S4-ft09-s11"
    other.mkdir()
    with pytest.raises(r16.Refusal, match="without a readable meta.json"):
        fx.compute(closed=WHY)
    other.rmdir()
    fx.rows.append({"run_id": "gone", "experiment": design.EXPERIMENT})
    fx.save_costs()
    with pytest.raises(r16.Refusal, match="runs with no folder"):
        fx.compute(closed=WHY)


def test_refuses_an_agent_error_without_its_log(fx):
    fx.run(*UNIT, ending="AGENT_ERROR", log=None)
    with pytest.raises(r16.Refusal, match="its cause cannot be told"):
        fx.compute(closed=WHY)


def test_the_raw_root_can_be_elsewhere(fx, tmp_path):
    a = fx.run(*UNIT, ending="AGENT_ERROR", log=STEP_SAVED + BAD_REPLY)
    moved = tmp_path / "elsewhere"
    fx.raw.rename(moved)
    assert fx.main("--closed", WHY) == 2
    assert fx.main("--closed", WHY, "--raw-root", str(moved)) == 0
    s = r16.compute(fx.root, moved, T0, GIT, closed=WHY)
    assert _by_run(s)[a]["counted"] is True


def test_refuses_two_originals_of_a_seed(fx):
    fx.run(*UNIT)
    fx.run(*UNIT)
    with pytest.raises(r16.Refusal, match="two original runs of ft09 S2 seed 11"):
        fx.compute(closed=WHY)


def test_refuses_broken_rerun_links(tmp_path):
    outside = {"ending": "API_ERROR"}
    fx = Fixture(tmp_path / "a")
    a = fx.run(*UNIT, **outside)
    fx.run("ft09", "S2", 111, rerun_of=a)
    fx.run("ft09", "S2", 111, rerun_of=a)
    with pytest.raises(r16.Refusal, match="has two re-runs"):
        fx.compute(closed=WHY)
    fx = Fixture(tmp_path / "b")
    a = fx.run(*UNIT, **outside)
    b = fx.run("ft09", "S2", 111, rerun_of=a, **outside)
    fx.run("ft09", "S2", 111, rerun_of=b)
    with pytest.raises(r16.Refusal, match="itself a re-run"):
        fx.compute(closed=WHY)
    fx = Fixture(tmp_path / "c")
    a = fx.run(*UNIT, **outside)
    fx.run("ft09", "S4", 111, rerun_of=a)
    with pytest.raises(r16.Refusal, match="another game, arm or seed"):
        fx.compute(closed=WHY)
    fx = Fixture(tmp_path / "d")
    fx.run("ft09", "S2", 111, rerun_of="20261201T000000Z-S2-ft09-s11")
    with pytest.raises(r16.Refusal, match="which is not here"):
        fx.compute(closed=WHY)


@pytest.mark.parametrize(("play", "match"), [
    ({"level_actions": [1, 2]}, "cannot be read whole"),
    ({"actions": None}, "cannot be read whole"),
    ({"score": 101.0}, "not in 0 to 100"),
    ({"score": float("nan")}, "not in 0 to 100"),
])
def test_refuses_a_scorecard_that_contradicts_itself(fx, play, match):
    fx.run(*UNIT, play=play)
    with pytest.raises(r16.Refusal, match=match):
        fx.compute(closed=WHY)


def test_the_score_loader_takes_the_experiment_by_keyword(fx):
    folder = fx.root / design.EXPERIMENT / fx.run(*UNIT)
    with pytest.raises(am.Refused, match="not 'arc_path'; only arc_path runs are read"):
        am.load_run(folder)
    got = am.load_run(folder, experiment=design.EXPERIMENT)
    assert got.score_scorecard == pytest.approx(SCORE[3]) and got.checks_passed


# --- the descriptive fields, the flags and the warnings -------------------------------------

def _record(folder: Path, name: str, **body) -> None:
    (folder / name).write_text(json.dumps(body), encoding="utf-8")


def test_replies_and_summaries_from_the_raw_folder(fx):
    a = fx.run(*UNIT, harness=True, log=STEP_SAVED + SUMMARY_FAILED)
    b = fx.run("ft09", "S4", 11, harness=True)
    raw = fx.raw / design.EXPERIMENT
    for i, reply in enumerate(("ACTION1", "x" * 101, None), start=1):
        _record(raw / a / "harness", f"step_{i:03d}.json", assistant_response=reply)
    for i, n in enumerate((20, 30), start=1):
        _record(raw / b / "harness", f"step_{i:03d}.json", assistant_response="y" * n)
    for i, (attempts, tokens) in enumerate(((1, 8191), (1, 8192), (2, 9000), (3, 100)), start=1):
        for rid in (a, b):
            _record(raw / rid / "harness", f"compaction_{i:03d}.json", attempts=attempts,
                    usage={"completion_tokens": tokens})
    s = fx.compute(closed=WHY)
    rows = _by_run(s)
    assert rows[a]["replies"] == {"n": 3, "median_chars": 7}
    assert rows[b]["summaries"] == {"saved": 4, "more_than_one_attempt": 2, "reached_budget": 2,
                                    "either": 3, "failed": 0, "budget_tokens": 8192}
    assert s["summaries"]["S4"]["either"] == 3 and s["summaries"]["S4"]["runs_read"] == 1
    # S2's budget is 65,536 tokens, so only the attempts count there.
    assert (s["summaries"]["S2"]["reached_budget"], s["summaries"]["S2"]["either"]) == (0, 2)
    assert s["summaries"]["S2"]["failed"] == 1 and s["summaries"]["S1"] == r16.NOT_READ
    assert s["replies"]["S4"]["median_chars"] == 25
    assert s["replies"]["S4"]["median_chars_per_game"] == {"ft09": 25, "cd82": None}
    text = _text(s)
    assert "x" * 50 not in text + json.dumps(s)


def test_raw_folder_not_there_or_unreadable(fx):
    a = fx.run(*UNIT)
    b = fx.run("ft09", "S4", 11, harness=True)
    (fx.raw / design.EXPERIMENT / b / "harness" / "step_001.json").write_text("{", "utf-8")
    s = fx.compute(closed=WHY)
    rows = _by_run(s)
    assert rows[a]["replies"] == rows[a]["summaries"] == r16.NOT_READ and rows[a]["flags"] == []
    assert s["replies"]["S2"] == s["summaries"]["S4"] == r16.NOT_READ
    assert any("raw folder cannot be read" in f for f in rows[b]["flags"])
    assert "| not read | not read | not read |" in _text(s)


def test_flags_of_a_run(fx):
    late = design.LAST_START + timedelta(minutes=1)
    a = fx.run(*UNIT, outcome={"game_id_served": "ft09-ffffffff"}, approved_block="2-arc-seed1",
               started_utc=late.isoformat(), stalled=3600.0,
               play={"score": 50.0})
    b = fx.run("ft09", "S4", 11, outcome=None)          # the version from the scorecard
    rows = _by_run(fx.compute(closed=WHY))
    flags = " | ".join(rows[a]["flags"])
    for part in ("game version ft09-ffffffff, and October's runs had ft09-0d8bbf25",
                 "block '2-arc-seed1'", "started after 2026-12-30 10:00 UTC",
                 "stopped by the launcher after 3600.0 s", "does not follow from its scorecard"):
        assert part in flags
    assert rows[a]["score"] == 50.0                     # the scorecard's own
    assert rows[b]["flags"] == [] and rows[b]["game_version"] == "ft09-0d8bbf25"


def test_a_run_stopped_by_hand_and_a_killed_run_are_flagged(fx):
    """As R14's two: one stopped with Ctrl+C, one killed by a PC restart. Neither has the
    harness's clock, and the killed one has no scorecard."""
    a = fx.run(*UNIT, ending="UNKNOWN", levels=1, interrupted=True, wall_clock_s=None,
               finished_utc=(T0 + timedelta(hours=14, minutes=30)).isoformat())
    killed = {"by": "arc/account_killed.py", "cause": "the PC restarted",
              "accounted_utc": "2026-12-20T18:01:52+00:00", "scratch_folder": "arcrun-x"}
    b = fx.run("ft09", "S2", 111, rerun_of=a, ending="UNKNOWN", scorecard=False,
               wall_clock_s=None, accounted_after_kill=killed,
               outcome={"game_id_served": None, "n_steps": 74},
               finished_utc=None)
    s = fx.compute(closed=WHY)
    rows = _by_run(s)
    assert rows[a]["flags"] == ["stopped by hand: the report must give the technical reason"]
    assert (rows[a]["interrupted"], rows[a]["ending"]) == (True, "UNKNOWN (stopped by hand)")
    assert (rows[a]["hours"], rows[a]["hours_from"]) == (13.5, r16.START_TO_FINISH)
    assert (rows[a]["actions"], rows[a]["actions_from"]) == (17, r16.SCORECARD)
    assert rows[b]["accounted_after_kill"] == {"cause": "the PC restarted",
                                               "accounted_utc": "2026-12-20T18:01:52+00:00"}
    assert ("killed, and accounted for at 2026-12-20T18:01:52+00:00 with this cause: the PC "
            "restarted") in rows[b]["flags"]
    assert (rows[b]["actions"], rows[b]["actions_from"]) == (74, r16.SAVED_STEPS)
    assert (rows[b]["hours"], rows[b]["hours_from"]) == (None, None)
    assert s["totals"]["hours"] == 13.5 and s["totals"]["runs_with_hours_from"] == {
        r16.HARNESS_CLOCK: 0, r16.START_TO_FINISH: 1}
    text = _text(s)
    assert f"- {a}: stopped by hand: the report must give the technical reason." in text
    assert "| UNKNOWN (stopped by hand) |" in text and "| UNKNOWN (killed) |" in text
    assert "| 13.50 (finished minus started) |" in text and "| 74 (saved steps) |" in text
    assert "own clock: 0 runs. Finished minus started, for lack of it: 1. No hours: 1." in text
    assert "arcrun-x" not in text + json.dumps(s)
    status = fx.status()
    assert "| UNKNOWN (stopped by hand) |" in status and "| UNKNOWN (killed) |" in status
    assert "| 13.50 (finished minus started) |" in status and "13.5 run hours" in status
    assert "74" not in status and "PC restarted" not in status    # a cause may name an action


def test_hours_without_a_mark_come_from_the_harness_clock(fx):
    fx.design(SAME)
    s = fx.compute()
    assert {(x["hours_from"], x["actions_from"]) for x in s["runs"]} == {
        (r16.HARNESS_CLOCK, r16.SCORECARD)}
    text = _text(s)
    for mark in (r16.START_TO_FINISH, "inished minus", r16.SAVED_STEPS, "aved steps",
                 "got no reply", "Closed"):
        assert mark not in text


def test_the_time_the_pc_slept_is_shown(fx):
    a = fx.run(*UNIT, ending="TIME_BUDGET", slept=1799, stalled=None)
    b = fx.run("ft09", "S4", 11, ending="TIME_BUDGET", slept=1800)
    c = fx.run("ft09", "S4", 111, rerun_of=b, stalled=3660.2, slept=None, ending="UNKNOWN")
    s = fx.compute(closed=WHY)
    rows = _by_run(s)
    assert rows[a]["verdict"] == design.OWN and rows[b]["verdict"] == design.OUTSIDE
    assert (rows[a]["slept_s"], rows[b]["slept_s"], rows[c]["slept_s"]) == (1799, 1800, None)
    assert rows[a]["ending"] == "TIME_BUDGET (the PC slept 1799 s)"
    assert rows[c]["ending"] == "UNKNOWN (stalled)"
    for text in (_text(s), fx.status()):
        assert "| TIME_BUDGET (the PC slept 1800 s) |" in text and "slept 0 s" not in text


def test_warnings_of_the_design(fx):
    fx.run(*UNIT, config_hash="other", row=False)
    fx.run("cd82", "S2", 11, model_returned=["gemini-3.8-flash-002"])
    first = fx.run("ft09", "S4", 11, ending="API_ERROR", scorecard=False)
    fx.run("ft09", "S1", 11)
    fx.run("ft09", "S4", 111, rerun_of=first)
    s = fx.compute(closed=WHY)
    text = " | ".join(s["warnings"])
    assert "the S2 runs have 2 different config hashes" in text
    assert "more than one model string: gemini-3.8-flash, gemini-3.8-flash-002" in text
    assert "costs.csv row does not match its meta.json (missing)" in text
    assert "original run 2 was cd82 S2 11, and the order has ft09 S4 11 there" in text
    assert f"did not start right after {first}" in text
    assert s["order"]["as_registered"] is False


# --- October --------------------------------------------------------------------------------

def test_octobers_runs_from_the_committed_results():
    o = r16.october(REPO / "results")
    assert len(o["runs"]) == 12 and {x["game"] for x in o["runs"]} == set(design.GAMES)
    counted = {(x["game"], x["arm"]): x for x in o["runs"] if x["counted"]}
    assert len(counted) == 8                            # one counted run per cell, S0 included
    assert counted[("cd82", "S1")]["agent_exit_reason"] == "AGENT_ERROR"
    assert counted[("ft09", "S2")]["r7_replaces"] == "20261010T030159Z-S2-ft09-s101"
    assert o["steps"]["notes"]["per_game"] == pytest.approx({"ft09": 81.94, "cd82": 28.16},
                                                            abs=0.01)
    assert o["steps"]["replay"]["estimate"] == pytest.approx(71.0, abs=0.05)


def test_october_is_beside_and_not_read_without_its_folder(fx):
    fx.design(SAME)
    s = fx.compute()
    assert s["october"] == r16.NOT_READ
    assert "Not read: there is no results/arc_path here." in _text(s)


# --- status ---------------------------------------------------------------------------------

def test_status_shows_no_outcome(fx, capsys):
    """Scores, levels and action counts are nowhere in --status, whatever the endings."""
    fx.run(*UNIT, levels=5, actions=137)
    fx.run("ft09", "S4", 11, levels=4, actions=173, ending="TIME_BUDGET", billed=12.34)
    fx.run("ft09", "S1", 11, levels=2, actions=158, ending="API_ERROR")
    assert fx.main("--status") == 0
    out = capsys.readouterr().out
    for hidden in ("71.4", "47.6", "14.2", "137", "173", "158", "core", "evel", "actions"):
        assert hidden not in out, hidden
    assert "$32.34 billed" in out and "3 of 21 runs done and 0 re-runs" in out
    assert "| API_ERROR | outside: it ended API_ERROR | 10.00 | 0.50 |" in out
    assert re.search(r"Next: ft09 S1 seed 111 \(the re-run of \S+-S1-ft09-s11: it ended "
                     r"API_ERROR\)\.", out)
    assert not (fx.root / "r16").exists()


def test_status_of_an_empty_a_running_and_a_finished_design(fx):
    assert "Next: ft09 S2 seed 11 (run 1 of 21 in R16's order)." in fx.status()
    running = fx.root / design.EXPERIMENT / "20261219T000000Z-S2-ft09-s11"
    running.mkdir(parents=True)
    text = fx.status()
    assert f"No meta.json yet: {running.name}" in text and "Next:" not in text
    running.rmdir()
    fx.design(SAME)
    assert "Every run of the order is done." in fx.status()


def test_status_says_what_it_cannot_tell(fx):
    fx.run(*UNIT, ending="AGENT_ERROR", log=None)
    text = fx.status()
    assert "cannot be told: run" in text and "What comes next cannot be told" in text


def test_status_after_the_last_start(fx):
    text = fx.status(now=design.LAST_START + timedelta(hours=1))
    assert "No run starts after 2026-12-30 10:00 UTC" in text and "--closed" in text


def test_status_and_closed_exclude_each_other(fx):
    with pytest.raises(SystemExit):
        fx.main("--status", "--closed", WHY)


# --- outputs --------------------------------------------------------------------------------

def test_main_writes_summary_json_md_and_meta(fx, tmp_path, capsys):
    fx.design(APART)
    out = tmp_path / "out"
    assert fx.main("--out-dir", str(out)) == 0
    assert "**Outcome: both.**" in capsys.readouterr().out
    for name in (*r16.OUTPUTS, "meta.json"):
        data = (out / name).read_bytes()
        assert b"\r\n" not in data and data.endswith(b"\n")
    s = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert tuple(s) == r16.TOP_FIELDS
    assert all(tuple(x) == r16.RUN_FIELDS for x in s["runs"])
    assert "results/raw" not in (out / "summary.json").read_text(encoding="utf-8")
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["experiment"] == r16.OUT_NAME and meta["paid_calls"] == 0
    assert meta["cost_usd"] == 0.0 and len(meta["runs"]) == 21
    assert meta["git_commit"] == GIT["git_commit"] and meta["exit_reason"] == "completed"


def test_main_default_folder_and_no_write(fx):
    fx.design(SAME)
    assert fx.main("--no-write") == 0 and not (fx.root / "r16").exists()
    assert fx.main() == 0
    assert len(list((fx.root / "r16").iterdir())) == 1


def test_the_design_constants_are_arc_r16s():
    """The thresholds and game versions here name the games of the registered design, and the
    full design always has enough runs for the tests."""
    assert set(r16.MIN_RUNS) == set(r16.OCTOBER_VERSIONS) == set(design.GAMES)
    assert all(len(design.SEEDS[g]) >= n for g, n in r16.MIN_RUNS.items())
    assert {a for pair in (*r16.STEPS.values(), r16.THIRD) for a in pair} == set(design.ARMS)

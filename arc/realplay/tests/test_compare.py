"""Tests of arc/realplay/compare.py on synthetic inputs, and once on the committed run.

The synthetic summary, source counts and pair list are the smallest shapes ``compare()``
reads. Each test starts from inputs on which every row agrees and changes one value.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from arc.realplay import compare as cmpmod

REPO = Path(__file__).resolve().parents[3]
RUN = REPO / "results" / "realplay_verify" / "20261128T225955Z"
SOURCE = REPO / "arc" / "realplay" / "data" / "source_counts_v1.json"
PAIRS = REPO / "arc" / "realplay" / "data" / "pairs_v1.json"

GAMES = cmpmod.GAMES_ORDER
CFG = "cfg-standard"
GID = {g: f"{g}-0000abcd" for g in GAMES}


def stats(median, p90, mx):
    return {"median": median, "p90": p90, "max": mx, "min": 1}


def pair(n, game, episode, cached=(True, True)):
    return {"pair": n, "game_id": GID[game], "found_by": "probes", "episode": list(episode),
            "moments": [{"guid": episode[0], "config": CFG, "harness": "standard", "s": 1,
                         "in_public_cache": cached[0]},
                        {"guid": episode[1], "config": CFG, "harness": "standard", "s": 1,
                         "in_public_cache": cached[1]}],
            "witnesses": [["ACTION1", "ACTION1"]]}


def base_pairs():
    return [pair(0, "bp35", ("a", "b", 0)), pair(1, "g50t", ("c", "d", 0)),
            pair(2, "g50t", ("c", "d", 1))]


def base_source():
    eps = {g: {"either": 0} for g in GAMES}
    eps["bp35"]["either"] = 1
    eps["g50t"]["either"] = 2
    eps["total"] = {"either": 3}
    mm = {g: {"pairs": 0, "lost_moments": 0, "lost_moments_with_notes_in_window": 0,
              "lost_moments_by_config": {}} for g in GAMES}
    mm["bp35"].update(pairs=1, lost_moments=2, lost_moments_with_notes_in_window=1,
                      lost_moments_by_config={CFG: 2})
    mm["g50t"].update(pairs=2, lost_moments=4, lost_moments_with_notes_in_window=0,
                      lost_moments_by_config={CFG: 4})
    return {
        "episodes_with_difference_by_game": {"values": eps},
        "window_totals": {"values": {"games_with_distinctions": ["bp35", "g50t"]}},
        "matched_moments_by_game": {"values": mm},
        "next_action_classes": {"values": {"bp35": {"elsewhere": 2},
                                           "g50t": {"elsewhere": 4}}},
        "witness_classes": {"values": {"bp35": {"elsewhere": 1}, "g50t": {"elsewhere": 2}}},
        "context_by_config": {"values": {CFG: {"window_frames": stats(9, 12, 13),
                                               "window_steps": stats(3, 8, 13),
                                               "moments_fitting": 50}}},
        "context_g50t_standard_runs": {"values": [
            {"config": CFG, "file": "results/raw/x/g50t-0000abcd/run-guid-1234.ndjson",
             "window_frames": stats(7, 9, 12), "window_steps": stats(1, 3, 5)}]},
    }


def base_summary():
    return {
        "episodes": {"per_game": {GID["bp35"]: {"with_verified_pair": 1},
                                  GID["g50t"]: {"with_verified_pair": 2}},
                     "with_verified_pair": 3, "n_games_with_verified_pair": 2},
        "pairs": {"per_game": {GID["bp35"]: {"verified": 1}, GID["g50t"]: {"verified": 2}}},
        "matched_moments": {"per_game": {GID["bp35"]: 2, GID["g50t"]: 4},
                            "per_config": {CFG: 6}},
        "notes_in_context": {GID["bp35"]: {"has_notes": 1}, GID["g50t"]: {"has_notes": 0}},
        "next_action_classes": {GID["bp35"]: {"elsewhere": 2}, GID["g50t"]: {"elsewhere": 4}},
        "witness_classes": {"probes": {GID["bp35"]: {"elsewhere": 1},
                                       GID["g50t"]: {"elsewhere": 2}},
                            "proposed_sequence": {}},
        "measured_context": {
            "configurations": {CFG: {"frames_held": stats(9, 12, 13),
                                     "steps_held": stats(3, 8, 13), "n_measured": 50}},
            "g50t_runs": {"run-guid-1234": {"config": CFG, "frames_held": stats(7, 9, 12),
                                            "steps_held": stats(1, 3, 5)}}},
    }


def by_quantity(result):
    return {r["quantity"]: r for r in result["rows"]}


def test_all_rows_agree_on_matching_values():
    out = cmpmod.compare(base_summary(), base_source(), base_pairs())
    assert out["n_rows"] > 0
    assert out["n_agree"] == out["n_rows"]
    assert out["n_differ"] == 0 and out["n_differ_unexplained"] == 0
    assert out["excluded_pairs"] == []
    assert all(r["note"] == "" for r in out["rows"])
    rows = by_quantity(out)
    assert rows["episodes with a difference: total"]["verified"] == 3
    assert rows["matched moments: cfg-standard"]["source"] == 6  # summed over games
    assert rows["G50T run run-guid (cfg-standard), frames held median"]["agree"]


def test_difference_without_known_reason_is_unexplained():
    summary = base_summary()
    summary["matched_moments"]["per_game"][GID["bp35"]] = 3  # bp35 has no excluded pair
    out = cmpmod.compare(summary, base_source(), base_pairs())
    row = by_quantity(out)["matched moments: bp35"]
    assert not row["agree"] and row["note"] == ""
    assert out["n_differ"] == 1 and out["n_differ_unexplained"] == 1


def test_games_with_difference_mismatch_is_unexplained():
    summary = base_summary()
    summary["episodes"]["n_games_with_verified_pair"] = 1
    out = cmpmod.compare(summary, base_source(), base_pairs())
    assert out["n_differ_unexplained"] == 1


def test_not_in_cache_difference_gets_its_note_and_arithmetic():
    pairs = base_pairs()
    # Pair 2 has a moment not in the cache. Its episode (c, d, 1) has no other pair, so it is
    # lost.
    pairs[2] = pair(2, "g50t", ("c", "d", 1), cached=(True, False))
    summary = base_summary()
    summary["episodes"]["per_game"][GID["g50t"]]["with_verified_pair"] = 1
    summary["episodes"]["with_verified_pair"] = 2
    summary["pairs"]["per_game"][GID["g50t"]]["verified"] = 1
    summary["matched_moments"]["per_game"][GID["g50t"]] = 2
    out = cmpmod.compare(summary, base_source(), pairs)
    rows = by_quantity(out)
    assert out["excluded_pairs"] == [2]
    assert out["n_differ_unexplained"] == 0
    assert rows["episodes with a difference: g50t"]["note"] == \
        "not in cache: 1 episode(s); 2 - 1 = 1"
    assert rows["episodes with a difference: total"]["note"] == \
        "not in cache: 1 episode(s); 3 - 1 = 2"
    assert rows["verified pairs: g50t"]["note"] == "not in cache: 1 pair(s); 2 - 1 = 1"
    assert rows["matched moments: g50t"]["note"].startswith("not in cache: the 1 pair(s)")
    # A game without excluded pairs keeps an empty note even where a note would be possible.
    assert rows["verified pairs: bp35"]["agree"] and rows["verified pairs: bp35"]["note"] == ""


def test_d7_precedence_note_for_g50t_next_action():
    summary = base_summary()
    summary["next_action_classes"][GID["g50t"]] = {"elsewhere": 3, "game status differs": 1}
    out = cmpmod.compare(summary, base_source(), base_pairs())
    rows = by_quantity(out)
    for cls in ("elsewhere", "game status differs"):
        row = rows[f"next action, {cls}: g50t"]
        assert not row["agree"]
        assert row["note"].startswith("D7 precedence")
        assert "(4) = verified 'elsewhere' (3) + 'game status differs' (1)" in row["note"]
    assert out["n_differ"] == 2 and out["n_differ_unexplained"] == 0


def test_d7_note_is_only_for_g50t():
    summary = base_summary()
    summary["next_action_classes"][GID["bp35"]] = {"elsewhere": 1, "game status differs": 1}
    out = cmpmod.compare(summary, base_source(), base_pairs())
    assert out["n_differ_unexplained"] == 2


def test_proposed_sequence_witnesses_are_not_classified_by_source():
    summary = base_summary()
    summary["witness_classes"]["proposed_sequence"] = {GID["sb26"]: {"elsewhere": 2}}
    out = cmpmod.compare(summary, base_source(), base_pairs())
    row = by_quantity(out)["witness, proposed: elsewhere: sb26"]
    assert row["source"] == 0 and row["verified"] == 2
    assert row["note"].startswith("not classified by the source")
    assert out["n_differ_unexplained"] == 0


def test_configuration_missing_from_cache_gets_a_row():
    source = base_source()
    source["context_by_config"]["values"]["hand-cfg (hand download)"] = copy.deepcopy(
        source["context_by_config"]["values"][CFG])
    out = cmpmod.compare(base_summary(), source, base_pairs())
    row = by_quantity(out)["context: hand-cfg (hand download)"]
    assert row["verified"] == "not in cache" and row["note"].startswith("not in cache")
    assert out["n_differ_unexplained"] == 0


def test_excluded_keeps_episode_another_pair_still_covers():
    pairs = base_pairs()
    # Pair 1 is not verifiable, but pair 3 shares its episode (c, d, 0) and keeps it.
    pairs[1] = pair(1, "g50t", ("c", "d", 0), cached=(False, True))
    pairs.append(pair(3, "g50t", ("c", "d", 0)))
    ex = cmpmod.excluded(pairs)
    assert ex["pairs"] == [1]
    assert ex["pairs_by_game"] == {"g50t": 1}
    assert ex["episodes_lost"] == 0
    assert dict(ex["episodes_lost_by_game"]) == {}


def test_excluded_loses_episode_when_every_pair_is_out():
    pairs = base_pairs()
    pairs[0] = pair(0, "bp35", ("a", "b", 0), cached=(False, False))
    pairs.append(pair(4, "bp35", ("a", "b", 0), cached=(True, False)))
    pairs.append(pair(5, "sb26", ("e", "f", 0), cached=(True, False)))
    ex = cmpmod.excluded(pairs)
    assert ex["pairs"] == [0, 4, 5]
    assert ex["pairs_by_game"] == {"bp35": 2, "sb26": 1}
    assert ex["episodes_lost"] == 2
    assert ex["episodes_lost_by_game"] == {"bp35": 1, "sb26": 1}


def test_markdown_has_one_table_row_per_quantity():
    summary = base_summary()
    summary["matched_moments"]["per_game"][GID["bp35"]] = 3
    out = cmpmod.compare(summary, base_source(), base_pairs())
    md = cmpmod.markdown(out)
    body = [ln for ln in md.splitlines() if ln.startswith("| ")][1:]  # drop the header line
    assert len(body) == out["n_rows"]
    assert [ln.split(" | ")[0][2:] for ln in body] == [r["quantity"] for r in out["rows"]]
    assert "| matched moments: bp35 | 2 | 3 | no |" in md
    assert f"{out['n_rows']} quantities: {out['n_agree']} agree, 1 differ, 1 of them" in md


@pytest.mark.skipif(not ((RUN / "summary.json").exists() and SOURCE.exists()
                         and PAIRS.exists()), reason="committed run inputs not present")
def test_committed_run_has_no_unexplained_difference():
    summary = json.loads((RUN / "summary.json").read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    pairs = json.loads(PAIRS.read_text(encoding="utf-8"))["pairs"]
    out = cmpmod.compare(summary, source, pairs)
    assert out["n_rows"] > 0
    assert out["n_differ_unexplained"] == 0, [r for r in out["rows"]
                                              if not r["agree"] and not r["note"]]

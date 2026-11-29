"""Tests for arc/realplay/recount.py on small synthetic rows (no cache, no engine)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from arc.realplay import recount

G50T = "g50t-5849a774"
OTHER = "aa11-1111"
NF, GO = "NOT_FINISHED", "GAME_OVER"
EDGE = "edge rows only, one cell"
SAME = [[NF, 0], [NF, 0]]


def outcome(cls: str, play: int | None = None, status: list | None = None,
            n_positions: int | None = None) -> dict:
    """The D7 fields of one outcome. ``none`` has null status and play-area count."""
    if cls == "none":
        return {"status": None, "n_positions_play": None, "n_positions": 0}
    play = 0 if play is None else play
    status = SAME if status is None else status
    return {"status": status, "n_positions_play": play,
            "n_positions": max(play, 1) if n_positions is None else n_positions}


def moment(guid: str, config: str, harness: str = "standard", s: int = 5, *,
           matched: bool = True, lost: bool = True, exact: bool = True,
           next_class: str | None = "none", label: str | None = "ACTION1",
           next_play: int | None = None, next_status: list | None = None,
           lengths=(), k_source: str = "measured", k_reason: str = "measured",
           k: int | None = 2, window_steps: int = 2) -> dict:
    m = {"guid": guid, "config": config, "harness": harness, "s": s, "in_cache": True,
         "matched": matched, "lost": lost, "window_steps": window_steps,
         "replay": {"exact": exact}}
    mm = harness == "standard" and matched and lost
    m["matched_moment"] = mm
    if mm:
        if label is None:
            m["next_action"] = {"label": None, "class": "not asked"}
        else:
            m["next_action"] = {"label": label, "class": next_class,
                                **outcome(next_class, next_play, next_status)}
        m["notes"] = {"k": k, "k_source": k_source, "k_reason": k_reason,
                      "n_replies": len(lengths),
                      "notes_lengths": list(lengths),
                      "has_notes": max(lengths, default=0) >= 40}
    else:
        m["next_action"] = None
        m["notes"] = None
    return m


def wit(i: int, cls: str, play: int | None = None, status: list | None = None, *,
        n_steps: int = 1, first_step: int | None = 0) -> dict:
    o = outcome(cls, play, status)
    return {"witness": i, "n_steps": n_steps, "shown": cls != "none",
            "first_step": None if cls == "none" else first_step,
            "first_class": cls, "last_class": cls,
            "first_status": o["status"], "first_n_positions_play": o["n_positions_play"],
            "first_n_positions": o["n_positions"]}


def row(pair: int, game: str, episode: list, moments: list, *, found_by: str = "probes",
        shown: bool = True, wclass: str = "elsewhere", wplay: int = 0,
        wstatus: list | None = None, witnesses=None) -> dict:
    counted = any(m["matched_moment"] for m in moments)
    if witnesses is None:
        witnesses = [wit(0, wclass, wplay, wstatus)]
    return {"pair": pair, "game_id": game, "found_by": found_by, "episode": episode,
            "in_cache": True, "counts": counted, "replayed_exactly": True, "shown": shown,
            "verified": counted and shown, "witnesses": witnesses, "witness_class": wclass,
            "moments": moments, "skips": []}


def missing_row(pair: int, game: str, episode: list) -> dict:
    ms = [{"guid": "zz", "config": "c-x", "harness": "standard", "s": 3, "in_cache": False},
          {"guid": "yy", "config": "c-y", "harness": "standard", "s": 3, "in_cache": False}]
    return {"pair": pair, "game_id": game, "found_by": "probes", "episode": episode,
            "in_cache": False, "counts": None, "replayed_exactly": None, "shown": None,
            "verified": False, "witnesses": [], "witness_class": "not run", "moments": ms,
            "skips": [{"pair": pair, "moment": 0, "reason": "not_in_cache"}]}


def fixture_rows() -> list[dict]:
    e1, e2, e3 = ["g1", "g2", 0], ["g1", "g3", 0], ["o1", "o2", -4]
    return [
        # G50T: two pairs in one episode, one in another; adapter moment never matched
        row(0, G50T, e1, [moment("g1", "cfg-a-provider-adapter", "provider adapter"),
                          moment("g2", "cfg-a", next_class="elsewhere", next_play=12,
                                 lengths=[10])], wplay=5),
        row(1, G50T, e1, [moment("g1", "cfg-a-provider-adapter", "provider adapter", s=6),
                          moment("g2", "cfg-a", s=6, next_class="game status differs",
                                 next_status=[[NF, 0], [GO, 0]], lengths=[39, 120], k=3)],
            wclass=EDGE),
        row(2, G50T, e2, [moment("g1", "cfg-a-provider-adapter", "provider adapter"),
                          moment("g3", "cfg-b", label=None, k_source="window",
                                 k_reason="no line s+1")]),
        # other game: a std-std pair (two matched moments), one unmatched, one not cached
        row(3, OTHER, e3, [moment("o1", "cfg-b", lengths=[40, 60, 200]),
                           moment("o2", "cfg-a", next_class=EDGE)],
            found_by="proposed sequence",
            witnesses=[wit(0, "elsewhere", 3, n_steps=3, first_step=2),
                       wit(1, "none", n_steps=2)]),
        row(4, OTHER, e3, [moment("o1", "cfg-b", matched=False),
                           moment("o2", "cfg-a", matched=False)], shown=True, wplay=7),
        missing_row(5, OTHER, ["o3", "o4", 2]),
    ]


def pair_list(rows: list[dict]) -> dict:
    pairs = [{"pair": r["pair"], "game_id": r["game_id"], "found_by": r["found_by"],
              "episode": r["episode"],
              "moments": [{k: m[k] for k in ("guid", "s", "config", "harness")}
                          for m in r["moments"]]} for r in rows]
    return {"format": "realplay-pairs-v1", "n_pairs": len(pairs), "pairs": pairs}


# g4 is a cached G50T recording whose guid is not in the pair list (D13: still scored)
SESSIONS = (("g1", "cfg-a-provider-adapter", 87.5), ("g2", "cfg-a", 0), ("g3", "cfg-b", 3),
            ("g4", "cfg-b-provider-adapter", 12.5))


def write_cache(root: Path, recordings_without_session=()) -> tuple[Path, Path]:
    """Session records and (empty) G50T recordings under ``root``; returns their dirs."""
    sess = root / "arc_public" / "sessions"
    recs = root / "arc_public" / "recordings"
    sess.mkdir(parents=True)
    (recs / G50T).mkdir(parents=True)
    (recs / OTHER).mkdir(parents=True)
    (recs / OTHER / "o1.ndjson").write_text("{}\n", encoding="utf-8")  # not G50T: ignored
    for guid, config, score in SESSIONS:
        rec = {"config": config, "score": -1,
               "environments": [{"score": -2, "runs": [{"guid": guid, "score": score}]}]}
        (sess / f"{guid}.json").write_text(json.dumps(rec), encoding="utf-8")
        (recs / G50T / f"{guid}.ndjson").write_text("{}\n", encoding="utf-8")
    for guid in recordings_without_session:
        (recs / G50T / f"{guid}.ndjson").write_text("{}\n", encoding="utf-8")
    return sess, recs


def expected_d13() -> dict:
    """The D13 sections for ``fixture_rows`` (hand-counted).

    Verified pairs 0-3. Matched steps: G50T (g2,5) cfg-a, (g2,6) cfg-a, (g3,5) cfg-b; OTHER
    (o1,5) cfg-b, (o2,5) cfg-a. Runs: g2, g3, o1, o2. Next actions: (g2,5) elsewhere with 12
    play-area cells; (g2,6) NOT_FINISHED vs GAME_OVER; (g3,5) not asked; (o1,5) none; (o2,5)
    edge. Episodes with a play-area witness: e1 (pair 0, 5 cells) and e3 (pair 3, 3 cells);
    pair 4 has 7 cells but is not verified. Extra: play-area witnesses at (g2,5) (pair 0) and
    (o1,5), (o2,5) (pair 3); (g3,5) used the window, so it is not measured; (g2,6) is measured
    with k 3 against a window of 2 steps.
    """
    return {
        "matched_steps": {"total": 5, "per_game": {G50T: 3, OTHER: 2},
                          "per_config": {"cfg-a": 3, "cfg-b": 2}, "g50t": 3, "other_games": 2},
        "runs_with_matched_step": {"total": 4, "per_game": {G50T: 2, OTHER: 2},
                                   "per_config": {"cfg-a": 2, "cfg-b": 2}, "g50t": 2,
                                   "other_games": 2},
        "notes_at_matched_steps": {
            "per_game": {G50T: {"steps": 3, "has_notes": 1, "inconsistent": 0},
                         OTHER: {"steps": 2, "has_notes": 1, "inconsistent": 0}},
            "g50t": {"steps": 3, "has_notes": 1, "inconsistent": 0},
            "other_games": {"steps": 2, "has_notes": 1, "inconsistent": 0}},
        "next_action_at_matched_steps": {
            "per_game": {
                G50T: {"steps": 3, "with_next_action": 2, "play_area": 1,
                       "ends_game_one_state": 1, "edge_cell_only": 0, "no_difference": 0},
                OTHER: {"steps": 2, "with_next_action": 2, "play_area": 0,
                        "ends_game_one_state": 0, "edge_cell_only": 1, "no_difference": 1}},
            "g50t": {"steps": 3, "with_next_action": 2, "play_area": 1,
                     "ends_game_one_state": 1, "edge_cell_only": 0, "no_difference": 0},
            "other_games": {"steps": 2, "with_next_action": 2, "play_area": 0,
                            "ends_game_one_state": 0, "edge_cell_only": 1,
                            "no_difference": 1}},
        "episodes_play_area": {"total": 2, "per_game": {G50T: 1, OTHER: 1}, "g50t": 1,
                               "other_games": 1},
        "matched_steps_extra": {
            "per_game": {G50T: {"steps": 3, "witness_play_area": 1, "measured": 2,
                                "measured_equals_window": 1},
                         OTHER: {"steps": 2, "witness_play_area": 2, "measured": 2,
                                 "measured_equals_window": 2}},
            "g50t": {"steps": 3, "witness_play_area": 1, "measured": 2,
                     "measured_equals_window": 1},
            "other_games": {"steps": 2, "witness_play_area": 2, "measured": 2,
                            "measured_equals_window": 2}},
    }


def expected_summary() -> dict:
    """What a correct summary.json would say for ``fixture_rows`` (hand-counted)."""
    pg = {G50T: {"listed": 3, "in_cache": 3, "replayed_exactly": 3, "counted": 3, "shown": 3,
                 "verified": 3},
          OTHER: {"listed": 3, "in_cache": 2, "replayed_exactly": 2, "counted": 1, "shown": 2,
                  "verified": 1}}
    return {
        "definitions_version": "realplay-spec-2026-11-29.3",
        "pairs": {"overall": {"listed": 6, "in_cache": 5, "replayed_exactly": 5, "counted": 4,
                              "shown": 5, "verified": 4}, "per_game": pg},
        "episodes": {"listed": 4, "with_verified_pair": 3,
                     "per_game": {G50T: {"listed": 2, "with_verified_pair": 2},
                                  OTHER: {"listed": 2, "with_verified_pair": 1}},
                     "n_games_listed": 2, "n_games_with_verified_pair": 2},
        "matched_moments": {"total": 5, "distinct_moments": 5,
                            "per_game": {G50T: 3, OTHER: 2},
                            "per_config": {"cfg-a": 3, "cfg-b": 2},
                            "per_harness": {"standard": 5},
                            "matched_and_lost_any_harness": {"provider adapter": 3,
                                                             "standard": 5}},
        "notes_in_context": {
            G50T: {"matched_moments": 3, "has_notes": 1, "measured_context": 2,
                   "window_context": 1, "k_reasons": {"measured": 2, "no line s+1": 1},
                   "median_notes_length": 39, "n_replies": 3},
            OTHER: {"matched_moments": 2, "has_notes": 1, "measured_context": 2,
                    "window_context": 0, "k_reasons": {"measured": 2},
                    "median_notes_length": 60, "n_replies": 3}},
        "next_action_classes": {
            G50T: {"elsewhere": 1, "game status differs": 1, "not asked": 1},
            OTHER: {"none": 1, EDGE: 1}},
        "witness_classes": {
            "probes": {G50T: {"elsewhere": 2, EDGE: 1},
                       OTHER: {"elsewhere": 1, "not run": 1}},
            "proposed_sequence": {OTHER: {"elsewhere": 1}},
            "proposed_sequence_witnesses": [
                {"pair": 3, "game_id": OTHER, "counted": True, "witnesses": [
                    {"witness": 0, "n_steps": 3, "shown": True, "first_step": 2,
                     "first_class": "elsewhere", "last_class": "elsewhere"},
                    {"witness": 1, "n_steps": 2, "shown": False, "first_step": None,
                     "first_class": "none", "last_class": "none"}]}]},
        "skipped": {"n": 1, "by_reason": {"not_in_cache": 1}},
        "g50t_scores": {
            "n_recordings": 4, "n_rows": 4,
            "rows_per_harness": {"standard": 2, "provider_adapter": 2},
            "configs_with_both_harnesses": ["cfg-a", "cfg-b"],
            "rows": [{"guid": "g1", "config": "cfg-a-provider-adapter", "base_config": "cfg-a",
                      "harness": "provider_adapter", "score": 87.5},
                     {"guid": "g2", "config": "cfg-a", "base_config": "cfg-a",
                      "harness": "standard", "score": 0},
                     {"guid": "g3", "config": "cfg-b", "base_config": "cfg-b",
                      "harness": "standard", "score": 3},
                     {"guid": "g4", "config": "cfg-b-provider-adapter", "base_config": "cfg-b",
                      "harness": "provider_adapter", "score": 12.5}]},
        **expected_d13(),
    }


def run(tmp_path: Path, summary: dict | None = None, rows: list[dict] | None = None,
        pairs_from: list[dict] | None = None, recordings_without_session=()) -> dict:
    rows = fixture_rows() if rows is None else rows
    sess, recs = write_cache(tmp_path, recordings_without_session)
    pairs = pair_list(fixture_rows() if pairs_from is None else pairs_from)
    return recount.run_recount(rows, pairs,
                               expected_summary() if summary is None else summary, sess, recs)


def by_value(result: dict) -> dict[str, dict]:
    return {c["value"]: c for c in result["comparison"]}


def test_recount_matches_hand_counted_summary(tmp_path):
    result = run(tmp_path)
    bad = [c for c in result["comparison"] if c["result"] != "agree"]
    assert bad == []
    assert result["all_agree"] and result["row_checks_failed"] == []
    assert result["g50t_summary_rows_not_recounted"] == []
    v = result["values"]
    assert v["derived/notes_in_context/g50t/has_notes"] == 1
    assert v["derived/notes_in_context/other_games/matched_moments"] == 2
    assert v["derived/next_action/elsewhere_plus_status_differs/total"] == 2
    assert v["derived/next_action/with_recorded_next_action/total"] == 4
    assert v["derived/g50t_scores/by_guid/g1"]["score"] == 87.5
    assert v["derived/g50t_scores/by_guid/g3"] == {
        "config": "cfg-b", "base_config": "cfg-b", "harness": "standard", "score": 3}
    assert v["episodes_play_area/total"] == 2
    assert v["definitions_version"] == "realplay-spec-2026-11-29.3"


def test_score_is_read_from_the_run_field_not_the_top_level(tmp_path):
    v = run(tmp_path)["values"]
    assert v["derived/g50t_scores/by_guid/g2"]["score"] == 0  # top-level -1, environment -2


def test_g50t_scores_cover_every_cached_g50t_recording(tmp_path):
    result = run(tmp_path)
    v = result["values"]
    # g4 is not in the pair list but is a cached G50T recording; o1 is not G50T
    assert v["derived/g50t_scores/guids"] == ["g1", "g2", "g3", "g4"]
    assert v["g50t_scores/n_recordings"] == 4 and v["g50t_scores/n_rows"] == 4
    assert v["g50t_scores/configs_with_both_harnesses"] == ["cfg-a", "cfg-b"]
    assert result["row_checks"]["g50t_config_harness"] == []


def test_a_g50t_recording_without_a_session_record_fails_a_row_check(tmp_path):
    s = expected_summary()
    s["g50t_scores"]["n_recordings"] = 5
    result = run(tmp_path, s, recordings_without_session=["g5"])
    assert result["row_checks"]["g50t_session_records_present"] == ["g5"]
    assert result["values"]["g50t_scores/n_rows"] == 4
    assert by_value(result)["g50t_scores/n_recordings"]["result"] == "agree"
    assert not result["all_agree"]


def test_notes_threshold_and_median_use_every_reply(tmp_path):
    v = run(tmp_path)["values"]
    # G50T replies 10, 39, 120: one moment reaches 40 chars; median of all three is 39
    assert v[f"notes_in_context/{G50T}/has_notes"] == 1
    assert v[f"notes_in_context/{G50T}/median_notes_length"] == 39
    assert v[f"notes_in_context/{OTHER}/median_notes_length"] == 60


def test_a_changed_summary_value_is_a_disagreement(tmp_path):
    s = expected_summary()
    s["matched_moments"]["per_game"][G50T] = 4
    s["next_action_classes"][G50T]["elsewhere"] = 2
    s["g50t_scores"]["rows"][0]["score"] = 90
    s["matched_steps"]["per_config"]["cfg-a"] = 2
    s["next_action_at_matched_steps"]["g50t"]["play_area"] = 0
    result = run(tmp_path, s)
    bad = sorted(c["value"] for c in result["comparison"] if c["result"] == "disagree")
    assert bad == sorted([
        f"matched_moments/per_game/{G50T}",
        f"next_action_classes/{G50T}",
        f"derived/next_action/elsewhere_plus_status_differs/{G50T}",
        "derived/next_action/elsewhere_plus_status_differs/total",
        f"derived/next_action/with_recorded_next_action/{G50T}",
        "derived/next_action/with_recorded_next_action/total",
        "derived/g50t_scores/by_guid/g1",
        "matched_steps/per_config/cfg-a",
        "next_action_at_matched_steps/g50t/play_area",
    ])
    assert result["n_disagree"] == 9 and not result["all_agree"]


def test_missing_and_extra_summary_entries_are_reported(tmp_path):
    s = expected_summary()
    del s["episodes"]["n_games_listed"]
    s["pairs"]["per_game"]["zz99-9999"] = s["pairs"]["per_game"][OTHER]
    s["g50t_scores"]["rows"].append({"guid": "g9", "config": "cfg-c", "harness": "standard",
                                     "base_config": "cfg-c", "score": 1})
    result = run(tmp_path, s)
    cmp = by_value(result)
    assert cmp["episodes/n_games_listed"]["result"] == "missing in summary"
    assert cmp["keys/pairs/per_game"]["result"] == "disagree"
    assert cmp["derived/g50t_scores/guids"]["result"] == "disagree"
    assert result["g50t_summary_rows_not_recounted"] == [
        {"guid": "g9", "config": "cfg-c", "harness": "standard"}]


def test_a_summary_without_the_d13_sections_reports_them_missing(tmp_path):
    s = expected_summary()
    for k in expected_d13():
        del s[k]
    s["definitions_version"] = "realplay-spec-2026-11-28"
    result = run(tmp_path, s)
    d13 = [c for c in result["comparison"]
           if c["value"].split("/")[0] in expected_d13()
           or c["value"].startswith(tuple(f"keys/{k}/" for k in expected_d13()))]
    assert d13 and all(c["result"] == "missing in summary" for c in d13)
    assert result["n_missing"] == len(d13)
    assert by_value(result)["definitions_version"]["result"] == "disagree"
    assert not result["all_agree"]


def test_zero_entries_of_d13_keys_may_be_listed_or_left_out(tmp_path):
    s = expected_summary()
    s["matched_steps"]["per_game"]["zz99-9999"] = 0
    s["notes_at_matched_steps"]["per_game"]["zz99-9999"] = {
        "steps": 0, "has_notes": 0, "inconsistent": 0}
    s["episodes_play_area"]["per_game"]["zz99-9999"] = 0
    assert run(tmp_path, s)["all_agree"]
    s["episodes_play_area"]["per_game"]["zz99-9999"] = 1
    cmp = by_value(run(tmp_path / "b", s))
    assert cmp["keys/episodes_play_area/per_game"]["result"] == "disagree"


def test_row_flags_are_checked_against_their_primitives(tmp_path):
    rows = fixture_rows()
    rows[4]["moments"][0]["matched_moment"] = True  # matched is False
    rows[4]["verified"] = True
    rows[0]["moments"][1]["notes"]["has_notes"] = True  # only 10 chars
    rows[1]["witness_class"] = "elsewhere"  # its witness says edge rows
    result = run(tmp_path, rows=rows)
    checks = result["row_checks"]
    assert checks["matched_moment_flag"] == [[4, 0]]
    assert checks["verified_flag"] == [4]
    assert checks["has_notes_flag"] == [[0, 1]]
    assert checks["probe_witness_class"] == [1]
    assert not result["all_agree"]
    # the recount itself ignores the flags
    assert result["values"]["matched_moments/total"] == 5


def test_outcome_fields_are_checked_against_their_class(tmp_path):
    rows = fixture_rows()
    rows[1]["witnesses"][0]["first_n_positions_play"] = 2  # edge class, play cells
    rows[3]["witnesses"][1]["first_status"] = SAME  # class none, status not null
    del rows[0]["moments"][1]["next_action"]["n_positions_play"]  # field absent
    rows[1]["moments"][1]["next_action"]["status"] = SAME  # status differs, statuses equal
    rows[3]["moments"][1]["next_action"]["n_positions_play"] = 1  # edge class, play cell
    checks = run(tmp_path, rows=rows)["row_checks"]
    assert checks["witness_outcome_fields"] == [[1, 0], [3, 1]]
    assert checks["next_action_outcome_fields"] == [[0, 1], [1, 1], [3, 1]]


def test_outcome_fields_of_branches_that_did_not_run_are_null(tmp_path):
    """An engine-error witness and a not-run next action carry null fields, as verify.py
    writes them; non-null fields there, or an unknown class, are bad."""
    rows = fixture_rows()
    rows[1]["witnesses"][0].update(first_class="engine error", last_class="engine error",
                                   first_status=None, first_n_positions_play=None,
                                   first_n_positions=None, first_step=None, shown=False)
    rows[0]["moments"][1]["next_action"].update(
        {"class": "not run: replay mismatch", "status": None, "n_positions_play": None,
         "n_positions": None})
    checks = run(tmp_path, rows=rows)["row_checks"]
    assert checks["witness_outcome_fields"] == []
    assert checks["next_action_outcome_fields"] == []
    bad = recount.outcome_fields_bad
    keys = ("status", "n_positions_play", "n_positions")
    assert bad("engine error", {"status": SAME, "n_positions_play": 0}, *keys)
    assert bad("not run: replay mismatch", {"status": None, "n_positions_play": 0}, *keys)
    assert bad("some new class", {"status": SAME, "n_positions_play": 0}, *keys)
    assert not bad("engine error", {"status": None, "n_positions_play": None}, *keys)


def test_rows_must_match_the_pair_list(tmp_path):
    rows = fixture_rows()
    rows[2]["moments"][1]["s"] = 99
    assert run(tmp_path, rows=rows)["row_checks"]["rows_match_pair_list"] == [2]


# --------------------------------------------------------------------------------------------
# D13 on a fixture with shared steps


def step_rows() -> list[dict]:
    """Pairs that share steps (hand-counted values in ``test_d13_counts_on_shared_steps``)."""
    e1, e2, e4 = ["a", "b", 0], ["c", "d", 0], ["o", "p", -1]
    return [
        # step (a,4) is in pairs 0 and 1: edge in one, 6 play-area cells in the other, and
        # notes in context in pair 0 only (inconsistent has_notes)
        # extra: (a,4) measured, k 2 = window 2; (c,7) measured, k 4 > window 2; (d,3) used
        # the window (not measured); (o,2) and (p,2) measured, k = window; (p,5) not asked
        row(0, G50T, e1, [moment("a", "cfg-x", s=4, next_class=EDGE, lengths=[50]),
                          moment("b", "cfg-y", s=9, matched=False)]),
        row(1, G50T, e1, [moment("a", "cfg-x", s=4, next_class="elsewhere", next_play=6,
                                 lengths=[10]),
                          moment("c", "cfg-y", s=7, next_class="game status differs",
                                 next_status=[[NF, 1], [GO, 1]], k=4)],
            found_by="proposed sequence",
            witnesses=[wit(0, "none"), wit(1, "elsewhere", 4, n_steps=2, first_step=1)]),
        # step (c,7) again: no difference here, but it ended the game in pair 1
        row(2, G50T, e2, [moment("c", "cfg-y", s=7, next_class="none", k=4),
                          moment("d", "cfg-x", s=3, next_class=EDGE, lengths=[45],
                                 k_source="window", k_reason="not measured")],
            wclass=EDGE),
        # not verified (not shown): its matched moment and witness must not count
        row(3, G50T, e2, [moment("e", "cfg-x", s=2, next_class="elsewhere", next_play=9),
                          moment("d", "cfg-x", s=11, matched=False)],
            shown=False, wclass="elsewhere", wplay=20),
        # other game: (p,2)'s statuses differ in levels only (both GAME_OVER)
        row(4, OTHER, e4, [moment("o", "cfg-x", s=2, next_class="none", k=1,
                                  window_steps=1),
                           moment("p", "cfg-z", s=2, next_class="game status differs",
                                  next_status=[[GO, 0], [GO, 1]], lengths=[80])],
            wclass="game status differs", wplay=2, wstatus=[[NF, 0], [GO, 0]]),
        # (o,2) again; (p,5) has no line s+1
        row(5, OTHER, e4, [moment("o", "cfg-x", s=2, next_class="none", k=1,
                                  window_steps=1),
                           moment("p", "cfg-z", s=5, label=None, k_source="window",
                                  k_reason="no line s+1")], wclass=EDGE),
    ]


def test_d13_counts_on_shared_steps(tmp_path):
    rows = step_rows()
    result = run(tmp_path, summary={}, rows=rows, pairs_from=rows)
    v = result["values"]
    # matched steps of verified pairs 0, 1, 2, 4, 5:
    # G50T (a,4) x, (c,7) y, (d,3) x; OTHER (o,2) x, (p,2) z, (p,5) z
    assert v["matched_steps/total"] == 6
    assert v[f"matched_steps/per_game/{G50T}"] == 3 and v[f"matched_steps/per_game/{OTHER}"] == 3
    assert {k: v[f"matched_steps/per_config/{k}"] for k in v["keys/matched_steps/per_config"]} \
        == {"cfg-x": 3, "cfg-y": 1, "cfg-z": 2}
    assert (v["matched_steps/g50t"], v["matched_steps/other_games"]) == (3, 3)
    # runs a, c, d (G50T) and o, p (OTHER)
    assert v["runs_with_matched_step/total"] == 5
    assert (v["runs_with_matched_step/g50t"], v["runs_with_matched_step/other_games"]) == (3, 2)
    assert {k: v[f"runs_with_matched_step/per_config/{k}"]
            for k in v["keys/runs_with_matched_step/per_config"]} \
        == {"cfg-x": 3, "cfg-y": 1, "cfg-z": 1}
    # notes: (a,4) has notes in pair 0 only, so it is inconsistent and does not count in
    # has_notes (every occurrence must have notes, as in verify.py); (d,3) and (p,2) have notes
    notes = {f: v[f"notes_at_matched_steps/g50t/{f}"] for f in recount.NOTES_STEP_FIELDS}
    assert notes == {"steps": 3, "has_notes": 1, "inconsistent": 1}
    notes = {f: v[f"notes_at_matched_steps/other_games/{f}"] for f in recount.NOTES_STEP_FIELDS}
    assert notes == {"steps": 3, "has_notes": 1, "inconsistent": 0}
    # next actions: (a,4) play area (edge in the other pair, so not edge-only); (c,7) ends the
    # game in one pair, none in the other; (d,3) edge only; (o,2) no difference in either
    # pair; (p,2) differs in levels only, both GAME_OVER: none of the four; (p,5) not asked
    na = {f: v[f"next_action_at_matched_steps/per_game/{G50T}/{f}"]
          for f in recount.NEXT_STEP_FIELDS}
    assert na == {"steps": 3, "with_next_action": 3, "play_area": 1, "ends_game_one_state": 1,
                  "edge_cell_only": 1, "no_difference": 0}
    na = {f: v[f"next_action_at_matched_steps/other_games/{f}"]
          for f in recount.NEXT_STEP_FIELDS}
    assert na == {"steps": 3, "with_next_action": 2, "play_area": 0, "ends_game_one_state": 0,
                  "edge_cell_only": 0, "no_difference": 1}
    # episodes: e1 via pair 1's second witness; e2 no (pair 3's 20 cells are not verified);
    # e4 via pair 4 (a status difference with 2 play-area cells)
    assert v["episodes_play_area/total"] == 2
    assert v[f"episodes_play_area/per_game/{G50T}"] == 1
    assert (v["episodes_play_area/g50t"], v["episodes_play_area/other_games"]) == (1, 1)
    assert "keys/episodes_play_area/per_config" not in v
    # the rows' own flags agree with their primitives
    assert result["row_checks_failed"] == []
    # an empty summary has none of this
    assert result["n_agree"] == 0 and result["n_missing"] == result["n_values"]


EXTRA_STEP_ROWS = {
    # (a,4): play area via pair 1's second witness (pair 0's witness has 0 cells), k = window;
    # (c,7): play area via pair 1 (pair 2's witness is edge), k 4 against window 2;
    # (d,3): pair 2 only, edge witness, not measured
    G50T: {"steps": 3, "witness_play_area": 2, "measured": 2, "measured_equals_window": 1},
    # (o,2), (p,2): pair 4's status witness with 2 play-area cells, k = window;
    # (p,5): pair 5 only, edge witness, not measured (no line s+1)
    OTHER: {"steps": 3, "witness_play_area": 2, "measured": 2, "measured_equals_window": 2},
}
N_EXTRA_VALUES = 1 + 4 * len(recount.EXTRA_STEP_FIELDS)  # the keys, 2 games, g50t, other


def extra_of(result: dict) -> list[dict]:
    return [c for c in result["comparison"] if "matched_steps_extra" in c["value"]]


def test_matched_steps_extra_on_shared_steps(tmp_path):
    rows = step_rows()
    assert recount.matched_steps_extra(rows) == {
        "per_game": EXTRA_STEP_ROWS, "g50t": EXTRA_STEP_ROWS[G50T],
        "other_games": EXTRA_STEP_ROWS[OTHER]}
    result = run(tmp_path, summary={}, rows=rows, pairs_from=rows)
    v = result["values"]
    for g, side in ((G50T, "g50t"), (OTHER, "other_games")):
        for f, n in EXTRA_STEP_ROWS[g].items():
            assert v[f"matched_steps_extra/per_game/{g}/{f}"] == n
            assert v[f"matched_steps_extra/{side}/{f}"] == n
    assert v["keys/matched_steps_extra/per_game"] == sorted([G50T, OTHER])
    assert result["row_checks"]["extra_per_step"] == []
    # a summary holding the hand-counted section agrees on every extra value
    s = {"matched_steps_extra": {"per_game": EXTRA_STEP_ROWS, "g50t": EXTRA_STEP_ROWS[G50T],
                                 "other_games": EXTRA_STEP_ROWS[OTHER]}}
    extra = extra_of(run(tmp_path / "b", summary=s, rows=rows, pairs_from=rows))
    assert len(extra) == N_EXTRA_VALUES and all(c["result"] == "agree" for c in extra)


def test_matched_steps_extra_needs_every_occurrence(tmp_path):
    rows = step_rows()
    # (a,4) used the window in pair 1 only: no longer measured; (c,7)'s window is 4 in pair 2
    # only, so its k equals the window there but not in pair 1. The row check flags both.
    rows[1]["moments"][0]["notes"]["k_source"] = "window"
    rows[2]["moments"][0]["window_steps"] = 4
    result = run(tmp_path, summary={}, rows=rows, pairs_from=rows)
    v = result["values"]
    assert {f: v[f"matched_steps_extra/g50t/{f}"] for f in recount.EXTRA_STEP_FIELDS} == {
        "steps": 3, "witness_play_area": 2, "measured": 1, "measured_equals_window": 0}
    assert result["row_checks"]["extra_per_step"] == [[G50T, "a", 4], [G50T, "c", 7]]
    assert not result["all_agree"]


def test_matched_steps_extra_counts_shown_witnesses_of_verified_pairs_only():
    rows = step_rows()
    # pair 3 is not verified: its 20-cell witness and its step (e,2) count nowhere
    assert recount.matched_steps_extra(rows)["g50t"]["steps"] == 3
    # pair 1's play-area witness becomes one with no difference (not shown), even with a
    # positive play-area count: no G50T step has a shown play-area witness any more
    rows[1]["witnesses"][1] = wit(1, "none")
    rows[1]["witnesses"][1]["first_n_positions_play"] = 5
    assert recount.matched_steps_extra(rows)["g50t"]["witness_play_area"] == 0
    # pair 2 gets a second, shown witness with 3 play-area cells: (c,7) and (d,3) count
    rows[2]["witnesses"].append(wit(1, "elsewhere", 3))
    assert recount.matched_steps_extra(rows)["g50t"]["witness_play_area"] == 2
    # a measured step with no integer k is not equal to its window
    for r in (0, 1):
        rows[r]["moments"][0]["notes"]["k"] = None
    assert recount.matched_steps_extra(rows)["g50t"]["measured"] == 2
    assert recount.matched_steps_extra(rows)["g50t"]["measured_equals_window"] == 0


def test_a_summary_without_matched_steps_extra_reports_it_missing(tmp_path):
    s = expected_summary()
    del s["matched_steps_extra"]
    result = run(tmp_path, s)
    extra = extra_of(result)
    assert len(extra) == N_EXTRA_VALUES
    assert all(c["result"] == "missing in summary" for c in extra)
    assert result["n_missing"] == len(extra) and result["n_disagree"] == 0
    assert not result["all_agree"]
    # an empty section is never agreement
    s["matched_steps_extra"] = {"per_game": {}, "g50t": {}, "other_games": {}}
    cmp = by_value(run(tmp_path / "b", s))
    assert cmp["keys/matched_steps_extra/per_game"]["result"] == "disagree"
    assert cmp["matched_steps_extra/g50t/steps"]["result"] == "missing in summary"
    # one wrong value is one disagreement
    s = expected_summary()
    s["matched_steps_extra"]["g50t"]["measured_equals_window"] = 2
    bad = [c["value"] for c in run(tmp_path / "c", s)["comparison"] if c["result"] != "agree"]
    assert bad == ["matched_steps_extra/g50t/measured_equals_window"]


def test_next_action_label_must_be_the_same_at_every_occurrence(tmp_path):
    rows = step_rows()
    rows[1]["moments"][0]["next_action"]["label"] = "ACTION2"
    checks = run(tmp_path, summary={}, rows=rows, pairs_from=rows)["row_checks"]
    assert checks["next_action_label_per_step"] == [[G50T, "a", 4]]


def test_ends_game_one_state():
    assert recount.ends_game_one_state([[NF, 0], [GO, 0]])
    assert recount.ends_game_one_state([["GameState.GAME_OVER", 2], ["WIN", 3]])
    assert not recount.ends_game_one_state([[GO, 0], [GO, 1]])
    assert not recount.ends_game_one_state([[NF, 0], ["WIN", 1]])
    assert not recount.ends_game_one_state(None)


def test_cli_writes_recount_json(tmp_path, monkeypatch, capsys):
    raw = tmp_path / "raw"
    write_cache(raw)
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(raw))
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.json").write_text(json.dumps(expected_summary()), encoding="utf-8")
    rows_path = tmp_path / "per_pair.jsonl"
    rows_path.write_text("".join(json.dumps(r) + "\n" for r in fixture_rows()),
                         encoding="utf-8")
    pairs_path = tmp_path / "pairs.json"
    pairs_path.write_text(json.dumps(pair_list(fixture_rows())), encoding="utf-8")
    argv = ["--run", str(run_dir), "--rows", str(rows_path), "--pairs", str(pairs_path)]
    assert recount.main(argv) == 0
    out = json.loads((run_dir / "recount.json").read_text(encoding="utf-8"))
    assert out["format"] == recount.FORMAT and out["all_agree"] is True
    assert out["n_values"] == len(out["comparison"]) and out["n_disagree"] == 0
    assert "0 disagree" in capsys.readouterr().out
    # a disagreement makes the exit status 1
    s = copy.deepcopy(expected_summary())
    s["matched_moments"]["total"] = 6
    (run_dir / "summary.json").write_text(json.dumps(s), encoding="utf-8")
    assert recount.main(argv) == 1

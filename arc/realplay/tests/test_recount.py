"""Tests for arc/realplay/recount.py on small synthetic rows (no cache, no engine)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from arc.realplay import recount

G50T = "g50t-0000"
OTHER = "aa11-1111"


def moment(guid: str, config: str, harness: str = "standard", s: int = 5, *,
           matched: bool = True, lost: bool = True, exact: bool = True,
           next_class: str | None = "none", label: str | None = "ACTION1",
           lengths=(), k_source: str = "measured", k_reason: str = "measured") -> dict:
    m = {"guid": guid, "config": config, "harness": harness, "s": s, "in_cache": True,
         "matched": matched, "lost": lost,
         "replay": {"exact": exact}}
    mm = harness == "standard" and matched and lost
    m["matched_moment"] = mm
    if mm:
        m["next_action"] = ({"label": label, "class": next_class} if label is not None
                            else {"label": None, "class": "not asked"})
        m["notes"] = {"k_source": k_source, "k_reason": k_reason, "n_replies": len(lengths),
                      "notes_lengths": list(lengths),
                      "has_notes": max(lengths, default=0) >= 40}
    else:
        m["next_action"] = None
        m["notes"] = None
    return m


def row(pair: int, game: str, episode: list, moments: list, *, found_by: str = "probes",
        shown: bool = True, wclass: str = "elsewhere", witnesses=None) -> dict:
    counted = any(m["matched_moment"] for m in moments)
    if witnesses is None:
        witnesses = [{"witness": 0, "n_steps": 1, "shown": shown, "first_step": 0,
                      "first_class": wclass, "last_class": wclass}]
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
                          moment("g2", "cfg-a", next_class="elsewhere", lengths=[10])]),
        row(1, G50T, e1, [moment("g1", "cfg-a-provider-adapter", "provider adapter", s=6),
                          moment("g2", "cfg-a", s=6, next_class="game status differs",
                                 lengths=[39, 120])], wclass="edge rows only, one cell"),
        row(2, G50T, e2, [moment("g1", "cfg-a-provider-adapter", "provider adapter"),
                          moment("g3", "cfg-b", label=None, k_source="window",
                                 k_reason="no line s+1")]),
        # other game: a std-std pair (two matched moments), one unmatched, one not cached
        row(3, OTHER, e3, [moment("o1", "cfg-b", lengths=[40, 60, 200]),
                           moment("o2", "cfg-a", next_class="edge rows only, one cell")],
            found_by="proposed sequence",
            witnesses=[{"witness": 0, "n_steps": 3, "shown": True, "first_step": 2,
                        "first_class": "elsewhere", "last_class": "elsewhere"},
                       {"witness": 1, "n_steps": 2, "shown": False, "first_step": None,
                        "first_class": "none", "last_class": "none"}]),
        row(4, OTHER, e3, [moment("o1", "cfg-b", matched=False),
                           moment("o2", "cfg-a", matched=False)], shown=True),
        missing_row(5, OTHER, ["o3", "o4", 2]),
    ]


def pair_list(rows: list[dict]) -> dict:
    pairs = [{"pair": r["pair"], "game_id": r["game_id"], "found_by": r["found_by"],
              "episode": r["episode"],
              "moments": [{k: m[k] for k in ("guid", "s", "config", "harness")}
                          for m in r["moments"]]} for r in rows]
    return {"format": "realplay-pairs-v1", "n_pairs": len(pairs), "pairs": pairs}


def write_sessions(root: Path) -> Path:
    sess = root / "arc_public" / "sessions"
    sess.mkdir(parents=True)
    for guid, config, score in (("g1", "cfg-a-provider-adapter", 87.5), ("g2", "cfg-a", 0),
                                ("g3", "cfg-b", 3)):
        rec = {"config": config, "score": -1,
               "environments": [{"score": -2, "runs": [{"guid": guid, "score": score}]}]}
        (sess / f"{guid}.json").write_text(json.dumps(rec), encoding="utf-8")
    return sess


def expected_summary() -> dict:
    """What a correct summary.json would say for ``fixture_rows`` (hand-counted)."""
    pg = {G50T: {"listed": 3, "in_cache": 3, "replayed_exactly": 3, "counted": 3, "shown": 3,
                 "verified": 3},
          OTHER: {"listed": 3, "in_cache": 2, "replayed_exactly": 2, "counted": 1, "shown": 2,
                  "verified": 1}}
    return {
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
            OTHER: {"none": 1, "edge rows only, one cell": 1}},
        "witness_classes": {
            "probes": {G50T: {"elsewhere": 2, "edge rows only, one cell": 1},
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
            "n_recordings": 3, "rows_per_harness": {"standard": 2, "provider_adapter": 1},
            "configs_with_both_harnesses": ["cfg-a"],
            "rows": [{"guid": "g1", "config": "cfg-a-provider-adapter", "base_config": "cfg-a",
                      "harness": "provider_adapter", "score": 87.5},
                     {"guid": "g2", "config": "cfg-a", "base_config": "cfg-a",
                      "harness": "standard", "score": 0},
                     {"guid": "g3", "config": "cfg-b", "base_config": "cfg-b",
                      "harness": "standard", "score": 3}]},
    }


def run(tmp_path: Path, summary: dict | None = None, rows: list[dict] | None = None) -> dict:
    rows = fixture_rows() if rows is None else rows
    sess = write_sessions(tmp_path)
    return recount.run_recount(rows, pair_list(fixture_rows()),
                               expected_summary() if summary is None else summary, sess)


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
    assert v["derived/g50t_scores/cfg-a/provider_adapter"] == 87.5
    assert v["derived/g50t_scores/cfg-b/standard"] == 3


def test_score_is_read_from_the_run_field_not_the_top_level(tmp_path):
    v = run(tmp_path)["values"]
    assert v["derived/g50t_scores/cfg-a/standard"] == 0  # top-level -1, environment -2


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
    result = run(tmp_path, s)
    bad = sorted(c["value"] for c in result["comparison"] if c["result"] == "disagree")
    assert bad == sorted([
        f"matched_moments/per_game/{G50T}",
        f"next_action_classes/{G50T}",
        f"derived/next_action/elsewhere_plus_status_differs/{G50T}",
        "derived/next_action/elsewhere_plus_status_differs/total",
        f"derived/next_action/with_recorded_next_action/{G50T}",
        "derived/next_action/with_recorded_next_action/total",
        "derived/g50t_scores/cfg-a/provider_adapter",
    ])
    assert result["n_disagree"] == 7 and not result["all_agree"]


def test_missing_and_extra_summary_entries_are_reported(tmp_path):
    s = expected_summary()
    del s["episodes"]["n_games_listed"]
    s["pairs"]["per_game"]["zz99-9999"] = s["pairs"]["per_game"][OTHER]
    s["g50t_scores"]["rows"].append({"guid": "g9", "config": "cfg-c", "harness": "standard",
                                     "base_config": "cfg-c", "score": 1})
    result = run(tmp_path, s)
    cmp = by_value(result)
    assert cmp["episodes/n_games_listed"]["result"] == "missing"
    assert cmp["keys/pairs/per_game"]["result"] == "disagree"
    assert result["g50t_summary_rows_not_recounted"] == [
        {"guid": "g9", "config": "cfg-c", "harness": "standard"}]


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


def test_rows_must_match_the_pair_list(tmp_path):
    rows = fixture_rows()
    rows[2]["moments"][1]["s"] = 99
    assert run(tmp_path, rows=rows)["row_checks"]["rows_match_pair_list"] == [2]


def test_cli_writes_recount_json(tmp_path, monkeypatch, capsys):
    raw = tmp_path / "raw"
    write_sessions(raw)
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

"""Tests of arc/realplay/source_counts.py on a synthetic source directory of the five files."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from arc.realplay import source_counts as sc

CAT = sc.CAT
OTHER = "some looser window"


def write(src: Path, key: str, data: dict) -> Path:
    path = src / Path(sc.FILES[key]).name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def make_source(src: Path) -> dict[str, Path]:
    code = {"commit": "abc1234", "dirty": False}
    paths = {}
    paths["kinds"] = write(src, "kinds", {"code": code, "run_utc": "2026-11-01T00:00:00Z",
                                          "selected_episodes_with_difference": {
        CAT: {"g50t-5849a774": {"either": 5, "by_probes": 4}, "total": {"either": 5}},
        OTHER: {"g50t-5849a774": {"either": 99}}}})
    paths["window"] = write(src, "window", {"code": code, "totals": {
        CAT: {"group_pairs": 10, "episodes": 7, "distinctions": 3, "distinction_episodes": 2,
              "games_with_distinctions": ["g50t"], "distinction_runs": 4,
              "distinction_run_pairs": 2, "extra_field": "dropped"},
        OTHER: {"group_pairs": 999}}})
    paths["decisions"] = write(src, "decisions", {"categories": {CAT: {"games": {
        "g50t-5849a774": {"pairs": 2, "lost_moments": 4, "lost_moments_with_notes_in_window": 1,
                          "lost_moments_by_config": {"c1": 4}, "unrelated": 7},
        "bp35-0a0ad940": {"pairs": 1}}}, OTHER: {"games": {}}}})
    paths["run_windows"] = write(src, "run_windows", {
        "configs": {"c1": {"fit": True, "runs": 2, "moments": 10, "moments_fitting": 9,
                           "window_frames": {"median": 7}, "window_steps": {"median": 2},
                           "noise": 1},
                    "c2": {"fit": False, "runs": 1}},
        "runs": [
            {"game_id": "g50t-5849a774", "harness": "standard", "config": "c1",
             "file": "r/g50t/aaaa.ndjson", "steps": 30, "window_frames": {"median": 7},
             "window_steps": {"median": 1}, "noise": 2},
            {"game_id": "g50t-5849a774", "harness": "provider adapter", "config": "c3",
             "file": "r/g50t/bbbb.ndjson"},
            {"game_id": "bp35-0a0ad940", "harness": "standard", "config": "c1",
             "file": "r/bp35/cccc.ndjson"}]})
    paths["cells"] = write(src, "cells", {
        "witness": {"g50t": {"elsewhere": 2}},
        "matched_moment_next_action": {"g50t": {"elsewhere": 4}}})
    return paths


@pytest.mark.parametrize("name,expected", [("g50t-5849a774", "g50t"), ("total", "total"),
                                           ("bp35-0a0ad940-extra", "bp35"), ("sb26", "sb26")])
def test_short(name, expected):
    assert sc.short(name) == expected


def test_build_picks_the_category_and_fields(tmp_path):
    paths = make_source(tmp_path)
    out = sc.build(tmp_path)
    assert out["format"] == "realplay-source-counts-v1" and out["category"] == CAT

    eps = out["episodes_with_difference_by_game"]["values"]
    assert eps == {"g50t": {"either": 5, "by_probes": 4}, "total": {"either": 5}}

    tot = out["window_totals"]["values"]
    assert tot["group_pairs"] == 10 and tot["games_with_distinctions"] == ["g50t"]
    assert "extra_field" not in tot

    mm = out["matched_moments_by_game"]["values"]
    assert set(mm) == {"g50t", "bp35"}
    assert mm["g50t"]["pairs"] == 2 and mm["g50t"]["lost_moments_by_config"] == {"c1": 4}
    assert "unrelated" not in mm["g50t"]
    assert mm["bp35"]["lost_moments"] is None  # missing fields become None, not dropped

    ctx = out["context_by_config"]["values"]
    assert set(ctx) == {"c1"}  # c2 has no fit
    assert ctx["c1"] == {"runs": 2, "moments": 10, "moments_fitting": 9,
                         "window_frames": {"median": 7}, "window_steps": {"median": 2}}

    runs = out["context_g50t_standard_runs"]["values"]
    assert runs == [{"config": "c1", "file": "r/g50t/aaaa.ndjson", "steps": 30,
                     "window_frames": {"median": 7}, "window_steps": {"median": 1}}]

    assert out["witness_classes"]["values"] == {"g50t": {"elsewhere": 2}}
    assert out["next_action_classes"]["values"] == {"g50t": {"elsewhere": 4}}

    info = out["sources"]
    assert info["kinds"] == {"file": sc.FILES["kinds"],
                             "sha256": hashlib.sha256(paths["kinds"].read_bytes()).hexdigest(),
                             "commit": "abc1234", "dirty": False,
                             "run_utc": "2026-11-01T00:00:00Z"}
    assert info["decisions"]["commit"] is None and info["decisions"]["run_utc"] is None


def test_build_needs_all_five_files(tmp_path):
    paths = make_source(tmp_path)
    paths["cells"].unlink()
    with pytest.raises(FileNotFoundError):
        sc.build(tmp_path)


def test_main_writes_json(tmp_path, monkeypatch):
    make_source(tmp_path)
    out = tmp_path / "out.json"
    monkeypatch.setattr("sys.argv", ["source_counts.py", "--source-dir", str(tmp_path),
                                     "--out", str(out)])
    sc.main()
    text = out.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert json.loads(text) == sc.build(tmp_path)

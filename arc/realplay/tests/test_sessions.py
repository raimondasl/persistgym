"""Tests for the D12 G50T session scores (``arc/realplay/sessions.py``)."""

from __future__ import annotations

import json
import os

import pytest

from arc.realplay import sessions as RS
from arc.realplay.io import recordings_dir, sessions_dir

GAME = RS.G50T


def record(guid, config, score=12.5, state="GAME_OVER", level_actions=(390, 0),
           baselines=(78, 175), levels_completed=0, tag_config=None, env_id=GAME):
    level_actions, baselines = list(level_actions), list(baselines)
    tag = config if tag_config is None else tag_config
    return {
        "tags": ["runner_benchmark_agent", f"config_{tag}", "agent"],
        "score": score, "config": config, "model": "m",
        "open_at": "2026-09-16T05:20:38.225703Z", "last_update": "2026-09-16T05:52:56.701833Z",
        "environments": [{
            "id": env_id, "score": score, "level_count": len(baselines),
            "runs": [{"guid": guid, "score": score, "levels_completed": levels_completed,
                      "actions": sum(level_actions), "resets": 0, "state": state,
                      "level_scores": [0.0] * len(baselines),
                      "level_actions": level_actions, "level_baseline_actions": baselines}],
        }],
    }


def write_cache(root, sessions: dict[str, dict | str | None]):
    """A fake cache: one empty recording per guid and its session record (None = missing)."""
    rec = root / "arc_public" / "recordings" / GAME
    ses = root / "arc_public" / "sessions"
    rec.mkdir(parents=True)
    ses.mkdir(parents=True)
    for guid, body in sessions.items():
        (rec / f"{guid}.ndjson").write_text("", encoding="utf-8")
        if body is None:
            continue
        text = body if isinstance(body, str) else json.dumps(body)
        (ses / f"{guid}.json").write_text(text, encoding="utf-8")


def test_harness_and_base_config():
    assert RS.harness_of("openai-gpt-6-astra-low") == RS.STANDARD
    assert RS.harness_of("openai-gpt-6-astra-low-provider-adapter") == RS.PROVIDER_ADAPTER
    assert RS.base_config("openai-gpt-6-astra-low-provider-adapter") == "openai-gpt-6-astra-low"


def test_score_row_copies_the_fields():
    row = RS.score_row(record("g1", "cfg-a-high", score=33.3), "g1")
    assert row["harness"] == RS.STANDARD
    assert row["score_field"] == "environments[0].runs[0].score"
    assert row["score"] == 33.3
    assert row["score_fields"] == {"score": 33.3, "environments[0].score": 33.3,
                                   "environments[0].runs[0].score": 33.3}
    assert row["score_fields_agree"] and row["config_tag_agrees"]
    assert row["level_scores"] == [0.0, 0.0]
    assert row["inferred_ending"] == "ACTION_BUDGET"
    json.dumps(row)


def test_score_row_flags_disagreements_and_rejects_wrong_guid():
    rec = record("g1", "cfg-a-high", tag_config="cfg-b-high")
    rec["score"] = 99.0
    row = RS.score_row(rec, "g1")
    assert not row["config_tag_agrees"]
    assert not row["score_fields_agree"]
    assert row["score"] == 12.5  # the run's field, never the top-level one
    with pytest.raises(ValueError, match="guid"):
        RS.score_row(rec, "other")
    with pytest.raises(ValueError, match="environment"):
        RS.score_row(record("g1", "c", env_id="ls20-xxxx"), "g1")


def test_g50t_scores_on_a_synthetic_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(tmp_path))
    write_cache(tmp_path, {
        "a": record("a", "cfg-x-low"),
        "b": record("b", "cfg-x-low-provider-adapter", score=100.0, state="WIN",
                    level_actions=(20, 30), levels_completed=2),
        "c": record("c", "cfg-y-high"),
        "d": None,
        "e": "{not json",
        "f": record("someone-else", "cfg-z-high"),
    })
    table = RS.g50t_scores()
    json.dumps(table)
    assert table["n_recordings"] == 6 and table["n_rows"] == 3
    assert table["rows_per_harness"] == {RS.STANDARD: 2, RS.PROVIDER_ADAPTER: 1}
    assert table["configs_with_both_harnesses"] == ["cfg-x-low"]
    # Sorted by (base_config, harness, guid): "provider_adapter" sorts before "standard".
    assert [r["guid"] for r in table["rows"]] == ["b", "a", "c"]
    reasons = {s["guid"]: s["reason"] for s in table["skipped"]}
    assert set(reasons) == {"d", "e", "f"}
    assert reasons["d"] == "session record not in cache"
    assert reasons["e"].startswith("session record is not JSON")
    assert "guid" in reasons["f"]


def test_g50t_scores_with_no_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(tmp_path))
    table = RS.g50t_scores()
    assert table["n_recordings"] == 0 and table["rows"] == [] and table["skipped"] == []


def _real_cache_present() -> bool:
    return bool(os.environ.get("PERSISTGYM_RAW_DIR")) and (recordings_dir() / GAME).is_dir()


@pytest.mark.skipif(not _real_cache_present(), reason="PERSISTGYM_RAW_DIR unset or no G50T cache")
def test_g50t_scores_on_the_real_cache():
    table = RS.g50t_scores()
    json.dumps(table)
    guids = RS.g50t_guids()
    assert table["n_recordings"] == len(guids) > 0
    for row in table["rows"]:
        assert (sessions_dir() / f"{row['guid']}.json").exists()
        assert row["game_id"] == GAME
        assert row["config_tag_agrees"]
        assert row["score_fields_agree"]
        assert row["score"] is not None and 0 <= row["score"] <= 100
        assert row["harness"] == RS.harness_of(row["config"])
    for config in table["configs_with_both_harnesses"]:
        harnesses = {r["harness"] for r in table["rows"] if r["base_config"] == config}
        assert harnesses == {RS.STANDARD, RS.PROVIDER_ADAPTER}

"""D12: the G50T session scores, read from the cached session records (``arc/realplay/SPEC.md``).

**D12. G50T scores.** For every G50T recording in the cache
(``arc_public/recordings/g50t-5849a774/<guid>.ndjson``) read the session record
``arc_public/sessions/<guid>.json`` with ``arc/public/sessions.py`` (``parse_session``) and report
its guid, configuration, harness and score fields, and what the record's score field is. No new
score is computed here: every number is copied from the record.

What the score field is (this repository's reading, not a new computation):

- The record has three fields named ``score``: the top level (``score``), the environment
  (``environments[0].score``) and the run (``environments[0].runs[0].score``). ``parse_session``
  reads the run's, ``environments[0].runs[0].score``, so that is the primary field here. The other
  two are reported beside it, with a flag that says whether all three agree.
- It is the per-game RHAE score on a 0-100 scale (``docs/background.md`` §1 "Scoring" and §4
  "Score = per-game RHAE"): a cleared level scores min((baseline / actions)^2 x 100, 115), an
  uncleared level 0, and the game score is the mean weighted by the 1-indexed level number,
  capped at the weighted share of cleared levels x 100. The per-level values are the record's
  ``level_scores`` (0-115 each), copied as they are.

Choices where the spec leaves room (reported to the caller):

- **D12-a, harness.** Taken from the config tag as ``arc/public/sessions.py::config_matches``
  reads it: a config ending in ``-provider-adapter`` is the Provider Adapter
  (``"provider_adapter"``), any other is the Standard harness (``"standard"``), the same words the
  pair list uses. The record's ``config`` field is used. Its ``tags`` entry ``config_<name>`` is
  checked against it, and a disagreement is reported (``config_tag_agrees``), never resolved.
- **D12-b, "both harnesses".** A configuration has both harnesses cached when, for its base name
  (the config with ``-provider-adapter`` removed), the cache holds a G50T recording with a
  Standard session record and one with a Provider Adapter session record. A recording whose
  session record is missing or does not parse is listed in ``skipped`` with the reason and is
  not counted for either harness.
- **D12-c, which recordings.** The G50T recordings are the ``*.ndjson`` files in the
  ``g50t-5849a774`` cache folder. The recordings themselves are not opened (only their names
  give the guids). A session record whose run guid or environment id differs from the
  recording's is reported in ``skipped``.

Nothing here touches the network or the game engine, and nothing is written.
"""

from __future__ import annotations

import json
from pathlib import Path

from arc.public.sessions import parse_session
from arc.realplay.io import recordings_dir, sessions_dir

G50T = "g50t-5849a774"
PA_SUFFIX = "-provider-adapter"
STANDARD = "standard"
PROVIDER_ADAPTER = "provider_adapter"
PRIMARY_SCORE_FIELD = "environments[0].runs[0].score"
SCORE_MEANING = (
    "per-game RHAE score, 0-100 (docs/background.md §1 'Scoring', §4 'Score = per-game RHAE'): "
    "cleared level = min((baseline/actions)^2 x 100, 115), uncleared = 0; game score = mean "
    "weighted by 1-indexed level number, capped at the weighted share of cleared levels x 100; "
    "copied from the record, not recomputed"
)
LEVEL_SCORES_MEANING = "per-level RHAE, 0-115 each, one per level (field level_scores)"


def harness_of(config: str) -> str:
    """D12-a: the harness named by a config tag."""
    return PROVIDER_ADAPTER if config.endswith(PA_SUFFIX) else STANDARD


def base_config(config: str) -> str:
    """The configuration without its harness suffix (D12-b)."""
    return config.removesuffix(PA_SUFFIX)


def _tag_config(session: dict) -> str | None:
    for tag in session.get("tags") or []:
        if isinstance(tag, str) and tag.startswith("config_"):
            return tag.removeprefix("config_")
    return None


def score_row(session: dict, guid: str, game_id: str = G50T) -> dict:
    """One D12 row from a parsed session record. Raises ValueError if it does not fit."""
    run = parse_session(session)
    if run.guid != guid:
        raise ValueError(f"session run guid {run.guid!r} != recording guid {guid!r}")
    if run.game_id != game_id:
        raise ValueError(f"session environment {run.game_id!r} != {game_id!r}")
    env = session["environments"][0]
    raw_run = env["runs"][0]
    fields = {
        "score": session.get("score"),
        "environments[0].score": env.get("score"),
        PRIMARY_SCORE_FIELD: raw_run.get("score"),
    }
    present = [v for v in fields.values() if v is not None]
    tag = _tag_config(session)
    return {
        "guid": guid,
        "game_id": run.game_id,
        "config": run.config,
        "base_config": base_config(run.config),
        "harness": harness_of(run.config),
        "config_tag": tag,
        "config_tag_agrees": tag == run.config,
        "model": run.model,
        "score_field": PRIMARY_SCORE_FIELD,
        "score": run.score,
        "score_fields": fields,
        "score_fields_agree": len(present) == 3 and len(set(present)) == 1,
        "score_meaning": SCORE_MEANING,
        "level_scores": raw_run.get("level_scores"),
        "level_scores_meaning": LEVEL_SCORES_MEANING,
        "state": run.state,
        "levels_completed": run.levels_completed,
        "level_count": run.level_count,
        "total_actions": run.total_actions,
        "inferred_ending": run.inferred_ending,
    }


def g50t_guids(game_id: str = G50T) -> list[str]:
    """D12-c: guids of the cached recordings of a game, sorted; empty if the folder is missing."""
    folder = recordings_dir() / game_id
    if not folder.is_dir():
        return []
    return sorted(p.stem for p in folder.glob("*.ndjson"))


def _read_session(guid: str) -> tuple[dict | None, str | None, Path]:
    path = sessions_dir() / f"{guid}.json"
    if not path.exists():
        return None, "session record not in cache", path
    try:
        return json.loads(path.read_text(encoding="utf-8")), None, path
    except json.JSONDecodeError as exc:
        return None, f"session record is not JSON: {exc}", path


def both_harnesses(rows: list[dict]) -> list[str]:
    """D12-b: base configurations with a Standard and a Provider Adapter row, sorted."""
    seen: dict[str, set[str]] = {}
    for row in rows:
        seen.setdefault(row["base_config"], set()).add(row["harness"])
    return sorted(c for c, hs in seen.items() if hs == {STANDARD, PROVIDER_ADAPTER})


def g50t_scores(game_id: str = G50T) -> dict:
    """The D12 table: one row per cached recording, the paired configs, and every skip.

    JSON-serialisable. ``rows`` are sorted by (base_config, harness, guid).
    """
    rows: list[dict] = []
    skipped: list[dict] = []
    for guid in g50t_guids(game_id):
        session, reason, path = _read_session(guid)
        if session is None:
            skipped.append({"guid": guid, "reason": reason, "path": str(path)})
            continue
        try:
            rows.append(score_row(session, guid, game_id))
        except (ValueError, KeyError, TypeError) as exc:
            skipped.append({"guid": guid, "reason": f"session record does not parse: {exc}",
                            "path": str(path)})
    rows.sort(key=lambda r: (r["base_config"], r["harness"], r["guid"]))
    by_harness = {h: sum(r["harness"] == h for r in rows) for h in (STANDARD, PROVIDER_ADAPTER)}
    return {
        "definition": "D12",
        "game_id": game_id,
        "score_field": PRIMARY_SCORE_FIELD,
        "score_meaning": SCORE_MEANING,
        "n_recordings": len(rows) + len(skipped),
        "n_rows": len(rows),
        "rows_per_harness": by_harness,
        "configs_with_both_harnesses": both_harnesses(rows),
        "rows": rows,
        "skipped": skipped,
    }

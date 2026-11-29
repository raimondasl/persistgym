"""Tests for arc/realplay/context.py (D10 token fit and measured k, D11 notes in context)."""

from __future__ import annotations

import json
import random
from dataclasses import asdict

import pytest

from arc.realplay import context, history, io


def grid(rng: random.Random, n: int = 8) -> list[list[int]]:
    return [[rng.randrange(10) for _ in range(n)] for _ in range(n)]


def line(action: str, frames: list, state: str = "NOT_FINISHED", levels: int = 0,
         avail=(1, 2, 3, 4), meta: dict | None = None) -> dict:
    return {"data": {"state": state, "levels_completed": levels,
                     "available_actions": list(avail), "frame": frames,
                     "action_input": {"id": action, "data": {},
                                      "reasoning": json.dumps(meta) if meta else None}}}


def reply_meta(text: str, input_tokens: int | None, out_tokens: int = 7) -> dict:
    usage = {"output_tokens": out_tokens, "output_tokens_details": {"reasoning_tokens": 0}}
    if input_tokens is not None:
        usage["input_tokens"] = input_tokens
    return {"output": text, "reasoning": None, "usage": usage}


# ── a small simulated Standard harness ─────────────────────────────────────────

C0, A, B = 500.0, 1000.0, 0.3       # overhead, tokens per frame, tokens per reply char
LIMIT = 3000                        # characters, the simulated MAX_CONTEXT_LENGTH


def simulate(n_calls: int, seed: int, double: tuple[int, ...] = (),
             game_over_at: tuple[int, ...] = ()):
    """Lines of a run whose inputs follow C0 + A*frames + B*reply chars of what is held.

    The conversation is kept and trimmed as ``agent.py`` does: a user turn per observation
    a call is made on (and per GAME_OVER observation of a forced RESET), the reply after it,
    oldest user turn (+ its reply) dropped while the characters exceed LIMIT, checked only
    before a call. Returns the lines, the true steps held per call line and the whole-history
    characters per call line.
    """
    rng = random.Random(seed)
    lines = [line("RESET", [grid(rng)])]
    conv: list[dict] = [{"role": "system", "text": context.SYSTEM_PROMPT}]
    true_k, untrimmed = {}, {}
    trimmed_any = False

    def user_turn(t):
        d = lines[t]["data"]
        valid = t >= 1 and lines[t]["data"]["action_input"]["id"] != "RESET"
        text = context.observation_text(d, valid, False)
        return {"role": "user", "text": text, "step": t,
                "frames": len(history.shown_indices(len(d["frame"])))}

    while sum(1 for x in lines[1:] if x["data"]["action_input"]["reasoning"]) < n_calls:
        t = len(lines) - 1
        if lines[t]["data"]["state"] == "GAME_OVER":          # forced RESET
            conv.append(user_turn(t))
            lines.append(line("RESET", [grid(rng)]))
            continue
        i = t + 1
        conv.append(user_turn(t))
        if not trimmed_any:
            untrimmed[i] = sum(len(m["text"]) for m in conv)
        while sum(len(m["text"]) for m in conv) > LIMIT:
            j = next(k for k in range(1, len(conv)) if conv[k]["role"] == "user")
            end = j + 2 if j + 1 < len(conv) and conv[j + 1]["role"] == "assistant" else j + 1
            if len(conv) - (end - j) < 2:
                break
            del conv[j:end]
            trimmed_any = True
        held = [m for m in conv if m["role"] == "user"]
        true_k[i] = i - held[0]["step"]
        tokens = (C0 + A * sum(m["frames"] for m in held)
                  + B * sum(len(m["text"]) for m in conv if m["role"] == "assistant")
                  + rng.uniform(-40, 40))
        if i in double:
            tokens *= 2
        text = "".join(rng.choice("abcde ") for _ in range(rng.randrange(30, 300)))
        text += "\nACTION1"
        conv.append({"role": "assistant", "text": text})
        n_frames = rng.choice([1, 1, 1, 2, 3, 7, 9])
        state = "GAME_OVER" if i in game_over_at else "NOT_FINISHED"
        lines.append(line("ACTION1", [grid(rng) for _ in range(n_frames)], state=state,
                          meta=reply_meta(text, round(tokens), rng.randrange(1, 500))))
    return lines, true_k, untrimmed


# ── observation text and the whole-history estimate ────────────────────────────


def test_observation_text_matches_build_frame_content():
    data = {"state": "NOT_FINISHED", "levels_completed": 2, "available_actions": [1, 6],
            "frame": [[[1, 2], [3, 10]]]}
    assert context.observation_text(data, True, True) == (
        "State: NOT_FINISHED\nLevels completed: 2\n\n\nNew Level:\n\nFrame 0:\n  [1, 2]\n"
        "  [3, 10]\n\nAvailable actions:\n- RESET\n- ACTION1\n"
        "- ACTION6 x y  (where x and y are integers 0-63)")
    data["frame"] = [[[0]], [[5]]]
    assert context.observation_text(data, False, True) == (
        "State: NOT_FINISHED\nLevels completed: 2\n\nFrame 0:\n  [0]\n\n\nNew Level:\n\n"
        "Frame 1:\n  [5]\n\nAvailable actions:\n- ACTION1\n"
        "- ACTION6 x y  (where x and y are integers 0-63)")


def test_system_prompt_is_the_standard_one():
    assert context.SYSTEM_PROMPT.startswith("You are playing a game. Your goal is to win.")
    assert context.SYSTEM_PROMPT.endswith("executed next turn.\n")


def test_whole_history_chars_and_user_turns():
    lines, _, untrimmed = simulate(30, seed=1, game_over_at=(6,))
    run = context.run_calls_from_lines(lines, cap=LIMIT)
    for i, chars in untrimmed.items():
        assert run.full_chars[i] == (chars if chars <= LIMIT else None)
    assert any(c > LIMIT for c in untrimmed.values())      # the simulated harness trimmed
    assert any(c is None for c in run.full_chars)          # and the cap was passed
    go = next(t for t, x in enumerate(lines) if x["data"]["state"] == "GAME_OVER")
    assert run.has_turn[go] and not run.has_call[go + 1]   # forced RESET, turn kept
    assert run.reply_chars[go + 1] == 0


def test_not_played_forced_reset_has_no_user_turn():
    rng = random.Random(0)
    lines = [line("RESET", [grid(rng)]),
             line("ACTION1", [grid(rng)], state="NOT_PLAYED", meta=reply_meta("x", 10)),
             line("RESET", [grid(rng)]),
             line("ACTION1", [grid(rng)], meta=reply_meta("y", 10))]
    run = context.run_calls_from_lines(lines)
    assert run.has_turn == [True, False, True, False]
    assert run.calls() == [1, 3]


# ── fit and measured k ─────────────────────────────────────────────────────────


def _runs(n_runs=4, **kw):
    out = []
    for seed in range(n_runs):
        lines, true_k, _ = simulate(40, seed=seed + 10, **kw)
        out.append((lines, true_k,
                    context.run_calls_from_lines(lines, "toy-0", f"g{seed}", "cfg", cap=LIMIT)))
    return out


def test_fit_recovers_the_token_model_and_k():
    runs = _runs()
    fit = context.fit_config([r for _, _, r in runs], "cfg", max_context_chars=LIMIT)
    assert fit.ok and fit.unit == "chars"
    assert fit.per_frame == pytest.approx(A, rel=0.02)
    assert fit.per_unit == pytest.approx(B, abs=0.05)
    assert fit.overhead == pytest.approx(C0, abs=150)
    assert fit.n_within == fit.n_fit_calls > 10
    assert fit.tolerance == pytest.approx(fit.per_frame / 4)
    for lines, true_k, run in runs:
        for i, k in true_k.items():
            assert context.measured_steps(fit, run, i) == k
        assert context.measured_steps(fit, lines, 5) == true_k[5]    # raw lines work too
        assert all(m.monotone for m in context.measure_run(fit, run) if m.k is not None)


def test_fit_with_forced_resets_and_doubled_calls():
    runs = _runs(double=(3, 30), game_over_at=(8, 20))
    fit = context.fit_config([r for _, _, r in runs], "cfg", max_context_chars=LIMIT)
    assert fit.ok and fit.n_within < fit.n_fit_calls          # the doubled early call
    for _, true_k, run in runs:
        by_i = {m.i: m for m in context.measure_run(fit, run)}
        assert by_i[3].k is None and by_i[3].reason == "not measured"
        assert by_i[30].k is None or by_i[30].monotone is False
        for i, k in true_k.items():
            if i not in (3, 30):
                assert by_i[i].k == k


def test_fit_fails_cleanly_without_calls():
    rng = random.Random(0)
    run = context.run_calls_from_lines([line("RESET", [grid(rng)])])
    fit = context.fit_config([run], "empty")
    assert not fit.ok and "fit-set calls" in fit.reason
    assert context.measure_call(fit, run, 1).reason == "no call"


def test_no_usage_is_not_measured():
    rng = random.Random(0)
    lines = [line("RESET", [grid(rng)]), line("ACTION1", [grid(rng)], meta=reply_meta("x", None))]
    run = context.run_calls_from_lines(lines)
    fit = context.fit_config([r for _, _, r in _runs(2)], max_context_chars=LIMIT)
    assert context.measure_call(fit, run, 1).reason == "no usage"


def test_context_table_per_config_and_g50t():
    runs = [r for _, _, r in _runs(3)]
    runs[0].game_id = "g50t-5849a774"
    tab = context.context_table(runs=runs, max_context_chars=LIMIT)
    row = tab["configurations"]["cfg"]
    assert row["n_runs"] == 3 and row["n_measured"] + row["n_not_measured"] == row["n_calls"]
    assert row["n_not_measured"] == 0 and row["fit"]["ok"]
    assert set(row["frames_held"]) == {"median", "p90", "max"}
    assert row["steps_held"]["max"] >= row["steps_held"]["p90"] >= 1
    assert list(tab["g50t_runs"]) == [runs[0].guid]
    assert tab["g50t_runs"][runs[0].guid]["n_calls"] == len(runs[0].calls())
    assert context._nearest_rank([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.9) == 9
    assert context._nearest_rank([5], 0.9) == 5


def test_load_run_and_cache_discovery(tmp_path, monkeypatch):
    monkeypatch.setenv("PERSISTGYM_RAW_DIR", str(tmp_path))
    lines, _, _ = simulate(12, seed=3)
    rec = tmp_path / "arc_public" / "recordings" / "toy-0"
    rec.mkdir(parents=True)
    ses = tmp_path / "arc_public" / "sessions"
    ses.mkdir(parents=True)
    for guid in ("std", "pa", "inpairs", "lost"):
        (rec / f"{guid}.ndjson").write_text(
            "\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    (ses / "std.json").write_text(json.dumps({"config": "vendor-m-high"}), encoding="utf-8")
    (ses / "pa.json").write_text(json.dumps({"config": "vendor-m-high-provider-adapter"}),
                                 encoding="utf-8")
    pairs = {"pairs": [{"game_id": "toy-0", "moments": [
        {"guid": "inpairs", "config": "vendor-x-low", "harness": "standard"}]}]}
    found = context.standard_runs_in_cache(pairs)
    assert [(e["guid"], e["config"], e["config_source"]) for e in found["standard"]] == [
        ("inpairs", "vendor-x-low", "pair list"), ("std", "vendor-m-high", "session")]
    assert found["n_adapter"] == 1
    assert [e["guid"] for e in found["unknown_config"]] == ["lost"]
    loaded = context.load_run("toy-0", "std", "vendor-m-high")
    built = context.run_calls_from_lines(lines, "toy-0", "std", "vendor-m-high")
    assert asdict(loaded) == asdict(built)


# ── D11 ────────────────────────────────────────────────────────────────────────


def test_notes_text_drops_action_label_lines():
    assert context.notes_text("Go right to the door.\nACTION3") == "Go right to the door."
    for only in ("ACTION3", "**ACTION3**", "  action3.  ", "- RESET", "`ACTION7`",
                 "ACTION6 40 33", "ACTION6(40, 33)", "ACTION6: 40,33", "> ACTION6 (1 2)"):
        assert context.notes_text(only) == "", only
    for kept in ("ACTION3 then ACTION4", "Action: ACTION3", "ACTION1 3 4", "ACTION10",
                 "ACTION6 40"):
        assert context.notes_text(kept) == kept, kept
    assert context.notes_text("\n  plan: up\nACTION1\n  \n") == "plan: up"


def _notes_lines(texts: list[str | None]) -> list[dict]:
    rng = random.Random(0)
    out = [line("RESET", [grid(rng, 2)])]
    for t in texts:
        out.append(line("RESET" if t is None else "ACTION1", [grid(rng, 2)],
                        meta=None if t is None else reply_meta(t, 100)))
    return out


def test_notes_in_context_measured_and_window():
    short, long_ = "x" * 39 + "\nACTION1", "y" * 40 + "\nACTION2"
    lines = _notes_lines([long_, short, short, None, short, short])   # lines 1..6
    r = context.notes_in_context(lines, 6, 3, "measured")
    assert (r["k"], r["k_source"], r["n_replies"]) == (3, "measured", 2)   # lines 5, 6
    assert r["notes_lengths"] == [39, 39] and not r["has_notes"]
    r = context.notes_in_context(lines, 6, 6)
    assert r["n_replies"] == 4 and not r["has_notes"]        # lines 2..6, 4 has no reply
    r = context.notes_in_context(lines, 6, None, "no line s+1")
    assert r["k_source"] == "window" and r["k"] == 7 and r["k_reason"] == "no line s+1"
    assert r["n_replies"] == 5 and r["has_notes"] and r["max_notes_length"] == 40
    assert context.median_notes_length([r]) == 39
    assert context.median_notes_length([]) is None


def test_context_steps_reasons():
    lines = _notes_lines(["a", None, "b"])
    assert context.context_steps(None, lines, 3) == (None, "no line s+1")
    assert context.context_steps(None, lines, 1) == (None, "line s+1 makes no model call")
    assert context.context_steps(None, lines, 0) == (None, "no fit")
    fit = context.fit_config([r for _, _, r in _runs(2)], max_context_chars=LIMIT)
    k, why = context.context_steps(fit, lines, 0)
    assert why in ("measured", "not measured") and (k is None) == (why == "not measured")


# ── cached recordings (skip without the cache) ─────────────────────────────────


def test_cached_g50t_standard_run():
    if not io.recordings_dir().exists():
        pytest.skip("no cached recordings (set PERSISTGYM_RAW_DIR)")
    found = context.standard_runs_in_cache()["standard"]
    g50t = [e for e in found if e["game_id"].startswith(context.G50T_PREFIX)]
    if not g50t:
        pytest.skip("no cached G50T Standard recording")
    e = g50t[0]
    run = context.load_run(e["game_id"], e["guid"], e["config"])
    assert run.n_lines > 1 and run.calls()
    assert all(run.input_tokens[i] is not None for i in run.calls())
    fit = context.fit_config([run], e["config"])
    assert fit.n_fit_calls >= 1 and set(fit.by_unit) == set(context.UNITS)
    if fit.ok:
        for m in context.measure_run(fit, run):
            assert m.k is None or 1 <= m.k <= m.i

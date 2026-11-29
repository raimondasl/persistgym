"""Measured context per call and notes in context (SPEC.md D10, D11).

Works on the recordings' own lines and the cached session records: no engine, no network.

**D10. Measured context.** Each Standard-harness call a recording records (line ``i >= 1``
whose metadata is not null) has ``usage.input_tokens``, the context of moment ``i - 1``.
``usage`` sums every attempt of a step (``agent.py`` L1018-1030), so some calls report about
twice their input. The context holds the system prompt, the newest k observations (user turns
of steps ``i-k..i-1``) and the replies between them (``output`` of lines ``i-k+1..i-1``).

- *Features.* For holding the newest k steps of call ``i``: ``frames(k)`` = shown frames (D3)
  of the steps ``i-k..i-1`` that have a user turn, ``replies(k)`` = reply units of lines
  ``i-k+1..i-1``. Resolution **D10-a** (which steps have a user turn): ``choose_action``
  appends one for the observation of line ``t`` when line ``t + 1`` is a model call
  (``agent.py:783-787``); a forced RESET (line ``t + 1`` without metadata) appends one only
  when line ``t``'s state is GAME_OVER (``_record_forced_action_observation``,
  ``agent.py:681-686``), not for NOT_PLAYED, and has no reply. A step without a user turn
  contributes no frames and no reply.
- *Regression.* ``input_tokens = overhead + per_frame * frames + per_unit * replies``,
  three parameters per model configuration, as D10 says. The per-observation status text
  (about 100 characters) has no parameter of its own, so it is absorbed by the others.
- *Reply unit.* Both are fitted: ``chars`` (``len(output)``, the text the harness sends back
  as the assistant turn, ``agent.py:817-824``; ``analysis_mode`` off, the Standard default,
  ``agent.py:73``) and ``visible_tokens`` (``output_tokens - reasoning_tokens``). Resolution
  **D10-b**, "fits better": the unit with more fit-set calls within the tolerance, ties broken
  by the lower RMS of those calls' residuals. Visible tokens also sum the attempts of a
  multi-attempt step, characters do not.
- *Fit set.* Resolution **D10-c** ("calls whose context still holds the whole history"):
  the harness drops its oldest user/assistant pair only when its estimate,
  ``sum(len(content))`` over all messages at 1 character per token
  (``_estimate_conversation_tokens``, ``agent.py:902-905``; ``ESTIMATED_CHARS_PER_TOKEN = 1``),
  exceeds ``MAX_CONTEXT_LENGTH`` (``_trim_to_fit_context``, ``agent.py:907-922``, before every
  attempt). That estimate is rebuilt here from the recording: the Standard system prompt
  (``agent.py:296-298``), each user turn as ``build_frame_content`` writes it
  (``agent.py:356-386``: status, ``Frame i:`` blocks of ``"  " + str(row)`` rows, the
  ``New Level:`` marker after a level rise, the action list of ``_get_actions``; see
  ``history.py`` D5-b) and the replies' text. A call is in the fit set when that whole-history
  estimate is at most 175,000, the ``MAX_CONTEXT_LENGTH`` of every checked-in Standard config
  (``benchmarking/model_configs.yaml`` at 4ca00e6). The published configs are not in the repo,
  so this limit is an assumption; a smaller published limit would show up as fit-set calls
  outside the tolerance.
- *Robust fit.* Multi-attempt calls are outliers, so the fit starts from a median (L1)
  regression (``statsmodels`` ``QuantReg``, q = 0.5) and then repeats least squares on the
  fit-set calls within a quarter of the current per-frame tokens until that set stops
  changing. ``Fit`` reports the parameters, the counts and the residuals.
- *Measured k.* For every call, k is the number of newest whole steps (1..i) whose predicted
  tokens are within ``per_frame / 4`` of the recorded input; when several are (only possible
  across steps without a user turn), the smallest residual and then the smallest k wins. A
  call with no such k, or with no ``usage.input_tokens``, is **not measured**.
- *Monotonicity check* (extra, resolution **D10-e**). The harness only ever drops the oldest
  turns (``_trim_oldest_turn``), so the oldest step held, ``i - k``, can never move back to
  an earlier step. A measured call whose ``i - k`` is earlier than that of the last
  consistent measured call of its run is flagged ``monotone = False``: its input most likely
  sums two attempts and happens to equal a longer context. The D10 statistics count every
  measured call, as specified; the ``*_monotone`` statistics and ``n_measured_non_monotone``
  are reported beside them, never in place of them.
- *Tables.* Per configuration and per G50T Standard run: the median (``statistics.median``),
  90th percentile (nearest rank: the ``ceil(0.9 n)``-th smallest) and maximum of the shown
  frames held and of the steps held, over measured calls, and the counts of calls measured
  and not measured. Resolution **D10-d** (configurations): a run's configuration is the cached
  session record's ``config`` field (``arc/public/sessions.py``); when a record is missing it
  falls back to the pair list's ``config`` for that GUID; a run with neither is listed under
  ``unknown_config`` and not fitted. A run is Standard-harness when its configuration does not
  end in ``-provider-adapter`` (the convention of ``sessions.config_matches``) or, from the
  pair list, when its ``harness`` is ``standard``.

**D11. Notes in context.** At a matched moment ``s``, the replies in context are the
``output`` texts of lines ``s-k+2..s`` (those with metadata), with k the measured steps of the
call on line ``s + 1``. If that call is not measured, or there is no line ``s + 1`` (or it is
a forced RESET, which makes no call), the D5 window's step count is used instead and the
moment says so (``k_source``, ``k_reason``). A reply's notes are its text without the lines
that consist only of an action label (RESET, ACTION1..7, ``ACTION6 x y`` written as the
harness's parser accepts it, ``agent.py:449-457``, case-insensitive, with optional surrounding
whitespace or punctuation), then stripped. A moment has notes in context when some reply in
it has at least 40 characters of notes. Resolution **D11-a** (the per-game median notes
length): the median over every reply in context at the given moments, pooled
(``median_notes_length``).
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field

import numpy as np

from arc.realplay import history, io

MAX_CONTEXT_CHARS = 175_000      # MAX_CONTEXT_LENGTH of the checked-in Standard configs
TOLERANCE_FRAMES = 0.25          # D10: within a quarter of one frame's tokens
NOTES_MIN_CHARS = 40             # D11
UNITS = ("chars", "visible_tokens")
G50T_PREFIX = "g50t-"
SYSTEM_PROMPT = (                # agent.py:296-298, textwrap.dedent of the Standard prompt
    "You are playing a game. Your goal is to win. Include any context you want to carry "
    "forward in your reply, along with the action you want to take. The final action "
    "mentioned in your reply will be executed next turn.\n")
ADAPTER_SUFFIX = "-provider-adapter"

_COORDS = r"\s*[:(]?\s*\d+\s*[,\s]\s*\d+\s*\)?"            # agent.py:452
_LABEL_LINE = re.compile(
    rf"^[\W_]*(?:RESET|ACTION[1-57]|ACTION6(?:{_COORDS})?)[\W_]*$", re.IGNORECASE)


# ── Per-recording summary ───────────────────────────────────────────────────────


def observation_text(data: dict, valid_reset: bool, new_level: bool) -> str:
    """The user turn ``build_frame_content`` writes for one recorded frame (``data``)."""
    frames = history.shown(data["frame"])
    parts = [f"State: {data['state']}\nLevels completed: {data['levels_completed']}"]
    for i, frame in enumerate(frames):
        frame_lines = []
        if new_level and i == len(frames) - 1:
            frame_lines += ["", "New Level:", ""]
        frame_lines.append(f"Frame {i}:")
        frame_lines.extend(f"  {row}" for row in frame)
        parts.append("\n".join(frame_lines))
    actions = history.build_actions(data.get("available_actions") or [], valid_reset)
    parts.append(f"Available actions:\n{history.available_actions_text(actions)}")
    return "\n\n".join(parts)


@dataclass
class RunCalls:
    """What D10 needs from one recording, one entry per line (no frames kept)."""

    game_id: str
    guid: str
    config: str
    n_shown: list[int] = field(default_factory=list)        # D3 shown frames of the line
    has_turn: list[bool] = field(default_factory=list)      # D10-a
    has_call: list[bool] = field(default_factory=list)      # metadata not null
    input_tokens: list[int | None] = field(default_factory=list)
    reply_chars: list[int] = field(default_factory=list)
    reply_visible_tokens: list[int] = field(default_factory=list)
    full_chars: list[int | None] = field(default_factory=list)  # D10-c, None past the cap

    @property
    def n_lines(self) -> int:
        return len(self.n_shown)

    def calls(self) -> list[int]:
        return [i for i in range(1, self.n_lines) if self.has_call[i]]

    def prefix(self, unit: str) -> tuple[np.ndarray, np.ndarray]:
        """Prefix sums: frames of steps ``< j`` with a turn, and reply units of lines ``< j``."""
        fr = [n if t else 0 for n, t in zip(self.n_shown, self.has_turn)]
        rep = self.reply_chars if unit == "chars" else self.reply_visible_tokens
        pf = np.concatenate([[0], np.cumsum(fr, dtype=np.int64)])
        pr = np.concatenate([[0], np.cumsum(rep, dtype=np.int64)])
        return pf, pr


class _Builder:
    """Accumulates ``RunCalls`` line by line; the frames of a line are dropped once used."""

    def __init__(self, run: RunCalls, cap: int):
        self.run, self.cap = run, cap
        self.prev: dict | None = None      # data of the previous line, not yet finalized
        self.prev_index = -1
        self.cum = len(SYSTEM_PROMPT)      # whole-history estimate before this line's turn
        self.max_levels = 0
        self.level_flag = False

    def add(self, line: dict) -> None:
        run = self.run
        i = run.n_lines
        data = line["data"]
        meta = io.metadata(line)
        run.n_shown.append(len(history.shown_indices(len(data["frame"]))))
        run.has_call.append(i >= 1 and meta is not None)
        usage = (meta or {}).get("usage") or {}
        tok = usage.get("input_tokens")
        run.input_tokens.append(int(tok) if tok is not None and meta is not None else None)
        out = (meta or {}).get("output") or ""
        run.reply_chars.append(len(out) if meta is not None else 0)
        out_tok = usage.get("output_tokens") or 0
        reas = (usage.get("output_tokens_details") or {}).get("reasoning_tokens") or 0
        run.reply_visible_tokens.append(int(out_tok) - int(reas) if meta is not None else 0)
        run.has_turn.append(False)
        if self.prev is not None:
            self._finalize(meta is not None)
        # cum is now the whole-history estimate at a call on line i
        run.full_chars.append(self.cum if self.cum <= self.cap else None)
        self.cum += run.reply_chars[i] if i >= 1 else 0
        self.prev, self.prev_index = data, i

    def _finalize(self, next_is_call: bool) -> None:
        """Decide the previous line's user turn (D10-a) and add its characters."""
        t, data = self.prev_index, self.prev
        turn = next_is_call or data["state"] == "GAME_OVER"
        self.run.has_turn[t] = turn
        if data["levels_completed"] > self.max_levels:       # _sync_level_progress
            self.max_levels = data["levels_completed"]
            self.level_flag = True
        if turn:
            if self.cum <= self.cap:
                ai = data["action_input"]
                valid = t >= 1 and ai["id"] not in ("RESET", 0)
                text = observation_text(data, valid, self.level_flag)
                self.cum += len(text)
            else:
                self.cum = self.cap + 1   # past the cap: no longer tracked
            if data["frame"]:
                self.level_flag = False
        self.prev = None


def run_calls_from_lines(lines: Sequence[dict], game_id: str = "", guid: str = "",
                         config: str = "", cap: int = MAX_CONTEXT_CHARS) -> RunCalls:
    run = RunCalls(game_id, guid, config)
    b = _Builder(run, cap)
    for line in lines:
        b.add(line)
    return run


def load_run(game_id: str, guid: str, config: str = "",
             cap: int = MAX_CONTEXT_CHARS) -> RunCalls:
    """Stream one cached recording into a ``RunCalls`` (keeps no frames in memory)."""
    path = io.recording_path(game_id, guid)
    if not path.exists():
        raise FileNotFoundError(f"recording not in the cache: {path}")
    run = RunCalls(game_id, guid, config)
    b = _Builder(run, cap)
    with path.open(encoding="utf-8") as fh:
        for text in fh:
            if text.strip():
                b.add(json.loads(text))
    return run


def _as_run(run_or_lines: RunCalls | Sequence[dict]) -> RunCalls:
    if isinstance(run_or_lines, RunCalls):
        return run_or_lines
    return run_calls_from_lines(run_or_lines)


# ── Fit ─────────────────────────────────────────────────────────────────────────


@dataclass
class UnitFit:
    unit: str
    overhead: float
    per_frame: float
    per_unit: float
    n_fit_calls: int
    n_within: int
    iterations: int
    rms_within: float
    median_abs_all: float
    p90_abs_all: float
    max_abs_within: float
    ok: bool = True
    reason: str = ""


@dataclass
class Fit:
    config: str
    unit: str
    overhead: float
    per_frame: float
    per_unit: float
    tolerance: float
    max_context_chars: int
    n_runs: int
    n_calls: int
    n_fit_calls: int
    n_within: int
    ok: bool
    reason: str
    by_unit: dict[str, UnitFit]
    rule: str = ("fit-set calls: whole-history char estimate <= max_context_chars; "
                 "QuantReg q=0.5 start, then OLS on calls within per_frame/4 until stable; "
                 "unit = more calls within tolerance, then lower RMS")

    def predict(self, frames, replies):
        return self.overhead + self.per_frame * np.asarray(frames) + self.per_unit * np.asarray(
            replies)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["by_unit"] = {k: asdict(v) for k, v in self.by_unit.items()}
        return d


def _nearest_rank(values: Sequence[float], q: float) -> float:
    s = sorted(values)
    return s[max(0, math.ceil(q * len(s)) - 1)]


def _fit_unit(runs: Sequence[RunCalls], unit: str, cap: int) -> UnitFit:
    rows, ys = [], []
    for run in runs:
        pf, pr = run.prefix(unit)
        for i in run.calls():
            fc = run.full_chars[i]
            if fc is None or fc > cap or run.input_tokens[i] is None:
                continue
            rows.append((1.0, float(pf[i]), float(pr[i])))
            ys.append(float(run.input_tokens[i]))
    n = len(ys)
    nan = float("nan")
    if n < 4:
        return UnitFit(unit, nan, nan, nan, n, 0, 0, nan, nan, nan, nan, False,
                       f"{n} fit-set calls (need at least 4)")
    X, y = np.array(rows), np.array(ys)
    from statsmodels.regression.quantile_regression import QuantReg
    beta = np.asarray(QuantReg(y, X).fit(q=0.5, max_iter=10_000).params, dtype=float)
    within = None
    it = 0
    for it in range(1, 51):
        if beta[1] <= 0:
            break
        new = np.abs(y - X @ beta) <= TOLERANCE_FRAMES * beta[1]
        if within is not None and np.array_equal(new, within):
            break
        within = new
        if within.sum() < 3:
            break
        beta = np.linalg.lstsq(X[within], y[within], rcond=None)[0]
    if beta[1] <= 0 or within is None or within.sum() < 3:
        return UnitFit(unit, *map(float, beta), n, int(0 if within is None else within.sum()),
                       it, nan, nan, nan, nan, False, "no positive per-frame fit")
    resid = y - X @ beta
    within = np.abs(resid) <= TOLERANCE_FRAMES * beta[1]
    rw = resid[within]
    return UnitFit(unit, float(beta[0]), float(beta[1]), float(beta[2]), n, int(within.sum()),
                   it, float(np.sqrt(np.mean(rw ** 2))) if rw.size else nan,
                   float(np.median(np.abs(resid))), float(_nearest_rank(np.abs(resid), 0.9)),
                   float(np.max(np.abs(rw))) if rw.size else nan)


def fit_config(recordings: Iterable[RunCalls], config: str = "",
               max_context_chars: int = MAX_CONTEXT_CHARS) -> Fit:
    """D10: the token model of one configuration from its Standard recordings."""
    runs = list(recordings)
    by_unit = {u: _fit_unit(runs, u, max_context_chars) for u in UNITS}
    good = [f for f in by_unit.values() if f.ok]
    n_calls = sum(len(r.calls()) for r in runs)
    if not good:
        f = by_unit["chars"]
        return Fit(config, "chars", f.overhead, f.per_frame, f.per_unit, float("nan"),
                   max_context_chars, len(runs), n_calls, f.n_fit_calls, 0, False,
                   "; ".join(f"{u}: {v.reason}" for u, v in by_unit.items()), by_unit)
    best = min(good, key=lambda f: (-f.n_within, f.rms_within, UNITS.index(f.unit)))
    return Fit(config, best.unit, best.overhead, best.per_frame, best.per_unit,
               TOLERANCE_FRAMES * best.per_frame, max_context_chars, len(runs), n_calls,
               best.n_fit_calls, best.n_within, True, "", by_unit)


# ── Measured k ──────────────────────────────────────────────────────────────────


@dataclass
class CallMeasure:
    i: int
    k: int | None
    frames_held: int | None
    residual: float | None
    reason: str          # "measured", "no usage", "not measured", "no call", "no fit"
    monotone: bool | None = None   # D10-e, set by measure_run for measured calls


def measure_call(fit: Fit, run: RunCalls, i: int, _pre=None) -> CallMeasure:
    if not (1 <= i < run.n_lines) or not run.has_call[i]:
        return CallMeasure(i, None, None, None, "no call")
    if run.input_tokens[i] is None:
        return CallMeasure(i, None, None, None, "no usage")
    if not fit.ok:
        return CallMeasure(i, None, None, None, "no fit")
    pf, pr = _pre if _pre is not None else run.prefix(fit.unit)
    ks = np.arange(1, i + 1)
    frames = pf[i] - pf[i - ks]
    replies = pr[i] - pr[i - ks + 1]
    resid = run.input_tokens[i] - fit.predict(frames, replies)
    ok = np.abs(resid) <= fit.tolerance
    if not ok.any():
        return CallMeasure(i, None, None, None, "not measured")
    cand = ks[ok]
    j = min(cand, key=lambda k: (abs(resid[k - 1]), k))
    return CallMeasure(i, int(j), int(frames[j - 1]), float(resid[j - 1]), "measured")


def measured_steps(fit: Fit, lines: RunCalls | Sequence[dict], i: int) -> int | None:
    """D10: the steps held by the call on line ``i``, or None when it is not measured."""
    return measure_call(fit, _as_run(lines), i).k


def measure_run(fit: Fit, run: RunCalls) -> list[CallMeasure]:
    """Every call of a run, with the D10-e monotonicity check on the measured ones."""
    pre = run.prefix(fit.unit) if fit.ok else None
    out = [measure_call(fit, run, i, pre) for i in run.calls()]
    oldest = 0
    for c in out:
        if c.k is not None:
            c.monotone = c.i - c.k >= oldest
            if c.monotone:
                oldest = c.i - c.k
    return out


# ── Tables ──────────────────────────────────────────────────────────────────────


def is_standard(config: str) -> bool:
    return not config.endswith(ADAPTER_SUFFIX)


def standard_runs_in_cache(pairs: dict | None = None) -> dict:
    """D10-d: every Standard-harness recording in the cache, with its configuration."""
    from_pairs = {}
    if pairs is not None:
        for p in pairs["pairs"]:
            for m in p["moments"]:
                from_pairs[(p["game_id"], m["guid"])] = (m["config"], m["harness"])
    runs, adapter, unknown = [], [], []
    for path in sorted(io.recordings_dir().glob("*/*.ndjson")):
        game_id, guid = path.parent.name, path.stem
        sp = io.sessions_dir() / f"{guid}.json"
        config, source, standard = None, None, None
        if sp.exists():
            config = json.loads(sp.read_text(encoding="utf-8")).get("config") or None
            source = "session"
            standard = None if config is None else is_standard(config)
        if config is None and (game_id, guid) in from_pairs:
            config, harness = from_pairs[(game_id, guid)]
            source, standard = "pair list", harness == history.STANDARD
        entry = {"game_id": game_id, "guid": guid, "config": config, "config_source": source}
        if config is None:
            unknown.append(entry)
        elif standard:
            runs.append(entry)
        else:
            adapter.append(entry)
    return {"standard": runs, "n_adapter": len(adapter), "unknown_config": unknown}


def _held_stats(measures: Sequence[CallMeasure]) -> dict:
    m = [c for c in measures if c.k is not None]
    reasons: dict[str, int] = {}
    for c in measures:
        if c.k is None:
            reasons[c.reason] = reasons.get(c.reason, 0) + 1
    mono = [c for c in m if c.monotone is not False]
    out = {"n_calls": len(measures), "n_measured": len(m),
           "n_not_measured": len(measures) - len(m),
           "not_measured_reasons": dict(sorted(reasons.items())),
           "n_measured_non_monotone": len(m) - len(mono)}
    for name, vals in (("frames_held", [c.frames_held for c in m]),
                       ("steps_held", [c.k for c in m]),
                       ("frames_held_monotone", [c.frames_held for c in mono]),
                       ("steps_held_monotone", [c.k for c in mono])):
        out[name] = ({"median": statistics.median(vals), "p90": _nearest_rank(vals, 0.9),
                      "max": max(vals)} if vals else None)
    res = [abs(c.residual) for c in m]
    out["abs_residual_measured"] = ({"median": statistics.median(res),
                                     "max": max(res)} if res else None)
    return out


def context_table(entries: Sequence[dict] | None = None, runs: Sequence[RunCalls] | None = None,
                  max_context_chars: int = MAX_CONTEXT_CHARS) -> dict:
    """D10 tables: per configuration and per G50T Standard run.

    Pass ``entries`` (from ``standard_runs_in_cache()["standard"]``) to load recordings from
    the cache, or ``runs`` (already built ``RunCalls`` with ``config`` set).
    """
    if runs is None:
        runs = [load_run(e["game_id"], e["guid"], e["config"], max_context_chars)
                for e in entries or []]
    by_config: dict[str, list[RunCalls]] = {}
    for r in runs:
        by_config.setdefault(r.config, []).append(r)
    configs, g50t, fits = {}, {}, {}
    for config in sorted(by_config):
        rs = by_config[config]
        fit = fit_config(rs, config, max_context_chars)
        fits[config] = fit
        measures = {r.guid: measure_run(fit, r) for r in rs}
        configs[config] = {"fit": fit.as_dict(), "n_runs": len(rs),
                           **_held_stats([c for ms in measures.values() for c in ms])}
        for r in rs:
            if r.game_id.startswith(G50T_PREFIX):
                g50t[r.guid] = {"game_id": r.game_id, "config": config,
                                **_held_stats(measures[r.guid])}
    return {"configurations": configs, "g50t_runs": dict(sorted(g50t.items())),
            "fits": fits}


# ── D11 ─────────────────────────────────────────────────────────────────────────


def notes_text(reply: str) -> str:
    """D11: a reply without its action-label-only lines, stripped."""
    kept = [ln for ln in reply.splitlines() if not _LABEL_LINE.match(ln)]
    return "\n".join(kept).strip()


def context_steps(fit: Fit | None, lines: Sequence[dict], s: int,
                  run: RunCalls | None = None) -> tuple[int | None, str]:
    """The measured steps of the call on line ``s + 1`` and why it is or is not available."""
    if s + 1 >= len(lines):
        return None, "no line s+1"
    if io.metadata(lines[s + 1]) is None:
        return None, "line s+1 makes no model call"
    if fit is None:
        return None, "no fit"
    ms = measure_run(fit, run if run is not None else _as_run(lines))
    m = next(c for c in ms if c.i == s + 1)
    if m.k is not None and m.monotone is False:
        return m.k, "measured (non-monotone, D10-e)"
    return m.k, m.reason


def notes_in_context(lines: Sequence[dict], s: int, k: int | None,
                     k_reason: str | None = None, W: int = history.WINDOW_FRAMES) -> dict:
    """D11 at moment ``s``: the replies of lines ``s-k+2..s``; ``k=None`` uses the D5 window."""
    if k is None:
        k_used, source = len(history.window_steps(lines, s, W)), "window"
    else:
        k_used, source = k, "measured"
    lengths = []
    for j in range(max(1, s - k_used + 2), s + 1):
        meta = io.metadata(lines[j])
        if meta is not None:
            lengths.append(len(notes_text(meta.get("output") or "")))
    return {"s": s, "k": k_used, "k_source": source,
            "k_reason": k_reason if k_reason is not None else source,
            "n_replies": len(lengths), "notes_lengths": lengths,
            "max_notes_length": max(lengths) if lengths else 0,
            "has_notes": any(n >= NOTES_MIN_CHARS for n in lengths)}


def median_notes_length(results: Iterable[dict]) -> float | None:
    """D11-a: the median notes length over every reply in context at the given moments."""
    vals = [n for r in results for n in r["notes_lengths"]]
    return statistics.median(vals) if vals else None

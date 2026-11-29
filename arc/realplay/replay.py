"""Offline replay of a cached recording and branches from its moments (SPEC D6).

**Engine.** ``make_env(game_id)`` builds ``arc_agi.Arcade(operation_mode="offline",
environments_dir=str(io.games_dir()))`` and ``make``s the game (seed 0, as the harness's
``Swarm`` does: ``arc/upstream/benchmarking/swarm.py`` L80 passes no seed). Offline mode
never fetches anything (``arc_agi`` base.py skips ``_fetch_from_api`` and the anonymous key
in OFFLINE mode). Recordings are off (``save_recording=False``), ``recordings_dir`` is the
system temp dir, and both the wrapper's logger and the ``arc_agi.scorecard`` logger are kept
quiet, so the toolkit writes no file and prints nothing. ``arc_agi`` loads ``.env`` from the
working directory at import; this module turns python-dotenv into a no-op first
(``arc/no_dotenv_plugin.py``), so no key from a ``.env`` reaches the process environment.

**D6. Replay.** ``replay_to(game_id, guid, s)`` makes a fresh env, calls ``reset()`` and
compares its frames with line 0's ``data.frame``, then for each line 1..s applies the line's
action and compares the returned frames with that line's ``data.frame``, frame by frame and
cell by cell, before stepping on. The action is ``GameAction`` by name; an ACTION6 line
passes the line's own ``action_input.data`` (its x and y), and every other action passes no
data (``LocalEnvironmentWrapper.step`` then uses ``{}``). The moment is **replayed exactly**
when every line 0..s matches. Replay stops at the first mismatch, so the live env of a
mismatched replay is at that line, not at s.

**D6. Branches.** ``branch(game_id, guid, s, actions)`` replays from scratch on every call
(never a copy), refuses a moment that did not replay exactly (``ReplayMismatch``), and then
applies the actions, returning one ``observe.Outcome`` per action (D7). Each call has its own
``Arcade``, wrapper and game instance. ``arc_agi`` caches only the game *class* per process.
The tests prove that two branches from one moment do not affect each other and that the same
branch twice gives identical outcomes.

**Labels.** ``parse_label`` turns ``RESET``, ``ACTION1``..``ACTION7`` and ``ACTION6(x,y)``
(``io.label``'s format, the pair list's ``label_format``) into ``(GameAction, data)``. A click
gets ``{"x": x, "y": y}`` with 0 <= x, y <= 63 (``arcengine.ComplexAction`` bounds); a bare
``ACTION6`` and anything else is an error. The enum's shared ``action_data`` is never
mutated (the harness's ``GameAction.set_data`` would, ``agent.py`` L431).

Resolved ambiguities (reported to the caller):

- D6-a. Exactness compares frames only, as D6 says. A status mismatch (``state`` or
  ``levels_completed`` differing from the line while the frames agree) does not break
  exactness; ``Replayed.first_status_mismatch`` records the first such line as a diagnostic.
- D6-b. Data for non-click actions: none is passed (the recording's ``data`` holds only the
  ``game_id`` for them, and the engine reads ``data`` only for clicks). For ACTION6 the
  line's recorded ``data`` dict is passed as is, as D6 says.
- D6-c. An engine step that returns None (the wrapper logs and swallows engine exceptions)
  is a mismatch of kind ``engine error`` during replay, and raises ``EngineError`` in a
  branch. The logged message is kept.
- D6-d. ``ONLY_RESET_LEVELS=true`` in the environment changes the engine's RESET rule;
  ``make_env`` refuses to run with it set, since the published runs' server rule is the
  default one and the frame check is the only other guard.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import time
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import arc.no_dotenv_plugin  # noqa: F401  (must precede arc_agi: disables its .env loading)

# isort: split
import numpy as np
from arc_agi import Arcade, OperationMode
from arcengine import GameAction

from arc.realplay import io
from arc.realplay.observe import Outcome, frames_of, outcome, status

logging.getLogger("arc_agi.scorecard").setLevel(logging.ERROR)

_LABEL = re.compile(r"^(RESET|ACTION[1-7])$")
_CLICK = re.compile(r"^ACTION6\((\d+),(\d+)\)$")


class ReplayMismatch(RuntimeError):
    """A branch was asked from a moment that did not replay exactly."""

    def __init__(self, replayed: Replayed) -> None:
        super().__init__(
            f"{replayed.game_id} {replayed.guid} s={replayed.s}: replay mismatch at line "
            f"{replayed.first_mismatch} ({replayed.mismatch_kind})")
        self.replayed = replayed


class EngineError(RuntimeError):
    """The engine returned no frame for an action (it logged an exception instead)."""


class _Capture(logging.Handler):
    """Keeps the newest wrapper log messages instead of printing them."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.messages: deque[str] = deque(maxlen=20)

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


# The toolkit wrapper's logger: warnings and errors are kept (for EngineError), nothing is
# printed and nothing reaches the root logger.
_ENGINE_LOG = logging.getLogger("arc.realplay.engine")
_ENGINE_LOG.setLevel(logging.WARNING)
_ENGINE_LOG.propagate = False
_CAPTURE = _Capture()
_ENGINE_LOG.addHandler(_CAPTURE)


@dataclass
class Env:
    """A live offline game: the toolkit wrapper plus its captured log."""

    game_id: str
    wrapper: Any
    log: _Capture

    def reset(self) -> Any:
        return self._checked(self.wrapper.reset(), "RESET")

    def step(self, action: GameAction, data: dict | None = None) -> Any:
        return self._checked(self.wrapper.step(action, data=data), action.name)

    def _checked(self, frame: Any, what: str) -> Any:
        if frame is None:
            last = self.log.messages[-1] if self.log.messages else "no message"
            raise EngineError(f"{self.game_id}: engine returned no frame for {what}: {last}")
        return frame


def make_env(game_id: str) -> Env:
    """A fresh offline game ``game_id`` (for example ``g50t-5849a774``) from ``io.games_dir()``."""
    if os.environ.get("ONLY_RESET_LEVELS") == "true":
        raise RuntimeError("ONLY_RESET_LEVELS=true changes the engine's RESET rule (D6-d)")
    capture = _CAPTURE
    capture.messages.clear()
    arcade = Arcade(operation_mode=OperationMode.OFFLINE,
                    environments_dir=str(io.games_dir()),
                    recordings_dir=tempfile.gettempdir(), logger=_ENGINE_LOG)
    if arcade.operation_mode != OperationMode.OFFLINE:
        raise RuntimeError(f"Arcade is not offline: {arcade.operation_mode}")
    wrapper = arcade.make(game_id, save_recording=False)
    if wrapper is None:
        detail = capture.messages[-1] if capture.messages else "no message"
        raise FileNotFoundError(f"game {game_id} not in {io.games_dir()}: {detail}")
    return Env(game_id=game_id, wrapper=wrapper, log=capture)


def parse_label(label: str) -> tuple[GameAction, dict | None]:
    """``RESET`` / ``ACTION1``..``ACTION7`` / ``ACTION6(x,y)`` -> ``(GameAction, data)``."""
    m = _CLICK.match(label)
    if m:
        x, y = int(m.group(1)), int(m.group(2))
        if not (0 <= x <= 63 and 0 <= y <= 63):
            raise ValueError(f"click outside the 64x64 grid: {label!r}")
        return GameAction.ACTION6, {"x": x, "y": y}
    if _LABEL.match(label) and label != "ACTION6":
        return GameAction[label], None
    raise ValueError(f"not an action label: {label!r}")


def line_action(line: dict) -> tuple[GameAction, dict | None]:
    """The action of a recording line, with the line's own data for a click (D6-b)."""
    action, data = parse_label(io.label(line))
    if action is GameAction.ACTION6:
        data = dict(io.action_input(line).get("data") or {})
    return action, data


def frames_equal(engine_frame: Any, line: dict) -> bool:
    """Whether the engine's frames equal the line's ``data.frame``, cell by cell."""
    got = frames_of(engine_frame)
    want = line["data"].get("frame") or []
    if len(got) != len(want):
        return False
    return all(np.array_equal(g, np.asarray(w)) for g, w in zip(got, want, strict=True))


@dataclass
class Replayed:
    """The D6 exactness record of one moment, plus the live env."""

    game_id: str
    guid: str
    s: int
    exact: bool
    lines_checked: int               # lines 0..lines_checked-1 matched
    first_mismatch: int | None
    mismatch_kind: str | None        # "frame count", "frames" or "engine error"
    first_status_mismatch: int | None
    seconds: float
    env: Env | None = field(repr=False, default=None)
    last: Any = field(repr=False, default=None)   # the engine frame at the live line
    detail: str | None = None

    def record(self) -> dict:
        """The record without the live env (identifiers, booleans and counts only)."""
        return {k: getattr(self, k) for k in (
            "game_id", "guid", "s", "exact", "lines_checked", "first_mismatch",
            "mismatch_kind", "first_status_mismatch", "seconds")}


def _mismatch_kind(engine_frame: Any, line: dict) -> str:
    want = line["data"].get("frame") or []
    return "frame count" if len(frames_of(engine_frame)) != len(want) else "frames"


def replay_lines(game_id: str, guid: str, lines: list[dict], s: int) -> Replayed:
    """``replay_to`` on lines already loaded (tests use synthetic recordings)."""
    if not 0 <= s < len(lines):
        raise ValueError(f"moment s={s} outside the recording's {len(lines)} lines")
    if io.label(lines[0]) != "RESET":
        raise ValueError(f"line 0 is {io.label(lines[0])!r}, not the opening RESET")
    t0 = time.perf_counter()
    env = make_env(game_id)
    first_status = None
    frame = None
    for i in range(s + 1):
        try:
            if i == 0:
                frame = env.reset()
            else:
                action, data = line_action(lines[i])
                frame = env.step(action, data)
        except EngineError as e:
            return Replayed(game_id, guid, s, False, i, i, "engine error", first_status,
                            time.perf_counter() - t0, env, frame, str(e))
        if not frames_equal(frame, lines[i]):
            return Replayed(game_id, guid, s, False, i, i, _mismatch_kind(frame, lines[i]),
                            first_status, time.perf_counter() - t0, env, frame)
        if first_status is None and status(frame) != status(lines[i]["data"]):
            first_status = i
    return Replayed(game_id, guid, s, True, s + 1, None, None, first_status,
                    time.perf_counter() - t0, env, frame)


def replay_to(game_id: str, guid: str, s: int) -> Replayed:
    """Replay recording ``guid`` of ``game_id`` to moment ``s`` with the D6 frame check."""
    return replay_lines(game_id, guid, io.load_lines(game_id, guid), s)


def apply_actions(env: Env, actions: Iterable[str]) -> list[Outcome]:
    """Apply action labels to a live env; one D7 outcome per action."""
    out = []
    for label in actions:
        action, data = parse_label(label)
        out.append(outcome(label, env.step(action, data)))
    return out


def branch_lines(game_id: str, guid: str, lines: list[dict], s: int,
                 actions: Iterable[str]) -> list[Outcome]:
    """``branch`` on lines already loaded (tests use synthetic recordings)."""
    actions = list(actions)
    for label in actions:
        parse_label(label)  # reject a bad label before the replay
    replayed = replay_lines(game_id, guid, lines, s)
    if not replayed.exact:
        raise ReplayMismatch(replayed)
    return apply_actions(replayed.env, actions)


def branch(game_id: str, guid: str, s: int, actions: Iterable[str]) -> list[Outcome]:
    """Replay ``guid`` to moment ``s`` from scratch, then apply ``actions`` (D6, D7)."""
    return branch_lines(game_id, guid, io.load_lines(game_id, guid), s, actions)

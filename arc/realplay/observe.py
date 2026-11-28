"""What the Standard harness shows after a step, and how two outcomes differ (SPEC D3, D7).

**D3. Shown frames.** ``shown_frames(frames)`` is ``MultimodalAgent.interpolate_frames`` of
the pinned harness with ``MAX_ANIMATION_FRAMES = 7`` (``arc/upstream/benchmarking/agent.py``
L72 sets the default, L344-354 hold the method at commit 4ca00e6; the spec cites L346-356,
the method's body). A step with n <= 7 frames shows all of them. Otherwise it shows the 7
frames at indices ``round(i * (n - 1) / 6)``, i = 0..6, with Python's ``round`` (banker's
rounding on .5, as in the harness). An empty frame list (the engine returns none for an
action taken after GAME_OVER or WIN) shows nothing. The harness also lets a model config
override the 7 (``agent.py`` L134-136). The spec fixes 7, so this module does too.

**D7, status.** ``status(frame_data)`` is the pair ``(state name, levels_completed)``, the
first two lines of every observation (``agent.py`` L359-362: ``State: {state.name}`` and
``Levels completed: {levels_completed}``). It accepts a recording line's ``data`` dict or the
engine's ``FrameData`` / ``FrameDataRaw``. The available-actions list is not part of the D7
status (it belongs to the separate D5 status-line check).

**D7, outcomes.** ``outcome(label, frame_data)`` keeps what the harness would show after one
action: the label, the status, the raw frame count and the shown frames (as numpy arrays).
``compare_outcomes(a, b)`` takes two equally long outcome sequences, produced by applying the
same actions to two states, and classifies each step:

1. ``game status differs``: the statuses differ. This is checked first.
2. ``frame count only``: the shown-frame counts differ and every frame they have in common
   (index 0..min-1) is equal.
3. ``edge rows only, one cell``: over all shown frames in common, the set of differing
   (row, column) positions has exactly one member, in row 0, 1, 62 or 63.
4. ``elsewhere``: any other difference.

``none`` means the step's status and shown-frame lists are equal. The result records the
first differing step (0-based index into the sequence) and its class, the class at the last
step, and for both of those steps the count of differing positions and the two shown-frame
counts.

Resolved ambiguities (reported to the caller):

- D7-a. "Differing positions" is the union over all common shown frames of the (row, column)
  cells where the two frames differ, so a cell that differs in several frames counts once.
- D7-b. Two common frames of different shapes (never seen from the engine, which always
  renders 64x64) differ everywhere: the step is ``elsewhere`` and the positions count is the
  cell count of the larger frame.
- D7-c. A step whose shown-frame counts differ and whose common frames also differ is
  classified by the common frames (class 3 or 4), since class 2 requires the common frames
  to be equal. A step where one side shows no frames at all is ``frame count only``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

MAX_ANIMATION_FRAMES = 7
EDGE_ROWS = frozenset({0, 1, 62, 63})

NONE = "none"
STATUS = "game status differs"
FRAME_COUNT = "frame count only"
EDGE_ONE_CELL = "edge rows only, one cell"
ELSEWHERE = "elsewhere"
CLASSES = (STATUS, FRAME_COUNT, EDGE_ONE_CELL, ELSEWHERE, NONE)


def shown_indices(n: int, target: int = MAX_ANIMATION_FRAMES) -> list[int]:
    """Indices of the frames the harness shows out of n (D3; ``agent.py`` L344-354)."""
    if n <= target:
        return list(range(n))
    if target == 1:
        return [n - 1]
    return [round(i * (n - 1) / (target - 1)) for i in range(target)]


def shown_frames(frames: Sequence[Any]) -> list:
    """The frames of one step that the Standard harness shows (D3)."""
    frames = list(frames)
    return [frames[i] for i in shown_indices(len(frames))]


def _get(frame_data: Any, key: str) -> Any:
    if isinstance(frame_data, dict):
        return frame_data[key]
    return getattr(frame_data, key)


def status(frame_data: Any) -> tuple[str, int]:
    """``(state name, levels_completed)`` of a recording ``data`` dict or engine frame (D7)."""
    state = _get(frame_data, "state")
    name = state.name if hasattr(state, "name") else str(state)
    return name, int(_get(frame_data, "levels_completed"))


def frames_of(frame_data: Any) -> list[np.ndarray]:
    """The frame list of a recording ``data`` dict or engine frame, as numpy arrays."""
    return [np.asarray(f) for f in (_get(frame_data, "frame") or [])]


@dataclass(frozen=True)
class Outcome:
    """What the harness would show after one action (D7)."""

    label: str
    status: tuple[str, int]
    n_frames: int                    # frames the engine returned
    shown: tuple[np.ndarray, ...]    # the D3 thinning of them

    @property
    def n_shown(self) -> int:
        return len(self.shown)


def outcome(label: str, frame_data: Any) -> Outcome:
    frames = frames_of(frame_data)
    return Outcome(label=label, status=status(frame_data), n_frames=len(frames),
                   shown=tuple(shown_frames(frames)))


def _diff_positions(fa: np.ndarray, fb: np.ndarray) -> set[tuple[int, int]] | None:
    """Differing (row, col) cells of two frames, or None when the shapes differ (D7-b)."""
    if fa.shape != fb.shape:
        return None
    rows, cols = np.nonzero(fa != fb)
    return set(zip(rows.tolist(), cols.tolist(), strict=True))


def classify_step(a: Outcome, b: Outcome) -> dict:
    """The D7 class of one step, with its differing-positions count and shown counts."""
    common = min(a.n_shown, b.n_shown)
    positions: set[tuple[int, int]] = set()
    shape_mismatch_cells = 0
    for fa, fb in zip(a.shown[:common], b.shown[:common], strict=True):
        diff = _diff_positions(fa, fb)
        if diff is None:
            shape_mismatch_cells = max(shape_mismatch_cells, fa.size, fb.size)
        else:
            positions |= diff
    n_positions = max(len(positions), shape_mismatch_cells)
    if a.status != b.status:
        cls = STATUS
    elif n_positions == 0:
        cls = NONE if a.n_shown == b.n_shown else FRAME_COUNT
    elif (shape_mismatch_cells == 0 and len(positions) == 1
          and next(iter(positions))[0] in EDGE_ROWS):
        cls = EDGE_ONE_CELL
    else:
        cls = ELSEWHERE
    return {"class": cls, "n_positions": n_positions, "n_shown": [a.n_shown, b.n_shown]}


def compare_outcomes(a: Sequence[Outcome], b: Sequence[Outcome]) -> dict:
    """Compare two outcome sequences of the same actions (D7).

    Returns ``first_step`` (None when no step differs), ``first_class``, ``last_class``,
    ``first_n_positions`` / ``last_n_positions``, ``first_n_shown`` / ``last_n_shown``
    (``[a, b]``), ``n_steps`` and ``classes`` (the class of every step).
    """
    if len(a) != len(b):
        raise ValueError(f"outcome sequences differ in length: {len(a)} != {len(b)}")
    if not a:
        raise ValueError("empty outcome sequences")
    for oa, ob in zip(a, b, strict=True):
        if oa.label != ob.label:
            raise ValueError(f"different actions compared: {oa.label!r} vs {ob.label!r}")
    steps = [classify_step(oa, ob) for oa, ob in zip(a, b, strict=True)]
    first = next((i for i, st in enumerate(steps) if st["class"] != NONE), None)
    last = steps[-1]
    out = {
        "n_steps": len(steps),
        "classes": [st["class"] for st in steps],
        "first_step": first,
        "first_class": NONE if first is None else steps[first]["class"],
        "first_n_positions": 0 if first is None else steps[first]["n_positions"],
        "first_n_shown": None if first is None else steps[first]["n_shown"],
        "last_class": last["class"],
        "last_n_positions": last["n_positions"],
        "last_n_shown": last["n_shown"],
    }
    return out

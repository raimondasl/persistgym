"""History items, depth, the 13-frame window and the status line (SPEC.md D4, D5).

Everything here works on a recording's own lines (``arc.realplay.io.load_lines``): no engine,
no network. A moment is ``(lines, s)``: the state after line ``s`` (D1).

**D3 (used here, implemented locally).** The shown frames of a step are
``MultimodalAgent.interpolate_frames`` with ``MAX_ANIMATION_FRAMES = 7``
(``arc/upstream/benchmarking/agent.py:344-354``, the class default at ``agent.py:72``): all
frames when there are at most 7, else the frames at ``round(i * (n - 1) / 6)``, i = 0..6, with
Python's ``round``. ``observe.py`` owns D3 for the verifier; this module keeps its own copy so
it does not depend on the engine side, and ``tests/test_history.py`` pins the indices.

**D4. Items and depth.** The history of moment ``s`` is the flat list of items, oldest first:
for each step ``t = 0..s``, one item ``(label of step t, frame)`` per shown frame of step t,
in order. ``depth`` is the number of newest items equal in both histories, compared newest
first and stopping at the first difference. Frames are compared exactly (nested-list
equality, so a shape difference is a difference). ``depth_frames`` is the same count with the
labels ignored. Labels come from ``io.label`` (D2).

**D5. Window, matched, lost.** For W = 13, a moment's window is its newest whole steps whose
shown frames total at most W; the newest step always counts. ``window_items`` is the number
of items in those steps. A moment is matched when ``depth >= window_items`` and lost when
``window_items`` is less than its whole history's item count. A pair counts when at least
one moment is Standard-harness (``harness == "standard"``), matched and lost.

- *Harness-faithful variant.* In the harness the reply that chose the oldest window step's
  action was trimmed together with the observation before it (``_trim_oldest_turn``,
  ``agent.py:1105-1124``, removes a user turn and the assistant reply after it), so that
  step's label is not in context. Resolution **D5-a**: ``window_items(..., faithful=True)``
  returns the number of window items whose labels still count (the items of every window
  step except the oldest), and a moment is faithful-matched when
  ``depth >= window_items(faithful=True)`` *and* ``depth_frames >= window_items``. Because
  both depths are counted contiguously from the newest item, this is exactly "the window's
  items are equal, with the oldest window step compared on frames only". It is reported
  beside the primary definition, never in place of it.
- *Status line.* ``status(lines, s)`` is what ``build_frame_content`` (``agent.py:356-386``)
  prints around the frames of the observation of line ``s``: ``State`` (``data.state``),
  ``Levels completed`` (``data.levels_completed``) and the available actions as
  ``_get_actions`` (``agent.py:315-331``) builds them from ``data.available_actions``.
  ``_get_actions`` inserts RESET first when it is not listed and
  ``is_reset_a_valid_action()`` holds, and removes it when that is false.
  ``is_reset_a_valid_action`` (``benchmarking/base.py:158-159``) is
  ``action_counter > 0 and _previous_action != RESET``. Resolution **D5-b** (how a recording
  gives both): the opening RESET of line 0 is made by ``Arcade.make()`` before the agent
  loop (``arc/public/sessions.py`` docstring: the level counters exclude it), so when the
  harness builds the observation of line ``s`` its ``action_counter`` is ``s`` (one
  increment per loop iteration, ``base.py:110``, one recorded line per action) and its
  ``_previous_action`` is the action of line ``s`` for ``s >= 1`` (set for every action,
  forced RESETs included, in ``do_action_request``, ``agent.py:715``) and ``None`` at
  ``s = 0``. So RESET is valid exactly when ``s >= 1`` and line ``s``'s action is not RESET.
  This cannot be reproduced if a step's action produced no recorded line (``take_action``
  returning no frame still increments the counter); nothing in a recording shows that, so
  it is assumed not to happen. The action ids map to names as ``GameAction`` does
  (RESET = 0, ACTIONn = n; checked against ``arcengine`` 0.9.3 in the tests). The status
  line is a separate check, not part of D4. The ``New Level:`` marker that
  ``build_frame_content`` puts before the last frame after a level rise (``agent.py:366-370``)
  is not part of the status line and is not compared here.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from arc.realplay import io

MAX_ANIMATION_FRAMES = 7        # agent.py:72
WINDOW_FRAMES = 13              # D5
STANDARD = "standard"           # the pair list's harness value for the Standard harness
ACTION_NAMES = {0: "RESET", **{i: f"ACTION{i}" for i in range(1, 8)}}   # GameAction ids
COMPLEX_ACTIONS = frozenset({"ACTION6"})   # GameAction.is_complex()

Item = tuple[str, list]


def shown_indices(n: int, target: int = MAX_ANIMATION_FRAMES) -> list[int]:
    """D3: the indices of the frames shown out of ``n`` (``agent.py:344-354``)."""
    if n <= target:
        return list(range(n))
    if target == 1:
        return [n - 1]
    return [round(i * (n - 1) / (target - 1)) for i in range(target)]


def shown(frames: Sequence) -> list:
    """D3: the shown frames of one step's frame list."""
    return [frames[i] for i in shown_indices(len(frames))]


def _check_moment(lines: Sequence[dict], s: int) -> None:
    if not 0 <= s < len(lines):
        raise IndexError(f"moment {s} outside a recording of {len(lines)} lines")


def step_sizes(lines: Sequence[dict], s: int) -> list[int]:
    """Shown frames per step ``t = 0..s``."""
    _check_moment(lines, s)
    return [len(shown_indices(len(lines[t]["data"]["frame"]))) for t in range(s + 1)]


def items(lines: Sequence[dict], s: int) -> list[Item]:
    """D4: the history of moment ``s``, oldest first, as ``(label, frame)`` items."""
    _check_moment(lines, s)
    out: list[Item] = []
    for t in range(s + 1):
        lab = io.label(lines[t])
        out.extend((lab, f) for f in shown(lines[t]["data"]["frame"]))
    return out


def _newest_first(lines: Sequence[dict], s: int) -> Iterator[Item]:
    for t in range(s, -1, -1):
        lab = io.label(lines[t])
        for f in reversed(shown(lines[t]["data"]["frame"])):
            yield lab, f


def depth(lines_a: Sequence[dict], s_a: int, lines_b: Sequence[dict],
          s_b: int) -> tuple[int, int]:
    """D4: ``(depth, depth_frames)`` between moment ``s_a`` of A and ``s_b`` of B."""
    _check_moment(lines_a, s_a)
    _check_moment(lines_b, s_b)
    d = df = 0
    labels_equal = True
    for (la, fa), (lb, fb) in zip(_newest_first(lines_a, s_a), _newest_first(lines_b, s_b)):
        if fa != fb:
            break
        df += 1
        if labels_equal and la == lb:
            d += 1
        else:
            labels_equal = False
    return d, df


def window_steps(lines: Sequence[dict], s: int, W: int = WINDOW_FRAMES) -> list[int]:
    """D5: the window's step indices, oldest first (newest whole steps with <= W frames)."""
    sizes = step_sizes(lines, s)
    steps = [s]
    total = sizes[s]
    for t in range(s - 1, -1, -1):
        if total + sizes[t] > W:
            break
        total += sizes[t]
        steps.append(t)
    return steps[::-1]


def window_items(lines: Sequence[dict], s: int, W: int = WINDOW_FRAMES,
                 faithful: bool = False) -> int:
    """D5: the items in the window; with ``faithful``, those whose labels count (D5-a)."""
    sizes = step_sizes(lines, s)
    steps = window_steps(lines, s, W)
    if faithful:
        steps = steps[1:]
    return sum(sizes[t] for t in steps)


def available_actions(lines: Sequence[dict], s: int) -> list[str]:
    """The action list ``_get_actions`` builds for the observation of line ``s`` (D5-b)."""
    _check_moment(lines, s)
    return build_actions(lines[s]["data"].get("available_actions") or [], reset_valid(lines, s))


def reset_valid(lines: Sequence[dict], s: int) -> bool:
    """``is_reset_a_valid_action()`` when the harness shows the observation of line ``s``."""
    return s >= 1 and io.action_input(lines[s])["id"] not in ("RESET", 0)


def build_actions(available_ids: Sequence[int], valid_reset: bool) -> list[str]:
    """``_get_actions`` (``agent.py:315-331``): ids to names, RESET inserted or removed."""
    names = [ACTION_NAMES[int(a)] for a in available_ids]
    if "RESET" not in names and valid_reset:
        names.insert(0, "RESET")
    if not valid_reset:
        names = [n for n in names if n != "RESET"]
    return names


def status(lines: Sequence[dict], s: int) -> dict:
    """The status line of moment ``s``: State, Levels completed, available actions (D5)."""
    _check_moment(lines, s)
    data = lines[s]["data"]
    return {"state": data["state"], "levels_completed": data["levels_completed"],
            "actions": available_actions(lines, s)}


def available_actions_text(actions: Sequence[str]) -> str:
    """``_build_available_actions_text`` (``agent.py:333-340``) for a list of names."""
    out = []
    for name in actions:
        if name in COMPLEX_ACTIONS:
            out.append(f"- {name} x y  (where x and y are integers 0-63)")
        else:
            out.append(f"- {name}")
    return "\n".join(out)


def moment_window(lines: Sequence[dict], s: int, d: int, d_frames: int,
                  harness: str | None = None, W: int = WINDOW_FRAMES) -> dict:
    """D5 for one moment, given the pair's depths."""
    sizes = step_sizes(lines, s)
    steps = window_steps(lines, s, W)
    n_win = sum(sizes[t] for t in steps)
    n_lab = sum(sizes[t] for t in steps[1:])
    total = sum(sizes)
    matched = d >= n_win
    matched_faithful = d >= n_lab and d_frames >= n_win
    lost = n_win < total
    std = harness == STANDARD if harness is not None else None
    return {
        "s": s, "harness": harness, "window_steps": len(steps), "window_items": n_win,
        "window_label_items": n_lab, "history_items": total, "matched": matched,
        "matched_faithful": matched_faithful, "lost": lost,
        "matched_moment": None if std is None else bool(std and matched and lost),
        "matched_moment_faithful": (
            None if std is None else bool(std and matched_faithful and lost)),
    }


def matched_and_lost(lines_a: Sequence[dict], s_a: int, lines_b: Sequence[dict], s_b: int,
                     harnesses: tuple[str, str] | None = None,
                     W: int = WINDOW_FRAMES) -> dict:
    """D4 + D5 for a pair's two moments.

    Returns the depths, one ``moment_window`` dict per moment, the pair's ``counts`` and
    ``counts_faithful`` (None unless ``harnesses`` gives each moment's harness), and the
    status-line check (``status`` per moment and ``status_equal``).
    """
    d, df = depth(lines_a, s_a, lines_b, s_b)
    ha, hb = harnesses if harnesses is not None else (None, None)
    ma = moment_window(lines_a, s_a, d, df, ha, W)
    mb = moment_window(lines_b, s_b, d, df, hb, W)
    sa, sb = status(lines_a, s_a), status(lines_b, s_b)
    if harnesses is None:
        counts = counts_faithful = None
    else:
        counts = bool(ma["matched_moment"] or mb["matched_moment"])
        counts_faithful = bool(ma["matched_moment_faithful"] or mb["matched_moment_faithful"])
    return {"W": W, "depth": d, "depth_frames": df, "moments": [ma, mb], "counts": counts,
            "counts_faithful": counts_faithful, "status": [sa, sb], "status_equal": sa == sb}

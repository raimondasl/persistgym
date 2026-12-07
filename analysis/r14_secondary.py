"""R14's two other secondary readings, read from the run recordings ($0, exploratory).

Run: ``uv run python -m analysis.r14_secondary [--r14 DIR] [--raw-root DIR] [--no-write]``.
It reads files only and writes ``results/r14_secondary/<UTC>/summary.json``, ``summary.md``
and ``meta.json``. Nothing here is a test of significance, and nothing is ranked.

**What is registered.** `PREREG.md` §17.14 (Analysis, Secondary readings) lists two readings
that `analysis/r14.py` does not compute: "Whether S1's summaries keep the move log, a $0
reading of the recordings", and "The window and notes in this study's own S0 recordings, read
with `arc/realplay`". It registers no method for them.

**When the method was written.** On 2026-12-06, after R14's outcomes were seen (reading 3:
S0 cleared level 1 in 0 of 3 counted runs, S1 in 3 of 3) and before this script was run on
the recordings. Both readings are therefore exploratory. Seen before it was written: R14's
outcomes and run records, one S1 summary (seed 3's tenth, which lists the controls and the
block's position in prose) and one S0 request (seed 103's step 50, which held one step and no
earlier reply).

**Inputs.**
- The counted runs as ``analysis.r14``'s FINAL output lists them (``--r14``, default
  `R14_OUTPUT`): its ``summary.json`` runs with ``counted`` true. S1 has 3, S0 3 and S4 1.
- For each run, the harness files the launcher copied to
  ``<raw root>/<run_id>/harness/`` (``--raw-root``, default ``results/raw/arc_g50t``,
  gitignored and local): ``step_NNN.json``, one per action (the request sent as
  ``messages_sent``, the reply, ``parsed_action`` and ``usage``), and ``compaction_NNN.json``,
  one per summary call (``before_step`` and ``summary``). A run without its harness folder is
  refused. Each run's input files are hashed: SHA-256 over the step files, then the summary
  files, each group in name order, adding for each file its name, a NUL byte, its bytes and a
  NUL byte.

**Reading 1, S1's summaries and the move log** (S1's 3 counted runs, and S4's one run beside
them, described only, since the Provider Adapter also summarizes on G50T).
- **The move log before a summary** is the parsed actions of steps 1 to b - 1, where b is its
  ``before_step``. The summary is made before step b's call, and step t's action is played at
  step t.
- **Mentions** are the action labels in the summary's text, in order: ``RESET`` and
  ``ACTION1`` to ``ACTION7``, as whole words, case-sensitive, as the harness writes them.
  Labels on a legend line are left out. A legend line, after leading spaces, list markers
  (``-``, ``*``, ``+`` or a number and ``.``) and the characters `` ` ``, ``*``, ``#`` and
  ``|``, starts with a label followed, after spaces, `` ` `` and ``*``, by ``:``, ``=``, ``→``
  or ``->``. Such lines define the controls (for example "- `ACTION1`: UP"), not moves.
- **Kept suffix k:** the largest k such that the log's last k actions appear, in order, as k
  consecutive mentions. k is 0 when the newest action is not named.
- **Full log:** k equals the log's length.
- **New moves:** the actions since the previous summary's ``before_step`` (every action, for
  a run's first summary). A summary **keeps its new moves** when k is at least their count.
- **The mention bound:** a summary with m mentions can list at most m actions exactly.
- **What this match is** (corrected on 2026-12-06 after the first run, see Changes below).
  It is a string match on labels, and it can err both ways. It misses moves a summary keeps in
  words ("moved right three times", a chain of positions). It also counts labels in plans and
  next steps, and in control lists that the legend rule does not catch (for example
  "Controls: `ACTION1` (UP), ..."), and these can complete a kept suffix with moves the
  summary does not record as played. So the kept suffix, "keeps its new moves" and "the
  newest action's label appears" are not bounds. Only the full-log count cannot be too low
  for moves written as labels. It reads the summaries only, not whether the model later used
  them.

**Reading 1b, the S1 summaries read by meaning** (``--read``, default `READ_FILE`, added on
2026-12-06 after the first run, see Changes below). The label match cannot see moves kept in
words, so every S1 summary was also read in full and coded by hand in a committed file: what
move record it keeps (A the full log, B all moves but one, C a per-move record of the current
attempt only, since the latest RESET, ACTION5 rewind or restart, D only the last one to four
moves and the position) and how it names the newest move (done, plan or ambiguous). The file
states its rule and who coded it. This script only counts the codes, per run and pooled, and
sets them beside each summary's log length. A file that does not code exactly the counted S1
runs' summaries is refused.

**Reading 2, S0's window and notes** (S0's 3 counted runs), read from the requests
themselves, which hold exactly what the model was shown.
- **A call** is a step with a reply (``assistant_response`` not null) and a non-zero
  ``usage.prompt_tokens``. The harness's automatic RESET after a game over makes no call and
  is left out, and so are its counts below.
- **Per call:** steps held = the request's user turns (one per step's observation), replies
  held = its assistant turns (the model's earlier replies, between them), frames held = the
  ``Frame N:`` headers in its user turns, and characters = the summed length of its messages'
  content. S0 drops the oldest turns once the conversation passes 175,000 characters (§17.14).
- **Notes in context** (`arc/realplay` SPEC D11): a reply's notes are
  ``arc.realplay.context.notes_text(reply)``, its text without its action-label-only lines.
  A call has notes in context when some reply it holds has at least
  ``arc.realplay.context.NOTES_MIN_CHARS`` (40) characters of notes.
- **Route A's window rule beside it** (an extra reading). SPEC D5 takes a Standard call's
  window as the newest whole steps whose shown frames total at most W = 13
  (``arc.realplay.history.window_steps``). It is applied here to each step's shown frames as
  this run's own requests show them: step t's observation is the newest user turn of the call
  at step t + 1. The two agree at a call when D5's step count equals the steps held. The step
  before an automatic RESET is no call's newest user turn, since the RESET makes no call, so a
  call whose D5 window reaches that step is not compared, and is counted.
- **The same rule with every held turn** (``d5_all``, added on 2026-12-06 after the first
  run, see Changes below). The call after an automatic RESET still holds that step's
  observation as an older user turn. Here each step's shown frames come from any call that
  holds it: the call at step n with h user turns holds steps n - h to n - 1, in order. A step
  held with two different frame counts is refused.
- **Beside, described only** (from §17.14, not recomputed here): in each of five other model
  settings' published G50T Standard runs the median call held 1 step and 7 frames (route A),
  and Gemini 3.8 Flash's own published high-thinking Standard run held one step at 47.9% of
  its measured calls, with a median of 2 steps and 8 frames (change 8).

**Changes after the first run** (all on 2026-12-06, none to the counts above unless named).
- The shares are kept to six places, so a printed percentage is rounded once (commit 6a3264a,
  before the kept output was made).
- An independent re-derivation and code review of the first kept output found that the label
  match is not a lower bound (What this match is, now corrected), that the summary table's
  "Last action named" column named only whether the label appears (renamed, and its count is
  ``n_newest_label_appears``), that the digest was described wrongly (now described as the
  code does it), and that the step before an automatic RESET is held by a later call. The last
  finding added ``d5_all``, reported beside the method's ``d5``, which is unchanged.
- The same check read every S1 summary in full. Its codes became Reading 1b's file, which
  this script counts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path

if __package__ in (None, ""):  # script form: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arc.realplay import context, history
from common import runmeta

REPO_ROOT = Path(__file__).resolve().parents[1]
R14_OUTPUT = Path("results/r14/20261206T041841Z")
RAW_ROOT = Path("results/raw/arc_g50t")
READ_FILE = Path("results/r14_secondary/read/s1_summaries_read.json")
RECORDS = ("A", "B", "C", "D")
NEWEST = ("done", "plan", "ambiguous")
EXPERIMENT = "r14_secondary"
S0_CAP_CHARS = 175_000

_LABEL = re.compile(r"\b(RESET|ACTION[1-7])\b")
_LEGEND = re.compile(
    r"^[\s`*#|]*(?:(?:[-*+]|\d+\.)\s+)?[\s`*#|]*(?:RESET|ACTION[1-7])[\s`*]*(?::|=|→|->)")
_FRAME = re.compile(r"^Frame \d+:", re.MULTILINE)


class Refused(Exception):
    """The inputs are not what this script reads; nothing is written."""


# ── inputs ─────────────────────────────────────────────────────────────────────


def counted_runs(r14_dir: Path) -> dict[str, list[str]]:
    """The counted run IDs per arm from ``analysis.r14``'s FINAL ``summary.json``."""
    path = r14_dir / "summary.json"
    if not path.is_file():
        raise Refused(f"no {path}")
    summary = json.loads(path.read_text(encoding="utf-8"))
    if summary.get("status") != "FINAL":
        raise Refused(f"{path} is not FINAL ({summary.get('status')!r})")
    out: dict[str, list[str]] = {"S0": [], "S1": [], "S4": []}
    for run in summary["runs"]:
        if run.get("counted") and run.get("arm") in out:
            out[run["arm"]].append(run["run_id"])
    return {arm: sorted(ids) for arm, ids in out.items()}


def _numbered(folder: Path, stem: str) -> list[Path]:
    files = sorted(folder.glob(f"{stem}_*.json"))
    return [p for p in files if re.fullmatch(rf"{stem}_\d+\.json", p.name)]


def load_run(raw_root: Path, run_id: str) -> dict:
    """A run's step and summary records, in order, and a digest of the files read."""
    folder = raw_root / run_id / "harness"
    if not folder.is_dir():
        raise Refused(f"no harness folder for {run_id} under {raw_root}")
    step_files = _numbered(folder, "step")
    comp_files = _numbered(folder, "compaction")
    if not step_files:
        raise Refused(f"{run_id}: no step files")
    digest = hashlib.sha256()
    steps, comps = [], []
    for p in step_files + comp_files:
        data = p.read_bytes()
        digest.update(p.name.encode() + b"\0" + data + b"\0")
        (steps if p.name.startswith("step_") else comps).append(json.loads(data))
    numbers = [int(s["step"]) for s in steps]
    if numbers != list(range(1, len(steps) + 1)):
        raise Refused(f"{run_id}: step files are not numbered 1..{len(steps)}")
    comps.sort(key=lambda c: int(c["before_step"]))
    return {"run_id": run_id, "steps": steps, "compactions": comps,
            "sha256": digest.hexdigest(), "n_step_files": len(step_files),
            "n_compaction_files": len(comp_files)}


# ── reading 1: summaries and the move log ──────────────────────────────────────


def mentions(text: str) -> list[str]:
    """The action labels a summary names, in order, legend lines left out."""
    out: list[str] = []
    for line in text.splitlines():
        if _LEGEND.match(line):
            continue
        out.extend(_LABEL.findall(line))
    return out


def kept_suffix(log: list[str], named: list[str]) -> int:
    """The largest k such that log[-k:] appears as k consecutive items of ``named``."""
    best = 0
    for k in range(1, min(len(log), len(named)) + 1):
        tail = log[-k:]
        if any(named[i:i + k] == tail for i in range(len(named) - k + 1)):
            best = k
        else:
            break
    return best


def summary_rows(run: dict) -> list[dict]:
    actions = [str(s.get("parsed_action")) for s in run["steps"]]
    rows, prev = [], 1
    for c in run["compactions"]:
        b = int(c["before_step"])
        log = actions[:b - 1]
        named = mentions(c.get("summary") or "")
        k = kept_suffix(log, named)
        new = b - prev
        rows.append({"compaction": int(c["compaction"]), "before_step": b,
                     "n_log": len(log), "n_new": new, "n_mentions": len(named),
                     "kept_suffix": k, "full_log": k == len(log), "keeps_new": k >= new,
                     "summary_chars": len(c.get("summary") or "")})
        prev = b
    return rows


def _share(n: int, d: int) -> float | None:
    # six places, so that a one-decimal percentage printed from it is not rounded twice
    return round(n / d, 6) if d else None


def _median(values: list) -> float | None:
    return statistics.median(values) if values else None


def summarize_summaries(rows: list[dict]) -> dict:
    n = len(rows)
    return {
        "n_summaries": n,
        "n_full_log": sum(r["full_log"] for r in rows),
        "n_keeps_new": sum(r["keeps_new"] for r in rows),
        "n_newest_label_appears": sum(r["kept_suffix"] >= 1 for r in rows),
        "share_full_log": _share(sum(r["full_log"] for r in rows), n),
        "share_keeps_new": _share(sum(r["keeps_new"] for r in rows), n),
        "median_kept_suffix": _median([r["kept_suffix"] for r in rows]),
        "median_n_log": _median([r["n_log"] for r in rows]),
        "median_n_new": _median([r["n_new"] for r in rows]),
        "median_n_mentions": _median([r["n_mentions"] for r in rows]),
        "n_mentions_below_log": sum(r["n_mentions"] < r["n_log"] for r in rows),
        "last_summary": rows[-1] if rows else None,
    }


def read_counts(path: Path, summaries: dict) -> dict:
    """Reading 1b: count the hand codes of ``path`` against the S1 summaries' rows."""
    if not path.is_file():
        raise Refused(f"no {path}")
    coded = json.loads(path.read_text(encoding="utf-8"))
    want = {(rid, r["compaction"]): r for rid, s in summaries.items() if s["arm"] == "S1"
            for r in s["rows"]}
    got = {}
    for row in coded["rows"]:
        key = (row["run_id"], int(row["compaction"]))
        if key in got:
            raise Refused(f"{path}: {key} coded twice")
        if row["record"] not in RECORDS or row["newest"] not in NEWEST:
            raise Refused(f"{path}: {key} has an unknown code")
        got[key] = row
    if set(got) != set(want):
        raise Refused(f"{path} does not code exactly the counted S1 summaries "
                      f"({len(set(want) - set(got))} missing, {len(set(got) - set(want))} "
                      f"extra)")

    def tally(keys) -> dict:
        keys = list(keys)
        n_log = {r: [want[k]["n_log"] for k in keys if got[k]["record"] == r] for r in RECORDS}
        return {"n": len(keys),
                "record": {r: len(n_log[r]) for r in RECORDS},
                "newest": {x: sum(got[k]["newest"] == x for k in keys) for x in NEWEST},
                "record_n_log_max": {r: (max(v) if v else None) for r, v in n_log.items()},
                "n_log_over_8": sum(want[k]["n_log"] > 8 for k in keys),
                "n_log_over_8_A_or_B": sum(want[k]["n_log"] > 8
                                           and got[k]["record"] in ("A", "B") for k in keys)}

    runs = sorted({k[0] for k in want})
    return {"file": str(path).replace("\\", "/"), "who": coded.get("who"),
            "rule": coded.get("rule"),
            "per_run": {rid: tally(k for k in want if k[0] == rid) for rid in runs},
            "pooled": tally(want)}


# ── reading 2: S0's window and notes ───────────────────────────────────────────


def is_call(step: dict) -> bool:
    usage = step.get("usage") or {}
    return step.get("assistant_response") is not None and int(usage.get("prompt_tokens") or 0) > 0


def request_counts(step: dict) -> dict:
    msgs = step.get("messages_sent") or []
    users = [m for m in msgs if m.get("role") == "user"]
    replies = [m for m in msgs if m.get("role") == "assistant"]
    for m in msgs:
        if not isinstance(m.get("content"), str):
            raise Refused(f"step {step.get('step')}: a message whose content is not text")
    notes = [len(context.notes_text(m["content"])) for m in replies]
    turn_frames = [len(_FRAME.findall(m["content"])) for m in users]
    return {"steps_held": len(users), "replies_held": len(replies),
            "frames_held": sum(turn_frames), "turn_frames": turn_frames,
            "newest_frames": turn_frames[-1] if users else 0,
            "chars": sum(len(m["content"]) for m in msgs),
            "notes_lengths": notes,
            "has_notes": any(n >= context.NOTES_MIN_CHARS for n in notes)}


def d5_steps(sizes: dict[int, int], t_newest: int) -> int | None:
    """D5's step count at a call whose newest observation is step ``t_newest``; None when a
    needed step's size is unknown."""
    if t_newest not in sizes:
        return None
    lines = []
    for t in range(t_newest + 1):
        if t not in sizes:
            lines.append(None)
        else:
            lines.append({"data": {"frame": [None] * sizes[t]}})
    # window_steps walks back from the newest step and stops at the first step that would
    # pass W, so only the steps it reaches need a size.
    total, k = sizes[t_newest], 1
    for t in range(t_newest - 1, -1, -1):
        if lines[t] is None:
            return None
        if total + sizes[t] > history.WINDOW_FRAMES:
            break
        total += sizes[t]
        k += 1
    known = [ln if ln is not None else {"data": {"frame": []}} for ln in lines]
    via_realplay = len(history.window_steps(known, t_newest))
    if via_realplay != k:  # the walk above and arc/realplay's D5 must agree
        raise AssertionError(f"D5 mismatch at step {t_newest}: {k} != {via_realplay}")
    return k


def window_rows(run: dict) -> list[dict]:
    steps = run["steps"]
    calls = [s for s in steps if is_call(s)]
    # step t's observation (t = 0 is the opening observation) is the newest user turn of the
    # call at step t + 1
    sizes = {}
    sizes_all: dict[int, int] = {}   # d5_all: from every held user turn (docstring)
    counts = {}
    for s in calls:
        n = int(s["step"])
        c = request_counts(s)
        counts[n] = c
        sizes[n - 1] = c["newest_frames"]
        h = c["steps_held"]
        for j, f in enumerate(c["turn_frames"]):
            t = n - h + j
            if sizes_all.setdefault(t, f) != f:
                raise Refused(f"{run['run_id']}: step {t} held with {sizes_all[t]} and {f} "
                              f"frames")
    rows = []
    for s in calls:
        n = int(s["step"])
        c = counts[n]
        d5 = d5_steps(sizes, n - 1)
        d5_all = d5_steps(sizes_all, n - 1)
        rows.append({"step": n, **{k: c[k] for k in ("steps_held", "replies_held",
                                                     "frames_held", "chars", "has_notes")},
                     "max_notes": max(c["notes_lengths"]) if c["notes_lengths"] else 0,
                     "d5_steps": d5,
                     "d5_agrees": None if d5 is None else d5 == c["steps_held"],
                     "d5_all_steps": d5_all,
                     "d5_all_agrees": None if d5_all is None else d5_all == c["steps_held"]})
    return rows


def _stats(values: list[int]) -> dict | None:
    if not values:
        return None
    s = sorted(values)
    return {"median": statistics.median(s), "min": s[0], "max": s[-1], "n": len(s)}


def summarize_window(rows: list[dict]) -> dict:
    n = len(rows)
    steps = [r["steps_held"] for r in rows]
    compared = [r for r in rows if r["d5_agrees"] is not None]
    compared_all = [r for r in rows if r["d5_all_agrees"] is not None]
    return {
        "n_calls": n,
        "steps_held": _stats(steps),
        "frames_held": _stats([r["frames_held"] for r in rows]),
        "chars": _stats([r["chars"] for r in rows]),
        "steps_held_counts": {str(k): steps.count(k) for k in sorted(set(steps))},
        "n_one_step": steps.count(1),
        "share_one_step": _share(steps.count(1), n),
        "n_with_reply": sum(r["replies_held"] >= 1 for r in rows),
        "n_notes_in_context": sum(r["has_notes"] for r in rows),
        "share_notes_in_context": _share(sum(r["has_notes"] for r in rows), n),
        "n_replies_not_steps_minus_one": sum(r["replies_held"] != r["steps_held"] - 1
                                             for r in rows),
        "n_over_cap": sum(r["chars"] > S0_CAP_CHARS for r in rows),
        "d5": {"n_compared": len(compared), "n_not_compared": n - len(compared),
               "n_agree": sum(r["d5_agrees"] for r in compared),
               "share_agree": _share(sum(r["d5_agrees"] for r in compared), len(compared)),
               "n_d5_more": sum(r["d5_steps"] > r["steps_held"] for r in compared),
               "n_d5_fewer": sum(r["d5_steps"] < r["steps_held"] for r in compared)},
        "d5_all": {"n_compared": len(compared_all), "n_not_compared": n - len(compared_all),
                   "n_agree": sum(r["d5_all_agrees"] for r in compared_all),
                   "share_agree": _share(sum(r["d5_all_agrees"] for r in compared_all),
                                         len(compared_all))},
    }


# ── the whole reading ──────────────────────────────────────────────────────────


def build(r14_dir: Path, raw_root: Path, read_file: Path | None = None) -> dict:
    runs = counted_runs(r14_dir)
    for arm, want in (("S0", 3), ("S1", 3), ("S4", 1)):
        if len(runs[arm]) != want:
            raise Refused(f"{arm}: {len(runs[arm])} counted runs, R14 registers {want}")
    loaded = {rid: load_run(raw_root, rid) for arm in runs for rid in runs[arm]}

    summaries = {}
    for arm in ("S1", "S4"):
        for rid in runs[arm]:
            rows = summary_rows(loaded[rid])
            summaries[rid] = {"arm": arm, **summarize_summaries(rows), "rows": rows}
    s1_rows = [r for rid in runs["S1"] for r in summaries[rid]["rows"]]
    read = read_counts(read_file, summaries) if read_file is not None else None

    windows = {}
    for rid in runs["S0"]:
        rows = window_rows(loaded[rid])
        n_steps = len(loaded[rid]["steps"])
        windows[rid] = {"n_steps": n_steps, "n_no_call": n_steps - len(rows),
                        **summarize_window(rows), "rows": rows}
    s0_rows = [r for rid in runs["S0"] for r in windows[rid]["rows"]]

    return {
        "prereg": "PREREG.md §17.14 (amendment R14), Analysis, Secondary readings",
        "exploratory": True,
        "method_written": "2026-12-06, after R14's outcomes were seen (module docstring)",
        "inputs": {"r14_output": str(r14_dir).replace("\\", "/"),
                   "raw_root": str(raw_root).replace("\\", "/"),
                   "runs": {rid: {"sha256": loaded[rid]["sha256"],
                                  "n_step_files": loaded[rid]["n_step_files"],
                                  "n_compaction_files": loaded[rid]["n_compaction_files"]}
                            for rid in sorted(loaded)}},
        "counted_runs": runs,
        "summaries": {"per_run": summaries, "s1_pooled": summarize_summaries(s1_rows)},
        "summaries_read": read,
        "s0_window": {"per_run": windows, "pooled": summarize_window(s0_rows)},
        "beside": {
            "route_a_other_settings": "median call 1 step and 7 frames in each of five "
                                      "settings' published G50T Standard runs (§17.14)",
            "gemini_published_standard": "one step at 47.9% of measured calls, median 2 "
                                         "steps and 8 frames (§17.14 change 8)"},
    }


def _pct(x: float | None) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def render_md(out: dict) -> str:
    L = ["# R14's secondary readings from the recordings (exploratory)", "",
         ("PREREG.md §17.14 registers these readings without a method. The method "
          "(`analysis/r14_secondary.py`) was written after R14's outcomes were seen. "
          "Descriptive only."), "",
         "## S1's summaries and the move log", "",
         ("A string match on action labels. It misses moves kept in words and counts labels "
          "in plans and in some control lists, so only the full-log column is a bound (for "
          "moves written as labels)."), "",
         ("| Run | Arm | Summaries | Full log | Keeps its new moves | Newest action's label "
          "appears | Median kept suffix | Median log length | Median mentions |"),
         "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for rid, s in out["summaries"]["per_run"].items():
        L.append(f"| {rid} | {s['arm']} | {s['n_summaries']} | {s['n_full_log']} | "
                 f"{s['n_keeps_new']} | {s['n_newest_label_appears']} | "
                 f"{s['median_kept_suffix']} | {s['median_n_log']} | "
                 f"{s['median_n_mentions']} |")
    p = out["summaries"]["s1_pooled"]
    pooled_s1 = (f"S1 pooled: {p['n_summaries']} summaries, {p['n_full_log']} keep the full "
                 f"log by label ({_pct(p['share_full_log'])}), {p['n_keeps_new']} match their "
                 f"new moves ({_pct(p['share_keeps_new'])}, plan lines included), "
                 f"{p['n_mentions_below_log']} name fewer labels than the log has actions.")
    L += ["", pooled_s1, ""]
    rd = out.get("summaries_read")
    if rd:
        L += ["### Read by meaning (a hand coding, `" + rd["file"] + "`)", "",
              ("Record kept: A the full log, B all moves but one, C the current attempt's "
               "moves only, D the last few moves and the position. Newest move: named as "
               "done, only as the plan, or ambiguous."), "",
              "| Run | Summaries | A | B | C | D | Done | Plan | Ambiguous | Longest log coded A |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for rid, t in [*rd["per_run"].items(), ("pooled", rd["pooled"])]:
            rec, nw = t["record"], t["newest"]
            L.append(f"| {rid} | {t['n']} | {rec['A']} | {rec['B']} | {rec['C']} | {rec['D']} "
                     f"| {nw['done']} | {nw['plan']} | {nw['ambiguous']} | "
                     f"{t['record_n_log_max']['A']} |")
        p2 = rd["pooled"]
        L += ["", (f"Of the {p2['n_log_over_8']} summaries whose log has more than 8 actions, "
                   f"{p2['n_log_over_8_A_or_B']} keep the full log or all moves but one."), ""]
    L += ["## S0's window and notes", "",
          "Counted from each call's request (`messages_sent`).", "",
          ("| Run | Calls | One step | Steps held (median, max) | Frames held (median, max) "
           "| Notes in context | D5 agrees | D5 agrees, every held turn |"),
          "|---|---:|---:|---|---|---:|---:|---:|"]
    for rid, w in out["s0_window"]["per_run"].items():
        L.append(f"| {rid} | {w['n_calls']} | {w['n_one_step']} "
                 f"({_pct(w['share_one_step'])}) | {w['steps_held']['median']}, "
                 f"{w['steps_held']['max']} | {w['frames_held']['median']}, "
                 f"{w['frames_held']['max']} | {w['n_notes_in_context']} "
                 f"({_pct(w['share_notes_in_context'])}) | {w['d5']['n_agree']} of "
                 f"{w['d5']['n_compared']} | {w['d5_all']['n_agree']} of "
                 f"{w['d5_all']['n_compared']} |")
    q = out["s0_window"]["pooled"]
    pooled_s0 = (f"S0 pooled: {q['n_calls']} calls, steps held {q['steps_held_counts']}, "
                 f"notes in context at {q['n_notes_in_context']} "
                 f"({_pct(q['share_notes_in_context'])}).")
    beside = ("Beside, from §17.14 and not recomputed: "
              + out["beside"]["route_a_other_settings"]
              + ". Gemini 3.8 Flash's published Standard run: "
              + out["beside"]["gemini_published_standard"] + ".")
    L += ["", pooled_s0, "", beside, ""]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--r14", type=Path, default=R14_OUTPUT)
    ap.add_argument("--raw-root", type=Path, default=RAW_ROOT)
    ap.add_argument("--read", type=Path, default=READ_FILE)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    now = datetime.now(UTC)
    r14_dir = a.r14 if a.r14.is_absolute() else REPO_ROOT / a.r14
    raw_root = a.raw_root if a.raw_root.is_absolute() else REPO_ROOT / a.raw_root
    read_file = a.read if a.read.is_absolute() else REPO_ROOT / a.read
    try:
        out = build(r14_dir, raw_root, read_file)
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    out["inputs"]["r14_output"] = str(a.r14).replace("\\", "/")
    out["inputs"]["raw_root"] = str(a.raw_root).replace("\\", "/")
    out["inputs"]["read"] = str(a.read).replace("\\", "/")
    out["summaries_read"]["file"] = out["inputs"]["read"]
    md = render_md(out)
    print(md)
    if a.no_write:
        return 0
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    d = REPO_ROOT / "results" / EXPERIMENT / run_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n",
                                    encoding="utf-8", newline="\n")
    (d / "summary.md").write_text(md, encoding="utf-8", newline="\n")
    runmeta.write_meta(
        d, git=runmeta.git_state(), experiment=EXPERIMENT, run_id=run_id,
        cell_or_config="r14", config={"r14_output": out["inputs"]["r14_output"],
                                      "raw_root": out["inputs"]["raw_root"],
                                      "read": out["inputs"]["read"]},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=None,
        repeat_index=0, seeds={}, started_utc=now.isoformat(timespec="seconds"),
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=out["inputs"]["raw_root"],
        outputs=["summary.json", "summary.md", "meta.json"], paid_calls=0)
    print(f"wrote {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

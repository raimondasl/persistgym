"""Three descriptive checks of the ARC path runs for preprint v2's corrections ($0).

Run: ``uv run python -m analysis.v2_arc_checks [--results-root DIR] [--raw-root DIR] [--h4 DIR]
[--out-dir DIR] [--no-write]``. It reads files only and writes
``<results root>/v2_arc_checks/<UTC>/summary.json``, ``summary.md`` and ``meta.json``, and prints
the summary. The outputs hold counts, rates, step numbers and shares. No reply text is written.

**When the method was written.** On 2026-12-18, after every ARC path run, preprint v1 and its
numbers were known. The three readings are descriptive checks added after the results. They test
nothing and enter no hypothesis, gate or kill rule.

**Runs.** The committed folders ``<results root>/arc_path/<run_id>/`` (``meta.json`` and
``scorecard.json``), linked as ``analysis.arc_action_matched.collect`` links them: a D19 re-run or
an R7 replacement replaces the run it names, and a run that nothing replaces is counted. Each
configuration (S0, S1, S2, S4) must have exactly one counted run on each path game, and these must
be the runs that the H4 output of reading 3 used. Otherwise the script refuses. The replaced runs
are read too and reported apart. For each run it reads the raw harness files under
``<raw root>/arc_path/<run_id>/`` (``--raw-root``, default ``<results root>/raw``, gitignored and
local): ``harness.log`` and ``harness/step_*.json``. A run without them is refused, and so is a
run whose step files are not numbered 1 to n. Each run's files are hashed: SHA-256 over
``harness.log`` and then the step files in name order, adding for each file its name, a NUL byte,
its bytes and a NUL byte.

**1. Unusable replies, per configuration.**

* An **unusable reply** is a ``harness.log`` line that reads, after its time stamp and level,
  ``WARNING | Could not parse action from response (attempt n/m).`` or
  ``WARNING | Unusable API response (attempt n/m).``. These are the two phrases that
  ``analysis.arc_compaction`` counts, here matched against the whole line.
* A **call** is a saved step (a ``harness/step_*.json`` file) or an unusable reply. A failed
  summary request is not a call here.
* The **rate** is unusable replies per call. It is given per run, per configuration over its
  counted runs, and apart for the replaced runs.
* **v1** gave 22 unusable replies in S1, 17 in S2 and none in S4's 737 steps, and did not count
  S0. The reading says whether the counted runs reproduce these four numbers.
* Two checks per run: the step files and the log's "Saved step" lines (the steps
  ``analysis.arc_compaction`` counted) name the same steps, and no log line holds either phrase
  without matching the whole pattern.

**2. Visible reasoning.**

* A **step** is a ``harness/step_*.json`` file, in step order. Its **reply** is
  ``assistant_response``.
* A **reasoning-format reply** is a reply whose text, after leading whitespace, starts with the
  word ``thought`` in lower case, followed by a line break or the end of the text. A null reply is
  not one.
* A step has **no reasoning tokens** when ``usage.reasoning_tokens`` is missing, null or 0.
* For the counted R11L S0 run: its steps, its reasoning-format replies, the first and the last
  step with one, the steps from the first such step to the run's last step, the reasoning-format
  replies among those, and the steps without reasoning tokens, in all and from the first such
  step on. Beside them, the null replies and the reasoning-format replies without reasoning
  tokens.
* For every other counted run, the number of reasoning-format replies (expected 0), with the same
  figures. The replaced runs are given apart.

**3. R11L's part in the loss-policy share.** From the committed ``analysis.arc_h4`` output that
the preprint used: the folder of ``<results root>/arc_h4/`` whose ``h4.json`` is FINAL, has S1,
and prints σ_loss 0.860, σ_notes −0.427, σ_replay 0.567 and G 62.59 (``--h4`` names it, and
otherwise exactly one folder must match). Its per-game RHAE values are read as the decimals it
wrote and used as exact fractions.

* σ_loss = (R̄_S1 − R̄_S0) / G, with G = R̄_S4 − R̄_S0 over the 4 path games. So σ_loss is the
  sum over games of each game's **term**, (RHAE_S1 − RHAE_S0) / (4 G).
* **R11L's term** is its game's term. **σ_loss without that term** is σ_loss minus it, with G
  unchanged.
* **σ_loss with R11L left out** is (R̄'_S1 − R̄'_S0) / G', where the means are over the other
  three games and G' = R̄'_S4 − R̄'_S0 (the G of the H4 output's leave-one-out row for R11L).
* Checks: G and σ_loss recomputed from the per-game values agree with the output's own, and G'
  agrees with its leave-one-out row.

**What is written** comes from the counts above. The input paths are written relative to the
checkout when they are inside it, and otherwise as their last two folders.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path

from analysis import arc_action_matched as am
from analysis import arc_compaction as ac
from analysis import arc_h4
from analysis import checkpoint_c as cc
from common import runmeta

REPO_ROOT = runmeta.REPO_ROOT
RESULTS = REPO_ROOT / "results"
EXPERIMENT = "v2_arc_checks"
CONFIGS = ("S0", "S1", "S2", "S4")
OUTPUTS = ("summary.json", "summary.md", "meta.json")

UNUSABLE_LINE = re.compile(r"^[^|]+ \| WARNING \| (Could not parse action from response|"
                           r"Unusable API response) \(attempt \d+/\d+\)\.$")
"""A whole log line (line ending removed) that is one unusable reply."""
PHRASES = ("Could not parse action from response", "Unusable API response")
PARSE, API = "parse", "api"
KIND = {PHRASES[0]: PARSE, PHRASES[1]: API}
REASONING_FORMAT = re.compile(r"thought(?:\r\n|\r|\n|\Z)")

V1 = {"S1": 22, "S2": 17, "S4": 0}            # unusable replies in v1, counted runs
V1_S4_STEPS = 737
R11L, S0 = "R11L", "S0"
H4_PRINTED = {"sigma_loss": "0.860", "sigma_notes": "-0.427", "sigma_replay": "0.567",
              "G": "62.59"}
"""The H4 output the preprint used, as its summary prints it (three places for shares, two
for G)."""
TOLERANCE = 1e-12


# --- inputs --------------------------------------------------------------------------------

def shown(path: Path) -> str:
    """A path as the outputs write it: relative to the checkout if inside it, else its last two
    folders."""
    p = Path(path).resolve()
    try:
        return p.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return ".../" + "/".join(p.parts[-2:])


def step_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("step_*.json")
                  if re.fullmatch(r"step_\d+\.json", p.name))


def read_raw(raw_root: Path, run_id: str) -> dict:
    """One run's harness.log lines and its steps in order, and a digest of the files read."""
    folder = raw_root / cc.EXPERIMENT / run_id
    log = folder / "harness.log"
    files = step_files(folder / "harness")
    if not log.is_file():
        raise cc.Refusal(f"no raw harness.log for {run_id} under {raw_root}")
    if not files:
        raise cc.Refusal(f"no harness/step_*.json for {run_id} under {raw_root}")
    digest = hashlib.sha256()
    data = log.read_bytes()
    digest.update(log.name.encode() + b"\0" + data + b"\0")
    lines = data.decode("utf-8", errors="replace").splitlines()
    steps = []
    for p in files:
        b = p.read_bytes()
        digest.update(p.name.encode() + b"\0" + b + b"\0")
        steps.append(json.loads(b))
    steps.sort(key=lambda s: int(s["step"]))
    numbers = [int(s["step"]) for s in steps]
    if numbers != list(range(1, len(steps) + 1)):
        raise cc.Refusal(f"{run_id}: step files are not numbered 1..{len(steps)}")
    return {"lines": lines, "steps": steps, "sha256": digest.hexdigest()}


def find_h4(root: Path) -> Path:
    """The one arc_h4 output folder whose h4.json prints the preprint's shares and G."""
    found = [p.parent for p in sorted((root / "arc_h4").glob("*/h4.json"))
             if h4_matches(json.loads(p.read_text(encoding="utf-8")))]
    if len(found) != 1:
        raise cc.Refusal(f"expected exactly one arc_h4 output with the preprint's shares under "
                         f"{root / 'arc_h4'}, found {len(found)}. Name it with --h4.")
    return found[0]


def h4_matches(h: dict) -> bool:
    p = h.get("primary") or {}
    sh = p.get("shares") or {}
    names = ("sigma_loss", "sigma_notes", "sigma_replay")
    if (h.get("status") != cc.FINAL or not h.get("with_s1") or p.get("G") is None
            or any(sh.get(k) is None for k in names)):
        return False
    printed = {k: f"{sh[k]:.3f}" for k in names}
    return {**printed, "G": f"{p['G']:.2f}"} == H4_PRINTED


def counted_set(root: Path) -> tuple[list[am.Run], list[am.Run], list[tuple[str, str]], list]:
    """The counted runs, the replaced runs, the skipped folders and the folders read."""
    folders = am.run_folders(root / cc.EXPERIMENT)
    runs, skipped = am.collect(folders)
    return ([r for r in runs if r.counted], [r for r in runs if not r.counted], skipped,
            folders)


# --- 1. unusable replies -------------------------------------------------------------------

def unusable(lines: list[str]) -> dict:
    """Unusable replies by kind, and lines that name a phrase without matching the pattern."""
    out = {PARSE: 0, API: 0, "unmatched_phrase_lines": 0}
    for line in lines:
        if not any(ph in line for ph in PHRASES):
            continue
        m = UNUSABLE_LINE.match(line.rstrip("\r\n"))
        if m:
            out[KIND[m.group(1)]] += 1
        else:
            out["unmatched_phrase_lines"] += 1
    return out


def _rate(n: int, d: int) -> float | None:
    return round(n / d, 6) if d else None


def unusable_row(run: am.Run, raw: dict) -> dict:
    u = unusable(raw["lines"])
    saved = {int(m.group(1)) for line in raw["lines"] if (m := ac.SAVED.search(line))}
    steps = len(raw["steps"])
    bad = u[PARSE] + u[API]
    return {"run_id": run.run_id, "game": run.game, "config": run.config,
            "counted": run.counted, "steps": steps, "unusable": bad, PARSE: u[PARSE],
            API: u[API], "calls": steps + bad, "rate": _rate(bad, steps + bad),
            "log_steps_agree": saved == set(range(1, steps + 1)),
            "unmatched_phrase_lines": u["unmatched_phrase_lines"]}


def pool(rows: list[dict]) -> dict:
    n = {k: sum(r[k] for r in rows) for k in ("steps", "unusable", PARSE, API, "calls")}
    return {"runs": [r["run_id"] for r in rows], "n_runs": len(rows), **n,
            "rate": _rate(n["unusable"], n["calls"])}


def unusable_reading(rows: list[dict]) -> dict:
    counted = {c: pool([r for r in rows if r["counted"] and r["config"] == c]) for c in CONFIGS}
    replaced = {c: pool(x) for c in CONFIGS
                if (x := [r for r in rows if not r["counted"] and r["config"] == c])}
    found = {c: counted[c]["unusable"] for c in V1}
    each = {**{c: found[c] == V1[c] for c in V1},
            "S4 steps": counted["S4"]["steps"] == V1_S4_STEPS}
    return {"per_config": counted, "replaced_per_config": replaced, "per_run": rows,
            "v1": {"stated": {**V1, "S4 steps": V1_S4_STEPS},
                   "found": {**found, "S4 steps": counted["S4"]["steps"]},
                   "each": each, "reproduced": all(each.values())},
            "checks": {"log_steps_agree": all(r["log_steps_agree"] for r in rows),
                       "unmatched_phrase_lines": sum(r["unmatched_phrase_lines"] for r in rows)}}


# --- 2. visible reasoning ------------------------------------------------------------------

def is_reasoning_format(reply) -> bool:
    return isinstance(reply, str) and REASONING_FORMAT.match(reply.lstrip()) is not None


def no_reasoning_tokens(step: dict) -> bool:
    return not (step.get("usage") or {}).get("reasoning_tokens")


def reasoning_row(run: am.Run, steps: list[dict]) -> dict:
    flags = [(int(s["step"]), is_reasoning_format(s.get("assistant_response")),
              no_reasoning_tokens(s), s.get("assistant_response") is None) for s in steps]
    with_fmt = [n for n, f, _, _ in flags if f]
    first = with_fmt[0] if with_fmt else None
    tail = [x for x in flags if first is not None and x[0] >= first]
    return {"run_id": run.run_id, "game": run.game, "config": run.config,
            "counted": run.counted, "steps": len(flags), "last_step": flags[-1][0],
            "null_replies": sum(x[3] for x in flags), "reasoning_format": len(with_fmt),
            "first_reasoning_format_step": first,
            "last_reasoning_format_step": with_fmt[-1] if with_fmt else None,
            "steps_from_first": len(tail),
            "reasoning_format_from_first": sum(x[1] for x in tail),
            "no_reasoning_tokens": sum(x[2] for x in flags),
            "no_reasoning_tokens_from_first": sum(x[2] for x in tail),
            "reasoning_format_without_reasoning_tokens": sum(x[1] and x[2] for x in flags)}


def reasoning_reading(rows: list[dict]) -> dict:
    target = [r for r in rows if r["counted"] and r["game"] == R11L and r["config"] == S0]
    if len(target) != 1:
        raise cc.Refusal(f"{len(target)} counted R11L S0 runs, expected 1")
    others = [r for r in rows if r["counted"] and r["run_id"] != target[0]["run_id"]]
    return {"r11l_s0": target[0], "other_counted": others,
            "other_counted_all_zero": all(r["reasoning_format"] == 0 for r in others),
            "other_counted_nonzero": [r["run_id"] for r in others if r["reasoning_format"]],
            "replaced": [r for r in rows if not r["counted"]]}


# --- 3. R11L's part in sigma_loss ----------------------------------------------------------

def loss_share(h: dict) -> dict:
    p = h["primary"]
    rhae = {g["game"]: {c: arc_h4._exact(g["rhae"][c]) for c in CONFIGS}
            for g in p["per_game"]}
    games = list(rhae)

    def mean(c: str, among: list[str]) -> Fraction:
        return sum((rhae[g][c] for g in among), Fraction(0)) / len(among)

    gap = mean("S4", games) - mean(S0, games)
    sigma = (mean("S1", games) - mean(S0, games)) / gap
    terms = {g: (rhae[g]["S1"] - rhae[g][S0]) / (len(games) * gap) for g in games}
    rest = [g for g in games if g != R11L]
    gap3 = mean("S4", rest) - mean(S0, rest)
    sigma3 = (mean("S1", rest) - mean(S0, rest)) / gap3
    loo = [x for x in p.get("leave_one_out") or [] if x.get("left_out") == R11L]
    checks = {"G": abs(float(gap) - p["G"]) <= TOLERANCE,
              "sigma_loss": abs(float(sigma) - p["shares"]["sigma_loss"]) <= TOLERANCE,
              "terms_sum": sum(terms.values()) == sigma,
              "G_left_out": bool(loo) and abs(float(gap3) - loo[0]["G"]) <= TOLERANCE}
    return {"games": games, "G": float(gap), "sigma_loss": float(sigma),
            "r11l_rhae": {c: float(rhae[R11L][c]) for c in (S0, "S1")},
            "terms": {g: float(t) for g, t in terms.items()},
            "r11l_term": float(terms[R11L]),
            "sigma_loss_without_r11l_term": float(sigma - terms[R11L]),
            "G_r11l_left_out": float(gap3), "sigma_loss_r11l_left_out": float(sigma3),
            "checks": checks}


# --- the whole reading ---------------------------------------------------------------------

def compute(root: Path, raw_root: Path, h4_dir: Path | None, generated: str, git: dict) -> dict:
    h4_dir = h4_dir or find_h4(root)
    h4_path = h4_dir / "h4.json"
    if not h4_path.is_file():
        raise cc.Refusal(f"no h4.json in {h4_dir}")
    h4_bytes = h4_path.read_bytes()
    h = json.loads(h4_bytes)
    if not h4_matches(h):
        raise cc.Refusal(f"{h4_path} is not the H4 output the preprint used (shares and G "
                         f"{H4_PRINTED})")
    counted, replaced, skipped, folders = counted_set(root)
    games = list(h["primary"]["units"])
    by_unit: dict[tuple[str, str], list[str]] = {}
    for r in counted:
        by_unit.setdefault((r.game, r.config), []).append(r.run_id)
    want = {(g, c): [h["primary"]["runs"][g][c]] for g in games for c in CONFIGS}
    if by_unit != want:
        raise cc.Refusal("the counted runs are not one per path game and configuration, or not "
                         "the runs the H4 output used")
    runs = sorted(counted + replaced, key=lambda r: r.run_id)
    raws = {r.run_id: read_raw(raw_root, r.run_id) for r in runs}
    u_rows = [unusable_row(r, raws[r.run_id]) for r in runs]
    v_rows = [reasoning_row(r, raws[r.run_id]["steps"]) for r in runs]
    return {"generated_utc": generated, **git, "status": "DESCRIPTIVE",
            "method_written": "2026-12-18, after every ARC path run and preprint v1 were known "
                              "(module docstring)",
            "inputs": {"results_root": shown(root), "raw_root": shown(raw_root),
                       "h4_output": shown(h4_dir),
                       "h4_sha256": hashlib.sha256(h4_bytes).hexdigest(),
                       "arc_path_folders": [Path(f).name for f in folders],
                       "runs": {rid: {"sha256": raws[rid]["sha256"],
                                      "n_step_files": len(raws[rid]["steps"])}
                                for rid in sorted(raws)}},
            "path_games": games,
            "counted_runs": {c: {g: h["primary"]["runs"][g][c] for g in games}
                             for c in CONFIGS},
            "replaced_runs": [r.run_id for r in replaced],
            "skipped": [{"folder": n, "reason": why} for n, why in skipped],
            "unusable": unusable_reading(u_rows),
            "reasoning": reasoning_reading(v_rows),
            "loss_share": loss_share(h)}


# --- the summary ---------------------------------------------------------------------------

def _f(x, digits=3) -> str:
    return "n/a" if x is None else f"{x:.{digits}f}"


def _pct(x) -> str:
    return "n/a" if x is None else f"{100 * x:.2f}%"


def _dash(x) -> str:
    return "-" if x is None else str(x)


def summary_lines(o: dict) -> list[str]:
    u, v, s = o["unusable"], o["reasoning"], o["loss_share"]
    L = ["# Three checks of the ARC path runs for preprint v2 (descriptive)", "",
         (f"Computed {o['generated_utc']} at commit {o['git_commit'][:7]} (dirty: "
          f"{o['git_dirty']}) by `analysis/v2_arc_checks.py`. The method was written on "
          "2026-12-18, after the results were known. These are descriptive checks, not tests."),
         "",
         (f"Runs: each configuration's counted run on the path games "
          f"({', '.join(o['path_games'])}), the runs of the H4 output below. The replaced runs "
          "are given apart."), "",
         "## 1. Unusable replies per call", "",
         ("An unusable reply is a log line \"Could not parse action from response\" or "
          "\"Unusable API response\" (attempt n/m). A call is a saved step or an unusable reply."),
         "",
         "| Configuration | Runs | Steps | Unusable (parse, API) | Calls | Rate |",
         "|---|---:|---:|---|---:|---:|"]
    for label, table in (("counted", u["per_config"]), ("replaced", u["replaced_per_config"])):
        for c, t in table.items():
            L.append(f"| {c}{'' if label == 'counted' else ' (replaced)'} | {t['n_runs']} | "
                     f"{t['steps']} | {t['unusable']} ({t['parse']}, {t['api']}) | {t['calls']} "
                     f"| {_pct(t['rate'])} |")
    v1 = u["v1"]
    L += ["", (f"v1 gave S1 {v1['stated']['S1']}, S2 {v1['stated']['S2']} and S4 "
               f"{v1['stated']['S4']} unusable replies, with {v1['stated']['S4 steps']} S4 steps. "
               f"Found: S1 {v1['found']['S1']}, S2 {v1['found']['S2']}, S4 {v1['found']['S4']} "
               f"with {v1['found']['S4 steps']} S4 steps. **v1 reproduced: "
               f"{'yes' if v1['reproduced'] else 'no'}.**"),
          "",
          (f"Checks: step files and the log's saved steps agree in every run: "
           f"{'yes' if u['checks']['log_steps_agree'] else 'no'}. Log lines that name a phrase "
           f"but do not match the whole pattern: {u['checks']['unmatched_phrase_lines']}."), "",
          "| Run | Game | Config | Counted | Steps | Unusable (parse, API) | Calls | Rate |",
          "|---|---|---|---|---:|---|---:|---:|"]
    for r in u["per_run"]:
        L.append(f"| `{r['run_id']}` | {r['game']} | {r['config']} | {r['counted']} | "
                 f"{r['steps']} | {r['unusable']} ({r['parse']}, {r['api']}) | {r['calls']} | "
                 f"{_pct(r['rate'])} |")
    t = v["r11l_s0"]
    L += ["", "## 2. Visible reasoning", "",
          ("A reasoning-format reply starts, after leading whitespace, with the word `thought` "
           "followed by a line break or the end of the text. A step has no reasoning tokens when "
           "`usage.reasoning_tokens` is missing, null or 0."), "",
          f"Counted R11L S0 run `{t['run_id']}`:", "",
          f"- Steps: {t['steps']} (the last is step {t['last_step']}).",
          (f"- Reasoning-format replies: {t['reasoning_format']}. The first is at step "
           f"{_dash(t['first_reasoning_format_step'])} and the last at step "
           f"{_dash(t['last_reasoning_format_step'])}."),
          (f"- From the first such step to the run's last step: {t['steps_from_first']} steps, "
           f"of which {t['reasoning_format_from_first']} have a reasoning-format reply."),
          (f"- Steps without reasoning tokens: {t['no_reasoning_tokens']} in all, "
           f"{t['no_reasoning_tokens_from_first']} from the first such step on."),
          (f"- Beside them: {t['null_replies']} null replies, and "
           f"{t['reasoning_format_without_reasoning_tokens']} reasoning-format replies without "
           "reasoning tokens."), "",
          (f"Every other counted run has none (expected): "
           f"{'yes' if v['other_counted_all_zero'] else 'no'}."
           + ("" if v["other_counted_all_zero"] else
              f" Runs with some: {', '.join(v['other_counted_nonzero'])}.")), "",
          ("| Run | Config | Counted | Steps | Reasoning-format | First, last step | No reasoning "
           "tokens | Null replies |"), "|---|---|---|---:|---:|---|---:|---:|"]
    for r in [t, *v["other_counted"], *v["replaced"]]:
        span = ("-" if r["first_reasoning_format_step"] is None else
                f"{r['first_reasoning_format_step']}, {r['last_reasoning_format_step']}")
        L.append(f"| `{r['run_id']}` | {r['config']} | {r['counted']} | {r['steps']} | "
                 f"{r['reasoning_format']} | {span} | {r['no_reasoning_tokens']} | "
                 f"{r['null_replies']} |")
    terms = ", ".join(f"{g} {_f(x)}" for g, x in s["terms"].items())
    n = len(s["games"])
    L += ["", "## 3. R11L's part in the loss-policy share", "",
          (f"From `{o['inputs']['h4_output']}/h4.json`: G = {_f(s['G'], 2)} and σ_loss = "
           f"{_f(s['sigma_loss'])}. A game's term is (RHAE_S1 − RHAE_S0) / ({n} G), and the "
           f"{n} terms sum to σ_loss: {terms}."), "",
          (f"- R11L's term: ({_f(s['r11l_rhae']['S1'], 2)} − {_f(s['r11l_rhae']['S0'], 2)}) / "
           f"({n} × {_f(s['G'], 2)}) = {_f(s['r11l_term'])}."),
          f"- σ_loss without that term (G unchanged): {_f(s['sigma_loss_without_r11l_term'])}.",
          (f"- σ_loss with R11L left out (means and G over the other {n - 1} games, G = "
           f"{_f(s['G_r11l_left_out'], 2)}): {_f(s['sigma_loss_r11l_left_out'])}."), "",
          ("Checks (recomputed against the output's own values): "
           + ", ".join(f"{k} {'agrees' if ok else 'DIFFERS'}" for k, ok in s["checks"].items())
           + "."), "",
          "## What it does not show", "",
          ("- **Not a test.** The method was written after the results were known, and the "
           "counts are descriptive. One counted run per game and configuration."),
          ("- **Unusable replies are what the log names.** Other warnings (for example a "
           "provider's incomplete responses) and failed summary requests are not counted, and a "
           "reply the harness parsed into an action counts as usable whatever it says."),
          ("- **The reasoning format is a text pattern.** It finds replies that start with the "
           "word `thought` on its own line. It does not show where the model's reasoning went, "
           "whether it changed play, or why the provider returned it there."),
          ("- **R11L's term is arithmetic on the H4 output.** It does not show what σ_loss would "
           "be with other runs or games, and the leave-one-out value changes G as well.")]
    return L


def write(out_dir: Path, run_id: str, o: dict, text: str, git: dict) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8", newline="\n")
    (out_dir / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    config = {"configs": list(CONFIGS), "path_games": o["path_games"],
              "h4_output": o["inputs"]["h4_output"], "h4_printed": H4_PRINTED,
              "v1": o["unusable"]["v1"]["stated"], "raw_root": o["inputs"]["raw_root"]}
    return runmeta.write_meta(
        out_dir, git=git, experiment=EXPERIMENT, run_id=run_id, cell_or_config="v2",
        config=config, model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=None,
        repeat_index=None, seeds=None, started_utc=o["generated_utc"],
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=None, outputs=list(OUTPUTS), paid_calls=0,
        runs=sorted(o["inputs"]["runs"]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results-root", type=Path, default=RESULTS)
    ap.add_argument("--raw-root", type=Path, default=None,
                    help="the folder holding arc_path/ raw runs (default: <results root>/raw)")
    ap.add_argument("--h4", type=Path, default=None,
                    help="the arc_h4 output folder (default: the one with the preprint's shares)")
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = a.results_root
    now = datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    git = runmeta.git_state()
    try:
        o = compute(root, a.raw_root or root / "raw", a.h4, now.isoformat(timespec="seconds"),
                    git)
    except (cc.Refusal, am.Refused) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    text = "\n".join(summary_lines(o)) + "\n"
    print(text)
    if not a.no_write:
        out = a.out_dir or root / EXPERIMENT / run_id
        write(out, run_id, o, text, git)
        print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

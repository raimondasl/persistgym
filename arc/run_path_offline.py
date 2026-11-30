"""$0 end-to-end check of the paid launcher's inner modes (arc/run_path_inner.py) in the
patched harness. It plays arc/toy_game, and G50T from local game files, offline with the
stub model of offline_smoke_inner.py behind its loopback-only socket guard. No key is read,
and nothing can reach a model provider or ARC.

Run from the repository root:

    uv run arc/run_path_offline.py [--environments-dir results/raw/arc_games]

Each case runs in a fresh process, then the launcher's own collect and accounting functions
(arc/run_path.py) read what the harness wrote:
* ``play`` S0 on the toy game with ``--max-actions 4``: stops after 4 actions with
  ACTION_BUDGET;
* ``play`` S1 on the toy game with ``--max-actions 50 --after-summary-turns 3``: one harness
  summary (the stub reports 180k tokens on turn 2), then stops 3 turns after it;
* ``accept`` for S0, S1, S2 and S4: one request each, all accepted;
* amendment R14's runs on G50T (g50t-5849a774), in its order's first three arms, S4, S0 and
  S1: each planned by the launcher's own `make_plan` as a counted arc_g50t run (block
  10-r14, its arm's guard) and started with the launcher's own inner command. The stub plays
  the 17-action level-1 solution (ACTION4 x4, ACTION5, ACTION2 x7, ACTION4 x5, found by a
  search on the engine). The level-1 stop must fire after the 17th action, with
  ACTION_BUDGET, ``levels_completed`` 1 and the stop in the truncation record and in the
  run's meta.json (written by the launcher's `write_meta` beside the raw files), the
  harness cost guard at the arm's R14 guard, and one summary in S1 and S4 (none in S0);
* R14's pilot on G50T, S0 with ``--max-actions 15`` (arc_pilot, block 10-r14-pilots, its
  pilot guard): it stops after 15 actions, before the solution clears the level, and its
  committed exit status is reduced to no error;
* in both S0 cases, R14's first $0 precondition (change 8, `s0_window`): every action
  request from the third on holds one step, within S0's MAX_CONTEXT_LENGTH. The PASS line
  prints those requests' sizes.
Every case checks that each request body asks for the standard tier at high thinking, that
the call meter saw exactly the requests the stub answered, and that the harness cost guard
was set. The only differences from a paid run: the swarm is forced to offline play, the
inner process's online-only check is skipped, and the stub replaces the HTTPS transport
below the call meter. G50T's game files (``g50t/5849a774/``: ``metadata.json`` and
``g50t.py``) are read from ``--environments-dir``; this repository holds no ARC game code,
and without them the G50T cases fail. Output goes to
results/raw/arc_run_path_offline/<UTC time>/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

CAP_USD = 5.0
TOY_GAME = "toyg"
G50T_GAME = "g50t-5849a774"
# A 17-action level-1 solution of G50T, the shortest option C's scratch probe found
# (docs/g50t-causal-design.md; the probe's bound is not yet verified, so it is not known to
# be shortest), replayed on the engine on 2026-11-29: levels_completed turns 1 after the
# 17th action and not before.
G50T_SOLUTION = ["ACTION4"] * 4 + ["ACTION5"] + ["ACTION2"] * 7 + ["ACTION4"] * 5
TOY_SCRIPT = ["ACTION1"]
CASES = [
    {"name": "play-S0", "mode": "play", "labels": ("S0",), "game": TOY_GAME,
     "script": TOY_SCRIPT, "args": ["--max-actions", "4"]},
    {"name": "play-S1", "mode": "play", "labels": ("S1",), "game": TOY_GAME,
     "script": TOY_SCRIPT, "args": ["--max-actions", "50", "--after-summary-turns", "3"]},
    {"name": "accept-S0+S1+S2+S4", "mode": "accept", "labels": ("S0", "S1", "S2", "S4"),
     "game": None, "script": TOY_SCRIPT, "args": []},
    *({"name": f"g50t-{label}", "mode": "play", "labels": (label,), "game": G50T_GAME,
       "script": G50T_SOLUTION, "r14": "arc_g50t", "seed": seed}
      for label, seed in (("S4", 1), ("S0", 1), ("S1", 1))),
    {"name": "g50t-pilot-S0", "mode": "play", "labels": ("S0",), "game": G50T_GAME,
     "script": G50T_SOLUTION, "r14": "arc_pilot", "seed": 0},
]
WORKTREE_NAME = "rp-offline"


# ── Driver (patched harness environment only; standard library + harness) ──


def driver(argv: list[str]) -> int:
    """Run run_path_inner.main offline with the stub model: `argv` is the stub's script
    (comma-separated) and then run_path_inner's own arguments."""
    script, *inner_args = argv
    import importlib

    import offline_smoke_inner as osi
    import run_path_inner as rpi

    osi.guard_network()
    importlib.import_module("no_dotenv_plugin")
    import benchmarking.agent as agent_module
    import benchmarking.swarm as swarm_module
    import httpx
    from arc_agi import OperationMode

    stub = osi.StubModel(osi.StubPolicy(script=script.split(",")),
                         osi.StubUsage("fixed", {2}))
    agent_module.default_http_transport = lambda: httpx.MockTransport(stub)
    real_init = swarm_module.Swarm.__init__

    def offline_init(self: Any, *a: Any, **k: Any) -> None:
        k["operation_mode"] = OperationMode.OFFLINE
        real_init(self, *a, **k)

    swarm_module.Swarm.__init__ = offline_init
    rpi._online_only = lambda: None
    os.environ["GOOGLE_API_KEY"] = osi.STUB_API_KEY
    out = inner_args[inner_args.index("--out") + 1]
    code = rpi.main(inner_args)
    Path(out, "bodies.json").write_text(json.dumps(stub.bodies, indent=1), encoding="utf-8",
                                        newline="\n")
    return code


# ── Runner (repository environment) ───────────────────────────────────


def toy_inner_args(case: dict, record: dict, out: Path) -> list[str]:
    """run_path_inner's arguments for a toy-game or acceptance case, with the frozen hashes."""
    profiles = [record["profiles"][lb] for lb in case["labels"]]
    if case["mode"] == "accept":
        hashes = {p["config_id"]: p["sha256"] for p in profiles}
        return ["accept", "--configs", ",".join(hashes), "--out", str(out),
                "--expect-config-hashes", json.dumps(hashes), "--cost-cap-usd", str(CAP_USD)]
    (p,) = profiles
    return ["play", "--config", p["config_id"], "--game", case["game"], "--out", str(out),
            "--expect-config-hash", p["sha256"], "--cost-cap-usd", str(CAP_USD),
            "--tags", "offline-check", *case["args"]]


def r14_plan(case: dict, record: dict) -> Any:
    """The launcher's plan of an R14 case (`make_plan`, with stub key names and no I/O)."""
    from arc import run_path as rp

    (label,) = case["labels"]
    if case["r14"] == rp.G50T_EXPERIMENT:
        argv = ["--approved-block", "10-r14", "--experiment", rp.G50T_EXPERIMENT,
                "--planned-usd", str(rp.G50T_GUARD_USD[label])]
    else:
        argv = ["--approved-block", rp.G50T_PILOT_BLOCK, "--experiment", "arc_pilot",
                "--planned-usd", str(rp.G50T_PILOT_GUARD_USD[label]),
                "--max-actions", str(rp.G50T_PILOT_ACTIONS)]
    argv += ["--config", label, "--game", G50T_GAME, "--seed", str(case["seed"])]
    return rp.make_plan(rp.parse_args(argv), record,
                        environ={"GOOGLE_API_KEY": "stub", "ARC_API_KEY": "stub"})


def r14_inner_args(plan: Any, worktree: Path, out: Path) -> list[str]:
    """run_path_inner's arguments as the launcher starts it for `plan` (`inner_command`)."""
    from arc import config_hash as freeze
    from arc import run_path as rp

    command = rp.inner_command(plan, rp.Harness(worktree, "", "", ""), out)
    return command[command.index(str(freeze.INNER)) + 1:]


def check_case(case: dict, code: int, acct: Any, bodies: list[dict],
               plan: Any = None, meta: dict | None = None) -> list[str]:
    problems = [] if code == 0 else [f"inner process exited {code}"]
    for i, body in enumerate(bodies, 1):
        if body.get("service_tier") != "standard":
            problems.append(f"body {i}: service_tier {body.get('service_tier')!r}")
        if body.get("generation_config", {}).get("thinking_level") != "high":
            problems.append(f"body {i}: thinking_level is not high")
    if acct.n_http_requests != len(bodies) or acct.n_calls != len(bodies):
        problems.append(f"meter saw {acct.n_http_requests} requests ({acct.n_calls} ok) for "
                        f"{len(bodies)} stub requests")
    if case["mode"] == "accept":
        if acct.exit_reason != "ALL_ACCEPTED" or len(bodies) != len(case["labels"]):
            problems.append(f"{acct.exit_reason} with {len(bodies)} requests")
        return problems
    truncation = acct.outcome.get("truncation") or {}
    if (acct.exit_reason, acct.agent_exit_reason) != ("ACTION_BUDGET", "ACTION_BUDGET"):
        problems.append(f"exit {acct.exit_reason} / {acct.agent_exit_reason}")
    cap = CAP_USD if plan is None else plan.cost_cap_usd
    if (acct.detail.get("cost_guard") or {}).get("max_usd") != cap:
        problems.append(f"cost guard {acct.detail.get('cost_guard')}, expected {cap}")
    if acct.detail.get("arc_environment") != {"kind": "local"}:
        problems.append(f"arc_environment {acct.detail.get('arc_environment')}")
    if case.get("r14"):
        return problems + _r14_problems(case, acct, bodies, plan, meta or {}, truncation)
    if case["labels"] == ("S0",):
        if truncation.get("reason") != "max_actions=4" or acct.outcome["n_steps"] != 4:
            problems.append(f"truncation {truncation}, {acct.outcome['n_steps']} steps")
    else:
        if (acct.detail.get("n_compactions"), acct.detail.get("context_trims")) != (1, 0):
            problems.append(f"{acct.detail.get('n_compactions')} compactions, "
                            f"{acct.detail.get('context_trims')} trims")
        before = truncation.get("first_summary_before_step")
        if (not str(truncation.get("reason")).startswith("after_summary_turns=3")
                or before is None or acct.outcome["n_steps"] != before + 2):
            problems.append(f"truncation {truncation}, {acct.outcome['n_steps']} steps")
    return problems


def _is_summary(body: dict) -> bool:
    from arc import offline_smoke

    return offline_smoke._is_summary(body)


def s0_window(bodies: list[dict], cap: int) -> tuple[list[str], list[int]]:
    """R14's first $0 precondition (PREREG §17.14 change 8), from this smoke: S0 holds one
    step on G50T. Every S0 action request from the third on (the first holds the first step,
    the second two steps and the reply between them) must hold one input item, the current
    step's `user_input`, of at most S0's MAX_CONTEXT_LENGTH characters. Returns the problems
    and each such request's size (characters of its `input` as JSON)."""
    later = [b for b in bodies if not _is_summary(b)][2:]
    sizes = [len(json.dumps(b.get("input"))) for b in later]
    problems = [] if later else ["no S0 action request from the third on"]
    kinds = sorted({tuple(str((x or {}).get("type")) for x in (b.get("input") or []))
                    for b in later})
    if any(k != ("user_input",) for k in kinds):
        problems.append(f"S0 action requests from the third on hold {kinds}, not one step "
                        f"(one user_input)")
    if any(size > cap for size in sizes):
        problems.append(f"S0 windows of up to {max(sizes)} characters, above its cap of {cap}")
    return problems, sizes


def window_note(sizes: list[int]) -> str:
    """The S0 window as the PASS line prints it (the source of the figure in PREREG §17.14
    and arc/README.md)."""
    if not sizes:
        return ""
    span = f"{min(sizes):,}" if min(sizes) == max(sizes) else f"{min(sizes):,}-{max(sizes):,}"
    return f" s0_window=1 step of {span} chars (action requests 3-{len(sizes) + 2})"


def _r14_problems(case: dict, acct: Any, bodies: list[dict], plan: Any, meta: dict,
                  truncation: dict) -> list[str]:
    """What an R14 case on G50T must show: the launcher's stops and guard, the level-1 stop
    (counted runs) or the 15-action stop (the pilot), and the record of either."""
    from arc import run_path as rp

    problems: list[str] = []
    (label,) = case["labels"]
    pilot = case["r14"] != rp.G50T_EXPERIMENT
    limits = {"max_actions": rp.G50T_PILOT_ACTIONS if pilot else rp.G50T_MAX_ACTIONS,
              "after_summary_turns": None, "stop_at_levels_completed": rp.G50T_STOP_LEVELS}
    if acct.detail.get("truncation_limits") != limits:
        problems.append(f"truncation_limits {acct.detail.get('truncation_limits')}")
    if not pilot and plan.cost_cap_usd != rp.G50T_GUARD_USD[label]:
        problems.append(f"plan guard {plan.cost_cap_usd}, not R14's {rp.G50T_GUARD_USD[label]}")
    actions = [b for b in bodies if not _is_summary(b)]
    summaries = len(bodies) - len(actions)
    want_summaries = 0 if label == "S0" else 1
    if summaries != want_summaries or acct.detail.get("n_compactions") != want_summaries:
        problems.append(f"{summaries} summary requests and {acct.detail.get('n_compactions')} "
                        f"compactions, expected {want_summaries}")
    if label == "S1" and acct.detail.get("context_trims") != 0:
        problems.append(f"context_trims {acct.detail.get('context_trims')}")
    if label == "S0":
        problems += s0_window(bodies, plan.profiles[label]["config"]["agent"][
            "MAX_CONTEXT_LENGTH"])[0]
    want_actions = rp.G50T_PILOT_ACTIONS if pilot else len(G50T_SOLUTION)
    level = acct.outcome.get("levels_completed")
    if pilot:
        if (truncation.get("reason") != f"max_actions={rp.G50T_PILOT_ACTIONS}"
                or truncation.get("level_stop_fired") or level != 0):
            problems.append(f"pilot truncation {truncation}, levels_completed {level}")
        if (meta.get("exit_reason"), meta.get("agent_exit_reason")) != (rp.PILOT_NO_ERROR,) * 2:
            problems.append(f"pilot meta endings {meta.get('exit_reason')} / "
                            f"{meta.get('agent_exit_reason')}")
        if "outcome" in meta or '"levels_completed"' in json.dumps(meta):
            problems.append("the pilot's meta.json shows its outcome")
    else:
        if (truncation.get("reason") != f"levels_completed>={rp.G50T_STOP_LEVELS}"
                or not truncation.get("level_stop_fired") or level != rp.G50T_STOP_LEVELS):
            problems.append(f"level stop {truncation}, levels_completed {level}")
        recorded = meta.get("outcome") or {}
        if (recorded.get("levels_completed") != rp.G50T_STOP_LEVELS
                or not (recorded.get("truncation") or {}).get("level_stop_fired")
                or meta.get("cost_cap_usd") != rp.G50T_GUARD_USD[label]
                or meta.get("truncation_limits") != limits):
            problems.append(f"meta.json outcome {recorded}, guard {meta.get('cost_cap_usd')}, "
                            f"limits {meta.get('truncation_limits')}")
    if len(actions) != want_actions:
        problems.append(f"{len(actions)} action requests, expected {want_actions}")
    return problems


def _write_meta(plan: Any, acct: Any, raw: Path, record: dict, worktree: Path) -> dict:
    """The run's meta.json as the launcher writes it (`write_meta`), under raw/meta/."""
    from arc import apply_patches as ap
    from arc import run_path as rp
    from common import approval, runmeta

    granted = approval.PaidApproval(plan.approved_block, plan.experiment,
                                    "offline", plan.planned_usd, 0.0, "offline",
                                    raw / "no-costs.csv")
    harness = rp.Harness(worktree, record["patched_commit"], record["patched_tree"],
                         ap.series_digest(ap.patch_files()))
    path = rp.write_meta(plan, acct, harness, granted, out_dir=raw / "meta", raw_dir=raw,
                         started=runmeta.utc_now(), row=None, record=record,
                         git=runmeta.git_state(ap.REPO_ROOT))
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: Sequence[str] | None = None) -> int:
    if __package__ in (None, ""):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from arc import apply_patches as ap
    from arc import config_hash as freeze
    from arc import offline_smoke, pricing
    from arc import run_path as rp

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--environments-dir", type=Path,
                        default=offline_smoke.DEFAULT_ENVIRONMENTS,
                        help="where G50T's game files are (<dir>/g50t/5849a774/)")
    parser.add_argument("--keep", action="store_true", help="keep the scratch worktree")
    args = parser.parse_args(argv)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out_root = (args.out or ap.REPO_ROOT / "results" / "raw" / "arc_run_path_offline"
                / stamp).resolve()
    games_dir = args.environments_dir.resolve()
    record = freeze.load_record()
    price = pricing.price_for("gemini-3.8-flash")
    env = ap.sanitized_env()
    worktree = ap.WORK_DIR / WORKTREE_NAME
    failures = 0
    try:
        ap.check_pin(env)
        ap.create_worktree(worktree, env)
        ap.apply_series(worktree, ap.patch_files(), env)
        ap.sync_environment(worktree, env)
        for case in CASES:
            labels, name = case["labels"], case["name"]
            raw = out_root / name
            if case["game"] == G50T_GAME and offline_smoke.missing_games(games_dir,
                                                                         [G50T_GAME]):
                failures += 1
                print(f"  FAIL {name:<24} G50T's game files are not under {games_dir} "
                      f"(--environments-dir)")
                continue
            plan = r14_plan(case, record) if case.get("r14") else None
            with tempfile.TemporaryDirectory(prefix="arcrpo-",
                                             ignore_cleanup_errors=True) as tmp:
                scratch = Path(tmp)
                if case["game"] == G50T_GAME:
                    envs = games_dir
                else:
                    envs = scratch / "envs"
                    offline_smoke.stage_toy_game(envs)
                run_env = {**env,
                           "PYTHONPATH": os.pathsep.join([str(worktree), str(ap.ARC_DIR)]),
                           "PYTHONUTF8": "1", "ENVIRONMENTS_DIR": str(envs),
                           "RECORDINGS_DIR": str(scratch / "rec")}
                out = scratch / "out"
                inner_args = (r14_inner_args(plan, worktree, out) if plan is not None
                              else toy_inner_args(case, record, out))
                command = ["uv", "run", "--no-sync", "--project", str(worktree), "python",
                           str(Path(__file__).resolve()), "--driver",
                           ",".join(case["script"]), *inner_args]
                done = ap._run(command, scratch, run_env, capture=True)
                rp.collect_outputs(scratch, raw)
                (raw / "driver.log").write_text(done.stdout + done.stderr, encoding="utf-8",
                                                newline="\n")
            if plan is None:
                plan = rp.Plan(experiment="arc_pilot" if case["mode"] == "play"
                               else "gemini_probe", approved_block="offline-check",
                               planned_usd=CAP_USD, milestone="M0", run_id=name,
                               labels=labels, acceptance=case["mode"] == "accept",
                               game=case["game"], seed=0, model="gemini-3.8-flash",
                               cost_cap_usd=CAP_USD,
                               profiles={lb: record["profiles"][lb] for lb in labels})
            account = rp.account_acceptance if plan.acceptance else rp.account_game
            acct = account(plan, raw, price)
            bodies = json.loads((raw / "bodies.json").read_text(encoding="utf-8")) \
                if (raw / "bodies.json").exists() else []
            meta = _write_meta(plan, acct, raw, record, worktree) if case.get("r14") else None
            problems = check_case(case, done.returncode, acct, bodies, plan if case.get("r14")
                                  else None, meta)
            failures += bool(problems)
            level = acct.outcome.get("levels_completed") if not plan.acceptance else None
            stop = (acct.outcome.get("truncation") or {}).get("reason")
            window = ""
            if case.get("r14") and labels == ("S0",):
                cap = plan.profiles["S0"]["config"]["agent"]["MAX_CONTEXT_LENGTH"]
                window = window_note(s0_window(bodies, cap)[1])
            print(f"  {'PASS' if not problems else 'FAIL'} {name:<24} calls={acct.n_calls} "
                  f"exit={acct.exit_reason}"
                  + (f" stop={stop} levels_completed={level}{window}" if case.get("r14")
                     else "")
                  + (" " + "; ".join(problems) if problems else ""))
    except ap.PatchError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    finally:
        if not args.keep:
            try:
                ap.remove_worktree(worktree, env)
            except ap.PatchError as e:
                print(f"warning: could not remove {worktree}: {e}", file=sys.stderr)
    print(f"output: {out_root}")
    return 1 if failures else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--driver"]:
        raise SystemExit(driver(sys.argv[2:]))
    raise SystemExit(main())

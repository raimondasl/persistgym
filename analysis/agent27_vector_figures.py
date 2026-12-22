"""The two paper figures at one IEEE column's width in vector form, and the cost of the model calls,
from committed outputs only.

Run: ``uv run python -m analysis.agent27_vector_figures [--results-root DIR] [--out-root DIR]`` ($0).
It writes ``<results root>/figures_agent27/<UTC>/`` (or ``<out root>/<UTC>/``), always a new folder:

1. ``fig_probe_two_models`` (.svg, .png, .pdf): success rate by harness configuration (rows) and
   task cell (columns), repeat 0. It shows the numbers of ``analysis.agent27_figures``' figure,
   loaded by that script's own functions, with descriptive names in place of the cell codes and
   product names in place of the API model IDs. The two models keep the study's order (confirmatory
   run, then replication), share one color scale and are not compared.
2. ``fig_arc_path`` (.svg, .png, .pdf): ARC-AGI-3 score (RHAE, 0 to 100) by configuration, one line
   per game and the mean of the games, from each unit's counted run
   (``analysis.figures.arc_scores``).
3. ``costs.json`` and ``costs.md``: the billed estimate of every model call up to and including the
   ledger row of `CUTOFF`, by model and by approval group, with row and call counts.
4. ``meta.json``.

Both figures are drawn at their final size (`WIDTH_IN`), so a font size here is the size in print,
and all text is `SMALL`, 8 pt. Text is written as outlines (``svg.fonttype`` "path"), so the
SVGs need no font. They hold no bitmap, no clip path and no transparency. Every point is drawn at
its value, with no offset: where games tie, a small filled marker sits inside a large open one. The
games differ in marker and line style as well as color, so the figure can be read in grayscale.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from matplotlib.colors import LinearSegmentedColormap

from analysis.agent27_figures import (
    H1H3_HAIKU_OUTPUT,
    H1H3_OUTPUT,
    HAIKU_NOTES_OUTPUT,
    PANELS,
    label,
    notes_rates,
    rates,
)
from analysis.figures import BLUES, CONFIGS, GRID, INK, INK_2, SLOTS, SURFACE, arc_scores, plt
from common import costs, runmeta

RESULTS = Path(__file__).resolve().parents[1] / "results"
WIDTH_IN = 3.45
PT = 72.0                       # points per inch
SMALL = TITLE = 8.0             # font sizes in points at the printed size, as IEEE's template asks
LEADING = 8.6                   # between the baselines of a two-line label

MODEL_NAMES = {"gpt-6-luna": "GPT-6 Luna", "claude-haiku-5-5": "Claude Haiku 5.5",
               "claude-sonnet-5-5": "Claude Sonnet 5.5", "gemini-3.8-flash": "Gemini 3.8 Flash",
               "gpt-6.1-sol": "GPT-6.1 Sol"}

# ---- the probe figure
HARNESS_ROWS = (("F-0", "Full\nhistory"), ("W-0", "Window"), ("W-n-0", "Window\n+ notes"),
                ("Σ-n-0", "Summary\n+ notes"))
DISTANCES = (("far", "Far"), ("near", "Near"))
LOOKUPS = (("nonrec", "Not recoverable"), ("rec", "Recoverable"))
KINDS = (("observed", "observed"), ("derived", "derived"))

# ---- the ARC figure
CONFIG_LABELS = {"S0": "Standard\n(window + notes)", "S1": "Summary\n+ notes",
                 "S2": "Summary\nonly", "S4": "Provider\nAdapter"}
GAME_STYLES = {
    # Large open markers under small filled ones, so that tied games both show.
    "FT09": {"color": SLOTS[0], "linestyle": "-", "marker": "o", "markersize": 8.5,
             "markerfacecolor": SURFACE, "zorder": 3},
    "SB26": {"color": SLOTS[1], "linestyle": (0, (7, 1.2, 1.2, 1.2)), "marker": "D",
             "markersize": 5, "markeredgecolor": SURFACE, "markeredgewidth": 0.6, "zorder": 6},
    "R11L": {"color": SLOTS[2], "linestyle": (0, (1.1, 1.1)), "marker": "^", "markersize": 8,
             "markerfacecolor": SURFACE, "zorder": 4},
    "CD82": {"color": SLOTS[3], "linestyle": (0, (3, 1, 1, 1, 1, 1)), "marker": "s",
             "markersize": 4.6, "markeredgecolor": SURFACE, "markeredgewidth": 0.6, "zorder": 5},
}
MEAN_STYLE = {"color": INK, "linestyle": (0, (2.6, 1.3)), "linewidth": 1.8, "marker": "_",
              "markersize": 9, "markeredgewidth": 1.1, "zorder": 7}

# ---- the cost table
CUTOFF = "2026-11-13T05:21:59+00:00"
"""The ledger row that ends the count: the last batch of amendment R12."""
APPROVAL_GROUPS = {
    "1-pilots": "The first pilots, replay probes and validity runs",
    "2-arc-seed1": "ARC-AGI-3: Standard and Provider Adapter",
    "3-arc": "ARC-AGI-3: Summary + notes and Summary only",
    "3-persistgym": "Probe on GPT-6 Luna: main runs, controls and repeats",
    "4-haiku": "Probe on Claude Haiku 5.5: the replication (amendment R8)",
    "5-haiku-notes": "Claude Haiku 5.5, Window + notes (R9)",
    "6-haiku-provenance": "Claude Haiku 5.5, two variants of the notes instruction (R10)",
    "7-haiku-control": "Claude Haiku 5.5, a later Window + notes control (R11)",
    "8-r12": "Notes instructions on two models, and a block window (R12)",
}

FIGURES = ("fig_probe_two_models", "fig_arc_path")
OUTPUTS = (*(f"{f}.{ext}" for f in FIGURES for ext in ("svg", "png", "pdf")),
           "costs.json", "costs.md", "meta.json")


# ------------------------------------------------------------------ data

def probe_panels(root: Path) -> list[tuple[str, dict[tuple[str, str], float]]]:
    """(model, {(harness cell, task cell): success rate}) in the study's order. The second model's
    window + notes row comes from its own later run (R9), as in `analysis.agent27_figures`."""
    def read(*path: str) -> dict:
        return json.loads(root.joinpath(*path).read_text(encoding="utf-8"))

    panels = [(name, rates(read(exp, run, "h1h3.json"))) for name, exp, run in PANELS]
    notes = read("haiku_notes", HAIKU_NOTES_OUTPUT, "notes.json")
    panels[1][1].update(notes_rates(notes))
    return panels


def task_columns() -> list[tuple[str, str, str]]:
    """(distance, lookup, kind) of each column, from left to right."""
    return [(d, r, k) for d, _ in DISTANCES for r, _ in LOOKUPS for k, _ in KINDS]


def approval_group(row: dict) -> str:
    """The approval block a ledger row was spent under, from its notes."""
    found = [p.strip().removeprefix("approved_block=") for p in row["notes"].split(";")
             if p.strip().startswith("approved_block=")]
    if len(found) != 1:
        raise ValueError(f"{row['run_id']}: {len(found)} approval blocks in its notes")
    return found[0]


def cost_summary(rows: list[dict], cutoff: str = CUTOFF) -> dict:
    """The billed estimate of the ledger rows up to and including `cutoff`, in total, by model, by
    approval group and by both. Every group is in the order of its first row. Amounts are exact
    sums of the ledger's decimals, as strings."""
    end = datetime.fromisoformat(cutoff)
    used = [r for r in rows if datetime.fromisoformat(r["timestamp_utc"]) <= end]
    if not used or max(datetime.fromisoformat(r["timestamp_utc"]) for r in used) != end:
        raise ValueError(f"no ledger row at the cut-off {cutoff}")
    zero = {"rows": 0, "calls": 0, "usd": Decimal(0)}
    total = dict(zero)
    tables: dict[str, dict] = {"by_model": {}, "by_group": {}, "by_group_and_model": {}}
    for r in used:
        if not r["cost_usd_billed_est"].strip():
            raise ValueError(f"{r['run_id']}: no billed estimate")
        model, group = r["model_requested"], approval_group(r)
        for t in (total, tables["by_model"].setdefault(model, dict(zero)),
                  tables["by_group"].setdefault(group, dict(zero)),
                  tables["by_group_and_model"].setdefault((group, model), dict(zero))):
            t["rows"] += 1
            t["calls"] += int(r["n_calls"])
            t["usd"] += Decimal(r["cost_usd_billed_est"])

    def out(t: dict) -> dict:
        return {"rows": t["rows"], "calls": t["calls"], "cost_usd_billed_est": str(t["usd"])}

    return {
        "ledger": "results/costs.csv", "column": "cost_usd_billed_est", "cutoff_utc": cutoff,
        "first_row_utc": used[0]["timestamp_utc"], "last_row_run_id": used[-1]["run_id"],
        "total": out(total),
        "by_model": [{"model": m, "name": MODEL_NAMES[m], **out(t)}
                     for m, t in tables["by_model"].items()],
        "by_group": [{"group": g, "what": APPROVAL_GROUPS[g], **out(t)}
                     for g, t in tables["by_group"].items()],
        "by_group_and_model": [{"group": g, "model": m, "name": MODEL_NAMES[m], **out(t)}
                               for (g, m), t in tables["by_group_and_model"].items()],
    }


def usd(amount: str) -> str:
    """'1,111.69' from '1111.686213'."""
    return f"{Decimal(amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):,}"


def costs_md(c: dict) -> str:
    """`cost_summary`'s tables in Markdown."""
    def table(head: tuple[str, ...], rows: list[tuple[str, ...]]) -> list[str]:
        numeric = ("Runs", "Model calls", "Billed estimate (USD)")
        return ["| " + " | ".join(head) + " |",
                "|" + "|".join("---:" if h in numeric else "---" for h in head) + "|",
                *("| " + " | ".join(r) + " |" for r in rows), ""]

    def nums(t: dict) -> tuple[str, str, str]:
        return str(t["rows"]), f"{t['calls']:,}", usd(t["cost_usd_billed_est"])

    t, tail = c["total"], ("Runs", "Model calls", "Billed estimate (USD)")
    total = nums(t)
    lines = [
        "# Cost of the model calls", "",
        (f"All model calls up to and including the ledger row of {c['cutoff_utc']} cost an "
         f"estimated ${total[2]}: {total[1]} calls in {total[0]} runs, pilots and replaced runs "
         "included."), "",
        ("The amounts are the `cost_usd_billed_est` column of `results/costs.csv`: the tokens "
         "each provider reported, times its dated list prices. Cached input and cache writes are "
         "counted at their own prices, and a call served on the half-price tier at half price. "
         "They are estimates. The providers' "
         "invoices were not used. Each ledger row is one run. Amounts are rounded to the cent, so "
         "a column of rounded parts can differ from its total by a cent or two."), "",
        "## By model", "",
        *table(("Model", *tail), [*((m["name"], *nums(m)) for m in c["by_model"]),
                                  ("Total", *total)]),
        "## By approval group", "",
        ("Each group is one spending approval, recorded in `results/decisions.md` before its runs. "
         "The model and group orders are those of the first run."), "",
        *table(("Group", "What it paid for", *tail),
               [*((f"`{g['group']}`", g["what"], *nums(g)) for g in c["by_group"]),
                ("Total", "", *total)]),
        "## By approval group and model", "",
        *table(("Group", "Model", *tail),
               [*((f"`{g['group']}`", g["name"], *nums(g)) for g in c["by_group_and_model"]),
                ("Total", "", *total)]),
    ]
    return "\n".join(lines)


# ------------------------------------------------------------------ figures

def fig_probe(panels: list[tuple[str, dict[tuple[str, str], float]]]):
    """The heat map, drawn in one axes whose unit is a point of the printed page (y downward)."""
    left, right, row_h, title_h, head_h = 35.5, 0.5, 18.5, 14.0, 44.0
    pair_gap, half_gap = 2.0, 5.0           # between the lookup pairs, between far and near
    width = WIDTH_IN * PT
    col_w = (width - left - right - 2 * pair_gap - half_gap) / 8
    rows = [[(k, lab) for k, lab in HARNESS_ROWS if any(key == k for key, _ in r)]
            for _, r in panels]
    height = head_h + sum(title_h + row_h * len(rs) for rs in rows) + 1.0
    cmap = LinearSegmentedColormap.from_list("blues", BLUES)
    cols = task_columns()
    x0 = [left + col_w * j + pair_gap * (j // 2 - j // 4) + half_gap * (j // 4) for j in range(8)]

    fig = plt.figure(figsize=(WIDTH_IN, height / PT))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    def text(x: float, y: float, s: str, **kw) -> None:
        ax.text(x, y, s, **{"fontsize": SMALL, "color": INK, "ha": "center", "va": "baseline",
                            **kw})

    def row_label(y: float, s: str, **kw) -> None:
        """One or two lines, right-aligned to the cells and centered on `y`."""
        parts = s.split("\n")
        for n, part in enumerate(parts):
            text(left - 3, y + 2.6 + LEADING * (n - (len(parts) - 1) / 2), part, ha="right", **kw)

    def rule(j0: int, j1: int, y: float) -> None:
        ax.plot([x0[j0] + 1, x0[j1] + col_w - 1], [y, y], color=INK_2, linewidth=0.5,
                clip_on=False, solid_capstyle="butt")

    row_label(13, "Success\n(%)", color=INK_2)
    for i, (_, lab) in enumerate(DISTANCES):
        text((x0[4 * i] + x0[4 * i + 3] + col_w) / 2, 7.6, lab)
        rule(4 * i, 4 * i + 3, 10.6)
        for p, (_, look) in enumerate(LOOKUPS):
            j = 4 * i + 2 * p
            text((x0[j] + x0[j + 1] + col_w) / 2, 19.4, look)
            rule(j, j + 1, 22.4)
            for q, (_, kind) in enumerate(KINDS):
                # one line each: side by side the two words are wider than their columns
                text(x0[j + q] + col_w / 2, 31.6 + LEADING * q, kind)

    y = head_h
    for (model, r), rs in zip(panels, rows, strict=True):
        text(0.5, y + title_h - 4.2, MODEL_NAMES[model], ha="left", fontsize=TITLE, fontweight="bold")
        y += title_h
        edges = [y + row_h * i for i in range(len(rs) + 1)]
        grid = [[r[(k, f"{kind}-{look}-{dist}")] for dist, look, kind in cols] for k, _ in rs]
        for j in range(0, 8, 2):                # one block of vector cells per lookup pair
            ax.pcolormesh([x0[j], x0[j] + col_w, x0[j] + 2 * col_w], edges,
                          [row[j:j + 2] for row in grid], cmap=cmap, vmin=0, vmax=1,
                          edgecolors=SURFACE, linewidth=0.8, clip_on=False)
        for i, ((_, lab), row) in enumerate(zip(rs, grid, strict=True)):
            row_label(edges[i] + row_h / 2, lab)
            for j, v in enumerate(row):
                text(x0[j] + col_w / 2, edges[i] + row_h / 2 + 2.6, label(v),
                     color=SURFACE if v > 0.6 else INK)
        y = edges[-1]
    return fig


def fig_arc(scores: dict[str, dict[str, float]]):
    width, height, key = WIDTH_IN * PT, 2.45 * PT, 17
    fig = plt.figure(figsize=(WIDTH_IN, height / PT))
    left, bottom = 29, 21
    ax = fig.add_axes((left / width, bottom / height, (width - left - 0.5) / width,
                       (height - bottom - key) / height))
    x = list(range(len(CONFIGS)))
    for g, by in scores.items():
        ax.plot(x, [by[c] for c in CONFIGS], label=g, clip_on=False,
                **{"linewidth": 1.3, "markeredgewidth": 1.1, **GAME_STYLES[g]})
    mean = [sum(by[c] for by in scores.values()) / len(scores) for c in CONFIGS]
    ax.plot(x, mean, label="Mean", clip_on=False, **MEAN_STYLE)

    def note(i: float, v: float, s: str, dx: float, dy: float, **kw) -> None:
        """Text whose baseline starts `dx`, `dy` points from the data point (i, v)."""
        ax.annotate(s, (i, v), xytext=(dx, dy), textcoords="offset points", fontsize=SMALL,
                    color=INK, annotation_clip=False, zorder=8, **{"va": "baseline", **kw})

    end = {g: by[CONFIGS[-1]] for g, by in scores.items()}
    note(3, end["FT09"], "FT09", 7, 1.6)
    note(3, end["SB26"], "SB26", 7, 1.6 - LEADING)
    note(3, end["CD82"], "CD82", 7, 1.6)
    note(3, end["CD82"], "Mean", 7, 1.6 - LEADING)
    note(3, end["CD82"], f"{mean[3]:.1f}", 7, 1.6 - 2 * LEADING)
    note(3, end["R11L"], "R11L", 7, -2.3)
    note(0, mean[0], f"{mean[0]:.1f}", -6.5, -1.5, ha="right")
    note(1, mean[1], f"{mean[1]:.1f}", 6.5, 1)
    note(2, mean[2], f"{mean[2]:.1f}", 0, 8, ha="center")
    for i, c in enumerate(CONFIGS):
        for n, part in enumerate(CONFIG_LABELS[c].split("\n")):
            note(i, 0, part, 0, -10.5 - LEADING * n, ha="center")

    ax.set_facecolor("none")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.spines["bottom"].set_linewidth(0.5)
    ax.yaxis.grid(True, color=GRID, linewidth=0.5, clip_on=False)
    ax.set_axisbelow(True)
    ax.set_xlim(-0.44, 3.49)
    ax.set_ylim(0, 104)
    ax.set_yticks(range(0, 101, 20))
    ax.set_xticks(x, [])
    ax.tick_params(axis="x", color=INK_2, length=2, width=0.5)
    ax.tick_params(axis="y", labelsize=SMALL, labelcolor=INK, length=0, pad=2)
    ax.set_ylabel("ARC score (RHAE, 0 to 100)", fontsize=SMALL, color=INK, labelpad=2)
    # above the plot, where no marker of the key can be read as a score
    fig.legend(frameon=False, fontsize=SMALL, loc="upper right", labelcolor=INK, ncols=5,
               handlelength=2.3, handletextpad=0.4, columnspacing=0.9, borderpad=0,
               borderaxespad=0, bbox_to_anchor=((width - 1) / width, 1 - 2.5 / height))
    return fig


def save(fig, stem: Path) -> None:
    """SVG, PNG (600 dpi) and PDF at the figure's exact size, without the time of writing."""
    with plt.rc_context({"svg.fonttype": "path", "svg.hashsalt": stem.name, "pdf.fonttype": 42}):
        fig.savefig(stem.with_suffix(".svg"), facecolor=SURFACE, metadata={"Date": None})
        fig.savefig(stem.with_suffix(".png"), facecolor=SURFACE, dpi=600)
        fig.savefig(stem.with_suffix(".pdf"), facecolor=SURFACE, metadata={"CreationDate": None})
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results-root", type=Path, default=RESULTS)
    ap.add_argument("--out-root", type=Path, default=None,
                    help="the folder that gets the <UTC> folder (default: figures_agent27 under "
                         "the results root)")
    a = ap.parse_args(argv)
    root = a.results_root
    now = datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    git = runmeta.git_state()
    panels, scores = probe_panels(root), arc_scores(root)
    cost = cost_summary(costs.read_rows(root / "costs.csv"))
    out = (a.out_root or root / "figures_agent27") / run_id
    out.mkdir(parents=True)                     # never into an existing run's folder
    save(fig_probe(panels), out / FIGURES[0])
    save(fig_arc(scores), out / FIGURES[1])
    (out / "costs.json").write_text(json.dumps(cost, indent=2, ensure_ascii=False) + "\n",
                                    encoding="utf-8", newline="\n")
    (out / "costs.md").write_text(costs_md(cost), encoding="utf-8", newline="\n")
    runmeta.write_meta(
        out, git=git, experiment="figures_agent27", run_id=run_id,
        cell_or_config="agent27_vector_figures",
        config={"h1h3_output": H1H3_OUTPUT, "h1h3_haiku_output": H1H3_HAIKU_OUTPUT,
                "haiku_notes_output": HAIKU_NOTES_OUTPUT, "arc": "arc_h4.load",
                "cost_cutoff_utc": CUTOFF, "width_in": WIDTH_IN},
        model_requested=None, model_returned=None, reasoning_effort=None,
        reasoning_context_requested=None, reasoning_context_echoed=None, template_id=None,
        repeat_index=None, seeds=None, started_utc=now.isoformat(timespec="seconds"),
        finished_utc=runmeta.utc_now(), exit_reason="completed", tokens=None, cost_usd=0.0,
        raw_transcript_path=None, outputs=list(OUTPUTS), paid_calls=0, runs=[])
    print(f"written: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

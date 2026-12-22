"""analysis.agent27_vector_figures: the figures' values, words, sizes and layout, and the costs."""

from __future__ import annotations

import json
import re
from decimal import Decimal

import pytest
from matplotlib import font_manager

from analysis import agent27_vector_figures as vf
from common import costs

CODES = re.compile(r"\b[FWS]-|\bS[0-9]\b|Σ|gpt-|claude-|nonrec|\brec\b", re.ASCII)


@pytest.fixture(scope="module")
def panels():
    return vf.probe_panels(vf.RESULTS)


@pytest.fixture(scope="module")
def scores():
    return vf.arc_scores(vf.RESULTS)


@pytest.fixture(scope="module")
def ledger():
    return costs.read_rows(vf.RESULTS / "costs.csv")


@pytest.fixture(params=["probe", "arc"])
def fig(request, panels, scores):
    f = vf.fig_probe(panels) if request.param == "probe" else vf.fig_arc(scores)
    yield f
    vf.plt.close(f)


def texts(fig) -> list:
    return [t for t in fig.findobj(vf.plt.Text) if t.get_text().strip() and t.get_visible()]


def row(when: str, model: str, group: str, calls: int, cost: str) -> dict:
    return {"timestamp_utc": when, "run_id": when, "model_requested": model, "n_calls": str(calls),
            "cost_usd_billed_est": cost, "notes": f"approved_block={group}; git_dirty=False"}


# ------------------------------------------------------------------ figures

def test_the_figures_keep_the_column_width_and_the_smallest_font(fig):
    assert fig.get_figwidth() == vf.WIDTH_IN == 3.45
    assert {t.get_fontsize() for t in texts(fig)} == {8}        # IEEE's template asks for 8 pt


def test_the_figures_use_no_codes(fig):
    assert not [t.get_text() for t in texts(fig) if CODES.search(t.get_text())]


@pytest.mark.skipif("Times New Roman" not in {f.name for f in font_manager.fontManager.ttflist},
                    reason="the layout is set for Times New Roman")
def test_no_text_is_cut_off_or_overlaps_another(fig):
    fig.set_dpi(600)                                      # as the PNG: no coarse hinting
    fig.canvas.draw()
    boxes = [(t.get_text(), t.get_window_extent()) for t in texts(fig)]
    for s, b in boxes:
        assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.x1 and b.y1 <= fig.bbox.y1, s
    for i, (s, b) in enumerate(boxes):
        for s2, b2 in boxes[i + 1:]:
            dx, dy = min(b.x1, b2.x1) - max(b.x0, b2.x0), min(b.y1, b2.y1) - max(b.y0, b2.y0)
            # a text's box includes its descenders' room, so stacked lines may touch a little
            assert dx <= 0 or dy <= 0.15 * min(b.height, b2.height), (s, s2)


def test_the_probe_figure_shows_every_counted_rate_in_its_cell(panels):
    fig = vf.fig_probe(panels)
    ax = fig.axes[0]
    names = [n for n, _ in panels]
    assert names == ["gpt-6-luna", "claude-haiku-5-5"]
    blocks = [c for c in ax.collections if c.__class__.__name__ == "QuadMesh"]
    assert len(blocks) == 8 and not ax.images             # vector cells: 4 blocks per model
    found = {}
    for b in blocks:
        xy, values = b.get_coordinates(), b.get_array()
        for i in range(values.shape[0]):
            for j in range(values.shape[1]):
                (xa, ya), (xb, yb) = xy[i, j], xy[i + 1, j + 1]
                inside = [t.get_text() for t in texts(fig)
                          if xa < t.get_position()[0] < xb and ya < t.get_position()[1] < yb]
                assert inside == [vf.label(values[i, j])]
                found[(ya, xa)] = float(values[i, j])
    cols = [f"{k}-{r}-{d}" for d, r, k in vf.task_columns()]
    assert cols[:2] == ["observed-nonrec-far", "derived-nonrec-far"] and len(set(cols)) == 8
    want = [r[(k, c)] for _, r in panels for k, _ in vf.HARNESS_ROWS if (k, cols[0]) in r
            for c in cols]
    assert [found[k] for k in sorted(found)] == want and len(want) == (4 + 3) * 8
    assert want[8:10] == [0.075, 0.08]                    # GPT-6 Luna, Window: 15 and 16 of 200
    vf.plt.close(fig)


def test_the_arc_figure_draws_every_score_at_its_value(scores):
    fig = vf.fig_arc(scores)
    lines = {ln.get_label(): ln for ln in fig.axes[0].lines if not ln.get_label().startswith("_")}
    assert list(lines) == ["FT09", "SB26", "R11L", "CD82", "Mean"]
    for g, by in scores.items():
        assert list(lines[g].get_ydata()) == [by[c] for c in vf.CONFIGS]
    for ln in lines.values():
        assert list(ln.get_xdata()) == [0, 1, 2, 3]       # no offsets
    assert [round(v, 1) for v in lines["Mean"].get_ydata()] == [9.2, 63.1, 36.3, 71.8]
    assert {"9.2", "63.1", "36.3", "71.8"} <= {t.get_text() for t in texts(fig)}
    looks = {(ln.get_marker(), str(ln._dash_pattern)) for ln in lines.values()}
    assert len({m for m, _ in looks}) == len({d for _, d in looks}) == 5   # grayscale
    vf.plt.close(fig)


# ------------------------------------------------------------------ costs

def test_the_ledger_up_to_the_cutoff(ledger):
    c = vf.cost_summary(ledger)
    assert c["total"] == {"rows": 124, "calls": 521713, "cost_usd_billed_est": "1111.686213"}
    assert vf.usd(c["total"]["cost_usd_billed_est"]) == "1,111.69"
    assert c == vf.cost_summary(ledger[:124])             # the first 124 data rows, and only they
    assert ledger[123]["timestamp_utc"] == vf.CUTOFF
    assert c["last_row_run_id"] == ledger[123]["run_id"]
    assert len({r["run_id"] for r in ledger[:124]}) == 124     # "runs" in costs.md
    for table in ("by_model", "by_group", "by_group_and_model"):
        for k in ("rows", "calls"):
            assert sum(t[k] for t in c[table]) == c["total"][k]
        assert sum(Decimal(t["cost_usd_billed_est"]) for t in c[table]) == Decimal("1111.686213")
    assert {m["name"]: vf.usd(m["cost_usd_billed_est"]) for m in c["by_model"]} == {
        "GPT-6.1 Sol": "16.60", "GPT-6 Luna": "75.38", "Gemini 3.8 Flash": "528.44",
        "Claude Haiku 5.5": "364.72", "Claude Sonnet 5.5": "126.54"}
    assert [g["group"] for g in c["by_group"]] == list(vf.APPROVAL_GROUPS)


def test_the_cutoff_is_inclusive_and_must_be_a_row():
    rows = [row("2026-10-02T00:00:00+00:00", "gpt-6-luna", "1-pilots", 4, "0.10"),
            row("2026-10-03T00:00:00+00:00", "gemini-3.8-flash", "1-pilots", 5, "0.20"),
            row("2026-10-04T00:00:00+00:00", "gpt-6-luna", "3-persistgym", 7, "9.00")]
    c = vf.cost_summary(rows, cutoff="2026-10-03T00:00:00+00:00")
    assert c["total"] == {"rows": 2, "calls": 9, "cost_usd_billed_est": "0.30"}
    assert [(g["group"], g["rows"]) for g in c["by_group"]] == [("1-pilots", 2)]
    with pytest.raises(ValueError, match="no ledger row at the cut-off"):
        vf.cost_summary(rows, cutoff="2026-10-03T12:00:00+00:00")


def test_a_row_without_a_cost_or_an_approval_is_refused():
    when = "2026-10-02T00:00:00+00:00"
    with pytest.raises(ValueError, match="no billed estimate"):
        vf.cost_summary([row(when, "gpt-6-luna", "1-pilots", 4, "")], cutoff=when)
    with pytest.raises(ValueError, match="0 approval blocks"):
        vf.cost_summary([{**row(when, "gpt-6-luna", "x", 4, "1"), "notes": ""}], cutoff=when)


# ------------------------------------------------------------------ the run

def test_run_on_committed_outputs(tmp_path):
    assert vf.main(["--out-root", str(tmp_path)]) == 0
    (out,) = tmp_path.iterdir()
    assert re.fullmatch(r"\d{8}T\d{6}Z", out.name)
    assert sorted(p.name for p in out.iterdir()) == sorted(vf.OUTPUTS)
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["run_id"] == out.name and meta["config"]["cost_cutoff_utc"] == vf.CUTOFF
    for f in vf.FIGURES:
        svg = (out / f"{f}.svg").read_text(encoding="utf-8")
        assert 'width="248.4pt"' in svg                   # 3.45 in
        for tag in ("<image", "<text", "clip-path", "clipPath", "<filter", "opacity"):
            assert tag not in svg, (f, tag)
    md = (out / "costs.md").read_text(encoding="utf-8")
    assert "an estimated $1,111.69: 521,713 calls in 124 runs" in md
    assert json.loads((out / "costs.json").read_text(encoding="utf-8"))["total"]["rows"] == 124

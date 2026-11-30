"""Tests for analysis/g50t_gemini_window.py (no recordings needed)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _module():
    spec = importlib.util.spec_from_file_location(
        "g50t_gemini_window", REPO / "analysis" / "g50t_gemini_window.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_stats_median_p90_max():
    w = _module()
    assert w._stats([]) is None
    s = w._stats([1, 1, 1, 2, 2, 3, 3, 4, 5, 7])
    assert s == {"median": 2.5, "p90": 5, "max": 7, "min": 1, "n": 10}
    assert w._stats([2])["p90"] == 2


def test_stored_fit_and_other_runs_come_from_route_a():
    w = _module()
    fit, source = w.stored_fit()
    assert source.startswith("results/realplay_verify/")
    assert fit.config == w.CONFIG and fit.ok
    # route A's other five G50T Standard runs held at most 12 frames
    assert w.other_runs_max_frames() == 12

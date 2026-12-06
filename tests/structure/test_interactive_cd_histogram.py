"""The interactive figure ``cd_histogram``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_bars_are_the_histogram_of_the_pairwise_correlations() -> None:
    fig = xv.interactive.cd_histogram(PANEL, "income")
    data = xv.data.cd_histogram(PANEL, "income")
    bars = fig.data[0]
    np.testing.assert_allclose(bars.x, data.edges[:-1])
    np.testing.assert_allclose(bars.y, data.counts)
    assert bars.width == pytest.approx(data.edges[1] - data.edges[0])
    assert tuple(fig.layout.xaxis.range) == (-1, 1) and fig.layout.bargap == 0


def test_the_average_correlation_and_zero_are_marked() -> None:
    fig = xv.interactive.cd_histogram(PANEL, "income")
    data = xv.data.cd_histogram(PANEL, "income")
    assert sorted(s.x0 for s in fig.layout.shapes) == sorted([0.0, float(data.average)])
    assert any(f"{data.average:.2f}" in a.text for a in fig.layout.annotations)


def test_the_correlations_of_the_highlighted_units_are_ticks_under_the_bars_with_a_key() -> None:
    fig = xv.interactive.cd_histogram(PANEL, "income", highlight=["C03", "C17"])
    data = xv.data.cd_histogram(PANEL, "income", highlight=["C03", "C17"])
    ticks = [t for t in fig.data if getattr(t, "mode", None) == "markers"]
    assert [t.name for t in ticks] == ["C03", "C17"] and fig.layout.showlegend is True
    for trace, corr in zip(ticks, data.highlight_corr, strict=True):
        np.testing.assert_allclose(trace.x, corr[np.isfinite(corr)])
    assert fig.layout.yaxis.range[0] < 0
    hidden = xv.interactive.cd_histogram(PANEL, "income", highlight=["C03"], legend=False)
    assert not hidden.layout.showlegend


def test_a_minimum_overlap_that_no_pair_reaches_says_so_in_the_title() -> None:
    fig = xv.interactive.cd_histogram(PANEL, "income", min_overlap=13)
    data = xv.data.cd_histogram(PANEL, "income", min_overlap=13)
    assert data.n_pairs == 0 and "13" in fig.layout.title.text

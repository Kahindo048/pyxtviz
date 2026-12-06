"""The interactive figure ``rank_stability``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_heatmap_is_the_rank_correlation_between_periods() -> None:
    fig = xv.interactive.rank_stability(PANEL, "output")
    data = xv.data.rank_stability(PANEL, "output")
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.rho, equal_nan=True)
    assert (heat.zmin, heat.zmax) == (-1.0, 1.0)
    assert len(heat.x) == len(heat.y) == data.positions.size


def test_the_first_period_is_on_top_and_the_cells_are_square() -> None:
    fig = xv.interactive.rank_stability(PANEL, "output")
    assert fig.layout.yaxis.autorange == "reversed" and fig.layout.yaxis.scaleanchor == "x"


def test_the_numbers_are_written_only_beside_the_diagonal() -> None:
    fig = xv.interactive.rank_stability(PANEL, "output")
    data = xv.data.rank_stability(PANEL, "output")
    text = np.asarray(fig.data[0].text)
    k = data.positions.size
    assert k <= 12
    for a in range(k):
        for b in range(k):
            assert (text[a, b] != "") == (abs(a - b) <= 1 and np.isfinite(data.rho[a, b]))
    assert text[0, 0] == f"{data.rho[0, 0]:.2f}"


def test_the_note_gives_the_mean_correlation_of_consecutive_periods() -> None:
    fig = xv.interactive.rank_stability(PANEL, "output")
    data = xv.data.rank_stability(PANEL, "output")
    assert any(f"{data.mean_consecutive:.2f}" in a.text for a in fig.layout.annotations)

"""The interactive figure ``pairplot``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

VARIABLES = ["growth", "income", "wage", "trade"]


def test_the_diagonal_has_a_histogram_and_the_lower_part_the_scatters() -> None:
    fig = xv.interactive.pairplot(PANEL, VARIABLES)
    data = xv.data.pairplot(PANEL, VARIABLES)
    bars = [t for t in fig.data if t.type == "bar"]
    assert len(bars) == 4
    np.testing.assert_allclose(bars[0].y, data.hist_counts[0])
    clouds = [t for t in fig.data if t.type == "scatter" and t.mode == "markers"]
    assert len(clouds) == 2 * 6  # observations and unit means of each of the 6 pairs
    np.testing.assert_allclose(clouds[0].x, data.sample[:, 0])
    np.testing.assert_allclose(clouds[0].y, data.sample[:, 1])


def test_the_upper_part_says_the_three_correlations_of_each_pair() -> None:
    fig = xv.interactive.pairplot(PANEL, VARIABLES)
    texts = [a.text for a in fig.layout.annotations]
    data = xv.data.pairplot(PANEL, VARIABLES)
    assert f"{data.corr['overall'][1, 0]:.2f}" in texts[0]
    assert len(texts) == 3 * 6 + 1  # three lines per upper cell, and the note
    assert fig.layout.xaxis2.visible is False


def test_the_variables_name_the_first_column_and_the_last_row() -> None:
    fig = xv.interactive.pairplot(PANEL, VARIABLES)
    assert fig.layout.yaxis.title.text == "growth" and fig.layout.yaxis5.title.text == "income"
    assert fig.layout.xaxis13.title.text == "growth" and fig.layout.xaxis16.title.text == "trade"
    assert (
        fig.layout.xaxis.showticklabels is False and fig.layout.xaxis13.showticklabels is not False
    )


def test_a_single_variable_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.pairplot(PANEL, ["growth"])

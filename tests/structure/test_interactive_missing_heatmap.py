"""The interactive figure ``missing_heatmap``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_the_map_is_the_share_of_missing_values_in_percent_by_variable_and_period() -> None:
    fig = xv.interactive.missing_heatmap(PANEL)
    data = xv.data.missing_heatmap(PANEL)
    (heat,) = fig.data
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.share * 100, equal_nan=True)
    assert (heat.zmin, heat.zmax) == (0, 100)
    assert len(heat.x) == data.n_columns
    assert len(heat.y) == len(data.names)


def test_each_row_is_named_with_its_share_of_missing_values() -> None:
    (heat,) = xv.interactive.missing_heatmap(PANEL).data
    data = xv.data.missing_heatmap(PANEL)
    rows = dict(zip(data.names, heat.y, strict=True))
    assert rows["trade"] == "trade (7 %)" and rows["growth"] == "growth (0 %)"


def test_over_unit_draws_one_column_per_unit_the_most_incomplete_first() -> None:
    fig = xv.interactive.missing_heatmap(PANEL, over="unit")
    data = xv.data.missing_heatmap(PANEL, over="unit")
    assert list(fig.data[0].x) == [str(u) for u in data.labels]
    assert fig.layout.xaxis.title.text.startswith("Units")
    shares = np.nan_to_num(np.asarray(fig.data[0].z, dtype=float)).sum(axis=0)
    assert shares[0] >= shares[-1]


def test_it_has_the_axes_and_the_title_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.missing_heatmap(PANEL)
    axes = xv.missing_heatmap(PANEL)
    assert fig.layout.xaxis.title.text == axes.get_xlabel() == "year"
    overall = float(np.mean(xv.data.missing_heatmap(PANEL).pct_missing))
    assert fig.layout.title.text == f"Missing values: {overall:.1f} % of the cells of 7 variables"


def test_a_complete_panel_says_so_in_its_title() -> None:
    complete = xv.interactive.missing_heatmap(synthetic_panel(10, 5), ["growth", "income"])
    assert complete.layout.title.text == "No value is missing in these 2 variables"


def test_over_must_be_period_or_unit() -> None:
    with pytest.raises(VizError):
        xv.interactive.missing_heatmap(PANEL, over="variable")

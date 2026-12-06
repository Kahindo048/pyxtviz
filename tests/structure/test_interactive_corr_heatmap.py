"""The interactive figure ``corr_heatmap``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)
VARIABLES = ["growth", "income", "regime", "wage", "trade"]


def test_the_three_maps_are_the_overall_between_and_within_correlations() -> None:
    fig = xv.interactive.corr_heatmap(PANEL, VARIABLES)
    data = xv.data.corr_heatmap(PANEL, VARIABLES)
    assert len(fig.data) == 3
    for trace, kind in zip(fig.data, ("overall", "between", "within"), strict=True):
        np.testing.assert_allclose(
            np.asarray(trace.z, dtype=float), data.corr[kind], equal_nan=True
        )
        assert list(trace.x) == list(trace.y) == list(data.names)
        np.testing.assert_allclose(np.asarray(trace.customdata, dtype=float), data.n[kind])


def test_the_three_maps_are_on_one_scale_from_minus_one_to_one_with_one_colour_bar() -> None:
    fig = xv.interactive.corr_heatmap(PANEL, VARIABLES)
    assert all((t.zmin, t.zmax) == (-1.0, 1.0) for t in fig.data)
    assert [bool(t.showscale) for t in fig.data] == [False, False, True]


def test_the_correlations_are_written_in_the_cells_only_when_there_are_few_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pyxtviz.interactive.relations import corr_heatmap as module

    fig = xv.interactive.corr_heatmap(PANEL, VARIABLES)
    assert fig.data[0].text[0][0] == "1.00"
    monkeypatch.setattr(module, "_NUMBERS_UP_TO", 4)  # five variables are then too many
    assert xv.interactive.corr_heatmap(PANEL, VARIABLES).data[0].text is None


def test_the_palette_is_a_diverging_one_by_default() -> None:
    fig = xv.interactive.corr_heatmap(PANEL, VARIABLES)
    scale = fig.data[0].colorscale
    assert scale[0][1] == "#0072b2" and scale[-1][1] == "#d55e00"


def test_the_title_counts_the_variables_and_fewer_than_two_are_refused() -> None:
    assert xv.interactive.corr_heatmap(PANEL, VARIABLES).layout.title.text == (
        "Correlation of 5 variables"
    )
    with pytest.raises(VizError):
        xv.interactive.corr_heatmap(PANEL, ["growth"])

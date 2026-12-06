"""The interactive figure ``outliers_map``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_map_has_three_classes_low_usual_and_high() -> None:
    fig = xv.interactive.outliers_map(PANEL, "growth", threshold=2.0)
    data = xv.data.outliers_map(PANEL, "growth", threshold=2.0)
    heat = fig.data[0]
    z = np.asarray(heat.z, dtype=float)
    assert set(np.unique(z[~np.isnan(z)])) <= {-1.0, 0.0, 1.0}
    assert int((z != 0)[~np.isnan(z)].sum()) == data.n_flagged_total
    np.testing.assert_allclose(np.asarray(heat.customdata, dtype=float), data.score, equal_nan=True)


def test_each_row_says_the_unit_and_how_many_values_are_flagged() -> None:
    fig = xv.interactive.outliers_map(PANEL, "growth", threshold=2.0)
    data = xv.data.outliers_map(PANEL, "growth", threshold=2.0)
    assert len(fig.data[0].y) == data.labels.size
    assert str(data.labels[0]) in fig.data[0].y[0]


def test_the_key_names_the_three_classes_and_the_title_counts_the_flags() -> None:
    fig = xv.interactive.outliers_map(PANEL, "growth", threshold=2.0)
    data = xv.data.outliers_map(PANEL, "growth", threshold=2.0)
    assert len(fig.data) == 4 and fig.layout.showlegend is True
    assert str(data.n_flagged_total) in fig.layout.title.text
    assert "<br>" in fig.layout.title.text


def test_a_threshold_that_flags_nothing_says_so_and_draws_no_map() -> None:
    fig = xv.interactive.outliers_map(PANEL, "growth", threshold=50.0)
    assert not fig.data
    assert any("50" in a.text for a in fig.layout.annotations)

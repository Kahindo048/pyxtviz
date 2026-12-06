"""The interactive figure ``residual_by_unit``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_each_unit_is_a_point_at_the_sd_of_its_residuals() -> None:
    fig = xv.interactive.residual_by_unit(PANEL, "growth")
    data = xv.data.residual_by_unit(PANEL, "growth")
    points = fig.data[1]
    np.testing.assert_allclose(points.x, data.sd)
    assert list(points.text) == [str(u) for u in data.labels]
    np.testing.assert_array_equal(points.customdata[:, 0], data.n_obs)


def test_the_overall_sd_is_the_dashed_line_that_the_stems_start_from() -> None:
    fig = xv.interactive.residual_by_unit(PANEL, "growth")
    data = xv.data.residual_by_unit(PANEL, "growth")
    assert [s.x0 for s in fig.layout.shapes] == [pytest.approx(data.overall_sd)]
    stems = fig.data[0].x
    assert stems[0] == pytest.approx(data.overall_sd) and stems.count(None) == data.n_units


def test_the_highlighted_unit_is_in_bold_and_the_axis_starts_at_zero() -> None:
    fig = xv.interactive.residual_by_unit(PANEL, "growth", highlight=["C03"])
    assert sum("<b>" in t for t in fig.layout.yaxis.ticktext) == 1
    assert fig.layout.xaxis.rangemode == "tozero"
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]


def test_the_title_gives_the_test_of_equal_variances() -> None:
    fig = xv.interactive.residual_by_unit(PANEL, "growth")
    data = xv.data.residual_by_unit(PANEL, "growth")
    assert str(data.n_tested) in fig.layout.title.text


def test_sorting_by_sd_or_by_unit_changes_the_axis_title() -> None:
    by_sd = xv.interactive.residual_by_unit(PANEL, "growth", sort="sd")
    by_unit = xv.interactive.residual_by_unit(PANEL, "growth", sort="unit")
    assert by_sd.layout.yaxis.title.text != by_unit.layout.yaxis.title.text

"""The figure ``simpson_check``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("simpson_check")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 2)
    assert spec.relies_on == ("between", "within") and spec.gallery[0].args == ("income", "growth")


def test_the_left_panel_has_the_points_and_the_line_of_each_unit_and_the_pooled_line() -> None:
    fig = xv.simpson_check(PANEL, "income", "growth")
    result = data.simpson_check(PANEL, "income", "growth")
    left, _ = fig.axes
    assert len(left.collections) == len(result.points_x) == 12
    first = np.asarray(left.collections[0].get_offsets())
    np.testing.assert_allclose(first[:, 0], result.points_x[0])
    thin = [line for line in left.lines if line.get_linestyle() == "-"]
    dashed = [line for line in left.lines if line.get_linestyle() == "--"]
    assert len(thin) == 12 and len(dashed) == 1
    x0, x1 = dashed[0].get_xdata()
    y0, y1 = dashed[0].get_ydata()
    assert (y1 - y0) / (x1 - x0) == pytest.approx(result.pooled.slope)


def test_the_right_panel_gives_the_three_slopes_with_their_intervals() -> None:
    fig = xv.simpson_check(PANEL, "income", "growth")
    result = data.simpson_check(PANEL, "income", "growth")
    _, right = fig.axes
    assert [t.get_text() for t in right.get_yticklabels()] == ["pooled", "between", "within"]
    dots = [c for c in right.collections if not isinstance(c, LineCollection)]
    slopes = [np.asarray(c.get_offsets())[0, 0] for c in dots]
    np.testing.assert_allclose(
        slopes, [result.pooled.slope, result.between.slope, result.within.slope]
    )
    assert right.get_xlabel() == "Slope"


def test_the_title_gives_the_verdict() -> None:
    assert xv.simpson_check(PANEL, "income", "growth")._suptitle.get_text() == (
        "growth on income: same sign pooled and within"
    )
    assert xv.simpson_check(PANEL, "income", "growth", lang="fr")._suptitle.get_text() == (
        "growth selon income : même signe poolée et intra-unité"
    )


def test_a_sample_says_how_many_units_are_drawn() -> None:
    fig = xv.simpson_check(PANEL, "income", "growth")
    left, _ = fig.axes
    assert [t.get_text() for t in left.texts] == ["12 of 60 units (seed 0)"]
    named = xv.simpson_check(PANEL, "income", "growth", units=["C03", "C17"])
    assert len(named.axes[0].collections) == 2


def test_the_french_version_names_the_panels_in_french() -> None:
    fig = xv.simpson_check(PANEL, "income", "growth", lang="fr")
    left, right = fig.axes
    assert left.get_title(loc="left") == "Points et droites de quelques unités"
    assert [t.get_text() for t in right.get_yticklabels()] == [
        "poolée",
        "entre unités",
        "intra-unité",
    ]
    assert xv.simpson_check(PANEL, "income", "growth", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.simpson_check(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.simpson_check(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.simpson_check(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``growth_distribution``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("growth_distribution")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 2)
    assert spec.relies_on == ("growth",) and spec.gallery[0].args == ("output",)


def test_a_box_per_period_spans_the_quartiles_and_a_line_marks_the_median() -> None:
    ax = xv.growth_distribution(PANEL, "output")
    result = data.growth_distribution(PANEL, "output")
    (boxes,) = [c for c in ax.containers if isinstance(c, BarContainer)]
    np.testing.assert_allclose([b.get_y() for b in boxes], result.q1)
    np.testing.assert_allclose([b.get_y() + b.get_height() for b in boxes], result.q3)
    np.testing.assert_allclose(
        [b.get_x() + b.get_width() / 2 for b in boxes], result.positions + 2000
    )
    medians = [
        c
        for c in ax.collections
        if isinstance(c, LineCollection) and len(c.get_segments()) == result.positions.size
    ]
    assert any(np.allclose([s[0, 1] for s in c.get_segments()], result.median) for c in medians)


def test_the_whiskers_reach_the_5th_and_95th_percentiles() -> None:
    ax = xv.growth_distribution(PANEL, "output")
    result = data.growth_distribution(PANEL, "output")
    lows = [c for c in ax.collections if isinstance(c, LineCollection)]
    bottoms = [np.array([s[0, 1] for s in c.get_segments()]) for c in lows]
    assert any(np.allclose(b, result.p05) for b in bottoms)
    tops = [np.array([s[1, 1] for s in c.get_segments()]) for c in lows]
    assert any(np.allclose(t, result.p95) for t in tops)


def test_the_dots_are_the_values_beyond_the_whiskers() -> None:
    ax = xv.growth_distribution(PANEL, "output")
    result = data.growth_distribution(PANEL, "output")
    (dots,) = [c for c in ax.collections if not isinstance(c, LineCollection)]
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 1], result.outlier_value)
    assert [t.get_text() for t in ax.texts] == [
        "box: middle half, line: median, whiskers: 5th and 95th percentiles; "
        f"{result.n_outliers} values beyond"
    ]


def test_the_log_option_and_the_axes_are_named() -> None:
    ax = xv.growth_distribution(PANEL, "output")
    assert (
        ax.get_ylabel() == "Growth rate" and ax.get_title() == "Growth of output over 1 period(s)"
    )
    log = xv.growth_distribution(PANEL, "output", log=True, periods=2)
    assert log.get_ylabel() == "Log growth" and "over 2 period(s)" in log.get_title()


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.growth_distribution(PANEL, "output", lang="fr")
    assert ax.get_ylabel() == "Taux de croissance"
    assert ax.get_title() == "Croissance de output sur 1 période(s)"
    assert xv.growth_distribution(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.growth_distribution(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of periods from 1 to 20"):
        xv.growth_distribution(PANEL, "output", periods=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.growth_distribution(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.growth_distribution(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

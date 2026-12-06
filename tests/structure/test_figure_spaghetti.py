"""The figure ``spaghetti``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 10, seed=4)


def grey_lines(ax: Axes) -> LineCollection:
    (found,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    return found


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("spaghetti")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 1)
    assert "spaghetti" in xv.list_kinds("dynamics")
    assert spec.default_sample == 500 and spec.relies_on == ("group_mean",)


def test_every_unit_is_a_grey_line_and_highlighted_units_are_apart_in_colour() -> None:
    ax = xv.spaghetti(PANEL, "growth", highlight=["C03", "C17"])
    assert len(grey_lines(ax).get_segments()) == 38  # 40 units, two of them drawn in colour
    theme = get_theme("paper")
    coloured = [
        matplotlib.colors.to_hex(line.get_color())
        for line in ax.lines
        if matplotlib.colors.to_hex(line.get_color()) in theme.colors[1:3]
    ]
    assert coloured == [theme.colors[1], theme.colors[2]]
    assert sorted(t.get_text() for t in ax.texts if t.get_text() in ("C03", "C17")) == [
        "C03",
        "C17",
    ]


def test_the_median_line_and_the_quartile_band_are_the_computed_ones() -> None:
    ax = xv.spaghetti(PANEL, "growth")
    result = xv.data.spaghetti(PANEL, "growth")
    (median,) = [line for line in ax.lines if line.get_color() == get_theme("paper").ink]
    np.testing.assert_allclose(median.get_ydata(), result.median)
    np.testing.assert_allclose(median.get_xdata(), result.positions + 2000)
    (band,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
    vertices = band.get_paths()[0].vertices[:, 1]
    assert vertices.min() == pytest.approx(result.q1.min())
    assert vertices.max() == pytest.approx(result.q3.max())
    assert any("median and quartiles of all units" in t.get_text() for t in ax.texts)


def test_a_missing_period_cuts_the_line_instead_of_joining_across_it() -> None:
    from _panels import unbalanced_panel

    ax = xv.spaghetti(unbalanced_panel(), "x")
    nans = sum(int(np.isnan(p.vertices[:, 1]).any()) for p in grey_lines(ax).get_paths())
    assert nans > 0  # some units skip a period, and their lines are broken there


def test_many_lines_are_rasterised_and_a_sample_is_announced() -> None:
    big = synthetic_panel(600, 4, seed=2)
    ax = xv.spaghetti(big, "growth")
    assert grey_lines(ax).get_rasterized() is True and len(grey_lines(ax).get_segments()) == 500
    assert any(t.get_text() == "500 of 600 units (seed 0)" for t in ax.texts)
    assert not any("units (seed" in t.get_text() for t in xv.spaghetti(PANEL, "growth").texts)


def test_the_axes_are_named_and_the_french_version_is_in_french() -> None:
    ax = xv.spaghetti(PANEL, "growth")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("year", "growth")
    fr = xv.spaghetti(PANEL, "growth", lang="fr")
    assert any("médiane et quartiles de toutes les unités" in t.get_text() for t in fr.texts)
    assert xv.spaghetti(PANEL, "growth", title="Mine").get_title() == "Mine"


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.spaghetti(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.spaghetti(PANEL, "growth", highlight=["C03"], theme="dark", palette="okabe_ito")
    colours = {matplotlib.colors.to_hex(line.get_color()) for line in ax.lines}
    assert "#56b4e9" in colours  # the second colour of the palette, for the highlighted unit
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.spaghetti(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.spaghetti(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``scatter_by_unit``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(30, 10, seed=2)
CALL = ("income", "growth")


def dashed(ax: Axes, style: str):  # type: ignore[no-untyped-def]
    return [line for line in ax.lines if line.get_linestyle() == style]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("scatter_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 1)
    assert "scatter_by_unit" in xv.list_kinds("relations")
    assert spec.default_sample == 12 and spec.gallery[0].args == CALL


def test_each_unit_has_its_points_and_its_line() -> None:
    ax = xv.scatter_by_unit(PANEL, *CALL, sample=6)
    result = xv.data.scatter_by_unit(PANEL, *CALL, sample=6)
    assert len(ax.collections) == 6
    solid = dashed(ax, "-")
    assert len(solid) == 6
    for line, fit in zip(solid, result.units, strict=True):
        x = np.asarray(line.get_xdata(), dtype=float)
        np.testing.assert_allclose(np.asarray(line.get_ydata()), fit.intercept + fit.slope * x)
        assert x[0] == pytest.approx(fit.x.min()) and x[1] == pytest.approx(fit.x.max())


def test_the_pooled_line_is_dashed_and_the_within_line_dotted_with_the_computed_slopes() -> None:
    ax = xv.scatter_by_unit(PANEL, *CALL, sample=6)
    result = xv.data.scatter_by_unit(PANEL, *CALL, sample=6)
    (pooled,) = dashed(ax, "--")
    (within,) = dashed(ax, ":")
    slope = lambda line: np.diff(line.get_ydata())[0] / np.diff(line.get_xdata())[0]  # noqa: E731
    assert slope(pooled) == pytest.approx(result.pooled_slope)
    assert slope(within) == pytest.approx(result.within_slope)


def test_highlighted_units_are_in_colour_and_named_the_others_are_grey() -> None:
    ax = xv.scatter_by_unit(PANEL, *CALL, sample=6, highlight=["C03", "C17"])
    theme = get_theme("paper")
    colours = [matplotlib.colors.to_hex(line.get_color()) for line in dashed(ax, "-")]
    assert theme.colors[1] in colours and theme.colors[2] in colours
    assert colours.count(theme.grey) == len(colours) - 2
    assert sorted(t.get_text() for t in ax.texts if t.get_text() in ("C03", "C17")) == [
        "C03",
        "C17",
    ]


def test_the_note_gives_both_slopes_and_the_sample() -> None:
    ax = xv.scatter_by_unit(PANEL, *CALL, sample=6)
    result = xv.data.scatter_by_unit(PANEL, *CALL, sample=6)
    (note,) = [t.get_text() for t in ax.texts if "pooled slope" in t.get_text()]
    assert note == (
        f"pooled slope {result.pooled_slope:.2f}; within slope {result.within_slope:.2f}; "
        "6 of 30 units (seed 0)"
    )


def test_the_axes_and_the_title_follow_the_variables_and_the_language() -> None:
    ax = xv.scatter_by_unit(PANEL, *CALL, sample=6)
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("income", "growth")
    assert ax.get_title() == "growth on income, unit by unit"
    fr = xv.scatter_by_unit(PANEL, *CALL, sample=6, lang="fr")
    assert fr.get_title() == "growth selon income, unité par unité"
    assert any("pente globale" in t.get_text() for t in fr.texts)
    assert xv.scatter_by_unit(PANEL, *CALL, sample=6, title="").get_title() == ""


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.scatter_by_unit(PANEL, *CALL, sample=6, ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_a_unit_with_no_line_is_drawn_as_points_only() -> None:
    import pandas as pd
    import pyxtpanel as xt

    frame = pd.DataFrame(
        {"id": ["A", "B", "B"], "t": [1, 1, 2], "x": [1.0, 1.0, 2.0], "y": [1.0, 1.0, 3.0]}
    )
    ax = xv.scatter_by_unit(xt.xtset(frame, "id", "t"), "x", "y")
    assert len(ax.collections) == 2 and len(dashed(ax, "-")) == 1  # only B has a line


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.scatter_by_unit(
        PANEL, *CALL, sample=6, highlight=["C03"], theme="dark", palette="okabe_ito"
    )
    colours = {matplotlib.colors.to_hex(line.get_color()) for line in dashed(ax, "-")}
    assert "#56b4e9" in colours  # the second colour of the palette, for the highlighted unit
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.scatter_by_unit(PANEL, *CALL, colour="red")  # type: ignore[call-arg]
    with pytest.raises(VizError, match="not found in the panel"):
        xv.scatter_by_unit(PANEL, *CALL, units=["nobody"])
    before = dict(matplotlib.rcParams)
    xv.scatter_by_unit(PANEL, *CALL, sample=6, theme="slides")
    assert dict(matplotlib.rcParams) == before

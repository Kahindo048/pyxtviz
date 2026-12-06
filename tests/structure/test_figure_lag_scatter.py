"""The figure ``lag_scatter``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(30, 10, seed=2)


def cloud(ax) -> PathCollection:  # type: ignore[no-untyped-def]
    (found,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    return found


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("lag_scatter")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 1)
    assert "lag_scatter" in xv.list_kinds("relations")
    assert spec.relies_on == ("lag", "within") and spec.gallery[0].args == ("growth",)


def test_the_two_panels_are_the_overall_and_within_pairs_computed() -> None:
    fig = xv.lag_scatter(PANEL, "growth")
    result = xv.data.lag_scatter(PANEL, "growth")
    overall, within = fig.axes
    for ax, part in ((overall, result.overall), (within, result.within)):
        points = np.asarray(cloud(ax).get_offsets())
        np.testing.assert_allclose(points[:, 0], part.x)
        np.testing.assert_allclose(points[:, 1], part.y)


def test_the_axes_are_named_as_stata_names_a_lag() -> None:
    fig = xv.lag_scatter(PANEL, "growth", lag=2)
    assert [ax.get_xlabel() for ax in fig.axes] == ["L2.growth", "L2.growth"]
    assert fig.axes[0].get_ylabel() == "growth"


def test_the_overall_panel_has_the_no_change_line_and_both_have_the_fitted_line() -> None:
    fig = xv.lag_scatter(PANEL, "growth")
    result = xv.data.lag_scatter(PANEL, "growth")
    overall, within = fig.axes
    diagonal = [line for line in overall.lines if line.get_linestyle() == "-"]
    assert len(diagonal) == 1
    assert (
        np.asarray(diagonal[0].get_xdata()).tolist() == np.asarray(diagonal[0].get_ydata()).tolist()
    )
    assert not [line for line in within.lines if line.get_linestyle() == "-"]
    for ax, part in ((overall, result.overall), (within, result.within)):
        (fit,) = [line for line in ax.lines if line.get_linestyle() == "--"]
        slope = np.diff(fit.get_ydata())[0] / np.diff(fit.get_xdata())[0]
        assert slope == pytest.approx(part.slope)


def test_each_panel_writes_its_slope_correlation_and_number_of_pairs() -> None:
    fig = xv.lag_scatter(PANEL, "growth")
    result = xv.data.lag_scatter(PANEL, "growth")
    written = [ax.texts[0].get_text() for ax in fig.axes]
    assert written[0] == (
        f"slope {result.overall.slope:.2f}, correlation {result.rho_overall:.2f}, "
        f"{result.n_pairs} pairs"
    )
    assert f"correlation {result.rho_within:.2f}" in written[1]


def test_the_title_and_the_french_version() -> None:
    fig = xv.lag_scatter(PANEL, "growth")
    assert fig._suptitle is not None
    assert fig._suptitle.get_text() == "growth against its value 1 period(s) earlier"
    fr = xv.lag_scatter(PANEL, "growth", lang="fr")
    assert [ax.get_title(loc="left") for ax in fr.axes][0] == "Globale"
    assert "pente" in fr.axes[0].texts[0].get_text() and "," in fr.axes[0].texts[0].get_text()
    assert xv.lag_scatter(PANEL, "growth", title="")._suptitle is None


def test_the_colours_the_size_and_the_theme_are_applied() -> None:
    theme = get_theme("paper")
    fig = xv.lag_scatter(PANEL, "growth")
    assert matplotlib.colors.to_hex(cloud(fig.axes[0]).get_facecolor()[0][:3]) == theme.colors[0]
    assert matplotlib.colors.to_hex(cloud(fig.axes[1]).get_facecolor()[0][:3]) == theme.colors[1]
    assert tuple(np.round(fig.get_size_inches(), 3)) == (theme.width, round(0.62 * theme.width, 3))
    dark = xv.lag_scatter(PANEL, "growth", theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(cloud(dark.axes[0]).get_facecolor()[0][:3]) == "#e69f00"
    assert matplotlib.colors.to_hex(dark.get_facecolor()) == get_theme("dark").background


def test_a_large_panel_is_rasterised() -> None:
    fig = xv.lag_scatter(synthetic_panel(600, 8, seed=5), "growth")  # about 4 000 pairs
    assert cloud(fig.axes[0]).get_rasterized() is True


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="lag must be a whole number"):
        xv.lag_scatter(PANEL, "growth", lag=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.lag_scatter(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.lag_scatter(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

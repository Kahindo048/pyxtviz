"""The figure ``variation_scatter``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.collections import PathCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = xt.xtset(
    pd.DataFrame(
        {
            "id": ["A"] * 3 + ["B"] * 3,
            "t": [1, 2, 3] * 2,
            "v": [1.0, 2.0, 3.0, 2.0, 2.0, 4.0],
            "ti": [5.0, 5.0, 5.0, 7.0, 7.0, 7.0],
            "cm": [1.0, 2.0, 3.0, 1.0, 2.0, 3.0],
            "c": [9.0] * 6,
        }
    ),
    "id",
    "t",
)
NAMES = ["v", "ti", "cm", "c"]


def points(ax: Axes) -> PathCollection:
    (cloud,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    return cloud


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("variation_scatter")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 1)
    assert "variation_scatter" in xv.list_kinds("distribution")
    assert spec.gallery and spec.relies_on == ("xtsum", "residual_variation")


def test_each_variable_is_a_point_at_its_two_shares() -> None:
    ax = xv.variation_scatter(PANEL, NAMES)
    result = xv.data.variation_scatter(PANEL, NAMES)
    offsets = np.asarray(points(ax).get_offsets())
    np.testing.assert_allclose(offsets[:, 0], 100 * np.nan_to_num(result.within_share))
    np.testing.assert_allclose(offsets[:, 1], 100 * np.nan_to_num(result.units_varying_share))
    assert ax.get_xlim()[0] < 0 and ax.get_xlim()[1] > 100  # room for the points at the edges


def test_the_points_are_named_next_to_them() -> None:
    ax = xv.variation_scatter(PANEL, NAMES)
    assert sorted(t.get_text() for t in ax.texts) == sorted(NAMES)  # written left to right


def test_neighbouring_points_have_their_names_on_opposite_sides() -> None:
    from pyxtviz.kinds.distribution.variation_scatter import _label_slots

    x, y = np.array([7.0, 14.0, 17.0, 80.0]), np.array([100.0, 100.0, 100.0, 100.0])
    assert _label_slots(x, y) == {0: 0, 1: 1, 2: 0, 3: 0}  # the lone point stays above
    assert _label_slots(np.array([10.0, 12.0]), np.array([10.0, 90.0])) == {0: 0, 1: 0}  # far in y


def test_the_colour_says_what_the_variable_is_and_the_key_has_only_the_kinds_present() -> None:
    ax = xv.variation_scatter(PANEL, NAMES)
    theme = get_theme("paper")
    colours = [matplotlib.colors.to_hex(c) for c in points(ax).get_facecolor()]
    assert colours == [theme.colors[0], theme.grey, theme.colors[1], theme.grey]
    legend = ax.get_legend()
    assert legend is not None and [t.get_text() for t in legend.get_texts()] == [
        "varies within units",
        "same for all units in each period",
        "constant or time-invariant: a unit effect absorbs it",
    ]
    only = xv.variation_scatter(PANEL, ["v"]).get_legend()
    assert only is not None and len(only.get_texts()) == 1


def test_the_title_counts_the_variables_that_vary_within_units() -> None:
    assert xv.variation_scatter(PANEL, NAMES).get_title() == "1 of 4 variables vary within units"
    assert xv.variation_scatter(PANEL, NAMES, title="").get_title() == ""
    assert xv.variation_scatter(PANEL, NAMES, legend=False).get_legend() is None


def test_the_french_version_is_in_french() -> None:
    ax = xv.variation_scatter(PANEL, NAMES, lang="fr")
    assert ax.get_ylabel() == "Part des unités qui changent (%)"
    assert ax.get_title() == "1 variables sur 4 varient au sein des unités"


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.variation_scatter(PANEL, NAMES, ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.variation_scatter(PANEL, ["v"], theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(points(ax).get_facecolor()[0]) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.variation_scatter(PANEL, NAMES, colour="red")  # type: ignore[call-arg]
    with pytest.raises(xt.DataError):
        xv.variation_scatter(PANEL, ["nope"])
    before = dict(matplotlib.rcParams)
    xv.variation_scatter(PANEL, NAMES, theme="slides")
    assert dict(matplotlib.rcParams) == before

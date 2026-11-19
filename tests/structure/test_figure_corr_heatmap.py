"""The figure ``corr_heatmap``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(30, 8, seed=2)
NAMES = ["growth", "income", "wage"]


def matrices(fig: Figure) -> list[np.ndarray]:
    heat = [ax for ax in fig.axes if ax.images]
    return [np.ma.filled(ax.images[0].get_array(), np.nan) for ax in heat]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("corr_heatmap")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 1)
    assert "corr_heatmap" in xv.list_kinds("relations")
    assert spec.stata == "correlate after xtdata" and spec.relies_on == ("xtcorr",)


def test_the_three_panels_are_the_three_correlation_matrices_computed() -> None:
    fig = xv.corr_heatmap(PANEL, NAMES)
    result = xv.data.corr_heatmap(PANEL, NAMES)
    drawn = matrices(fig)
    assert len(drawn) == 3
    for matrix, kind in zip(drawn, ("overall", "between", "within"), strict=True):
        np.testing.assert_allclose(matrix, result.corr[kind])


def test_the_scale_is_minus_one_to_one_and_a_colour_bar_names_it() -> None:
    fig = xv.corr_heatmap(PANEL, NAMES)
    first = fig.axes[0].images[0]
    assert first.get_clim() == (-1.0, 1.0) and first.cmap.name == "blue_vermilion"
    assert fig.axes[-1].get_ylabel() == "Correlation"


def test_each_cell_carries_its_number_and_the_first_panel_names_the_variables() -> None:
    fig = xv.corr_heatmap(PANEL, NAMES)
    result = xv.data.corr_heatmap(PANEL, NAMES)
    overall = [t.get_text() for t in fig.axes[0].texts]
    assert overall == [f"{v:.2f}" for v in result.corr["overall"].ravel()]
    assert [t.get_text() for t in fig.axes[0].get_yticklabels()] == NAMES
    assert [t.get_text() for t in fig.axes[2].get_xticklabels()] == NAMES
    assert [ax.get_title() for ax in fig.axes[:3]] == ["Overall", "Between units", "Within units"]


def test_with_many_variables_the_numbers_are_left_out() -> None:
    fig = xv.corr_heatmap(PANEL, ["growth", "income", "wage", "trade", "regime", "reform"] * 2)
    assert not fig.axes[0].texts


def test_a_constant_variable_is_a_grey_cell_with_a_dot() -> None:
    frame = pd.DataFrame(
        {"id": ["A"] * 3 + ["B"] * 3, "t": [1, 2, 3] * 2, "x": [1.0, 2, 3, 4, 5, 7], "c": [2.0] * 6}
    )
    fig = xv.corr_heatmap(xt.xtset(frame, "id", "t"), ["x", "c"])
    ax = fig.axes[0]
    assert np.ma.getmaskarray(ax.images[0].get_array())[1, 1]
    assert matplotlib.colors.to_hex(ax.images[0].cmap(np.ma.masked)) == get_theme("paper").grid
    assert "." in [t.get_text() for t in ax.texts]


def test_the_title_and_the_french_version() -> None:
    assert xv.corr_heatmap(PANEL, NAMES)._suptitle.get_text() == "Correlation of 3 variables"  # type: ignore[union-attr]
    fr = xv.corr_heatmap(PANEL, NAMES, lang="fr")
    assert [ax.get_title() for ax in fr.axes[:3]] == [
        "Globale",
        "Entre les unités",
        "Au sein des unités",
    ]
    assert "0,9" in " ".join(t.get_text() for t in fr.axes[0].texts)  # the decimal comma


def test_the_size_follows_the_theme_unless_given_and_a_title_can_be_removed() -> None:
    theme = get_theme("paper")
    assert xv.corr_heatmap(PANEL, NAMES).get_size_inches()[0] == theme.width
    assert tuple(xv.corr_heatmap(PANEL, NAMES, figsize=(7, 3)).get_size_inches()) == (7.0, 3.0)
    assert xv.corr_heatmap(PANEL, NAMES, title="")._suptitle is None


def test_a_diverging_palette_replaces_the_default_but_others_are_ignored() -> None:
    assert xv.corr_heatmap(PANEL, NAMES, palette="blue_vermilion").axes[0].images[0].cmap.name
    assert xv.corr_heatmap(PANEL, NAMES, palette="okabe_ito").axes[0].images[0].cmap.name == (
        "blue_vermilion"
    )


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="at least two variables"):
        xv.corr_heatmap(PANEL, ["growth"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.corr_heatmap(PANEL, NAMES, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.corr_heatmap(PANEL, NAMES, theme="slides")
    assert dict(matplotlib.rcParams) == before

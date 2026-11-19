"""The figure ``pairplot``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(30, 8, seed=2)
NAMES = ["growth", "income", "wage"]


def clouds(ax) -> list[PathCollection]:  # type: ignore[no-untyped-def]
    return [c for c in ax.collections if isinstance(c, PathCollection)]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("pairplot")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 1)
    assert "pairplot" in xv.list_kinds("relations")
    assert spec.gallery and spec.relies_on == ("between", "within", "xtcorr")


def test_there_is_a_panel_for_each_pair_of_variables() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    assert len(fig.axes) == 9
    assert [t.get_text() for t in fig.axes[8].get_xticklabels()][0] != ""
    assert fig.axes[6].get_ylabel() == "wage" and fig.axes[8].get_xlabel() == "wage"


def test_the_diagonal_holds_the_histogram_of_each_variable() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    result = xv.data.pairplot(PANEL, NAMES)
    for j in range(3):
        bars = fig.axes[3 * j + j].patches
        assert [b.get_height() for b in bars] == result.hist_counts[j].tolist()


def test_below_the_diagonal_the_observations_are_grey_and_the_unit_means_coloured() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    result = xv.data.pairplot(PANEL, NAMES)
    ax = fig.axes[3]  # row 1, column 0: income against growth
    observations, means = clouds(ax)
    theme = get_theme("paper")
    assert matplotlib.colors.to_hex(observations.get_facecolor()[0][:3]) == theme.grey
    assert matplotlib.colors.to_hex(means.get_facecolor()[0][:3]) == theme.colors[1]
    np.testing.assert_allclose(np.asarray(observations.get_offsets())[:, 0], result.sample[:, 0])
    np.testing.assert_allclose(np.asarray(observations.get_offsets())[:, 1], result.sample[:, 1])
    mean_x, mean_y = result.between[(1, 0)]
    np.testing.assert_allclose(np.asarray(means.get_offsets())[:, 0], mean_x)
    assert len(clouds(fig.axes[1])) == 0  # nothing above the diagonal but numbers


def test_above_the_diagonal_the_three_correlations_are_written_with_two_decimals() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    result = xv.data.pairplot(PANEL, NAMES)
    texts = [t.get_text() for t in fig.axes[1].texts]  # row 0, column 1: growth and income
    assert texts == [
        f"overall {result.corr['overall'][1, 0]:.2f}",
        f"between {result.corr['between'][1, 0]:.2f}",
        f"within {result.corr['within'][1, 0]:.2f}",
    ]
    assert not fig.axes[1].axison


def test_every_panel_of_a_column_has_the_range_of_its_variable() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    assert fig.axes[0].get_xlim() == fig.axes[3].get_xlim() == fig.axes[6].get_xlim()
    assert fig.axes[3].get_ylim() == fig.axes[4].get_xlim()  # the same variable, as y and as x


def test_the_title_the_note_and_the_french_version() -> None:
    fig = xv.pairplot(PANEL, NAMES)
    assert fig._suptitle is not None and fig._suptitle.get_text() == "3 variables, two by two"
    assert fig._supxlabel is not None
    assert fig._supxlabel.get_text() == "grey: observations; colour: unit means"
    fr = xv.pairplot(PANEL, NAMES, lang="fr")
    assert fr._suptitle is not None and fr._suptitle.get_text() == "3 variables, deux à deux"
    assert "globale" in " ".join(t.get_text() for t in fr.axes[1].texts)


def test_a_large_panel_says_how_many_observations_are_drawn() -> None:
    fig = xv.pairplot(synthetic_panel(2_500, 10, seed=3), ["growth", "income"])
    assert fig._supxlabel is not None
    assert fig._supxlabel.get_text().endswith("; 20000 of 25000 observations drawn")
    (observations, _) = clouds(fig.axes[2])
    assert observations.get_rasterized() is True  # a vector file holds one picture of the cloud


def test_the_size_follows_the_theme_unless_given() -> None:
    theme = get_theme("paper")
    assert tuple(np.round(xv.pairplot(PANEL, NAMES).get_size_inches(), 3)) == (
        theme.width,
        round(0.95 * theme.width, 3),
    )
    assert tuple(xv.pairplot(PANEL, NAMES, figsize=(5, 5)).get_size_inches()) == (5.0, 5.0)
    assert xv.pairplot(PANEL, NAMES, title="")._suptitle is None


def test_the_theme_and_the_palette_are_applied() -> None:
    fig = xv.pairplot(PANEL, NAMES, theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(fig.axes[0].patches[0].get_facecolor()[:3]) == "#e69f00"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="at least two variables"):
        xv.pairplot(PANEL, ["growth"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.pairplot(PANEL, NAMES, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.pairplot(PANEL, NAMES, theme="slides")
    assert dict(matplotlib.rcParams) == before

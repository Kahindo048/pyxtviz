"""The figure ``cross_corr``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("cross_corr")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 3)
    assert spec.relies_on == ("lag", "within") and spec.gallery[0].args == ("income", "growth")


def test_two_bars_per_lag_are_the_overall_and_the_within_correlations() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth")
    result = data.cross_corr(PANEL, "income", "growth")
    overall, within = [c for c in ax.containers if isinstance(c, BarContainer)]
    np.testing.assert_allclose([b.get_height() for b in overall], result.overall)
    np.testing.assert_allclose([b.get_height() for b in within], result.within)
    np.testing.assert_allclose([b.get_x() + b.get_width() / 2 for b in overall], result.lags - 0.2)
    assert list(ax.get_xticks()) == list(range(-4, 5))


def test_the_grey_band_is_the_limit_of_a_null_correlation() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth")
    result = data.cross_corr(PANEL, "income", "growth")
    (band,) = ax.collections
    ys = band.get_paths()[0].vertices[:, 1]
    assert ys.max() == pytest.approx(result.band.max()) and ys.min() == pytest.approx(
        -result.band.max()
    )
    assert ax.get_ylim() == (-1.05, 1.05)


def test_the_key_names_the_two_kinds_of_bars() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["overall", "within units"]
    assert xv.cross_corr(PANEL, "income", "growth", legend=False).get_legend() is None


def test_the_axes_and_the_title_are_named() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth")
    assert ax.get_xlabel() == "Lag k: income in t against growth in t + k"
    assert (
        ax.get_ylabel() == "Correlation"
        and ax.get_title() == "Cross-correlation of income and growth"
    )


def test_the_number_of_lags_reaches_the_computation() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth", max_lag=2)
    assert list(ax.get_xticks()) == [-2, -1, 0, 1, 2]


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.cross_corr(PANEL, "income", "growth", lang="fr")
    assert (
        ax.get_ylabel() == "Corrélation"
        and ax.get_title() == "Corrélation croisée de income et growth"
    )
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["globale", "au sein des unités"]
    assert xv.cross_corr(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.cross_corr(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.cross_corr(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.cross_corr(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.cross_corr(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

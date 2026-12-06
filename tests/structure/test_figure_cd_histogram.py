"""The figure ``cd_histogram``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("cd_histogram")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 2)
    assert spec.default_sample == 300 and spec.gallery[0].kwargs == {"highlight": ["C03", "C17"]}


def test_the_bars_are_the_pairs_of_units_by_band_of_correlation() -> None:
    ax = xv.cd_histogram(PANEL, "growth")
    result = data.cd_histogram(PANEL, "growth")
    bars = list(ax.patches)
    assert len(bars) == 40
    np.testing.assert_allclose([b.get_height() for b in bars], result.counts)
    np.testing.assert_allclose([b.get_x() for b in bars], result.edges[:-1])
    assert ax.get_xlim() == (-1, 1)
    assert (
        ax.get_xlabel() == "Correlation between two units" and ax.get_ylabel() == "Pairs of units"
    )


def test_the_title_has_the_mean_correlation_and_the_cd_statistic_and_the_mean_is_marked() -> None:
    ax = xv.cd_histogram(PANEL, "growth")
    result = data.cd_histogram(PANEL, "growth")
    assert ax.get_title() == (
        f"growth: mean correlation between units {result.average:.2f}, "
        f"CD = {result.cd:.2f} (p = {result.pvalue:.3f})"
    )
    lines = [line for line in ax.lines if len(set(line.get_xdata())) == 1]
    assert result.average in [line.get_xdata()[0] for line in lines]
    assert 0.0 in [line.get_xdata()[0] for line in lines]
    assert f"mean {result.average:.2f}" in [t.get_text() for t in ax.texts]


def test_the_highlighted_units_are_ticks_under_the_bars_and_named_in_the_key() -> None:
    ax = xv.cd_histogram(PANEL, "growth", highlight=["C03", "C17"])
    result = data.cd_histogram(PANEL, "growth", highlight=["C03", "C17"])
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["C03", "C17"]
    assert ax.get_ylim()[0] < 0  # room under the bars for the ticks
    ticks = [c for c in ax.collections if c.get_segments()]
    assert len(ticks) == 2
    got = np.sort([seg[0][0] for seg in ticks[0].get_segments()])
    np.testing.assert_allclose(
        got, np.sort(result.highlight_corr[0][np.isfinite(result.highlight_corr[0])])
    )
    assert xv.cd_histogram(PANEL, "growth").get_legend() is None
    assert xv.cd_histogram(PANEL, "growth", highlight=["C03"], legend=False).get_legend() is None


def test_a_sample_is_announced() -> None:
    big = synthetic_panel(400, 8, drop=0.0, seed=1)
    ax = xv.cd_histogram(big, "growth")
    assert "300 of 400 units (seed 0)" in [t.get_text() for t in ax.texts]


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.cd_histogram(PANEL, "growth", lang="fr")
    assert ax.get_title().startswith("growth : corrélation moyenne entre unités ")
    assert (
        ax.get_xlabel() == "Corrélation entre deux unités" and ax.get_ylabel() == "Paires d'unités"
    )
    assert xv.cd_histogram(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.cd_histogram(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="min_overlap"):
        xv.cd_histogram(PANEL, "growth", min_overlap=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.cd_histogram(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.cd_histogram(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

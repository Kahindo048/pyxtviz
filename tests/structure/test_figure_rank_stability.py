"""The figure ``rank_stability``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("rank_stability")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 3)
    assert spec.gallery[0].args == ("output",)


def test_the_map_is_the_rank_correlation_between_every_two_periods() -> None:
    ax = xv.rank_stability(PANEL, "output")
    result = data.rank_stability(PANEL, "output")
    (image,) = ax.images
    np.testing.assert_allclose(np.ma.filled(image.get_array(), np.nan), result.rho)
    assert image.get_clim() == (-1.0, 1.0)
    assert [t.get_text() for t in ax.get_xticklabels()] == [str(2000 + p) for p in result.positions]


def test_the_correlations_next_to_the_diagonal_are_written_in_the_cells() -> None:
    ax = xv.rank_stability(PANEL, "output")
    result = data.rank_stability(PANEL, "output")
    written = {
        (round(t.get_position()[1]), round(t.get_position()[0])): t.get_text()
        for t in ax.texts
        if "." in t.get_text() and len(t.get_text()) == 4
    }
    assert written[(0, 1)] == f"{result.rho[0, 1]:.2f}" and written[(3, 3)] == "1.00"
    assert (0, 5) not in written  # far from the diagonal: only the colour


def test_the_note_gives_the_mean_correlation_between_consecutive_periods() -> None:
    ax = xv.rank_stability(PANEL, "output")
    result = data.rank_stability(PANEL, "output")
    notes = [t.get_text() for t in ax.texts if "consecutive" in t.get_text()]
    assert notes == [
        f"mean correlation between consecutive periods {result.mean_consecutive:.2f}; "
        "12 of 12 periods"
    ]
    assert ax.get_title() == "Stability of the rank of the units by output"
    assert ax.figure.axes[1].get_ylabel() == "Rank correlation (Spearman)"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.rank_stability(PANEL, "output", lang="fr")
    assert ax.get_title() == "Stabilité du rang des unités selon output"
    assert ax.figure.axes[1].get_ylabel() == "Corrélation de rangs (Spearman)"
    assert xv.rank_stability(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.rank_stability(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.rank_stability(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.rank_stability(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

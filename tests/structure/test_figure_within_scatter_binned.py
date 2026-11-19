"""The figure ``within_scatter_binned``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("within_scatter_binned")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 2)
    assert spec.relies_on == ("within",) and spec.gallery[0].args == ("income", "growth")


def test_the_dots_are_the_group_means_with_their_error_bars_and_the_line_through_the_cloud() -> (
    None
):
    ax = xv.within_scatter_binned(PANEL, "income", "growth")
    result = data.within_scatter_binned(PANEL, "income", "growth")
    (dots,) = [c for c in ax.collections if not isinstance(c, LineCollection)]
    np.testing.assert_allclose(np.asarray(dots.get_offsets()), np.c_[result.x, result.y])
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    spans = np.array([s[:, 1] for s in bars.get_segments()])
    np.testing.assert_allclose(spans[:, 0], result.y - 1.96 * result.y_se)
    (line,) = ax.lines
    assert line.get_ydata()[1] - line.get_ydata()[0] == pytest.approx(
        result.slope * (line.get_xdata()[1] - line.get_xdata()[0])
    )


def test_the_axes_are_named_after_the_variables_and_the_note_gives_the_slope() -> None:
    ax = xv.within_scatter_binned(PANEL, "income", "growth")
    result = data.within_scatter_binned(PANEL, "income", "growth")
    assert ax.get_xlabel() == "income, deviation from the unit mean"
    assert ax.get_ylabel() == "growth, deviation from the unit mean"
    assert ax.get_title() == "growth on income within units, binned"
    (note,) = [t.get_text() for t in ax.texts]
    assert note.startswith("20 groups of ") and f"slope {result.slope:.3g}" in note


def test_the_number_of_groups_reaches_the_computation() -> None:
    ax = xv.within_scatter_binned(PANEL, "income", "growth", bins=8)
    (dots,) = [c for c in ax.collections if not isinstance(c, LineCollection)]
    assert len(dots.get_offsets()) == 8


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.within_scatter_binned(PANEL, "income", "growth", lang="fr")
    assert ax.get_xlabel() == "income, écart à la moyenne de l'unité"
    assert ax.get_title() == "growth selon income au sein des unités, par groupes"
    assert xv.within_scatter_binned(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.within_scatter_binned(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.within_scatter_binned(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.within_scatter_binned(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.within_scatter_binned(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``hexbin_big``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.colors import LogNorm
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("hexbin_big")
    assert (spec.family, spec.level, spec.wave) == ("relations", "axes", 2)
    assert spec.gallery[0].args == ("income", "growth")


def test_there_is_one_hexagon_per_non_empty_cell_coloured_by_its_count() -> None:
    ax = xv.hexbin_big(PANEL, "income", "growth")
    result = data.hexbin_big(PANEL, "income", "growth")
    (cells,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert len(cells.get_paths()) == result.count.size
    np.testing.assert_allclose(cells.get_array(), result.count)
    first = cells.get_paths()[0].vertices[:6]
    assert len(set(map(tuple, first.round(9)))) == 6  # six distinct corners
    assert np.ptp(first[:, 0]) == pytest.approx(result.width)


def test_the_colour_bar_reads_in_points_and_goes_logarithmic_for_a_wide_range() -> None:
    fig = xv.hexbin_big(PANEL, "income", "growth").figure
    assert fig.axes[1].get_ylabel() == "Points per hexagon"
    rng = np.random.default_rng(0)
    import pandas as pd
    import pyxtpanel as xt

    frame = pd.DataFrame(
        {
            "id": np.arange(20_000),
            "t": 1,
            "x": rng.normal(size=20_000),
            "y": rng.normal(size=20_000),
        }
    )
    dense = xv.hexbin_big(xt.xtset(frame, "id", "t"), "x", "y")
    (cells,) = [c for c in dense.collections if isinstance(c, PolyCollection)]
    assert isinstance(cells.norm, LogNorm)
    assert dense.figure.axes[1].get_ylabel() == "Points per hexagon (log scale)"


def test_the_note_counts_the_points_and_the_hexagons() -> None:
    ax = xv.hexbin_big(PANEL, "income", "growth")
    result = data.hexbin_big(PANEL, "income", "growth")
    assert [t.get_text() for t in ax.texts] == [
        f"{result.n_obs} points in {result.count.size} hexagons; "
        f"correlation {result.correlation:.2f}"
    ]
    assert ax.get_xlabel() == "income" and ax.get_title() == "growth against income"


def test_the_gridsize_reaches_the_computation() -> None:
    ax = xv.hexbin_big(PANEL, "income", "growth", gridsize=10)
    (cells,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert (
        len(cells.get_paths()) == data.hexbin_big(PANEL, "income", "growth", gridsize=10).count.size
    )


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.hexbin_big(PANEL, "income", "growth", lang="fr")
    assert ax.get_title() == "growth selon income"
    assert ax.figure.axes[1].get_ylabel() == "Points par hexagone"
    assert xv.hexbin_big(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.hexbin_big(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.hexbin_big(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.hexbin_big(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.hexbin_big(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

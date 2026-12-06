"""The figure ``units_timeline``: what is drawn, compared with the computation."""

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

PANEL = synthetic_panel(30, 12, drop=0.2, seed=3)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("units_timeline")
    assert (spec.family, spec.level, spec.wave) == ("structure", "axes", 2)
    assert spec.gallery[0].kwargs == {"highlight": ["C03", "C17"]}


def test_there_is_a_bar_per_run_with_the_position_and_length_computed() -> None:
    ax = xv.units_timeline(PANEL)
    result = data.units_timeline(PANEL)
    (container,) = [c for c in ax.containers if isinstance(c, BarContainer)]
    assert len(container) == result.n_segments
    starts = [bar.get_x() for bar in container]
    np.testing.assert_allclose(starts, result.segment_start + 2000)
    # a bar covers its periods: length periods of one year
    np.testing.assert_allclose([bar.get_width() for bar in container], result.segment_length)
    assert [int(round(bar.get_y() + bar.get_height() / 2)) for bar in container] == (
        result.segment_row.tolist()
    )


def test_the_units_are_named_on_the_left_the_earliest_entry_on_top() -> None:
    ax = xv.units_timeline(PANEL)
    result = data.units_timeline(PANEL)
    assert [t.get_text() for t in ax.get_yticklabels()] == [str(u) for u in result.labels]
    low, high = ax.get_ylim()
    assert low > high  # inverted: row 0 on top


def test_highlighted_units_are_in_colour_and_the_others_in_the_first_colour() -> None:
    ax = xv.units_timeline(PANEL, highlight=["C03"])
    result = data.units_timeline(PANEL, highlight=["C03"])
    (container,) = ax.containers
    row = list(result.labels).index("C03")
    colours = {
        int(round(bar.get_y() + bar.get_height() / 2)): matplotlib.colors.to_hex(
            bar.get_facecolor()
        )
        for bar in container
    }
    assert colours[row] != colours[(row + 1) % len(result.labels)]
    assert len({c for r, c in colours.items() if r != row}) == 1


def test_a_sample_says_how_many_units_are_drawn() -> None:
    ax = xv.units_timeline(synthetic_panel(100, 6, seed=2))
    assert ax.get_title(loc="right") == "40 of 100 units (seed 0)"
    assert xv.units_timeline(PANEL).get_title(loc="right") == ""


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.units_timeline(PANEL, lang="fr")
    assert ax.get_ylabel() == "Unités, par entrée"
    assert ax.get_title() == "Durée de vie observée des unités"
    assert xv.units_timeline(PANEL, title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.units_timeline(PANEL, ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="not found in the panel"):
        xv.units_timeline(PANEL, units=["Z99"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.units_timeline(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.units_timeline(PANEL, theme="slides")
    assert dict(matplotlib.rcParams) == before

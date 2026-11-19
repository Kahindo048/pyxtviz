"""The figure ``influence_units``: what is drawn, compared with the computation."""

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
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 8, drop=0.1, seed=3)


def dominated() -> xt.PanelData:
    """Four countries at -1 and one at 10: the mean is positive only because of the last."""
    frame = pd.DataFrame(
        {
            "id": np.repeat([1, 2, 3, 4, 5], 3),
            "t": np.tile([1, 2, 3], 5),
            "y": [-1.0] * 12 + [10.0, 10.0, 10.0],
        }
    )
    return xt.xtset(frame, "id", "t")


def cloud(ax: Axes) -> PathCollection:
    return next(c for c in ax.collections if isinstance(c, PathCollection))


def dots(ax: Axes) -> np.ndarray:
    return np.asarray(cloud(ax).get_offsets(), dtype=float)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("influence_units")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 3)
    assert spec.gallery[0].args == ("growth",)


def test_the_dots_are_the_values_without_the_units_that_move_the_statistic_most() -> None:
    ax = xv.influence_units(PANEL, "growth", top=6)
    result = data.influence_units(PANEL, "growth")
    points = dots(ax)
    assert points.shape == (6, 2)
    order = np.argsort(-np.abs(result.shift), kind="stable")[:6]
    np.testing.assert_allclose(np.sort(points[:, 0]), np.sort(result.without[order]))
    assert np.all(np.diff(points[:, 0]) >= 0)  # sorted by the value without the unit
    named = [t.get_text() for t in ax.get_yticklabels()]
    assert set(named) == {str(u) for u in result.labels[order]}
    lines = [line.get_xdata()[0] for line in ax.lines if line.get_marker() == "None"]
    assert any(abs(value - result.full) < 1e-12 for value in lines)


def test_a_unit_that_changes_the_sign_is_in_the_second_colour_and_named_in_the_title() -> None:
    ax = xv.influence_units(dominated(), "y")
    result = data.influence_units(dominated(), "y")
    assert result.n_reversing == 1
    colours = np.asarray(cloud(ax).get_facecolors())
    assert len({tuple(c) for c in colours.tolist()}) == 2
    assert "1 of 5 units change the sign" in ax.get_title()
    stable = xv.influence_units(PANEL, "growth", statistic="sd")
    assert "no unit changes the sign" in stable.get_title()


def test_the_title_gives_the_range_and_the_value_on_all_the_units() -> None:
    ax = xv.influence_units(PANEL, x="income", y="growth", statistic="slope")
    result = data.influence_units(PANEL, x="income", y="growth", statistic="slope")
    first = ax.get_title().splitlines()[0]
    assert first.startswith("Slope of growth on income: ")
    assert f"{result.full:.3g}" in first
    assert ax.get_xlabel() == "Without the unit"


def test_every_statistic_can_be_drawn() -> None:
    for statistic in ("mean", "sd"):
        assert xv.influence_units(PANEL, "growth", statistic=statistic).collections
    for statistic in ("corr", "slope", "within_slope"):
        ax = xv.influence_units(PANEL, x="income", y="growth", statistic=statistic)
        assert ax.collections


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.influence_units(PANEL, "growth", lang="fr")
    assert ax.get_title().startswith("Moyenne de growth : de ")
    assert "toutes" in [t.get_text() for t in ax.texts][0]
    assert xv.influence_units(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.influence_units(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="statistic must be"):
        xv.influence_units(PANEL, "growth", statistic="median")
    with pytest.raises(VizError, match="top must be"):
        xv.influence_units(PANEL, "growth", top=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.influence_units(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.influence_units(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

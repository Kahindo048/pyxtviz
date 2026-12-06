"""The figure ``bubble_periods``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
CALL = {"size": "wage", "color": "trade"}


def panels(fig):  # type: ignore[no-untyped-def]
    return [ax for ax in fig.axes if any(isinstance(c, PathCollection) for c in ax.collections)]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("bubble_periods")
    assert (spec.family, spec.level, spec.wave) == ("relations", "figure", 3)
    assert spec.gallery[0].kwargs == CALL


def test_there_is_a_panel_per_period_with_a_bubble_per_unit() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", **CALL)
    result = data.bubble_periods(PANEL, "income", "growth", **CALL)
    drawn = panels(fig)
    assert len(drawn) == 6
    for ax, x, y, n in zip(drawn, result.x, result.y, result.n_units, strict=True):
        (cloud,) = ax.collections
        np.testing.assert_allclose(np.asarray(cloud.get_offsets()), np.c_[x, y])
        assert len(x) == n
    assert [ax.get_title() for ax in drawn][0].startswith("2000 (")


def test_the_axes_are_shared_and_cover_every_bubble() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", **CALL)
    result = data.bubble_periods(PANEL, "income", "growth", **CALL)
    drawn = panels(fig)
    assert len({ax.get_xlim() for ax in drawn}) == len({ax.get_ylim() for ax in drawn}) == 1
    assert drawn[0].get_xlim()[0] < result.limits[0] and drawn[0].get_xlim()[1] > result.limits[1]


def test_the_area_follows_the_size_variable_on_one_scale_for_all_the_panels() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", **CALL)
    result = data.bubble_periods(PANEL, "income", "growth", **CALL)
    sizes = np.concatenate([ax.collections[0].get_sizes() for ax in panels(fig)])
    assert sizes.min() == pytest.approx(8.0) and sizes.max() == pytest.approx(120.0)
    first = panels(fig)[0].collections[0].get_sizes()
    order = np.argsort(result.size[0])  # type: ignore[index]
    assert np.all(np.diff(first[order]) >= -1e-9)  # a larger wage is a larger bubble


def test_the_colour_bar_and_the_title_name_the_variables() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", **CALL)
    result = data.bubble_periods(PANEL, "income", "growth", **CALL)
    assert fig.axes[-1].get_ylabel() == "trade"
    assert fig._suptitle.get_text() == (
        f"growth against income over the periods\n"
        f"area: wage ({result.size_range[0]:.3g} to {result.size_range[1]:.3g})"  # type: ignore[index]
    )


def test_without_size_and_colour_the_bubbles_are_alike_and_there_is_no_colour_bar() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", n_periods=4)
    assert len(panels(fig)) == 4 and not [ax for ax in fig.axes if ax.axison and not ax.collections]
    assert fig.axes[-1].axison is False  # the empty cells of the grid are off, no colour bar
    assert set(panels(fig)[0].collections[0].get_sizes()) == {24.0}
    assert fig._suptitle.get_text() == "growth against income over the periods"


def test_the_french_version_names_the_panels_in_french() -> None:
    fig = xv.bubble_periods(PANEL, "income", "growth", lang="fr", **CALL)
    assert "unités)" in panels(fig)[0].get_title()
    assert fig._suptitle.get_text().startswith("growth selon income au fil des périodes")
    assert xv.bubble_periods(PANEL, "income", "growth", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'x' is required"):
        xv.bubble_periods(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.bubble_periods(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.bubble_periods(PANEL, "income", "growth", theme="slides", **CALL)
    assert dict(matplotlib.rcParams) == before

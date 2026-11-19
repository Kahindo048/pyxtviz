"""The figure ``event_heatmap``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("event_heatmap")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 2)
    assert spec.gallery[0].kwargs == {"indicator": "reform", "rebase": True}


def test_the_image_is_the_matrix_of_the_computation_with_the_unobserved_cells_masked() -> None:
    ax = xv.event_heatmap(PANEL, "growth", indicator="reform")
    result = data.event_heatmap(PANEL, "growth", indicator="reform")
    (image,) = ax.images
    shown = np.ma.filled(image.get_array().astype(float), np.nan)
    np.testing.assert_allclose(shown, result.grid)
    assert shown.shape == (60, 11) and np.isnan(shown).any()
    assert ax.get_xlabel() == "Periods from the event (reform)"
    assert ax.get_ylabel() == "Treated units, the earliest event first"


def test_the_start_of_the_event_is_a_dotted_line_between_the_columns_before_and_after() -> None:
    ax = xv.event_heatmap(PANEL, "growth", indicator="reform")
    result = data.event_heatmap(PANEL, "growth", indicator="reform")
    (line,) = ax.lines
    assert line.get_xdata()[0] == -int(result.steps[0]) - 0.5 == 4.5
    labels = [t.get_text() for t in ax.get_xticklabels()]
    assert "0" in labels and "-4" in labels or "−4" in labels


def test_a_rebased_map_has_a_scale_centred_on_zero_and_says_what_it_shows() -> None:
    ax = xv.event_heatmap(PANEL, "growth", indicator="reform", rebase=True)
    (image,) = ax.images
    low, high = image.get_clim()
    assert low == -high and high > 0
    bar = ax.figure.axes[-1]
    assert bar.get_ylabel() == "growth, minus its mean before the event"


def test_the_units_are_named_when_there_are_few_of_them() -> None:
    ax = xv.event_heatmap(PANEL, "growth", indicator="reform")
    assert [t.get_text() for t in ax.get_yticklabels()] == []  # 60 units: too many to name
    few = xv.event_heatmap(PANEL, "growth", indicator="reform", window=(-1, 1), sort="unit")
    assert few.get_ylabel() == "Treated units"
    result = data.event_heatmap(PANEL, "growth", indicator="reform", window=(-1, 1), sort="unit")
    assert result.sort == "unit" and len(result.labels) == 60


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.event_heatmap(PANEL, "growth", indicator="reform", lang="fr")
    assert ax.get_title() == "growth autour de l'événement, unité par unité"
    assert ax.get_xlabel() == "Périodes depuis l'événement (reform)"
    assert xv.event_heatmap(PANEL, "growth", indicator="reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.event_heatmap(PANEL, "growth", indicator="reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="exactly one"):
        xv.event_heatmap(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.event_heatmap(PANEL, "growth", indicator="reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.event_heatmap(PANEL, "growth", indicator="reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

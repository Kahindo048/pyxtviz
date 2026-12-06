"""The figure ``time_effects``: what is drawn, compared with the computation."""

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

PANEL = synthetic_panel(40, 10, drop=0.1, seed=3)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("time_effects")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 2)
    assert spec.relies_on == ("group_mean",) and spec.gallery[0].args == ("growth",)


def test_a_dot_per_period_at_its_effect_with_a_bar_for_its_interval() -> None:
    ax = xv.time_effects(PANEL, "growth")
    result = data.time_effects(PANEL, "growth")
    (dots,) = [c for c in ax.collections if len(c.get_offsets()) == result.positions.size]
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 1], result.effect)
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 0], result.positions + 2000)
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    segments = np.array([s[:, 1] for s in bars.get_segments()])
    np.testing.assert_allclose(segments[:, 0], result.low)
    np.testing.assert_allclose(segments[:, 1], result.high)


def test_a_line_marks_zero_and_the_axes_are_named() -> None:
    ax = xv.time_effects(PANEL, "growth")
    zero = [line for line in ax.lines if list(line.get_ydata()) == [0.0, 0.0]]
    assert len(zero) == 1
    assert ax.get_ylabel() == "Deviation from the unit mean" and ax.get_xlabel() == "year"
    assert ax.get_title() == "growth: effect of each period"


def test_the_note_gives_the_units_and_the_coverage() -> None:
    ax = xv.time_effects(PANEL, "growth", level=0.9)
    result = data.time_effects(PANEL, "growth", level=0.9)
    assert [t.get_text() for t in ax.texts] == [
        f"{result.n_units} units; bars: 90 % intervals of the mean"
    ]


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.time_effects(PANEL, "growth", lang="fr")
    assert ax.get_ylabel() == "Écart à la moyenne de l'unité"
    assert ax.get_title() == "growth : effet de chaque période"
    assert xv.time_effects(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.time_effects(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="level must be a number"):
        xv.time_effects(PANEL, "growth", level=2)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.time_effects(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.time_effects(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

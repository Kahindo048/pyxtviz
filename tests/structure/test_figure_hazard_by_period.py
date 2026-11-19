"""The figure ``hazard_by_period``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("hazard_by_period")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 3)
    assert spec.gallery[0].args == () and spec.gallery[0].kwargs == {}


def test_the_two_lines_are_the_entry_and_the_exit_rates_of_the_computation() -> None:
    ax = xv.hazard_by_period(PANEL)
    result = data.hazard_by_period(PANEL)
    entry, leave = ax.lines
    np.testing.assert_allclose(np.asarray(entry.get_xdata(), dtype=float), result.positions + 2000)
    np.testing.assert_allclose(np.asarray(entry.get_ydata(), dtype=float), result.entry_rate)
    np.testing.assert_allclose(np.asarray(leave.get_ydata(), dtype=float), result.exit_rate)
    assert leave.get_linestyle() == "--" and entry.get_marker() != leave.get_marker()
    assert ax.get_ylim()[0] == 0 and ax.get_xlabel() == "year"
    assert ax.get_ylabel() == "Share of the units observed"


def test_the_lines_are_named_and_the_note_gives_the_pooled_rates() -> None:
    ax = xv.hazard_by_period(PANEL)
    result = data.hazard_by_period(PANEL)
    texts = [t.get_text() for t in ax.texts]
    assert "entries" in texts and "exits" in texts
    entry, leave = result.pooled_entry_rate, result.pooled_exit_rate
    note = f"average per period: entries {entry:.1%}, exits {leave:.1%}"
    assert note in texts
    assert ax.get_title() == "Units entering and leaving, period by period"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.hazard_by_period(PANEL, lang="fr")
    assert ax.get_title() == "Unités qui entrent et qui sortent, période par période"
    assert {"entrées", "sorties"} <= {t.get_text() for t in ax.texts}
    assert ax.get_ylabel() == "Part des unités observées"
    assert xv.hazard_by_period(PANEL, title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.hazard_by_period(PANEL, ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError):
        xv.hazard_by_period(PANEL.frame)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.hazard_by_period(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.hazard_by_period(PANEL, theme="slides")
    assert dict(matplotlib.rcParams) == before

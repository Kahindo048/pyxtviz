"""The figure ``spells_gantt``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("spells_gantt")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 2)
    assert spec.default_sample == 40 and spec.gallery[0].args == ("reform",)


def test_there_is_a_bar_per_spell_at_its_start_with_its_length() -> None:
    ax = xv.spells_gantt(PANEL, "reform")
    result = data.spells_gantt(PANEL, "reform")
    bars = list(ax.patches)
    assert len(bars) == result.n_spells == 53
    year = int(PANEL.frame["year"].min())
    np.testing.assert_allclose([b.get_x() for b in bars], result.spell_start + year)
    np.testing.assert_allclose([b.get_width() for b in bars], result.spell_length)
    np.testing.assert_allclose([b.get_y() + b.get_height() / 2 for b in bars], result.spell_row)
    assert ax.get_ylim() == (39.5, -0.5)  # the first row on top


def test_the_units_are_named_and_the_note_says_how_many_are_drawn() -> None:
    ax = xv.spells_gantt(PANEL, "reform")
    result = data.spells_gantt(PANEL, "reform")
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()
    assert ax.get_title(loc="right") == "40 of 60 units (seed 0)"
    assert ax.get_title() == "When each unit has reform = 1"
    assert ax.get_ylabel() == "Units, by first period in the state"
    assert ax.get_xlabel() == "year"


def test_a_unit_that_is_never_in_the_state_is_counted_in_the_note() -> None:
    ax = xv.spells_gantt(PANEL, "regime", state=2, sample=60, sort="time", units=None)
    note = ax.get_title(loc="right")
    assert ax.get_ylabel() == "Units, by time in the state"
    result = data.spells_gantt(PANEL, "regime", state=2, sample=60, sort="time")
    never = result.n_units - result.n_units_in_state
    assert (f"{never} of the 60 units drawn are never in the state" in note) == bool(never)


def test_highlighted_units_are_in_colour_and_the_others_are_not() -> None:
    ax = xv.spells_gantt(PANEL, "reform", highlight=["C03"], sample=60)
    result = data.spells_gantt(PANEL, "reform", highlight=["C03"], sample=60)
    colours = {tuple(b.get_facecolor()) for b in ax.patches}
    assert len(colours) == 2
    row = result.labels.tolist().index("C03")
    mine = {
        tuple(b.get_facecolor())
        for b, r in zip(ax.patches, result.spell_row, strict=True)
        if r == row
    }
    others = {
        tuple(b.get_facecolor())
        for b, r in zip(ax.patches, result.spell_row, strict=True)
        if r != row
    }
    assert len(mine) == 1 and mine.isdisjoint(others)


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.spells_gantt(PANEL, "reform", lang="fr")
    assert ax.get_title() == "Quand chaque unité a reform = 1"
    assert ax.get_ylabel() == "Unités, par première période dans l'état"
    assert ax.get_title(loc="right") == "40 unités sur 60 (graine 0)"
    assert xv.spells_gantt(PANEL, "reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.spells_gantt(PANEL, "reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="discrete state"):
        xv.spells_gantt(PANEL, "income")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.spells_gantt(PANEL, "reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.spells_gantt(PANEL, "reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``bump_rank``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("bump_rank")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 2)
    assert spec.gallery[0].args == ("output",)


def test_there_is_a_line_per_unit_through_its_ranks_with_rank_one_on_top() -> None:
    ax = xv.bump_rank(PANEL, "output")
    result = data.bump_rank(PANEL, "output")
    lines = [line for line in ax.lines if len(line.get_xdata()) == 12]
    assert len(lines) == result.labels.size == 8
    for line, row in zip(lines, result.rank, strict=True):
        np.testing.assert_allclose(line.get_ydata(), row)
        np.testing.assert_allclose(line.get_xdata(), result.positions + 2000)
    low, high = ax.get_ylim()
    assert low > high and high < 1  # inverted: rank 1 at the top


def test_the_units_are_named_at_the_end_of_their_line() -> None:
    ax = xv.bump_rank(PANEL, "output")
    result = data.bump_rank(PANEL, "output")
    assert sorted(t.get_text() for t in ax.texts if t.get_text().startswith("C")) == sorted(
        result.labels.tolist()
    )


def test_a_bold_unit_is_drawn_thicker() -> None:
    ax = xv.bump_rank(PANEL, "output", bold=["C03"])
    widths = sorted(
        {round(line.get_linewidth(), 3) for line in ax.lines if len(line.get_xdata()) == 12}
    )
    assert len(widths) == 2 and widths[1] > widths[0]
    assert "C03" in [t.get_text() for t in ax.texts]


def test_the_axes_and_the_note_are_named() -> None:
    ax = xv.bump_rank(PANEL, "output")
    assert ax.get_ylabel() == "Rank" and ax.get_xlabel() == "year"
    assert ax.get_title() == "Rank of the units by output"
    note = [t.get_text() for t in ax.texts if "average rank" in t.get_text()]
    assert note == [
        "8 units with the best average rank; rank 1 = the highest value; "
        "up to 57 units ranked in a period"
    ]
    low = xv.bump_rank(PANEL, "output", ascending=True)
    assert any("rank 1 = the lowest value" in t.get_text() for t in low.texts)


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.bump_rank(PANEL, "output", lang="fr")
    assert ax.get_ylabel() == "Rang" and ax.get_title() == "Rang des unités selon output"
    assert any("rang 1 = la valeur la plus haute" in t.get_text() for t in ax.texts)
    assert xv.bump_rank(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.bump_rank(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of units from 2 to 30"):
        xv.bump_rank(PANEL, "output", n=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.bump_rank(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.bump_rank(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

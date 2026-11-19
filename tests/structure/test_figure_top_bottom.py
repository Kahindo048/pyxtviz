"""The figure ``top_bottom``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def cells(ax):  # type: ignore[no-untyped-def]
    return [t for t in ax.texts if "  " in t.get_text()]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("top_bottom")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 2)
    assert spec.gallery[0].args == ("output",)


def test_there_is_a_cell_for_each_unit_at_the_head_and_the_tail_of_each_period() -> None:
    ax = xv.top_bottom(PANEL, "output")
    result = data.top_bottom(PANEL, "output")
    assert len(cells(ax)) == 2 * 5 * 8
    first_column = [
        t.get_text() for t in cells(ax) if t.get_position()[0] == 0 and t.get_position()[1] < 5
    ]
    expected = [
        f"{result.unit_labels[c]}  {v:.3g}"
        for c, v in zip(result.top_code[:, 0], result.top_value[:, 0], strict=True)
    ]
    assert first_column == expected


def test_the_tail_is_written_from_the_least_extreme_to_the_lowest_at_the_bottom() -> None:
    ax = xv.top_bottom(PANEL, "output")
    result = data.top_bottom(PANEL, "output")
    last = [t for t in cells(ax) if t.get_position()[0] == 0 and t.get_position()[1] >= 6]
    assert last[-1].get_text().startswith(str(result.unit_labels[result.bottom_code[0, 0]]))


def test_the_columns_are_the_periods_and_the_rows_are_named_highest_and_lowest() -> None:
    ax = xv.top_bottom(PANEL, "output")
    assert [t.get_text() for t in ax.get_xticklabels()][:3] == ["2000", "2002", "2003"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["highest", "lowest"]
    assert ax.get_title() == "Head and tail of output"


def test_a_unit_that_comes_back_is_in_its_own_colour_and_in_bold() -> None:
    ax = xv.top_bottom(PANEL, "output")
    bold = [t for t in cells(ax) if t.get_fontweight() == "bold"]
    assert bold and len({t.get_color() for t in bold}) > 1
    plain = [t for t in cells(ax) if t.get_fontweight() != "bold"]
    assert len({t.get_color() for t in plain}) == 1  # the units seen once are all in the grey
    assert any(
        "units that come back in at least two of the 8 periods" in t.get_text() for t in ax.texts
    )


def test_the_number_of_units_reaches_the_computation() -> None:
    ax = xv.top_bottom(PANEL, "output", n=3)
    assert len(cells(ax)) == 2 * 3 * 8


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.top_bottom(PANEL, "output", lang="fr")
    assert [t.get_text() for t in ax.get_yticklabels()] == ["plus hautes", "plus basses"]
    assert ax.get_title() == "Têtes et queues de output"
    assert xv.top_bottom(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.top_bottom(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of units from 1 to 20"):
        xv.top_bottom(PANEL, "output", n=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.top_bottom(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.top_bottom(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

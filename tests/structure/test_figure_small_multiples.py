"""The figure ``small_multiples``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _compat import labels_on_bottom
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 10, seed=4)


def shown(fig: Figure) -> list:
    return [ax for ax in fig.axes if ax.get_visible()]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("small_multiples")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "figure", 1)
    assert "small_multiples" in xv.list_kinds("dynamics")
    assert spec.default_sample == 16 and spec.stata == "xtline, byopts"


def test_there_is_one_panel_per_unit_with_its_name_and_the_spare_ones_are_hidden() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6)
    assert len(fig.axes) == 8 and len(shown(fig)) == 6  # a grid of 2 by 4
    result = xv.data.small_multiples(PANEL, "growth", sample=6)
    assert [ax.get_title() for ax in shown(fig)] == [str(line.label) for line in result.lines]


def test_each_panel_draws_the_unit_over_the_dashed_mean_of_all_units() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6)
    result = xv.data.small_multiples(PANEL, "growth", sample=6)
    for ax, line in zip(shown(fig), result.lines, strict=True):
        dashed, solid = ax.lines
        assert dashed.get_linestyle() == "--" and solid.get_linestyle() == "-"
        np.testing.assert_allclose(dashed.get_ydata(), result.mean_values)
        np.testing.assert_allclose(solid.get_ydata(), line.values)


def test_the_panels_share_both_axes() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6)
    first = shown(fig)[0]
    assert all(first.get_shared_x_axes().joined(first, ax) for ax in shown(fig))
    assert all(first.get_shared_y_axes().joined(first, ax) for ax in shown(fig))


def test_the_last_panel_of_each_column_shows_the_years_even_in_a_partial_row() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6)  # 4 panels, then 2
    labelled = [labels_on_bottom(ax) for ax in shown(fig)]
    assert labelled == [False, False, True, True, True, True]


def test_highlighted_units_are_in_colour_and_the_others_in_the_first_colour() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6, highlight=["C03", "C17"])
    theme = get_theme("paper")
    colour_of = {
        ax.get_title(): matplotlib.colors.to_hex(ax.lines[1].get_color()) for ax in shown(fig)
    }
    assert colour_of["C03"] == theme.colors[1] and colour_of["C17"] == theme.colors[2]
    assert {c for k, c in colour_of.items() if k not in ("C03", "C17")} == {theme.colors[0]}


def test_the_order_by_mean_puts_the_highest_unit_first() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6, sort="mean")
    result = xv.data.small_multiples(PANEL, "growth", sample=6, sort="mean")
    assert [ax.get_title() for ax in shown(fig)] == [str(line.label) for line in result.lines]


def test_the_note_names_the_dashed_line_and_the_sample_and_the_title_the_variable() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=6)
    assert fig._supxlabel is not None
    assert fig._supxlabel.get_text() == "dashed: mean of all units; 6 of 40 units (seed 0)"
    assert fig._suptitle is not None and fig._suptitle.get_text() == "growth, one panel per unit"
    fr = xv.small_multiples(PANEL, "growth", sample=6, lang="fr")
    assert fr._supxlabel is not None and "tireté : moyenne" in fr._supxlabel.get_text()
    assert xv.small_multiples(PANEL, "growth", sample=6, title="")._suptitle is None


def test_the_height_follows_the_number_of_rows_unless_given() -> None:
    theme = get_theme("paper")
    two_rows = xv.small_multiples(PANEL, "growth", sample=6).get_size_inches()
    four_rows = xv.small_multiples(PANEL, "growth", sample=16).get_size_inches()
    assert two_rows[0] == four_rows[0] == theme.width and four_rows[1] > two_rows[1]
    assert tuple(xv.small_multiples(PANEL, "growth", figsize=(7, 5)).get_size_inches()) == (7, 5)


def test_the_theme_and_the_palette_are_applied() -> None:
    fig = xv.small_multiples(PANEL, "growth", sample=4, theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(shown(fig)[0].lines[1].get_color()) == "#e69f00"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be 'unit' or 'mean'"):
        xv.small_multiples(PANEL, "growth", sort="name")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.small_multiples(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.small_multiples(PANEL, "growth", sample=4, theme="slides")
    assert dict(matplotlib.rcParams) == before

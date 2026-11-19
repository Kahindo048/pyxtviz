"""The figure ``gap_types``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import gap_panel, synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = gap_panel()


def texts(fig: Figure) -> list[str]:
    return [t.get_text() for ax in fig.axes for t in ax.texts] + [
        label.get_text() for ax in fig.axes for label in ax.get_yticklabels()
    ]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("gap_types")
    assert (spec.family, spec.level, spec.wave) == ("structure", "figure", 1)
    assert "gap_types" in xv.list_kinds("structure")
    assert spec.gallery and spec.gallery[0].slug == "gap_types"
    assert spec.stata == "tsreport" and spec.relies_on == ("gap_types",)


def test_the_bars_are_the_shares_computed_and_the_most_frequent_type_is_on_top() -> None:
    fig = xv.gap_types(PANEL)
    left, _ = fig.axes
    result = xv.data.gap_types(PANEL)
    widths = [bar.get_width() for bar in left.patches]
    np.testing.assert_allclose(widths, 100 * result.share)
    assert left.yaxis_inverted()
    assert [t.get_text() for t in left.get_yticklabels()][0] == "complete"


def test_the_complete_units_are_grey_and_the_others_have_the_first_colour_of_the_theme() -> None:
    left, _ = xv.gap_types(PANEL).axes
    theme = get_theme("paper")
    colours = [matplotlib.colors.to_hex(bar.get_facecolor()) for bar in left.patches]
    assert colours[0] == theme.grey and set(colours[1:]) == {theme.colors[0]}


def test_each_bar_is_labelled_with_its_count_and_share() -> None:
    fig = xv.gap_types(PANEL)
    assert [t.get_text() for t in fig.axes[0].texts] == [" 1 (17 %)"] * 6  # one unit of each


def test_the_gap_lengths_are_drawn_on_the_right() -> None:
    _, right = xv.gap_types(PANEL).axes
    assert [bar.get_x() + bar.get_width() / 2 for bar in right.patches] == pytest.approx([1, 2])
    assert [bar.get_height() for bar in right.patches] == [2, 1]
    assert right.get_xlabel() == "Periods missing in a row"


def test_a_single_gap_length_leaves_room_and_has_whole_number_ticks() -> None:
    """The gallery panel has gaps of one length only: the lone bar must not fill the panel."""
    import pyxtpanel as xt
    from tools import galerie

    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    assert xv.data.gap_types(panel).gap_lengths.tolist() == [1]
    _, right = xv.gap_types(panel).axes
    low, high = right.get_xlim()
    assert low <= 0.5 and high >= 3.5
    assert all(float(t).is_integer() for t in right.get_xticks() if low <= t <= high)


def test_without_a_gap_the_right_panel_says_so() -> None:
    fig = xv.gap_types(synthetic_panel(10, 4))
    left, right = fig.axes
    assert not right.patches and "No internal gap" in texts(fig)
    assert len(left.patches) == 1  # only the complete type


def test_the_title_counts_the_units_that_are_not_complete() -> None:
    fig = xv.gap_types(PANEL)
    assert fig._suptitle is not None
    assert fig._suptitle.get_text() == "5 of 6 units are not observed in all 6 periods"
    assert xv.gap_types(PANEL, title="").__class__ is Figure


def test_the_french_version_names_the_types_in_french() -> None:
    fig = xv.gap_types(PANEL, lang="fr")
    shown = " ".join(texts(fig))
    assert "entrée tardive + trou interne" in shown and "complète" in shown
    assert fig._suptitle is not None and "5 unités sur 6" in fig._suptitle.get_text()


def test_the_theme_the_palette_and_the_title_are_applied() -> None:
    fig = xv.gap_types(PANEL, theme="dark", palette="okabe_ito", title="A title")
    left, right = fig.axes
    assert matplotlib.colors.to_hex(left.patches[1].get_facecolor()) == "#e69f00"
    assert matplotlib.colors.to_hex(right.patches[0].get_facecolor()) == "#56b4e9"
    assert fig._suptitle is not None and fig._suptitle.get_text() == "A title"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background


def test_the_size_follows_the_theme_unless_given() -> None:
    theme = get_theme("paper")
    assert tuple(np.round(xv.gap_types(PANEL).get_size_inches(), 3)) == (
        theme.width,
        round(0.9 * theme.panel_height, 3),
    )
    assert tuple(xv.gap_types(PANEL, figsize=(7, 3)).get_size_inches()) == (7.0, 3.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.gap_types(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.gap_types(PANEL, theme="slides")
    assert dict(matplotlib.rcParams) == before

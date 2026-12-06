"""The figure ``group_comparison``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.collections import PolyCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(36, 10, drop=0.1, seed=4)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("group_comparison")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "figure", 1)
    assert "group_comparison" in xv.list_kinds("heterogeneity")
    assert spec.gallery[0].kwargs == {"by": "region"} and spec.relies_on == ("group_mean",)


def test_each_group_has_a_median_line_and_a_quartile_band_in_its_own_colour() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region")
    left, _ = fig.axes
    result = xv.data.group_comparison(PANEL, "growth", by="region")
    theme = get_theme("paper")
    colours = [matplotlib.colors.to_hex(line.get_color()) for line in left.lines]
    assert colours == list(theme.colors[:3])
    for line, median in zip(left.lines, result.median, strict=True):
        np.testing.assert_allclose(line.get_ydata(), median)
    assert len([c for c in left.collections if isinstance(c, PolyCollection)]) == 3


def test_the_groups_are_named_at_the_end_of_their_line_and_under_their_box() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region")
    left, right = fig.axes
    assert sorted(t.get_text() for t in left.texts) == ["Centre", "North", "South"]
    assert [t.get_text() for t in right.get_xticklabels()] == ["Centre", "North", "South"]


def test_the_boxes_are_the_computed_quartiles_with_the_medians_as_bars() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region")
    _, right = fig.axes
    result = xv.data.group_comparison(PANEL, "growth", by="region")
    boxes = list(right.patches)
    np.testing.assert_allclose([b.get_y() for b in boxes], result.box_q1)
    np.testing.assert_allclose([b.get_y() + b.get_height() for b in boxes], result.box_q3)
    medians = [c for c in right.collections if c.get_linewidth()[0] == pytest.approx(1.6)]
    assert len(medians) == 1


def test_the_two_panels_share_the_scale_of_the_variable() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region")
    left, right = fig.axes
    assert left.get_shared_y_axes().joined(left, right)
    assert left.get_ylabel() == "growth" and left.get_xlabel() == "year"


def test_more_than_eight_groups_are_gathered_in_a_grey_group_named_with_its_count() -> None:
    rows = [(f"u{g}", t, f"g{g:02d}", float(g + t)) for g in range(11) for t in range(4)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "kind", "x"]), "id", "t")
    fig = xv.group_comparison(panel, "x", by="kind")
    left, right = fig.axes
    assert "other groups (3)" in [t.get_text() for t in left.texts]
    assert matplotlib.colors.to_hex(left.lines[-1].get_color()) == get_theme("paper").grey
    assert len(right.get_xticklabels()) == 9


def test_the_title_the_french_version_and_the_time_window() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region")
    assert fig._suptitle is not None and fig._suptitle.get_text() == "growth by region"
    fr = xv.group_comparison(PANEL, "growth", by="region", lang="fr")
    assert fr._suptitle is not None and fr._suptitle.get_text() == "growth selon region"
    assert fr.axes[0].get_title(loc="left") == "Médiane et quartiles par période"
    window = xv.group_comparison(PANEL, "growth", by="region", time=(2002, 2004))
    assert len(window.axes[0].lines[0].get_xdata()) == 3
    assert xv.group_comparison(PANEL, "growth", by="region", title="")._suptitle is None


def test_the_size_follows_the_theme_unless_given() -> None:
    theme = get_theme("paper")
    fig = xv.group_comparison(PANEL, "growth", by="region")
    assert tuple(np.round(fig.get_size_inches(), 3)) == (theme.width, theme.panel_height)
    assert tuple(
        xv.group_comparison(PANEL, "growth", by="region", figsize=(7, 3)).get_size_inches()
    ) == (7.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    fig = xv.group_comparison(PANEL, "growth", by="region", theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(fig.axes[0].lines[0].get_color()) == "#e69f00"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        xv.group_comparison(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.group_comparison(PANEL, "growth", by="region", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.group_comparison(PANEL, "growth", by="region", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``boxplot_by_unit``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 10, seed=5)


def boxes(ax: Axes) -> list:
    return list(ax.patches)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("boxplot_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 1)
    assert "boxplot_by_unit" in xv.list_kinds("distribution")
    assert spec.default_sample == 30 and spec.gallery[0].kwargs["sample"] == 20


def test_each_box_runs_from_the_first_to_the_third_quartile_of_its_unit() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=12)
    result = xv.data.boxplot_by_unit(PANEL, "growth", sample=12)
    assert len(boxes(ax)) == 12
    left = [b.get_x() for b in boxes(ax)]
    width = [b.get_width() for b in boxes(ax)]
    np.testing.assert_allclose(left, result.q1)
    np.testing.assert_allclose(np.add(left, width), result.q3)
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()


def test_the_highest_median_is_on_top_and_the_medians_are_the_bars() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=12)
    result = xv.data.boxplot_by_unit(PANEL, "growth", sample=12)
    assert ax.get_ylim()[0] > ax.get_ylim()[1]  # the axis is turned: row 0 is at the top
    assert list(result.median) == sorted(result.median, reverse=True)
    line_sets = [c for c in ax.collections if isinstance(c, LineCollection)]
    medians = [s[0][0] for s in line_sets[-1].get_segments()]  # drawn last: the bars of the medians
    np.testing.assert_allclose(medians, result.median)


def test_whiskers_and_outliers_are_drawn_from_the_computation() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=40)
    result = xv.data.boxplot_by_unit(PANEL, "growth", sample=40)
    low, high = [c for c in ax.collections if isinstance(c, LineCollection)][:2]
    np.testing.assert_allclose([s[0][0] for s in low.get_segments()], result.whisker_low)
    np.testing.assert_allclose([s[1][0] for s in high.get_segments()], result.whisker_high)
    (dots,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert len(dots.get_offsets()) == result.outlier_value.size > 0


def test_the_median_of_all_the_observations_is_a_dotted_line_and_is_named() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=12)
    pooled = float(np.median(PANEL.frame["growth"]))
    dotted = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert [line.get_xdata()[0] for line in dotted] == pytest.approx([pooled])
    assert "median of all observations" in [t.get_text() for t in ax.texts]


def test_highlighted_units_take_the_other_colours_of_the_palette() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=10, highlight=["C03", "C17"])
    theme = get_theme("paper")
    labels = [t.get_text() for t in ax.get_yticklabels()]
    colours = {
        label: matplotlib.colors.to_hex(b.get_facecolor()[:3])
        for label, b in zip(labels, boxes(ax), strict=True)
    }
    assert colours["C03"] == theme.colors[1] and colours["C17"] == theme.colors[2]
    others = {c for label, c in colours.items() if label not in ("C03", "C17")}
    assert others == {theme.colors[0]}


def test_the_note_says_how_many_units_are_drawn_unless_all_of_them_are() -> None:
    assert xv.boxplot_by_unit(PANEL, "growth", sample=12).get_title(loc="right") == (
        "12 of 40 units (seed 0)"
    )
    assert xv.boxplot_by_unit(PANEL, "growth", sample=40).get_title(loc="right") == ""


def test_the_title_and_the_labels_follow_the_language() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=12)
    assert ax.get_title() == "growth within each unit" and ax.get_xlabel() == "growth"
    assert ax.get_ylabel() == "Units"
    fr = xv.boxplot_by_unit(PANEL, "growth", sample=12, lang="fr")
    assert fr.get_title() == "growth au sein de chaque unité" and fr.get_ylabel() == "Unités"
    assert "médiane de toutes les observations" in [t.get_text() for t in fr.texts]
    assert xv.boxplot_by_unit(PANEL, "growth", sample=12, title="").get_title() == ""


def test_many_units_make_a_taller_figure_with_small_names() -> None:
    few = xv.boxplot_by_unit(PANEL, "growth", sample=6)
    many = xv.boxplot_by_unit(PANEL, "growth", sample=40)
    assert many.figure.get_size_inches()[1] > few.figure.get_size_inches()[1]
    assert many.get_yticklabels()[0].get_fontsize() < few.get_yticklabels()[0].get_fontsize()


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.boxplot_by_unit(PANEL, "growth", sample=5, ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_a_unit_with_one_value_is_a_box_of_no_width_not_an_error() -> None:
    frame = pd.DataFrame({"id": ["A", "B", "B"], "t": [1, 1, 2], "x": [2.0, 1.0, 3.0]})
    ax = xv.boxplot_by_unit(xt.xtset(frame, "id", "t"), "x")
    assert sorted(b.get_width() for b in boxes(ax)) == [0.0, 1.0]


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.boxplot_by_unit(PANEL, "growth", sample=5, theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(boxes(ax)[0].get_facecolor()[:3]) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.boxplot_by_unit(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    with pytest.raises(VizError, match="not found in the panel"):
        xv.boxplot_by_unit(PANEL, "growth", units=["nobody"])
    before = dict(matplotlib.rcParams)
    xv.boxplot_by_unit(PANEL, "growth", sample=5, theme="slides")
    assert dict(matplotlib.rcParams) == before

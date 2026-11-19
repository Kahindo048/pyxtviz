"""The figure ``caterpillar_units``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 10, drop=0.1, seed=4)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("caterpillar_units")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 1)
    assert "caterpillar_units" in xv.list_kinds("heterogeneity")
    assert spec.default_sample == 100 and spec.relies_on == ("between",)


def test_each_unit_is_a_dot_at_its_mean_with_a_bar_for_its_interval_highest_on_top() -> None:
    ax = xv.caterpillar_units(PANEL, "growth", sample=12)
    result = xv.data.caterpillar_units(PANEL, "growth", sample=12)
    (dots,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    offsets = np.asarray(dots.get_offsets())
    np.testing.assert_allclose(offsets[:, 0], result.mean)
    assert offsets[:, 1].tolist() == list(range(12)) and ax.get_ylim()[0] > ax.get_ylim()[1]
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    segments = np.array([s[:, 0] for s in bars.get_segments()])
    np.testing.assert_allclose(segments[:, 0], result.low)
    np.testing.assert_allclose(segments[:, 1], result.high)
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()


def test_the_mean_of_the_units_is_a_dotted_line_and_is_named() -> None:
    ax = xv.caterpillar_units(PANEL, "growth", sample=12)
    result = xv.data.caterpillar_units(PANEL, "growth", sample=12)
    dotted = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert [line.get_xdata()[0] for line in dotted] == pytest.approx([result.overall_mean])
    assert "mean of the units" in [t.get_text() for t in ax.texts]


def test_highlighted_units_take_the_other_colours_and_the_rest_the_first() -> None:
    ax = xv.caterpillar_units(PANEL, "growth", sample=10, highlight=["C03", "C17"])
    theme = get_theme("paper")
    (dots,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    labels = [t.get_text() for t in ax.get_yticklabels()]
    colour = dict(
        zip(labels, [matplotlib.colors.to_hex(c[:3]) for c in dots.get_facecolor()], strict=True)
    )
    assert colour["C03"] == theme.colors[1] and colour["C17"] == theme.colors[2]
    assert {c for k, c in colour.items() if k not in ("C03", "C17")} == {theme.colors[0]}


def test_with_many_units_only_the_highlighted_ones_are_named() -> None:
    ax = xv.caterpillar_units(
        synthetic_panel(80, 6, seed=3), "growth", sample=60, highlight=["C03", "C17"]
    )
    assert sorted(t.get_text() for t in ax.get_yticklabels()) == ["C03", "C17"]


def test_the_title_the_note_the_level_and_the_french_version() -> None:
    ax = xv.caterpillar_units(PANEL, "growth", sample=12)
    assert ax.get_title() == "growth: mean of each unit and its 95 % interval"
    assert ax.get_title(loc="right") == "12 of 40 units (seed 0)"
    assert "50 %" in xv.caterpillar_units(PANEL, "growth", sample=12, level=0.5).get_title()
    fr = xv.caterpillar_units(PANEL, "growth", sample=12, lang="fr")
    assert fr.get_title() == "growth : moyenne de chaque unité et son intervalle à 95 %"
    assert xv.caterpillar_units(PANEL, "growth", title="").get_title() == ""


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.caterpillar_units(PANEL, "growth", sample=8, ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.caterpillar_units(PANEL, "growth", sample=8, theme="dark", palette="okabe_ito")
    (dots,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert matplotlib.colors.to_hex(dots.get_facecolor()[0][:3]) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        xv.caterpillar_units(PANEL, "growth", level=1.0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.caterpillar_units(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.caterpillar_units(PANEL, "growth", sample=8, theme="slides")
    assert dict(matplotlib.rcParams) == before

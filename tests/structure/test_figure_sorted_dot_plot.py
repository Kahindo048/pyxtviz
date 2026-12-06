"""The figure ``sorted_dot_plot``: what is drawn, compared with the computation."""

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

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("sorted_dot_plot")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 2)
    assert spec.default_sample == 30 and spec.gallery[0].args == ("output",)


def test_each_row_has_a_bar_and_two_dots_at_the_two_values() -> None:
    ax = xv.sorted_dot_plot(PANEL, "output")
    result = data.sorted_dot_plot(PANEL, "output")
    bars = [c for c in ax.collections if isinstance(c, LineCollection)]
    spans = np.array([(s[0, 0], s[1, 0]) for c in bars for s in c.get_segments()])
    assert len(spans) == result.labels.size
    assert sorted(map(tuple, spans.round(9))) == sorted(
        zip(result.start.round(9), result.end.round(9), strict=True)
    )
    dots = [c for c in ax.collections if not isinstance(c, LineCollection)]
    np.testing.assert_allclose(np.asarray(dots[0].get_offsets())[:, 0], result.start)
    np.testing.assert_allclose(np.asarray(dots[1].get_offsets())[:, 0], result.end)


def test_the_rows_are_named_the_first_one_on_top_and_sorted_by_the_last_value() -> None:
    ax = xv.sorted_dot_plot(PANEL, "output")
    result = data.sorted_dot_plot(PANEL, "output")
    assert [t.get_text() for t in ax.get_yticklabels()] == list(result.labels)
    low, high = ax.get_ylim()
    assert low > high and np.all(np.diff(result.end) <= 0)


def test_the_key_the_note_and_the_title_name_the_periods() -> None:
    ax = xv.sorted_dot_plot(PANEL, "output")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["rose", "fell"]
    assert ax.get_title() == "output: 2000 to 2011"
    assert ax.get_title(loc="right") == "30 of 60 units (seed 0)"
    notes = [t.get_text() for t in ax.texts]
    assert notes == ["open dot: 2000; filled dot: 2011; 51 of 60 units have both"]
    two = xv.sorted_dot_plot(PANEL, "output", periods=[2003, 2008])
    assert two.get_title() == "output: 2003 to 2008"


def test_a_highlighted_unit_has_its_name_in_colour() -> None:
    two = sorted(data.sorted_dot_plot(PANEL, "output").labels.tolist())[:1]
    ax = xv.sorted_dot_plot(PANEL, "output", highlight=two)
    coloured = [t for t in ax.get_yticklabels() if t.get_fontweight() == "bold"]
    assert [t.get_text() for t in coloured] == two


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.sorted_dot_plot(PANEL, "output", lang="fr")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["en hausse", "en baisse"]
    assert ax.get_title() == "output : de 2000 à 2011"
    assert xv.sorted_dot_plot(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.sorted_dot_plot(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be"):
        xv.sorted_dot_plot(PANEL, "output", sort="size")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.sorted_dot_plot(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.sorted_dot_plot(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``variance_decomposition``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = xt.xtset(
    pd.DataFrame(
        {
            "id": ["A", "A", "B", "B"],
            "t": [1, 2, 1, 2],
            "x": [1.0, 3.0, 5.0, 9.0],
            "z": [4.0, 4.0, 8.0, 8.0],
        }
    ),
    "id",
    "t",
)


def widths(ax: Axes) -> tuple[list[float], list[float]]:
    bars = list(ax.patches)
    half = len(bars) // 2
    return [b.get_width() for b in bars[:half]], [b.get_width() for b in bars[half:]]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("variance_decomposition")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 1)
    assert "variance_decomposition" in xv.list_kinds("distribution")
    assert spec.gallery and spec.stata == "xtsum" and spec.relies_on == ("xtsum", "variation")


def test_the_bars_are_the_between_and_within_shares_computed() -> None:
    ax = xv.variance_decomposition(PANEL, ["x", "z"])
    result = xv.data.variance_decomposition(PANEL, ["x", "z"])
    between, within = widths(ax)
    np.testing.assert_allclose(between, 100 * result.between_share)
    np.testing.assert_allclose(within, 100 * result.within_share)
    np.testing.assert_allclose(np.add(between, within), [100.0, 100.0])
    assert [t.get_text() for t in ax.get_yticklabels()] == ["x", "z"]
    assert ax.yaxis_inverted() and ax.get_xlim() == (0.0, 100.0)


def test_each_part_that_is_wide_enough_carries_its_percentage() -> None:
    ax = xv.variance_decomposition(PANEL, ["x", "z"])
    # x: within 21 %, between 79 %; z is all between: no within part to label
    assert sorted(t.get_text() for t in ax.texts) == ["100 %", "21 %", "79 %"]


def test_the_two_parts_have_the_first_two_colours_and_a_key_of_patches() -> None:
    ax = xv.variance_decomposition(PANEL, ["x"])
    theme = get_theme("paper")
    first, second = ax.patches
    assert matplotlib.colors.to_hex(first.get_facecolor()) == theme.colors[0]
    assert matplotlib.colors.to_hex(second.get_facecolor()) == theme.colors[1]
    legend = ax.get_legend()
    assert legend is not None
    assert [t.get_text() for t in legend.get_texts()] == ["between units", "within units"]


def test_legend_false_removes_the_key_and_a_title_can_be_given_or_removed() -> None:
    assert xv.variance_decomposition(PANEL, ["x"], legend=False).get_legend() is None
    assert xv.variance_decomposition(PANEL, ["x"]).get_title() == (
        "Where the variation comes from, 1 variable(s)"
    )
    assert xv.variance_decomposition(PANEL, ["x"], title="").get_title() == ""


def test_the_french_version_is_in_french() -> None:
    ax = xv.variance_decomposition(PANEL, ["x"], lang="fr")
    assert ax.get_xlabel() == "Part de la variation (%)"
    legend = ax.get_legend()
    assert legend is not None and legend.get_texts()[1].get_text() == "au sein des unités"


def test_the_figure_is_taller_with_more_variables() -> None:
    few = xv.variance_decomposition(PANEL, ["x"]).figure
    many = xv.variance_decomposition(PANEL, ["x", "z", "x", "z", "x", "z"]).figure
    assert many.get_size_inches()[1] > few.get_size_inches()[1]


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.variance_decomposition(PANEL, ["x"], ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.variance_decomposition(PANEL, ["x"], theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(ax.patches[0].get_facecolor()) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.variance_decomposition(PANEL, ["x"], colour="red")  # type: ignore[call-arg]
    with pytest.raises(xt.DataError):
        xv.variance_decomposition(PANEL, ["nope"])
    before = dict(matplotlib.rcParams)
    xv.variance_decomposition(PANEL, ["x"], theme="slides")
    assert dict(matplotlib.rcParams) == before

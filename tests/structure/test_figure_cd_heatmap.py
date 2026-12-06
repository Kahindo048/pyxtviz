"""The figure ``cd_heatmap``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(14, 10, drop=0.08, seed=3)


def image_of(ax: Axes) -> np.ndarray:
    (image,) = ax.images
    return np.ma.filled(image.get_array(), np.nan)


def with_a_short_unit() -> xt.PanelData:
    """A, B and C seen in four periods (A and B move together, C against); D in two only."""
    series = {
        "A": [1.0, 2.0, 3.0, 4.0],
        "B": [2.0, 4.0, 6.0, 8.0],
        "C": [4.0, 3.0, 2.0, 1.0],
        "D": [1.0, 5.0, np.nan, np.nan],
    }
    rows = [(u, t + 1, v) for u, values in series.items() for t, v in enumerate(values)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("cd_heatmap")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 1)
    assert "cd_heatmap" in xv.list_kinds("diagnostics") and spec.gallery
    assert spec.default_sample == 60


def test_the_cells_are_the_correlations_computed_on_a_scale_from_minus_one_to_one() -> None:
    ax = xv.cd_heatmap(PANEL, "growth")
    result = data.cd_heatmap(PANEL, "growth")
    np.testing.assert_allclose(image_of(ax), result.corr, equal_nan=True)
    (image,) = ax.images
    assert image.get_clim() == (-1.0, 1.0)
    assert image.cmap.name == "blue_vermilion"
    assert to_hex(image.cmap(np.ma.masked)) == get_theme("paper").grid


def test_a_pair_without_a_correlation_is_a_grey_cell() -> None:
    ax = xv.cd_heatmap(with_a_short_unit(), "x")
    (image,) = ax.images
    mask = np.ma.getmaskarray(image.get_array())
    assert mask[3, :3].all() and mask[:3, 3].all() and not mask[3, 3]  # D against A, B, C


def test_the_rows_and_the_columns_are_the_units_named_when_they_are_few() -> None:
    ax = xv.cd_heatmap(PANEL, "growth")
    names = data.cd_heatmap(PANEL, "growth").labels.tolist()
    assert [t.get_text() for t in ax.get_xticklabels()] == names
    assert [t.get_text() for t in ax.get_yticklabels()] == names
    assert ax.get_ylabel() == "Units"
    many = xv.cd_heatmap(synthetic_panel(50, 6, seed=3), "growth", sample=50)
    assert list(many.get_xticks()) == [] and list(many.get_yticks()) == []  # too many to name


def test_the_units_to_mark_are_named_in_colour_and_bold_on_both_axes() -> None:
    ax = xv.cd_heatmap(PANEL, "growth", highlight=["C03", "C07"])
    for ticks in (ax.get_xticklabels(), ax.get_yticklabels()):
        marked = {t.get_text(): t for t in ticks if t.get_fontweight() == "bold"}
        assert set(marked) == {"C03", "C07"}
        assert marked["C03"].get_color() != marked["C07"].get_color()
    assert not [
        t for t in xv.cd_heatmap(PANEL, "growth").get_yticklabels() if t.get_fontweight() == "bold"
    ]


def test_the_colour_bar_names_the_correlation() -> None:
    ax = xv.cd_heatmap(PANEL, "growth")
    assert ax.figure.axes[-1].get_ylabel() == "Correlation"
    assert xv.cd_heatmap(PANEL, "growth", lang="fr").figure.axes[-1].get_ylabel() == "Corrélation"


def test_the_title_gives_the_mean_correlation_and_the_statistic_of_the_test() -> None:
    ax = xv.cd_heatmap(PANEL, "growth")
    dep = data.cd_heatmap(PANEL, "growth").dependence
    assert ax.get_title() == (
        f"growth: mean correlation between units {dep.average:.2f}, "
        f"CD = {dep.cd:.2f} (p = {dep.pvalue:.3f})"
    )
    theirs = PANEL.cross_section_dependence("growth", test="pesaran_cd")
    assert f"CD = {theirs.statistic:.2f} (p = {theirs.pvalue:.3f})" in ax.get_title()


def test_the_french_version_writes_the_numbers_with_a_comma() -> None:
    fr = xv.cd_heatmap(PANEL, "growth", lang="fr")
    assert fr.get_title().startswith("growth : corrélation moyenne entre unités ")
    assert "." not in fr.get_title() and "CD = " in fr.get_title()
    assert fr.get_ylabel() == "Unités"
    assert xv.cd_heatmap(PANEL, "growth", title="").get_title() == ""


def test_the_note_gives_the_sample_and_the_pairs_without_a_correlation() -> None:
    texts = [t.get_text() for t in xv.cd_heatmap(PANEL, "growth", sample=6).texts]
    assert "6 of 14 units (seed 0)" in texts
    short = [t.get_text() for t in xv.cd_heatmap(with_a_short_unit(), "x").texts]
    assert "3 of 6 pairs have enough common periods" in short
    assert not xv.cd_heatmap(PANEL, "growth").texts


def test_no_pair_at_all_is_said_in_the_title() -> None:
    rows = [(u, t, float(t * (i + 1) % 5)) for i, u in enumerate("ABC") for t in (1, 2)]
    rows += [("A", 3, 1.0)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    assert xv.cd_heatmap(panel, "x").get_title() == "x: no pair of units has 3 periods in common"


def test_ordered_by_correlation_the_axis_says_so() -> None:
    ax = xv.cd_heatmap(PANEL, "growth", sort="correlation")
    assert ax.get_ylabel() == "Units, the most correlated with the others first"
    names = data.cd_heatmap(PANEL, "growth", sort="correlation").labels.tolist()
    assert [t.get_text() for t in ax.get_yticklabels()] == names


def test_the_time_window_and_the_minimum_overlap_reach_the_computation() -> None:
    ax = xv.cd_heatmap(PANEL, "growth", time=(2002, 2006), min_overlap=4)
    expected = data.cd_heatmap(PANEL, "growth", time=(2002, 2006), min_overlap=4).corr
    np.testing.assert_allclose(image_of(ax), expected, equal_nan=True)


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 4)).subplots()
    assert xv.cd_heatmap(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 4.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be 'unit' or 'correlation'"):
        xv.cd_heatmap(PANEL, "growth", sort="name")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="min_overlap must be a whole number of at least 2"):
        xv.cd_heatmap(PANEL, "growth", min_overlap=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.cd_heatmap(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.cd_heatmap(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

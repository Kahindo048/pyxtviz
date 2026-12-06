"""The figure ``unit_card``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("unit_card")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "figure", 3)
    assert spec.gallery[0].kwargs == {"unit": "C03"}


def test_the_card_has_three_panels() -> None:
    fig = xv.unit_card(PANEL, "growth", unit="C03")
    assert len(fig.axes) == 3
    left, middle, right = fig.axes
    assert left.get_title(loc="left") == "Trajectory"
    assert middle.get_title(loc="left").startswith("Among the units: ")
    assert right.get_title(loc="left") == "Gaps over 11 periods"
    assert fig._suptitle.get_text() == "Unit C03: growth"


def test_the_trajectory_is_the_unit_s_over_the_median_of_all() -> None:
    fig = xv.unit_card(PANEL, "growth", unit="C03")
    result = data.unit_card(PANEL, "growth", unit="C03")
    left = fig.axes[0]
    thick = [ln for ln in left.lines if ln.get_marker() == "o"]
    np.testing.assert_allclose(thick[0].get_ydata(), result.values)
    np.testing.assert_allclose(thick[0].get_xdata(), result.positions + 2000)
    dashed = [ln for ln in left.lines if ln.get_linestyle() == "--"]
    np.testing.assert_allclose(dashed[0].get_ydata(), result.median)


def test_the_histogram_marks_the_mean_of_the_unit_and_names_its_place() -> None:
    fig = xv.unit_card(PANEL, "growth", unit="C03")
    result = data.unit_card(PANEL, "growth", unit="C03")
    middle = fig.axes[1]
    (bars,) = [c for c in middle.containers if isinstance(c, BarContainer)]
    assert [int(b.get_height()) for b in bars] == result.counts.tolist()
    (mark,) = [ln for ln in middle.lines]
    assert mark.get_xdata()[0] == pytest.approx(result.mean)
    assert middle.get_title(loc="left") == f"Among the units: {100 * result.percentile:.0f} % below"


def test_the_bars_on_the_right_are_the_gaps_of_each_variable() -> None:
    fig = xv.unit_card(PANEL, "growth", unit="C03")
    result = data.unit_card(PANEL, "growth", unit="C03")
    right = fig.axes[2]
    (bars,) = [c for c in right.containers if isinstance(c, BarContainer)]
    np.testing.assert_allclose([b.get_width() for b in bars], 100 * result.missing_share)
    assert [t.get_text() for t in right.get_yticklabels()] == list(result.missing_names)
    assert right.get_xlabel() == "Periods missing (%)"


def test_the_french_version_names_the_panels_in_french() -> None:
    fig = xv.unit_card(PANEL, "growth", unit="C03", lang="fr")
    assert fig._suptitle.get_text() == "Unité C03 : growth"
    assert fig.axes[0].get_title(loc="left") == "Trajectoire"
    assert fig.axes[2].get_xlabel() == "Périodes manquantes (%)"
    assert xv.unit_card(PANEL, "growth", unit="C03", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'unit' is required"):
        xv.unit_card(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.unit_card(PANEL, "growth", unit="C03", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.unit_card(PANEL, "growth", unit="C03", theme="slides")
    assert dict(matplotlib.rcParams) == before

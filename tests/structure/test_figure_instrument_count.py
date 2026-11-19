"""The figure ``instrument_count``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
SMALL = synthetic_panel(10, 12, drop=0.0, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("instrument_count")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 3)
    assert spec.gallery[0].args == ("growth",)


def test_the_two_lines_are_the_counts_of_the_computation_for_each_lag_limit() -> None:
    ax = xv.instrument_count(PANEL, "growth")
    result = data.instrument_count(PANEL, "growth")
    full, collapsed = [line for line in ax.lines if line.get_marker() in ("o", "s")]
    np.testing.assert_allclose(np.asarray(full.get_xdata(), dtype=float), result.limits)
    np.testing.assert_allclose(np.asarray(full.get_ydata(), dtype=float), result.uncollapsed)
    np.testing.assert_allclose(np.asarray(collapsed.get_ydata(), dtype=float), result.collapsed)
    assert collapsed.get_linestyle() == "--"
    assert (
        ax.get_xlabel() == "Oldest lag used as an instrument" and ax.get_ylabel() == "Instruments"
    )


def test_the_dashed_line_is_the_number_of_units_and_the_lines_are_named() -> None:
    ax = xv.instrument_count(PANEL, "growth")
    flat = [line for line in ax.lines if line.get_marker() == "None"]
    assert len(flat) == 1 and flat[0].get_ydata()[0] == 60
    texts = [t.get_text() for t in ax.texts]
    assert {"60 units", "uncollapsed", "collapsed"} <= set(texts)


def test_the_title_says_when_the_count_passes_the_number_of_units() -> None:
    ax = xv.instrument_count(PANEL, "growth")
    assert (
        ax.get_title()
        == "Instruments of growth (1 lag(s), fd): 55 against 60 units with all the lags"
    )
    crowded = xv.instrument_count(SMALL, "growth")
    result = data.instrument_count(SMALL, "growth")
    assert crowded.get_title().endswith(
        f"the count passes the number of units from the lag {result.first_limit_above_units}"
    )
    assert result.first_limit_above_units == 3  # 10 units: 10 instruments at lag 2, 19 at lag 3


def test_the_transformation_and_the_exogenous_regressors_change_the_counts() -> None:
    fod = xv.instrument_count(PANEL, "growth", transform="fod")
    assert "fod" in fod.get_title()
    more = data.instrument_count(PANEL, "growth", exog=["income"])
    assert more.uncollapsed[0] == data.instrument_count(PANEL, "growth").uncollapsed[0] + 1


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.instrument_count(PANEL, "growth", lang="fr")
    assert ax.get_title().startswith(
        "Instruments de growth (1 retard(s), fd) : 55 contre 60 unités"
    )
    assert "60 unités" in [t.get_text() for t in ax.texts]
    assert xv.instrument_count(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.instrument_count(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="transform must be"):
        xv.instrument_count(PANEL, "growth", transform="x")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.instrument_count(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.instrument_count(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

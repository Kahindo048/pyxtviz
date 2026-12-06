"""The interactive figure ``attrition``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_it_draws_the_units_observed_the_flows_and_the_survival_of_the_computation() -> None:
    fig = xv.interactive.attrition(PANEL)
    data = xv.data.attrition(PANEL)
    active, entries, exits, survival = fig.data
    np.testing.assert_array_equal(active.y, data.active)
    np.testing.assert_array_equal(entries.y, data.entries)
    np.testing.assert_array_equal(exits.y, -data.exits)  # the exits go down
    np.testing.assert_allclose(survival.y, data.survival)
    np.testing.assert_array_equal(survival.x, data.steps)


def test_the_survival_is_a_step_curve_and_the_flows_are_stacked_from_zero() -> None:
    fig = xv.interactive.attrition(PANEL)
    assert fig.data[3].line.shape == "hv"
    assert fig.layout.barmode == "relative"


def test_the_two_left_panels_share_their_periods() -> None:
    fig = xv.interactive.attrition(PANEL)
    assert fig.layout.xaxis3.matches == "x" or fig.layout.xaxis.matches == "x3"


def test_the_flows_are_named_and_the_censored_units_are_counted() -> None:
    texts = [a.text for a in xv.interactive.attrition(PANEL).layout.annotations]
    assert {"entries", "exits"} <= set(texts)
    assert "26 units still observed in the last period (censored)" in texts
    french = [a.text for a in xv.interactive.attrition(PANEL, lang="fr").layout.annotations]
    assert {"entrées", "sorties"} <= set(french)


def test_the_axes_are_those_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.attrition(PANEL)
    mpl = xv.attrition(PANEL)
    labels = {ax.get_ylabel() for ax in mpl.axes}
    assert {"Units observed", "Entries and exits", "Share of units still observed"} <= labels
    assert fig.layout.yaxis.title.text == "Units observed"
    assert fig.layout.yaxis3.title.text == "Entries and exits"
    assert fig.layout.yaxis2.title.text == "Share of units still observed"
    assert fig.layout.xaxis3.title.text == "year"
    assert tuple(fig.layout.yaxis2.range) == (0, 1.02)

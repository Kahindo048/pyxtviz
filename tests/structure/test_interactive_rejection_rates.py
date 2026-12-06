"""The interactive figure ``rejection_rates``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)

ARGS = {"replications": 20}


def test_each_test_that_ran_is_a_line_with_its_rejection_rate() -> None:
    fig = xv.interactive.rejection_rates(PANEL, **ARGS)
    data = xv.data.rejection_rates(PANEL, **ARGS)
    lines = [t for t in fig.data if t.mode == "lines+markers"]
    ran = np.flatnonzero(data.ran)
    assert [t.name for t in lines] == [str(data.tests[i]) for i in ran]
    for trace, i in zip(lines, ran, strict=True):
        np.testing.assert_allclose(trace.y, data.rates[i])
        np.testing.assert_allclose(trace.x, data.strengths)


def test_the_nominal_level_is_dashed_with_a_grey_zone_of_simulation_noise() -> None:
    fig = xv.interactive.rejection_rates(PANEL, **ARGS)
    data = xv.data.rejection_rates(PANEL, **ARGS)
    zone = next(s for s in fig.layout.shapes if s.type == "rect")
    assert (zone.y0, zone.y1) == pytest.approx((data.level - data.band, data.level + data.band))
    rule = next(s for s in fig.layout.shapes if s.line.dash == "dash")
    assert rule.y0 == data.level


def test_each_line_has_a_band_of_two_standard_errors() -> None:
    fig = xv.interactive.rejection_rates(PANEL, **ARGS)
    data = xv.data.rejection_rates(PANEL, **ARGS)
    ran = np.flatnonzero(data.ran)
    uppers = [t for t in fig.data if t.mode == "lines" and t.fill is None]
    np.testing.assert_allclose(uppers[0].y, data.rates[ran[0]] + 1.96 * data.errors[ran[0]])
    assert len([t for t in fig.data if t.fill == "tonexty"]) == len(ran)


def test_the_title_has_the_size_of_each_test_on_a_second_line() -> None:
    fig = xv.interactive.rejection_rates(PANEL, **ARGS)
    data = xv.data.rejection_rates(PANEL, **ARGS)
    first, second = fig.layout.title.text.split("<br>", 1)
    assert str(data.replications) in first
    assert all(str(data.tests[i]) in second for i in np.flatnonzero(data.ran))

"""The interactive figure ``time_effects``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_points_are_the_effect_of_each_period_with_its_interval() -> None:
    fig = xv.interactive.time_effects(PANEL, "growth")
    data = xv.data.time_effects(PANEL, "growth")
    (trace,) = fig.data
    np.testing.assert_allclose(trace.y, data.effect)
    known = np.isfinite(data.low)
    np.testing.assert_allclose(
        np.asarray(trace.error_y.array)[known], (data.high - data.effect)[known]
    )
    np.testing.assert_allclose(
        np.asarray(trace.error_y.arrayminus)[known], (data.effect - data.low)[known]
    )
    assert trace.error_y.symmetric is False


def test_a_period_without_an_interval_has_no_bar() -> None:
    fig = xv.interactive.time_effects(PANEL, "growth")
    data = xv.data.time_effects(PANEL, "growth")
    unknown = ~np.isfinite(data.low)
    assert np.all(np.asarray(fig.data[0].error_y.array)[unknown] == 0.0)


def test_zero_is_marked_and_the_note_gives_the_level_of_the_interval() -> None:
    fig = xv.interactive.time_effects(PANEL, "growth", level=0.9)
    assert [s.y0 for s in fig.layout.shapes] == [0.0]
    assert any("90" in a.text for a in fig.layout.annotations)
    assert fig.layout.xaxis.title.text == "year"


def test_a_level_that_is_not_a_probability_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.time_effects(PANEL, "growth", level=1.5)

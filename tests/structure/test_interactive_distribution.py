"""The interactive figure ``distribution``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_the_bars_are_the_histograms_of_the_between_and_the_within_values() -> None:
    fig = xv.interactive.distribution(PANEL, "growth", bins=12)
    data = xv.data.distribution(PANEL, "growth")
    between, within = fig.data
    for trace, sample in ((between, data.between), (within, data.within)):
        counts, edges = np.histogram(sample, bins=12)
        np.testing.assert_array_equal(trace.y, counts)
        np.testing.assert_allclose(trace.width, np.diff(edges))
        assert int(np.sum(trace.y)) == len(sample)  # nothing is lost


def test_the_number_of_bins_is_the_one_asked_for() -> None:
    assert len(xv.interactive.distribution(PANEL, "growth", bins=7).data[0].y) == 7
    assert len(xv.interactive.distribution(PANEL, "growth").data[0].y) == 30


def test_the_box_style_draws_the_two_samples_as_horizontal_boxes() -> None:
    fig = xv.interactive.distribution(PANEL, "growth", style="box")
    data = xv.data.distribution(PANEL, "growth")
    assert [t.type for t in fig.data] == ["box", "box"]
    assert all(t.orientation == "h" for t in fig.data)
    np.testing.assert_allclose(fig.data[0].x, data.between)
    np.testing.assert_allclose(fig.data[1].x, data.within)


def test_each_panel_is_titled_and_says_its_standard_deviation() -> None:
    fig = xv.interactive.distribution(PANEL, "growth")
    data = xv.data.distribution(PANEL, "growth")
    texts = [a.text for a in fig.layout.annotations]
    assert "Between: one point per unit (unit means)" in texts
    assert f"s.d. {data.sd_between:.3g}" in texts and f"s.d. {data.sd_within:.3g}" in texts
    assert fig.layout.xaxis.title.text == fig.layout.xaxis2.title.text == "growth"


def test_the_histograms_share_the_scale_of_the_variable_the_boxes_do_not_need_to() -> None:
    hist = xv.interactive.distribution(PANEL, "growth")
    assert hist.layout.xaxis2.matches == "x" or hist.layout.xaxis.matches == "x2"


def test_a_style_or_a_number_of_bins_that_does_not_exist_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.distribution(PANEL, "growth", style="violin")
    with pytest.raises(VizError):
        xv.interactive.distribution(PANEL, "growth", bins=0)

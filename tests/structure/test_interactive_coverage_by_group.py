"""The interactive figure ``coverage_by_group``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_line_per_group_with_the_units_observed_by_period() -> None:
    fig = xv.interactive.coverage_by_group(PANEL, by="region")
    data = xv.data.coverage_by_group(PANEL, by="region")
    assert [t.name for t in fig.data] == list(data.labels)
    for trace, row in zip(fig.data, data.observed, strict=True):
        np.testing.assert_array_equal(trace.y, row)


def test_the_size_of_each_group_is_a_dotted_line_in_its_colour() -> None:
    fig = xv.interactive.coverage_by_group(PANEL, by="region")
    data = xv.data.coverage_by_group(PANEL, by="region")
    assert sorted(s.y0 for s in fig.layout.shapes) == sorted(float(n) for n in data.n_units)
    assert {s.line.dash for s in fig.layout.shapes} == {"dot"}
    assert {s.line.color for s in fig.layout.shapes} == {t.line.color for t in fig.data}


def test_the_groups_are_named_at_the_end_of_their_line_and_the_axis_starts_at_zero() -> None:
    fig = xv.interactive.coverage_by_group(PANEL, by="region")
    assert {t.name for t in fig.data} <= {a.text for a in fig.layout.annotations}
    assert fig.layout.yaxis.rangemode == "tozero"
    assert fig.layout.title.text == "Units observed by region"


def test_a_variable_that_is_not_constant_within_the_units_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.coverage_by_group(PANEL, by="growth")

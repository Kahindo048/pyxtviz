"""The interactive figure ``equations_usable``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_the_three_curves_are_those_of_the_computation() -> None:
    fig = xv.interactive.equations_usable(PANEL, "growth")
    data = xv.data.equations_usable(PANEL, "growth")
    observed, fd, fod = fig.data
    np.testing.assert_array_equal(observed.y, data.observed)
    np.testing.assert_array_equal(fd.y, data.fd)
    np.testing.assert_array_equal(fod.y, data.fod)
    assert observed.fill == "tozeroy" and fod.line.dash == "dash" and fd.line.dash == "solid"


def test_the_curves_are_named_at_their_end_and_the_axis_starts_at_zero() -> None:
    fig = xv.interactive.equations_usable(PANEL, "growth")
    assert {t.name for t in fig.data} <= {a.text for a in fig.layout.annotations}
    assert fig.layout.yaxis.rangemode == "tozero"


def test_the_note_counts_the_units_that_have_an_equation_with_each_transformation() -> None:
    fig = xv.interactive.equations_usable(PANEL, "growth")
    data = xv.data.equations_usable(PANEL, "growth")
    assert any(
        str(data.n_units_fd) in a.text and str(data.n_units_fod) in a.text
        for a in fig.layout.annotations
    )


def test_more_lags_leave_fewer_equations() -> None:
    one = xv.interactive.equations_usable(PANEL, "growth", lags=1)
    three = xv.interactive.equations_usable(PANEL, "growth", lags=3)
    assert np.sum(three.data[1].y) <= np.sum(one.data[1].y)

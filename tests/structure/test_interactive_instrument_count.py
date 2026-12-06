"""The interactive figure ``instrument_count``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_are_two_curves_the_collapsed_and_the_uncollapsed_count() -> None:
    fig = xv.interactive.instrument_count(PANEL, "growth")
    data = xv.data.instrument_count(PANEL, "growth")
    full, collapsed = fig.data
    np.testing.assert_allclose(full.x, data.limits)
    np.testing.assert_allclose(full.y, data.uncollapsed)
    np.testing.assert_allclose(collapsed.y, data.collapsed)
    assert collapsed.line.dash == "dash" and full.name != collapsed.name


def test_the_number_of_units_is_the_dashed_rule_of_thumb() -> None:
    fig = xv.interactive.instrument_count(PANEL, "growth")
    data = xv.data.instrument_count(PANEL, "growth")
    (rule,) = fig.layout.shapes
    assert rule.y0 == rule.y1 == data.n_units_usable and rule.line.dash == "dash"
    assert fig.layout.yaxis.range[0] == 0


def test_the_title_has_a_second_line_when_the_count_passes_the_units() -> None:
    fig = xv.interactive.instrument_count(PANEL, "growth")
    data = xv.data.instrument_count(PANEL, "growth")
    assert str(data.n_units_usable) in fig.layout.title.text
    assert ("<br>" in fig.layout.title.text) == (data.first_limit_above_units is not None)


def test_the_curves_are_named_at_their_end() -> None:
    fig = xv.interactive.instrument_count(PANEL, "growth")
    texts = [a.text for a in fig.layout.annotations]
    assert fig.data[0].name in texts and fig.data[1].name in texts

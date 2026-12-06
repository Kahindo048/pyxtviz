"""The computation behind ``convergence``: by hand, and against numpy."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.convergence import MIN_SPAN, MIN_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Six units over 5 periods; the poorer the start, the faster the growth."""
    rows = []
    for unit, initial in enumerate((1.0, 2.0, 3.0, 4.0, 5.0, 6.0)):
        rate = 0.2 - 0.05 * initial
        rows += [(unit, t, float(np.exp(initial + rate * t))) for t in range(5)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.convergence(PANEL, "output").variable == "output"
    assert "convergence" in data.computation_names()


def test_the_slope_of_a_relation_written_by_hand_is_recovered() -> None:
    result = data.convergence(hand_panel(), "x")
    np.testing.assert_allclose(result.initial, [1, 2, 3, 4, 5, 6])
    np.testing.assert_allclose(result.growth, [0.2 - 0.05 * v for v in (1, 2, 3, 4, 5, 6)])
    assert result.beta == pytest.approx(-0.05) and result.intercept == pytest.approx(0.2)
    assert result.r_squared == pytest.approx(1.0) and result.converges
    assert result.span.tolist() == [4] * 6 and result.n_units == result.n_total == 6


def test_the_points_and_the_line_are_those_of_numpy() -> None:
    result = data.convergence(PANEL, "output")
    frame = PANEL.frame.sort_values(["country", "year"])
    grouped = frame.groupby("country")["output"]
    first, last = np.log(grouped.first()), np.log(grouped.last())
    span = frame.groupby("country")["year"].agg(lambda s: s.iloc[-1] - s.iloc[0])
    expected_growth = ((last - first) / span).loc[result.labels].to_numpy()
    np.testing.assert_allclose(result.growth, expected_growth)
    np.testing.assert_allclose(result.initial, first.loc[result.labels].to_numpy())
    slope, intercept = np.polyfit(result.initial, result.growth, 1)
    assert result.beta == pytest.approx(slope) and result.intercept == pytest.approx(intercept)
    assert result.std_error > 0 and 0 <= result.r_squared <= 1


def test_a_unit_observed_over_too_few_periods_is_left_out() -> None:
    rows = [(u, t, 1.0 + t) for u in range(1, 8) for t in range(1, 5)]
    rows += [(99, 1, 5.0), (99, 2, 6.0)]  # a span of 1 < MIN_SPAN
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    result = data.convergence(panel, "x")
    assert result.n_units == 7 and result.n_total == 8 and 99 not in result.labels.tolist()
    assert MIN_SPAN == 2 and MIN_UNITS == 5


def test_a_time_window_measures_the_growth_over_it() -> None:
    narrow = data.convergence(PANEL, "output", time=(2003, 2008))
    assert narrow.span.max() <= 5
    assert not np.allclose(narrow.initial[:3], data.convergence(PANEL, "output").initial[:3])


def test_the_frame_has_a_row_per_unit() -> None:
    frame = data.convergence(hand_panel(), "x").to_frame()
    assert frame.columns.tolist() == ["initial", "growth", "span"] and len(frame) == 6


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="that are not positive"):
        data.convergence(PANEL, "growth")
    with pytest.raises(VizError, match="qui ne sont pas positives"):
        data.convergence(PANEL, "growth", lang="fr")
    few = xt.xtset(
        pd.DataFrame({"id": [1, 1, 1, 2, 2, 2], "t": [1, 2, 3] * 2, "x": [1.0, 2, 3, 2, 3, 4]}),
        "id",
        "t",
    )
    with pytest.raises(VizError, match=r"only 2 unit\(s\) of 'x' are observed over 2 periods"):
        data.convergence(few, "x")

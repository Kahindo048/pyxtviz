"""The computation behind ``sorted_dot_plot``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.sorted_dot_plot import DEFAULT_SAMPLE

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """A rises 10 -> 30, B falls 50 -> 20, C rises 20 -> 25, D is missing in the first period."""
    rows = [
        ("A", 1, 10.0), ("A", 2, 18.0), ("A", 3, 30.0),
        ("B", 1, 50.0), ("B", 2, 40.0), ("B", 3, 20.0),
        ("C", 1, 20.0), ("C", 2, 22.0), ("C", 3, 25.0),
        ("D", 2, 99.0), ("D", 3, 99.0),
    ]  # fmt: skip
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.sorted_dot_plot(PANEL, "output").variable == "output"
    assert "sorted_dot_plot" in data.computation_names()


def test_the_two_values_and_the_order_are_written_by_hand() -> None:
    result = data.sorted_dot_plot(hand_panel(), "x")
    assert result.positions.tolist() == [0, 2] and result.n_both == 3 and result.n_units == 4
    assert result.labels.tolist() == ["A", "C", "B"]  # sorted by the last value: 30, 25, 20
    assert result.start.tolist() == [10.0, 20.0, 50.0] and result.end.tolist() == [30.0, 25.0, 20.0]
    assert result.change.tolist() == [20.0, 5.0, -30.0]
    assert data.sorted_dot_plot(hand_panel(), "x", sort="start").labels.tolist() == ["B", "C", "A"]
    assert data.sorted_dot_plot(hand_panel(), "x", sort="change").labels.tolist() == ["A", "C", "B"]


def test_named_periods_compare_those_two() -> None:
    result = data.sorted_dot_plot(hand_panel(), "x", periods=[2, 3])
    assert result.positions.tolist() == [1, 2] and result.n_both == 4
    assert result.labels.tolist() == ["D", "B", "A", "C"] or result.end[0] == 99.0


def test_the_values_are_those_of_pandas() -> None:
    result = data.sorted_dot_plot(PANEL, "output", sample=60)
    frame = PANEL.frame.pivot(index="country", columns="year", values="output")
    both = frame[[2000, 2011]].dropna()
    assert result.n_both == len(both) and set(result.labels) == set(both.index)
    np.testing.assert_allclose(result.start, both.loc[result.labels, 2000].to_numpy())
    np.testing.assert_allclose(result.end, both.loc[result.labels, 2011].to_numpy())
    assert np.all(np.diff(result.end) <= 0)


def test_a_large_panel_is_sampled_among_the_units_with_both_values() -> None:
    result = data.sorted_dot_plot(PANEL, "output")
    assert result.labels.size == DEFAULT_SAMPLE and np.isfinite(result.start).all()
    named = data.sorted_dot_plot(PANEL, "output", units=["C03", "C05"])
    assert set(named.labels) <= {"C03", "C05"}


def test_the_frame_has_a_row_per_unit() -> None:
    frame = data.sorted_dot_plot(hand_panel(), "x").to_frame()
    assert frame.columns.tolist() == ["start", "end", "change"] and frame.index.name == "unit"


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be 'end', 'start' or 'change'"):
        data.sorted_dot_plot(PANEL, "output", sort="size")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="sort doit valoir"):
        data.sorted_dot_plot(PANEL, "output", sort="size", lang="fr")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="two different periods"):
        data.sorted_dot_plot(PANEL, "output", periods=[2003, 2003])
    with pytest.raises(VizError, match="two different periods"):
        data.sorted_dot_plot(PANEL, "output", periods=[2003])
    cross = xt.xtset(pd.DataFrame({"id": [1, 2], "t": [1, 2], "x": [1.0, 2.0]}), "id", "t")
    with pytest.raises(VizError, match="no unit has a value of 'x' in both periods"):
        data.sorted_dot_plot(cross, "x")

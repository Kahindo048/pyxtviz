"""The computation behind ``boxplot_by_unit``: by hand, and against ``boxplot_stats``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.cbook import boxplot_stats

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

NAN = np.nan


def hand_boxes() -> xt.PanelData:
    """A: 1..5 and an outlier (30); B: 10, 12, 14, 16; C: no value at all; D: the single value 2."""
    rows = (
        [("A", t, float(t)) for t in range(1, 6)]
        + [("A", 6, 30.0)]
        + [("B", t, 10.0 + 2 * (t - 1)) for t in range(1, 5)]
        + [("C", 1, NAN), ("C", 2, NAN)]
        + [("D", 1, 2.0)]
    )
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.boxplot_by_unit(hand_boxes(), "x").variable == "x"
    assert "boxplot_by_unit" in data.computation_names()


def test_the_numbers_of_each_unit_are_computed_by_hand() -> None:
    result = data.boxplot_by_unit(hand_boxes(), "x")
    # C has no value and is left out; B (median 13) comes before A (median 3.5) and D (2)
    assert result.labels.tolist() == ["B", "A", "D"] and result.n_obs.tolist() == [4, 6, 1]
    assert result.median.tolist() == [13.0, 3.5, 2.0]
    assert result.q1.tolist() == [11.5, 2.25, 2.0] and result.q3.tolist() == [14.5, 4.75, 2.0]
    # A: q3 is 4 + 0.75 * (5 - 4) = 4.75, iqr 2.5, the whiskers reach 8.5 at most: 30 is an outlier
    assert result.whisker_high.tolist() == [16.0, 5.0, 2.0] and result.whisker_low[1] == 1.0
    assert result.outlier_row.tolist() == [1] and result.outlier_value.tolist() == [30.0]
    assert result.pooled_median == 5.0  # the median of the 11 values: 1 2 2 3 4 5 10 12 14 16 30


def test_the_numbers_are_those_of_matplotlib_boxplot_stats() -> None:
    panel = synthetic_panel(18, 14, drop=0.1, seed=6)
    result = data.boxplot_by_unit(panel, "growth", sample=18)
    frame = panel.frame
    for row, unit in enumerate(result.labels):
        values = frame.loc[frame["country"] == unit, "growth"].to_numpy()
        (stats,) = boxplot_stats(values, whis=1.5)
        assert result.q1[row] == pytest.approx(stats["q1"])
        assert result.median[row] == pytest.approx(stats["med"])
        assert result.q3[row] == pytest.approx(stats["q3"])
        assert result.whisker_low[row] == pytest.approx(stats["whislo"])
        assert result.whisker_high[row] == pytest.approx(stats["whishi"])
        mine = np.sort(result.outlier_value[result.outlier_row == row])
        np.testing.assert_allclose(mine, np.sort(stats["fliers"]))


def test_the_units_come_from_the_usual_selection_options() -> None:
    panel = synthetic_panel(50, 8, seed=2)
    assert data.boxplot_by_unit(panel, "growth").order.size == 30  # the default sample
    chosen = data.boxplot_by_unit(panel, "growth", units=["C03", "C10"])
    assert sorted(chosen.labels.tolist()) == ["C03", "C10"]
    named = data.boxplot_by_unit(panel, "growth", sample=5, highlight=["C07"])
    assert "C07" in named.labels.tolist() and named.selection.highlight.size == 1
    same = data.boxplot_by_unit(panel, "growth", sample=5, seed=3)
    again = data.boxplot_by_unit(panel, "growth", sample=5, seed=3)
    assert same.labels.tolist() == again.labels.tolist()
    top = data.boxplot_by_unit(panel, "growth", units="top", sample=4)
    assert top.selection.strategy == "top" and top.order.size == 4


def test_the_time_window_restricts_the_values() -> None:
    result = data.boxplot_by_unit(hand_boxes(), "x", time=(1, 2))
    # B (10, 12: median 11), D (2) and A (1, 2: median 1.5); C has no value anyway
    assert result.labels.tolist() == ["B", "D", "A"] and result.n_obs.tolist() == [2, 1, 2]
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.boxplot_by_unit(hand_boxes(), "x", time=(2010, 2012))


def test_a_variable_with_no_value_is_refused() -> None:
    frame = pd.DataFrame({"id": [1, 2], "t": [1, 1], "x": [NAN, NAN], "y": [1.0, 2.0]})
    with pytest.raises(VizError, match="no observed value"):
        data.boxplot_by_unit(xt.xtset(frame, "id", "t"), "x")


def test_the_table_and_the_frozen_result() -> None:
    result = data.boxplot_by_unit(hand_boxes(), "x")
    frame = result.to_frame()
    assert frame.index.tolist() == ["B", "A", "D"] and frame["n_outliers"].tolist() == [0, 1, 0]
    assert list(frame.columns) == [
        "n_obs",
        "q1",
        "median",
        "q3",
        "whisker_low",
        "whisker_high",
        "n_outliers",
    ]
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]

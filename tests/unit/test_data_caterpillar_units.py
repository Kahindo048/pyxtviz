"""The computation behind ``caterpillar_units``: against pandas and ``scipy.stats.t``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.stats import t as student

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.caterpillar_units import DEFAULT_SAMPLE

NAN = np.nan
PANEL = synthetic_panel(30, 10, drop=0.1, seed=4)


def hand_panel() -> xt.PanelData:
    """A: 1, 2, 3; B: 10, 12; C: 7 alone; D: no value."""
    rows = (
        [("A", t, float(t)) for t in (1, 2, 3)]
        + [("B", 1, 10.0), ("B", 2, 12.0)]
        + [("C", 1, 7.0)]
        + [("D", 1, NAN)]
    )
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.caterpillar_units(hand_panel(), "x").variable == "x"
    assert "caterpillar_units" in data.computation_names()


def test_the_means_intervals_and_order_are_computed_by_hand() -> None:
    result = data.caterpillar_units(hand_panel(), "x")
    assert result.labels.tolist() == ["B", "C", "A"]  # D has no value; means 11, 7, 2
    assert result.mean.tolist() == [11.0, 7.0, 2.0] and result.n_obs.tolist() == [2, 1, 3]
    assert result.se[0] == pytest.approx(1.0)  # sd sqrt(2), over sqrt(2)
    assert result.se[2] == pytest.approx(1 / np.sqrt(3))  # sd 1, over sqrt(3)
    assert np.isnan(result.se[1]) and np.isnan(result.low[1]) and np.isnan(result.high[1])
    half = student.ppf(0.975, 2) * result.se[2]  # n - 1 = 2 degrees of freedom
    assert (result.low[2], result.high[2]) == pytest.approx((2 - half, 2 + half))
    assert result.overall_mean == pytest.approx((11 + 7 + 2) / 3)


def test_the_numbers_are_those_of_pandas_unit_by_unit() -> None:
    result = data.caterpillar_units(PANEL, "growth", sample=30)
    grouped = PANEL.frame.groupby("country")["growth"]
    for row, unit in enumerate(result.labels):
        values = grouped.get_group(unit)
        assert result.mean[row] == pytest.approx(values.mean())
        assert result.se[row] == pytest.approx(values.sem())
        half = student.ppf(0.975, len(values) - 1) * values.sem()
        assert result.high[row] - result.mean[row] == pytest.approx(half)
        assert result.n_obs[row] == len(values)
    assert list(result.mean) == sorted(result.mean, reverse=True)


def test_a_lower_level_makes_narrower_intervals() -> None:
    wide = data.caterpillar_units(PANEL, "growth", sample=30)
    narrow = data.caterpillar_units(PANEL, "growth", sample=30, level=0.5)
    assert (narrow.high - narrow.low < wide.high - wide.low).all() and narrow.level == 0.5


@pytest.mark.parametrize("level", [0.0, 1.0, 1.5, -0.2, "0.9", None, True])
def test_the_level_must_be_strictly_between_zero_and_one(level: object) -> None:
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        data.caterpillar_units(PANEL, "growth", level=level)  # type: ignore[arg-type]


def test_the_units_come_from_the_usual_selection_options_and_the_whole_panel_gives_the_mean() -> (
    None
):
    assert DEFAULT_SAMPLE == 100
    named = data.caterpillar_units(PANEL, "growth", sample=4, highlight=["C07"])
    assert "C07" in named.labels.tolist() and named.selection.highlight.size == 1
    assert named.overall_mean == pytest.approx(
        PANEL.frame.groupby("country")["growth"].mean().mean()
    )
    chosen = data.caterpillar_units(PANEL, "growth", units=["C02", "C09"])
    assert sorted(chosen.labels.tolist()) == ["C02", "C09"]


def test_the_time_window_restricts_the_values_and_nothing_to_draw_is_refused() -> None:
    result = data.caterpillar_units(PANEL, "growth", time=(2002, 2004), sample=30)
    assert result.n_obs.max() <= 3
    frame = pd.DataFrame({"id": [1, 2], "t": [1, 1], "x": [NAN, NAN]})
    with pytest.raises(VizError, match="no observed value"):
        data.caterpillar_units(xt.xtset(frame, "id", "t"), "x")


def test_the_table_and_the_frozen_result() -> None:
    result = data.caterpillar_units(hand_panel(), "x")
    frame = result.to_frame()
    assert frame.index.tolist() == ["B", "C", "A"]
    assert list(frame.columns) == ["n_obs", "mean", "se", "low", "high"]
    with pytest.raises(AttributeError):
        result.level = 0.9  # type: ignore[misc]

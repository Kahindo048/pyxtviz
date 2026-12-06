"""The computation behind ``unit_card``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Unit A: x in periods 1, 2, 4, 5 (a hole at 3), y missing in 2; B and C are complete."""
    nan = np.nan
    rows = [("A", 1, 1.0, 10.0), ("A", 2, 2.0, nan), ("A", 4, 4.0, 40.0), ("A", 5, 5.0, 50.0)]
    rows += [("B", t, 3.0, 1.0) for t in range(1, 6)]
    rows += [("C", t, 4.0 + t, 2.0) for t in range(1, 6)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.unit_card(PANEL, "growth", unit="C03").unit == "C03"
    assert "unit_card" in data.computation_names()


def test_the_trajectory_the_mean_and_the_place_are_written_by_hand() -> None:
    result = data.unit_card(hand_panel(), "x", unit="A")
    assert result.positions.tolist() == [0, 1, 3, 4] and result.values.tolist() == [1, 2, 4, 5]
    assert result.mean == pytest.approx(3.0)  # (1 + 2 + 4 + 5) / 4
    # the means of the units are 3 (A), 3 (B) and 7 (C): A ties with B, C is above
    assert result.percentile == pytest.approx((0 + 0.5 * 2) / 3)
    assert result.n_units == 3 and result.n_rows == 4 and result.span == 5


def test_the_gaps_count_the_periods_of_the_span_without_a_value_for_each_variable() -> None:
    result = data.unit_card(hand_panel(), "x", unit="A")
    assert result.missing_names == ("x", "y")
    assert result.missing_count.tolist() == [1, 2]  # x: period 3; y: periods 2 and 3
    assert (
        result.missing_share.tolist() == [0.2, 0.4] and result.to_frame().loc["y", "missing"] == 2
    )


def test_the_quartiles_are_those_of_all_the_units_in_each_period() -> None:
    result = data.unit_card(hand_panel(), "x", unit="A")
    assert result.band_positions.tolist() == [0, 1, 2, 3, 4]
    assert result.median.tolist() == [3.0, 3.0, 5.0, 4.0, 5.0]  # period 1: 1 3 5; 2: 2 3 6; ...
    frame = PANEL.frame
    full = data.unit_card(PANEL, "growth", unit="C03")
    by_year = frame.groupby("year")["growth"]
    np.testing.assert_allclose(full.q1, by_year.quantile(0.25).to_numpy())
    np.testing.assert_allclose(full.q3, by_year.quantile(0.75).to_numpy())


def test_the_histogram_counts_the_means_of_all_the_units_and_the_percentile_is_pandas() -> None:
    result = data.unit_card(PANEL, "growth", unit="C03")
    means = PANEL.frame.groupby("country")["growth"].mean()
    assert int(result.counts.sum()) == 60 == result.n_units
    assert result.edges[0] == pytest.approx(means.min()) and result.edges[-1] == pytest.approx(
        means.max()
    )
    assert result.mean == pytest.approx(means["C03"])
    below, tied = (means < means["C03"]).sum(), (means == means["C03"]).sum()  # tied: itself
    assert result.percentile == pytest.approx((below + 0.5 * tied) / 60)


def test_a_time_window_limits_the_unit_and_the_span() -> None:
    result = data.unit_card(hand_panel(), "x", unit="A", time=(1, 2))
    assert (
        result.positions.tolist() == [0, 1]
        and result.span == 2
        and result.missing_count.tolist() == [0, 1]
    )


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="the option 'unit' is required"):
        data.unit_card(PANEL, "growth")
    with pytest.raises(VizError, match="l'option 'unit' est obligatoire"):
        data.unit_card(PANEL, "growth", lang="fr")
    with pytest.raises(VizError, match="unit='Z99' is not a unit of the panel"):
        data.unit_card(PANEL, "growth", unit="Z99")
    with pytest.raises(VizError, match="no value of 'y' in the window"):
        data.unit_card(hand_panel(), "y", unit="A", time=(2, 2))

"""The computation behind ``slope_by_unit``: by hand, and against numpy."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.slope_by_unit import BINS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Six units over 5 periods, unit i has y = i * x exactly (slopes 1 to 6)."""
    rows = [(u, t, float(t), float(u * t)) for u in range(1, 7) for t in range(1, 6)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.slope_by_unit(PANEL, "income", "growth").x_name == "income"
    assert "slope_by_unit" in data.computation_names()


def test_the_slopes_are_those_written_by_hand() -> None:
    result = data.slope_by_unit(hand_panel(), "x", "y")
    assert result.slopes.tolist() == pytest.approx([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    assert result.n_units == 6 and result.n_total == 6 and result.median == pytest.approx(3.5)
    assert result.share_positive == 1.0 and result.labels.tolist() == [1, 2, 3, 4, 5, 6]
    # within slope: the same x deviations in every unit, y deviations i times larger: mean slope
    assert result.within == pytest.approx(3.5) and result.pooled == pytest.approx(3.5)


def test_the_slopes_are_those_of_a_fit_unit_by_unit() -> None:
    result = data.slope_by_unit(PANEL, "income", "growth")
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    for unit, label in zip(result.slopes[:5], result.labels[:5], strict=True):
        rows = frame[frame["country"] == label]
        assert unit == pytest.approx(np.polyfit(rows["income"], rows["growth"], 1)[0])
    pooled = np.polyfit(frame["income"], frame["growth"], 1)[0]
    assert result.pooled == pytest.approx(pooled)
    dx = frame["income"] - frame.groupby("country")["income"].transform("mean")
    dy = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    assert result.within == pytest.approx(np.polyfit(dx, dy, 1)[0])


def test_the_histogram_counts_the_slopes_between_the_first_and_the_last_percentile() -> None:
    result = data.slope_by_unit(PANEL, "income", "growth")
    assert result.counts.size == BINS and result.edges.size == BINS + 1
    low, high = np.percentile(result.slopes, [1, 99])
    assert result.edges[0] == pytest.approx(low) and result.edges[-1] == pytest.approx(high)
    assert int(result.counts.sum()) + result.n_below + result.n_above == result.n_units
    assert result.n_below == int((result.slopes < low).sum())


def test_a_time_window_fits_the_rows_of_those_periods() -> None:
    narrow = data.slope_by_unit(PANEL, "income", "growth", time=(2000, 2006))
    assert narrow.n_units <= 60 and not np.allclose(
        narrow.slopes[:3], data.slope_by_unit(PANEL, "income", "growth").slopes[:3]
    )


def test_the_frame_has_a_slope_per_unit() -> None:
    frame = data.slope_by_unit(hand_panel(), "x", "y").to_frame()
    assert frame.index.name == "unit" and frame["slope"].tolist() == pytest.approx(
        [1, 2, 3, 4, 5, 6]
    )


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    few = xt.xtset(
        pd.DataFrame(
            {
                "id": [1, 1, 1, 2, 2, 2],
                "t": [1, 2, 3, 1, 2, 3],
                "x": [1.0, 2, 3, 3, 2, 1],
                "y": [1.0, 2, 4, 5, 3, 1],
            }
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match=r"only 0 unit\(s\) have 4 rows"):
        data.slope_by_unit(few, "x", "y")
    with pytest.raises(VizError, match=r"seule\(s\) 0 unité\(s\)"):
        data.slope_by_unit(few, "x", "y", lang="fr")

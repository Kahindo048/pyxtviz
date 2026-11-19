"""The computation behind ``influence_units``: by hand, and against a brute-force loop."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(30, 8, drop=0.1, seed=3)


def small() -> xt.PanelData:
    frame = pd.DataFrame(
        {
            "id": [1, 1, 2, 2, 3, 3],
            "t": [1, 2, 1, 2, 1, 2],
            "y": [1.0, 2.0, 3.0, 4.0, 11.0, 12.0],
            "x": [0.0, 1.0, 0.0, 2.0, 5.0, 6.0],
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.influence_units(PANEL, "growth").names == ("growth",)
    assert "influence_units" in data.computation_names()


def test_the_mean_without_each_unit_is_written_by_hand() -> None:
    result = data.influence_units(small(), "y")
    assert result.full == pytest.approx(33 / 6)
    np.testing.assert_allclose(result.without, [30 / 4, 26 / 4, 10 / 4])
    assert result.labels.tolist() == [1, 2, 3]
    assert result.rows.tolist() == [2, 2, 2] and result.n_units == 3
    assert result.most_influential == 2
    assert result.n_reversing == 0


def test_the_slope_without_each_unit_is_written_by_hand() -> None:
    result = data.influence_units(small(), x="x", y="y", statistic="slope")
    xs, ys = np.array([0, 1, 0, 2, 5, 6.0]), np.array([1, 2, 3, 4, 11, 12.0])
    assert result.full == pytest.approx(np.polyfit(xs, ys, 1)[0])
    keep = np.array([False, False, True, True, True, True])  # unit 1 left out
    assert result.without[0] == pytest.approx(np.polyfit(xs[keep], ys[keep], 1)[0])


def test_each_statistic_is_the_one_of_a_loop_that_leaves_the_unit_out() -> None:
    frame = PANEL.frame
    for statistic in ("mean", "sd", "corr", "slope", "within_slope"):
        if statistic in ("mean", "sd"):
            result = data.influence_units(PANEL, "growth", statistic=statistic)
            columns = ["growth"]
        else:
            result = data.influence_units(PANEL, x="income", y="growth", statistic=statistic)
            columns = ["income", "growth"]
        rows = frame.dropna(subset=columns)
        for position in (0, 7, result.n_units - 1):
            label = result.labels[position]
            rest = rows[rows["country"] != label]
            assert result.without[position] == pytest.approx(
                _reference(rest, statistic), rel=1e-8
            ), (statistic, label)
        assert result.full == pytest.approx(_reference(rows, statistic), rel=1e-8), statistic


def _reference(rows: pd.DataFrame, statistic: str) -> float:
    if statistic == "mean":
        return float(rows["growth"].mean())
    if statistic == "sd":
        return float(rows["growth"].std(ddof=1))
    if statistic == "corr":
        return float(np.corrcoef(rows["income"], rows["growth"])[0, 1])
    if statistic == "slope":
        return float(np.polyfit(rows["income"], rows["growth"], 1)[0])
    within = rows[["income", "growth"]] - rows.groupby("country")[["income", "growth"]].transform(
        "mean"
    )
    return float(np.sum(within["income"] * within["growth"]) / np.sum(within["income"] ** 2))


def test_a_unit_that_flips_the_sign_is_counted_and_the_frame_has_the_shifts() -> None:
    frame = pd.DataFrame(
        {
            "id": np.repeat([1, 2, 3, 4], 3),
            "t": np.tile([1, 2, 3], 4),
            "y": [-1.0] * 9 + [10.0, 10.0, 10.0],
        }
    )
    result = data.influence_units(xt.xtset(frame, "id", "t"), "y")
    assert result.full == pytest.approx(21 / 12)  # positive only because of unit 4
    assert result.n_reversing == 1 and result.most_influential == 3
    assert result.without[3] == pytest.approx(-1.0)
    table = result.to_frame()
    assert table.index.name == "unit" and list(table.columns) == ["rows", "without", "shift"]
    assert table["shift"].iloc[3] == pytest.approx(-1.0 - 21 / 12)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="statistic must be"):
        data.influence_units(PANEL, "growth", statistic="median")
    with pytest.raises(VizError, match="statistic doit"):
        data.influence_units(PANEL, "growth", statistic="median", lang="fr")
    with pytest.raises(VizError, match="takes variable"):
        data.influence_units(PANEL, x="income", y="growth", statistic="mean")
    with pytest.raises(VizError, match="takes x and y"):
        data.influence_units(PANEL, "growth", statistic="slope")
    two = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "y": [1.0, 2.0, 3.0, 4.0]})
    with pytest.raises(VizError, match="at least 3 units"):
        data.influence_units(xt.xtset(two, "id", "t"), "y")

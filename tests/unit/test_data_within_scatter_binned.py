"""The computation behind ``within_scatter_binned``: against numpy and pandas, and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.within_scatter_binned import BINS, MIN_PER_BIN

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def deviations(panel: xt.PanelData, x: str, y: str) -> tuple[np.ndarray, np.ndarray]:
    frame = panel.frame.dropna(subset=[x, y])
    frame = frame[frame.groupby("country")[x].transform("size") >= 2]
    return (
        (frame[x] - frame.groupby("country")[x].transform("mean")).to_numpy(),
        (frame[y] - frame.groupby("country")[y].transform("mean")).to_numpy(),
    )


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.within_scatter_binned(PANEL, "income", "growth").x_name == "income"
    assert "within_scatter_binned" in data.computation_names()


def test_the_line_and_the_correlation_are_those_of_the_deviations() -> None:
    result = data.within_scatter_binned(PANEL, "income", "growth")
    dx, dy = deviations(PANEL, "income", "growth")
    slope, intercept = np.polyfit(dx, dy, 1)
    assert result.slope == pytest.approx(slope) and result.intercept == pytest.approx(
        intercept, abs=1e-9
    )
    assert result.correlation == pytest.approx(np.corrcoef(dx, dy)[0, 1])
    assert result.n_obs == dx.size and result.n_units == 60


def test_the_groups_have_the_same_number_of_rows_and_follow_the_order_of_x() -> None:
    result = data.within_scatter_binned(PANEL, "income", "growth")
    assert result.n.size == BINS and int(result.n.sum()) == result.n_obs
    assert result.n.max() - result.n.min() <= 1
    assert np.all(np.diff(result.x) > 0)
    dx, dy = deviations(PANEL, "income", "growth")
    order = np.argsort(dx, kind="stable")
    sizes = np.cumsum(result.n)
    first = order[: sizes[0]]
    assert result.x[0] == pytest.approx(dx[first].mean()) and result.y[0] == pytest.approx(
        dy[first].mean()
    )
    assert result.y_se[0] == pytest.approx(dy[first].std(ddof=1) / np.sqrt(first.size))


def test_the_means_of_the_groups_average_back_to_zero() -> None:
    result = data.within_scatter_binned(PANEL, "income", "growth")
    assert np.average(result.x, weights=result.n) == pytest.approx(0.0, abs=1e-12)
    assert np.average(result.y, weights=result.n) == pytest.approx(0.0, abs=1e-12)


def test_few_rows_give_fewer_groups_and_units_seen_once_are_left_out() -> None:
    rows = [(u, t, float(t + u), float(2 * t)) for u in range(1, 4) for t in range(1, 6)]
    rows.append((9, 1, 5.0, 5.0))  # seen once: no deviation
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")
    result = data.within_scatter_binned(panel, "x", "y", bins=20)
    assert result.n_obs == 15 and result.n.size == 15 // MIN_PER_BIN and result.n_units == 3
    assert result.slope == pytest.approx(2.0)  # x = t + u and y = 2t: within, dy = 2 dx
    assert result.correlation == pytest.approx(1.0)


def test_a_time_window_keeps_the_rows_of_those_periods() -> None:
    result = data.within_scatter_binned(PANEL, "income", "growth", time=(2002, 2008))
    assert 0 < result.n_obs < len(PANEL.frame)


def test_the_frame_has_a_row_per_group() -> None:
    frame = data.within_scatter_binned(PANEL, "income", "growth", bins=10).to_frame()
    assert frame.columns.tolist() == ["x", "y", "y_se", "n"] and len(frame) == 10


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of groups from 2 to 200"):
        data.within_scatter_binned(PANEL, "income", "growth", bins=1)
    with pytest.raises(VizError, match="donnez un nombre entier de groupes"):
        data.within_scatter_binned(PANEL, "income", "growth", bins=500, lang="fr")
    tiny = xt.xtset(
        pd.DataFrame(
            {"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "x": [1.0, 2, 3, 5], "y": [1.0, 3, 2, 2]}
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="only 4 rows of 'x' and 'y' belong to a unit seen twice"):
        data.within_scatter_binned(tiny, "x", "y")

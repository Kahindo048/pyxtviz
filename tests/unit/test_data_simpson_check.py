"""The computation behind ``simpson_check``: by hand, and against numpy."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.simpson_check import DEFAULT_SAMPLE

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def paradox_panel() -> xt.PanelData:
    """Five units over 4 periods: inside a unit y falls as x grows, across units it grows."""
    rows = [(k, t, 10.0 * k + t, 10.0 * k - t) for k in range(1, 6) for t in range(1, 5)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.simpson_check(PANEL, "income", "growth").x_name == "income"
    assert "simpson_check" in data.computation_names()


def test_a_reversal_written_by_hand_is_found() -> None:
    result = data.simpson_check(paradox_panel(), "x", "y")
    assert result.within.slope == pytest.approx(-1.0)  # inside a unit, y = c - x
    assert result.between.slope == pytest.approx(1.0)  # the unit means lie on y = x - 5
    assert result.pooled.slope > 0 and result.verdict == "reversal"
    assert (result.pooled.n, result.between.n, result.within.n) == (20, 5, 20)
    assert result.n_obs == 20 and result.n_units == 5


def test_the_slopes_are_those_of_numpy() -> None:
    result = data.simpson_check(PANEL, "income", "growth")
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    assert result.pooled.slope == pytest.approx(np.polyfit(frame["income"], frame["growth"], 1)[0])
    means = frame.groupby("country")[["income", "growth"]].mean()
    assert result.between.slope == pytest.approx(np.polyfit(means["income"], means["growth"], 1)[0])
    dx = frame["income"] - frame.groupby("country")["income"].transform("mean")
    dy = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    assert result.within.slope == pytest.approx(np.polyfit(dx, dy, 1)[0])
    assert result.verdict == "same_sign"


def test_the_standard_errors_are_the_ordinary_ones_with_the_degrees_of_freedom_of_each_fit() -> (
    None
):
    result = data.simpson_check(PANEL, "income", "growth")
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    x, y = frame["income"].to_numpy(), frame["growth"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - intercept - slope * x
    expected = np.sqrt(np.sum(resid**2) / (x.size - 2) / np.sum((x - x.mean()) ** 2))
    assert result.pooled.std_error == pytest.approx(expected)
    dx = x - frame.groupby("country")["income"].transform("mean").to_numpy()
    dy = y - frame.groupby("country")["growth"].transform("mean").to_numpy()
    s2 = np.sum((dy - result.within.slope * dx) ** 2) / (x.size - 60 - 1)
    assert result.within.std_error == pytest.approx(np.sqrt(s2 / np.sum(dx**2)))
    low, high = result.within.interval()
    assert low < result.within.slope < high


def test_the_units_drawn_are_a_sample_with_their_own_lines() -> None:
    result = data.simpson_check(PANEL, "income", "growth")
    assert result.selection.n_shown == DEFAULT_SAMPLE and len(result.points_x) == DEFAULT_SAMPLE
    label = result.selection.labels[0]
    rows = PANEL.frame[PANEL.frame["country"] == label].dropna(subset=["income", "growth"])
    assert result.unit_slope[0] == pytest.approx(np.polyfit(rows["income"], rows["growth"], 1)[0])
    named = data.simpson_check(PANEL, "income", "growth", units=["C03", "C17"])
    assert named.selection.labels.tolist() == ["C03", "C17"] and len(named.points_x) == 2


def test_the_frame_has_a_row_per_slope() -> None:
    frame = data.simpson_check(PANEL, "income", "growth").to_frame()
    assert frame.index.tolist() == ["pooled", "between", "within"]
    assert (frame["low"] < frame["slope"]).all() and (frame["slope"] < frame["high"]).all()


def test_a_time_window_uses_the_rows_of_those_periods() -> None:
    narrow = data.simpson_check(PANEL, "income", "growth", time=(2000, 2005))
    assert narrow.n_obs < data.simpson_check(PANEL, "income", "growth").n_obs


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    tiny = xt.xtset(
        pd.DataFrame(
            {"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "x": [1.0, 2, 3, 5], "y": [1.0, 3, 2, 2]}
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="4 rows of 'x' and 'y' are observed in units seen twice"):
        data.simpson_check(tiny, "x", "y")
    with pytest.raises(VizError, match="4 lignes de 'x' et 'y'"):
        data.simpson_check(tiny, "x", "y", lang="fr")

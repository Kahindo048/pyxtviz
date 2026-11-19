"""The computation behind ``outliers_map``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.distributions.outliers_map import MAX_UNITS

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """A has one far value (40), B is calm, C has 4 values: too few to be scored."""
    a = [10.0, 11.0, 9.0, 10.0, 12.0, 10.0, 11.0, 40.0]
    b = [5.0, 5.5, 4.5, 5.2, 4.8, 5.1, 4.9, 5.0]
    rows = [("A", t, v) for t, v in enumerate(a, 1)] + [("B", t, v) for t, v in enumerate(b, 1)]
    rows += [("C", t, v) for t, v in zip((1, 2, 3, 4), (1.0, 2.0, 3.0, 100.0), strict=True)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.outliers_map(hand_panel(), "x").variable == "x"
    assert "outliers_map" in data.computation_names()


def test_the_score_of_a_far_value_is_the_modified_z_score_written_by_hand() -> None:
    result = data.outliers_map(hand_panel(), "x")
    # A: median 10.5, deviations 0.5 0.5 1.5 0.5 1.5 0.5 0.5 29.5, MAD 0.5
    assert result.labels.tolist() == ["A"] and result.n_flagged.tolist() == [1]
    assert result.score[0, 7] == pytest.approx(0.6745 * 29.5 / 0.5)
    assert result.score[0, 0] == pytest.approx(0.6745 * (10.0 - 10.5) / 0.5)
    assert result.flagged.sum() == 1 and result.flagged[0, 7]
    assert result.n_units == 3 and result.n_units_flagged == 1
    assert result.n_scored == 16 and result.n_flagged_total == 1  # C is not scored


def test_the_scores_are_those_of_pyxtpanel_and_the_units_are_ranked_by_flags() -> None:
    result = data.outliers_map(PANEL, "growth", threshold=2.5)
    theirs = PANEL.within_outliers("growth", threshold=2.5)
    assert result.n_flagged_total == theirs.n_flagged and result.n_scored == theirs.n_scored
    frame = result.to_frame()
    assert len(frame) == result.n_flagged_total  # every flagged unit is drawn: fewer than 60
    merged = frame.merge(theirs.rows, on="unit")
    assert set(merged["unit"]) == set(theirs.rows["unit"])
    assert np.all(np.diff(result.n_flagged) <= 0)
    assert np.all(np.abs(frame["score"].to_numpy()) > 2.5)
    assert frame["score"].abs().is_monotonic_decreasing


def test_only_the_units_with_the_most_flags_are_drawn() -> None:
    rng = np.random.default_rng(0)
    n_units, n_periods = 200, 8
    values = rng.normal(size=(n_units, n_periods))
    values[:, 0] += 40.0  # every unit has one far value: 200 flagged units
    frame = pd.DataFrame(
        {
            "id": np.repeat(range(n_units), n_periods),
            "t": np.tile(range(n_periods), n_units),
            "x": values.ravel(),
        }
    )
    result = data.outliers_map(xt.xtset(frame, "id", "t"), "x")
    assert result.labels.size == MAX_UNITS and result.n_units_flagged == n_units


def test_a_panel_without_a_flag_has_an_empty_map() -> None:
    result = data.outliers_map(hand_panel(), "x", threshold=100.0)
    assert result.labels.size == 0 and result.n_flagged_total == 0 and result.score.shape[0] == 0


def test_a_time_window_hides_the_observations_outside_it() -> None:
    result = data.outliers_map(hand_panel(), "x", time=(1, 4))
    assert result.labels.size == 0 and result.n_scored == 8  # the far value is in period 8


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a positive number"):
        data.outliers_map(hand_panel(), "x", threshold=0.0)
    with pytest.raises(VizError, match="donnez un nombre positif"):
        data.outliers_map(hand_panel(), "x", threshold=-1.0, lang="fr")
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.outliers_map(hand_panel(), "x", time=(50, 60))

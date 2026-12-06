"""The computation behind ``time_effects``: by hand, and against pandas."""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 10, drop=0.1, seed=3)


def hand_panel() -> xt.PanelData:
    """A and B in periods 1-3, C in 1-2, D in 1 only (no deviation)."""
    rows = [
        ("A", 1, 1.0), ("A", 2, 2.0), ("A", 3, 6.0),
        ("B", 1, 10.0), ("B", 2, 14.0), ("B", 3, 12.0),
        ("C", 1, 4.0), ("C", 2, 6.0),
        ("D", 1, 99.0),
    ]  # fmt: skip
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.time_effects(PANEL, "growth").variable == "growth"
    assert "time_effects" in data.computation_names()


def test_the_effects_are_the_mean_deviations_from_the_unit_means_written_by_hand() -> None:
    result = data.time_effects(hand_panel(), "x")
    # unit means: A 3, B 12, C 5; deviations A -2 -1 3, B -2 2 0, C -1 1; D is left out
    assert result.n_units == 3 and result.n_obs.tolist() == [3, 3, 2]
    np.testing.assert_allclose(result.effect, [(-2 - 2 - 1) / 3, (-1 + 2 + 1) / 3, (3 + 0) / 2])
    sd = np.std([-2, -2, -1], ddof=1)
    half = NormalDist().inv_cdf(0.975) * sd / np.sqrt(3)
    assert result.low[0] == pytest.approx(-5 / 3 - half) and result.high[0] == pytest.approx(
        -5 / 3 + half
    )


def test_the_effects_are_those_of_a_pandas_demeaning() -> None:
    result = data.time_effects(PANEL, "growth")
    frame = PANEL.frame.dropna(subset=["growth"]).copy()
    frame = frame[frame.groupby("country")["growth"].transform("size") >= 2]
    frame["dev"] = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    expected = frame.groupby("year")["dev"].mean()
    np.testing.assert_allclose(result.effect, expected.to_numpy())
    assert result.n_obs.tolist() == frame.groupby("year").size().tolist()
    assert (result.low < result.effect).all() and (result.effect < result.high).all()


def test_a_wider_level_gives_wider_intervals() -> None:
    narrow = data.time_effects(PANEL, "growth", level=0.8)
    wide = data.time_effects(PANEL, "growth", level=0.99)
    assert ((wide.high - wide.low) > (narrow.high - narrow.low)).all() and wide.level == 0.99


def test_a_time_window_averages_the_deviations_of_its_periods_only() -> None:
    result = data.time_effects(hand_panel(), "x", time=(1, 2))
    assert result.positions.tolist() == [0, 1] and result.n_units == 3
    # the mean of each unit is now that of the two periods of the window
    np.testing.assert_allclose(result.effect, [(-0.5 + -2.0 + -1.0) / 3, (0.5 + 2.0 + 1.0) / 3])


def test_the_frame_has_a_row_per_period() -> None:
    frame = data.time_effects(hand_panel(), "x").to_frame()
    assert frame.columns.tolist() == ["effect", "low", "high", "n_obs"] and len(frame) == 3


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        data.time_effects(PANEL, "growth", level=1.0)
    with pytest.raises(VizError, match="level doit être un nombre strictement entre 0 et 1"):
        data.time_effects(PANEL, "growth", level=0.0, lang="fr")
    cross = xt.xtset(pd.DataFrame({"id": range(5), "t": 1, "x": range(5)}), "id", "t")
    with pytest.raises(VizError, match="no unit of 'x' is observed in two periods"):
        data.time_effects(cross, "x")

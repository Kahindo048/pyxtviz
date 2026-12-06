"""The computation behind ``index_rebased``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.index_rebased import DEFAULT_SAMPLE

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """A doubles (50, 75, 100), B halves (200, 150, 100), C has 0 in the base, D enters late."""
    rows = [("A", t, v) for t, v in zip((1, 2, 3), (50.0, 75.0, 100.0), strict=True)]
    rows += [("B", t, v) for t, v in zip((1, 2, 3), (200.0, 150.0, 100.0), strict=True)]
    rows += [("C", t, v) for t, v in zip((1, 2, 3), (0.0, 5.0, 6.0), strict=True)]
    rows += [("D", t, v) for t, v in zip((2, 3), (10.0, 20.0), strict=True)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.index_rebased(PANEL, "output").variable == "output"
    assert "index_rebased" in data.computation_names()


def test_the_index_is_the_value_over_the_base_value_times_100_written_by_hand() -> None:
    result = data.index_rebased(hand_panel(), "x")
    assert result.labels.tolist() == ["A", "B"]  # C has 0 in the base, D has no value in it
    assert result.index.tolist() == [[100.0, 150.0, 200.0], [100.0, 75.0, 50.0]]
    assert (result.n_with_base, result.n_units, result.n_without_base) == (2, 4, 2)
    assert result.median.tolist() == [100.0, 112.5, 125.0]
    assert result.q1.tolist() == [100.0, 93.75, 87.5] and result.q3.tolist() == [
        100.0,
        131.25,
        162.5,
    ]


def test_another_base_period_changes_the_index() -> None:
    result = data.index_rebased(hand_panel(), "x", base=3)
    assert result.base_position == 2 and result.labels.tolist() == ["A", "B", "C", "D"]
    assert result.index[0].tolist() == [50.0, 75.0, 100.0]  # A at its last value is 100
    assert result.index[3].tolist()[1:] == [50.0, 100.0]


def test_the_index_is_the_one_of_pandas() -> None:
    result = data.index_rebased(PANEL, "output", sample=60)
    frame = PANEL.frame.pivot(index="country", columns="year", values="output")
    expected = 100 * frame.div(frame[2000], axis=0).loc[result.labels]
    np.testing.assert_allclose(result.index, expected.to_numpy())
    pooled = (100 * frame.div(frame[2000], axis=0)).dropna(subset=[2000])
    np.testing.assert_allclose(result.median, pooled.median().to_numpy())
    assert np.allclose(result.q1, pooled.quantile(0.25).to_numpy())


def test_the_sample_comes_from_the_units_that_have_an_index() -> None:
    result = data.index_rebased(PANEL, "output")
    assert result.index.shape[0] == DEFAULT_SAMPLE == len(result.codes)
    np.testing.assert_allclose(result.index[:, 0], 100.0)
    two = result.labels.tolist()[:2]
    named = data.index_rebased(PANEL, "output", units=two)
    assert sorted(named.labels.tolist()) == sorted(two)
    # a unit without a value in the base period cannot be drawn, even if it is asked for
    without = sorted(
        set(PANEL.frame["country"]) - set(PANEL.frame.loc[PANEL.frame["year"] == 2000, "country"])
    )
    assert without and data.index_rebased(
        PANEL, "output", units=[*two, without[0]]
    ).labels.tolist() == sorted(two)


def test_a_time_window_starts_the_base_at_its_first_period() -> None:
    result = data.index_rebased(PANEL, "output", time=(2004, 2008), sample=60)
    assert result.base_position == 4 and result.positions.tolist() == [4, 5, 6, 7, 8]
    np.testing.assert_allclose(result.index[:, 0], 100.0)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="base=2050 is outside the time window|no observation falls"):
        data.index_rebased(PANEL, "output", base=2050)
    with pytest.raises(VizError, match="base=2010 is outside the time window"):
        data.index_rebased(PANEL, "output", base=2010, time=(2000, 2005))
    with pytest.raises(VizError, match="base=2010 est en dehors de la fenêtre"):
        data.index_rebased(PANEL, "output", base=2010, time=(2000, 2005), lang="fr")
    zero = xt.xtset(
        pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "x": [0.0, 1, 0, 2]}), "id", "t"
    )
    with pytest.raises(VizError, match="no unit of 'x' has a value other than 0"):
        data.index_rebased(zero, "x")

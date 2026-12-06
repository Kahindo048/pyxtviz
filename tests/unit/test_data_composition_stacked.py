"""The computation behind ``composition_stacked``: by hand, and against pandas."""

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
    """Units 1, 2 in group a, unit 3 in group b, over 2 periods; unit 2 is missing in period 2."""
    rows = [
        (1, 1, "a", 10.0), (1, 2, "a", 20.0),
        (2, 1, "a", 30.0), (2, 2, "a", np.nan),
        (3, 1, "b", 60.0), (3, 2, "b", 80.0),
    ]  # fmt: skip
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.composition_stacked(PANEL, "output", by="region").by == "region"
    assert "composition_stacked" in data.computation_names()


def test_the_totals_and_the_shares_are_written_by_hand() -> None:
    result = data.composition_stacked(hand_panel(), "x", by="g")
    assert result.labels == ("a", "b") and result.positions.tolist() == [0, 1]
    assert result.total.tolist() == [[40.0, 20.0], [60.0, 80.0]]
    assert result.n_units.tolist() == [2, 1] and not result.share
    shares = data.composition_stacked(hand_panel(), "x", by="g", share=True)
    np.testing.assert_allclose(shares.parts, [[0.4, 0.2], [0.6, 0.8]])
    np.testing.assert_allclose(shares.parts.sum(axis=0), 1.0)


def test_the_totals_are_those_of_pandas() -> None:
    result = data.composition_stacked(PANEL, "output", by="region")
    expected = PANEL.frame.groupby(["region", "year"])["output"].sum().unstack(0)
    np.testing.assert_allclose(result.total.T, expected.to_numpy())
    assert result.labels == ("Centre", "North", "South") and result.pooled == 0


def test_more_than_eight_groups_gather_the_lightest_in_the_last_one() -> None:
    rows = [(u, t, f"g{u:02d}", float(u)) for u in range(1, 13) for t in (1, 2)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")
    result = data.composition_stacked(panel, "x", by="g")
    assert len(result.labels) == 9 and result.labels[-1] is None and result.pooled == 4
    assert result.total.sum() == pytest.approx(2 * sum(range(1, 13)))


def test_a_time_window_keeps_its_periods() -> None:
    result = data.composition_stacked(PANEL, "output", by="region", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5] and result.to_frame().shape == (3, 3)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        data.composition_stacked(PANEL, "output")
    with pytest.raises(VizError, match="l'option 'by' est obligatoire"):
        data.composition_stacked(PANEL, "output", lang="fr")
    with pytest.raises(VizError, match="negative value"):
        data.composition_stacked(PANEL, "growth", by="region")
    zero = xt.xtset(
        pd.DataFrame({"id": [1, 2], "t": 1, "g": ["a", "b"], "x": [0.0, 0.0]}), "id", "t"
    )
    with pytest.raises(VizError, match="the total of 'x' is zero"):
        data.composition_stacked(zero, "x", by="g")

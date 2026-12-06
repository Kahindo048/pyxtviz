"""The computation behind ``top_bottom``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.top_bottom import MAX_PERIODS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Six units over 2 periods; the values of period 1 are 1..6, of period 2 they are reversed."""
    rows = [(u, 1, float(u)) for u in range(1, 7)] + [(u, 2, float(7 - u)) for u in range(1, 7)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.top_bottom(PANEL, "output").variable == "output"
    assert "top_bottom" in data.computation_names()


def test_the_head_and_the_tail_are_written_by_hand() -> None:
    result = data.top_bottom(hand_panel(), "x", n=2)
    labels = result.unit_labels
    assert [labels[c] for c in result.top_code[:, 0]] == [6, 5] and result.top_value[
        :, 0
    ].tolist() == [6, 5]
    assert [labels[c] for c in result.bottom_code[:, 0]] == [1, 2]
    assert [labels[c] for c in result.top_code[:, 1]] == [1, 2]  # reversed in the second period
    assert [labels[c] for c in result.bottom_code[:, 1]] == [6, 5]
    assert result.positions.tolist() == [0, 1] and result.n_ranked.tolist() == [6, 6]
    # every unit is at the head or the tail once or twice: 1, 2, 5 and 6 in both periods
    assert result.appearances.tolist() == [2, 2, 0, 0, 2, 2]


def test_the_units_are_those_of_pandas_and_come_the_highest_first() -> None:
    result = data.top_bottom(PANEL, "output")
    frame = PANEL.frame
    for j, position in enumerate(result.positions):
        values = frame.loc[frame["year"] == 2000 + position].sort_values("output", ascending=False)
        assert [result.unit_labels[c] for c in result.top_code[:, j]] == values["country"].head(
            5
        ).tolist()
        assert [result.unit_labels[c] for c in result.bottom_code[:, j]] == (
            values["country"].tail(5)[::-1].tolist()
        )
        np.testing.assert_allclose(result.top_value[:, j], values["output"].head(5))


def test_many_periods_are_thinned_evenly_and_the_count_of_all_is_kept() -> None:
    result = data.top_bottom(PANEL, "output")
    assert result.positions.size == MAX_PERIODS and result.n_periods == 12
    assert result.positions[0] == 0 and result.positions[-1] == 11


def test_the_frame_has_a_row_per_unit_at_the_head_or_the_tail() -> None:
    frame = data.top_bottom(hand_panel(), "x", n=2).to_frame()
    assert frame.columns.tolist() == ["position", "side", "rank", "unit", "value"]
    assert len(frame) == 2 * 2 * 2 and set(frame["side"]) == {"top", "bottom"}


def test_a_time_window_keeps_its_periods() -> None:
    result = data.top_bottom(PANEL, "output", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of units from 1 to 20"):
        data.top_bottom(PANEL, "output", n=0)
    with pytest.raises(VizError, match="donnez un nombre entier d'unités de 1 à 20"):
        data.top_bottom(PANEL, "output", n=99, lang="fr")
    with pytest.raises(VizError, match="no period has 12 units"):
        data.top_bottom(hand_panel(), "x", n=6)

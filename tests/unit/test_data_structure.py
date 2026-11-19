"""The computations behind ``attrition`` and ``balance_cost``, against pyxtpanel and by hand."""

from __future__ import annotations

import numpy as np
import pytest

from _panels import hand_panel, unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data._common import first_position, require_panel_data

HAND = hand_panel()
PANEL = unbalanced_panel()


def test_the_attrition_numbers_are_the_tables_of_pyxtpanel_on_calendar_positions() -> None:
    result = data.attrition(PANEL)
    theirs = PANEL.attrition()
    np.testing.assert_array_equal(result.active, theirs.by_period["active"])
    np.testing.assert_array_equal(result.entries, theirs.by_period["entries"])
    np.testing.assert_array_equal(result.exits, theirs.by_period["exits"])
    assert result.positions.tolist() == list(range(len(theirs.by_period)))


def test_the_attrition_by_hand() -> None:
    result = data.attrition(HAND)
    # period 1: A, C, D; period 2: B enters; D's last period; periods 3 and 4: A, B, C
    assert result.active.tolist() == [3, 4, 3, 3]
    assert result.entries.tolist() == [3, 1, 0, 0]
    assert result.exits.tolist() == [0, 1, 0, 3]  # D leaves after period 2; the last period's
    # observations are counted as "last seen" by pyxtpanel and are censored on the survival curve
    assert result.survival.tolist() == [1.0, 1.0, 0.75, 0.75, 0.75]
    assert result.censored.tolist() == [0, 0, 1, 2]


def test_the_survival_curve_starts_at_one_and_counts_the_censored_units() -> None:
    result = data.attrition(HAND)
    theirs = HAND.attrition().survival
    assert result.steps[0] == 0 and result.survival[0] == 1.0
    np.testing.assert_array_equal(result.steps[1:], theirs.index.to_numpy())
    np.testing.assert_allclose(result.survival[1:], theirs["survival"].to_numpy())
    assert result.n_censored == int(theirs["censored"].sum())
    assert np.all(np.diff(result.survival) <= 0)  # a survival curve never rises


def test_the_attrition_table_is_tabulated_by_period() -> None:
    table = data.attrition(PANEL).to_frame()
    assert list(table.columns) == ["position", "active", "entries", "exits"]
    assert len(table) == PANEL.n_periods


def test_the_balance_cost_numbers_are_the_tables_of_pyxtpanel() -> None:
    result = data.balance_cost(PANEL)
    cost = PANEL.balance_cost()
    np.testing.assert_array_equal(result.k, cost.thresholds.index)
    np.testing.assert_allclose(result.units_share, cost.thresholds["units_share"])
    np.testing.assert_allclose(result.obs_share, cost.thresholds["obs_share"])
    np.testing.assert_array_equal(result.lengths, cost.windows.index)
    np.testing.assert_allclose(result.window_units_share, cost.windows["units_share"])
    np.testing.assert_allclose(result.window_obs_share, cost.windows["obs_share"])
    big = cost.largest
    assert (result.block_units, result.block_periods, result.block_obs) == (
        big.n_units,
        big.n_periods,
        big.n_obs,
    )
    assert result.n_obs == PANEL.n_obs == cost.n_obs


def test_the_largest_block_is_the_balanced_window_with_most_observations() -> None:
    result = data.balance_cost(PANEL)
    obs = result.window_obs_share * result.n_obs
    assert result.block_obs == int(round(obs.max()))
    assert result.block_share == pytest.approx(obs.max() / result.n_obs)


def test_the_balance_cost_curves_are_tabulated_by_k() -> None:
    table = data.balance_cost(PANEL).to_frame()
    assert table.index.name == "k" and list(table.columns) == ["units_share", "obs_share"]
    assert table["units_share"].iloc[0] == 1.0  # every unit has at least one observation


def test_a_stand_in_for_the_panel_is_refused_by_the_analyses() -> None:
    class Stand:
        pass

    with pytest.raises(VizError, match="needs a declared panel"):
        require_panel_data(Stand(), "attrition", "en")
    with pytest.raises(VizError, match="a besoin d'un panel"):
        data.attrition(Stand(), lang="fr")
    assert require_panel_data(PANEL, "attrition") is PANEL


def test_the_first_position_is_zero_for_a_panel_as_declared() -> None:
    assert first_position(PANEL) == 0 and first_position(HAND) == 0

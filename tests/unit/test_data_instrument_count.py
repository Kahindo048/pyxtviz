"""The computation behind ``instrument_count``: by hand, and against a loop over pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def balanced(periods: int = 5, units: int = 4) -> xt.PanelData:
    rng = np.random.default_rng(1)
    frame = pd.DataFrame(
        {
            "id": np.repeat(np.arange(units), periods),
            "t": np.tile(np.arange(periods), units),
            "y": rng.normal(size=units * periods),
            "x": rng.normal(size=units * periods),
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.instrument_count(PANEL, "growth").variable == "growth"
    assert "instrument_count" in data.computation_names()


def test_the_counts_are_written_by_hand_for_first_differences() -> None:
    result = data.instrument_count(balanced(), "y")
    # periods 0 to 4: equations at 2, 3, 4 ; instruments y(t-2) ... : 1 + 2 + 3 columns
    assert result.first_lag == 2 and result.limits.tolist() == [2, 3, 4]
    assert result.uncollapsed.tolist() == [3, 5, 6] and result.collapsed.tolist() == [1, 2, 3]
    assert result.periods_with.tolist() == [3, 2, 1]
    assert (result.n_units, result.n_units_usable, result.n_usable) == (4, 4, 12)
    assert result.first_limit_above_units == 3  # 5 columns for 4 units


def test_the_counts_are_written_by_hand_for_forward_orthogonal_deviations() -> None:
    result = data.instrument_count(balanced(), "y", transform="fod")
    # equations at 1, 2, 3 (the last period has no future); instruments y(t-1) ...
    assert result.first_lag == 1 and result.limits.tolist() == [1, 2, 3]
    assert result.uncollapsed.tolist() == [3, 5, 6] and result.collapsed.tolist() == [1, 2, 3]


def test_an_exogenous_regressor_adds_an_instrument_and_the_limit_can_be_cut() -> None:
    result = data.instrument_count(balanced(), "y", exog=["x"])
    assert result.uncollapsed.tolist() == [4, 6, 7] and result.collapsed.tolist() == [2, 3, 4]
    assert result.exog == ("x",)
    cut = data.instrument_count(balanced(periods=8), "y", max_lag=3)
    assert cut.limits.tolist() == [2, 3]
    assert data.instrument_count(balanced(), "y").first_limit_above_units == 3
    assert data.instrument_count(balanced(units=100), "y").first_limit_above_units is None


def test_a_static_model_has_one_more_period_of_equations_but_no_more_instruments() -> None:
    result = data.instrument_count(balanced(), "y", lags=0)
    # equations at 1, 2, 3, 4 (16 against 12), but the first has no y(t-2) to be instrumented by
    assert result.lags == 0 and result.n_usable == 16
    assert result.uncollapsed.tolist() == [3, 5, 6]
    assert result.to_frame().index.name == "max_lag"


def test_the_counts_are_those_of_a_loop_over_the_usable_equations_of_pyxtpanel() -> None:
    result = data.instrument_count(PANEL, "growth", lags=1)
    rows = PANEL.usable_equations("growth", lags=1, transform="fd").by_row  # type: ignore[attr-defined]
    usable = rows.index[rows["usable"].to_numpy()]
    observed = set(
        zip(PANEL.frame["country"], PANEL.frame["year"], strict=True)  # a row of the panel
    )
    expected = []
    for s in range(2, 12):
        years = {year for unit, year in usable if (unit, year - s) in observed}
        expected.append(len(years))
    assert result.periods_with.tolist() == expected[: result.periods_with.size]
    assert result.uncollapsed[-1] == sum(expected) and result.collapsed[-1] == sum(
        1 for e in expected if e
    )


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="transform must be"):
        data.instrument_count(PANEL, "growth", transform="level")
    with pytest.raises(VizError, match="transform doit"):
        data.instrument_count(PANEL, "growth", transform="level", lang="fr")
    with pytest.raises(VizError, match="lags="):
        data.instrument_count(PANEL, "growth", lags=11)
    with pytest.raises(VizError, match="max_lag must be"):
        data.instrument_count(PANEL, "growth", max_lag=0)
    short = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "y": [1.0, 2.0, 3.0, 4.0]})
    with pytest.raises(VizError, match="no usable equation"):
        data.instrument_count(xt.xtset(short, "id", "t"), "y")

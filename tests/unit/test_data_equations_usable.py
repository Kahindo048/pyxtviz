"""The computation behind ``equations_usable``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError


def hand_panel() -> xt.PanelData:
    """A is seen in periods 1 to 5, B in 1, 2, 4 and 5 (a hole in 3)."""
    rows = [("A", t, float(t * t)) for t in range(1, 6)] + [
        ("B", t, float(t)) for t in (1, 2, 4, 5)
    ]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.equations_usable(hand_panel(), "y").variable == "y"
    assert "equations_usable" in data.computation_names()


def test_the_equations_of_a_model_with_one_lag_are_counted_by_hand() -> None:
    result = data.equations_usable(hand_panel(), "y")
    assert result.observed.tolist() == [2, 2, 1, 2, 2]
    # first differences: A has an equation from its 3rd period (y, its difference and the lagged
    # one); the hole of B costs it every equation
    assert result.fd.tolist() == [0, 0, 1, 1, 1]
    # orthogonal deviations need a later value and the lag: A in periods 2 to 4, B only in 2
    assert result.fod.tolist() == [0, 2, 1, 1, 0]
    assert result.fd_instrumented.tolist() == result.fd.tolist()
    assert (result.n_units, result.n_units_fd, result.n_units_fod) == (2, 1, 2)


def test_a_static_model_needs_no_lag() -> None:
    result = data.equations_usable(hand_panel(), "y", lags=0)
    assert result.fd.tolist() == [0, 2, 1, 1, 2] and result.fod.tolist() == [2, 2, 1, 2, 0]


def test_the_counts_are_those_of_pyxtpanel() -> None:
    panel = synthetic_panel(30, 10, drop=0.15, seed=4)
    result = data.equations_usable(panel, "growth", lags=2)
    for transform, usable, instrumented in (
        ("fd", result.fd, result.fd_instrumented),
        ("fod", result.fod, result.fod_instrumented),
    ):
        theirs = panel.usable_equations("growth", lags=2, transform=transform)
        assert usable.tolist() == theirs.by_period["usable"].tolist()
        assert instrumented.tolist() == theirs.by_period["instrumented"].tolist()
        assert result.observed.tolist() == theirs.by_period["observed"].tolist()
    assert result.n_units == 30 and result.lags == 2


def test_a_time_window_keeps_the_counts_of_its_periods() -> None:
    result = data.equations_usable(hand_panel(), "y", time=(3, 4))
    assert result.positions.tolist() == [2, 3] and result.fd.tolist() == [1, 1]


def test_the_frame_has_a_row_per_period() -> None:
    frame = data.equations_usable(hand_panel(), "y").to_frame()
    assert frame.index.tolist() == [0, 1, 2, 3, 4] and "fod_instrumented" in frame.columns


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of lags from 0 to 10"):
        data.equations_usable(hand_panel(), "y", lags=-1)
    with pytest.raises(VizError, match="nombre entier de retards"):
        data.equations_usable(hand_panel(), "y", lags=2.5, lang="fr")  # type: ignore[arg-type]

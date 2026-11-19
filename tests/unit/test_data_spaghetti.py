"""The computation behind ``spaghetti``: quartiles and trajectories against pandas."""

from __future__ import annotations

import numpy as np
import pytest

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.spaghetti import DEFAULT_SAMPLE

PANEL = synthetic_panel(40, 10, drop=0.1, seed=4)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.spaghetti(PANEL, "growth").variable == "growth"
    assert "spaghetti" in data.computation_names()


def test_the_quartiles_of_each_period_are_those_of_pandas_over_all_the_units() -> None:
    result = data.spaghetti(PANEL, "growth", sample=5)  # five units drawn, forty in the band
    table = PANEL.frame.groupby("year")["growth"].quantile([0.25, 0.5, 0.75]).unstack()
    np.testing.assert_allclose(result.q1, table[0.25])
    np.testing.assert_allclose(result.median, table[0.5])
    np.testing.assert_allclose(result.q3, table[0.75])
    assert result.positions.tolist() == list(range(10)) and len(result.lines) == 5


def test_every_unit_is_drawn_up_to_the_default_sample_and_a_sample_beyond() -> None:
    assert len(data.spaghetti(PANEL, "growth").lines) == 40  # fewer than 500: all of them
    assert DEFAULT_SAMPLE == 500
    big = synthetic_panel(600, 3, seed=2)
    assert len(data.spaghetti(big, "growth").lines) == 500
    assert data.spaghetti(big, "growth").selection.n_total == 600


def test_the_trajectories_are_the_observed_values_of_each_unit() -> None:
    result = data.spaghetti(PANEL, "growth")
    frame = PANEL.frame
    for line in result.lines:
        own = frame[frame["country"] == line.label].sort_values("year")
        np.testing.assert_allclose(line.values, own["growth"].to_numpy())
        assert line.positions.tolist() == (own["year"] - 2000).tolist()


def test_the_time_window_restricts_the_lines_and_the_band() -> None:
    result = data.spaghetti(PANEL, "growth", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5] and result.window.is_restricted
    assert all(line.positions.min() >= 3 and line.positions.max() <= 5 for line in result.lines)
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.spaghetti(PANEL, "growth", time=(2090, 2095))


def test_the_units_come_from_the_usual_selection_options() -> None:
    named = data.spaghetti(PANEL, "growth", sample=3, highlight=["C07", "C09"])
    assert {"C07", "C09"} <= {line.label for line in named.lines}
    assert named.selection.highlight.size == 2
    chosen = data.spaghetti(PANEL, "growth", units=["C02", "C11"])
    assert [line.label for line in chosen.lines] == ["C02", "C11"]
    with pytest.raises(VizError, match="not found in the panel"):
        data.spaghetti(PANEL, "growth", units=["nobody"])


def test_the_table_and_the_frozen_result() -> None:
    result = data.spaghetti(PANEL, "growth")
    frame = result.to_frame()
    assert list(frame.columns) == ["q1", "median", "q3"] and frame.index.name == "position"
    assert (frame["q1"] <= frame["median"]).all() and (frame["median"] <= frame["q3"]).all()
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]

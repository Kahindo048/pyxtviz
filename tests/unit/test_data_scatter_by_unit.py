"""The computation behind ``scatter_by_unit``: by hand, and against ``numpy.polyfit``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.scatter_by_unit import DEFAULT_SAMPLE

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """A: y = 2x + 1 exactly; B: y = -x + 10 exactly; C: one point; D: x constant; E: a hole."""
    rows = (
        [("A", t, float(t), 2.0 * t + 1) for t in (1, 2, 3)]
        + [("B", t, float(t), 10.0 - t) for t in (1, 2, 3)]
        + [("C", 1, 5.0, 5.0)]
        + [("D", t, 4.0, float(t)) for t in (1, 2)]
        + [("E", 1, 1.0, 1.0), ("E", 2, NAN, 7.0), ("E", 3, 3.0, 3.0)]
    )
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.scatter_by_unit(hand_panel(), "x", "y").x_name == "x"
    assert "scatter_by_unit" in data.computation_names()


def test_the_line_of_each_unit_is_computed_by_hand() -> None:
    result = data.scatter_by_unit(hand_panel(), "x", "y", sample=5)
    fits = {u.label: u for u in result.units}
    assert (fits["A"].slope, fits["A"].intercept) == pytest.approx((2.0, 1.0))
    assert (fits["B"].slope, fits["B"].intercept) == pytest.approx((-1.0, 10.0))
    assert np.isnan(fits["C"].slope) and fits["C"].x.tolist() == [5.0]  # one point: no line
    assert np.isnan(fits["D"].slope)  # x never changes
    assert fits["E"].x.tolist() == [1.0, 3.0] and fits["E"].slope == pytest.approx(1.0)  # no hole


def test_the_pooled_and_within_slopes_are_those_of_polyfit_on_the_whole_panel() -> None:
    panel = synthetic_panel(40, 10, seed=3)
    result = data.scatter_by_unit(panel, "income", "growth")  # 12 of the 40 units drawn
    frame = panel.frame
    pooled = np.polyfit(frame["income"], frame["growth"], 1)
    assert (result.pooled_slope, result.pooled_intercept) == pytest.approx(tuple(pooled))
    dev = frame[["income", "growth"]] - frame.groupby("country")[["income", "growth"]].transform(
        "mean"
    )
    assert result.within_slope == pytest.approx(np.polyfit(dev["income"], dev["growth"], 1)[0])
    assert len(result.units) == DEFAULT_SAMPLE


def test_each_unit_slope_is_that_of_polyfit_on_its_own_rows() -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    result = data.scatter_by_unit(panel, "income", "growth", sample=30)
    frame = panel.frame
    for fit in result.units:
        own = frame[frame["country"] == fit.label]
        assert fit.slope == pytest.approx(np.polyfit(own["income"], own["growth"], 1)[0])
        assert fit.x.size == len(own)


def test_the_units_come_from_the_usual_selection_options() -> None:
    panel = synthetic_panel(30, 6, seed=2)
    named = data.scatter_by_unit(panel, "income", "growth", sample=4, highlight=["C07"])
    assert "C07" in [u.label for u in named.units] and named.selection.highlight.size == 1
    chosen = data.scatter_by_unit(panel, "income", "growth", units=["C02", "C09"])
    assert [u.label for u in chosen.units] == ["C02", "C09"]
    assert data.scatter_by_unit(panel, "income", "growth", sample=5, seed=1).selection.n_shown == 5


def test_both_variables_are_required_and_a_bad_unit_is_named() -> None:
    with pytest.raises(VizError, match="'y' is required"):
        data.scatter_by_unit(hand_panel(), "x", None)  # type: ignore[arg-type]
    with pytest.raises(VizError, match="not found in the panel"):
        data.scatter_by_unit(hand_panel(), "x", "y", units=["nobody"])
    with pytest.raises(xt.DataError):
        data.scatter_by_unit(hand_panel(), "x", "nope")


def test_the_table_and_the_frozen_result() -> None:
    result = data.scatter_by_unit(hand_panel(), "x", "y", sample=5)
    frame = result.to_frame()
    assert frame.index.name == "unit" and frame.loc["A", "slope"] == pytest.approx(2.0)
    assert frame.loc["E", "n"] == 2 and list(frame.columns) == ["n", "slope", "intercept"]
    with pytest.raises(AttributeError):
        result.x_name = "z"  # type: ignore[misc]

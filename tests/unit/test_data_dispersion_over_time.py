"""The computation behind ``dispersion_over_time``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.dynamics.dispersion_over_time import MIN_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Period 1: 1, 2, 3 (sd 1); period 2: 2, 4, 6 (sd 2); period 3: only two units."""
    rows = [(u, 1, float(u)) for u in (1, 2, 3)] + [(u, 2, float(2 * u)) for u in (1, 2, 3)]
    rows += [(1, 3, 5.0), (2, 3, 7.0)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.dispersion_over_time(PANEL, "output").variable == "output"
    assert "dispersion_over_time" in data.computation_names()


def test_the_dispersions_are_written_by_hand() -> None:
    sd = data.dispersion_over_time(hand_panel(), "x")
    assert sd.positions.tolist() == [0, 1] and sd.n.tolist() == [3, 3] and MIN_UNITS == 3
    np.testing.assert_allclose(sd.dispersion, [1.0, 2.0])
    assert sd.change == pytest.approx(1.0) and sd.slope == pytest.approx(1.0)
    cv = data.dispersion_over_time(hand_panel(), "x", measure="cv")
    np.testing.assert_allclose(cv.dispersion, [0.5, 0.5])  # the same relative spread
    log = data.dispersion_over_time(hand_panel(), "x", measure="log_sd")
    np.testing.assert_allclose(log.dispersion, [np.std(np.log([1, 2, 3]), ddof=1)] * 2)


def test_the_dispersions_are_those_of_pandas() -> None:
    frame = PANEL.frame
    for measure, expected in (
        ("sd", frame.groupby("year")["output"].std()),
        ("cv", frame.groupby("year")["output"].std() / frame.groupby("year")["output"].mean()),
        ("log_sd", np.log(frame["output"]).groupby(frame["year"]).std()),
    ):
        result = data.dispersion_over_time(PANEL, "output", measure=measure)  # type: ignore[arg-type]
        np.testing.assert_allclose(result.dispersion, expected.to_numpy())
        assert result.n.tolist() == frame.groupby("year").size().tolist()


def test_the_trend_is_the_least_squares_line_through_the_periods() -> None:
    result = data.dispersion_over_time(PANEL, "output", measure="log_sd")
    slope, intercept = np.polyfit(result.positions, result.dispersion, 1)
    assert result.slope == pytest.approx(slope) and result.intercept == pytest.approx(intercept)
    assert result.change == pytest.approx(
        (result.dispersion[-1] - result.dispersion[0]) / result.dispersion[0]
    )


def test_a_time_window_keeps_its_periods() -> None:
    result = data.dispersion_over_time(PANEL, "output", time=(2003, 2006))
    assert result.positions.tolist() == [3, 4, 5, 6] and result.to_frame().shape == (4, 2)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="measure must be 'sd', 'cv' or 'log_sd'"):
        data.dispersion_over_time(PANEL, "output", measure="range")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="measure doit valoir 'sd', 'cv' ou 'log_sd'"):
        data.dispersion_over_time(PANEL, "output", measure="range", lang="fr")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="needs a strictly positive variable"):
        data.dispersion_over_time(PANEL, "growth", measure="log_sd")
    with pytest.raises(VizError, match="no period has 3 units with a value of 'x'"):
        data.dispersion_over_time(
            xt.xtset(pd.DataFrame({"id": [1, 2], "t": 1, "x": [1.0, 2.0]}), "id", "t"), "x"
        )

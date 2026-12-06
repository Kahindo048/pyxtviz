"""The computation behind ``qq_between_within``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.residual_qq import MIN_RESIDUALS

PANEL = synthetic_panel(30, 10, drop=0.1, seed=3)


def hand_panel() -> xt.PanelData:
    """Ten units seen in 3 periods with values 10i - 1, 10i and 10i + 1, and one unit seen once."""
    rows = [
        (i, t, 10.0 * i + d)
        for i in range(1, 11)
        for t, d in zip((1, 2, 3), (-1, 0, 1), strict=True)
    ]
    rows.append((11, 1, 55.0))  # a unit seen once: a mean, but no deviation
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.qq_between_within(PANEL, "growth").variable == "growth"
    assert "qq_between_within" in data.computation_names()


def test_the_between_sample_is_the_standardised_unit_means_written_by_hand() -> None:
    result = data.qq_between_within(hand_panel(), "x")
    means = np.array([10.0 * i for i in range(1, 11)] + [55.0])
    assert result.between.n == 11 and result.between.n_units == 11
    assert result.between.sd == pytest.approx(np.std(means, ddof=1))
    np.testing.assert_allclose(
        result.between.sample, np.sort(means - means.mean()) / np.std(means, ddof=1)
    )


def test_the_within_sample_is_the_deviation_of_units_seen_twice_or_more() -> None:
    result = data.qq_between_within(hand_panel(), "x")
    within = result.within
    assert within.n == 30 and within.n_units == 10  # the unit seen once has no deviation
    assert within.sd == pytest.approx(np.sqrt(20 / 29))  # sum of squares 10 * 2 over n - 1
    assert within.skewness == pytest.approx(0.0, abs=1e-12)


def test_the_unit_means_are_those_of_pyxtpanel() -> None:
    result = data.qq_between_within(PANEL, "growth")
    means = PANEL.between("growth").groupby(PANEL.frame["country"]).first().to_numpy()
    sample = np.sort(means - means.mean()) / np.std(means, ddof=1)
    np.testing.assert_allclose(result.between.sample, sample)
    deviations = PANEL.within("growth").dropna().to_numpy()
    assert result.within.n == deviations.size
    assert result.within.skewness == pytest.approx(
        np.mean((deviations - deviations.mean()) ** 3) / np.mean(deviations**2) ** 1.5, rel=1e-6
    )


def test_the_normal_quantiles_and_the_test_are_those_of_the_residual_plot() -> None:
    both = data.qq_between_within(PANEL, "growth")
    assert both.between.theoretical.tolist() == sorted(both.between.theoretical.tolist())
    theirs = xt.run_test("jarque_bera", both.between.sample * both.between.sd)
    assert both.between.pvalue == pytest.approx(theirs.pvalue)


def test_a_time_window_keeps_the_values_of_those_periods() -> None:
    result = data.qq_between_within(PANEL, "growth", time=(2002, 2004))
    assert result.window.is_restricted and result.within.n <= 30 * 3


def test_the_frame_has_the_points_of_both_plots() -> None:
    frame = data.qq_between_within(hand_panel(), "x").to_frame()
    assert frame["kind"].value_counts().to_dict() == {"between": 11, "within": 30}


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    few = xt.xtset(
        pd.DataFrame(
            {"id": np.repeat(range(4), 3), "t": np.tile(range(3), 4), "x": np.arange(12.0)}
        ),
        "id",
        "t",
    )
    with pytest.raises(
        VizError, match=rf"the between-unit values of 'x' are 4: .*at least {MIN_RESIDUALS}"
    ):
        data.qq_between_within(few, "x")
    with pytest.raises(VizError, match="les valeurs inter-unités de « x » sont au nombre de 4"):
        data.qq_between_within(few, "x", lang="fr")
    constant = xt.xtset(
        pd.DataFrame({"id": np.repeat(range(10), 4), "t": np.tile(range(4), 10), "x": 0.5}),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="the between-unit values of 'x' are all equal"):
        data.qq_between_within(constant, "x")

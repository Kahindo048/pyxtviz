"""The computation behind ``residual_qq``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.residual_qq import MAX_POINTS, MIN_RESIDUALS, TAIL

NAN = np.nan


def hand_panel() -> xt.PanelData:
    """A and B vary around their own level, C is seen once, D twice, one value is missing."""
    series = {
        "A": [1.0, 2.0, 3.0, 4.0],
        "B": [10.0, 12.0, 14.0, 16.0],
        "C": [5.0],
        "D": [7.0, 9.0, NAN],
    }
    rows = [(u, t + 1, v) for u, values in series.items() for t, v in enumerate(values)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "e"]), "id", "t")


def big_panel(n_units: int = 50, n_periods: int = 100, seed: int = 3) -> xt.PanelData:
    rng = np.random.default_rng(seed)
    unit = np.repeat(np.arange(n_units), n_periods)
    frame = pd.DataFrame(
        {
            "id": unit,
            "t": np.tile(np.arange(n_periods), n_units),
            "e": rng.standard_t(6, size=unit.size) + 0.3 * rng.normal(size=n_units)[unit],
        }
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.residual_qq(hand_panel(), "e").variable == "e"
    assert "residual_qq" in data.computation_names()


def test_the_overall_sample_is_standardised_and_sorted_written_by_hand() -> None:
    result = data.residual_qq(hand_panel(), "e")
    overall = result.overall
    values = np.array([1, 2, 3, 4, 10, 12, 14, 16, 5, 7, 9], dtype=float)
    assert overall.n == 11 and overall.n_units == 4  # the missing value is not a residual
    sd = np.std(values, ddof=1)
    assert overall.sd == pytest.approx(sd)
    np.testing.assert_allclose(overall.sample, np.sort(values - values.mean()) / sd)


def test_the_within_sample_is_the_deviation_from_the_mean_of_units_seen_twice_or_more() -> None:
    within = data.residual_qq(hand_panel(), "e").within
    # A: -1.5 -0.5 0.5 1.5; B: -3 -1 1 3; D: -1 1; C is seen once and is left out
    deviations = np.array([-1.5, -0.5, 0.5, 1.5, -3.0, -1.0, 1.0, 3.0, -1.0, 1.0])
    assert within.n == 10 and within.n_units == 3
    assert within.sd == pytest.approx(np.sqrt(27 / 9))  # sum of squares 27 over n - 1
    np.testing.assert_allclose(within.sample, np.sort(deviations) / within.sd)
    assert within.skewness == pytest.approx(0.0, abs=1e-12)  # symmetric


def test_the_theoretical_quantiles_are_the_normal_ones_at_blom_positions() -> None:
    overall = data.residual_qq(hand_panel(), "e").overall
    n = overall.n
    positions = (np.arange(1, n + 1) - 0.375) / (n + 0.25)
    cdf = np.array([NormalDist().cdf(z) for z in overall.theoretical])
    np.testing.assert_allclose(cdf, positions, atol=1e-12)  # the inverse of the normal cdf
    assert (
        np.all(np.diff(overall.theoretical) > 0)
        and overall.theoretical[0] < 0 < overall.theoretical[-1]
    )
    np.testing.assert_allclose(overall.theoretical, -overall.theoretical[::-1], atol=1e-12)


def test_the_moments_and_the_jarque_bera_statistic_are_those_of_the_formulas() -> None:
    panel = big_panel()
    result = data.residual_qq(panel, "e")
    values = panel.frame["e"].to_numpy()
    centred = values - values.mean()
    m2, m3, m4 = (np.mean(centred**k) for k in (2, 3, 4))
    for part, sample in ((result.overall, values),):
        assert part.skewness == pytest.approx(m3 / m2**1.5)
        assert part.excess_kurtosis == pytest.approx(m4 / m2**2 - 3)
        n = sample.size
        by_formula = n / 6 * (part.skewness**2 + part.excess_kurtosis**2 / 4)
        assert part.jarque_bera == pytest.approx(by_formula)  # the statistic of the test
    theirs = xt.run_test("jarque_bera", values)
    assert result.overall.jarque_bera == theirs.statistic and result.overall.pvalue == theirs.pvalue
    assert result.overall.pvalue < 1e-6  # t(6) tails are heavy: normality is rejected


def test_a_large_sample_keeps_both_tails_whole_and_thins_its_middle() -> None:
    panel = big_panel()
    result = data.residual_qq(panel, "e")
    part = result.overall
    assert part.n == 5_000 and part.sample.size == part.theoretical.size == MAX_POINTS
    values = panel.frame["e"].to_numpy()
    full = np.sort(values - values.mean()) / np.std(values, ddof=1)
    np.testing.assert_allclose(part.sample[:TAIL], full[:TAIL])  # the TAIL smallest...
    np.testing.assert_allclose(part.sample[-TAIL:], full[-TAIL:])  # ...and the TAIL largest
    assert part.sample[0] == full[0] and part.sample[-1] == full[-1]
    assert np.all(np.diff(part.sample) >= 0) and np.all(np.diff(part.theoretical) > 0)
    small = data.residual_qq(big_panel(10, 100), "e")  # 1 000 residuals: all are kept
    assert small.overall.sample.size == 1_000


def test_a_time_window_keeps_the_residuals_of_those_periods() -> None:
    panel = big_panel(20, 50)
    result = data.residual_qq(panel, "e", time=(10, 19))
    assert result.overall.n == 200 and result.window.is_restricted


def test_the_frame_has_the_points_of_both_plots() -> None:
    frame = data.residual_qq(hand_panel(), "e").to_frame()
    assert frame["kind"].value_counts().to_dict() == {"overall": 11, "within": 10}
    assert frame.columns.tolist() == ["kind", "theoretical", "sample"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    panel = hand_panel()
    with pytest.raises(VizError, match="the option 'variable' is required"):
        data.residual_qq(panel)
    with pytest.raises(VizError, match="l'option 'variable' est obligatoire"):
        data.residual_qq(panel, lang="fr")
    few = xt.xtset(
        pd.DataFrame({"id": list("AABB"), "t": [1, 2, 1, 2], "e": [1.0, -1.0, 2.0, -2.0]}),
        "id",
        "t",
    )
    with pytest.raises(
        VizError, match=rf"the overall residuals of 'e' are 4: .*at least {MIN_RESIDUALS}"
    ):
        data.residual_qq(few, "e")
    with pytest.raises(VizError, match="les résidus globaux de « e » sont au nombre de 4"):
        data.residual_qq(few, "e", lang="fr")
    constant = xt.xtset(
        pd.DataFrame({"id": np.repeat(range(5), 4), "t": np.tile(range(4), 5), "e": 0.5}), "id", "t"
    )
    with pytest.raises(VizError, match="the overall residuals of 'e' are all equal"):
        data.residual_qq(constant, "e")


def test_a_cross_section_has_no_within_residuals() -> None:
    cross = xt.xtset(
        pd.DataFrame({"id": range(20), "t": 1, "e": np.random.default_rng(0).normal(size=20)}),
        "id",
        "t",
    )
    with pytest.raises(VizError, match="the within-unit residuals of 'e' are 0"):
        data.residual_qq(cross, "e")


def test_the_gallery_style_panel_gives_both_plots() -> None:
    result = data.residual_qq(synthetic_panel(25, 10, seed=3), "growth")
    assert result.overall.n == 250 and result.within.n == 250 and result.within.n_units == 25

"""The computation behind ``unitroot_by_unit``: by hand and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(14, 30, seed=3)


def adf_by_hand(series: np.ndarray, lags: int) -> float:
    """t statistic of ``gamma`` in ``dy = a + gamma y(-1) + sum(d_k dy(-k)) + e``, least squares."""
    dy = np.diff(series)
    rows = len(dy) - lags
    y = dy[lags:]
    columns = [np.ones(rows), series[lags : lags + rows]]
    columns += [dy[lags - k : lags - k + rows] for k in range(1, lags + 1)]
    x = np.column_stack(columns)
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    sigma2 = resid @ resid / (rows - x.shape[1])
    se = np.sqrt(sigma2 * np.linalg.inv(x.T @ x)[1, 1])
    return float(beta[1] / se)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.unitroot_by_unit(PANEL, "growth").variable == "growth"
    assert "unitroot_by_unit" in data.computation_names()


def test_the_statistic_of_a_unit_is_the_dickey_fuller_regression_written_by_hand() -> None:
    result = data.unitroot_by_unit(PANEL, "growth", sort="unit")
    frame = PANEL.frame
    for unit in ("C01", "C07", "C12"):
        series = frame.loc[frame["country"] == unit, "growth"].to_numpy()
        row = result.labels.tolist().index(unit)
        assert result.statistic[row] == pytest.approx(adf_by_hand(series, 1), abs=1e-9)
        assert result.n_obs[row] == len(series) - 2  # the first difference and the lag are lost
    more = data.unitroot_by_unit(PANEL, "growth", lags=2, sort="unit")
    series = frame.loc[frame["country"] == "C03", "growth"].to_numpy()
    assert more.statistic[2] == pytest.approx(adf_by_hand(series, 2), abs=1e-9)


@pytest.mark.parametrize("variable", ["growth", "income"])
def test_the_numbers_are_those_of_the_fisher_test_of_pyxtpanel(variable: str) -> None:
    panel = xt.xtset(galerie.gallery_panel(), "country", "year")
    result = data.unitroot_by_unit(panel, variable, sort="unit")
    theirs = panel.unit_root(variable, test="fisher", lags=1)
    np.testing.assert_array_equal(result.statistic, theirs.details["statistic"].to_numpy())
    np.testing.assert_array_equal(result.pvalue, theirs.details["pvalue"].to_numpy())
    assert result.labels.tolist() == theirs.details.index.tolist()
    assert (result.combined, result.combined_pvalue) == (theirs.statistic, theirs.pvalue)
    assert result.combined_name == "P" and result.lags == 1 and result.deterministics == "constant"


def test_the_units_are_in_order_of_the_statistic_or_in_the_order_of_the_panel() -> None:
    by_statistic = data.unitroot_by_unit(PANEL, "growth")
    by_unit = data.unitroot_by_unit(PANEL, "growth", sort="unit")
    assert np.all(np.diff(by_statistic.statistic) >= 0)  # the most negative first
    assert by_unit.labels.tolist() == sorted(by_unit.labels.tolist())
    assert sorted(by_statistic.labels.tolist()) == by_unit.labels.tolist()
    order = [by_unit.labels.tolist().index(u) for u in by_statistic.labels.tolist()]
    np.testing.assert_array_equal(by_statistic.statistic, by_unit.statistic[order])


def test_a_unit_rejects_when_its_p_value_is_below_the_level() -> None:
    result = data.unitroot_by_unit(PANEL, "growth")
    np.testing.assert_array_equal(result.rejects, result.pvalue < 0.05)
    assert result.n_reject == int((result.pvalue < 0.05).sum()) and result.n_units == 14
    strict = data.unitroot_by_unit(PANEL, "growth", level=0.001)
    assert strict.level == 0.001 and strict.n_reject == int((strict.pvalue < 0.001).sum())
    assert strict.n_reject < result.n_reject  # some p-values lie between the two levels


def test_the_regressions_take_the_lags_and_the_deterministic_terms_asked_for() -> None:
    base = data.unitroot_by_unit(PANEL, "growth", sort="unit")
    more = data.unitroot_by_unit(PANEL, "growth", lags=2, sort="unit")
    trend = data.unitroot_by_unit(PANEL, "growth", deterministics="trend", sort="unit")
    assert more.lags == 2 and trend.deterministics == "trend"
    assert not np.allclose(more.statistic, base.statistic)
    assert not np.allclose(trend.statistic, base.statistic)
    assert (more.n_obs == base.n_obs - 1).all()


def test_a_sample_of_the_units_is_tested_and_the_combined_test_is_that_of_those_units() -> None:
    panel = synthetic_panel(40, 20, seed=2)
    result = data.unitroot_by_unit(panel, "growth", sample=9, seed=4, sort="unit")
    assert result.n_units == 9 and result.selection.strategy == "random"
    chosen = result.labels.tolist()
    theirs = panel.select(units=chosen).unit_root("growth", test="fisher", lags=1)
    assert result.combined == theirs.statistic
    assert chosen == theirs.details.index.tolist()
    assert data.unitroot_by_unit(synthetic_panel(150, 8, seed=2), "growth").n_units == 100


def test_highlighted_units_are_given_by_their_row_in_the_order_drawn() -> None:
    result = data.unitroot_by_unit(PANEL, "growth", highlight=["C03", "C07"])
    assert [result.labels[row] for row in result.highlight.tolist()] == ["C03", "C07"]


def test_the_frame_has_one_row_per_unit() -> None:
    frame = data.unitroot_by_unit(PANEL, "growth").to_frame()
    assert frame.columns.tolist() == ["statistic", "pvalue", "n_obs", "rejects"]
    assert len(frame) == 14 and frame.index.name == "unit"
    assert frame["rejects"].dtype == bool


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be 'statistic' or 'unit'"):
        data.unitroot_by_unit(PANEL, "growth", sort="name")  # type: ignore[arg-type]
    for bad in (0, 1, -0.1, 1.5, True, "5%"):
        with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
            data.unitroot_by_unit(PANEL, "growth", level=bad)  # type: ignore[arg-type]
    with pytest.raises(VizError, match="level doit être un nombre strictement entre 0 et 1"):
        data.unitroot_by_unit(PANEL, "growth", level=2, lang="fr")


def with_a_short_series() -> xt.PanelData:
    """Eight units seen 15 times, and Z seen three times: too short for the regression."""
    rng = np.random.default_rng(1)
    rows = [(f"U{i}", t, float(rng.normal())) for i in range(8) for t in range(1, 16)]
    rows += [("Z", t, float(rng.normal())) for t in (1, 2, 3)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_a_unit_without_a_statistic_is_left_out_and_counted() -> None:
    result = data.unitroot_by_unit(with_a_short_series(), "x")
    assert result.n_units == 8 and result.n_untested == 1 and "Z" not in result.labels.tolist()
    assert np.isfinite(result.statistic).all() and np.isfinite(result.pvalue).all()
    assert data.unitroot_by_unit(PANEL, "growth").n_untested == 0


def test_the_figure_has_nothing_to_draw_when_every_series_is_too_short() -> None:
    rows = [(u, t, float(t + i)) for i, u in enumerate("ABC") for t in range(1, 4)]
    short = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")
    with pytest.raises(xt.PyxtpanelError):  # pyxtpanel refuses when no unit can be tested
        data.unitroot_by_unit(short, "x")

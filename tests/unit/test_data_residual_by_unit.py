"""The computation behind ``residual_by_unit``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from pyxtpanel import run_test
from scipy import stats

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.residual_by_unit import DEFAULT_SAMPLE, SHORT_T

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)

#: Residuals of three units, each with mean 0.
RESIDUALS = {
    "a": [1.0, -2.0, 2.0, -1.0],
    "b": [0.5, -0.5, 1.0, -1.0],
    "c": [3.0, -3.0, 1.0, -1.0],
}


def hand_panel(shift: float = 0.0, extra: bool = False) -> xt.PanelData:
    rows = [(u, t + 1, e + shift) for u, values in RESIDUALS.items() for t, e in enumerate(values)]
    if extra:
        rows.append(("d", 1, 5.0))  # one residual only: the unit is left out
        rows.append(("a", 5, float("nan")))  # a missing residual is not counted
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "e"]), "id", "t")


def wald(groups: list[list[float]]) -> tuple[float, float]:
    """The modified Wald statistic and its p-value, from the formula of the test."""
    squares = [np.array(g) ** 2 for g in groups]
    s = np.array([q.mean() for q in squares])
    v = np.array([((q - q.mean()) ** 2).sum() / (len(q) * (len(q) - 1)) for q in squares])
    everything = np.concatenate([np.array(g) for g in groups])
    overall = ((everything - everything.mean()) ** 2).mean()
    statistic = float((((s - overall) ** 2) / v).sum())
    return statistic, float(stats.chi2.sf(statistic, len(groups)))


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.residual_by_unit(PANEL, "growth").variable == "growth"
    assert "residual_by_unit" in data.computation_names()


def test_the_spread_and_the_wald_statistic_are_written_by_hand() -> None:
    result = data.residual_by_unit(hand_panel(), "e")
    statistic, pvalue = wald(list(RESIDUALS.values()))
    assert result.statistic == pytest.approx(statistic) and result.pvalue == pytest.approx(pvalue)
    assert result.df == 3 and (result.n_tested, result.n_left_out, result.n_skipped) == (3, 0, 0)
    assert result.labels.tolist() == ["c", "a", "b"]  # the largest spread first
    np.testing.assert_allclose(result.sd, np.sqrt([5.0, 2.5, 0.625]))
    assert result.n_obs.tolist() == [4, 4, 4] and result.median_t == 4
    np.testing.assert_allclose(result.overall_sd, np.sqrt((5.0 + 2.5 + 0.625) / 3))
    assert result.contribution[1] == pytest.approx((2.5 - 8.125 / 3) ** 2 / 0.75)
    assert result.is_short and SHORT_T > 4


def test_the_statistic_is_that_of_pyxtpanel_on_the_same_residuals() -> None:
    result = data.residual_by_unit(PANEL, "growth")
    frame = PANEL.frame.dropna(subset=["growth"]).sort_values(["country", "year"])
    centred = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    sizes = frame.groupby("country").size().to_numpy()
    own = run_test("wald_groupwise", centred.to_numpy(), np.concatenate([[0], np.cumsum(sizes)]))
    assert result.statistic == pytest.approx(own.statistic)
    assert result.pvalue == pytest.approx(own.pvalue, rel=1e-9, abs=0)
    assert result.n_tested == 60 and result.median_t == float(np.median(sizes))
    np.testing.assert_allclose(np.sort(result.sd)[::-1], result.sd)


def test_within_removes_the_mean_of_each_unit_and_without_it_the_column_is_used_as_it_is() -> None:
    centred = data.residual_by_unit(hand_panel(), "e")
    shifted = data.residual_by_unit(hand_panel(shift=10.0), "e")
    assert shifted.statistic == pytest.approx(centred.statistic)
    raw = data.residual_by_unit(hand_panel(shift=10.0), "e", within=False)
    assert not raw.within and raw.sd[0] > 10 and raw.statistic != pytest.approx(centred.statistic)


def test_a_unit_with_one_residual_is_left_out_and_a_missing_one_is_not_counted() -> None:
    result = data.residual_by_unit(hand_panel(extra=True), "e")
    assert (result.n_tested, result.n_left_out) == (3, 1) and result.n_obs.tolist() == [4, 4, 4]
    assert result.statistic == pytest.approx(wald(list(RESIDUALS.values()))[0])


def test_the_test_uses_every_unit_but_only_some_are_drawn() -> None:
    big = synthetic_panel(200, 12, drop=0.0, seed=4)
    full = data.residual_by_unit(big, "growth", sample=200)
    few = data.residual_by_unit(big, "growth", sample=20, highlight=["C07"], seed=2)
    assert few.n_units in (20, 21)  # a highlighted unit is always drawn
    assert few.statistic == full.statistic and few.df == 200
    assert data.residual_by_unit(big, "growth").n_units == DEFAULT_SAMPLE
    assert few.selection.seed == 2 and few.highlight.size == 1


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="sort must be"):
        data.residual_by_unit(PANEL, "growth", sort="size")
    with pytest.raises(VizError, match="doit valoir"):
        data.residual_by_unit(PANEL, "growth", sort="size", lang="fr")
    one = xt.xtset(pd.DataFrame({"id": [1, 1, 2], "t": [1, 2, 1], "e": [1.0, 2.0, 3.0]}), "id", "t")
    with pytest.raises(VizError, match="needs at least 2 such units"):
        data.residual_by_unit(one, "e")
    constant = pd.DataFrame({"id": [1, 1, 2, 2], "t": [1, 2, 1, 2], "e": [1.0, -1.0, 2.0, -2.0]})
    with pytest.raises(VizError, match="not defined"):
        data.residual_by_unit(xt.xtset(constant, "id", "t"), "e")

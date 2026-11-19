"""The computation behind ``test_pvalues``: against ``run_test`` of ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.test_pvalues import DEFAULT_MAX_UNITS, DEFAULT_TESTS

BALANCED = synthetic_panel(60, 12, drop=0.0, seed=2)
HOLES = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.test_pvalues(HOLES, "growth").variable == "growth"
    assert "test_pvalues" in data.computation_names()


def test_the_p_values_are_those_of_run_test_on_a_balanced_panel() -> None:
    result = data.test_pvalues(BALANCED, "growth")
    assert result.names == DEFAULT_TESTS
    for i, name in enumerate(result.names):
        extra = {"lags": 1} if name in ("fisher", "cips") else {}
        own = xt.run_test(name, BALANCED, "growth", **extra)
        if np.isfinite(own.pvalue):
            assert result.ran[i] and result.pvalue[i] == own.pvalue
            assert result.statistic[i] == own.statistic
            assert result.statistic_names[i] == own.statistic_name
            assert result.reasons[i] == ""
        else:
            assert not result.ran[i] and np.isnan(result.pvalue[i])  # frees: no p-value
    assert result.titles[7] == "Pesaran CD test of cross-sectional dependence"
    assert result.nulls[7].startswith("the cross-section correlations are zero on average")


def test_a_test_that_cannot_run_is_kept_with_the_reason() -> None:
    result = data.test_pvalues(HOLES, "growth")
    ran = dict(zip(result.names, result.ran.tolist(), strict=True))
    assert ran["fisher"] and ran["pesaran_cd"] and ran["lm_cross_section"]
    assert not ran["hadri"] and not ran["levin_lin_chu"] and not ran["friedman"]
    reasons = dict(zip(result.names, result.reasons, strict=True))
    assert "strongly balanced panel" in reasons["hadri"]
    assert "consecutive observations" in reasons["cips"]
    assert result.n_run == 3 and result.rejects.tolist()[:1] == [True]
    assert not result.rejects[result.names.index("hadri")]
    frame = result.to_frame()
    assert frame.index.name == "test" and frame.loc["hadri", "reason"] == reasons["hadri"]


def test_the_tests_and_their_order_can_be_chosen() -> None:
    result = data.test_pvalues(BALANCED, "growth", tests=["Pesaran_CD", "hadri"])
    assert result.names == ("pesaran_cd", "hadri") and result.n_run == 2
    own = xt.run_test("hadri", BALANCED, "growth")
    assert result.pvalue[1] == own.pvalue and result.nulls[1] == own.null()


def test_the_level_decides_which_tests_reject() -> None:
    loose = data.test_pvalues(
        BALANCED, "growth", tests=["pesaran_cd", "lm_cross_section"], level=0.6
    )
    strict = data.test_pvalues(
        BALANCED, "growth", tests=["pesaran_cd", "lm_cross_section"], level=1e-6
    )
    assert loose.rejects.tolist() == [True, True] and strict.rejects.tolist() == [False, False]
    assert loose.n_reject == 2 and loose.level == 0.6


def test_the_hypotheses_come_in_the_language_asked() -> None:
    result = data.test_pvalues(BALANCED, "growth", tests=["pesaran_cd"], lang="fr")
    assert result.titles[0] == "Test CD de Pesaran de dépendance transversale"
    assert result.nulls[0].startswith("les corrélations entre unités sont nulles")


def test_a_large_panel_is_run_on_a_sample_of_units() -> None:
    big = synthetic_panel(500, 8, drop=0.0, seed=1)
    result = data.test_pvalues(big, "growth", tests=["pesaran_cd"])
    assert result.selection.n_shown == DEFAULT_MAX_UNITS and result.selection.n_total == 500
    sub = big.select(units=result.selection.labels.tolist())
    assert result.pvalue[0] == xt.run_test("pesaran_cd", sub, "growth").pvalue
    small = data.test_pvalues(big, "growth", tests=["pesaran_cd"], max_units=50, sample_seed=3)
    assert small.selection.n_shown == 50 and small.selection.seed == 3
    assert not data.test_pvalues(BALANCED, "growth", tests=["pesaran_cd"]).selection.is_partial


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="level must be"):
        data.test_pvalues(HOLES, "growth", level=1)
    with pytest.raises(VizError, match="level doit"):
        data.test_pvalues(HOLES, "growth", level=0, lang="fr")
    with pytest.raises(VizError, match="tests must be names of tests that take a panel"):
        data.test_pvalues(HOLES, "growth", tests=["hansen"])  # a test on arrays, not on a panel
    with pytest.raises(VizError, match="tests must be names"):
        data.test_pvalues(HOLES, "growth", tests=[])
    with pytest.raises(VizError, match="max_units must be"):
        data.test_pvalues(HOLES, "growth", max_units=2)
    with pytest.raises(VizError, match="none of the 1 tests could be run on 'growth'"):
        data.test_pvalues(HOLES, "growth", tests=["hadri"])
    with pytest.raises(VizError, match="DataFrame|PanelData"):
        data.test_pvalues(HOLES.frame, "growth")

"""The computation behind ``ecdf_by_group``: by hand, and against ``scipy``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.stats import ks_2samp

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data._group_values import group_samples
from pyxtviz.data.distributions.ecdf_by_group import MAX_POINTS

PANEL = synthetic_panel(60, 10, drop=0.1, seed=4)


def hand_panel() -> xt.PanelData:
    """Units 1 and 2 in group a (values 1..4 and 5..8), unit 3 in group b (values 10, 20, 30)."""
    rows = [(1, t, "a", float(t)) for t in range(1, 5)]
    rows += [(2, t, "a", float(t + 4)) for t in range(1, 5)]
    rows += [(3, t, "b", float(10 * t)) for t in range(1, 4)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.ecdf_by_group(PANEL, "growth", by="region").by == "region"
    assert "ecdf_by_group" in data.computation_names()


def test_the_distribution_functions_are_written_by_hand() -> None:
    result = data.ecdf_by_group(hand_panel(), "x", by="g")
    assert result.labels == ("a", "b") and result.n_obs.tolist() == [8, 3]
    assert result.x[0].tolist() == [1, 2, 3, 4, 5, 6, 7, 8]
    assert result.cdf[0].tolist() == [i / 8 for i in range(1, 9)]
    assert result.x[1].tolist() == [10, 20, 30] and result.cdf[1].tolist() == [1 / 3, 2 / 3, 1.0]
    assert result.median.tolist() == [4.5, 20.0] and result.n_units.tolist() == [2, 1]


def test_two_groups_give_the_kolmogorov_smirnov_statistic_of_scipy() -> None:
    result = data.ecdf_by_group(hand_panel(), "x", by="g")
    theirs = ks_2samp([1, 2, 3, 4, 5, 6, 7, 8], [10, 20, 30])
    assert result.ks_statistic == pytest.approx(theirs.statistic)
    assert result.ks_pvalue == pytest.approx(theirs.pvalue)
    three = data.ecdf_by_group(PANEL, "growth", by="region")
    assert three.ks_statistic is None and three.ks_pvalue is None  # three groups: no test


def test_periods_are_compared_by_naming_the_time_variable() -> None:
    result = data.ecdf_by_group(PANEL, "growth", by="year", time=(2000, 2001))
    first, second = (
        PANEL.frame.loc[PANEL.frame["year"] == y, "growth"].dropna().to_numpy()
        for y in (2000, 2001)
    )
    assert result.labels == (2000, 2001)
    assert result.x[0].tolist() == sorted(first) and result.x[1].tolist() == sorted(second)
    assert result.ks_statistic == pytest.approx(ks_2samp(first, second).statistic)


def test_a_large_group_is_thinned_but_keeps_both_ends() -> None:
    rng = np.random.default_rng(0)
    frame = pd.DataFrame({"id": np.arange(3_000), "t": 1, "g": "a", "x": rng.normal(size=3_000)})
    result = data.ecdf_by_group(xt.xtset(frame, "id", "t"), "x", by="g")
    assert result.x[0].size <= MAX_POINTS and result.cdf[0][-1] == 1.0
    assert result.x[0][0] == frame["x"].min() and result.x[0][-1] == frame["x"].max()
    assert np.all(np.diff(result.x[0]) >= 0) and np.all(np.diff(result.cdf[0]) > 0)


def test_the_groups_beyond_the_eighth_are_gathered() -> None:
    rows = [(u, 1, f"g{u:02d}", float(u)) for u in range(1, 13)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")
    samples = group_samples(panel, "x", "g", None)
    assert samples.n_groups == 9 and samples.labels[-1] is None and samples.pooled == 4
    assert sum(v.size for v in samples.values) == 12


def test_the_frame_has_a_row_per_point() -> None:
    frame = data.ecdf_by_group(hand_panel(), "x", by="g").to_frame()
    assert frame.columns.tolist() == ["group", "x", "cdf"] and len(frame) == 11


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        data.ecdf_by_group(PANEL, "growth")
    with pytest.raises(VizError, match="l'option 'by' est obligatoire"):
        data.ecdf_by_group(PANEL, "growth", lang="fr")

"""The computation behind ``cd_histogram``: by hand, against pandas and against ``cd_heatmap``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.diagnostics.cd_histogram import DEFAULT_SAMPLE, N_BINS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Four units over five periods; the correlations of the six pairs are 1, -1, -1 and 0.8."""
    series = {
        "A": [1.0, 2.0, 3.0, 4.0, 5.0],
        "B": [2.0, 4.0, 6.0, 8.0, 10.0],
        "C": [5.0, 4.0, 3.0, 2.0, 1.0],
        "D": [1.0, 3.0, 2.0, 5.0, 4.0],
    }
    rows = [(u, t + 1, v) for u, values in series.items() for t, v in enumerate(values)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.cd_histogram(PANEL, "growth").variable == "growth"
    assert "cd_histogram" in data.computation_names()


def test_the_pairs_the_bins_and_the_summary_are_written_by_hand() -> None:
    result = data.cd_histogram(hand_panel(), "x")
    # A and B +1, A and C -1, B and C -1, D with A and B +0.8, D with C -0.8
    assert result.n_units == 4 and result.n_pairs == result.n_possible_pairs == 6
    assert result.edges.size == N_BINS + 1 and result.edges[0] == -1 and result.edges[-1] == 1
    assert result.counts.sum() == 6
    assert result.counts[0] == 2 and result.counts[-1] == 1  # the two -1 and the +1
    assert result.counts[3:5].sum() == 1 and result.counts[35:37].sum() == 2  # -0.8 and 0.8 twice
    assert result.average == pytest.approx((1 - 1 - 1 + 0.8 + 0.8 - 0.8) / 6)
    assert result.average_abs == pytest.approx((3 + 3 * 0.8) / 6)
    assert result.share_positive == pytest.approx(0.5)


def test_the_correlations_of_the_highlighted_units_are_kept_apart() -> None:
    result = data.cd_histogram(hand_panel(), "x", highlight=["A", "D"])
    assert result.highlight_labels.tolist() == ["A", "D"]
    np.testing.assert_allclose(result.highlight_corr[0], [1.0, -1.0, 0.8])  # with B, C and D
    np.testing.assert_allclose(result.highlight_corr[1], [0.8, 0.8, -0.8])  # with A, B and C
    assert data.cd_histogram(hand_panel(), "x").highlight_corr.shape == (0, 3)


def test_the_counts_are_those_of_pandas_and_the_statistic_that_of_cd_heatmap() -> None:
    result = data.cd_histogram(PANEL, "growth")
    wide = PANEL.frame.pivot(index="year", columns="country", values="growth")
    corr = wide.corr(min_periods=3).to_numpy()
    upper = corr[np.triu_indices(60, k=1)]
    expected = np.histogram(upper[np.isfinite(upper)], bins=result.edges)[0]
    np.testing.assert_array_equal(result.counts, expected)
    heat = data.cd_heatmap(PANEL, "growth")
    assert (
        result.cd == pytest.approx(heat.dependence.cd) and result.pvalue == heat.dependence.pvalue
    )
    assert result.average == pytest.approx(float(np.nanmean(upper)))
    assert result.to_frame()["pairs"].sum() == result.n_pairs


def test_a_large_panel_is_sampled_and_the_sample_can_be_chosen() -> None:
    big = synthetic_panel(400, 8, drop=0.0, seed=1)
    result = data.cd_histogram(big, "growth")
    assert result.n_units == DEFAULT_SAMPLE and result.selection.n_total == 400
    assert result.n_pairs == DEFAULT_SAMPLE * (DEFAULT_SAMPLE - 1) // 2
    assert data.cd_histogram(big, "growth", sample=50).n_units == 50
    assert data.cd_histogram(big, "growth", sample=50, seed=3).selection.seed == 3


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="min_overlap"):
        data.cd_histogram(PANEL, "growth", min_overlap=1)
    with pytest.raises(VizError, match="min_overlap"):
        data.cd_histogram(PANEL, "growth", min_overlap=1, lang="fr")
    with pytest.raises(VizError):
        data.cd_histogram(PANEL, "growth", units=["C01", "C02"])  # fewer than three units

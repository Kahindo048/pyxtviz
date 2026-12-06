"""The computation behind ``density_compare``: against ``scipy`` and by hand."""

from __future__ import annotations

import numpy as np
import pytest
import pyxtpanel as xt
from scipy.stats import gaussian_kde

from _compat import integral
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data._density import silverman
from pyxtviz.data.distributions.density_compare import MAX_COMPARED

PANEL = synthetic_panel(60, 10, drop=0.1, seed=4)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.density_compare(PANEL, "growth", by="region").by == "region"
    assert "density_compare" in data.computation_names()


def test_each_curve_is_the_density_of_the_values_of_its_group_with_one_bandwidth() -> None:
    result = data.density_compare(PANEL, "growth", by="region")
    assert result.labels == ("Centre", "North", "South")
    pooled = PANEL.frame["growth"].dropna().to_numpy()
    assert result.bandwidth == pytest.approx(silverman(pooled))
    for row, region in enumerate(result.labels):
        values = PANEL.frame.loc[PANEL.frame["region"] == region, "growth"].dropna().to_numpy()
        assert result.n_obs[row] == values.size
        assert result.median[row] == pytest.approx(np.median(values))
        assert result.mean[row] == pytest.approx(values.mean())
        theirs = gaussian_kde(values, bw_method=result.bandwidth / values.std(ddof=1))(result.grid)
        assert np.abs(result.density[row] - theirs).max() < 0.02 * theirs.max() + 0.005
        assert integral(result.density[row], result.grid) == pytest.approx(1.0, abs=0.03)


def test_two_groups_have_an_overlap_between_zero_and_one() -> None:
    same = data.density_compare(PANEL, "growth", by="year", time=(2000, 2001))
    assert same.overlap is not None and 0.5 < same.overlap < 1.0
    area = integral(np.minimum(same.density[0], same.density[1]), same.grid)
    assert same.overlap == pytest.approx(area)
    assert data.density_compare(PANEL, "growth", by="region").overlap is None  # three groups


def test_two_groups_far_apart_do_not_overlap() -> None:
    import pandas as pd

    rng = np.random.default_rng(0)
    frame = pd.DataFrame(
        {
            "id": np.arange(400),
            "t": 1,
            "g": np.repeat(["a", "b"], 200),
            "x": np.concatenate([rng.normal(0, 1, 200), rng.normal(50, 1, 200)]),
        }
    )
    far = data.density_compare(xt.xtset(frame, "id", "t"), "x", by="g")
    assert far.overlap is not None and far.overlap < 0.01


def test_at_most_four_groups_are_told_apart() -> None:
    result = data.density_compare(PANEL, "growth", by="year")
    assert len(result.labels) == MAX_COMPARED + 1 and result.labels[-1] is None
    assert result.pooled == 10 - MAX_COMPARED
    assert int(result.n_obs.sum()) == int(PANEL.frame["growth"].notna().sum())


def test_the_frame_has_a_row_per_group() -> None:
    frame = data.density_compare(PANEL, "growth", by="region").to_frame()
    assert frame.index.tolist() == ["Centre", "North", "South"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        data.density_compare(PANEL, "growth")
    with pytest.raises(VizError, match="l'option 'by' est obligatoire"):
        data.density_compare(PANEL, "growth", lang="fr")

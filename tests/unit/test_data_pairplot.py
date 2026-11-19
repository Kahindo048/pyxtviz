"""The computation behind ``pairplot``: against ``xtcorr``, numpy and the between scatter."""

from __future__ import annotations

import numpy as np
import pytest
import pyxtpanel as xt
from tools import galerie

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError, VizWarning
from pyxtviz.data.relations.pairplot import AUTO_VARIABLES, BINS, MAX_POINTS

GALLERY = xt.xtset(galerie.gallery_panel(), "country", "year")
NAMES = ["growth", "income", "wage", "trade"]


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.pairplot(GALLERY, NAMES).names == tuple(NAMES)
    assert "pairplot" in data.computation_names()


def test_the_correlations_are_those_of_xtcorr_of_pyxtpanel() -> None:
    ours, theirs = data.pairplot(GALLERY, NAMES), GALLERY.xtcorr(NAMES)
    for kind in ("overall", "between", "within"):
        np.testing.assert_allclose(ours.corr[kind], theirs.corr[kind].to_numpy(), equal_nan=True)
        np.testing.assert_allclose(ours.n[kind], theirs.n[kind].to_numpy())


def test_the_unit_means_are_those_of_the_between_scatter_below_the_diagonal() -> None:
    result = data.pairplot(GALLERY, NAMES)
    assert sorted(result.between) == [(i, j) for i in range(4) for j in range(i)]
    for (i, j), (x, y) in result.between.items():
        reference = data.scatter(GALLERY, NAMES[j], NAMES[i]).between  # the same pair
        np.testing.assert_allclose(x, reference.x)
        np.testing.assert_allclose(y, reference.y)


def test_the_histograms_count_every_observed_value_of_each_variable() -> None:
    result = data.pairplot(GALLERY, NAMES)
    assert result.hist_counts.shape == (4, BINS) and result.hist_edges.shape == (4, BINS + 1)
    frame = GALLERY.frame
    for j, name in enumerate(NAMES):
        seen = frame[name].dropna().to_numpy()
        counts, edges = np.histogram(seen, bins=BINS)
        np.testing.assert_array_equal(result.hist_counts[j], counts)
        np.testing.assert_allclose(result.hist_edges[j], edges)
        assert result.hist_counts[j].sum() == seen.size


def test_a_small_panel_draws_every_observation() -> None:
    result = data.pairplot(GALLERY, NAMES)
    assert result.n_obs == len(GALLERY.frame) == result.n_drawn and not result.sampled
    assert result.sample.shape == (result.n_obs, 4)


def test_a_large_panel_draws_a_reproducible_sample_but_computes_on_every_row() -> None:
    panel = synthetic_panel(2_500, 10, seed=3)  # 25 000 rows
    first, again = (
        data.pairplot(panel, ["growth", "income"]),
        data.pairplot(panel, ["growth", "income"]),
    )
    assert first.sampled and first.n_drawn == MAX_POINTS and first.n_obs == 25_000
    np.testing.assert_array_equal(first.sample, again.sample)
    assert first.hist_counts[0].sum() == 25_000  # the histogram counts all the rows
    expected = np.corrcoef(panel.frame["growth"], panel.frame["income"])[0, 1]
    assert first.corr["overall"][0, 1] == pytest.approx(expected)


def test_without_variables_at_most_five_that_change_are_chosen_with_a_warning() -> None:
    assert AUTO_VARIABLES == 5
    with pytest.warns(VizWarning, match="chosen among"):
        result = data.pairplot(GALLERY)
    assert result.automatic and len(result.names) == 5 and result.names[0] == "growth"


def test_fewer_than_two_variables_is_refused_with_the_count() -> None:
    with pytest.raises(VizError, match="at least two variables, got 1"):
        data.pairplot(GALLERY, ["growth"])


def test_the_table_and_the_frozen_result() -> None:
    result = data.pairplot(GALLERY, NAMES)
    frame = result.to_frame()
    assert frame.index.names == ["kind", "variable"] and len(frame) == 12
    with pytest.raises(AttributeError):
        result.n_obs = 3  # type: ignore[misc]

"""The computation behind the figure ``distribution``, compared with ``xtsum`` of pyxtpanel."""

from __future__ import annotations

import numpy as np
import pytest
import pyxtpanel as xt

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.distributions.distribution import check_style, split_variation

PANEL = unbalanced_panel()


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.distribution(PANEL, "x").variable == "x"
    assert callable(data.distribution)  # the function, not a package
    from pyxtviz.data.distributions.distribution import distribution

    assert data.distribution is distribution


def test_no_folder_of_data_is_named_like_a_computation() -> None:
    """A package of that name would hide the computation (or be hidden), by import order."""
    from pathlib import Path

    folders = {p.name for p in Path(data.__file__).parent.iterdir() if p.is_dir()}
    assert not folders & set(data.computation_names())


def test_the_between_sample_has_one_mean_per_unit_and_the_within_one_value_per_observation() -> (
    None
):
    result = data.distribution(PANEL, "x")
    assert result.n_units == PANEL.n_units and result.n_obs == PANEL.n_obs
    means = PANEL.frame.groupby("id")["x"].mean().to_numpy()
    np.testing.assert_allclose(result.between, means)
    overall = PANEL.frame["x"].mean()
    np.testing.assert_allclose(result.within.mean(), overall)  # the within values keep the mean


def test_the_standard_deviations_are_those_of_xtsum() -> None:
    result = data.distribution(PANEL, "x")
    sd = PANEL.xtsum("x").scalars.loc["x"]
    np.testing.assert_allclose(result.sd_between, sd["sd_b"])
    np.testing.assert_allclose(result.sd_within, sd["sd_w"])


def test_missing_values_are_left_out_of_both_samples() -> None:
    values = np.array([1.0, np.nan, 3.0, 5.0])
    unit = np.array([0, 0, 1, 1])
    between, within = split_variation(values, unit, 2)
    assert between.tolist() == [1.0, 4.0] and within.size == 3
    assert within.tolist() == pytest.approx([1.0 - 1.0 + 3.0, 3.0 - 4.0 + 3.0, 5.0 - 4.0 + 3.0])


def test_a_unit_with_no_value_has_no_point_and_an_empty_variable_has_no_sd() -> None:
    between, within = split_variation(np.array([np.nan, 2.0]), np.array([0, 1]), 3)
    assert between.tolist() == [2.0] and within.tolist() == [2.0]
    empty = data.distribution(xt.xtset(PANEL.frame.assign(x=float("nan")), "id", "t"), "x")
    assert empty.between.size == 0 and np.isnan(empty.sd_between) and np.isnan(empty.sd_within)


def test_the_result_tabulates_both_samples_in_long_form() -> None:
    table = data.distribution(PANEL, "x").to_frame()
    assert list(table.columns) == ["part", "value"]
    assert (table["part"] == "between").sum() == PANEL.n_units
    assert (table["part"] == "within").sum() == PANEL.n_obs


def test_a_term_and_a_chosen_variable_are_supported() -> None:
    assert data.distribution(PANEL, "D.x").variable == "D.x"
    with pytest.warns(Warning, match="chosen among"):
        assert data.distribution(PANEL).automatic


def test_a_bad_style_or_bins_is_refused_in_both_languages() -> None:
    assert check_style("box", 10, None) == "box"
    with pytest.raises(VizError, match="style must be 'hist' or 'box'"):
        check_style("violin", 10, "en")
    with pytest.raises(VizError, match="style doit valoir"):
        check_style("violin", 10, "fr")
    for bad in (0, -3, 2.5, True, "10"):
        with pytest.raises(VizError, match="bins"):
            check_style("hist", bad, "en")

"""The computation behind the figure ``t_distribution``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pytest
from tools import galerie

from _panels import gap_panel, hand_panel, synthetic_panel, unbalanced_panel
from pyxtviz import data

PANEL = gap_panel()  # T_i = 6, 4, 4, 4, 4, 4 over a calendar of 6 periods


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.t_distribution(PANEL).n_units == 6
    assert "t_distribution" in data.computation_names()


def test_the_counts_and_measures_are_computed_by_hand() -> None:
    result = data.t_distribution(PANEL)
    assert result.observed.tolist() == [4, 6] and result.units.tolist() == [5, 1]
    assert (result.n_periods, result.n_obs, result.t_min, result.t_max) == (6, 26, 4, 6)
    assert result.t_mean == pytest.approx(26 / 6)
    assert result.t_harmonic == pytest.approx(6 / (1 / 6 + 5 / 4))
    assert result.gamma == pytest.approx(6 / ((26 / 6) * (1 / 6 + 5 / 4)))  # 0.97738
    assert result.nu == pytest.approx(1 / (6 * (36 + 5 * 16) / 26**2))  # 0.97126
    assert result.fill_rate == pytest.approx(26 / 36) and not result.balanced


def test_the_table_gives_the_distance_from_a_balanced_panel() -> None:
    frame = data.t_distribution(PANEL).to_frame()
    assert frame.index.name == "periods_observed" and frame.index.tolist() == [4, 6]
    assert frame["units"].tolist() == [5, 1] and frame["missing"].tolist() == [2, 0]
    assert frame["share"].tolist() == pytest.approx([5 / 6, 1 / 6])


def test_a_balanced_panel_has_gamma_and_nu_of_one() -> None:
    result = data.t_distribution(synthetic_panel(8, 5))
    assert result.balanced and result.observed.tolist() == [5] and result.units.tolist() == [8]
    assert result.gamma == pytest.approx(1.0) and result.nu == pytest.approx(1.0)
    assert result.fill_rate == 1.0


@pytest.mark.parametrize("which", ["gap", "hand", "unbalanced", "gallery"])
def test_the_measures_are_those_of_pyxtpanel(which: str) -> None:
    import pyxtpanel as xt

    panel = {
        "gap": PANEL,
        "hand": hand_panel(),
        "unbalanced": unbalanced_panel(),
        "gallery": xt.xtset(galerie.gallery_panel(), "country", "year"),
    }[which]
    ours, theirs = data.t_distribution(panel), panel.unbalancedness()
    assert ours.gamma == pytest.approx(theirs.gamma) and ours.nu == pytest.approx(theirs.nu)
    assert (ours.n_units, ours.n_obs, ours.n_periods) == (
        theirs.n_units,
        theirs.n_obs,
        theirs.n_periods,
    )
    assert ours.t_mean == pytest.approx(theirs.t_mean)
    assert ours.t_harmonic == pytest.approx(theirs.t_harmonic)
    assert (ours.t_min, ours.t_max) == (theirs.t_min, theirs.t_max)
    assert ours.fill_rate == pytest.approx(theirs.fill_rate)
    counts = panel.frame.groupby(panel.id_name).size()
    np.testing.assert_array_equal(ours.units.sum(), counts.size)
    assert dict(zip(ours.observed.tolist(), ours.units.tolist(), strict=True)) == (
        counts.value_counts().to_dict()
    )


def test_the_result_is_frozen() -> None:
    result = data.t_distribution(PANEL)
    with pytest.raises(AttributeError):
        result.gamma = 1.0  # type: ignore[misc]

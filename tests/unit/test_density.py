"""The kernel density estimate on a grid: against ``scipy`` and by hand."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.stats import gaussian_kde

from _compat import integral
from pyxtviz.data._density import GRID_POINTS, density, grid_for, silverman


def test_the_bandwidth_is_the_rule_of_silverman() -> None:
    values = np.random.default_rng(0).normal(size=400)
    sd = values.std(ddof=1)
    q1, q3 = np.percentile(values, [25, 75])
    assert silverman(values) == pytest.approx(0.9 * min(sd, (q3 - q1) / 1.34) * 400**-0.2)
    assert silverman(np.full(10, 3.0)) == 1.0  # no spread: a bandwidth of 1


def test_the_estimate_is_that_of_scipy_within_the_error_of_the_counting() -> None:
    values = np.random.default_rng(1).normal(size=5_000)
    h = silverman(values)
    grid = grid_for(values, h)
    ours = density(values, grid, h)
    theirs = gaussian_kde(values, bw_method=h / values.std(ddof=1))(grid)
    assert grid.size == GRID_POINTS
    assert np.abs(ours - theirs).max() < 0.005 * theirs.max()
    assert integral(ours, grid) == pytest.approx(1.0, abs=1e-3)


def test_a_wide_kernel_on_a_short_grid_keeps_the_length_of_the_grid() -> None:
    values = np.array([0.0, 1.0, 2.0])
    grid = np.linspace(-1.0, 3.0, 8)
    assert density(values, grid, bandwidth=5.0).shape == (8,)  # the kernel is longer than the grid


def test_one_value_gives_one_hump_centred_on_it() -> None:
    grid = np.linspace(-5, 5, 201)
    estimate = density(np.array([1.0]), grid, bandwidth=0.5)
    assert grid[np.argmax(estimate)] == pytest.approx(1.0, abs=0.05)
    assert estimate.max() == pytest.approx(1 / (0.5 * np.sqrt(2 * np.pi)), rel=0.05)


def test_nonsense_is_refused() -> None:
    grid = np.linspace(0, 1, 10)
    with pytest.raises(ValueError, match="non-empty sample"):
        density(np.empty(0), grid)
    with pytest.raises(ValueError, match="positive"):
        density(np.array([1.0, 2.0]), grid, bandwidth=0.0)

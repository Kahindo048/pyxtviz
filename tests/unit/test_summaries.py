"""Quantiles, intervals by period and smaller grids (C.4.2), against numpy and by hand."""

from __future__ import annotations

import numpy as np
import pytest

from pyxtviz.data._summaries import period_mean_interval, period_quantiles, reduce_grid

NAN = np.nan


def test_the_quantiles_of_each_period_are_those_of_numpy_on_a_random_panel() -> None:
    rng = np.random.default_rng(4)
    positions = rng.integers(0, 6, size=3_000)
    values = rng.normal(size=3_000)
    values[rng.random(3_000) < 0.1] = NAN
    periods, result = period_quantiles(positions, values, (0.1, 0.5, 0.9))
    assert list(periods) == list(range(6))
    for i, period in enumerate(periods):
        rows = values[(positions == period) & ~np.isnan(values)]
        assert result[i] == pytest.approx(np.quantile(rows, (0.1, 0.5, 0.9)))


def test_a_period_without_a_value_has_nan_quantiles_and_a_mask_restricts_the_rows() -> None:
    positions = np.array([0, 0, 0, 1, 1, 2])
    values = np.array([1.0, 2.0, 3.0, 10.0, NAN, NAN])
    periods, result = period_quantiles(positions, values, (0.5,))
    assert list(periods) == [0, 1, 2]
    assert result[:, 0].tolist()[:2] == [2.0, 10.0] and np.isnan(result[2, 0])
    _, restricted = period_quantiles(
        positions, values, (0.5,), mask=np.array([1, 0, 1, 1, 1, 1], bool)
    )
    assert restricted[0, 0] == 2.0  # the median of 1 and 3


def test_the_default_quantiles_are_the_quartiles() -> None:
    periods, result = period_quantiles(np.zeros(5, int), np.array([1.0, 2.0, 3.0, 4.0, 5.0]))
    assert result.shape == (1, 3) and result[0].tolist() == [2.0, 3.0, 4.0]


def test_a_probability_outside_zero_one_is_refused() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        period_quantiles(np.zeros(2, int), np.ones(2), (1.5,))


def test_the_interval_of_the_mean_is_computed_by_hand() -> None:
    periods, mean, low, high = period_mean_interval(
        np.array([0, 0, 0, 1, 2, 2]), np.array([1.0, 2.0, 3.0, 5.0, NAN, NAN])
    )
    half = 1.959964 / np.sqrt(3)  # s = 1, n = 3, z of 95 %
    assert mean[0] == 2.0 and low[0] == pytest.approx(2 - half, abs=1e-5)
    assert high[0] == pytest.approx(2 + half, abs=1e-5)
    assert mean[1] == 5.0 and np.isnan(low[1]) and np.isnan(high[1])  # one value: no interval
    assert np.isnan([mean[2], low[2], high[2]]).all()  # no value at all


def test_a_lower_level_gives_a_narrower_interval() -> None:
    values = np.arange(1.0, 21.0)
    wide = period_mean_interval(np.zeros(20, int), values, 0.95)
    narrow = period_mean_interval(np.zeros(20, int), values, 0.5)
    assert (wide[3][0] - wide[2][0]) > (narrow[3][0] - narrow[2][0]) > 0
    # z of 50 % is 0.6745
    assert narrow[3][0] - narrow[1][0] == pytest.approx(
        0.6744898 * values.std(ddof=1) / np.sqrt(20), abs=1e-6
    )


@pytest.mark.parametrize("level", [0.0, 1.0, 1.5, -0.1])
def test_the_level_of_the_interval_must_be_strictly_between_zero_and_one(level: float) -> None:
    with pytest.raises(ValueError, match="strictly between"):
        period_mean_interval(np.zeros(3, int), np.ones(3), level)


def block_mean_by_hand(grid: np.ndarray, rows: int, columns: int) -> np.ndarray:
    n_r, n_c = grid.shape
    out = np.full((-(-n_r // rows), -(-n_c // columns)), NAN)
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            cells = grid[i * rows : (i + 1) * rows, j * columns : (j + 1) * columns]
            if (~np.isnan(cells)).any():
                out[i, j] = np.nanmean(cells)
    return out


def test_the_blocks_of_a_grid_with_missing_cells_are_the_mean_of_the_observed_ones() -> None:
    rng = np.random.default_rng(1)
    grid = rng.normal(size=(11, 7))
    grid[rng.random(grid.shape) < 0.3] = NAN
    grid[0:4, 0:3] = NAN  # a whole block without a value
    got = reduce_grid(grid, 3, 3)
    assert (got.row_block, got.column_block) == (
        4,
        3,
    )  # 11 rows in 3: blocks of 4; 7 columns in 3: 3
    np.testing.assert_allclose(got.values, block_mean_by_hand(grid, 4, 3), equal_nan=True)
    assert np.isnan(got.values[0, 0]) and got.reduced


def test_max_and_min_ignore_missing_cells() -> None:
    grid = np.array([[1.0, NAN], [5.0, 2.0], [NAN, NAN], [NAN, 7.0]])
    top, bottom = reduce_grid(grid, 2, 2, "max"), reduce_grid(grid, 2, 2, "min")
    assert top.values.tolist() == [[5.0, 2.0], [NAN, 7.0]] or np.array_equal(
        top.values, [[5.0, 2.0], [NAN, 7.0]], equal_nan=True
    )
    assert (top.row_block, top.column_block) == (2, 1)
    assert np.array_equal(bottom.values, [[1.0, 2.0], [NAN, 7.0]], equal_nan=True)


def test_a_grid_that_fits_is_returned_as_it_is() -> None:
    grid = np.arange(12.0).reshape(4, 3)
    got = reduce_grid(grid, 10, 10)
    assert not got.reduced and np.array_equal(got.values, grid)
    assert (got.n_rows, got.n_columns) == (4, 3)


def test_a_hundred_thousand_units_fit_in_a_thousand_rows_and_keep_their_mean() -> None:
    grid = np.random.default_rng(0).normal(size=(100_000, 10))
    got = reduce_grid(grid, 1_000, 10)
    assert got.values.shape == (1_000, 10) and got.row_block == 100
    assert got.values.mean() == pytest.approx(
        grid.mean(), abs=1e-9
    )  # equal blocks: same overall mean


def test_the_arguments_of_reduce_grid_are_checked() -> None:
    with pytest.raises(ValueError, match="two-dimensional"):
        reduce_grid(np.zeros(5), 2, 2)
    with pytest.raises(ValueError, match="at least 1"):
        reduce_grid(np.zeros((2, 2)), 0, 2)
    with pytest.raises(ValueError, match="how must be"):
        reduce_grid(np.zeros((2, 2)), 1, 1, "median")  # type: ignore[arg-type]

"""The least-squares lines of each unit, taken for the whole panel at once."""

from __future__ import annotations

import numpy as np
import pytest

from pyxtviz.data._slopes import MIN_OBS, ols_line, unit_lines

NAN = np.nan


def test_each_unit_gets_the_line_of_numpy() -> None:
    rng = np.random.default_rng(0)
    unit = np.repeat(np.arange(6), 10)
    x = rng.normal(size=60)
    y = (unit + 1) * x + rng.normal(scale=0.1, size=60)
    fits = unit_lines(x, y, unit, 6)
    for u in range(6):
        slope, intercept = np.polyfit(x[unit == u], y[unit == u], 1)
        assert fits.slope[u] == pytest.approx(slope) and fits.intercept[u] == pytest.approx(
            intercept
        )
        assert fits.n[u] == 10 and fits.mean_x[u] == pytest.approx(x[unit == u].mean())
    assert fits.valid.all()


def test_a_unit_with_too_few_rows_or_no_variation_has_no_slope() -> None:
    unit = np.array([0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2])
    x = np.array([1.0, 2, 3, 1, 2, 3, 4, 5, 5, 5, 5])
    y = np.array([1.0, 2, 3, 2, 4, 6, 8, 1, 2, 3, 4])
    fits = unit_lines(x, y, unit, 4)
    assert np.isnan(fits.slope[0]) and fits.n[0] == 3 < MIN_OBS  # three rows
    assert fits.slope[1] == pytest.approx(2.0) and fits.intercept[1] == pytest.approx(
        0.0, abs=1e-12
    )
    assert np.isnan(fits.slope[2])  # x does not vary
    assert fits.n[3] == 0 and np.isnan(fits.mean_x[3]) and not fits.valid[3]


def test_rows_with_a_missing_value_are_not_used() -> None:
    unit = np.zeros(6, dtype=np.int64)
    x = np.array([1.0, 2, 3, 4, 5, NAN])
    y = np.array([2.0, 4, NAN, 8, 10, 12])
    fits = unit_lines(x, y, unit, 1, min_obs=2)
    assert fits.n[0] == 4 and fits.slope[0] == pytest.approx(2.0)


def test_the_line_of_ols_line_has_the_standard_error_of_the_textbook() -> None:
    x = np.array([1.0, 2, 3, 4, 5])
    y = np.array([2.1, 3.9, 6.2, 7.8, 10.1])
    slope, intercept, se, n = ols_line(x, y)
    expected = np.polyfit(x, y, 1)
    assert slope == pytest.approx(expected[0]) and intercept == pytest.approx(expected[1])
    resid = y - (intercept + slope * x)
    assert se == pytest.approx(np.sqrt(np.sum(resid**2) / 3 / np.sum((x - 3) ** 2))) and n == 5


def test_two_points_or_no_variation_have_no_line() -> None:
    assert np.isnan(ols_line(np.array([1.0, 2.0]), np.array([1.0, 2.0]))[0])
    assert np.isnan(ols_line(np.array([1.0, 1.0, 1.0]), np.array([1.0, 2.0, 3.0]))[0])

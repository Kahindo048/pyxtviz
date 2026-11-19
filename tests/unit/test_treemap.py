"""The squarified treemap layout: areas, no overlap, and a rectangle filled to the last corner."""

from __future__ import annotations

import numpy as np
import pytest

from pyxtviz.data._treemap import squarify


def test_one_value_fills_the_whole_rectangle() -> None:
    np.testing.assert_allclose(squarify(np.array([5.0]), 1, 2, 4, 3), [[1, 2, 4, 3]])
    assert squarify(np.array([])).shape == (0, 4)


def test_two_equal_values_split_the_rectangle_in_two_halves() -> None:
    boxes = squarify(np.array([1.0, 1.0]), 0, 0, 2, 1)
    np.testing.assert_allclose(boxes, [[0, 0, 1, 1], [1, 0, 1, 1]])


def test_the_areas_are_proportional_to_the_values_and_fill_the_rectangle() -> None:
    rng = np.random.default_rng(0)
    values = np.sort(rng.pareto(2.0, size=40) + 1.0)[::-1]
    boxes = squarify(values, 0.0, 0.0, 3.0, 2.0)
    areas = boxes[:, 2] * boxes[:, 3]
    np.testing.assert_allclose(areas / areas.sum(), values / values.sum())
    assert areas.sum() == pytest.approx(6.0)
    assert boxes[:, 0].min() >= -1e-12 and (boxes[:, 0] + boxes[:, 2]).max() <= 3.0 + 1e-9
    assert boxes[:, 1].min() >= -1e-12 and (boxes[:, 1] + boxes[:, 3]).max() <= 2.0 + 1e-9


def test_no_two_rectangles_overlap() -> None:
    values = np.array([6.0, 6.0, 4.0, 3.0, 2.0, 2.0, 1.0])
    boxes = squarify(values, 0, 0, 6, 4)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            xi, yi, wi, hi = boxes[i]
            xj, yj, wj, hj = boxes[j]
            overlap_x = min(xi + wi, xj + wj) - max(xi, xj)
            overlap_y = min(yi + hi, yj + hj) - max(yi, yj)
            assert overlap_x <= 1e-9 or overlap_y <= 1e-9


def test_the_shapes_are_much_closer_to_squares_than_slices() -> None:
    # areas 6 6 4 3 2 2 1 in a 6 x 4 rectangle; slices of the full height would reach 16
    boxes = squarify(np.array([6.0, 6.0, 4.0, 3.0, 2.0, 2.0, 1.0]), 0, 0, 6, 4)
    ratios = np.maximum(boxes[:, 2] / boxes[:, 3], boxes[:, 3] / boxes[:, 2])
    assert ratios.max() < 3.0
    np.testing.assert_allclose(boxes[0], [0, 0, 3, 2])  # the largest: the first column


def test_nonsense_is_refused() -> None:
    with pytest.raises(ValueError, match="strictly positive"):
        squarify(np.array([1.0, 0.0]))
    with pytest.raises(ValueError, match="strictly positive"):
        squarify(np.array([1.0]), 0, 0, 0, 1)

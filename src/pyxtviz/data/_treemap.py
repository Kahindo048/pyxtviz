"""Squarified treemap layout (layer 3).

Cut a rectangle in as many rectangles as there are values, each with an area proportional to its
value and, as far as possible, a shape close to a square (the algorithm of Bruls, Huizing and van
Wijk, 2000).  Pure ``numpy``: the figure draws the rectangles it is given.
"""

from __future__ import annotations

import numpy as np
from pyxtpanel.extend import FloatArray

__all__ = ["squarify"]


def _worst(row: list[float], side: float) -> float:
    """Return the worst aspect ratio of the rectangles of a row laid along a side of this length."""
    total = sum(row)
    return max(side * side * max(row) / (total * total), total * total / (side * side * min(row)))


def squarify(
    values: FloatArray, x: float = 0.0, y: float = 0.0, width: float = 1.0, height: float = 1.0
) -> FloatArray:
    """Lay out rectangles with areas proportional to ``values`` inside a rectangle.

    Parameters
    ----------
    values
        Strictly positive values (sorted from the largest to the smallest gives the best shapes;
        the layout keeps the order given).
    x, y
        Lower left corner of the rectangle to fill.
    width, height
        Its size.

    Returns
    -------
    numpy.ndarray
        ``(len(values), 4)``: ``x``, ``y``, ``width``, ``height`` of the rectangle of each value.
        They do not overlap and their union is the rectangle.

    Raises
    ------
    ValueError
        If a value is not strictly positive, or the rectangle has no area.
    """
    values = np.asarray(values, dtype=float)
    if values.size == 0:
        return np.zeros((0, 4))
    if not np.all(values > 0) or not width > 0 or not height > 0:
        raise ValueError("values must be strictly positive and the rectangle must have an area")
    areas = values / values.sum() * width * height
    out = np.zeros((values.size, 4))
    left, bottom, w, h = x, y, width, height
    i = 0
    while i < values.size:
        side = min(w, h)
        row = [float(areas[i])]
        j = i + 1
        while j < values.size and _worst([*row, float(areas[j])], side) <= _worst(row, side):
            row.append(float(areas[j]))
            j += 1
        total = sum(row)
        if w >= h:  # a column along the left side
            column = total / h
            cursor = bottom
            for k, area in enumerate(row):
                step = area / column
                out[i + k] = (left, cursor, column, step)
                cursor += step
            left += column
            w -= column
        else:  # a row along the bottom side
            band = total / w
            cursor = left
            for k, area in enumerate(row):
                step = area / band
                out[i + k] = (cursor, bottom, step, band)
                cursor += step
            bottom += band
            h -= band
        i = j
    return out

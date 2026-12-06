"""Small differences between the oldest and the newest library versions the CI tests.

The tests read what a figure drew; a few accessors exist only from a recent matplotlib, numpy or
pandas (the minimum versions of ``pyproject.toml`` are tested too), so each is read here in a way
that works on all of them.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import Patch


def integral(y: Any, x: Any) -> float:
    """Area under ``y(x)`` by the trapezoid rule (``np.trapezoid`` exists from numpy 2.0 only)."""
    y, x = np.asarray(y, dtype=float), np.asarray(x, dtype=float)
    return float(np.sum(np.diff(x) * (y[1:] + y[:-1])) / 2)


def suptitle(fig: Figure) -> str:
    """Text of the figure's title (``Figure.get_suptitle`` exists from matplotlib 3.8)."""
    text = fig._suptitle
    return "" if text is None else str(text.get_text())


def supylabel(fig: Figure) -> str:
    """Text of the figure's y label (``Figure.get_supylabel`` exists from matplotlib 3.8)."""
    text = fig._supylabel
    return "" if text is None else str(text.get_text())


def box(patch: Patch) -> tuple[float, float, float, float]:
    """The ``(x, y, width, height)`` of a band drawn by ``axvspan`` or ``axhspan``.

    ``axvspan`` returns a ``Rectangle`` from matplotlib 3.9 and a ``Polygon`` before, which has no
    ``get_x``; the extent of its path is read instead (in data units along the span).
    """
    if hasattr(patch, "get_x"):
        return (patch.get_x(), patch.get_y(), patch.get_width(), patch.get_height())  # type: ignore[attr-defined]
    extent = patch.get_path().get_extents()
    return (float(extent.x0), float(extent.y0), float(extent.width), float(extent.height))


def labels_on_bottom(ax: Any) -> bool:
    """Whether the tick labels are written under the axes.

    ``get_tick_params()`` names its keys differently from one matplotlib version to the next (and
    gives those of the y axis for the x axis in 3.8), so the first tick's label is read instead.
    """
    return bool(ax.xaxis.get_major_ticks()[0].label1.get_visible())


def month_end() -> str:
    """The alias of the end of a month (``ME`` from pandas 2.2, ``M`` before)."""
    return "ME" if _alias_exists("ME") else "M"


def quarter_end() -> str:
    """The alias of the end of a quarter (``QE`` from pandas 2.2, ``Q`` before)."""
    return "QE" if _alias_exists("QE") else "Q"


def _alias_exists(alias: str) -> bool:
    try:
        pd.tseries.frequencies.to_offset(alias)
    except ValueError:
        return False
    return True

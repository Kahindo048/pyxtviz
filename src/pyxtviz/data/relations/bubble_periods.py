"""``pyxtviz.data.bubble_periods``: the cloud of ``x`` and ``y`` in a few periods.

A few periods (at most ``MAX_PERIODS``, evenly spread over the periods that have at least
``MIN_UNITS`` units with ``x`` and ``y``) are drawn side by side on common axes.  In each, every
unit is a bubble at ``(x, y)``; its area can follow a third variable (``size``) and its colour a
fourth (``color``).  A period with more than ``MAX_POINTS`` units is drawn at a reproducible
sample of them (the same units always, by seed); the count of units is the true one.  The limits and
the scales of size and colour are common to all the periods, so that bubbles can be compared from
one panel to the next.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np
from pyxtpanel.extend import (
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["MAX_PERIODS", "MAX_POINTS", "MIN_UNITS", "BubblePeriodsData", "bubble_periods"]

#: Periods drawn at most.
MAX_PERIODS: Final = 6

#: Bubbles drawn per period at most (a reproducible sample of the units beyond).
MAX_POINTS: Final = 400

#: Units a period needs to be drawn.
MIN_UNITS: Final = 5

register_messages(
    "viz",
    {
        "viz.option.bp_periods": {
            "en": "n_periods={n!r}: give a whole number of periods from 2 to {limit}.",
            "fr": "n_periods={n!r} : donnez un nombre entier de périodes de 2 à {limit}.",
        },
        "viz.option.bp_none": {
            "en": "no period has {minimum} units with {names} all observed: there is nothing to "
            "draw.",
            "fr": "aucune période n'a {minimum} unités avec {names} toutes observées : il n'y a "
            "rien à dessiner.",
        },
    },
)


@dataclass(frozen=True)
class BubblePeriodsData(Result):
    """What ``bubble_periods`` draws.

    Attributes
    ----------
    x_name, y_name
        Names of the variables on the axes (canonical).
    size_name, color_name
        Names of the variables of the size and of the colour, or ``None``.
    positions
        Calendar position of each period drawn.
    x, y, size, color
        For each period, the values of the bubbles drawn (``size`` and ``color`` are ``None`` when
        the call named no such variable).
    n_units
        Units with all the variables in each period (before sampling).
    limits
        ``(xmin, xmax, ymin, ymax)`` common to all the panels.
    size_range, color_range
        ``(min, max)`` of the size and of the colour over every bubble of the periods drawn, or
        ``None``.
    n_periods
        Periods with enough units (before keeping ``MAX_PERIODS``).
    """

    x_name: str
    y_name: str
    size_name: str | None
    color_name: str | None
    positions: IntArray
    x: tuple[FloatArray, ...]
    y: tuple[FloatArray, ...]
    size: tuple[FloatArray, ...] | None
    color: tuple[FloatArray, ...] | None
    n_units: IntArray
    limits: tuple[float, float, float, float]
    size_range: tuple[float, float] | None
    color_range: tuple[float, float] | None
    n_periods: int

    def to_frame(self) -> pd.DataFrame:
        """Return the bubbles drawn as a table.

        Returns
        -------
        pandas.DataFrame
            One row per bubble: ``position``, ``x``, ``y`` and, when named, ``size`` and ``color``.
        """
        import pandas as pd

        parts = []
        for i, position in enumerate(self.positions):
            part = {"position": position, "x": self.x[i], "y": self.y[i]}
            if self.size is not None:
                part["size"] = self.size[i]
            if self.color is not None:
                part["color"] = self.color[i]
            parts.append(pd.DataFrame(part))
        return pd.concat(parts, ignore_index=True)


def bubble_periods(
    panel: ExtendedPanelLike,
    x: str,
    y: str,
    *,
    size: str | None = None,
    color: str | None = None,
    n_periods: int = MAX_PERIODS,
    sample_seed: int = 0,
    time: Any = None,
    lang: Lang | None = None,
) -> BubblePeriodsData:
    """Collect the bubbles of ``x`` and ``y`` in a few periods.

    Parameters
    ----------
    panel
        The declared panel.
    x, y
        Names of the variables on the axes (columns or Stata-style terms).
    size
        Optional variable whose value sets the area of each bubble.
    color
        Optional variable whose value sets the colour of each bubble.
    n_periods
        Periods drawn, from 2 to 6 (default 6), evenly spread.
    sample_seed
        Seed of the sample of units of a period that has more than 400.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    BubblePeriodsData
        The bubbles of each period.

    Raises
    ------
    VizError
        If ``n_periods`` is not a whole number from 2 to 6, or no period has enough units.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if (
        isinstance(n_periods, bool)
        or not isinstance(n_periods, (int, np.integer))
        or not 2 <= n_periods <= MAX_PERIODS
    ):
        key = "viz.option.bp_periods"
        raise VizError(message(key, lang, n=n_periods, limit=MAX_PERIODS), key=key)
    extra = [name for name in (size, color) if name is not None]
    found = resolve_variables(
        panel,
        x=x,
        y=y,
        variables=extra or None,
        required=("x", "y"),
        lang=lang,
    )
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    columns = [found.values("x")[:, 0], found.values("y")[:, 0]]
    names = [found.names("x")[0], found.names("y")[0]]
    extras = list(found.names("variables")) if extra else []
    block = found.values("variables") if extra else None
    size_name = color_name = None
    size_col = color_col = None
    if size is not None:
        size_name, size_col = extras[0], block[:, 0]  # type: ignore[index]
    if color is not None:
        index = 1 if size is not None else 0
        color_name, color_col = extras[index], block[:, index]  # type: ignore[index]
    complete = window.mask & ~np.isnan(columns[0]) & ~np.isnan(columns[1])
    for col in (size_col, color_col):
        if col is not None:
            complete &= ~np.isnan(col)
    period = arrays.time_index
    periods, code = np.unique(period[complete], return_inverse=True)
    units = np.bincount(code, minlength=periods.size)
    enough = np.flatnonzero(units >= MIN_UNITS)
    shown = (
        enough
        if enough.size <= n_periods
        else enough[np.round(np.linspace(0, enough.size - 1, n_periods)).astype(np.int64)]
    )
    if shown.size == 0:
        key = "viz.option.bp_none"
        raise VizError(
            message(key, lang, minimum=MIN_UNITS, names=", ".join([*names, *extras])), key=key
        )
    rng = np.random.default_rng(sample_seed)
    rows_of = np.flatnonzero(complete)
    xs, ys, sizes, colours = [], [], [], []
    for g in shown:
        rows = rows_of[code == g]
        if rows.size > MAX_POINTS:
            rows = np.sort(rng.choice(rows, size=MAX_POINTS, replace=False))
        xs.append(columns[0][rows])
        ys.append(columns[1][rows])
        if size_col is not None:
            sizes.append(size_col[rows])
        if color_col is not None:
            colours.append(color_col[rows])
    all_x, all_y = np.concatenate(xs), np.concatenate(ys)
    return BubblePeriodsData(
        x_name=names[0],
        y_name=names[1],
        size_name=size_name,
        color_name=color_name,
        positions=periods[shown].astype(np.int64),
        x=tuple(xs),
        y=tuple(ys),
        size=tuple(sizes) if size_col is not None else None,
        color=tuple(colours) if color_col is not None else None,
        n_units=units[shown].astype(np.int64),
        limits=(float(all_x.min()), float(all_x.max()), float(all_y.min()), float(all_y.max())),
        size_range=(
            (float(np.min(np.concatenate(sizes))), float(np.max(np.concatenate(sizes))))
            if size_col is not None
            else None
        ),
        color_range=(
            (float(np.min(np.concatenate(colours))), float(np.max(np.concatenate(colours))))
            if color_col is not None
            else None
        ),
        n_periods=int(enough.size),
    )

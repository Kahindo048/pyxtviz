"""``pyxtviz.data.influence_units``: does a statistic of the panel hang on a single unit.

The statistic is computed on the whole panel, then again with each unit left out in turn (a
leave-one-unit-out jackknife).  A statistic whose value moves a lot when one unit goes, or changes
sign, rests on that unit.  Nothing is refitted in a loop: each unit's sums (rows, sums, sums of
squares and products) are taken once with ``bincount``, and the statistic without a unit is the
statistic of the total sums minus that unit's, so that a panel of 100 000 units costs a few passes
over the rows.

Five statistics are offered.  On one variable: ``"mean"`` and ``"sd"`` (over all the rows).  On two:
``"corr"`` and ``"slope"`` (of ``y`` on ``x``) over all the rows together, and ``"within_slope"``
(of the deviations from the unit means, the slope a fixed-effects regression finds).  Only rows
where the variables are observed count.  The variables are centred on their overall mean before
the sums are taken, so that a large level does not cost precision.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["STATISTICS", "InfluenceUnitsData", "influence_units"]

#: The statistics, with the variables each one needs.
STATISTICS: Final = ("mean", "sd", "corr", "slope", "within_slope")

_ONE_VARIABLE: Final = ("mean", "sd")

register_messages(
    "viz",
    {
        "viz.option.inf_statistic": {
            "en": "statistic must be one of {options}, got {statistic!r}.",
            "fr": "statistic doit être l'une de {options}, reçu {statistic!r}.",
        },
        "viz.option.inf_args": {
            "en": "the statistic {statistic!r} takes {needs}.",
            "fr": "la statistique {statistic!r} prend {needs}.",
        },
        "viz.option.inf_few": {
            "en": "the statistic {statistic!r} of {names} cannot be computed without each unit: "
            "it needs at least 3 units with rows and some variation (found {n} unit(s)).",
            "fr": "la statistique {statistic!r} de {names} ne peut pas être calculée en retirant "
            "chaque unité : il faut au moins 3 unités avec des lignes et de la variation "
            "({n} unité(s) trouvée(s)).",
        },
    },
)


@dataclass(frozen=True)
class InfluenceUnitsData(Result):
    """What ``influence_units`` draws.

    Attributes
    ----------
    statistic
        The statistic (one of :data:`STATISTICS`).
    names
        The canonical names of the variables it is computed on (one, or ``x`` then ``y``).
    full
        The statistic on the whole panel.
    without
        The statistic with each unit left out, for the units that have rows (``NaN`` where it
        cannot be computed without that unit).
    labels
        Identifier of each of those units.
    rows
        Rows each of those units contributes.
    n_units
        Units with rows.
    """

    statistic: str
    names: tuple[str, ...]
    full: float
    without: FloatArray
    labels: np.ndarray
    rows: np.ndarray
    n_units: int

    @property
    def shift(self) -> FloatArray:
        """The change of the statistic when each unit is left out (``without - full``)."""
        shifted: FloatArray = self.without - self.full
        return shifted

    @property
    def most_influential(self) -> int:
        """Position of the unit whose removal moves the statistic the most."""
        return int(np.nanargmax(np.abs(self.shift)))

    @property
    def n_reversing(self) -> int:
        """Units whose removal gives the statistic the opposite sign."""
        return int(np.sum(np.sign(self.without) * np.sign(self.full) < 0))

    def to_frame(self) -> pd.DataFrame:
        """Return the statistic without each unit.

        Returns
        -------
        pandas.DataFrame
            One row per unit (index ``unit``): ``rows``, ``without`` and ``shift``.
        """
        import pandas as pd

        return pd.DataFrame(
            {"rows": self.rows, "without": self.without, "shift": self.shift},
            index=pd.Index(self.labels, name="unit"),
        )


def _safe_ratio(top: FloatArray, bottom: FloatArray) -> FloatArray:
    out = np.full(np.shape(top), np.nan)
    ok = bottom > 0
    out[ok] = top[ok] / bottom[ok]
    return out


def _sums(values: FloatArray, unit: np.ndarray, n_units: int) -> FloatArray:
    return np.bincount(unit, weights=values, minlength=n_units).astype(np.float64)


def _one(y: FloatArray, unit: np.ndarray, n_units: int, statistic: str) -> tuple[float, FloatArray]:
    """Return the mean or the standard deviation, over everything and without each unit."""
    n = _sums(np.ones_like(y), unit, n_units)
    s1 = _sums(y, unit, n_units)
    s2 = _sums(y * y, unit, n_units)
    n_all, s1_all, s2_all = n.sum(), s1.sum(), s2.sum()
    if statistic == "mean":
        return float(s1_all / n_all), _safe_ratio(s1_all - s1, n_all - n)
    m = n_all - n  # rows left once the unit goes
    centred = s2_all - s2 - (s1_all - s1) ** 2 / np.maximum(m, 1.0)
    without = np.sqrt(np.maximum(_safe_ratio(centred, m - 1.0), 0.0))
    without[~(m > 1)] = np.nan
    centred_all = s2_all - s1_all**2 / n_all
    full = float(np.sqrt(max(centred_all, 0.0) / (n_all - 1.0))) if n_all > 1 else float("nan")
    return full, without


def _two(
    x: FloatArray, y: FloatArray, unit: np.ndarray, n_units: int, statistic: str
) -> tuple[float, FloatArray]:
    """Return the correlation or a slope, over everything and without each unit."""
    one = np.ones_like(x)
    n = _sums(one, unit, n_units)
    sx, sy = _sums(x, unit, n_units), _sums(y, unit, n_units)
    sxx, syy, sxy = (
        _sums(x * x, unit, n_units),
        _sums(y * y, unit, n_units),
        _sums(x * y, unit, n_units),
    )
    if statistic == "within_slope":
        safe = np.maximum(n, 1.0)
        cxx = sxx - sx * sx / safe  # centred on the unit's own mean
        cxy = sxy - sx * sy / safe
        full_top, full_bottom = cxy.sum(), cxx.sum()
        full = float(full_top / full_bottom) if full_bottom > 0 else float("nan")
        return full, _safe_ratio(full_top - cxy, full_bottom - cxx)

    def statistic_of(
        n_: FloatArray,
        sx_: FloatArray,
        sy_: FloatArray,
        sxx_: FloatArray,
        syy_: FloatArray,
        sxy_: FloatArray,
    ) -> FloatArray:
        m = np.maximum(n_, 1.0)
        cxx, cyy, cxy = sxx_ - sx_ * sx_ / m, syy_ - sy_ * sy_ / m, sxy_ - sx_ * sy_ / m
        if statistic == "slope":
            return _safe_ratio(cxy, cxx)
        return _safe_ratio(cxy, np.sqrt(np.maximum(cxx, 0.0) * np.maximum(cyy, 0.0)))

    total = [np.array([a.sum()]) for a in (n, sx, sy, sxx, syy, sxy)]
    full = float(statistic_of(*total)[0])
    return full, statistic_of(
        n.sum() - n, sx.sum() - sx, sy.sum() - sy, sxx.sum() - sxx, syy.sum() - syy, sxy.sum() - sxy
    )


def influence_units(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    x: str | None = None,
    y: str | None = None,
    statistic: str = "mean",
    lang: Lang | None = None,
) -> InfluenceUnitsData:
    """Compute a statistic of the panel with each unit left out in turn.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        The variable of ``"mean"`` and ``"sd"`` (a column or Stata-style term); when omitted, the
        first numeric variable that changes over time.
    x, y
        The two variables of ``"corr"``, ``"slope"`` (of ``y`` on ``x``) and ``"within_slope"``.
    statistic
        One of :data:`STATISTICS` (default ``"mean"``).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    InfluenceUnitsData
        The statistic on the whole panel and without each unit.

    Raises
    ------
    VizError
        If ``statistic`` is unknown, the variables do not fit it, or fewer than 3 units have rows
        or the statistic cannot be computed.
    DataError
        If a variable is not in the panel or is not numeric.
    """
    if statistic not in STATISTICS:
        key = "viz.option.inf_statistic"
        raise VizError(
            message(key, lang, options=", ".join(map(repr, STATISTICS)), statistic=statistic),
            key=key,
        )
    one = statistic in _ONE_VARIABLE
    if one and (x is not None or y is not None):
        key = "viz.option.inf_args"
        raise VizError(
            message(key, lang, statistic=statistic, needs="variable, not x and y"), key=key
        )
    if not one and (variable is not None or x is None or y is None):
        key = "viz.option.inf_args"
        raise VizError(
            message(key, lang, statistic=statistic, needs="x and y, not variable"), key=key
        )
    if one:
        found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
        names = found.names("variable")
        columns = [found.values("variable")[:, 0]]
    else:
        found = resolve_variables(panel, x=x, y=y, required=("x", "y"), lang=lang)
        names = (found.names("x")[0], found.names("y")[0])
        columns = [found.values("x")[:, 0], found.values("y")[:, 0]]
    arrays = found.arrays
    seen = np.all([~np.isnan(c) for c in columns], axis=0)
    unit = arrays.unit_of_row[seen]
    n_units = int(arrays.n_units)
    offsets = [float(np.mean(c[seen])) if seen.any() else 0.0 for c in columns]
    centred = [c[seen] - o for c, o in zip(columns, offsets, strict=True)]
    rows = np.bincount(unit, minlength=n_units)
    present = rows > 0
    with np.errstate(all="ignore"):
        if one:
            full, without = _one(centred[0], unit, n_units, statistic)
            if statistic == "mean":  # the mean was taken on centred values
                full, without = full + offsets[0], without + offsets[0]
        else:
            full, without = _two(centred[0], centred[1], unit, n_units, statistic)
    without = without[present]
    if int(present.sum()) < 3 or not np.isfinite(full) or not np.isfinite(without).any():
        key = "viz.option.inf_few"
        raise VizError(
            message(
                key, lang, statistic=statistic, names=" and ".join(names), n=int(present.sum())
            ),
            key=key,
        )
    return InfluenceUnitsData(
        statistic=statistic,
        names=names,
        full=float(full),
        without=without,
        labels=arrays.unit_labels[present],
        rows=rows[present].astype(np.int64),
        n_units=int(present.sum()),
    )

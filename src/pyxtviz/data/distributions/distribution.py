"""``pyxtviz.data.distribution``: the between and within samples of a variable.

The figure shows how a variable is spread between units (one value per unit: its mean) and within
units (every observation, shifted by its unit's mean and the overall mean, as in Stata's
``xtsum``), so that both panels share the scale of the variable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np
from pyxtpanel.extend import ExtendedPanelLike, FloatArray, Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.data._common import resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["STYLES", "DistributionData", "distribution", "split_variation"]

#: The drawings the figure offers.
STYLES: Final = ("hist", "box")

register_messages(
    "viz",
    {
        "viz.option.dist_style": {
            "en": "style must be 'hist' or 'box', got {style!r}.",
            "fr": "style doit valoir 'hist' ou 'box', reçu {style!r}.",
        },
        "viz.option.dist_bins": {
            "en": "bins must be a positive integer, got {bins!r}.",
            "fr": "bins doit être un entier strictement positif, reçu {bins!r}.",
        },
    },
)


@dataclass(frozen=True)
class DistributionData(Result):
    """What ``distribution`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    between
        One value per unit with an observation: the unit mean.
    within
        One value per observation: ``x - unit mean + overall mean``.
    n_units, n_obs
        Units and observations with a value.
    """

    variable: str
    automatic: bool
    between: FloatArray
    within: FloatArray
    n_units: int
    n_obs: int

    @property
    def sd_between(self) -> float:
        """Standard deviation of the unit means (``NaN`` with fewer than two units)."""
        return float(np.std(self.between, ddof=1)) if self.between.size > 1 else float("nan")

    @property
    def sd_within(self) -> float:
        """Standard deviation of the within values (``NaN`` with fewer than two observations)."""
        return float(np.std(self.within, ddof=1)) if self.within.size > 1 else float("nan")

    def to_frame(self) -> pd.DataFrame:
        """Return both samples in long form.

        Returns
        -------
        pandas.DataFrame
            Columns ``part`` (``"between"`` or ``"within"``) and ``value``.
        """
        import pandas as pd

        return pd.DataFrame(
            {
                "part": ["between"] * self.between.size + ["within"] * self.within.size,
                "value": np.concatenate([self.between, self.within]),
            }
        )


def split_variation(
    values: FloatArray, unit_of_row: np.ndarray, n_units: int
) -> tuple[FloatArray, FloatArray]:
    """Return the unit means and the within values ``x - mean_i + mean`` (as in ``xtsum``).

    Parameters
    ----------
    values
        The variable on each row (``NaN`` where missing: left out).
    unit_of_row
        Unit code of each row.
    n_units
        Number of units.

    Returns
    -------
    tuple
        The mean of each unit that has an observation, and one within value per observation.
    """
    keep = ~np.isnan(values)
    x, unit = values[keep], unit_of_row[keep]
    size = np.bincount(unit, minlength=n_units)
    mean = np.bincount(unit, weights=x, minlength=n_units) / np.maximum(size, 1)
    overall = x.mean() if x.size else float("nan")
    return mean[size > 0], x - mean[unit] + overall


def distribution(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    lang: Lang | None = None,
) -> DistributionData:
    """Compute the between and within samples of a variable.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when ``None`` the first numeric variable that changes
        over time is used.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    DistributionData
        The unit means, the within values and their sizes.

    Raises
    ------
    VizError
        If no variable can be chosen.
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    between, within = split_variation(arrays.values[:, 0], arrays.unit_of_row, arrays.n_units)
    return DistributionData(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        between=between,
        within=within,
        n_units=int(between.size),
        n_obs=int(within.size),
    )


def check_style(style: Any, bins: Any, lang: Lang | None) -> Literal["hist", "box"]:
    """Check the arguments ``style`` and ``bins`` of the figure and return the style.

    Parameters
    ----------
    style
        Should be ``"hist"`` or ``"box"``.
    bins
        Should be a positive integer.
    lang
        Language of the errors.

    Returns
    -------
    str
        ``style``.

    Raises
    ------
    VizError
        If either argument is invalid.
    """
    if style not in STYLES:
        raise VizError(
            message("viz.option.dist_style", lang, style=style), key="viz.option.dist_style"
        )
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or bins < 1:
        raise VizError(message("viz.option.dist_bins", lang, bins=bins), key="viz.option.dist_bins")
    return style

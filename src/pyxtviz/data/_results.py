"""Base of the results of the computation functions (layer 3).

A result is a frozen dataclass: what a figure draws, kept as plain arrays, so that the numbers
behind a figure can be read, tested and exported without drawing anything.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["Result"]


@dataclass(frozen=True)
class Result:
    """A computed result; subclasses add their fields and say how to tabulate them."""

    def to_frame(self) -> pd.DataFrame:
        """Return the result as a table.

        Returns
        -------
        pandas.DataFrame
            The numbers behind the figure.

        Raises
        ------
        NotImplementedError
            If the result does not define a tabular form.
        """
        raise NotImplementedError(f"{type(self).__name__} has no tabular form")

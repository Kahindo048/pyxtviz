"""Colours for the groups of the option ``by``: one colour per group, the extra groups in grey."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import NDArray

#: The most groups that get a colour of their own (beyond it colours cannot be told apart).
MAX_COLOURED = 8

__all__ = ["MAX_COLOURED", "GroupColors", "group_colors"]


@dataclass(frozen=True)
class GroupColors:
    """The colour of each group, and of the rows or units that belong to none.

    Attributes
    ----------
    colors
        ``colors[g]`` is the colour of group ``g``.  The first ``n_coloured`` groups have a colour
        of the palette; the others share the grey of ``pooled``.
    n_coloured
        Number of groups with a colour of their own.
    pooled
        Colour shared by the groups beyond ``n_coloured`` (``None`` when there are none).
    missing
        Colour of a row or a unit with no group (code ``-1``).
    """

    colors: tuple[str, ...]
    n_coloured: int
    pooled: str | None
    missing: str

    @property
    def n_pooled(self) -> int:
        """Number of groups drawn in the shared grey."""
        return len(self.colors) - self.n_coloured

    def of(self, codes: NDArray[np.integer]) -> list[str]:
        """Return the colour of each code (a group number, or ``-1`` for no group)."""
        table = np.array([*self.colors, self.missing], dtype=object)
        return list(table[np.asarray(codes, dtype=np.int64)])  # -1 is the last entry


def group_colors(
    n_groups: int,
    palette: Sequence[str],
    *,
    pooled: str,
    missing: str,
    limit: int = MAX_COLOURED,
) -> GroupColors:
    """Give each group a colour of the palette, in order; the groups beyond ``limit`` share one.

    The order of the groups is the order of ``Grouping.labels`` (sorted values), so the same group
    has the same colour in every figure drawn from the same data and palette.

    Parameters
    ----------
    n_groups
        Number of groups.
    palette
        Colours of the palette in use (the theme's cycle, or the user's ``palette``).
    pooled
        Grey of the groups beyond the limit (the figure says "other groups").
    missing
        Colour of a row or unit that has no group.
    limit
        Most groups with a colour of their own (the palette's length also caps it).

    Returns
    -------
    GroupColors
        The colours.

    Raises
    ------
    ValueError
        If ``n_groups`` is negative, ``limit`` is below 1 or the palette is empty.
    """
    if n_groups < 0 or limit < 1 or not palette:
        raise ValueError("need a non-negative n_groups, a positive limit and a non-empty palette")
    own = min(n_groups, limit, len(palette))
    colours = tuple(palette[i] for i in range(own)) + (pooled,) * (n_groups - own)
    return GroupColors(colours, own, pooled if n_groups > own else None, missing)

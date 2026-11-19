"""Keep the groups a figure can tell apart and gather the others (layer 3).

A figure that colours the groups of a column (``by``) cannot tell apart more than ``MAX_GROUPS``
of them.  :func:`pool_groups` keeps the heaviest ones, in the order of their labels, and gives
every other group the same slot, which the figure draws in grey as "other groups".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from pyxtpanel.extend import IntArray, register_messages

from pyxtviz.data._common import Grouping

__all__ = ["MAX_GROUPS", "PooledGroups", "pool_groups"]

register_messages(
    "viz",
    {
        "viz.option.by_empty": {
            "en": "no unit has a value of {by!r} in the window: there are no groups to draw.",
            "fr": "aucune unité n'a de valeur de {by!r} dans la fenêtre : il n'y a pas de groupes "
            "à dessiner.",
        },
    },
)

#: Groups told apart (the colours of the palette are as many).
MAX_GROUPS: Final = 8


@dataclass(frozen=True)
class PooledGroups:
    """The groups kept and the slot of every group of the column.

    Attributes
    ----------
    labels
        The value of each slot, in the order of the labels of the column; ``None`` for the last
        slot when other groups were gathered in it.
    slot
        ``slot[g]`` is the slot of the group ``g`` of the column (``-1`` for a group with no
        weight).
    pooled
        Number of groups gathered in the last slot (0 when all were kept).
    """

    labels: tuple[Any, ...]
    slot: IntArray
    pooled: int

    @property
    def n_slots(self) -> int:
        """Number of slots (groups drawn)."""
        return len(self.labels)

    def of(self, codes: IntArray) -> IntArray:
        """Return the slot of each code of a group (``-1`` stays ``-1``)."""
        out: IntArray = np.where(codes >= 0, self.slot[np.maximum(codes, 0)], -1).astype(np.int64)
        return out


def pool_groups(
    grouping: Grouping, weight: np.ndarray, *, limit: int = MAX_GROUPS
) -> PooledGroups | None:
    """Keep the ``limit`` heaviest groups and gather the others.

    Parameters
    ----------
    grouping
        The groups of the column.
    weight
        ``(n_groups,)`` weight of each group (units or observations): a group with none is
        dropped; the heaviest are kept, ties going to the first label.
    limit
        Most groups kept apart.

    Returns
    -------
    PooledGroups or None
        The slots, or ``None`` when no group has any weight.
    """
    present = np.flatnonzero(weight > 0)
    if present.size == 0:
        return None
    kept = sorted(present[np.argsort(-weight[present], kind="stable")][:limit].tolist())
    pooled = int(present.size - len(kept))
    slot = np.full(grouping.n_groups, -1, dtype=np.int64)
    slot[kept] = np.arange(len(kept))
    if pooled:
        slot[np.setdiff1d(present, kept)] = len(kept)
    labels = tuple(grouping.labels[g] for g in kept) + ((None,) if pooled else ())
    return PooledGroups(labels=labels, slot=slot, pooled=pooled)

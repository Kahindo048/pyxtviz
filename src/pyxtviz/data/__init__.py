"""The computation of the figures (layer 3): pure functions, no matplotlib.

Every figure has its computation here, ``pyxtviz.data.<name>(panel, ...)``, which returns the
numbers the figure draws (a frozen dataclass with a ``to_frame()``); the options shared by the
figures are resolved by :mod:`pyxtviz.data._common`.  The import contract forbids matplotlib.

A computation is found by the name of its figure and imported when first used::

    from pyxtviz import data
    result = data.lines(panel, "gdp")  # the numbers behind xv.lines(panel, "gdp")
"""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path
from typing import Any

__all__ = ["computation_names"]

_FAMILIES = (
    "structure",
    "distribution",
    "relations",
    "dynamics",
    "heterogeneity",
    "events",
    "diagnostics",
)
#: The folder of a family when it is not called like the family: the computation of the figure
#: ``distribution`` is ``pyxtviz.data.distribution``, which a package of that name would hide.
_FOLDERS = {"distribution": "distributions"}
_ROOT = Path(__file__).resolve().parent


def _index() -> dict[str, str]:
    """Map the name of each computation to the folder of its module (lists the folders)."""
    found: dict[str, str] = {}
    for family in _FAMILIES:
        name_of_folder = _FOLDERS.get(family, family)
        folder = _ROOT / name_of_folder
        if not folder.is_dir():
            continue
        for info in pkgutil.iter_modules([str(folder)]):
            if not info.ispkg and not info.name.startswith("_"):
                found[info.name] = name_of_folder
    return found


def computation_names() -> list[str]:
    """Return the names of the computations, sorted, without importing any of them.

    Returns
    -------
    list of str
        One name per module ``data/<family>/<name>.py``.
    """
    return sorted(_index())


def __getattr__(name: str) -> Any:
    """Load the computation of a figure the first time it is used."""
    folder = None if name.startswith("_") else _index().get(name)
    if folder is None:
        raise AttributeError(f"module 'pyxtviz.data' has no attribute {name!r}")
    value = getattr(importlib.import_module(f"pyxtviz.data.{folder}.{name}"), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *_index()})

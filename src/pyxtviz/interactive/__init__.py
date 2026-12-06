"""The interactive engine: the figures of pyxtviz drawn with plotly.

The figures that have an interactive version are called through this namespace, with the arguments
of the matplotlib figure (without ``ax``; ``width`` and ``height`` in pixels replace ``figsize``)::

    import pyxtviz as xv

    fig = xv.interactive.lines(panel, "growth")  # a plotly Figure: zoom, hover, legend toggles
    fig.show()
    fig.write_html("lines.html")

    xv.interactive.list_kinds()  # the figures that have an interactive version

The computation is the same as the matplotlib figure's (``pyxtviz.data.<name>``); only the
drawing is written again.  Install the engine with ``pip install "pyxtviz[interactive]"``.  ``import
pyxtviz.interactive`` stays light: plotly is imported when a figure is drawn, and so is each figure.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pyxtviz.interactive._api import list_kinds, plot

__all__ = ["list_kinds", "plot"]


def _registry() -> Any:
    return importlib.import_module("pyxtviz.interactive._spec")


def __getattr__(name: str) -> Any:
    """Load ``plot``, ``list_kinds`` or an interactive figure the first time it is used."""
    if name in __all__:
        value = getattr(importlib.import_module("pyxtviz.interactive._api"), name)
    elif not name.startswith("_") and name in _registry().interactive_names():
        value = _registry().load_interactive(name)
    elif (
        not name.startswith("_")
        and name in importlib.import_module("pyxtviz.kinds._spec").kind_names()
    ):
        raise AttributeError(
            f"the figure {name!r} has no interactive version yet: pyxtviz.{name}(...) draws it "
            "with matplotlib"
        )
    else:
        raise AttributeError(f"module 'pyxtviz.interactive' has no attribute {name!r}")
    globals()[name] = value  # found once, then a plain attribute
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__, *_registry().interactive_names()})

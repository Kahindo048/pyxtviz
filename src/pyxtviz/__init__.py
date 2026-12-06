"""pyxtviz: panel-data visualisation, the companion of ``pyxtpanel``.

A figure is one call on a declared panel::

    import pyxtpanel as xt
    import pyxtviz as xv

    panel = xt.xtset(frame, "country", "year")
    xv.plot(panel, "spaghetti", variable="gdp")  # by name ...
    xv.spaghetti(panel, "gdp")  # ... or as a function

    xv.list_kinds(family="dynamics")  # the names of the figures
    xv.kind_info("spaghetti")  # what a figure declares
    xv.set_theme("slides")  # the look of the figures from now on (see xv.list_themes())
    xv.interactive.lines(panel, "gdp")  # the same figure with plotly (pyxtviz[interactive])

``import pyxtviz`` stays light: neither matplotlib nor pandas is imported until a figure is
drawn.  The functions are loaded when first used (PEP 562), and so is each figure: the figures are
not in ``__all__``, so ``from pyxtviz import *`` never hides a name of ``pyxtpanel``.
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any

from pyxtviz._version import __version__

if TYPE_CHECKING:
    from pyxtviz.api.dispatch import kind_info, list_kinds, plot
    from pyxtviz.api.export import save_figure
    from pyxtviz.style.context import list_themes, set_theme, theme
    from pyxtviz.style.palettes import list_palettes

__all__ = [
    "__version__",
    "kind_info",
    "list_kinds",
    "list_palettes",
    "list_themes",
    "plot",
    "save_figure",
    "set_theme",
    "theme",
]

#: The functions of the core, and the module that holds each (loaded on first use).
_CORE = {
    "plot": "pyxtviz.api.dispatch",
    "list_kinds": "pyxtviz.api.dispatch",
    "kind_info": "pyxtviz.api.dispatch",
    "save_figure": "pyxtviz.api.export",
    "set_theme": "pyxtviz.style.context",
    "theme": "pyxtviz.style.context",
    "list_themes": "pyxtviz.style.context",
    "list_palettes": "pyxtviz.style.palettes",
}


def __getattr__(name: str) -> Any:
    """Load a function of the core, or a figure, the first time it is used."""
    if name in _CORE:
        value = getattr(importlib.import_module(_CORE[name]), name)
    elif name == "interactive":  # the engine with plotly, a namespace of its own
        value = importlib.import_module("pyxtviz.interactive")
    elif not name.startswith("_") and _kinds().family_of(name) is not None:
        value = _kinds().load_kind(name)
    else:
        raise AttributeError(f"module 'pyxtviz' has no attribute {name!r}")
    globals()[name] = value  # found once, then a plain attribute
    return value


def _kinds() -> Any:
    return importlib.import_module("pyxtviz.kinds._spec")


def __dir__() -> list[str]:
    return sorted({*globals(), *_CORE, "interactive", *_kinds().kind_names()})

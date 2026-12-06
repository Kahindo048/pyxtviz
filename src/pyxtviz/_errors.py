"""Errors and warnings of the package (layer 0).

``VizError`` derives from ``pyxtpanel``'s ``SpecificationError``, so that a figure called wrongly
through ``panel.plot(...)`` is caught by the same ``except`` as one of the foundation's own figures
(``pyxtpanel`` checks this in its tests).  Problems with the *data* stay ``DataError`` of
``pyxtpanel``.  Every error carries ``key=``, the key of its message in the catalogue
(prefix ``viz.``).
"""

from __future__ import annotations

from pyxtpanel import PyxtpanelWarning, SpecificationError

__all__ = ["VizError", "VizWarning"]


class VizError(SpecificationError):
    """A figure is called with an argument or an option that cannot be used."""


class VizWarning(PyxtpanelWarning):
    """A figure did something the user may not expect (an option reduced, a group reused)."""

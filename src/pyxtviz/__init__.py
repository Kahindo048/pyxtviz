"""pyxtviz: panel-data visualisation, the companion of ``pyxtpanel``.

This is the skeleton of the package (plan block A).  The registry of the figures, the common options
and the first figures arrive with blocks C and D; see ``PLAN.md`` and ``ARCHITECTURE.md``.

``import pyxtviz`` stays light: neither matplotlib nor pandas is imported until a figure is drawn.
"""

from pyxtviz._version import __version__

__all__ = ["__version__"]

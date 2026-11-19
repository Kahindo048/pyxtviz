"""The object ``pyxtpanel`` finds through the entry point ``pyxtpanel.plot_kinds`` (layer 6).

``pyproject.toml`` declares::

    [project.entry-points."pyxtpanel.plot_kinds"]
    pyxtviz = "pyxtviz.plugin:KINDS"

so that ``panel.plot("spaghetti", ...)`` and ``pyxtpanel.plot.plot`` reach the figures of this
package without ``pyxtpanel`` importing it.  ``pyxtpanel`` asks the object for ``names()``, then
for the function of a kind with ``get(name)``.

The object is not the registry itself, which lists only the figures already imported: the names
come from the folder listing, and ``get`` imports the one figure asked for.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pyxtviz.kinds._spec import kind_names, load_kind

__all__ = ["KINDS"]


class _Kinds:
    """The figures of ``pyxtviz``, as ``pyxtpanel`` expects a supplier of kinds to offer them."""

    def names(self) -> list[str]:
        """Return the names of the figures, sorted (nothing is imported)."""
        return kind_names()

    def get(self, name: str) -> Callable[..., Any]:
        """Return the function that draws the figure ``name`` (imports that figure only).

        ``pyxtpanel`` binds a call to the signature of the function it is given, before calling
        it, and would refuse an old argument name or word the error of a malformed call in its
        own way.  The function returned therefore takes ``(panel, **options)`` and leaves the
        check to the figure, so that the message is the same as through ``pyxtviz.plot``.
        """
        draw = load_kind(name)

        def run(panel: Any, **options: Any) -> Any:
            return draw(panel, **options)

        run.__name__ = run.__qualname__ = name
        run.__doc__ = draw.__doc__
        return run


#: What the entry point ``pyxtpanel.plot_kinds`` points to.
KINDS = _Kinds()

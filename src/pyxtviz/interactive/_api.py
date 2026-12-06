"""``plot`` and ``list_kinds`` of the interactive engine: how an interactive figure is found."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import Lang

from pyxtviz.interactive._spec import interactive_names, load_interactive

if TYPE_CHECKING:
    import plotly.graph_objects as go

__all__ = ["list_kinds", "plot"]


def plot(panel: Any, kind: str, **options: Any) -> go.Figure:
    """Draw the interactive version of the figure ``kind`` of a declared panel.

    Parameters
    ----------
    panel
        The declared panel (``pyxtpanel.xtset``).
    kind
        Name of the figure (see :func:`list_kinds`).
    **options
        Options of the figure: those of the matplotlib figure, without ``ax``, with ``width`` and
        ``height`` in pixels instead of ``figsize``.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure.

    Raises
    ------
    VizError
        If the figure does not exist or has no interactive version yet (the message lists the
        figures that have one), if ``panel`` is not a declared panel, or if the call lacks an
        argument of the figure or gives one it does not accept.
    ImportError
        If plotly is not installed.
    """
    lang = options.get("lang")
    language: Lang | None = "en" if lang == "en" else "fr" if lang == "fr" else None
    draw = load_interactive(kind if isinstance(kind, str) else repr(kind), language)
    figure: go.Figure = draw(panel, **options)
    return figure


def list_kinds(family: str | None = None) -> list[str]:
    """List the figures that have an interactive version, optionally only those of one family.

    Parameters
    ----------
    family
        ``"structure"``, ``"distribution"``, ``"relations"``, ``"dynamics"``, ``"heterogeneity"``,
        ``"events"`` or ``"diagnostics"``; ``None`` for all.

    Returns
    -------
    list of str
        The names, sorted; nothing is imported.

    Raises
    ------
    VizError
        If ``family`` is not one of the families.
    """
    return interactive_names(family)

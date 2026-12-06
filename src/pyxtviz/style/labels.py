"""The texts of the figures in French and English, and the decimal comma (layer 2).

The texts live in the message catalogue of ``pyxtpanel`` (domain ``viz.label.``), with their
French and English version, so that a figure never builds a sentence by hand.  The French version
of a figure also writes its numbers with a comma (``2,5``), as ``pyxtpanel``'s figures do.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from pyxtpanel.extend import Lang, message, register_messages

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure, SubFigure
    from matplotlib.text import Text

__all__ = [
    "comma_in",
    "decimal_comma",
    "group_names",
    "label",
    "p_text",
    "sample_note",
    "wrap_to_axes",
]

_DECIMAL = re.compile(r"(?<=\d)\.(?=\d)")

register_messages(
    "viz",
    {
        "viz.label.sample_note": {
            "en": "{shown} of {total} units (seed {seed})",
            "fr": "{shown} unités sur {total} (graine {seed})",
        },
        "viz.label.group_other": {"en": "other groups ({n})", "fr": "autres groupes ({n})"},
    },
)


def label(key: str, lang: Lang | None = None, **fields: object) -> str:
    """Return a text of a figure from the catalogue.

    Parameters
    ----------
    key
        A key of the domain ``viz.label.``.
    lang
        ``"en"`` or ``"fr"`` (default: the global option of ``pyxtpanel``).
    **fields
        Values put in the text.

    Returns
    -------
    str
        The text in the language asked for.
    """
    return message(key, lang, **fields)


def group_names(labels: tuple[object, ...], pooled: int, lang: Lang | None = None) -> list[str]:
    """Return the name of each group drawn; the group of ``None`` is "other groups (n)".

    Parameters
    ----------
    labels
        The value of each group, ``None`` for the one that gathers the others.
    pooled
        Number of groups gathered in it.
    lang
        ``"en"`` or ``"fr"`` (default: the global option).

    Returns
    -------
    list of str
        One name per group.
    """
    return [
        label("viz.label.group_other", lang, n=pooled) if name is None else str(name)
        for name in labels
    ]


def sample_note(shown: int, total: int, seed: int, lang: Lang | None = None) -> str:
    """Return the note under a figure that draws only some of the units, or ``""``.

    Parameters
    ----------
    shown
        Number of units drawn.
    total
        Number of units of the panel.
    seed
        Seed of the draw.
    lang
        ``"en"`` or ``"fr"``.

    Returns
    -------
    str
        ``"12 of 565 units (seed 0)"``, or an empty string when every unit is drawn.
    """
    if shown >= total:
        return ""
    return label("viz.label.sample_note", lang, shown=shown, total=total, seed=seed)


def wrap_to_axes(text: Text, ax: Axes) -> Text:
    """Make a text go on a second line rather than run wider than its axes.

    Matplotlib wraps a text at the edge of the *figure*; this sets the width of the axes as the
    limit instead, so that a long title or note of a panel neither leaves the picture nor runs under
    the text of its neighbour.  The wrapping is done when the figure is drawn, so it follows the
    size the figure ends up with.  It relies on ``Text._get_wrap_line_width`` (private to
    matplotlib); if that disappears, the text still wraps, at the edge of the figure.

    Parameters
    ----------
    text
        The text to wrap (a title, a note).
    ax
        The axes whose width is the limit.

    Returns
    -------
    matplotlib.text.Text
        The same text.
    """
    text.set_wrap(True)
    text._get_wrap_line_width = lambda: float(ax.get_window_extent().width)  # type: ignore[attr-defined]
    return text


def p_text(p: float) -> str:
    """Write a p-value to follow the word "p": ``"< 0.001"`` or ``"= 0.026"``.

    Parameters
    ----------
    p
        The p-value.

    Returns
    -------
    str
        The comparison and the number, with a decimal point (see :func:`comma_in` for French).
    """
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


def comma_in(text: str) -> str:
    """Return ``text`` with a decimal comma in each number written with a point (``"4.6"``)."""
    return _DECIMAL.sub(",", text)


def decimal_comma(fig: Figure | SubFigure) -> None:
    """Write the numbers of a figure with a decimal comma (the French version).

    The tick labels of a numeric axis and the texts placed on the axes are changed; the labels
    and titles, which are words, are left alone (the default title of a figure is written with the
    comma by the canvas, see :meth:`Canvas.finish`).

    Parameters
    ----------
    fig
        The figure to change, in place.
    """
    from matplotlib.ticker import ScalarFormatter

    class _Comma(ScalarFormatter):
        def __call__(self, x: float, pos: int | None = None) -> str:
            return super().__call__(x, pos).replace(".", ",")

    for ax in fig.axes:
        for text in ax.texts:
            text.set_text(comma_in(text.get_text()))
        for axis in (ax.xaxis, ax.yaxis):
            if isinstance(axis.get_major_formatter(), ScalarFormatter):
                axis.set_major_formatter(_Comma())

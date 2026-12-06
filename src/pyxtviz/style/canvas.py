"""The canvas of a figure (layer 2): where it is drawn and the options of the group ``style``.

``open_canvas`` gathers what every figure does around its drawing: it creates the figure (or takes
the ``ax`` the user gives), checks the options ``ax``, ``figsize``, ``lang``, ``title``, ``legend``,
``theme`` and ``palette``, applies the theme inside a ``rc_context`` (nothing is left in the global
settings of matplotlib), and puts the title and the legend at the end::

    with open_canvas("spaghetti", level="axes", ax=ax, lang=lang, title=title) as canvas:
        canvas.ax.plot(...)
        return canvas.result

matplotlib is imported when the canvas is opened, never when this module is.

A categorical ``palette`` replaces the colour cycle of the theme; a sequential or diverging one
is offered as ``canvas.cmap``.  The French version writes its numbers with a decimal comma.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Literal

from pyxtpanel import get_options
from pyxtpanel.extend import Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.style._theme import Theme, rc_params
from pyxtviz.style.context import resolve_theme
from pyxtviz.style.labels import comma_in, decimal_comma, wrap_to_axes
from pyxtviz.style.palettes import PALETTES, Palette, resolve_palette

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure, SubFigure

__all__ = ["Canvas", "open_canvas"]

register_messages(
    "viz",
    {
        "viz.canvas.ax_on_figure": {
            "en": "figure {kind!r} composes several panels, so it cannot be drawn on a single "
            "ax: remove ax=, and use figsize= for its size.",
            "fr": "la figure {kind!r} compose plusieurs panneaux : elle ne peut pas être dessinée "
            "sur un seul ax. Retirez ax= et utilisez figsize= pour sa taille.",
        },
        "viz.canvas.ax_and_figsize": {
            "en": "ax= and figsize= together: the size of a figure drawn on your own ax is "
            "yours to set, so give only one of them.",
            "fr": "ax= et figsize= ensemble : la taille d'une figure dessinée sur votre propre "
            "ax est la vôtre ; ne donnez que l'un des deux.",
        },
        "viz.canvas.ax_type": {
            "en": "ax must be a matplotlib Axes, got {got!r}.",
            "fr": "ax doit être un Axes de matplotlib, reçu {got!r}.",
        },
        "viz.option.lang": {
            "en": "lang must be 'en', 'fr' or None, got {given!r}.",
            "fr": "lang doit valoir 'en', 'fr' ou None, reçu {given!r}.",
        },
        "viz.option.title": {
            "en": "title must be None, a text or '' (no title), got {title!r}.",
            "fr": "title doit valoir None, un texte ou '' (aucun titre), reçu {title!r}.",
        },
        "viz.option.legend": {
            "en": "legend must be None, True or False, got {legend!r}.",
            "fr": "legend doit valoir None, True ou False, reçu {legend!r}.",
        },
        "viz.option.figsize": {
            "en": "figsize must be a (width, height) pair of positive numbers, got {figsize!r}.",
            "fr": "figsize doit être un couple (largeur, hauteur) de nombres positifs, reçu "
            "{figsize!r}.",
        },
    },
)


def _error(key: str, lang: Lang | None, /, **fields: object) -> VizError:
    return VizError(message(key, lang, **fields), key=key)


class Canvas:
    """Where one figure is drawn, with the options of the group ``style`` already checked.

    Attributes
    ----------
    palette
        The palette asked for, or ``None`` when the call did not give one.
    theme
        The theme in use: read its colours (``theme.colors``, ``theme.ink``...) rather than
        writing any in the figure.
    fig
        The matplotlib ``Figure`` (a ``SubFigure`` when the user's ``ax`` lies in one).
    ax
        The ``Axes`` to draw on (``None`` for a figure of level ``"figure"``: add the panels to
        ``fig``).
    lang
        ``"en"`` or ``"fr"``: the language of the texts of the figure.
    default_title
        The title the figure proposes; it is used when the call gives ``title=None``.
    """

    def __init__(
        self,
        fig: Figure | SubFigure,
        ax: Axes | None,
        theme: Theme,
        palette: Palette | None,
        lang: Lang,
        title: str | None,
        legend: bool | None,
    ) -> None:
        self.fig = fig
        self.ax = ax
        self.theme = theme
        self.palette = palette
        self.lang = lang
        self.default_title: str | None = None
        self._title = title
        self._legend = legend

    @property
    def colors(self) -> tuple[str, ...]:
        """The colours of the figure, in order: the categorical palette, else the theme's cycle."""
        if self.palette is not None and self.palette.kind == "categorical":
            return self.palette.colors
        return self.theme.colors

    def hatch(self, index: int) -> str | None:
        """Return the hatch pattern for the ``index``-th filled area, or ``None`` for a plain fill.

        Only a theme that lists hatches (``mono``, ``accessible``) gives any; the patterns are used
        in the order of the colours and repeat after the last one.
        """
        patterns = self.theme.hatches
        return (patterns[index % len(patterns)] or None) if patterns else None

    @property
    def cmap(self) -> Colormap:
        """The colour map for a continuous scale: the palette asked for, else ``viridis``."""
        palette = self.palette
        if palette is None or palette.kind == "categorical":
            palette = PALETTES.spec("viridis")
        return palette.cmap()

    @property
    def diverging_cmap(self) -> Colormap:
        """The colour map for a scale with a middle (correlations).

        The diverging palette asked for, else ``blue_vermilion`` (checked for colour-blind
        readers).
        """
        palette = self.palette
        if palette is None or palette.kind != "diverging":
            palette = PALETTES.spec("blue_vermilion")
        return palette.cmap()

    @property
    def result(self) -> Axes | Figure | SubFigure:
        """What the figure returns: the ``Axes`` (level ``"axes"``) or the ``Figure``."""
        return self.ax if self.ax is not None else self.fig

    def finish(self) -> None:
        """Put the title, the legend and the decimal comma (done when the canvas is closed)."""
        text = self._title if self._title is not None else self.default_title
        if text and self._title is None and self.lang == "fr":
            text = comma_in(text)  # the figure's own title; a title given by the user is theirs
        if text:  # wrap: a long title goes on a second line rather than off the picture
            if self.ax is not None:
                wrap_to_axes(self.ax.set_title(text), self.ax)
            else:
                self.fig.suptitle(text, wrap=True)
        if self.ax is not None and self._legend is not None:
            if self._legend:
                if self.ax.get_legend_handles_labels()[0]:
                    self.ax.legend()
            elif (existing := self.ax.get_legend()) is not None:
                existing.remove()
        if self.lang == "fr":
            decimal_comma(self.fig)


def _figsize(value: object, lang: Lang | None) -> tuple[float, float]:
    if not isinstance(value, Sequence) or isinstance(value, str) or len(value) != 2:
        raise _error("viz.option.figsize", lang, figsize=value)
    try:
        width, height = float(value[0]), float(value[1])
    except (TypeError, ValueError):
        raise _error("viz.option.figsize", lang, figsize=value) from None
    if not (width > 0 and height > 0):
        raise _error("viz.option.figsize", lang, figsize=value)
    return width, height


@contextmanager
def open_canvas(
    kind: str,
    *,
    level: Literal["axes", "figure"],
    ax: Any = None,
    figsize: Sequence[float] | None = None,
    lang: Lang | None = None,
    title: str | None = None,
    legend: bool | None = None,
    theme: str | Theme | None = None,
    palette: str | Sequence[str] | Palette | None = None,
) -> Iterator[Canvas]:
    """Open the canvas of a figure: check the options of the group ``style`` and create the figure.

    Parameters
    ----------
    kind
        Name of the figure, used in the errors.
    level
        ``"axes"`` (drawn on one ``Axes``, which may be the user's ``ax``) or ``"figure"``
        (composes several panels on its own figure).
    ax
        An ``Axes`` to draw on instead of a new figure (level ``"axes"`` only).
    figsize
        ``(width, height)`` in inches of the figure pyxtviz creates (not with ``ax``).
    lang
        ``"en"`` or ``"fr"``; ``None`` is the global option of ``pyxtpanel``.
    title
        ``None`` for the title the figure proposes, ``""`` for none, or a text.
    legend
        ``None`` to leave the legend as drawn, ``True`` to add one, ``False`` to remove it.
    theme
        The name of a theme, a ``Theme`` of your own, or ``None`` for the current theme (see
        :mod:`pyxtviz.style.context`).
    palette
        The name of a palette (see :func:`pyxtviz.style.palettes.list_palettes`), a list of colours,
        a ``Palette`` or ``None`` (the colours of the theme).

    Yields
    ------
    Canvas
        The figure and the axes to draw on; the theme applies inside the block, and the title and
        the legend are put when it ends without an exception.

    Raises
    ------
    VizError
        If ``ax`` is given to a figure of level ``"figure"`` or together with ``figsize``, or
        if an option has an invalid value.
    ImportError
        If matplotlib is not installed.
    """
    if lang is not None and lang not in ("en", "fr"):
        raise _error("viz.option.lang", None, given=lang)
    language: Lang = lang if lang is not None else get_options().lang
    if title is not None and not isinstance(title, str):
        raise _error("viz.option.title", language, title=title)
    if legend is not None and not isinstance(legend, bool):
        raise _error("viz.option.legend", language, legend=legend)
    if ax is not None and level == "figure":
        raise _error("viz.canvas.ax_on_figure", language, kind=kind)
    if ax is not None and figsize is not None:
        raise _error("viz.canvas.ax_and_figsize", language)
    chosen = resolve_theme(theme, language)
    chosen_palette = resolve_palette(palette, language)
    cycle = (
        chosen_palette.colors if chosen_palette and chosen_palette.kind == "categorical" else None
    )
    size = (
        _figsize(figsize, language) if figsize is not None else (chosen.width, chosen.panel_height)
    )

    import matplotlib
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    if ax is not None and not isinstance(ax, Axes):
        raise _error("viz.canvas.ax_type", language, got=type(ax).__name__)
    with matplotlib.rc_context(rc_params(chosen, cycle)):
        axes: Axes | None
        if ax is not None:
            fig, axes = ax.figure, ax
        else:
            fig = Figure(figsize=size, layout="constrained")
            axes = fig.subplots() if level == "axes" else None
        fig.pyxtviz_theme = chosen  # type: ignore[union-attr]  # for save_figure
        canvas = Canvas(fig, axes, chosen, chosen_palette, language, title, legend)
        yield canvas
        canvas.finish()

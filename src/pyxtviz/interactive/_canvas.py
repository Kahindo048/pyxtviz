"""The scene of an interactive figure: the plotly figure and the options of the group ``style``.

``open_scene`` is to plotly what :func:`pyxtviz.style.canvas.open_canvas` is to matplotlib: it
checks the options ``width``, ``height``, ``lang``, ``title``, ``legend``, ``theme`` and
``palette``, creates the figure, and when the block ends puts the look of the theme (colours, font,
grid), the title, the legend and the French decimal comma::

    with open_scene(lang=lang, title=title) as scene:
        scene.fig.add_scatter(x=..., y=...)
        return scene.fig

plotly is imported when the scene is opened, never when this module is.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from math import sqrt
from typing import TYPE_CHECKING, Any

import numpy as np
from pyxtpanel.extend import Lang, message, register_messages

from pyxtviz.draw.points import point_style
from pyxtviz.style._check import check_style_options, error
from pyxtviz.style._theme import Theme
from pyxtviz.style.context import resolve_theme
from pyxtviz.style.labels import comma_in
from pyxtviz.style.palettes import PALETTES, Palette, resolve_palette

if TYPE_CHECKING:
    import plotly.graph_objects as go

__all__ = [
    "HOVER",
    "HOVER_TEXT",
    "PIXELS_PER_INCH",
    "WEBGL_FROM",
    "Scene",
    "join_lines",
    "open_scene",
    "with_opacity",
]

#: Hover of a line named by its trace: the name, the abscissa and the value.
HOVER = "<b>%{fullData.name}</b><br>%{x}<br>%{y:.4g}<extra></extra>"

#: Hover of a trace that joins many lines: the name of the line is the ``text`` of each point.
HOVER_TEXT = "<b>%{text}</b><br>%{x}<br>%{y:.4g}<extra></extra>"

#: From this many points, a cloud is drawn by the graphics card (``Scattergl``).
WEBGL_FROM = 20_000

#: A cloud of more points than this is drawn from a sample of this size: a page that holds a
#: million points weighs tens of megabytes and the browser struggles with it.
MAX_CLOUD_POINTS = 100_000

#: Seed of that sample, written on the figure.
CLOUD_SEED = 0

#: The first character of a matplotlib hatch, as the shape of a plotly pattern.
_PATTERNS = {"/": "/", "\\": "\\", "x": "x", "-": "-", "|": "|", "+": "+", ".": ".", "o": "."}

#: The size of a theme is in inches; a plotly figure is in pixels.
PIXELS_PER_INCH = 96

register_messages(
    "viz",
    {
        "viz.interactive.missing": {
            "en": 'the interactive figures need plotly: pip install "pyxtviz[interactive]".',
            "fr": "les figures interactives ont besoin de plotly : pip install "
            '"pyxtviz[interactive]".',
        },
        "viz.interactive.median": {"en": "median", "fr": "médiane"},
        "viz.interactive.mean": {"en": "mean", "fr": "moyenne"},
        "viz.interactive.points": {
            "en": "{shown} of {total} points drawn (seed {seed})",
            "fr": "{shown} points sur {total} affichés (graine {seed})",
        },
        "viz.option.size": {
            "en": "{name} must be None or a positive number of pixels, got {given!r}.",
            "fr": "{name} doit valoir None ou un nombre de pixels positif, reçu {given!r}.",
        },
    },
)


def import_plotly(lang: Lang | None = None) -> Any:
    """Import ``plotly.graph_objects`` or raise an ``ImportError`` that says what to install.

    Parameters
    ----------
    lang
        ``"en"`` or ``"fr"``: language of the message.

    Returns
    -------
    module
        ``plotly.graph_objects``.

    Raises
    ------
    ImportError
        If plotly is not installed.
    """
    try:
        import plotly.graph_objects as go
    except ImportError:
        raise ImportError(message("viz.interactive.missing", lang)) from None
    return go


def _pixels(name: str, value: object, lang: Lang) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float) or not value > 0:
        raise error("viz.option.size", lang, name=name, given=value)
    return round(value)


def _font_family(theme: Theme) -> str:
    if theme.font == "latin_modern":
        return "Latin Modern Roman, CMU Serif, Georgia, serif"
    return "DejaVu Sans, Arial, Helvetica, sans-serif"


def _font_size(theme: Theme) -> int:
    size = theme.rc.get("font.size", 10)
    points = float(size) if isinstance(size, int | float) else 10.0
    return round(points * PIXELS_PER_INCH / 72)


class Scene:
    """Where one interactive figure is drawn, with the options of the group ``style`` checked.

    Attributes
    ----------
    fig
        The plotly ``Figure``; :meth:`subplots` replaces it by a figure with several panels
        (take it again from ``scene.fig`` afterwards).
    theme
        The theme in use: read its colours rather than writing any in the figure.
    palette
        The palette asked for, or ``None`` when the call did not give one.
    lang
        ``"en"`` or ``"fr"``: the language of the texts of the figure.
    default_title
        The title the figure proposes; it is used when the call gives ``title=None``.
    """

    def __init__(
        self,
        fig: go.Figure,
        theme: Theme,
        palette: Palette | None,
        lang: Lang,
        title: str | None,
        legend: bool | None,
        size: tuple[int | None, int | None],
    ) -> None:
        self.fig = fig
        self.theme = theme
        self.palette = palette
        self.lang = lang
        self.default_title: str | None = None
        self._title = title
        self._legend = legend
        self._size = size
        self.rows = 1
        self.plot_background: str | None = None

    @property
    def colors(self) -> tuple[str, ...]:
        """The colours of the figure, in order: the categorical palette, else the theme's cycle."""
        if self.palette is not None and self.palette.kind == "categorical":
            return self.palette.colors
        return self.theme.colors

    @property
    def colorscale(self) -> list[list[Any]]:
        """The colour scale for a continuous variable: the palette asked for, else ``viridis``."""
        palette = self.palette
        if palette is None or palette.kind == "categorical":
            palette = PALETTES.spec("viridis")
        return _scale(palette)

    @property
    def diverging_colorscale(self) -> list[list[Any]]:
        """The colour scale for a variable with a middle (correlations).

        The diverging palette asked for, else ``blue_vermilion`` (checked for colour-blind readers).
        """
        palette = self.palette
        if palette is None or palette.kind != "diverging":
            palette = PALETTES.spec("blue_vermilion")
        return _scale(palette)

    def subplots(self, rows: int, columns: int, **options: Any) -> go.Figure:
        """Replace the figure by one with ``rows`` x ``columns`` panels and return it.

        Parameters
        ----------
        rows, columns
            Shape of the grid.
        **options
            Passed to ``plotly.subplots.make_subplots`` (``shared_xaxes``, ``subplot_titles``...).

        Returns
        -------
        plotly.graph_objects.Figure
            The new figure, also ``scene.fig``.
        """
        from plotly.subplots import make_subplots

        self.fig = make_subplots(rows=rows, cols=columns, **options)
        self.rows = rows
        return self.fig

    def note(self, text: str, *, y: float = -0.16) -> None:
        """Write a small note under the figure, at the right (the sample, the blocks of a map).

        Parameters
        ----------
        text
            The note; nothing is written when it is empty.
        y
            Height in the units of the paper (0 is the bottom of the plot area).
        """
        if text:
            self.fig.add_annotation(
                text=text,
                xref="paper",
                yref="paper",
                x=1,
                y=y,
                xanchor="right",
                yanchor="top",
                showarrow=False,
                font={"color": self.theme.muted, "size": 11},
            )

    def corner_note(self, text: str, *, row: int | None = None, col: int | None = None) -> None:
        """Write a small note in the top right corner of a panel (its dispersion, a count).

        Parameters
        ----------
        text
            The note.
        row, col
            The panel (1-based) when the figure has several; omit for a figure of one panel.
        """
        self.fig.add_annotation(
            text=text,
            xref="x domain",
            yref="y domain",
            x=0.99,
            y=0.97,
            xanchor="right",
            yanchor="top",
            showarrow=False,
            font={"color": self.theme.muted, "size": 11},
            row=row,
            col=col,
        )

    def end_label(self, x: Any, values: Any, text: str, colour: str, *, yshift: int = 0) -> None:
        """Name a line at its last observed point (a highlighted unit).

        Parameters
        ----------
        x, values
            The line; ``NaN`` values are skipped, nothing is written if all are.
        text
            The name.
        colour
            Colour of the text, usually that of the line.
        yshift
            Pixels to move the name up (negative: down), so that two names do not overlap.
        """
        observed = np.flatnonzero(~np.isnan(np.asarray(values, dtype=float)))
        if observed.size == 0:
            return
        last = int(observed[-1])
        self.fig.add_annotation(
            x=x[last],
            y=float(values[last]),
            text=text,
            showarrow=False,
            xanchor="left",
            xshift=4,
            yshift=yshift,
            font={"color": colour, "size": 12},
        )

    def end_labels(self, x: Any, rows: Any, names: Sequence[str], colours: Sequence[str]) -> None:
        """Name each line at its last observed point, moving the names apart so they stay readable.

        Parameters
        ----------
        x
            Abscissae shared by the lines.
        rows
            One row of values per line (``NaN`` where not observed).
        names
            The name of each line.
        colours
            The colour of each name.
        """
        ends: list[tuple[int, int, float]] = []
        for index, row in enumerate(rows):
            observed = np.flatnonzero(~np.isnan(np.asarray(row, dtype=float)))
            if observed.size:
                ends.append((index, int(observed[-1]), float(row[observed[-1]])))
        if not ends:
            return
        everything = np.concatenate([np.asarray(r, dtype=float).ravel() for r in rows])
        low, high = float(np.nanmin(everything)), float(np.nanmax(everything))
        height = (self._size[1] or round(self.theme.panel_height * PIXELS_PER_INCH)) - 110
        scale = height / (high - low if high > low else 1.0)
        placed: list[float] = []
        shifts: dict[int, float] = {}
        for index, _, value in sorted(ends, key=lambda e: e[2]):
            position = (value - low) * scale
            if placed and position < placed[-1] + 14:
                position = placed[-1] + 14  # at least 14 pixels between two names
            shifts[index] = position - (value - low) * scale
            placed.append(position)
        for index, last, value in ends:
            self.fig.add_annotation(
                x=x[last],
                y=value,
                text=names[index],
                showarrow=False,
                xanchor="left",
                xshift=4,
                yshift=shifts[index],
                font={"color": colours[index], "size": 12},
            )

    def band(
        self,
        x: Any,
        lower: Any,
        upper: Any,
        colour: str,
        *,
        opacity: float = 0.16,
        name: str = "",
        **where: Any,
    ) -> None:
        """Shade the area between two curves (a median band, an interval), with no hover of its own.

        Parameters
        ----------
        x
            Abscissae of both curves.
        lower, upper
            The curves; the area between them is filled.
        colour
            Colour ``#rrggbb`` of the area.
        opacity
            Opacity of the fill.
        name
            Name of the pair of traces (for the legend group).
        **where
            ``row`` and ``col`` of the panel, when there are several.
        """
        edge = {"color": "rgba(0,0,0,0)", "width": 0}
        self.fig.add_scatter(
            x=x, y=upper, mode="lines", line=edge, hoverinfo="skip", showlegend=False, **where
        )
        self.fig.add_scatter(
            x=x,
            y=lower,
            mode="lines",
            line=edge,
            fill="tonexty",
            fillcolor=with_opacity(colour, opacity),
            hoverinfo="skip",
            showlegend=False,
            name=name,
            **where,
        )

    def hline(
        self,
        y: float,
        colour: str,
        *,
        dash: str = "dot",
        width: float = 1.0,
        above: bool = False,
        **where: Any,
    ) -> None:
        """Draw a horizontal reference line across the plot area (zero, a base of 100).

        Parameters
        ----------
        y
            Height of the line, in data units.
        colour
            Colour ``#rrggbb``.
        dash
            Plotly dash: ``"solid"``, ``"dot"``, ``"dash"``.
        width
            Width in pixels.
        above
            Draw the line over the marks. Bars and cells hide a line drawn under them (the
            default, for the base of bars and for guides behind lines and points).
        **where
            ``row`` and ``col`` of the panel, when there are several.
        """
        self.fig.add_shape(
            type="line",
            xref="x domain",
            yref="y",
            x0=0,
            x1=1,
            y0=y,
            y1=y,
            layer="above" if above else "below",
            line={"color": colour, "width": width, "dash": dash},
            **where,
        )

    def vline(
        self,
        x: Any,
        colour: str,
        *,
        dash: str = "solid",
        width: float = 1.0,
        above: bool = False,
        **where: Any,
    ) -> None:
        """Draw a vertical reference line across the plot area (a base period, an event).

        Parameters
        ----------
        x
            Position of the line, in data units (a date works).
        colour
            Colour ``#rrggbb``.
        dash
            Plotly dash: ``"solid"``, ``"dot"``, ``"dash"``.
        width
            Width in pixels.
        above
            Draw the line over the marks. Bars and cells hide a line drawn under them (the
            default, for the base of bars and for guides behind lines and points).
        **where
            ``row`` and ``col`` of the panel, when there are several.
        """
        self.fig.add_shape(
            type="line",
            xref="x",
            yref="y domain",
            x0=x,
            x1=x,
            y0=0,
            y1=1,
            layer="above" if above else "below",
            line={"color": colour, "width": width, "dash": dash},
            **where,
        )

    def cloud(
        self, x: Any, y: Any, colour: str, hovertemplate: str, *, name: str = "", **where: Any
    ) -> None:
        """Draw a cloud of points in the style that suits their number (size, opacity, WebGL).

        Above :data:`MAX_CLOUD_POINTS` points, a sample is drawn (the same at every call, with the
        smallest and the largest values, so that the axes keep their extent) and the panel says
        so.  What the figure computes (lines, means, counts) still uses every point.

        Parameters
        ----------
        x, y
            The points.
        colour
            Colour ``#rrggbb``.
        hovertemplate
            What the pointer says over a point (plotly template).
        name
            Name of the trace.
        **where
            ``row`` and ``col`` of the panel, when there are several.
        """
        total = int(np.size(x))
        if total > MAX_CLOUD_POINTS:
            x, y = np.asarray(x), np.asarray(y)
            keep = np.random.default_rng(CLOUD_SEED).choice(
                total, MAX_CLOUD_POINTS - 4, replace=False
            )
            ends = [np.argmin(x), np.argmax(x), np.argmin(y), np.argmax(y)]
            keep = np.union1d(keep, ends)
            x, y = x[keep], y[keep]
            self.fig.add_annotation(
                text=message(
                    "viz.interactive.points",
                    self.lang,
                    shown=int(keep.size),
                    total=total,
                    seed=CLOUD_SEED,
                ),
                xref="x domain",
                yref="y domain",
                x=0.99,
                y=0.02,
                xanchor="right",
                yanchor="bottom",
                showarrow=False,
                font={"color": self.theme.muted, "size": 11},
                **where,
            )
        style = point_style(int(np.size(x)))
        kind = self.fig.add_scattergl if np.size(x) >= WEBGL_FROM else self.fig.add_scatter
        kind(
            x=x,
            y=y,
            mode="markers",
            name=name,
            marker={
                "color": colour,
                "size": round(sqrt(style.size) * PIXELS_PER_INCH / 72, 1),
                "opacity": style.alpha,
                "line": {"width": 0.6, "color": self.theme.background},
            },
            hovertemplate=hovertemplate,
            showlegend=False,
            **where,
        )

    def pattern(self, index: int, colour: str) -> dict[str, Any] | None:
        """Return the ``fillpattern`` of the ``index``-th filled area, or ``None`` for a plain fill.

        Only a theme that lists hatches (``mono``, ``accessible``) gives any, in the order of the
        colours, so that areas stay apart without their colours.

        Parameters
        ----------
        index
            Rank of the area (0 for the first).
        colour
            Colour ``#rrggbb`` of the area, which stays the background of the pattern.

        Returns
        -------
        dict or None
            For example ``{"shape": "/", ...}``, to pass as ``fillpattern`` or ``marker_pattern``.
        """
        hatches = self.theme.hatches
        shape = _PATTERNS.get((hatches[index % len(hatches)] or " ")[:1]) if hatches else None
        if shape is None:
            return None
        return {
            "shape": shape,
            "bgcolor": colour,
            "fgcolor": self.theme.ink,
            "size": 6,
            "solidity": 0.25,
        }

    def height_for_rows(self, per_row: int, extra: int = 80) -> None:
        """Make the figure ``per_row`` pixels high per row of panels, unless ``height=`` is set."""
        if self._size[1] is None:
            self._size = (self._size[0], per_row * self.rows + extra)

    def finish(self) -> None:
        """Put the look of the theme, the title, the legend and the decimal comma."""
        theme, fig = self.theme, self.fig
        width = self._size[0] or round(theme.width * PIXELS_PER_INCH)
        height = self._size[1] or round(theme.panel_height * PIXELS_PER_INCH)
        text = self._title if self._title is not None else self.default_title
        if text:
            text = text.replace(chr(10), "<br>")  # plotly breaks lines with <br>
        if text and self._title is None and self.lang == "fr":
            text = comma_in(text)  # the figure's own title; a title given by the user is theirs
        fig.update_layout(
            template="none",
            width=width,
            height=height,
            paper_bgcolor=theme.background,
            plot_bgcolor=self.plot_background or theme.background,
            font={"family": _font_family(theme), "color": theme.ink, "size": _font_size(theme)},
            colorway=list(self.colors),
            hoverlabel={"bgcolor": theme.background, "font": {"color": theme.ink}},
            margin={"l": 60, "r": 30, "t": 60 if text else 30, "b": 50},
            title={"text": text, "x": 0.02, "xanchor": "left"} if text else {"text": ""},
            separators=", " if self.lang == "fr" else ".,",
        )
        axis = {
            "showgrid": True,
            "gridcolor": theme.grid,
            "gridwidth": 0.6,
            "zeroline": False,
            "showline": True,
            "linecolor": theme.muted,
            "ticks": "outside",
            "tickcolor": theme.muted,
            "automargin": True,
            "title": {"font": {"color": theme.muted}},
        }
        fig.update_xaxes(**axis)
        fig.update_yaxes(**axis)
        if self._legend is not None:
            fig.update_layout(showlegend=self._legend)


def ink_on(colour: str) -> str:
    """Return white or near black, whichever is readable on the colour ``#rrggbb``."""
    red, green, blue = (int(colour.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return "#ffffff" if 0.299 * red + 0.587 * green + 0.114 * blue < 0.6 else "#111111"


def _plain(x: Any) -> list[Any]:
    """Return the abscissae as a list plotly reads: datetimes as ``datetime``, not nanoseconds."""
    values = np.asarray(x)
    if values.dtype.kind == "M":
        return list(values.astype("datetime64[ms]").astype(object))
    return list(values.tolist())


def join_lines(lines: Iterable[tuple[Any, Any, str]]) -> tuple[list[Any], list[Any], list[str]]:
    """Join many lines into the data of one trace, cut between the lines (``None`` separators).

    Hundreds of grey lines drawn as one trace stay light; the name of each line is kept per point
    so that the pointer can say which one it is over.

    Parameters
    ----------
    lines
        ``(x, y, name)`` of each line; a ``NaN`` in ``y`` cuts the line too.

    Returns
    -------
    tuple of list
        ``x``, ``y`` and the name of the line of each point (use as ``text=`` with ``%{text}``).
    """
    xs: list[Any] = []
    ys: list[Any] = []
    names: list[str] = []
    for x, y, name in lines:
        pieces = _plain(x)
        xs += [*pieces, None]
        ys += [*np.asarray(y, dtype=float).tolist(), None]
        names += [name] * (len(pieces) + 1)
    return xs, ys, names


def with_opacity(colour: str, opacity: float) -> str:
    """Return the colour ``#rrggbb`` as the ``rgba(...)`` string plotly wants for a fill.

    Parameters
    ----------
    colour
        A colour ``#rrggbb`` (the colours of themes and palettes all are).
    opacity
        Between 0 (transparent) and 1.

    Returns
    -------
    str
        For example ``"rgba(0,114,178,0.12)"``.
    """
    red, green, blue = (int(colour.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({red},{green},{blue},{opacity})"


def _scale(palette: Palette) -> list[list[Any]]:
    """Return the palette as a plotly colour scale: nine anchors from 0 to 1."""
    anchors = palette.sample(9) if palette.kind != "categorical" else palette.colors
    last = max(len(anchors) - 1, 1)
    return [[i / last, colour] for i, colour in enumerate(anchors)]


@contextmanager
def open_scene(
    *,
    width: object = None,
    height: object = None,
    lang: object = None,
    title: object = None,
    legend: object = None,
    theme: str | Theme | None = None,
    palette: Any = None,
) -> Iterator[Scene]:
    """Open the scene of an interactive figure: check the options of the group ``style``.

    Parameters
    ----------
    width, height
        Size in pixels of the figure pyxtviz creates (``None``: the size of the theme).
    lang
        ``"en"`` or ``"fr"``; ``None`` is the global option of ``pyxtpanel``.
    title
        ``None`` for the title the figure proposes, ``""`` for none, or a text.
    legend
        ``None`` to leave the legend as drawn, ``True`` to show one, ``False`` to hide it.
    theme
        The name of a theme, a ``Theme`` of your own, or ``None`` for the current theme.
    palette
        The name of a palette, a list of colours, a ``Palette`` or ``None`` (the colours of the
        theme).

    Yields
    ------
    Scene
        The figure to draw on; the theme, the title and the legend are put when the block ends
        without an exception.

    Raises
    ------
    VizError
        If an option has an invalid value.
    ImportError
        If plotly is not installed (``pip install "pyxtviz[interactive]"``).
    """
    language = check_style_options(lang, title, legend)
    size = (_pixels("width", width, language), _pixels("height", height, language))
    chosen = resolve_theme(theme, language)
    chosen_palette = resolve_palette(palette, language)
    go = import_plotly(language)
    scene = Scene(
        go.Figure(),
        chosen,
        chosen_palette,
        language,
        title if isinstance(title, str) else None,
        legend if isinstance(legend, bool) else None,
        size,
    )
    yield scene
    scene.finish()

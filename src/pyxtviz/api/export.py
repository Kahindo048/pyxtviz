"""``save_figure``: write a figure as PNG, PDF or SVG, at the size of a page (layer 6)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

import matplotlib
from pyxtpanel import get_options
from pyxtpanel.extend import Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.style._theme import Theme, rc_params
from pyxtviz.style.context import resolve_theme

if TYPE_CHECKING:
    from matplotlib.figure import Figure

__all__ = ["FORMATS", "PAGES", "save_figure"]

#: The formats written, by extension.
FORMATS: Final = (".png", ".pdf", ".svg")

#: Width in inches of the formats of page; the height keeps the proportions of the figure.
#: ``full`` is the text width of an A4 page with 1 in margins (as the ``paper`` theme); ``column``
#: is a narrow column of a two-column article; ``slide`` is a 16:9 slide, whose height is fixed.
PAGES: Final[Mapping[str, tuple[float, float | None]]] = MappingProxyType(
    {"column": (3.1, None), "full": (6.27, None), "slide": (10.0, 5.625)}
)

register_messages(
    "viz",
    {
        "viz.export.format": {
            "en": "unknown figure format {suffix!r}; use one of .png, .pdf, .svg.",
            "fr": "format de figure inconnu {suffix!r} ; utilisez .png, .pdf ou .svg.",
        },
        "viz.export.page": {
            "en": "unknown page format {page!r}; use one of {allowed}.",
            "fr": "format de page inconnu {page!r} ; utilisez l'un de {allowed}.",
        },
    },
)


def save_figure(
    fig: Figure,
    path: str | Path,
    *,
    dpi: int = 200,
    formats: Sequence[str] | None = None,
    page: str | None = None,
    theme: str | Theme | None = None,
    lang: Lang | None = None,
) -> list[Path]:
    """Write ``fig`` as PNG, PDF or SVG according to the extension of ``path``.

    The figure is written with the settings of its theme (a PDF keeps its text as text, an SVG
    too), and is left as it was, size included.

    Parameters
    ----------
    fig
        The figure to write.
    path
        Destination; the extension (``.png``, ``.pdf`` or ``.svg``) gives the format.
    dpi
        Resolution of the raster formats.
    formats
        Extensions to write instead of that of ``path``, one file each (for example
        ``(".png", ".pdf")``).
    page
        ``"column"``, ``"full"`` or ``"slide"``: write at that width (see :data:`PAGES`), keeping
        the proportions of the figure (a slide has a fixed height).  ``None`` keeps the size.
    theme
        The theme whose settings apply (default: the theme the figure was drawn with, else the
        current one).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    list of pathlib.Path
        The files written.

    Raises
    ------
    VizError
        If an extension is not ``.png``, ``.pdf`` or ``.svg``, or ``page`` is not a known format.
    """
    language: Lang = lang if lang is not None else get_options().lang
    target = Path(path)
    suffixes = (
        tuple(s.lower() for s in formats) if formats is not None else (target.suffix.lower(),)
    )
    for suffix in suffixes:
        if suffix not in FORMATS:
            raise VizError(
                message("viz.export.format", language, suffix=suffix), key="viz.export.format"
            )
    if page is not None and page not in PAGES:
        raise VizError(
            message("viz.export.page", language, page=page, allowed=", ".join(PAGES)),
            key="viz.export.page",
        )
    chosen = resolve_theme(
        theme if theme is not None else getattr(fig, "pyxtviz_theme", None), language
    )
    original = tuple(fig.get_size_inches())
    written: list[Path] = []
    try:
        if page is not None:
            width, height = PAGES[page]
            fig.set_size_inches(
                width, height if height is not None else width * original[1] / original[0]
            )
        with matplotlib.rc_context(rc_params(chosen)):
            for suffix in suffixes:
                out = target.with_suffix(suffix)
                fig.savefig(out, dpi=dpi)
                written.append(out)
    finally:
        fig.set_size_inches(*original)
    return written

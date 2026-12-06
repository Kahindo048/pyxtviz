"""Checks of the options ``lang``, ``title`` and ``legend`` that every figure shares (layer 2).

The canvas of matplotlib (:func:`pyxtviz.style.canvas.open_canvas`) and the one of the interactive
engine (:func:`pyxtviz.interactive._canvas.open_scene`) check the same three options with the same
messages; this module holds that part, which needs neither matplotlib nor plotly.
"""

from __future__ import annotations

from pyxtpanel import get_options
from pyxtpanel.extend import Lang, message, register_messages

from pyxtviz._errors import VizError

__all__ = ["check_style_options", "error"]

register_messages(
    "viz",
    {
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
    },
)


def error(key: str, lang: Lang | None, /, **fields: object) -> VizError:
    """Return the ``VizError`` of the message ``key``, worded in ``lang``.

    Parameters
    ----------
    key
        Key of the message, as registered with ``register_messages``.
    lang
        ``"en"``, ``"fr"`` or ``None`` (the global option).
    **fields
        What the message names.

    Returns
    -------
    VizError
        The error, carrying ``key``.
    """
    return VizError(message(key, lang, **fields), key=key)


def check_style_options(lang: object, title: object, legend: object) -> Lang:
    """Check ``lang``, ``title`` and ``legend`` and return the language of the figure.

    Parameters
    ----------
    lang
        ``"en"``, ``"fr"`` or ``None`` (the global option of ``pyxtpanel``).
    title
        ``None``, a text or ``""``.
    legend
        ``None``, ``True`` or ``False``.

    Returns
    -------
    str
        ``"en"`` or ``"fr"``.

    Raises
    ------
    VizError
        If one of the three has an invalid value.
    """
    if lang is not None and lang not in ("en", "fr"):
        raise error("viz.option.lang", None, given=lang)
    language: Lang = lang if lang is not None else get_options().lang
    if title is not None and not isinstance(title, str):
        raise error("viz.option.title", language, title=title)
    if legend is not None and not isinstance(legend, bool):
        raise error("viz.option.legend", language, legend=legend)
    return language

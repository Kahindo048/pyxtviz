"""The current theme: ``set_theme``, ``theme(...)`` and ``list_themes`` (layer 2).

Which theme applies to a figure, by priority: the ``theme=`` of the call; else the block
``with theme("dark"):``; else ``set_theme("slides")``; else ``"paper"``.  The name of the current
theme is kept here, in a context variable: nothing is written into matplotlib's ``rcParams``.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

from pyxtpanel.extend import Lang

from pyxtviz.style._theme import THEMES, Theme, get_theme

__all__ = ["current_theme", "list_themes", "resolve_theme", "set_theme", "theme"]

#: The theme of a call that does not choose one (a name, or a ``Theme`` of the user's).
_CURRENT: ContextVar[str | Theme] = ContextVar("pyxtviz_theme", default="paper")


def current_theme(lang: Lang | None = None) -> Theme:
    """Return the theme that applies to a figure that does not choose one.

    Parameters
    ----------
    lang
        ``"en"`` or ``"fr"``: language of the error, if any.

    Returns
    -------
    Theme
        ``"paper"`` unless ``set_theme`` or an enclosing ``theme(...)`` block says otherwise.
    """
    return get_theme(_CURRENT.get(), lang)


def set_theme(name: str | Theme) -> None:
    """Choose the theme of the figures drawn from now on.

    Parameters
    ----------
    name
        The name of a theme (see :func:`list_themes`) or a ``Theme`` of your own.

    Raises
    ------
    VizError
        If there is no such theme.
    """
    get_theme(name)  # refused now, not at the next figure
    _CURRENT.set(name)


@contextmanager
def theme(name: str | Theme) -> Iterator[Theme]:
    """Use a theme for the figures drawn inside a ``with`` block, then go back.

    Parameters
    ----------
    name
        The name of a theme or a ``Theme`` of your own.

    Yields
    ------
    Theme
        The theme in use inside the block.

    Raises
    ------
    VizError
        If there is no such theme.
    """
    chosen = get_theme(name)
    token = _CURRENT.set(name)
    try:
        yield chosen
    finally:
        _CURRENT.reset(token)


def list_themes() -> list[str]:
    """Return the names of the themes, sorted.

    Returns
    -------
    list of str
        The registered themes.
    """
    return THEMES.names()


def resolve_theme(argument: str | Theme | None, lang: Lang | None = None) -> Theme:
    """Return the theme of a call: its ``theme=`` argument, else the current theme.

    Parameters
    ----------
    argument
        The ``theme=`` option of the call: a name, a ``Theme`` or ``None``.
    lang
        ``"en"`` or ``"fr"``: language of the error, if any.

    Returns
    -------
    Theme
        The theme to apply.

    Raises
    ------
    VizError
        If ``argument`` is neither ``None``, a name nor a ``Theme``, or names no theme.
    """
    return current_theme(lang) if argument is None else get_theme(argument, lang)

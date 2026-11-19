"""``Theme`` and the registry of the themes (layer 2).

A theme is data: a frozen record of plain values, with no matplotlib in it, so that listing the
themes or asking for one never imports matplotlib.  The figures read their colours from the
theme (``ink``, ``muted``, ``grey``, ``colors``), never hard-coded, which is what lets a theme
change the look of every figure.  The theme is applied by :func:`rc_params`, inside a ``rc_context``
opened with the canvas, so nothing leaks into the settings of matplotlib.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal

from pyxtpanel.extend import Lang, Registry, message, register_messages

from pyxtviz._errors import VizError

__all__ = ["THEMES", "Theme", "get_theme", "rc_params", "register_theme"]

register_messages(
    "viz",
    {
        "viz.option.theme_unknown": {
            "en": "unknown theme {name!r}; available: {available}.",
            "fr": "thème inconnu {name!r} ; disponibles : {available}.",
        },
        "viz.option.theme_type": {
            "en": "theme must be the name of a theme, a Theme or None, got {got!r}.",
            "fr": "theme doit être le nom d'un thème, un Theme ou None, reçu {got!r}.",
        },
    },
)


@dataclass(frozen=True)
class Theme:
    """How the figures look: colours, sizes and the settings of matplotlib.

    Attributes
    ----------
    name
        Name of the theme (``"paper"``).
    summary
        One line, in English, on what the theme is for.
    rc
        Settings for ``matplotlib.rc_context`` (plain values; the font and the colour cycle are
        added by :func:`rc_params`).
    colors
        The colour cycle, in order: the first two carry the contrast of a figure.
    ink, muted, grey, grid
        Text and marks (``ink``), secondary text and axes (``muted``), what is set aside
        (``grey``), the grid.
    background
        Colour of the figure and of the axes.
    width
        Width of a figure, in inches.
    panel_height
        Height of one panel, in inches.
    font
        ``"latin_modern"`` (used when the machine has it) or ``"default"``.
    redundant
        Whether figures add line styles and markers to the colours, so that a series stays
        recognisable without colour.
    hatches
        Hatch patterns (matplotlib's ``hatch``) that figures add to the filled areas and bars that
        the colours tell apart, in the order of the colours; empty for a theme that relies on
        colour.  A pattern of ``""`` leaves that fill plain.
    """

    name: str
    summary: str
    colors: tuple[str, ...]
    ink: str
    muted: str
    grey: str
    grid: str
    width: float
    panel_height: float
    font: Literal["latin_modern", "default"] = "default"
    redundant: bool = False
    background: str = "#ffffff"
    rc: Mapping[str, Any] = field(default_factory=dict)
    hatches: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.name or not self.colors or self.width <= 0 or self.panel_height <= 0:
            raise ValueError(f"invalid Theme {self.name!r}")
        object.__setattr__(self, "rc", MappingProxyType(dict(self.rc)))


#: The themes that were registered (``paper``, ``screen``, ``slides``, ``dark``...).
THEMES: Registry[Theme] = Registry("theme", package="pyxtviz.style.themes")


#: Line styles and markers that go with the colours of a theme with ``redundant=True``.
_STYLES = ("-", "--", "-.", ":")
_MARKERS = ("o", "s", "^", "D", "v", "P", "X", "*")

#: What was registered, to refuse a second theme under the same name (the registry of ``pyxtpanel``
#: lets a function of the same name replace another).
_REGISTERED: dict[str, Theme] = {}


def register_theme(theme: Theme) -> Theme:
    """Register ``theme`` under its name and return it (one theme per module of ``themes/``).

    Parameters
    ----------
    theme
        The theme to register.

    Returns
    -------
    Theme
        The same theme.

    Raises
    ------
    ValueError
        If another theme already has that name (registering the same theme again is harmless).
    """
    known = _REGISTERED.get(theme.name)
    if known is not None and known != theme:
        raise ValueError(f"theme {theme.name!r} is already registered with other settings")

    def build() -> Theme:
        return theme

    build.__qualname__ = f"theme.{theme.name}"
    THEMES.register(theme.name, theme)(build)
    _REGISTERED[theme.name] = theme
    return theme


def get_theme(theme: str | Theme, lang: Lang | None = None) -> Theme:
    """Return a theme from its name (or return a ``Theme`` as it is).

    Parameters
    ----------
    theme
        The name of a registered theme, or a ``Theme`` (a theme of your own).
    lang
        ``"en"`` or ``"fr"``: language of the error (default: the global option).

    Returns
    -------
    Theme
        The theme.

    Raises
    ------
    VizError
        If ``theme`` is neither a name nor a ``Theme``, or no theme has that name (the message
        lists them).
    """
    if isinstance(theme, Theme):
        return theme
    if not isinstance(theme, str):
        raise VizError(
            message("viz.option.theme_type", lang, got=theme), key="viz.option.theme_type"
        )
    if theme not in THEMES:
        raise VizError(
            message(
                "viz.option.theme_unknown", lang, name=theme, available=", ".join(THEMES.names())
            ),
            key="viz.option.theme_unknown",
        )
    return THEMES.spec(theme)


def rc_params(theme: Theme, colors: Sequence[str] | None = None) -> dict[Any, Any]:
    """Return the settings of matplotlib that apply ``theme`` (for ``matplotlib.rc_context``).

    Parameters
    ----------
    theme
        The theme.
    colors
        Colours for the colour cycle instead of those of the theme (a categorical palette).

    Returns
    -------
    dict
        The background, the ``rc`` of the theme, the font (Latin Modern Roman when asked for and
        found, else the default sans-serif) and the colour cycle.
    """
    from cycler import cycler

    from pyxtviz.style.fonts import latin_modern

    serif = theme.font == "latin_modern" and latin_modern()
    params: dict[Any, Any] = {
        "font.family": "Latin Modern Roman" if serif else "DejaVu Sans",
        "mathtext.fontset": "cm" if serif else "dejavusans",
    }
    params["figure.facecolor"] = params["axes.facecolor"] = theme.background
    params["savefig.facecolor"] = theme.background
    params.update(theme.rc)
    cycle = list(colors if colors is not None else theme.colors)
    prop = cycler(color=cycle)
    if theme.redundant:  # line styles and markers as well, so a series survives without colour
        size = max(len(cycle), len(_MARKERS))  # eight series before a combination comes back
        prop = cycler(color=[cycle[i % len(cycle)] for i in range(size)])
        prop += cycler(linestyle=[_STYLES[i % len(_STYLES)] for i in range(size)])
        prop += cycler(marker=[_MARKERS[i % len(_MARKERS)] for i in range(size)])
    params["axes.prop_cycle"] = prop
    return params

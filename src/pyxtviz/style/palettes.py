"""Palettes: categorical, sequential and diverging, with an automatic check (layer 2).

A palette is data (a name, a kind, colours or the name of a matplotlib colour map).  The ones that
say they are readable by colour-blind people (``colorblind_safe``) are checked by
:func:`check_palette`, and a test runs the check on each of them: a palette cannot claim it
without passing.

The check, with the simulation of :mod:`pyxtviz.style.cvd`:

* categorical: under normal vision and the three deficiencies, no two colours closer than
  :data:`MIN_DIFFERENCE`;
* sequential: the lightness changes in one direction, in all four ways of seeing;
* diverging: the two ends stay at least :data:`MIN_DIFFERENCE` apart in all four ways of seeing and
  the middle is the lightest colour.

:data:`MIN_DIFFERENCE` (15, in CIE 1976 colour difference) is **empirical**, not a standard: it is
what the Okabe-Ito palette, which was designed for this, keeps in its worst case (16.1 in the
measure of 18/11/2026).  The colours of Okabe and Ito (named and drawn on the page of the authors,
https://jfly.uni-koeln.de/color/) were confirmed against several secondary sources that agree; the
original table (Wong, Nature Methods 8, 441, 2011) could not be read.
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal

import numpy as np
from pyxtpanel.extend import Lang, Registry, message, register_messages

from pyxtviz._errors import VizError, VizWarning
from pyxtviz.style import cvd

if TYPE_CHECKING:
    from matplotlib.colors import Colormap

__all__ = [
    "MIN_DIFFERENCE",
    "PALETTES",
    "Palette",
    "check_palette",
    "get_palette",
    "list_palettes",
    "resolve_palette",
]

#: Smallest colour difference (CIE 1976) kept between two colours of a palette that claims to be
#: readable by colour-blind people; empirical (see the module documentation).
MIN_DIFFERENCE: Final = 15.0

register_messages(
    "viz",
    {
        "viz.option.palette_unknown": {
            "en": "unknown palette {name!r}; available: {available}.",
            "fr": "palette inconnue {name!r} ; disponibles : {available}.",
        },
        "viz.option.palette_type": {
            "en": "palette must be the name of a palette, a list of colours, a Palette or None, "
            "got {got!r}.",
            "fr": "palette doit être le nom d'une palette, une liste de couleurs, une Palette ou "
            "None, reçu {got!r}.",
        },
        "viz.option.palette_color": {
            "en": "palette: {colour!r} is not a colour matplotlib knows.",
            "fr": "palette : {colour!r} n'est pas une couleur connue de matplotlib.",
        },
        "viz.option.palette_reused": {
            "en": "{n} groups but the palette has {size} colours: the colours are used again.",
            "fr": "{n} groupes mais la palette a {size} couleurs : les couleurs sont réutilisées.",
        },
    },
)


@dataclass(frozen=True)
class Palette:
    """A set of colours for the figures.

    Attributes
    ----------
    name
        Name of the palette.
    kind
        ``"categorical"`` (groups with no order), ``"sequential"`` (low to high) or
        ``"diverging"`` (two directions around a middle).
    summary
        One line, in English.
    colors
        Colours ``#rrggbb``: the colours themselves (categorical), or the anchors of a colour map
        (diverging, ordered from one end to the other).
    colormap
        Name of a matplotlib colour map, for a sequential palette.
    colorblind_safe
        Whether the palette claims to be readable by colour-blind people; a test then holds it to
        :func:`check_palette`.
    """

    name: str
    kind: Literal["categorical", "sequential", "diverging"]
    summary: str
    colors: tuple[str, ...] = ()
    colormap: str | None = None
    colorblind_safe: bool = False

    def __post_init__(self) -> None:
        if not self.name or not (self.colors or self.colormap):
            raise ValueError(f"invalid Palette {self.name!r}")

    def cmap(self) -> Colormap:
        """Return the palette as a matplotlib colour map (matplotlib is imported here).

        Returns
        -------
        matplotlib.colors.Colormap
            The named map, or one interpolated between the anchors.
        """
        import matplotlib
        from matplotlib.colors import LinearSegmentedColormap

        if self.colormap is not None:
            return matplotlib.colormaps[self.colormap]
        return LinearSegmentedColormap.from_list(self.name, list(self.colors))

    def sample(self, n: int = 9) -> tuple[str, ...]:
        """Return ``n`` colours evenly spread along the palette, as ``#rrggbb``.

        Parameters
        ----------
        n
            Number of colours.

        Returns
        -------
        tuple of str
            For a categorical palette, its first ``n`` colours (cycled if it has fewer).
        """
        if self.kind == "categorical":
            return tuple(self.colors[i % len(self.colors)] for i in range(n))
        from matplotlib.colors import to_hex

        cmap = self.cmap()
        return tuple(to_hex(cmap(x)) for x in np.linspace(0.0, 1.0, n))

    def colors_for(self, n: int, lang: Lang | None = None) -> list[str]:
        """Return one colour per group, using the colours again (with a warning) if too few.

        Parameters
        ----------
        n
            Number of groups.
        lang
            ``"en"`` or ``"fr"``: language of the warning.

        Returns
        -------
        list of str
            ``n`` colours.
        """
        cycle = self.sample(n) if self.kind != "categorical" else self.colors
        if self.kind == "categorical" and n > len(cycle):
            warnings.warn(
                message("viz.option.palette_reused", lang, n=n, size=len(cycle)),
                VizWarning,
                stacklevel=2,
            )
        return [cycle[i % len(cycle)] for i in range(n)]


#: The palettes that were registered.
PALETTES: Registry[Palette] = Registry("palette", package=None)


def _register(palette: Palette) -> Palette:
    def build() -> Palette:
        return palette

    build.__qualname__ = f"palette.{palette.name}"
    PALETTES.register(palette.name, palette)(build)
    return palette


OKABE_ITO = _register(
    Palette(
        name="okabe_ito",
        kind="categorical",
        summary="Eight colours chosen by Okabe and Ito to stay apart for colour-blind readers.",
        colors=(
            "#e69f00",  # orange
            "#56b4e9",  # sky blue
            "#009e73",  # bluish green
            "#f0e442",  # yellow
            "#0072b2",  # blue
            "#d55e00",  # vermilion
            "#cc79a7",  # reddish purple
            "#000000",  # black
        ),
        colorblind_safe=True,
    )
)
VIRIDIS = _register(
    Palette(
        name="viridis",
        kind="sequential",
        summary="Dark purple to yellow, with a steady change of lightness.",
        colormap="viridis",
        colorblind_safe=True,
    )
)
CIVIDIS = _register(
    Palette(
        name="cividis",
        kind="sequential",
        summary="Dark blue to yellow, made for colour-blind readers.",
        colormap="cividis",
        colorblind_safe=True,
    )
)
BLUE_VERMILION = _register(
    Palette(
        name="blue_vermilion",
        kind="diverging",
        summary="Blue to vermilion (two Okabe-Ito colours) through a light middle.",
        colors=("#0072b2", "#f7f7f7", "#d55e00"),
        colorblind_safe=True,
    )
)


def list_palettes(kind: str | None = None) -> list[str]:
    """Return the names of the palettes, sorted, optionally of one kind.

    Parameters
    ----------
    kind
        ``"categorical"``, ``"sequential"`` or ``"diverging"``; ``None`` for all.

    Returns
    -------
    list of str
        The registered palettes.
    """
    return [name for name in PALETTES.names() if kind in (None, PALETTES.spec(name).kind)]


def get_palette(name: str, lang: Lang | None = None) -> Palette:
    """Return a palette from its name.

    Parameters
    ----------
    name
        The name of a registered palette.
    lang
        ``"en"`` or ``"fr"``: language of the error.

    Returns
    -------
    Palette
        The palette.

    Raises
    ------
    VizError
        If no palette has that name (the message lists them).
    """
    if name not in PALETTES:
        raise VizError(
            message(
                "viz.option.palette_unknown", lang, name=name, available=", ".join(PALETTES.names())
            ),
            key="viz.option.palette_unknown",
        )
    return PALETTES.spec(name)


def resolve_palette(
    argument: str | Sequence[str] | Palette | None, lang: Lang | None = None
) -> Palette | None:
    """Turn the option ``palette`` into a :class:`Palette` (``None`` stays ``None``).

    Parameters
    ----------
    argument
        A name, a list of colours (any colour matplotlib knows), a ``Palette`` or ``None``.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    Palette or None
        The palette; a list of colours becomes a categorical palette called ``"custom"``.

    Raises
    ------
    VizError
        If ``argument`` is of another type, names no palette or holds a colour matplotlib does not
        know.
    """
    if argument is None or isinstance(argument, Palette):
        return argument
    if isinstance(argument, str):
        return get_palette(argument, lang)
    if not isinstance(argument, Sequence) or not argument:
        raise VizError(
            message("viz.option.palette_type", lang, got=argument), key="viz.option.palette_type"
        )
    from matplotlib.colors import is_color_like, to_hex

    for colour in argument:
        if not isinstance(colour, str | tuple) or not is_color_like(colour):
            raise VizError(
                message("viz.option.palette_color", lang, colour=colour),
                key="viz.option.palette_color",
            )
    return Palette(
        name="custom",
        kind="categorical",
        summary="Colours given in the call.",
        colors=tuple(to_hex(c) for c in argument),
    )


def check_palette(palette: Palette) -> list[str]:
    """Check that a palette stays readable for colour-blind people; return what fails.

    Parameters
    ----------
    palette
        The palette to check.

    Returns
    -------
    list of str
        One sentence per failure; an empty list means the palette passes.
    """
    problems: list[str] = []
    colors = palette.sample(9) if palette.kind != "categorical" else palette.colors
    seen = {
        name: cvd.simulate(colors, None if name == "normal" else name)
        for name in ("normal", *cvd.DEFICIENCIES)
    }
    if palette.kind == "categorical":
        for name, closest in cvd.report(colors).closest.items():
            if closest < MIN_DIFFERENCE:
                problems.append(f"two colours are only {closest:.1f} apart under {name} vision")
    elif palette.kind == "sequential":
        for name, rgb in seen.items():
            steps = np.diff(cvd.lightness(rgb))
            if not (np.all(steps > 0) or np.all(steps < 0)):
                problems.append(f"the lightness does not change in one direction ({name})")
    else:
        for name, rgb in seen.items():
            ends = float(cvd.delta_e(rgb[[0, -1]])[0, 1])
            if ends < MIN_DIFFERENCE:
                problems.append(f"the two ends are only {ends:.1f} apart under {name} vision")
        light = cvd.lightness(seen["normal"])
        if int(np.argmax(light)) != len(light) // 2:
            problems.append("the middle is not the lightest colour")
    return problems

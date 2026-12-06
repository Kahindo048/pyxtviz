"""``mono``: for a black-and-white print: boxed frame, no grid, line styles and markers."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import INK, light_rc

MONO = register_theme(
    Theme(
        name="mono",
        summary="Black and white print: boxed axes, ticks inside, no grid; line styles and "
        "markers tell the series apart.",
        colors=("#000000", "#444444", "#777777", "#8c8c8c"),
        ink=INK,
        muted="#444444",
        grey="#8c8c8c",
        grid="#d4d4d4",
        width=6.27,
        panel_height=3.2,
        font="latin_modern",
        redundant=True,
        hatches=("", "//", "..", "xx"),
        rc={
            **light_rc(size=9, title=9, dpi=150),
            "axes.edgecolor": "#000000",
            "axes.linewidth": 0.9,
            "axes.spines.top": True,
            "axes.spines.right": True,
            "axes.grid": False,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": True,
            "ytick.right": True,
            "xtick.color": "#000000",
            "ytick.color": "#000000",
            "lines.markersize": 4,
            "legend.frameon": True,
            "legend.edgecolor": "#000000",
            "legend.fancybox": False,
        },
    )
)

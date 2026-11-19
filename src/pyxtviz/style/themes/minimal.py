"""``minimal``: one crimson accent and greys, no grid, no ticks, only a hairline under the data."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

ACCENT, INK, MUTED, GREY = "#d6336c", "#111111", "#5c5c5c", "#8c8c8c"

MINIMAL = register_theme(
    Theme(
        name="minimal",
        summary="One crimson accent and greys; no grid, no ticks, only a hairline under the data.",
        colors=(ACCENT, "#404040", GREY, "#b0b0b0", "#262626", "#666666"),  # one accent, then greys
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid="#ececec",
        width=8.0,
        panel_height=4.5,
        rc={
            **light_rc(size=10, title=11, dpi=110),
            "axes.edgecolor": "#cfcfcf",
            "axes.linewidth": 0.8,
            "axes.labelcolor": MUTED,
            "axes.titlelocation": "left",
            "axes.grid": False,
            "axes.spines.left": False,
            "lines.linewidth": 1.5,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 6,
            "ytick.major.pad": 6,
            "text.color": INK,
        },
    )
)

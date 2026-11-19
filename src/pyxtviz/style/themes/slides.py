"""``slides``: for a presentation (large bold text, thick lines, bright colours, no frame)."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

INK, MUTED, GREY, GRID = "#0b0b0b", "#3a3a3a", "#7d7d7d", "#e6e6e6"

SLIDES = register_theme(
    Theme(
        name="slides",
        summary="For a presentation: large bold text, thick bright lines, no frame, 10 in wide.",
        colors=(
            "#0057e7",  # blue
            "#ff4d00",  # orange red
            "#00a859",  # green
            "#ffb000",  # amber
            "#7b2cbf",  # purple
            "#e6007e",  # magenta
            "#00b4d8",  # cyan
            INK,
        ),
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=10.0,
        panel_height=5.6,
        rc={
            **light_rc(size=16, title=20, dpi=110),
            "axes.edgecolor": INK,
            "axes.titleweight": "bold",
            "axes.labelweight": "bold",
            "axes.labelcolor": INK,
            "axes.spines.left": False,
            "axes.linewidth": 1.8,
            "axes.grid.axis": "y",
            "grid.color": GRID,
            "grid.linewidth": 1.0,
            "lines.linewidth": 3.2,
            "lines.markersize": 9,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "xtick.major.size": 7,
            "xtick.major.width": 1.8,
            "ytick.left": False,
            "text.color": INK,
        },
    )
)

"""``screen``: for reading on a screen or in a notebook (a warm page, a box, a dashed grid)."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

PAGE, INK, MUTED, GREY, GRID = "#f6f4ef", "#26241f", "#59564d", "#8a867b", "#d9d5c8"

SCREEN = register_theme(
    Theme(
        name="screen",
        summary="For a screen or a notebook: warm page, boxed axes, dashed grid, 8 in wide.",
        colors=(
            "#1b7f8c",  # teal
            "#c46f00",  # amber (darker than a pure amber: 3.4:1 on the page)
            "#7a3b8f",  # plum (apart from the teal for deuteranopic readers)
            "#4a7c3f",  # moss
            "#c9473d",  # brick
            "#3a5ba0",  # steel blue
            "#b88a5a",  # tan
            GREY,
        ),
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=8.0,
        panel_height=4.5,
        background=PAGE,
        rc={
            **light_rc(size=11, title=12, dpi=110),
            "axes.edgecolor": "#bdb8aa",
            "axes.labelcolor": INK,
            "axes.spines.top": True,
            "axes.spines.right": True,
            "axes.linewidth": 1.0,
            "grid.color": GRID,
            "grid.linestyle": "--",
            "grid.linewidth": 0.8,
            "lines.linewidth": 1.9,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
        },
    )
)

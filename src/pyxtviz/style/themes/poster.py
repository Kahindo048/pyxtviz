"""``poster``: for a poster read from a few metres (huge bold text, heavy navy frame, no grid)."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

NAVY, MUTED, GREY, GRID = "#14213d", "#3d4a66", "#8d99ae", "#d9dde6"

POSTER = register_theme(
    Theme(
        name="poster",
        summary="For a poster: huge bold text, heavy navy frame, no grid, 12 in wide.",
        colors=(
            "#e4572e",  # vermilion
            "#17a398",  # teal
            "#f2a900",  # gold
            NAVY,
            "#7fb069",  # leaf
            "#8f5fa8",  # violet
            "#a35c2d",  # brown
            GREY,
        ),
        ink=NAVY,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=12.0,
        panel_height=7.0,
        rc={
            **light_rc(size=24, title=30, dpi=100),
            "axes.edgecolor": NAVY,
            "axes.labelcolor": NAVY,
            "axes.labelweight": "bold",
            "axes.titleweight": "bold",
            "axes.spines.top": True,
            "axes.spines.right": True,
            "axes.linewidth": 2.6,
            "axes.grid": False,
            "lines.linewidth": 4.2,
            "lines.markersize": 12,
            "xtick.color": NAVY,
            "ytick.color": NAVY,
            "xtick.major.size": 10,
            "ytick.major.size": 10,
            "xtick.major.width": 2.6,
            "ytick.major.width": 2.6,
            "text.color": NAVY,
        },
    )
)

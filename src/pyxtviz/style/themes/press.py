"""``press``: for a newspaper or a website: cream page, serif text, bold title, horizontal rules."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

PAGE, INK, MUTED, GREY, GRID = "#fbf5e9", "#1c1c1c", "#55524b", "#8a867b", "#e0d6c2"

PRESS = register_theme(
    Theme(
        name="press",
        summary="For a newspaper or a website: cream page, serif text, bold left-aligned title, "
        "horizontal rules.",
        colors=(
            "#00587c",  # petrol
            "#c8352b",  # red
            "#b07d00",  # mustard (3.3:1 on the cream page)
            "#6b7a8f",  # slate
            "#2d8a5a",  # green
            "#8c4a7a",  # plum
            INK,
        ),
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=8.0,
        panel_height=4.5,
        background=PAGE,
        rc={
            **light_rc(size=11, title=16, dpi=110),
            "font.family": "DejaVu Serif",
            "mathtext.fontset": "dejavuserif",
            "axes.edgecolor": INK,
            "axes.linewidth": 1.4,
            "axes.labelcolor": MUTED,
            "axes.titlelocation": "left",
            "axes.titleweight": "bold",
            "axes.grid.axis": "y",
            "axes.spines.left": False,
            "grid.color": GRID,
            "grid.linewidth": 0.9,
            "lines.linewidth": 2.0,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "ytick.left": False,
            "text.color": INK,
        },
    )
)

"""``accessible``: Okabe-Ito colours plus markers and line styles, bold labels, strong contrast."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import light_rc

ACCESSIBLE = register_theme(
    Theme(
        name="accessible",
        summary="Okabe-Ito colours with markers and line styles, bold labels, strong contrast, "
        "larger text.",
        # the Okabe-Ito colours, with the blue first (the yellow is pale on white: kept for last)
        colors=(
            "#0072b2",
            "#d55e00",
            "#009e73",
            "#cc79a7",
            "#56b4e9",
            "#e69f00",
            "#f0e442",
            "#000000",
        ),
        ink="#000000",
        muted="#333333",
        grey="#767676",
        grid="#c4c4c4",
        width=8.0,
        panel_height=4.5,
        redundant=True,
        hatches=("", "//", "..", "xx", "\\\\", "++", "oo", "--"),
        rc={
            **light_rc(size=12, title=14, dpi=110),
            "axes.edgecolor": "#000000",
            "axes.linewidth": 1.4,
            "axes.labelcolor": "#000000",
            "axes.labelweight": "bold",
            "axes.titleweight": "bold",
            "grid.color": "#c4c4c4",
            "grid.linewidth": 1.0,
            "xtick.color": "#000000",
            "ytick.color": "#000000",
            "xtick.major.size": 6,
            "ytick.major.size": 6,
            "xtick.major.width": 1.4,
            "ytick.major.width": 1.4,
            "lines.linewidth": 2.4,
            "lines.markersize": 7,
        },
    )
)

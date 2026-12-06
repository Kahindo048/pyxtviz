"""``ggplot``: in the manner of the default theme of ggplot2 (grey panel, white grid, no frame).

The colours are the hue colours of ggplot2 for six groups and the panel is ``grey92``; both are
written from memory of ggplot2, not checked against its source: judge the likeness on the gallery.
"""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import INK

GGPLOT = register_theme(
    Theme(
        name="ggplot",
        summary="In the manner of ggplot2: grey panel, white grid, no frame.",
        colors=("#f8766d", "#b79f00", "#00ba38", "#00bfc4", "#619cff", "#f564e3"),
        ink=INK,
        muted="#4d4d4d",
        grey="#7f7f7f",
        grid="#ffffff",
        width=8.0,
        panel_height=4.5,
        rc={
            "font.size": 11,
            "axes.facecolor": "#ebebeb",
            "axes.edgecolor": "#ebebeb",
            "axes.labelcolor": INK,
            "axes.titlesize": 13,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.unicode_minus": False,
            "grid.color": "#ffffff",
            "grid.linewidth": 1.2,
            "xtick.color": "#4d4d4d",
            "ytick.color": "#4d4d4d",
            "xtick.major.size": 3,
            "ytick.major.size": 3,
            "text.color": INK,
            "legend.frameon": False,
            "figure.dpi": 110,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        },
    )
)

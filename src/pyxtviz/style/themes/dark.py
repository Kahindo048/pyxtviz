"""``dark``: light marks on a dark background, in a monospaced font (terminal, dark notebook)."""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme

BACKGROUND = "#15161a"
INK, MUTED, GREY, GRID = "#ececea", "#b0afa8", "#8c8c86", "#2e3036"
BLUE, ORANGE, AQUA = "#5aa2f0", "#f5895a", "#3ccd9b"

DARK = register_theme(
    Theme(
        name="dark",
        summary="Light marks on a dark background, monospaced text, dotted grid, 8 in wide.",
        colors=(BLUE, ORANGE, AQUA, "#c792ea", "#ffd166", "#ff6b9d", GREY, MUTED),
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=8.0,
        panel_height=4.5,
        background=BACKGROUND,
        rc={
            "font.family": "DejaVu Sans Mono",
            "font.size": 10,
            "axes.edgecolor": MUTED,
            "axes.labelcolor": INK,
            "axes.titlesize": 12,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.unicode_minus": False,
            "grid.color": "#3b3e46",
            "grid.linestyle": ":",
            "grid.linewidth": 0.9,
            "lines.linewidth": 1.8,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "text.color": INK,
            "legend.frameon": False,
            "figure.dpi": 110,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
        },
    )
)

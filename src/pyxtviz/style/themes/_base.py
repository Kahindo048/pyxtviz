"""Settings shared by the themes (not a theme itself)."""

from __future__ import annotations

from typing import Any

#: The look of ``pyxtpanel``'s figures: blue and orange carry the contrast, then aqua and greys.
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GREY, INK, MUTED, GRID = "#8a8985", "#0b0b0b", "#52514e", "#e3e2de"


def light_rc(*, size: float, title: float, dpi: int) -> dict[str, Any]:
    """Return the settings of a light theme: thin marks, light grid, no top or right spine."""
    return {
        "font.size": size,
        "axes.edgecolor": MUTED,
        "axes.labelcolor": INK,
        "axes.titlesize": title,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.unicode_minus": False,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "legend.frameon": False,
        "figure.dpi": dpi,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    }

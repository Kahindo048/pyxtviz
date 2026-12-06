"""No title, label or note of a figure is cut off by the edge of the picture.

Found with ``residual_qq`` (18/11/2026): a figure whose axes are forced square can leave too little
height for the label under them, and the picture then ended in the middle of the text.  The test
saves every figure to a PNG, as ``save_figure`` does (the layout is computed again then), and checks
that everything drawn (titles, labels, tick labels, notes, legends: ``Figure.get_tightbbox`` leaves
out what is hidden or outside the view) lies inside the figure.
"""

from __future__ import annotations

import io

import matplotlib
import pytest

import pyxtviz as xv
from _panels import synthetic_panel

matplotlib.use("Agg")

#: Pixels something may overhang the picture (anti-aliasing and the box of a glyph).
TOLERANCE = 1.5

_PANEL = synthetic_panel(24, 12, drop=0.05, seed=2)


@pytest.mark.parametrize("theme", ["paper", "slides", "mono"])
@pytest.mark.parametrize("figure", xv.list_kinds())
def test_everything_a_figure_draws_lies_inside_the_picture(figure: str, theme: str) -> None:
    first = xv.kind_info(figure).gallery[0]
    result = getattr(xv, figure)(_PANEL, *first.args, theme=theme, **dict(first.kwargs))
    target = getattr(result, "figure", result)
    dpi = 200
    # The figure is measured at the resolution it is saved at.  The layout is computed again when
    # saving, and glyph widths depend a little on the resolution (hinting): measured at the dpi of
    # the figure (150) after a save at 100, a label that fits in the picture seemed to overhang by
    # 2 to 4 pixels with DejaVu Sans, the font used where Latin Modern is missing (every CI runner).
    target.set_dpi(dpi)
    target.savefig(io.BytesIO(), format="png", dpi=dpi)
    box = target.get_tightbbox(target._get_renderer())
    width, height = target.get_size_inches()
    slack = TOLERANCE / dpi
    overhang = {
        "left": -box.x0,
        "bottom": -box.y0,
        "right": box.x1 - width,
        "top": box.y1 - height,
    }
    worst = {side: round(over * dpi, 1) for side, over in overhang.items() if over > slack}
    assert not worst, f"{figure} ({theme}) is cut off by the picture, by these pixels: {worst}"

"""A reference line of an interactive figure is not hidden by what it is drawn on.

Plotly draws a shape either under all the marks or over them. Under bars or cells a line shows only
through the holes (an event, a median or a mean that nobody sees); the one line that belongs there
is the base of the bars, the horizontal zero.
"""

from __future__ import annotations

import pytest

pytest.importorskip("plotly")

# a figure called without a variable chooses one and says so: not what this test is about
pytestmark = pytest.mark.filterwarnings("ignore::pyxtviz._errors.VizWarning")

import pyxtpanel as xt  # noqa: E402
from tools.galerie import gallery_panel  # noqa: E402

import pyxtviz as xv  # noqa: E402

_FILLED = {"bar", "heatmap", "histogram", "image"}


@pytest.fixture(scope="module")
def panel() -> object:
    return xt.xtset(gallery_panel(), "country", "year")


def hidden_lines(figure: object) -> list[str]:
    """Return the lines drawn under bars or cells that are not the base of the bars."""
    hidden = []
    for shape in figure.layout.shapes:  # type: ignore[attr-defined]
        if shape.type != "line" or shape.layer != "below":
            continue
        axes = ((shape.xref or "x").split()[0], (shape.yref or "y").split()[0])
        marks = {
            trace.type
            for trace in figure.data  # type: ignore[attr-defined]
            if (trace.xaxis or "x", trace.yaxis or "y") == axes
        }
        base = shape.y0 == shape.y1 == 0
        if marks & _FILLED and not base:
            hidden.append(f"line from ({shape.x0}, {shape.y0}) under {sorted(marks & _FILLED)}")
    return hidden


@pytest.mark.parametrize("name", xv.list_kinds())
def test_no_reference_line_is_hidden(name: str, panel: object) -> None:
    for example in xv.kind_info(name).gallery:
        options = {k: v for k, v in example.kwargs.items() if k not in ("ax", "figsize")}
        figure = getattr(xv.interactive, name)(panel, *example.args, **options)
        assert hidden_lines(figure) == [], example.slug

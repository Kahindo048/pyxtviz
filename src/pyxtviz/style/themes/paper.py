"""``paper``: for a printed article, at the width of the text of an A4 page (the default theme).

The look of the figures of ``pyxtpanel`` and ``pyxtdpthresh``: Latin Modern Roman when the machine
has it, thin marks, direct labels, a light grid, a figure 6.27 in wide (the text width of a page
with 1 in margins) so that it is inserted at scale 1 and shares the font size of the text.

The first five colours are those of ``pyxtpanel``; three more follow so that a figure with up to
eight series does not repeat a colour.
"""

from __future__ import annotations

from pyxtviz.style._theme import Theme, register_theme
from pyxtviz.style.themes._base import AQUA, BLUE, GREY, GRID, INK, MUTED, ORANGE, light_rc

PAPER = register_theme(
    Theme(
        name="paper",
        summary="For a printed article: Latin Modern text, thin marks, 6.27 in wide.",
        colors=(BLUE, ORANGE, AQUA, GREY, MUTED, "#8a5fc7", "#d9a21b", "#c24a7c"),
        ink=INK,
        muted=MUTED,
        grey=GREY,
        grid=GRID,
        width=6.27,
        panel_height=3.2,
        font="latin_modern",
        rc=light_rc(size=9, title=9, dpi=150),
    )
)

"""Every figure has a structure test (plan L.3.2).

A structure test reads what a figure drew (elements, labels, title, limits), never its pixels.  A
figure may be tested in a file of its own (``test_figure_<name>.py``) or in a file that gathers
a few related ones (``test_figure_maps.py``); either way its call ``<name>(`` or ``xv.<name>(``
must be written in some file of ``tests/structure``.  A figure added without one fails here.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import pyxtviz as xv

_STRUCTURE = Path(__file__).resolve().parent.parent / "structure"
_TEXT = "\n".join(path.read_text(encoding="utf-8") for path in sorted(_STRUCTURE.glob("test_*.py")))


@pytest.mark.parametrize("figure", xv.list_kinds())
def test_the_figure_is_drawn_by_a_structure_test(figure: str) -> None:
    assert re.search(rf"\b{re.escape(figure)}\(", _TEXT), (
        f"no file of tests/structure calls {figure}(...): add its structure test"
    )

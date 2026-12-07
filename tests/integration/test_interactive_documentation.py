"""Every block of Python in ``docs/interactive.md`` is run, in order (plan M.4.1).

The page is the documentation of the interactive engine (plotly), so it is run only where plotly is
installed.  The blocks share one namespace, as the reader's session does, and warnings are errors.
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any

import pytest
from tools import galerie

import pyxtviz as xv

pytest.importorskip("plotly")

PAGE = Path(__file__).resolve().parents[2] / "docs" / "interactive.md"


def text() -> str:
    return PAGE.read_text(encoding="utf-8")


def blocks() -> list[str]:
    return re.findall(r"```python\n(.*?)```", text(), re.S)


def test_every_block_of_the_interactive_page_runs_in_order() -> None:
    import pyxtpanel as xt

    from pyxtviz.style import context

    frame = galerie.gallery_panel()
    space: dict[str, Any] = {
        "xt": xt,
        "xv": xv,
        "frame": frame,
        "panel": xt.xtset(frame, "country", "year"),
    }
    before = context.current_theme().name
    found = blocks()
    assert len(found) >= 8
    try:
        for index, block in enumerate(found):
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                try:
                    exec(compile(block, f"interactive.md block {index}", "exec"), space)  # noqa: S102
                except Exception as error:
                    pytest.fail(f"block {index} of interactive.md fails: {error!r}\n{block}")
    finally:
        xv.set_theme(before)


def test_the_page_counts_the_interactive_figures_right() -> None:
    assert f"There are {len(xv.interactive.list_kinds())} interactive figures" in text()


def test_the_page_is_linked_from_the_documentation_and_the_readme() -> None:
    root = PAGE.parents[1]
    assert "interactive.md" in (root / "docs" / "documentation.md").read_text(encoding="utf-8")
    assert "docs/interactive.md" in (root / "README.md").read_text(encoding="utf-8")

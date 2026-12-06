"""Every block of Python in ``docs/documentation.md`` is run, in order (L.1.1).

A documentation whose examples do not run is a broken promise.  The blocks share one namespace, as
the reader's session does, so that a later block may use what an earlier one made.  Warnings are
errors: an example that warns teaches a bad habit.
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any

import matplotlib
import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure
from tools import galerie

import pyxtviz as xv

matplotlib.use("Agg")

DOCUMENTATION = Path(__file__).resolve().parents[2] / "docs" / "documentation.md"


def text() -> str:
    return DOCUMENTATION.read_text(encoding="utf-8")


def blocks() -> list[str]:
    return re.findall(r"```python\n(.*?)```", text(), re.S)


def test_every_block_of_the_documentation_runs_in_order() -> None:
    import pyxtpanel as xt

    from pyxtviz.style import context

    frame = galerie.gallery_panel()
    space: dict[str, Any] = {
        "xt": xt,
        "xv": xv,
        "frame": frame,
        "panel": xt.xtset(frame, "country", "year"),
        "my_axes": Figure().subplots(),
    }
    before = context.current_theme().name
    found = blocks()
    assert len(found) >= 20
    try:
        for index, block in enumerate(found):
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                try:
                    exec(compile(block, f"documentation.md block {index}", "exec"), space)  # noqa: S102
                except Exception as error:
                    pytest.fail(f"block {index} of documentation.md fails: {error!r}\n{block}")
            plt.close("all")
    finally:
        xv.set_theme(before)
        plt.close("all")


def test_the_documentation_names_every_figure_and_counts_them_right() -> None:
    names = xv.list_kinds()
    for name in names:
        assert f"`{name}`" in text() or f"xv.{name}(" in text(), (
            f"{name} is not in the documentation"
        )
    assert f"There are {len(names)} figures in" in text()


def test_the_figures_of_each_family_are_in_the_chapter_of_their_family() -> None:
    chapters = {
        "structure": "5.1",
        "distribution": "5.2",
        "relations": "5.3",
        "dynamics": "5.4",
        "heterogeneity": "5.5",
        "events": "5.6",
        "diagnostics": "5.7",
    }
    whole = text()
    table = xv.list_kinds(detail=True)
    assert set(table["family"]) == set(chapters), "a family has no chapter in the documentation"
    for family, number in chapters.items():
        start = whole.index(f"### {number} ")
        # the chapter ends at the next heading of its level or of the level above
        ends = [whole.find(mark, start + 1) for mark in ("\n### ", "\n## ")]
        chapter = whole[start : min(end for end in ends if end != -1)]
        for name in table.index[table["family"] == family]:
            assert f"`{name}`" in chapter, f"{name} is not in the chapter {number} ({family})"


def test_the_links_of_the_documentation_exist() -> None:
    for target in re.findall(r"\]\(([^)#:]+?)\)", text()):
        assert (DOCUMENTATION.parent / target).exists(), f"{target} is missing"

"""Every block of Python in the README is run (a README that does not run is a broken promise)."""

from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any

import pytest
from matplotlib.figure import Figure
from tools import galerie

README = Path(__file__).resolve().parents[2] / "README.md"


def blocks() -> list[str]:
    return re.findall(r"```python\n(.*?)```", README.read_text(encoding="utf-8"), re.S)


def test_the_readme_has_its_one_line_example_and_a_first_figure_block() -> None:
    found = blocks()
    assert len(found) == 2
    assert found[0].count("\n") == 1 and found[0].startswith("xv.lines(")  # one line of code
    assert "docs/gallery/figures/lines.png" in README.read_text(encoding="utf-8")


@pytest.mark.parametrize("index", [0, 1])
def test_each_block_runs_on_the_gallery_panel(index: int) -> None:
    import pyxtpanel as xt

    import pyxtviz as xv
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
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            exec(compile(blocks()[index], f"README.md block {index}", "exec"), space)  # noqa: S102
    finally:
        xv.set_theme(before)  # the block sets a theme for the rest of the session


def test_the_images_and_links_of_the_readme_exist() -> None:
    text = README.read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)#:]+?)\)", text):
        assert (README.parent / target).exists(), f"README links to {target}, which is missing"

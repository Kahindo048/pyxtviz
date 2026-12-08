"""What every interactive figure owes (plan M.1.4): the arguments of its matplotlib twin, a test.

An interactive figure mirrors a figure of the package: same name, same family, same arguments
(``ax`` removed, ``width`` and ``height`` in pixels for ``figsize``), same computation.  The
decorator refuses a declaration that does not match; this file checks it from the outside, draws
each figure under every theme and in both languages, and requires a structure test for each.
"""

from __future__ import annotations

import inspect
import re
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("plotly")

# a figure called without a variable chooses one and says so: not what these tests are about
pytestmark = pytest.mark.filterwarnings("ignore::pyxtviz._errors.VizWarning")

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.interactive._spec import (  # noqa: E402
    INTERACTIVE,
    load_all_interactive,
    load_interactive,
)
from pyxtviz.kinds._spec import load_kind  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

_STRUCTURE = Path(__file__).resolve().parent.parent / "structure"
_TEXT = "\n".join(path.read_text(encoding="utf-8") for path in sorted(_STRUCTURE.glob("test_*.py")))
PANEL = synthetic_panel(30, 10, drop=0.05)  # the columns and the units of the gallery panel
FIGURES = xv.interactive.list_kinds()


def call_of(figure: str, **options: Any) -> Any:
    """Draw the interactive ``figure`` with the arguments of its first gallery example.

    The gallery names the variables a figure needs (``scatter`` wants ``x`` and ``y``); the options
    that only exist for matplotlib are left out.
    """
    example = xv.kind_info(figure).gallery[0]
    accepted = set(inspect.signature(load_interactive(figure)).parameters)
    kwargs = {k: v for k, v in example.kwargs.items() if k in accepted}
    return getattr(xv.interactive, figure)(PANEL, *example.args, **{**kwargs, **options})


def test_there_is_at_least_one_interactive_figure() -> None:
    assert FIGURES


def test_every_interactive_module_registers_the_figure_of_its_name() -> None:
    load_all_interactive()
    assert set(FIGURES) <= set(INTERACTIVE)


@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_has_the_arguments_of_the_matplotlib_one(figure: str) -> None:
    mine = inspect.signature(load_interactive(figure)).parameters
    theirs = inspect.signature(load_kind(figure)).parameters
    expected = []
    for name, parameter in theirs.items():
        if name == "ax":
            continue
        expected += ["width", "height"] if name == "figsize" else [name]
        if name not in ("ax", "figsize"):
            assert mine[name].default == parameter.default, name
    assert list(mine) == expected


@pytest.mark.parametrize("figure", FIGURES)
def test_no_interactive_figure_keeps_the_placeholders_of_the_generator(figure: str) -> None:
    """``tools.nouveau`` marks what is to be written with TODO: none may reach a figure."""
    function = load_interactive(figure)
    module = inspect.getmodule(function)
    assert module is not None
    assert "TODO" not in (module.__doc__ or ""), f"{figure}: the docstring of the module"
    assert "TODO" not in (inspect.getdoc(function) or ""), f"{figure}: the docstring"
    assert "TODO" not in Path(inspect.getfile(function)).read_text(encoding="utf-8")


@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_is_documented_and_says_it_returns_a_plotly_figure(figure: str) -> None:
    doc = inspect.getdoc(load_interactive(figure)) or ""
    assert "Parameters\n----------" in doc and "plotly.graph_objects.Figure" in doc


@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_is_in_the_same_family_as_its_matplotlib_twin(figure: str) -> None:
    assert figure in xv.list_kinds(xv.kind_info(figure).family)
    assert figure in xv.interactive.list_kinds(xv.kind_info(figure).family)


@pytest.mark.parametrize("theme", xv.list_themes())
@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_is_drawn_under_every_theme_and_is_valid_json(figure: str, theme: str) -> None:
    fig = call_of(figure, theme=theme)
    assert len(fig.data) > 0
    assert fig.layout.paper_bgcolor == get_theme(theme).background
    assert fig.layout.font.color == get_theme(theme).ink
    assert fig.to_json()


@pytest.mark.parametrize("lang", ["en", "fr"])
@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_is_drawn_in_both_languages(figure: str, lang: str) -> None:
    fig = call_of(figure, lang=lang)
    assert fig.layout.separators == (", " if lang == "fr" else ".,")


@pytest.mark.parametrize("figure", FIGURES)
def test_the_figure_is_drawn_by_a_structure_test(figure: str) -> None:
    assert re.search(rf"interactive\.{re.escape(figure)}\(", _TEXT), (
        f"no file of tests/structure calls interactive.{figure}(...): add its structure test"
    )

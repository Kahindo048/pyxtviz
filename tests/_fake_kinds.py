"""Fake figures for the tests: real modules written in a temporary package.

The registry is pointed at that package, so the folder listing and the imports are the real
mechanism.  The ``kinds`` fixture (``tests/conftest.py``) does the pointing and the cleaning.
"""

from __future__ import annotations

import importlib
import sys
import textwrap
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import pytest
import pyxtpanel as xt
from pyxtpanel.extend import Registry

import pyxtviz
from pyxtviz.kinds import _spec

PACKAGE = "fkinds"

STYLE = "ax=None, figsize=None, lang=None, theme=None, palette=None, title=None, legend=None"
GOOD = f"""
from pyxtviz.kinds._spec import VizSpec, register_kind

SPEC = VizSpec(
    family="{{family}}",
    level="axes",
    question={{{{"en": "What?", "fr": "Quoi ?"}}}},
    summary="A fake figure.",
    wave=1,
    options=("variables", "units", "time", "style"),
    default_sample=12,
    stata="xtfake",
    aliases={{{{"n_units": "sample"}}}},
)


@register_kind("{{name}}", SPEC)
def {{name}}(panel, variable, *, units=None, sample=None, seed=0, highlight=(), time=None,
             {STYLE}):
    return ("drawn", variable, sample)
"""


def make_panel() -> xt.PanelData:
    """A small declared panel."""
    frame = pd.DataFrame(
        {"id": [1, 1, 2, 2], "t": [2000, 2001, 2000, 2001], "gdp": [1.0, 2.0, 3.0, 4.0]}
    )
    return xt.xtset(frame, "id", "t")


class Kinds:
    """Writes fake figures as modules of a temporary package."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.written: set[str] = set()

    def write(self, family: str, name: str, source: str | None = None) -> None:
        folder = self.root / PACKAGE / family
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "__init__.py").touch()
        text = source if source is not None else GOOD.format(family=family, name=name)
        (folder / f"{name}.py").write_text(textwrap.dedent(text), encoding="utf-8")
        self.written.add(name)
        importlib.invalidate_caches()


def kinds_fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Kinds]:
    """Point the registry at a temporary package, and clean up what the figures leave behind."""
    (tmp_path / PACKAGE).mkdir()
    (tmp_path / PACKAGE / "__init__.py").touch()
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(_spec, "_PACKAGE", PACKAGE)
    monkeypatch.setattr(_spec, "_ROOT", tmp_path / PACKAGE)
    monkeypatch.setattr(_spec, "KINDS", Registry("figure kind", package=None))
    kinds = Kinds(tmp_path)
    yield kinds
    for module in [m for m in sys.modules if m == PACKAGE or m.startswith(PACKAGE + ".")]:
        del sys.modules[module]
    for name in kinds.written:  # ``pyxtviz.<name>`` is cached on first use
        vars(pyxtviz).pop(name, None)

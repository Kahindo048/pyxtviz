"""``panel.plot`` reaches the figures of pyxtviz through the entry point (C.1.3).

The real mechanism is used on both sides: ``pyxtpanel`` (the ``dev/0.0.3`` branch, installed in
editable mode) discovers the entry point with ``importlib.metadata`` and calls what it finds.  The
only stand-ins are the figures (fake modules, as in the other tests) and the installation, which
is a ``.dist-info`` folder written in a temporary directory instead of a ``pip install``.
"""

from __future__ import annotations

import importlib.metadata
import inspect
import sys
import warnings
from collections.abc import Iterator
from pathlib import Path

import pytest
from pyxtpanel.plot import _plugins

import pyxtviz as xv
from _fake_kinds import PACKAGE, Kinds, make_panel
from pyxtviz._errors import VizError
from pyxtviz.plugin import KINDS

PANEL = make_panel()
GROUP = "pyxtpanel.plot_kinds"


@pytest.fixture
def installed(kinds: Kinds, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Kinds]:
    """Fake figures, announced to ``pyxtpanel`` by an entry point (a ``.dist-info`` folder)."""
    info = tmp_path / "fakeviz-0.0.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: fakeviz\nVersion: 0.0.0\n")
    (info / "entry_points.txt").write_text(f"[{GROUP}]\nfakeviz = pyxtviz.plugin:KINDS\n")
    monkeypatch.setattr(_plugins, "_cache", None)  # pyxtpanel looks the entry points up again
    kinds.write("dynamics", "spaghetti")
    kinds.write("relations", "pairplot")
    yield kinds


def test_panel_plot_draws_a_figure_of_pyxtviz(installed: Kinds) -> None:
    assert PANEL.plot("spaghetti", variable="gdp", sample=3) == ("drawn", "gdp", 3)
    assert PANEL.plot("pairplot", variable="gdp") == ("drawn", "gdp", None)


def test_an_old_argument_name_is_accepted_through_panel_plot(installed: Kinds) -> None:
    assert PANEL.plot("spaghetti", variable="gdp", n_units=3) == ("drawn", "gdp", 3)


@pytest.mark.parametrize("lang", [None, "en", "fr"])
def test_a_malformed_call_gives_the_same_message_by_the_three_paths(
    installed: Kinds, lang: str | None
) -> None:
    options = {"variable": "gdp", "bogus": 1} | ({} if lang is None else {"lang": lang})
    with pytest.raises(VizError) as through_panel:
        PANEL.plot("spaghetti", **options)
    with pytest.raises(VizError) as through_plot:
        xv.plot(PANEL, "spaghetti", **options)
    with pytest.raises(VizError) as direct:
        xv.spaghetti(PANEL, **options)
    assert str(through_panel.value) == str(through_plot.value) == str(direct.value)
    assert through_panel.value.key == "viz.bad_call"
    assert ("Arguments de la figure" if lang == "fr" else "Arguments of the figure") in str(
        through_panel.value
    )


def test_a_figure_of_pyxtpanel_is_still_drawn_and_wins(installed: Kinds) -> None:
    pytest.importorskip("matplotlib")
    with warnings.catch_warnings():
        # from pyxtpanel 0.0.5 the figure is a deprecated alias: it warns, and still draws
        warnings.simplefilter("ignore", DeprecationWarning)
        assert PANEL.plot("lines", variable="gdp").__class__.__name__ == "Figure"


def test_an_unknown_figure_lists_the_figures_of_both_packages(installed: Kinds) -> None:
    pytest.importorskip("matplotlib")
    with pytest.raises(ValueError, match="unknown figure kind") as error:
        PANEL.plot("nothing", variable="gdp")
    text = str(error.value)
    assert "lines" in text and "pairplot" in text and "spaghetti" in text


def test_the_supplier_offers_names_without_importing_and_a_function_without_a_signature(
    kinds: Kinds,
) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("relations", "pairplot")
    assert KINDS.names() == ["pairplot", "spaghetti"]
    assert f"{PACKAGE}.dynamics.spaghetti" not in sys.modules
    run = KINDS.get("spaghetti")
    assert f"{PACKAGE}.dynamics.spaghetti" in sys.modules
    assert f"{PACKAGE}.relations.pairplot" not in sys.modules
    assert list(inspect.signature(run).parameters) == ["panel", "options"]  # nothing to bind to
    assert run(PANEL, variable="gdp", n_units=2) == ("drawn", "gdp", 2)
    with pytest.raises(VizError, match="unknown figure kind"):
        KINDS.get("nothing")


def test_the_entry_point_is_declared_in_pyproject() -> None:
    text = (Path(__file__).resolve().parents[2] / "pyproject.toml").read_text(encoding="utf-8")
    assert f'[project.entry-points."{GROUP}"]\npyxtviz = "pyxtviz.plugin:KINDS"' in text


def test_the_installed_package_announces_the_entry_point() -> None:
    found = [e for e in importlib.metadata.entry_points(group=GROUP) if e.name == "pyxtviz"]
    if not found:
        pytest.skip("pyxtviz was installed before the entry point was declared: reinstall it")
    assert found[0].value == "pyxtviz.plugin:KINDS"
    assert found[0].load() is KINDS

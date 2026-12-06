"""The interactive engine: registry, loading, options and the declaration of a figure (plan M.1).

What an interactive figure draws is tested in ``tests/structure``; here is what is common to all
of them, tried with the first one (``lines``) and with figures declared on purpose badly.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.interactive import _spec  # noqa: E402

PANEL = synthetic_panel(12, 6)


def test_the_namespace_lists_the_figures_that_have_an_interactive_version() -> None:
    names = xv.interactive.list_kinds()
    assert "lines" in names and names == sorted(names)
    assert set(names) <= set(xv.list_kinds())
    assert "scatter" in xv.interactive.list_kinds("relations")
    assert {"heatmap_unit_time", "lines"} <= set(xv.interactive.list_kinds("dynamics"))
    assert set(xv.interactive.list_kinds("dynamics")) <= set(xv.list_kinds("dynamics"))
    assert "event_heatmap" in xv.interactive.list_kinds("events")
    assert set(xv.interactive.list_kinds("events")) <= set(xv.list_kinds("events"))
    assert "lines" in dir(xv.interactive) and "interactive" in dir(xv)


def test_a_figure_that_has_the_name_of_its_family_is_the_figure_not_the_folder() -> None:
    from pyxtviz.interactive._spec import load_interactive

    load_interactive("distribution")  # imports the folder interactive/distribution/ first
    assert callable(xv.interactive.distribution)
    assert xv.interactive.distribution.__module__ == "pyxtviz.interactive.distribution.distribution"


def test_a_figure_of_the_name_of_its_family_is_found_whatever_was_loaded_first() -> None:
    code = textwrap.dedent(
        """
        import pyxtviz as xv
        xv.interactive.density_compare  # loads the folder interactive/distribution/ first
        assert callable(xv.interactive.distribution), xv.interactive.distribution
        """
    )
    root = Path(__file__).resolve().parents[2]
    done = subprocess.run([sys.executable, "-I", "-c", code], cwd=root, capture_output=True)
    assert done.returncode == 0, done.stderr.decode()[-600:]


def test_an_unknown_family_is_refused_as_for_the_matplotlib_figures() -> None:
    with pytest.raises(VizError) as error:
        xv.interactive.list_kinds("nothing")
    assert error.value.key == "viz.unknown_family"


def test_importing_the_namespace_imports_neither_plotly_nor_matplotlib() -> None:
    code = textwrap.dedent(
        """
        import sys
        import pyxtviz.interactive as it
        it.list_kinds()
        assert "plotly" not in sys.modules and "matplotlib" not in sys.modules, sorted(
            m for m in sys.modules if m.split(".")[0] in ("plotly", "matplotlib")
        )[:5]
        """
    )
    root = Path(__file__).resolve().parents[2]
    done = subprocess.run([sys.executable, "-I", "-c", code], cwd=root, capture_output=True)
    assert done.returncode == 0, done.stderr.decode()[-600:]


def test_a_figure_without_an_interactive_version_says_where_to_find_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_spec, "_index", lambda: {"lines": "dynamics"})
    monkeypatch.delitem(vars(xv.interactive), "attrition", raising=False)  # found by another test
    with pytest.raises(VizError, match=r"no interactive version yet.*pyxtviz\.attrition") as error:
        xv.interactive.plot(PANEL, "attrition")
    assert error.value.key == "viz.interactive.unavailable"
    assert "lines" in str(error.value)  # the figures that have one are listed
    with pytest.raises(VizError, match="pas encore de version interactive"):
        xv.interactive.plot(PANEL, "attrition", lang="fr")
    with pytest.raises(AttributeError, match="matplotlib"):
        xv.interactive.attrition  # noqa: B018


def test_a_name_that_is_no_figure_at_all_lists_every_figure() -> None:
    with pytest.raises(VizError, match="unknown figure kind") as error:
        xv.interactive.plot(PANEL, "nothing")
    assert error.value.key == "viz.unknown_kind" and "attrition" in str(error.value)
    with pytest.raises(AttributeError):
        xv.interactive.nothing  # noqa: B018


def test_the_three_ways_of_calling_give_the_same_figure() -> None:
    by_name = xv.interactive.plot(PANEL, "lines", variable="growth", sample=4)
    as_function = xv.interactive.lines(PANEL, "growth", sample=4)
    assert by_name.to_json() == as_function.to_json()


def test_a_malformed_call_is_refused_with_the_arguments_of_the_figure() -> None:
    with pytest.raises(VizError) as error:
        xv.interactive.lines(PANEL, "growth", ax=object())  # a plotly figure has no ax
    assert error.value.key == "viz.bad_call" and "width=None" in str(error.value)
    assert "figsize" not in str(error.value)
    with pytest.raises(VizError) as error:
        xv.interactive.lines(PANEL, "growth", figsize=(4, 3))
    assert error.value.key == "viz.bad_call"


def test_the_old_argument_name_of_the_matplotlib_figure_still_works() -> None:
    fig = xv.interactive.lines(PANEL, "growth", n_units=3, mean=False)
    assert len(fig.data) == 3


def test_a_value_that_is_not_a_panel_is_refused() -> None:
    with pytest.raises(VizError) as error:
        xv.interactive.lines(object(), "growth")
    assert error.value.key == "viz.not_a_panel"


@pytest.mark.parametrize(
    ("options", "key"),
    [
        ({"lang": "de"}, "viz.option.lang"),
        ({"title": 3}, "viz.option.title"),
        ({"legend": "yes"}, "viz.option.legend"),
        ({"width": -5}, "viz.option.size"),
        ({"height": "tall"}, "viz.option.size"),
        ({"width": True}, "viz.option.size"),
        ({"theme": "nothing"}, "viz.option.theme_unknown"),
    ],
)
def test_the_options_of_the_style_group_are_checked(options: dict[str, object], key: str) -> None:
    with pytest.raises(VizError) as error:
        xv.interactive.lines(PANEL, "growth", **options)
    assert error.value.key == key


def test_the_size_is_in_pixels_and_defaults_to_that_of_the_theme() -> None:
    fig = xv.interactive.lines(PANEL, "growth", width=640.4, height=300)
    assert (fig.layout.width, fig.layout.height) == (640, 300)
    default = xv.interactive.lines(PANEL, "growth")  # the default theme, paper, is 6.27 inches wide
    assert default.layout.width == round(6.27 * 96)


def test_the_theme_gives_the_look_and_a_palette_the_colours() -> None:
    dark = xv.interactive.lines(PANEL, "growth", theme="dark")
    paper = xv.interactive.lines(PANEL, "growth", theme="paper")
    assert dark.layout.paper_bgcolor != paper.layout.paper_bgcolor
    assert dark.layout.font.color != paper.layout.font.color
    coloured = xv.interactive.lines(
        PANEL, "growth", palette=["#112233", "#445566"], highlight=["C02"], mean=False
    )
    assert coloured.layout.colorway == ("#112233", "#445566")
    assert [t.line.color for t in coloured.data if t.name == "C02"] == ["#112233"]


def test_the_title_the_legend_and_the_language_are_put_when_the_figure_is_done() -> None:
    fig = xv.interactive.lines(PANEL, "growth", title="Growth", legend=True)
    assert fig.layout.title.text == "Growth" and fig.layout.showlegend is True
    fig = xv.interactive.lines(PANEL, "growth", legend=False)
    assert fig.layout.showlegend is False
    french = xv.interactive.lines(PANEL, "growth", lang="fr")
    assert french.layout.separators == ", "
    english = xv.interactive.lines(PANEL, "growth", lang="en")
    assert english.layout.separators == ".,"


def test_a_missing_plotly_says_what_to_install(monkeypatch: pytest.MonkeyPatch) -> None:
    from pyxtviz.interactive import _canvas

    monkeypatch.setitem(sys.modules, "plotly.graph_objects", None)  # makes the import fail
    with pytest.raises(ImportError, match=r"pyxtviz\[interactive\]"):
        _canvas.import_plotly("en")
    with pytest.raises(ImportError, match="ont besoin de plotly"):
        _canvas.import_plotly("fr")


def _register(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str, module: str) -> None:
    """Import a module of the given dotted name whose source is ``source``."""
    import importlib.util

    path = tmp_path / "figure.py"
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    spec = importlib.util.spec_from_file_location(module, path)
    assert spec is not None and spec.loader is not None
    loaded = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, module, loaded)
    spec.loader.exec_module(loaded)


HEAD = """
from pyxtviz.interactive._spec import register_interactive

@register_interactive("lines")
def lines(panel, variable=None, *, units=None, sample=None, seed=0, highlight=(), time=None,
          mean=True, panels=False, width=None, height=None, lang=None, theme=None, palette=None,
          title=None, legend=None):
    return None
"""


def test_a_figure_with_the_right_declaration_registers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_spec, "INTERACTIVE", dict(_spec.INTERACTIVE))
    _register(tmp_path, monkeypatch, HEAD, "pyxtviz.interactive.dynamics.lines")


@pytest.mark.parametrize(
    ("source", "module", "message"),
    [
        (HEAD, "somewhere.else", "is not pyxtviz.interactive.<family>.<name>"),
        (HEAD, "pyxtviz.interactive.events.lines", "family 'dynamics'"),
        (
            HEAD.replace("width=None, height=None,", "figsize=None,"),
            "pyxtviz.interactive.dynamics.lines",
            "arguments must be those",
        ),
        (
            HEAD.replace("mean=True", "mean=False"),
            "pyxtviz.interactive.dynamics.lines",
            "default of 'mean'",
        ),
        (
            HEAD.replace('"lines"', '"no_such_figure"'),
            "pyxtviz.interactive.dynamics.no_such_figure",
            "no figure of this name",
        ),
        (HEAD, "pyxtviz.interactive.dynamics.other", "must be named 'lines'"),
    ],
    ids=["module", "family", "arguments", "default", "no-mirror", "file-name"],
)
def test_a_badly_declared_figure_is_a_programming_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str, module: str, message: str
) -> None:
    monkeypatch.setattr(_spec, "INTERACTIVE", dict(_spec.INTERACTIVE))
    with pytest.raises(ValueError, match=message):
        _register(tmp_path, monkeypatch, source, module)

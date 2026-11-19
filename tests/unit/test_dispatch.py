"""``plot``, ``list_kinds``, ``kind_info`` and the figures as functions of the package (C.1.2).

As for the registry, the figures are fake but real modules; the lazy loading is the real one.
"""

from __future__ import annotations

import subprocess
import sys

import pandas as pd
import pytest

import pyxtviz as xv
from _fake_kinds import PACKAGE, Kinds, make_panel
from pyxtviz._errors import VizError
from pyxtviz.kinds import _spec

PANEL = make_panel()


def figures(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("dynamics", "lasagna")
    kinds.write("relations", "pairplot")


# ---------------------------------------------------------------- plot


def test_plot_draws_a_figure_by_name(kinds: Kinds) -> None:
    figures(kinds)
    assert xv.plot(PANEL, "spaghetti", variable="gdp", sample=4) == ("drawn", "gdp", 4)


def test_plot_and_the_function_give_the_same_result_and_the_same_error(kinds: Kinds) -> None:
    figures(kinds)
    assert xv.plot(PANEL, "spaghetti", variable="gdp") == xv.spaghetti(PANEL, "gdp")
    with pytest.raises(VizError) as by_name:
        xv.plot(PANEL, "spaghetti", variable="gdp", bogus=1)
    with pytest.raises(VizError) as direct:
        xv.spaghetti(PANEL, "gdp", bogus=1)
    assert str(by_name.value) == str(direct.value)
    assert by_name.value.key == direct.value.key == "viz.bad_call"


@pytest.mark.parametrize(
    ("lang", "word"), [("en", "unknown figure kind"), ("fr", "type de figure")]
)
def test_an_unknown_figure_lists_every_figure_in_the_language_asked_for(
    kinds: Kinds, lang: str, word: str
) -> None:
    figures(kinds)
    with pytest.raises(VizError, match=word) as error:
        xv.plot(PANEL, "nothing", lang=lang)
    assert error.value.key == "viz.unknown_kind"
    assert "lasagna, pairplot, spaghetti" in str(error.value)  # also the ones not loaded yet


def test_a_kind_that_is_not_a_string_is_an_unknown_figure(kinds: Kinds) -> None:
    figures(kinds)
    with pytest.raises(VizError, match=r"\['spaghetti'\]"):
        xv.plot(PANEL, ["spaghetti"])  # type: ignore[arg-type]


@pytest.mark.parametrize("not_a_panel", [pd.DataFrame({"x": [1]}), None, "gdp", object()])
def test_a_figure_refuses_what_is_not_a_declared_panel(kinds: Kinds, not_a_panel: object) -> None:
    figures(kinds)
    with pytest.raises(VizError) as error:
        xv.plot(not_a_panel, "spaghetti", variable="gdp")
    assert error.value.key == "viz.not_a_panel"
    assert "xtset" in str(error.value) and type(not_a_panel).__name__ in str(error.value)
    with pytest.raises(VizError, match="panel déclaré"):
        xv.plot(not_a_panel, "spaghetti", variable="gdp", lang="fr")


def test_a_malformed_call_is_reported_before_the_panel_is_looked_at(kinds: Kinds) -> None:
    figures(kinds)
    with pytest.raises(VizError) as error:
        xv.plot(None, "spaghetti", bogus=1)
    assert error.value.key == "viz.bad_call"


# ---------------------------------------------------------------- list_kinds and kind_info


def test_list_kinds_lists_names_and_filters_by_family(kinds: Kinds) -> None:
    figures(kinds)
    assert xv.list_kinds() == ["lasagna", "pairplot", "spaghetti"]
    assert xv.list_kinds(family="dynamics") == ["lasagna", "spaghetti"]
    assert xv.list_kinds("relations") == ["pairplot"]
    assert not [m for m in sys.modules if m.startswith(PACKAGE + ".")]  # nothing was imported


def test_list_kinds_refuses_an_unknown_family(kinds: Kinds) -> None:
    with pytest.raises(VizError, match="unknown family 'nowhere'"):
        xv.list_kinds(family="nowhere")


@pytest.mark.parametrize(("lang", "question"), [("en", "What?"), ("fr", "Quoi ?")])
def test_list_kinds_in_detail_is_a_table_in_the_language_asked_for(
    kinds: Kinds, lang: str, question: str
) -> None:
    figures(kinds)
    table = xv.list_kinds(family="dynamics", detail=True, lang=lang)
    assert isinstance(table, pd.DataFrame)
    assert list(table.index) == ["lasagna", "spaghetti"]
    assert list(table.columns) == ["family", "level", "wave", "question", "summary", "stata"]
    row = table.loc["spaghetti"]
    assert (row["family"], row["level"], row["wave"]) == ("dynamics", "axes", 1)
    assert row["question"] == question and row["stata"] == "xtfake"
    assert f"{PACKAGE}.relations.pairplot" not in sys.modules  # only the family asked for


def test_kind_info_is_the_spec_of_that_figure_only(kinds: Kinds) -> None:
    figures(kinds)
    info = xv.kind_info("pairplot")
    assert info.family == "relations" and info.aliases == {"n_units": "sample"}
    assert f"{PACKAGE}.dynamics.spaghetti" not in sys.modules
    with pytest.raises(VizError, match="unknown figure kind"):
        xv.kind_info("nothing")


# ---------------------------------------------------------------- the package namespace


def test_a_figure_is_a_function_of_the_package_loaded_on_first_use(kinds: Kinds) -> None:
    figures(kinds)
    assert f"{PACKAGE}.dynamics.spaghetti" not in sys.modules
    function = xv.spaghetti
    assert f"{PACKAGE}.dynamics.spaghetti" in sys.modules
    assert f"{PACKAGE}.dynamics.lasagna" not in sys.modules  # only the one asked for
    assert function(PANEL, "gdp", n_units=3) == ("drawn", "gdp", 3)
    assert xv.spaghetti is function  # cached


def test_dir_lists_the_core_and_the_figures(kinds: Kinds) -> None:
    figures(kinds)
    listed = dir(xv)
    assert {"plot", "list_kinds", "kind_info", "spaghetti", "pairplot"} <= set(listed)


def test_an_unknown_attribute_is_an_attribute_error(kinds: Kinds) -> None:
    figures(kinds)
    with pytest.raises(AttributeError, match="no attribute 'nothing'"):
        xv.nothing  # noqa: B018
    with pytest.raises(AttributeError):
        xv.__wrapped__  # noqa: B018 - probed by tools; must not list the folders
    assert not hasattr(xv, "_private")


def test_the_figures_are_not_in_all_so_a_star_import_hides_nothing(kinds: Kinds) -> None:
    figures(kinds)
    assert xv.__all__ == [
        "__version__",
        "kind_info",
        "list_kinds",
        "list_palettes",
        "list_themes",
        "plot",
        "save_figure",
        "set_theme",
        "theme",
    ]
    assert not {"spaghetti", "pairplot", "lasagna"} & set(xv.__all__)
    namespace: dict[str, object] = {}
    exec("from pyxtviz import *", namespace)  # noqa: S102
    assert {"plot", "list_kinds", "kind_info", "__version__"} <= set(namespace)
    assert "spaghetti" not in namespace


def test_a_name_the_core_owns_cannot_be_a_figure(kinds: Kinds) -> None:
    for name in ("plot", "list_kinds", "kind_info"):
        assert name in _spec.RESERVED_NAMES


def test_the_core_and_the_listing_import_no_matplotlib_and_no_figure() -> None:
    code = (
        "import sys, pyxtviz as xv; xv.list_kinds(); xv.kind_info; xv.plot; dir(xv); "
        "print(','.join(m for m in ('matplotlib', 'pandas') if m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""

"""The registry of the figures: declaration checks, call checks and lazy loading (C.1.1).

No real figure exists yet, so the tests write fake ones as real modules in a temporary package and
point the registry at it: the folder listing and the imports are the real mechanism, not stubs.
"""

from __future__ import annotations

import inspect
import subprocess
import sys
from collections.abc import Callable

import pytest
from pyxtpanel import SpecificationError

from _fake_kinds import GOOD, PACKAGE, Kinds, make_panel
from pyxtviz._errors import VizError
from pyxtviz.kinds import _spec
from pyxtviz.kinds._spec import FAMILIES, VizSpec

PANEL = make_panel()


def spec(**changes: object) -> VizSpec:
    fields: dict[str, object] = {
        "family": "dynamics",
        "level": "axes",
        "question": {"en": "What?", "fr": "Quoi ?"},
        "summary": "A fake figure.",
        "wave": 1,
        "options": ("variables", "units", "time", "style"),
    }
    fields.update(changes)
    return VizSpec(**fields)  # type: ignore[arg-type]


# ---------------------------------------------------------------- VizSpec


@pytest.mark.parametrize(
    "change",
    [
        {"family": "nowhere"},
        {"level": "page"},
        {"scaling": "magic"},
        {"wave": 4},
        {"summary": "  "},
        {"question": {"en": "What?"}},
        {"question": {"en": "What?", "fr": ""}},
        {"options": ("variables", "colours")},
        {"options": ("style", "style")},
        {"default_sample": 0},
        {"default_sample": True},
    ],
)
def test_an_inconsistent_spec_is_refused(change: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="invalid VizSpec"):
        spec(**change)


def test_a_spec_is_frozen_and_its_mappings_read_only() -> None:
    declared = spec(aliases={"n_units": "sample"})
    with pytest.raises(AttributeError):
        declared.wave = 2  # type: ignore[misc]
    with pytest.raises(TypeError):
        declared.question["en"] = "other"  # type: ignore[index]
    with pytest.raises(TypeError):
        declared.aliases["a"] = "b"  # type: ignore[index]


# ---------------------------------------------------------------- the decorator


def test_a_figure_registers_keeps_its_signature_and_is_called(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    assert _spec.KINDS.names() == ["spaghetti"]
    assert _spec.KINDS.spec("spaghetti").summary == "A fake figure."
    parameters = inspect.signature(draw).parameters
    assert "sample" in parameters and "n_units" not in parameters  # help shows the real names
    assert draw(PANEL, "gdp", sample=5) == ("drawn", "gdp", 5)


def test_an_old_name_is_accepted_without_a_warning(
    kinds: Kinds, recwarn: pytest.WarningsRecorder
) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    assert draw(PANEL, "gdp", n_units=7) == ("drawn", "gdp", 7)
    assert len(recwarn) == 0


@pytest.mark.parametrize(("lang", "word"), [("en", "former name"), ("fr", "ancien nom")])
def test_an_old_and_a_new_name_together_are_refused(kinds: Kinds, lang: str, word: str) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    with pytest.raises(VizError, match=word) as error:
        draw(PANEL, "gdp", n_units=7, sample=3, lang=lang)
    assert error.value.key == "viz.alias_conflict"


def test_a_badly_formed_call_says_what_the_figure_accepts(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    with pytest.raises(VizError) as error:
        draw(PANEL, "gdp", bogus_option=1)
    assert isinstance(error.value, SpecificationError)  # caught like pyxtpanel's own figures
    assert error.value.key == "viz.bad_call"
    text = str(error.value)
    assert "figure 'spaghetti'" in text and "bogus_option" in text
    assert "Arguments of the figure:" in text and "lang=None" in text and "seed=0" in text


def test_a_missing_argument_is_named(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    with pytest.raises(VizError, match="missing a required argument: 'variable'"):
        draw(PANEL)


def test_the_error_is_in_the_language_asked_for(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    draw = _spec.load_kind("spaghetti")
    with pytest.raises(VizError, match="Arguments de la figure") as error:
        draw(PANEL, "gdp", bogus_option=1, lang="fr")
    assert "Arguments of the figure" not in str(error.value)


def test_nothing_is_computed_before_the_call_is_checked(kinds: Kinds) -> None:
    kinds.write(
        "dynamics",
        "spaghetti",
        GOOD.format(family="dynamics", name="spaghetti").replace(
            'return ("drawn", variable, sample)', "raise RuntimeError('computed')"
        ),
    )
    draw = _spec.load_kind("spaghetti")
    with pytest.raises(VizError):
        draw(PANEL, bogus=1)
    with pytest.raises(RuntimeError, match="computed"):
        draw(PANEL, "gdp")


@pytest.mark.parametrize("name", ["plot", "data", "list_kinds", "kind_info", "set_theme", "style"])
def test_a_reserved_name_is_refused(kinds: Kinds, name: str) -> None:
    kinds.write("dynamics", name)
    with pytest.raises(ValueError, match="reserved"):
        _spec.load_kind(name)


@pytest.mark.parametrize("name", ["Spaghetti", "spa-ghetti", "_hidden_", "2d_plot", "class"])
def test_a_name_that_is_not_snake_case_is_refused(kinds: Kinds, name: str) -> None:
    with pytest.raises(ValueError, match="snake_case"):
        _spec.register_kind(name, spec())(_function("pyxtviz.x"))


def _function(module: str) -> Callable[..., object]:
    def fake(panel, variable, *, units=None, sample=None, seed=0, highlight=(), time=None):  # type: ignore[no-untyped-def]
        return None

    fake.__module__ = module
    return fake


def test_a_family_that_is_not_the_folder_is_refused(kinds: Kinds) -> None:
    source = GOOD.format(family="events", name="spaghetti")  # declared 'events', lives in dynamics
    kinds.write("dynamics", "spaghetti", source)
    with pytest.raises(ValueError, match="declared in family 'events'"):
        _spec.load_kind("spaghetti")


def test_a_module_that_is_not_named_like_its_figure_is_refused(kinds: Kinds) -> None:
    source = GOOD.format(family="dynamics", name="other")
    kinds.write("dynamics", "spaghetti", source)
    with pytest.raises(ValueError, match="must be named 'other'"):
        _spec.load_kind("spaghetti")


def test_a_figure_outside_the_figures_package_is_refused(kinds: Kinds) -> None:
    with pytest.raises(ValueError, match=r"is not fkinds\.<family>\.<name>"):
        _spec.register_kind("elsewhere", spec())(_function("somewhere.else"))


def _with(source_change: tuple[str, str]) -> str:
    old, new = source_change
    return GOOD.format(family="dynamics", name="spaghetti").replace(old, new)


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("def spaghetti(panel,", "def spaghetti(data,"), "first parameter must be named 'panel'"),
        (('level="axes"', 'level="figure"'), "level 'figure' needs 'figsize' and has no 'ax'"),
        (("ax=None, figsize=None,", "figsize=None,"), "level 'axes' needs an 'ax' parameter"),
        (("seed=0", "seed=1"), "parameter 'seed' must default to 0, not 1"),
        (("*, units", "units"), "parameter 'units' must be keyword-only"),
        (("lang=None,", ""), "group 'style' needs the parameter 'lang'"),
        (("time=None,", ""), "group 'time' needs the parameter 'time'"),
        (("sample=None, ", ""), "group 'units' needs the parameter 'sample'"),
        (('"variables", ', ""), "parameter 'variable' belongs to the group 'variables'"),
        (('"time", ', ""), "parameter 'time' belongs to the group 'time', which is not declared"),
        (('"n_units": "sample"', '"n_units": "elsewhere"'), "alias 'n_units' points to"),
        (('"n_units": "sample"', '"seed": "sample"'), "alias 'seed' is also a parameter"),
    ],
)
def test_options_that_do_not_match_the_signature_are_refused(
    kinds: Kinds, change: tuple[str, str], problem: str
) -> None:
    kinds.write("dynamics", "spaghetti", _with(change))
    with pytest.raises(ValueError, match=problem):
        _spec.load_kind("spaghetti")


def test_a_figure_must_declare_the_style_group(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti", _with(('"time", "style"', '"time"')))
    with pytest.raises(ValueError, match="'style' group must always be declared"):
        _spec.load_kind("spaghetti")


def test_a_figure_that_takes_figsize_is_at_the_figure_level(kinds: Kinds) -> None:
    source = _with(('level="axes"', 'level="figure"')).replace("ax=None, figsize", "figsize")
    kinds.write("dynamics", "spaghetti", source)
    assert _spec.load_kind("spaghetti")(PANEL, "gdp", figsize=(4, 3)) == ("drawn", "gdp", None)


# ---------------------------------------------------------------- lazy loading


def test_the_figures_are_listed_without_importing_them(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("dynamics", "lasagna")
    kinds.write("relations", "pairplot")
    kinds.write("relations", "_helper", "VALUE = 1\n")  # not a figure
    assert _spec.kind_names() == ["lasagna", "pairplot", "spaghetti"]
    assert _spec.kind_names("relations") == ["pairplot"]
    assert _spec.family_of("pairplot") == "relations"
    assert _spec.family_of("nothing") is None
    assert not [m for m in sys.modules if m.startswith(PACKAGE + ".")]  # nothing was imported


def test_loading_a_figure_imports_only_its_module(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("dynamics", "lasagna")
    _spec.load_kind("lasagna")
    assert f"{PACKAGE}.dynamics.lasagna" in sys.modules
    assert f"{PACKAGE}.dynamics.spaghetti" not in sys.modules
    assert _spec.KINDS.names() == ["lasagna"]


def test_an_unknown_figure_lists_all_of_them_not_only_the_loaded(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("relations", "pairplot")
    with pytest.raises(VizError) as error:
        _spec.load_kind("nothing")
    assert error.value.key == "viz.unknown_kind"
    assert "'nothing'" in str(error.value) and "pairplot, spaghetti" in str(error.value)
    with pytest.raises(VizError, match="inconnu") as french:
        _spec.load_kind("nothing", "fr")
    assert french.value.key == "viz.unknown_kind"


def test_an_unknown_family_is_refused(kinds: Kinds) -> None:
    with pytest.raises(VizError) as error:
        _spec.kind_names("nowhere")
    assert error.value.key == "viz.unknown_family"
    assert all(family in str(error.value) for family in FAMILIES)


def test_load_all_and_the_spec_of_a_figure(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("relations", "pairplot")
    _spec.load_all_kinds()
    assert _spec.KINDS.names() == _spec.kind_names()
    assert _spec.kind_spec("pairplot").family == "relations"
    assert _spec.kind_spec("pairplot").aliases == {"n_units": "sample"}


def test_a_name_in_two_families_is_a_programming_error(kinds: Kinds) -> None:
    kinds.write("dynamics", "spaghetti")
    kinds.write("relations", "spaghetti")
    with pytest.raises(ValueError, match="exists in the families"):
        _spec.kind_names()


def test_the_real_package_lists_and_imports_without_matplotlib() -> None:
    code = (
        "import sys; from pyxtviz.kinds import _spec; names = _spec.kind_names(); "
        "assert isinstance(names, list); "
        "print(','.join(m for m in ('matplotlib', 'pyxtviz.kinds.dynamics') if m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""

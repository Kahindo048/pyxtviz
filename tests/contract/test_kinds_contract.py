"""Contract tests of the registry (C.1.1): they hold for every figure that exists, now or later.

Every figure that is added is checked by these tests without being named in them: the loops run
over the figures found in the folders.  With no figure yet they check the mechanism only.
"""

from __future__ import annotations

import importlib
import inspect
import subprocess
import sys

from pyxtpanel.extend import has_language, message_fields, message_keys

from pyxtviz.kinds import _spec
from pyxtviz.kinds._options import DEFAULTS, GROUPS, OPTION_GROUPS, group_of


def test_the_names_listed_by_folder_are_the_names_of_the_registry_once_loaded() -> None:
    names = _spec.kind_names()
    _spec.load_all_kinds()
    assert _spec.KINDS.names() == names


def test_every_figure_is_in_the_family_of_its_folder_and_follows_the_option_vocabulary() -> None:
    _spec.load_all_kinds()
    for name in _spec.kind_names():
        declared = _spec.KINDS.spec(name)
        assert _spec.family_of(name) == declared.family
        assert set(declared.options) <= set(GROUPS) and "style" in declared.options
        parameters = inspect.signature(_spec.KINDS.get(name)).parameters
        for option in parameters:
            group = group_of(option)
            assert group is None or group in declared.options, f"{name}: {option}"
        for option, default in DEFAULTS.items():
            if option in parameters and group_of(option) in declared.options:
                assert parameters[option].default == default, f"{name}: {option}"


def test_every_figure_has_its_computation_in_data_and_its_spec_in_its_module() -> None:
    """One figure, one computation ``pyxtviz.data.<name>`` (plan C.4.1), whatever the figure."""
    from pyxtviz import data

    _spec.load_all_kinds()
    assert set(_spec.kind_names()) <= set(data.computation_names())
    for name in _spec.kind_names():
        assert callable(getattr(data, name)), f"pyxtviz.data.{name} is not a function"
        assert inspect.signature(getattr(data, name)).parameters["lang"].default is None
        module = importlib.import_module(_spec.KINDS.get(name).__module__)
        assert module.SPEC is _spec.KINDS.spec(name), f"{name}: SPEC is not what is registered"


def test_no_figure_keeps_the_placeholders_of_the_generator() -> None:
    """``tools.nouveau`` marks what is to be written with TODO: none may reach a figure."""
    _spec.load_all_kinds()
    for name in _spec.kind_names():
        spec = _spec.KINDS.spec(name)
        texts = [spec.summary, *spec.question.values(), *(e.caption for e in spec.gallery)]
        assert not any("TODO" in text for text in texts), f"{name} keeps a TODO"
        module = importlib.import_module(_spec.KINDS.get(name).__module__)
        assert "TODO" not in (module.__doc__ or ""), f"{name}: the docstring keeps a TODO"
        assert "TODO" not in (inspect.getdoc(_spec.KINDS.get(name)) or ""), f"{name}: docstring"


def test_a_figure_whose_level_is_axes_accepts_ax_and_one_of_level_figure_does_not() -> None:
    _spec.load_all_kinds()
    for name in _spec.kind_names():
        parameters = inspect.signature(_spec.KINDS.get(name)).parameters
        level = _spec.KINDS.spec(name).level
        assert ("ax" in parameters) == (level == "axes"), name
        assert "figsize" in parameters, name


def test_the_vocabulary_is_consistent() -> None:
    assert tuple(OPTION_GROUPS) == GROUPS
    every = [option for options in OPTION_GROUPS.values() for option in options]
    assert len(every) == len(set(every)), "an option belongs to two groups"
    assert set(DEFAULTS) <= set(every)
    assert not set(_spec.RESERVED_NAMES) & set(_spec.kind_names())


def test_every_message_of_the_package_exists_in_french_and_english_with_the_same_fields() -> None:
    _spec.load_all_kinds()  # the figures register their own texts
    for module in (
        "pyxtviz.kinds._spec",
        "pyxtviz.data._common",
        "pyxtviz.style.canvas",
        "pyxtviz.style._theme",
        "pyxtviz.style.labels",
        "pyxtviz.style.palettes",
        "pyxtviz.api.export",
    ):
        importlib.import_module(module)  # a module registers its messages when it is imported
    keys = [key for key in message_keys() if key.startswith("viz.")]
    assert {"viz.bad_call", "viz.unknown_kind", "viz.option.unit_unknown"} <= set(keys)
    assert {"viz.canvas.ax_on_figure", "viz.option.time_window"} <= set(keys)
    for key in keys:
        assert has_language(key, "en") and has_language(key, "fr"), key
        assert message_fields(key, "en") == message_fields(key, "fr"), key
        assert "lang" not in message_fields(key, "en"), f"{key}: a field called lang"  # a clash


def test_the_computation_and_the_canvas_import_no_matplotlib() -> None:
    code = (
        "import sys, pyxtviz.data._common, pyxtviz.data._results, pyxtviz.style.canvas; "
        "print(','.join(m for m in ('matplotlib', 'pandas') if m in sys.modules))"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == ""

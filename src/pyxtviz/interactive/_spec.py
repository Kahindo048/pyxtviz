"""Registry and lazy loading of the interactive figures (``pyxtviz.interactive``).

An interactive figure is the plotly version of a figure of the package.  It is one module,
``interactive/<family>/<name>.py``, whose function is decorated with :func:`register_interactive`.
It has the name, the family and the arguments of the matplotlib figure it mirrors, except that
``ax`` does not exist (a plotly figure has no ``Axes``) and ``figsize`` (inches) becomes ``width``
and ``height`` (pixels).  Its computation is the same ``pyxtviz.data.<name>``: only the drawing is
written again.  The decorator checks all this when the module is imported (a mistake there is a
programming error, not a user's).

As for the matplotlib figures, listing the interactive figures reads the folders, and
:func:`load_interactive` imports only the module asked for; plotly is imported when a figure draws.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final, TypeVar

from pyxtpanel.extend import Lang, message, register_messages

from pyxtviz._errors import VizError
from pyxtviz.kinds._spec import FAMILIES, _checked, kind_names, kind_spec, load_kind

__all__ = [
    "INTERACTIVE",
    "interactive_names",
    "load_all_interactive",
    "load_interactive",
    "register_interactive",
]

register_messages(
    "viz",
    {
        "viz.interactive.unavailable": {
            "en": "figure {kind!r} has no interactive version yet (interactive figures: "
            "{available}); pyxtviz.{kind}(panel, ...) draws it with matplotlib.",
            "fr": "la figure {kind!r} n'a pas encore de version interactive (figures "
            "interactives : {available}) ; pyxtviz.{kind}(panel, ...) la dessine avec "
            "matplotlib.",
        },
    },
)

#: Dotted name of the package that holds the interactive figures, and its folder.
_PACKAGE: Final = "pyxtviz.interactive"
_ROOT: Final = Path(__file__).resolve().parent

#: What was imported (use :func:`load_interactive` to import one).
INTERACTIVE: dict[str, Callable[..., Any]] = {}

F = TypeVar("F", bound=Callable[..., Any])


def _expected_parameters(name: str) -> list[tuple[str, Any]]:
    """Return the ``(name, default)`` pairs the interactive figure must have, in order."""
    expected: list[tuple[str, Any]] = []
    for parameter in inspect.signature(load_kind(name)).parameters.values():
        if parameter.name == "ax":
            continue
        if parameter.name == "figsize":
            expected += [("width", None), ("height", None)]
        else:
            expected.append((parameter.name, parameter.default))
    return expected


def _declaration_problems(name: str, func: Callable[..., Any]) -> list[str]:
    problems = []
    expected_module = _PACKAGE.split(".")
    parts = func.__module__.split(".")
    if parts[: len(expected_module)] != expected_module or len(parts) != len(expected_module) + 2:
        return [
            f"figure {name!r}: the module {func.__module__!r} is not {_PACKAGE}.<family>.<name>"
        ]
    if parts[-1] != name:
        problems.append(f"figure {name!r}: its module must be named {name!r}, not {parts[-1]!r}")
    if name not in kind_names():
        return [*problems, f"figure {name!r}: there is no figure of this name to mirror"]
    spec = kind_spec(name)
    if parts[-2] != spec.family:
        problems.append(
            f"figure {name!r}: the matplotlib figure is in family {spec.family!r}, "
            f"but this module is in {parts[-2]!r}"
        )
    given = [(p.name, p.default) for p in inspect.signature(func).parameters.values()]
    expected = _expected_parameters(name)
    if [n for n, _ in given] != [n for n, _ in expected]:
        problems.append(
            f"figure {name!r}: its arguments must be those of the matplotlib figure (without ax, "
            f"with width and height for figsize): expected "
            f"({', '.join(n for n, _ in expected)}), got ({', '.join(n for n, _ in given)})"
        )
    else:
        problems.extend(
            f"figure {name!r}: the default of {n!r} must be {want!r}, not {have!r}"
            for (n, have), (_, want) in zip(given, expected, strict=True)
            if have != want and n != "panel"
        )
    return problems


def register_interactive(name: str) -> Callable[[F], F]:
    """Return the decorator that registers a function as the interactive version of ``name``.

    The function must have the arguments of the matplotlib figure ``name`` (``ax`` removed,
    ``figsize`` replaced by ``width`` and ``height``, in pixels) with the same defaults, and live in
    ``interactive/<family>/<name>.py``.  The function that is returned refuses a call that does not
    fit its signature (``VizError``, key ``viz.bad_call``) and renames the old argument names of
    the matplotlib figure, as that figure does.

    Parameters
    ----------
    name
        Name of the figure, the same as the matplotlib one.

    Returns
    -------
    callable
        The decorator.

    Raises
    ------
    ValueError
        When the decorator is applied, if the declaration is inconsistent (module, family or
        arguments that do not match the matplotlib figure).  This is a programming error.
    """

    def decorator(func: F) -> F:
        problems = _declaration_problems(name, func)
        if problems:
            raise ValueError("\n".join(problems))
        wrapped = _checked(name, kind_spec(name), func)
        INTERACTIVE[name] = wrapped
        return wrapped

    return decorator


def _index() -> dict[str, str]:
    """Map each interactive figure to its family by listing the folders (imports nothing)."""
    found: dict[str, str] = {}
    for family in FAMILIES:
        folder = _ROOT / family
        if not folder.is_dir():
            continue
        for info in pkgutil.iter_modules([str(folder)]):
            if not info.ispkg and not info.name.startswith("_"):
                found[info.name] = family
    return found


def _import(name: str, family: str) -> Callable[..., Any]:
    """Import the module of a figure and put the figure itself on ``pyxtviz.interactive``.

    Importing ``interactive/<family>/`` binds the folder to the name of the family on the package;
    when a figure has the name of its family (``distribution``) that would hide the figure behind
    the folder, so the figure is put there (or the folder removed until the figure is loaded).
    """
    importlib.import_module(f"{_PACKAGE}.{family}.{name}")
    figure = INTERACTIVE[name]
    parent = importlib.import_module(_PACKAGE)
    if family in _index():  # a figure has the name of this family: never leave the folder there
        if family in INTERACTIVE:
            setattr(parent, family, INTERACTIVE[family])
        else:
            vars(parent).pop(family, None)  # the figure is loaded when it is asked for
    setattr(parent, name, figure)
    return figure


def interactive_names(family: str | None = None) -> list[str]:
    """Return the names of the figures that have an interactive version, sorted.

    Parameters
    ----------
    family
        Keep only the figures of this family (``None`` for all).

    Returns
    -------
    list of str
        One name per module ``interactive/<family>/<name>.py``; nothing is imported.

    Raises
    ------
    VizError
        If ``family`` is not one of the families of the package.
    """
    kind_names(family)  # refuses an unknown family with the usual message
    return sorted(name for name, home in _index().items() if family in (None, home))


def load_interactive(name: str, lang: str | None = None) -> Callable[..., Any]:
    """Import the interactive module of the figure ``name`` (only that one) and return its function.

    Parameters
    ----------
    name
        Name of the figure.
    lang
        ``"en"`` or ``"fr"``: language of the error, if any.

    Returns
    -------
    callable
        The drawing function, as registered (it refuses a badly formed call).

    Raises
    ------
    VizError
        If the figure does not exist, or has no interactive version yet; the message lists the
        figures that have one.
    """
    language: Lang | None = "en" if lang == "en" else "fr" if lang == "fr" else None
    family = _index().get(name)
    if family is None:
        if name in kind_names():
            raise VizError(
                message(
                    "viz.interactive.unavailable",
                    language,
                    kind=name,
                    available=", ".join(interactive_names()) or "-",
                ),
                key="viz.interactive.unavailable",
            )
        raise VizError(
            message("viz.unknown_kind", language, kind=name, available=", ".join(kind_names())),
            key="viz.unknown_kind",
        )
    return _import(name, family)


def load_all_interactive() -> None:
    """Import every interactive figure (for the documentation and the contract tests)."""
    for name, family in _index().items():
        _import(name, family)

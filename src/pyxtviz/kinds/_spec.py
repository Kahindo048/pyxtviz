"""What a figure declares (``VizSpec``), the decorator that registers it, and lazy loading.

A figure is one module, ``kinds/<family>/<name>.py``, whose drawing function is decorated with
:func:`register_kind`.  The decorator checks the declaration when the module is imported (an
error there is a programming error, not a user's), and wraps the function so that a call that does
not fit its signature is refused *before* anything is computed, with the same message whichever
way it was called.

The registry (:data:`KINDS`) holds only the figures that were imported.  To list the figures
without importing them, the name of a module is the name of its figure, and the folders are
listed (:func:`kind_names`): importing :mod:`pyxtviz` or listing the kinds never imports a figure
or matplotlib, and :func:`load_kind` imports only the one asked for.
"""

from __future__ import annotations

import functools
import importlib
import inspect
import keyword
import pkgutil
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Literal, TypeVar, cast

from pyxtpanel.extend import (
    ExtendedPanelLike,
    Registry,
    call_arguments,
    call_reason,
    message,
    register_messages,
)

from pyxtviz._errors import VizError
from pyxtviz.kinds._options import GROUPS, check_options

__all__ = [
    "FAMILIES",
    "KINDS",
    "GalleryExample",
    "RESERVED_NAMES",
    "VizSpec",
    "family_of",
    "kind_names",
    "kind_spec",
    "load_all_kinds",
    "load_kind",
    "register_kind",
]

Family = Literal[
    "structure",
    "distribution",
    "relations",
    "dynamics",
    "heterogeneity",
    "events",
    "diagnostics",
]
Level = Literal["axes", "figure"]
Scaling = Literal["none", "sample", "hexbin", "aggregate", "quantiles", "facet_cap"]

#: The families, one folder each under ``kinds/``.
FAMILIES: Final[tuple[Family, ...]] = (
    "structure",
    "distribution",
    "relations",
    "dynamics",
    "heterogeneity",
    "events",
    "diagnostics",
)
_LEVELS: Final = ("axes", "figure")
_SCALINGS: Final = ("none", "sample", "hexbin", "aggregate", "quantiles", "facet_cap")

#: Names a figure cannot take: ``pyxtviz.<name>`` is a function of the package, so a figure called
#: like one of its other names would hide it.
RESERVED_NAMES: Final = frozenset(
    {
        "api",
        "data",
        "draw",
        "interactive",
        "kind_info",
        "kinds",
        "list_kinds",
        "list_palettes",
        "list_themes",
        "load_all_kinds",
        "load_kind",
        "plot",
        "plugin",
        "save_figure",
        "set_theme",
        "style",
        "theme",
    }
)

_NAME = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")

#: Dotted name of the package that holds the figures, and its folder (replaced by the tests).
_PACKAGE = "pyxtviz.kinds"
_ROOT = Path(__file__).resolve().parent

F = TypeVar("F", bound=Callable[..., Any])

register_messages(
    "viz",
    {
        "viz.bad_call": {
            "en": "figure {kind!r}: {reason}. Arguments of the figure: {accepted}.",
            "fr": "figure {kind!r} : {reason}. Arguments de la figure : {accepted}.",
        },
        "viz.alias_conflict": {
            "en": "figure {kind!r}: {old!r} is the former name of {new!r}; give only one of them.",
            "fr": "figure {kind!r} : {old!r} est l'ancien nom de {new!r} ; ne donnez que l'un des "
            "deux.",
        },
        "viz.not_a_panel": {
            "en": "figure {kind!r} needs a declared panel (declare one with pyxtpanel.xtset), "
            "got {got}.",
            "fr": "la figure {kind!r} a besoin d'un panel déclaré (déclarez-le avec "
            "pyxtpanel.xtset), reçu {got}.",
        },
        "viz.unknown_kind": {
            "en": "unknown figure kind {kind!r}; available: {available}.",
            "fr": "type de figure inconnu {kind!r} ; disponibles : {available}.",
        },
        "viz.unknown_family": {
            "en": "unknown family {family!r}; available: {available}.",
            "fr": "famille inconnue {family!r} ; disponibles : {available}.",
        },
    },
)


@dataclass(frozen=True)
class GalleryExample:
    """One picture of the gallery: a call of the figure on the gallery panel.

    The gallery (``python -m tools.galerie``) calls ``pyxtviz.<figure>(panel, *args, **kwargs)`` on
    its simulated panel (columns ``growth``, ``income``, ``regime``, ``reform``; units
    ``"C01"``...) and saves ``docs/gallery/figures/<slug>.png``.

    Attributes
    ----------
    slug
        Name of the picture; the first example of a figure is named like the figure.
    caption
        What the picture shows, one sentence.
    args
        The arguments of the call after the panel.
    kwargs
        The options of the call.
    """

    slug: str
    caption: str
    args: tuple[Any, ...] = ()
    kwargs: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", self.slug) or not self.caption.strip():
            raise ValueError(
                f"invalid GalleryExample {self.slug!r}: needs a snake_case slug and a caption"
            )
        object.__setattr__(self, "kwargs", MappingProxyType(dict(self.kwargs)))


@dataclass(frozen=True)
class VizSpec:
    """What a figure declares, next to its function (see ``docs/CONCEPTION_NOYAU.md``).

    Attributes
    ----------
    family
        Folder of the figure (``kinds/<family>/``); checked against the module's path.
    level
        ``"axes"`` (draws on an ``ax``, returns the ``Axes``) or ``"figure"`` (composes several
        panels, returns the ``Figure``); checked against the signature.
    question
        The question the figure answers, ``{"en": ..., "fr": ...}``.
    summary
        One-line description in English.
    wave
        0 for a figure moved from ``pyxtpanel``, 1 to 3 for the waves of the catalogue.
    options
        The groups of common options the figure accepts (``"variables"``, ``"units"``, ``"time"``
        and ``"style"``, which is always there); checked against the signature.
    default_sample
        Number of units drawn by default, or ``None``.
    scaling
        Strategy for large panels.
    relies_on
        Functions of ``pyxtpanel`` the computation uses.
    stata
        The equivalent Stata command, or ``None``.
    aliases
        ``{old name: new name}`` of arguments kept for compatibility; accepted without a warning
        before 1.0.
    gallery
        The pictures of the figure in the gallery (:class:`GalleryExample`); the first is named
        like the figure.  Every figure of the package needs at least one (a contract test checks).
    """

    family: Family
    level: Level
    question: Mapping[str, str]
    summary: str
    wave: int
    options: tuple[str, ...]
    default_sample: int | None = None
    scaling: Scaling = "none"
    relies_on: tuple[str, ...] = ()
    stata: str | None = None
    aliases: Mapping[str, str] = field(default_factory=dict)
    gallery: tuple[GalleryExample, ...] = ()

    def __post_init__(self) -> None:
        problems = []
        slugs = [example.slug for example in self.gallery]
        if len(set(slugs)) != len(slugs):
            problems.append("two gallery examples have the same slug")
        if self.family not in FAMILIES:
            problems.append(f"family {self.family!r} is not one of {', '.join(FAMILIES)}")
        if self.level not in _LEVELS:
            problems.append(f"level {self.level!r} is not 'axes' or 'figure'")
        if self.scaling not in _SCALINGS:
            problems.append(f"scaling {self.scaling!r} is not one of {', '.join(_SCALINGS)}")
        if self.wave not in (0, 1, 2, 3):
            problems.append(f"wave {self.wave!r} is not 0, 1, 2 or 3")
        if not self.summary.strip():
            problems.append("summary is empty")
        if set(self.question) != {"en", "fr"} or not all(
            str(text).strip() for text in self.question.values()
        ):
            problems.append("question needs a non-empty text for each of 'en' and 'fr'")
        unknown = [group for group in self.options if group not in GROUPS]
        if unknown or len(set(self.options)) != len(self.options):
            problems.append(f"options must be distinct groups among {', '.join(GROUPS)}")
        if self.default_sample is not None and (
            isinstance(self.default_sample, bool) or self.default_sample < 1
        ):
            problems.append("default_sample must be a positive integer or None")
        if problems:
            raise ValueError("invalid VizSpec: " + "; ".join(problems))
        object.__setattr__(self, "question", MappingProxyType(dict(self.question)))
        object.__setattr__(self, "aliases", MappingProxyType(dict(self.aliases)))


#: Registry of the figures that were imported (use :func:`load_kind` to import one).
KINDS: Registry[VizSpec] = Registry("figure kind", package=None)


# ---------------------------------------------------------------- the decorator


def register_kind(name: str, spec: VizSpec) -> Callable[[F], F]:
    """Return the decorator that registers a drawing function as the figure ``name``.

    The declaration is checked when the decorator is applied; the function that is returned
    refuses a call that does not fit the signature (``VizError``, key ``viz.bad_call``) and
    renames the arguments of ``spec.aliases`` before calling the figure.

    Parameters
    ----------
    name
        Name of the figure: ``snake_case``, the name of its module, not reserved.
    spec
        Its :class:`VizSpec`.

    Returns
    -------
    callable
        The decorator.

    Raises
    ------
    ValueError
        When the decorator is applied, if the declaration is inconsistent (name, folder, level or
        options that do not match the signature).  This is a programming error.
    """

    def decorator(func: F) -> F:
        problems = _declaration_problems(name, spec, func)
        if problems:
            raise ValueError("\n".join(problems))
        wrapped = _checked(name, spec, func)
        KINDS.register(name, spec)(wrapped)
        return wrapped

    return decorator


def _declaration_problems(name: str, spec: VizSpec, func: Callable[..., Any]) -> list[str]:
    problems = []
    if not _NAME.fullmatch(name) or keyword.iskeyword(name):
        problems.append(f"figure {name!r}: the name must be snake_case")
    elif name in RESERVED_NAMES:
        problems.append(f"figure {name!r}: this name is reserved (pyxtviz.{name} is not a figure)")
    expected = _PACKAGE.split(".")
    parts = func.__module__.split(".")
    if parts[: len(expected)] != expected or len(parts) != len(expected) + 2:
        problems.append(
            f"figure {name!r}: the module {func.__module__!r} is not {_PACKAGE}.<family>.<name>"
        )
    else:
        if parts[-1] != name:
            problems.append(
                f"figure {name!r}: its module must be named {name!r}, not {parts[-1]!r}"
            )
        if parts[-2] != spec.family:
            problems.append(
                f"figure {name!r}: declared in family {spec.family!r}, "
                f"but its folder is {parts[-2]!r}"
            )
    problems.extend(
        check_options(name, spec.level, spec.options, spec.aliases, inspect.signature(func))
    )
    return problems


def _language(options: Mapping[str, Any]) -> Literal["en", "fr"] | None:
    lang = options.get("lang")  # the language asked for the figure also words its errors
    return "en" if lang == "en" else "fr" if lang == "fr" else None


def _checked(name: str, spec: VizSpec, func: F) -> F:
    """Wrap ``func``: apply the aliases, then refuse a call that does not fit its signature."""
    signature = inspect.signature(func)
    aliases = dict(spec.aliases)

    @functools.wraps(func)
    def wrapper(*args: Any, **options: Any) -> Any:
        language = _language(options)
        for old, new in aliases.items():
            if old in options:
                if new in options:
                    raise VizError(
                        message("viz.alias_conflict", language, kind=name, old=old, new=new),
                        key="viz.alias_conflict",
                    )
                options[new] = options.pop(old)
        try:
            bound = signature.bind(*args, **options)
        except TypeError as error:
            raise VizError(
                message(
                    "viz.bad_call",
                    language,
                    kind=name,
                    reason=call_reason(signature, error),
                    accepted=call_arguments(signature),
                ),
                key="viz.bad_call",
            ) from None
        panel = bound.arguments["panel"]
        if not isinstance(panel, ExtendedPanelLike):
            raise VizError(
                message("viz.not_a_panel", language, kind=name, got=type(panel).__name__),
                key="viz.not_a_panel",
            )
        return func(*args, **options)

    return cast("F", wrapper)


# ---------------------------------------------------------------- lazy loading


def _index() -> dict[str, Family]:
    """Map each figure name to its family by listing the folders (imports nothing)."""
    found: dict[str, Family] = {}
    for family in FAMILIES:
        folder = _ROOT / family
        if not folder.is_dir():
            continue
        for info in pkgutil.iter_modules([str(folder)]):
            if info.ispkg or info.name.startswith("_"):
                continue
            if info.name in found:
                raise ValueError(
                    f"figure {info.name!r} exists in the families {found[info.name]!r} and "
                    f"{family!r}"
                )
            found[info.name] = family
    return found


def kind_names(family: str | None = None) -> list[str]:
    """Return the names of the figures, sorted, without importing any of them.

    Parameters
    ----------
    family
        Keep only the figures of this family.

    Returns
    -------
    list of str
        One name per module ``kinds/<family>/<name>.py``.

    Raises
    ------
    VizError
        If ``family`` is not one of :data:`FAMILIES`.
    """
    if family is not None and family not in FAMILIES:
        raise VizError(
            message("viz.unknown_family", None, family=family, available=", ".join(FAMILIES)),
            key="viz.unknown_family",
        )
    return sorted(name for name, home in _index().items() if family in (None, home))


def family_of(name: str) -> str | None:
    """Return the family of the figure ``name`` (``None`` if there is no such figure).

    Parameters
    ----------
    name
        Name of the figure.

    Returns
    -------
    str or None
        The family, from the folder of its module (nothing is imported).
    """
    return _index().get(name)


def load_kind(name: str, lang: Literal["en", "fr"] | None = None) -> Callable[..., Any]:
    """Import the module of the figure ``name`` (only that one) and return its function.

    Parameters
    ----------
    name
        Name of the figure.
    lang
        ``"en"`` or ``"fr"``: language of the error, if any (default: the global option).

    Returns
    -------
    callable
        The drawing function, as registered (it refuses a badly formed call).

    Raises
    ------
    VizError
        If there is no such figure; the message lists all of them, not only the imported ones.
    """
    family = _index().get(name)
    if family is None:
        raise VizError(
            message("viz.unknown_kind", lang, kind=name, available=", ".join(kind_names())),
            key="viz.unknown_kind",
        )
    importlib.import_module(f"{_PACKAGE}.{family}.{name}")
    return KINDS.get(name)


def load_all_kinds() -> None:
    """Import every figure (for the documentation, the gallery and the contract tests)."""
    for name, family in _index().items():  # one listing, not one per figure
        importlib.import_module(f"{_PACKAGE}.{family}.{name}")


def kind_spec(name: str) -> VizSpec:
    """Return the :class:`VizSpec` of the figure ``name`` (imports that module only).

    Parameters
    ----------
    name
        Name of the figure.

    Returns
    -------
    VizSpec
        What the figure declares.

    Raises
    ------
    VizError
        If there is no such figure.
    """
    load_kind(name)
    return KINDS.spec(name)

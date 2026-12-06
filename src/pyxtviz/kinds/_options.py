"""Vocabulary of the four groups of common options (layer 5).

Every figure writes its options in its own signature (so that the help and the completion show
them), and declares in its ``VizSpec`` which groups it accepts.  This module says what each group
contains and what the default of each option is.  It is read by the decorator
(:func:`check_options`, at import), by the contract test and by the generator of new figures, so
that the three cannot drift apart.

=========== ==============================================================
Group       Options
=========== ==============================================================
variables   ``variable``, ``variables``, ``x``, ``y``, ``by``
units       ``units``, ``sample``, ``seed``, ``highlight``
time        ``time``
style       ``ax``, ``figsize``, ``lang``, ``theme``, ``palette``, ``title``, ``legend``
=========== ==============================================================
"""

from __future__ import annotations

import inspect
from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

__all__ = ["DEFAULTS", "GROUPS", "OPTION_GROUPS", "check_options", "group_of"]

#: The groups, in the order of the documentation.
GROUPS: Final = ("variables", "units", "time", "style")

#: The options of each group.
OPTION_GROUPS: Final[Mapping[str, tuple[str, ...]]] = MappingProxyType(
    {
        "variables": ("variable", "variables", "x", "y", "by"),
        "units": ("units", "sample", "seed", "highlight"),
        "time": ("time",),
        "style": ("ax", "figsize", "lang", "theme", "palette", "title", "legend"),
    }
)

#: The default every figure gives to an option that has one fixed by the vocabulary.  The
#: variables (``variable``, ``variables``, ``x``, ``y``) have none: a figure decides whether they
#: are required.
DEFAULTS: Final[Mapping[str, object]] = MappingProxyType(
    {
        "by": None,
        "units": None,
        "sample": None,
        "seed": 0,
        "highlight": (),
        "time": None,
        "ax": None,
        "figsize": None,
        "lang": None,
        "theme": None,
        "palette": None,
        "title": None,
        "legend": None,
    }
)

#: Options a figure that accepts the group must write (the others of the group are optional).
_REQUIRED: Final[Mapping[str, tuple[str, ...]]] = MappingProxyType(
    {
        "units": ("units", "sample", "seed", "highlight"),
        "time": ("time",),
        "style": ("lang", "theme", "palette", "title", "legend"),
    }
)

#: Options that may be given by position (the others are keyword-only).
_POSITIONAL: Final = ("variable", "variables", "x", "y")

_GROUP_OF: Final[Mapping[str, str]] = MappingProxyType(
    {option: group for group, options in OPTION_GROUPS.items() for option in options}
)


def group_of(option: str) -> str | None:
    """Return the group an option name belongs to, or ``None`` if it is not a common option.

    Parameters
    ----------
    option
        Name of a parameter.

    Returns
    -------
    str or None
        ``"variables"``, ``"units"``, ``"time"``, ``"style"`` or ``None``.
    """
    return _GROUP_OF.get(option)


def check_options(
    kind: str,
    level: str,
    groups: tuple[str, ...],
    aliases: Mapping[str, str],
    signature: inspect.Signature,
) -> list[str]:
    """Return what is wrong between the declared option groups and the signature of a figure.

    The rules (an empty list means the figure follows them):

    * the first parameter is ``panel``;
    * the style group is always declared; ``level="axes"`` needs ``ax``, ``level="figure"`` needs
      ``figsize`` and has no ``ax``;
    * a parameter named like a common option belongs to a declared group;
    * a declared group is written whole (``units``, ``time``, ``style`` have required options;
      ``variables`` needs at least one of ``variable``, ``variables``, ``x``, ``y``, ``by``: a
      figure about groups of units needs no variable);
    * an option with a default fixed by the vocabulary has that default, and is keyword-only
      (only ``variable``, ``variables``, ``x`` and ``y`` may be positional);
    * an alias points to a parameter and is not a parameter itself.

    Parameters
    ----------
    kind
        Name of the figure, used in the problems.
    level
        ``"axes"`` or ``"figure"``.
    groups
        The groups the figure declares.
    aliases
        ``{old name: new name}`` of the arguments kept for compatibility.
    signature
        Signature of the function that draws the figure.

    Returns
    -------
    list of str
        One sentence per problem.
    """
    found: list[str] = []
    params = signature.parameters
    names = list(params)
    if not names or names[0] != "panel":
        found.append("the first parameter must be named 'panel'")
    if "style" not in groups:
        found.append("the 'style' group must always be declared")
    if level == "axes" and "ax" not in params:
        found.append("level 'axes' needs an 'ax' parameter")
    if level == "figure" and ("figsize" not in params or "ax" in params):
        found.append("level 'figure' needs 'figsize' and has no 'ax'")
    for name in names:
        group = group_of(name)
        if group is not None and group not in groups:
            found.append(
                f"parameter {name!r} belongs to the group {group!r}, which is not declared"
            )
    for group in groups:
        found.extend(_missing(group, params))
    for name, parameter in params.items():
        found.extend(_option_problems(name, parameter, groups))
    for old, new in aliases.items():
        if new not in params:
            found.append(f"alias {old!r} points to {new!r}, which is not a parameter")
        if old in params:
            found.append(f"alias {old!r} is also a parameter")
    return [f"figure {kind!r}: {problem}" for problem in found]


def _missing(group: str, params: Mapping[str, inspect.Parameter]) -> list[str]:
    if group == "variables":
        if not any(name in params for name in (*_POSITIONAL, "by")):
            return ["group 'variables' needs one of variable, variables, x, y, by"]
        return []
    return [
        f"group {group!r} needs the parameter {name!r}"
        for name in _REQUIRED.get(group, ())
        if name not in params
    ]


def _option_problems(name: str, parameter: inspect.Parameter, groups: tuple[str, ...]) -> list[str]:
    group = group_of(name)
    if group is None or group not in groups:
        return []
    found = []
    if name in DEFAULTS and (
        parameter.default is inspect.Parameter.empty or parameter.default != DEFAULTS[name]
    ):
        wanted = repr(DEFAULTS[name])
        found.append(f"parameter {name!r} must default to {wanted}, not {parameter.default!r}")
    if name not in _POSITIONAL and parameter.kind is not inspect.Parameter.KEYWORD_ONLY:
        found.append(f"parameter {name!r} must be keyword-only")
    return found

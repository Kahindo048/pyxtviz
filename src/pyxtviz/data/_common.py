"""Resolvers of the common options (layer 3): variables, units and time.

Each group of options of a figure (see :mod:`pyxtviz.kinds._options`) is turned into something
a computation can use by one resolver, and every misuse is reported by a ``VizError`` (or the
``DataError`` of ``pyxtpanel`` for a variable that does not exist) that says which option is
wrong and why.  Nothing here imports matplotlib: the public computation functions
``pyxtviz.data.<name>`` use these resolvers too.

* :func:`resolve_variables`: ``variable``, ``variables``, ``x``, ``y`` read as columns or Stata
  terms through ``panel.term_arrays``.
* :func:`select_units`: ``units``, ``sample``, ``seed``, ``highlight``.
* :func:`resolve_time`: ``time``.
"""

from __future__ import annotations

import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np
from pyxtpanel.extend import (
    BoolArray,
    ExtendedPanelLike,
    FloatArray,
    IntArray,
    Lang,
    message,
    register_messages,
)

from pyxtviz._errors import VizError, VizWarning

if TYPE_CHECKING:
    from pyxtpanel.contract import PanelArrays

__all__ = [
    "ALL_VARIABLES",
    "AUTO_VARIABLES",
    "MAX_HIGHLIGHT",
    "STRATEGIES",
    "Grouping",
    "TimeWindow",
    "UnitSelection",
    "Variables",
    "all_numeric_variables",
    "first_position",
    "period_mean",
    "require_panel_data",
    "require_two_variables",
    "resolve_by",
    "resolve_time",
    "resolve_variables",
    "select_units",
]

#: Units that can be drawn in colour; the others named in ``highlight`` are drawn in grey.
MAX_HIGHLIGHT: Final = 3
#: Values of ``units`` that name a way of choosing the units instead of listing them.
STRATEGIES: Final = ("random", "top", "bottom", "most_varying")
#: Variables a figure draws when the call names none (the first ones that vary over time).
AUTO_VARIABLES: Final = 6
#: Variables a figure that looks at every variable (missing values) takes when the call names none.
ALL_VARIABLES: Final = 40

register_messages(
    "viz",
    {
        "viz.option.required": {
            "en": "the option {option!r} is required.",
            "fr": "l'option {option!r} est obligatoire.",
        },
        "viz.option.no_variable": {
            "en": "no variable given: pass one of {options}.",
            "fr": "aucune variable donnée : passez l'une de {options}.",
        },
        "viz.option.no_numeric": {
            "en": "no variable given and the panel has no numeric variable besides its keys.",
            "fr": "aucune variable donnée et le panel n'a aucune variable numérique en dehors de "
            "ses clés.",
        },
        "viz.option.no_varying": {
            "en": "no variable given and none of the {n} numeric variables of the panel changes "
            "over time within a unit: name the variable to draw.",
            "fr": "aucune variable donnée et aucune des {n} variables numériques du panel ne varie "
            "dans le temps au sein d'une unité : nommez la variable à dessiner.",
        },
        "viz.option.auto_truncated": {
            "en": "no variable given: drew {names}, chosen among the variables that change over "
            "time; more exist, so pass {option}= to choose.",
            "fr": "aucune variable donnée : {names} dessinée(s), choisie(s) parmi les variables "
            "qui varient dans le temps ; il y en a d'autres, passez {option}= pour choisir.",
        },
        "viz.option.all_truncated": {
            "en": "no variable given: looked at the first {n} of the {total} numeric variables; "
            "pass variables= to choose.",
            "fr": "aucune variable donnée : les {n} premières des {total} variables numériques "
            "sont examinées ; passez variables= pour choisir.",
        },
        "viz.option.few_variables": {
            "en": "this figure needs at least two variables, got {n}: pass variables= with two or "
            "more.",
            "fr": "cette figure exige au moins deux variables, reçu {n} : passez variables= avec "
            "deux variables ou plus.",
        },
        "viz.option.variable_arg": {
            "en": "the option {option!r} must be {expected}, got {got!r}.",
            "fr": "l'option {option!r} doit être {expected}, reçu {got!r}.",
        },
        "viz.option.term_expands": {
            "en": "{n} variable(s) were given but they read as {m} columns: a term that stands "
            "for several variables, such as L(1/3).x, is not a single variable here.",
            "fr": "{n} variable(s) données mais elles se lisent en {m} colonnes : un terme qui "
            "désigne plusieurs variables, comme L(1/3).x, n'est pas une variable unique ici.",
        },
        "viz.option.by_varies": {
            "en": "by={by!r} must be constant within each unit for this figure, but the unit "
            "{unit!r} has both {first!r} and {second!r}.",
            "fr": "by={by!r} doit être constante au sein de chaque unité pour cette figure, mais "
            "l'unité {unit!r} a à la fois {first!r} et {second!r}.",
        },
        "viz.option.variable_empty": {
            "en": "the variable {name!r} has no observed value, so there is nothing to draw.",
            "fr": "la variable {name!r} n'a aucune valeur observée : il n'y a rien à dessiner.",
        },
        "viz.option.variable_constant": {
            "en": "the variable {name!r} is constant ({value}), so this figure has nothing to "
            "show about it.",
            "fr": "la variable {name!r} est constante ({value}) : cette figure n'a rien à en "
            "montrer.",
        },
        "viz.option.unit_unknown": {
            "en": "{option}: {n} unit(s) not found in the panel, the first is {example!r} "
            "(units are labelled like {labels}).",
            "fr": "{option} : {n} unité(s) absente(s) du panel, la première est {example!r} "
            "(les unités sont étiquetées comme {labels}).",
        },
        "viz.option.units_strategy": {
            "en": "units={units!r} is not a way of choosing units; use a list of labels or one "
            "of {allowed}.",
            "fr": "units={units!r} n'est pas une façon de choisir les unités ; donnez une liste "
            "d'étiquettes ou l'une de {allowed}.",
        },
        "viz.option.units_need_variable": {
            "en": "units={units!r} ranks the units by the main variable, which this call does "
            "not give.",
            "fr": "units={units!r} classe les unités selon la variable principale, que cet appel "
            "ne donne pas.",
        },
        "viz.option.units_and_sample": {
            "en": "give either a list of units or a sample size, not both (units lists "
            "{n_units}, sample={sample}).",
            "fr": "donnez soit une liste d'unités, soit une taille d'échantillon, pas les deux "
            "(units en liste {n_units}, sample={sample}).",
        },
        "viz.option.sample": {
            "en": "sample must be a positive integer or None, got {sample!r}.",
            "fr": "sample doit être un entier strictement positif ou None, reçu {sample!r}.",
        },
        "viz.option.seed": {
            "en": "seed must be an integer, got {seed!r}.",
            "fr": "seed doit être un entier, reçu {seed!r}.",
        },
        "viz.option.highlight_limit": {
            "en": "{n} units are highlighted but only {limit} can be drawn in colour; the others "
            "are drawn in grey.",
            "fr": "{n} unités sont mises en avant mais {limit} seulement peuvent l'être en "
            "couleur ; les autres sont en gris.",
        },
        "viz.option.time_type": {
            "en": "time={got!r}: this calendar is made of {kind} values, so give {expected}.",
            "fr": "time={got!r} : ce calendrier est fait de valeurs {kind}, donnez {expected}.",
        },
        "viz.option.time_form": {
            "en": "time must be None, a (start, end) pair or a list of periods, got {got!r}.",
            "fr": "time doit être None, un couple (début, fin) ou une liste de périodes, reçu "
            "{got!r}.",
        },
        "viz.option.time_order": {
            "en": "time: the window starts after it ends ({start} > {end}).",
            "fr": "time : la fenêtre commence après sa fin ({start} > {end}).",
        },
        "viz.option.time_window": {
            "en": "time: no observation falls in the window (the data run from {first} to {last}).",
            "fr": "time : aucune observation dans la fenêtre (les données vont de {first} à "
            "{last}).",
        },
    },
)


def _error(key: str, lang: Lang | None, /, **fields: object) -> VizError:
    return VizError(message(key, lang, **fields), key=key)


# ---------------------------------------------------------------- variables


@dataclass(frozen=True)
class Variables:
    """The variables a figure asked for, read once.

    Attributes
    ----------
    arrays
        The ``PanelArrays`` of all the variables (``panel.term_arrays``), in the order
        ``variable``, ``variables``, ``x``, ``y``.
    roles
        For each option given, the canonical names of its variables (``"L.x"`` for ``"L1.x"``).
    automatic
        Whether the call named no variable and they were chosen (see ``auto`` of
        :func:`resolve_variables`).
    """

    arrays: PanelArrays
    roles: Mapping[str, tuple[str, ...]]
    automatic: bool = False

    def names(self, role: str) -> tuple[str, ...]:
        """Return the names of the variables given as ``role``.

        Parameters
        ----------
        role
            ``"variable"``, ``"variables"``, ``"x"`` or ``"y"``.

        Returns
        -------
        tuple of str
            Canonical names, in the order given.
        """
        return self.roles[role]

    def values(self, role: str) -> FloatArray:
        """Return the values of the variables given as ``role``.

        Parameters
        ----------
        role
            ``"variable"``, ``"variables"``, ``"x"`` or ``"y"``.

        Returns
        -------
        numpy.ndarray
            ``(n_obs, k)`` ``float64``, rows sorted by unit then period, ``NaN`` where missing.
        """
        start = 0
        for name, names in self.roles.items():
            if name == role:
                block: FloatArray = self.arrays.values[:, start : start + len(names)]
                return block
            start += len(names)
        raise KeyError(role)


def _one_name(option: str, value: object, lang: Lang | None) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _error(
            "viz.option.variable_arg",
            lang,
            option=option,
            expected='the name of a variable or a Stata term ("D.x")',
            got=value,
        )
    return value


def _many_names(option: str, value: object, lang: Lang | None) -> tuple[str, ...]:
    if isinstance(value, str):
        return (_one_name(option, value, lang),)
    if not isinstance(value, Sequence) or not value:
        raise _error(
            "viz.option.variable_arg",
            lang,
            option=option,
            expected="a non-empty list of variable names",
            got=value,
        )
    return tuple(_one_name(option, item, lang) for item in value)


def resolve_variables(
    panel: ExtendedPanelLike,
    *,
    variable: str | None = None,
    variables: str | Sequence[str] | None = None,
    x: str | None = None,
    y: str | None = None,
    required: Sequence[str] = (),
    require_variation: bool = False,
    auto: Literal["variable", "variables"] | None = None,
    limit: int = AUTO_VARIABLES,
    lang: Lang | None = None,
) -> Variables:
    """Read the variables of a call: columns or Stata terms, sorted like the panel.

    A variable that is not in the panel, or is not numeric, raises the ``DataError`` of
    ``pyxtpanel`` (which proposes close names); a malformed term raises its
    ``SpecificationError``.

    Parameters
    ----------
    panel
        The declared panel.
    variable, variables, x, y
        The options of the group ``variables``: a name or a term (``"D.gdp"``, ``"L2.x"``), or a
        list of them for ``variables``.  ``None`` for an option the call does not give.
    required
        Options the figure cannot do without (for example ``("x", "y")``).
    require_variation
        Refuse a variable that is constant or never observed.
    auto
        What to do when the call names no variable: ``None`` refuses it; ``"variable"`` or
        ``"variables"`` chooses, from the numeric variables of the panel, the first one (or the
        first ``limit``) that changes over time within some unit, and gives it that role.  The
        choice follows the column order, reads the columns a few at a time, and warns when more
        variables could have been drawn.  A call that names any variable is never completed.
    limit
        With ``auto="variables"``: how many variables to choose (default :data:`AUTO_VARIABLES`).
    lang
        ``"en"`` or ``"fr"``: language of the errors (default: the global option).

    Returns
    -------
    Variables
        The arrays and the names of each option.

    Raises
    ------
    VizError
        If a required option is missing, no variable is given (and ``auto`` is ``None``, or the
        panel has no numeric variable or none that changes over time), an option is not a name,
        or (with ``require_variation``) a variable is constant.
    """
    given: dict[str, tuple[str, ...]] = {}
    if variable is not None:
        given["variable"] = (_one_name("variable", variable, lang),)
    if variables is not None:
        given["variables"] = _many_names("variables", variables, lang)
    if x is not None:
        given["x"] = (_one_name("x", x, lang),)
    if y is not None:
        given["y"] = (_one_name("y", y, lang),)
    automatic = False
    if not given and auto is not None:
        given[auto] = _choose_variables(panel, auto, limit, lang)
        automatic = True
    for option in required:
        if option not in given:
            raise _error("viz.option.required", lang, option=option)
    if not given:
        raise _error("viz.option.no_variable", lang, options="variable, variables, x, y")
    names = [name for role in given.values() for name in role]
    arrays = panel.term_arrays(names)
    if len(arrays.columns) != len(names):
        raise _error("viz.option.term_expands", lang, n=len(names), m=len(arrays.columns))
    if require_variation:
        _check_variation(arrays, lang)
    roles: dict[str, tuple[str, ...]] = {}
    start = 0
    for role, asked in given.items():  # the canonical names ("L1.x" is "L.x")
        roles[role] = tuple(arrays.columns[start : start + len(asked)])
        start += len(asked)
    return Variables(arrays=arrays, roles=roles, automatic=automatic)


def require_panel_data(panel: Any, kind: str, lang: Lang | None = None) -> Any:
    """Return ``panel`` if it is a ``pyxtpanel.PanelData``, else refuse it.

    A figure that shows the result of an analysis of ``pyxtpanel`` (``attrition``, ``xttrans``...)
    calls that method of the panel, which the extension protocol does not promise: a stand-in
    that satisfies ``ExtendedPanelLike`` is not enough.

    Parameters
    ----------
    panel
        What the call gave as the panel.
    kind
        Name of the figure, used in the error.
    lang
        ``"en"`` or ``"fr"``: language of the error.

    Returns
    -------
    pyxtpanel.PanelData
        The same object, typed for the analyses.

    Raises
    ------
    VizError
        If ``panel`` is not a ``PanelData``.
    """
    from pyxtpanel import PanelData

    if not isinstance(panel, PanelData):
        raise _error("viz.not_a_panel", lang, kind=kind, got=type(panel).__name__)
    return panel


def first_position(panel: ExtendedPanelLike) -> int:
    """Return the calendar position of the first period in which the panel has an observation.

    Parameters
    ----------
    panel
        The declared panel.

    Returns
    -------
    int
        ``0`` for a panel declared as it is; the position of the first observed period when the
        calendar starts earlier (a panel that was restricted).
    """
    index = panel.arrays([]).time_index  # the layout of the rows, without any column
    return int(np.min(index)) if index.size else 0


def _varies_in_time(column: FloatArray, offsets: IntArray) -> bool:
    """Whether some unit has two different observed values (``NaN`` is not a value)."""
    lows = np.fmin.reduceat(column, offsets[:-1])
    highs = np.fmax.reduceat(column, offsets[:-1])
    return bool(np.any(highs > lows))  # a comparison with NaN is False: a unit without data is out


def _choose_variables(
    panel: ExtendedPanelLike, role: str, limit: int, lang: Lang | None
) -> tuple[str, ...]:
    """Choose the variables to draw when the call names none (see ``auto``)."""
    names = panel.numeric_names
    if not names:
        raise _error("viz.option.no_numeric", lang)
    wanted = 1 if role == "variable" else max(1, limit)
    chosen: list[str] = []
    more = False
    step = max(wanted + 1, 4)  # a few columns at a time: a wide panel is not read whole
    for start in range(0, len(names), step):
        block = names[start : start + step]
        arrays = panel.arrays(list(block))
        for j, name in enumerate(block):
            if not _varies_in_time(arrays.values[:, j], arrays.offsets):
                continue
            if len(chosen) == wanted:
                more = True
                break
            chosen.append(name)
        if more:
            break
    if not chosen:
        raise _error("viz.option.no_varying", lang, n=len(names))
    if more:
        warnings.warn(
            message(
                "viz.option.auto_truncated",
                lang,
                names=", ".join(chosen),
                option=role,
            ),
            VizWarning,
            stacklevel=4,
        )
    return tuple(chosen)


def all_numeric_variables(
    panel: ExtendedPanelLike, limit: int = ALL_VARIABLES, lang: Lang | None = None
) -> tuple[str, ...]:
    """Return the numeric variables to examine when the call names none: the first ``limit``.

    A figure that looks at every variable (missing values, say) does not need them to change over
    time, unlike :func:`resolve_variables` with ``auto``.  The order is that of the columns; a
    warning says when there are more than ``limit``.

    Parameters
    ----------
    panel
        The declared panel.
    limit
        Most variables to return (default :data:`ALL_VARIABLES`).
    lang
        ``"en"`` or ``"fr"``: language of the error and the warning.

    Returns
    -------
    tuple of str
        The names.

    Raises
    ------
    VizError
        If the panel has no numeric variable besides its keys.
    """
    names = tuple(panel.numeric_names)
    if not names:
        raise _error("viz.option.no_numeric", lang)
    if len(names) > limit:
        warnings.warn(
            message("viz.option.all_truncated", lang, n=limit, total=len(names)),
            VizWarning,
            stacklevel=4,
        )
    return names[:limit]


def require_two_variables(variables: Variables, lang: Lang | None = None) -> tuple[str, ...]:
    """Return the names of the ``variables`` option, refusing fewer than two.

    Parameters
    ----------
    variables
        What :func:`resolve_variables` returned for a call with ``variables=``.
    lang
        ``"en"`` or ``"fr"``: language of the error.

    Returns
    -------
    tuple of str
        The names.

    Raises
    ------
    VizError
        If there are fewer than two variables.
    """
    names = variables.names("variables")
    if len(names) < 2:
        raise _error("viz.option.few_variables", lang, n=len(names))
    return names


def _check_variation(arrays: PanelArrays, lang: Lang | None) -> None:
    for j, name in enumerate(arrays.columns):
        column = arrays.values[:, j]
        observed = column[~np.isnan(column)]
        if observed.size == 0:
            raise _error("viz.option.variable_empty", lang, name=name)
        if np.min(observed) == np.max(observed):
            raise _error("viz.option.variable_constant", lang, name=name, value=observed[0])


# ---------------------------------------------------------------- by


@dataclass(frozen=True)
class Grouping:
    """The groups defined by the option ``by``.

    Attributes
    ----------
    name
        The column that defines the groups.
    labels
        The distinct values of the column, sorted (``labels[g]`` is the value of group ``g``).
    row_codes
        ``(n_obs,)`` group of each row of the arrays; ``-1`` where the column is missing.
    unit_codes
        ``(n_units,)`` group of each unit (``-1`` for a unit with no value), or ``None`` when the
        column varies within some unit and the figure accepted that.
    """

    name: str
    labels: tuple[Any, ...]
    row_codes: IntArray
    unit_codes: IntArray | None

    @property
    def n_groups(self) -> int:
        """Number of groups."""
        return len(self.labels)


def resolve_by(
    panel: ExtendedPanelLike,
    arrays: PanelArrays,
    by: str | None,
    *,
    constant_within_unit: bool = True,
    lang: Lang | None = None,
) -> Grouping | None:
    """Read the option ``by``: a column of any type that defines groups of units or of rows.

    Parameters
    ----------
    panel
        The declared panel.
    arrays
        The ``PanelArrays`` of the figure, read from this panel without ``where`` (the rows of
        the column are those of the arrays).
    by
        Name of a column or an index level (a region, a sector, a year, a number), or ``None``.
    constant_within_unit
        Refuse a column that takes several values within one unit (a unit belongs to one group).
        A figure that groups rows rather than units passes ``False``.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    Grouping or None
        The groups, or ``None`` when ``by`` is ``None``.

    Raises
    ------
    VizError
        If ``by`` is not a name, or varies within a unit when it must not.
    DataError
        If there is no such column (``pyxtpanel`` proposes close names).
    """
    if by is None:
        return None
    name = _one_name("by", by, lang)
    column = panel.sorted_column(name)
    if column.size != arrays.n_obs:
        raise ValueError("the arrays were not read from this panel, without a restriction")
    import pandas as pd

    try:
        codes, uniques = pd.factorize(column, sort=True)
    except TypeError:  # values that cannot be ordered together: keep the order of appearance
        codes, uniques = pd.factorize(column, sort=False)
    codes = codes.astype(np.int64)
    labels = tuple(uniques.tolist())
    unit_codes: IntArray | None = None
    if arrays.n_obs:
        starts = arrays.offsets[:-1]
        lowest = np.minimum.reduceat(np.where(codes >= 0, codes, codes.size + len(labels)), starts)
        highest = np.maximum.reduceat(codes, starts)
        varies = (highest >= 0) & (lowest != highest)
        if not varies.any():
            unit_codes = np.where(highest >= 0, highest, -1).astype(np.int64)
        elif constant_within_unit:
            unit = int(np.flatnonzero(varies)[0])
            raise _error(
                "viz.option.by_varies",
                lang,
                by=name,
                unit=arrays.unit_labels[unit],
                first=labels[int(lowest[unit])],
                second=labels[int(highest[unit])],
            )
    return Grouping(name=name, labels=labels, row_codes=codes, unit_codes=unit_codes)


# ---------------------------------------------------------------- units


@dataclass(frozen=True)
class UnitSelection:
    """The units a figure draws, and how they were chosen.

    The note under a figure ("12 units out of 565, seed 0") is built from these fields in the
    language of the figure, not stored as text.

    Attributes
    ----------
    codes
        Sorted codes (``0 .. n_units - 1``) of the units to draw.
    labels
        Their original labels, in the same order.
    highlight
        Codes of the units drawn in colour (at most ``MAX_HIGHLIGHT``, in the order given).
    n_total
        Number of units of the panel.
    seed
        Seed of the draw.
    strategy
        ``"all"``, ``"explicit"``, or one of ``STRATEGIES``.
    n_grey_highlight
        Units named in ``highlight`` beyond ``MAX_HIGHLIGHT``: drawn, but in grey.
    """

    codes: IntArray
    labels: np.ndarray
    highlight: IntArray
    n_total: int
    seed: int
    strategy: str
    n_grey_highlight: int = 0

    @property
    def n_shown(self) -> int:
        """Number of units drawn."""
        return int(self.codes.size)

    @property
    def is_partial(self) -> bool:
        """Whether some units of the panel are not drawn."""
        return self.n_shown < self.n_total

    def row_mask(self, unit_of_row: IntArray) -> BoolArray:
        """Return which rows belong to a unit that is drawn.

        Parameters
        ----------
        unit_of_row
            ``PanelArrays.unit_of_row``.

        Returns
        -------
        numpy.ndarray
            ``(n_obs,)`` boolean.
        """
        keep = np.zeros(self.n_total, dtype=bool)
        keep[self.codes] = True
        mask: BoolArray = keep[unit_of_row]
        return mask


def _as_list(value: object) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, (str, bytes)) or np.isscalar(value):
        return [value]
    return list(value)  # type: ignore[call-overload]


def _lookup(lookup: Mapping[Any, int], item: Any) -> int | None:
    try:
        return lookup.get(item)
    except TypeError:  # an unhashable label
        return None


def _codes_of(
    labels: np.ndarray,
    lookup: Mapping[Any, int],
    items: Sequence[Any],
    option: str,
    lang: Lang | None,
) -> list[int]:
    found = [_lookup(lookup, item) for item in items]
    codes = [code for code in found if code is not None]
    unknown = [item for item, code in zip(items, found, strict=True) if code is None]
    if unknown:
        raise _error(
            "viz.option.unit_unknown",
            lang,
            option=option,
            n=len(unknown),
            example=unknown[0],
            labels=", ".join(repr(v) for v in labels[:3].tolist()),
        )
    return codes


def _unit_scores(arrays: PanelArrays, values: FloatArray, strategy: str) -> FloatArray:
    """Score of each unit (higher is chosen first); ``NaN`` for a unit with no usable value."""
    unit = arrays.unit_of_row
    n = arrays.n_units
    valid = ~np.isnan(values)
    count = np.bincount(unit, weights=valid.astype(float), minlength=n)
    total = np.bincount(unit, weights=np.where(valid, values, 0.0), minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(count > 0, total / count, np.nan)
        if strategy == "most_varying":
            dev = np.where(valid, values - np.nan_to_num(mean)[unit], 0.0)
            spread = np.bincount(unit, weights=dev * dev, minlength=n)
            return np.where(count > 1, spread / (count - 1), np.nan)
    score: FloatArray = mean if strategy == "top" else -mean
    return score


def select_units(
    arrays: PanelArrays,
    *,
    units: str | Sequence[Any] | None = None,
    sample: int | None = None,
    seed: int = 0,
    highlight: Sequence[Any] | Any = (),
    default_sample: int | None = None,
    values: FloatArray | None = None,
    eligible: BoolArray | None = None,
    lang: Lang | None = None,
) -> UnitSelection:
    """Choose the units a figure draws (the options ``units``, ``sample``, ``seed``, ``highlight``).

    Without ``units``, a random sample of ``sample`` units (default ``default_sample``; all the
    units when that is ``None`` or larger than the panel).  The draw is
    ``numpy.random.default_rng(seed).choice(n_units, size, replace=False)``, sorted: it is frozen,
    because changing it would change the figure of every user.

    Parameters
    ----------
    arrays
        The ``PanelArrays`` of the figure (its unit labels and codes).
    units
        ``None`` for a sample; a list of unit labels to draw exactly those; or one of
        ``"random"``, ``"top"`` and ``"bottom"`` (units with the highest and lowest mean of
        ``values``) and ``"most_varying"`` (the largest variance within the unit).
    sample
        Number of units to draw (a positive integer), or ``None`` for ``default_sample``.
    seed
        Seed of the random draw.
    highlight
        Labels of units to draw in colour; they are always drawn, even if the sample missed them
        (so more than ``sample`` units may be drawn).  Beyond ``MAX_HIGHLIGHT`` they are grey,
        with a warning.
    default_sample
        The figure's default number of units.
    values
        ``(n_obs,)`` values of the main variable, needed to rank the units for ``"top"``,
        ``"bottom"`` and ``"most_varying"``.
    eligible
        ``(n_units,)`` boolean: the units a sample or a strategy may pick (for a figure that can
        only draw some of the units, such as those with an event).  ``None`` (default): every
        unit.  A unit named in ``units`` or ``highlight`` is kept whether eligible or not.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    UnitSelection
        The units drawn, the ones highlighted and how they were chosen.

    Raises
    ------
    VizError
        If a label is not a unit of the panel, ``units`` is neither a list nor a strategy,
        ``units`` is a list and ``sample`` is given too, or ``sample`` or ``seed`` is invalid.
    """
    n = arrays.n_units
    labels = arrays.unit_labels
    lookup = {label: code for code, label in enumerate(labels.tolist())}
    if sample is not None and (
        isinstance(sample, bool) or not isinstance(sample, (int, np.integer)) or sample < 1
    ):
        raise _error("viz.option.sample", lang, sample=sample)
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise _error("viz.option.seed", lang, seed=seed)

    named = _codes_of(labels, lookup, _as_list(highlight), "highlight", lang)
    colour = list(dict.fromkeys(named))[:MAX_HIGHLIGHT]
    grey = len(dict.fromkeys(named)) - len(colour)
    if grey:
        warnings.warn(
            message(
                "viz.option.highlight_limit",
                lang,
                n=len(colour) + grey,
                limit=MAX_HIGHLIGHT,
            ),
            VizWarning,
            stacklevel=3,
        )

    if units is None or isinstance(units, str):
        strategy = "random" if units is None else units
        if strategy not in STRATEGIES:
            raise _error(
                "viz.option.units_strategy", lang, units=units, allowed=", ".join(STRATEGIES)
            )
        if strategy != "random" and values is None:
            raise _error("viz.option.units_need_variable", lang, units=units)
        size = sample if sample is not None else default_sample
        pool = np.arange(n) if eligible is None else np.flatnonzero(eligible)
        if size is None or size >= pool.size:
            chosen, used = pool.tolist(), "all"
        elif strategy == "random":
            draw = np.random.default_rng(seed).choice(pool.size, size=size, replace=False)
            chosen, used = sorted(int(pool[c]) for c in draw), "random"
        else:
            assert values is not None
            score = _unit_scores(arrays, values, strategy)[pool]
            order = np.argsort(np.where(np.isnan(score), np.inf, -score), kind="stable")
            chosen, used = sorted(int(pool[c]) for c in order[:size]), strategy
    else:
        if sample is not None:
            raise _error(
                "viz.option.units_and_sample", lang, n_units=len(_as_list(units)), sample=sample
            )
        chosen = _codes_of(labels, lookup, _as_list(units), "units", lang)
        used = "explicit"

    codes = np.array(sorted({*chosen, *named}), dtype=np.int64)
    return UnitSelection(
        codes=codes,
        labels=labels[codes],
        highlight=np.array(colour, dtype=np.int64),
        n_total=n,
        seed=int(seed),
        strategy=used,
        n_grey_highlight=grey,
    )


# ---------------------------------------------------------------- time


@dataclass(frozen=True)
class TimeWindow:
    """The part of the calendar a figure draws.

    Attributes
    ----------
    start, stop
        First and last calendar positions kept (inclusive); the whole span when ``time`` is
        ``None``.
    mask
        ``(n_obs,)`` boolean: the rows of the arrays that fall in the window.
    is_restricted
        Whether ``time`` restricted the calendar at all.
    """

    start: int
    stop: int
    mask: BoolArray
    is_restricted: bool


def _as_calendar_values(calendar: Any, items: Sequence[Any], lang: Lang | None) -> Any:
    """Convert what the user wrote to values of the type of the declared time variable."""
    import pandas as pd

    kind = calendar.kind
    if kind in ("integer", "stata"):
        good = all(
            isinstance(v, (int, np.integer))
            and not isinstance(v, bool)
            or isinstance(v, (float, np.floating))
            and float(v).is_integer()
            for v in items
        )
        if not good:
            raise _error(
                "viz.option.time_type", lang, got=items[0], kind=kind, expected="whole numbers"
            )
        return np.asarray([int(v) for v in items], dtype=np.int64)
    try:
        if kind == "datetime":
            # a string is read as a period ("2005Q2", "2005-03") and starts on its first day
            stamps = [
                pd.Period(v).start_time if isinstance(v, str) else pd.Timestamp(v) for v in items
            ]
            return pd.DatetimeIndex(stamps)
        return pd.Series([pd.Period(v) for v in items])  # a string or a Period, any frequency
    except (ValueError, TypeError):
        raise _error(
            "viz.option.time_type",
            lang,
            got=items[0],
            kind=kind,
            expected="dates (a string such as '2005', '2005Q2' or '2005-03', or a date)",
        ) from None


def resolve_time(
    panel: ExtendedPanelLike,
    arrays: PanelArrays,
    time: Any = None,
    *,
    lang: Lang | None = None,
) -> TimeWindow:
    """Resolve the option ``time`` into a window on the calendar of the panel.

    Parameters
    ----------
    panel
        The declared panel (its calendar).
    arrays
        The ``PanelArrays`` of the figure (the position of each row).
    time
        ``None`` for the whole span; a ``(start, end)`` tuple, either end ``None`` for open, in
        the type of the time variable (whole numbers, or dates, as a string such as ``"2005"``,
        ``"2005Q2"`` or ``"2005-03"`` too); or a list (not a tuple) of periods to keep.
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    TimeWindow
        The first and last positions and the rows kept.

    Raises
    ------
    VizError
        If ``time`` has another form, the types do not match the calendar, the window starts
        after it ends or contains no observation.
    TimeAxisError
        If a period is not on the calendar grid (a step ``delta`` larger than 1).
    """
    calendar = panel.calendar
    index = arrays.time_index
    last_position = calendar.n_steps - 1
    if time is None:
        return TimeWindow(0, last_position, np.ones(index.size, dtype=bool), False)
    is_pair = isinstance(time, tuple) and len(time) == 2
    if not is_pair and not isinstance(time, (list, np.ndarray)):  # a tuple must be a pair
        raise _error("viz.option.time_form", lang, got=time)
    if is_pair:
        low, high = time
        start = 0 if low is None else int(_positions(calendar, [low], lang)[0])
        stop = last_position if high is None else int(_positions(calendar, [high], lang)[0])
        if start > stop:
            raise _error("viz.option.time_order", lang, start=low, end=high)
        mask = (index >= start) & (index <= stop)
    else:
        listed = list(time)
        if not listed:
            raise _error("viz.option.time_form", lang, got=time)
        positions = _positions(calendar, listed, lang)
        start, stop = int(np.min(positions)), int(np.max(positions))
        mask = np.isin(index, positions)
    if not mask.any():
        first = calendar.labels([int(np.min(index))])[0] if index.size else "-"
        last = calendar.labels([int(np.max(index))])[0] if index.size else "-"
        raise _error("viz.option.time_window", lang, first=first, last=last)
    return TimeWindow(max(start, 0), min(stop, last_position), mask, True)


def period_mean(
    positions: IntArray, values: FloatArray, mask: np.ndarray | None = None
) -> tuple[IntArray, FloatArray]:
    """Mean of the observed values in each observed period.

    Parameters
    ----------
    positions
        Calendar position of each row.
    values
        The variable on each row (``NaN`` where missing: not counted).
    mask
        Rows to use (default: all).

    Returns
    -------
    tuple
        The periods (sorted positions) and the mean in each (``NaN`` if none was observed).
    """
    if mask is not None:
        positions, values = positions[mask], values[mask]
    periods, code = np.unique(positions, return_inverse=True)
    seen = ~np.isnan(values)
    total = np.bincount(code, weights=np.where(seen, values, 0.0), minlength=periods.size)
    count = np.bincount(code, weights=seen.astype(float), minlength=periods.size)
    with np.errstate(invalid="ignore", divide="ignore"):
        return periods, np.where(count > 0, total / count, np.nan)


def _positions(calendar: Any, items: Sequence[Any], lang: Lang | None) -> IntArray:
    values = _as_calendar_values(calendar, items, lang)
    positions: IntArray = calendar.positions_of(values)
    return positions

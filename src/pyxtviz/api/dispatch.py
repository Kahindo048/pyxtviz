"""``plot``, ``list_kinds`` and ``kind_info``: how a figure is found and called (layer 6).

``plot(panel, "spaghetti", variable="gdp")`` and ``pyxtviz.spaghetti(panel, "gdp")`` reach the same
function, so a badly formed call gets the same message either way.  Nothing here imports
matplotlib: the figures import it when they draw.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import Lang

from pyxtviz.kinds._spec import VizSpec, kind_names, kind_spec, load_kind

if TYPE_CHECKING:
    import pandas as pd
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

__all__ = ["kind_info", "list_kinds", "plot"]


def plot(panel: Any, kind: str, **options: Any) -> Axes | Figure:
    """Draw the figure ``kind`` of a declared panel.

    Parameters
    ----------
    panel
        The declared panel (``pyxtpanel.xtset``).
    kind
        Name of the figure (see :func:`list_kinds`).
    **options
        Options of the figure: its variables and the groups of common options it accepts
        (``units``, ``sample``, ``seed``, ``highlight``, ``time``, ``ax``, ``figsize``, ``lang``,
        ``theme``, ``palette``, ``title``, ``legend``).

    Returns
    -------
    matplotlib.axes.Axes or matplotlib.figure.Figure
        What the figure draws on: the ``Axes`` of a figure of level ``"axes"``, the ``Figure`` of
        a figure that composes several panels.

    Raises
    ------
    VizError
        If the figure does not exist (the message lists them all), if ``panel`` is not a declared
        panel, or if the call lacks an argument of the figure or gives one it does not accept (the
        message lists the arguments of the figure).
    """
    lang = options.get("lang")
    language: Lang | None = "en" if lang == "en" else "fr" if lang == "fr" else None
    draw = load_kind(kind if isinstance(kind, str) else repr(kind), language)
    result: Axes | Figure = draw(panel, **options)
    return result


def list_kinds(
    family: str | None = None, *, detail: bool = False, lang: Lang | None = None
) -> list[str] | pd.DataFrame:
    """List the figures, optionally only those of one family.

    Without ``detail`` nothing is imported: the folders are listed.  With ``detail=True`` the
    figures listed are imported (matplotlib is not) and described.

    Parameters
    ----------
    family
        ``"structure"``, ``"distribution"``, ``"relations"``, ``"dynamics"``, ``"heterogeneity"``,
        ``"events"`` or ``"diagnostics"``; ``None`` for all.
    detail
        Return a table (one row per figure: family, level, wave, question, summary, Stata
        command) instead of the names.
    lang
        ``"en"`` or ``"fr"``: language of the ``question`` column (default: the global option of
        ``pyxtpanel``).

    Returns
    -------
    list of str or pandas.DataFrame
        The names, sorted; or the table, indexed by name.

    Raises
    ------
    VizError
        If ``family`` is not one of the families.
    """
    names = kind_names(family)
    if not detail:
        return names
    import pandas as pd
    from pyxtpanel import get_options

    language = lang if lang in ("en", "fr") else get_options().lang
    rows = []
    for name in names:
        spec = kind_spec(name)  # imports that figure only
        rows.append(
            {
                "name": name,
                "family": spec.family,
                "level": spec.level,
                "wave": spec.wave,
                "question": spec.question[language],
                "summary": spec.summary,
                "stata": spec.stata,
            }
        )
    columns = ["family", "level", "wave", "question", "summary", "stata"]
    return pd.DataFrame(rows, columns=["name", *columns]).set_index("name")


def kind_info(kind: str) -> VizSpec:
    """Return what the figure ``kind`` declares (its ``VizSpec``).

    Parameters
    ----------
    kind
        Name of the figure.

    Returns
    -------
    VizSpec
        Family, level, question, wave, option groups, default sample, scaling, the functions of
        ``pyxtpanel`` it relies on, its Stata command and its old argument names.

    Raises
    ------
    VizError
        If there is no such figure.
    """
    return kind_spec(kind)

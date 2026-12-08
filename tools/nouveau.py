"""Create a new figure: its module, its computation and its tests, changing no existing file.

    python -m tools.nouveau graphique NOM --famille FAMILLE [--niveau axes|figure]
                            [--sans-interactive] [--racine DIR]

It writes four new files, and two more for the interactive version (and the ``__init__.py`` of a
family folder that does not exist yet):

* ``src/pyxtviz/kinds/<famille>/<nom>.py``: the figure (``VizSpec`` with its gallery example, and
  the drawing function), already registered and working: it draws the mean of a variable by
  period, which is the part to replace;
* ``src/pyxtviz/data/<dossier>/<nom>.py``: its computation ``pyxtviz.data.<nom>`` (a frozen
  result with ``to_frame()``);
* ``tests/unit/test_data_<nom>.py``: the computation against pandas;
* ``tests/structure/test_figure_<nom>.py``: what is drawn;
* ``src/pyxtviz/interactive/<famille>/<nom>.py`` and ``tests/structure/test_interactive_<nom>.py``:
  its plotly version (the same arguments, ``width`` and ``height`` for ``figsize``) and what it
  draws.  ``--sans-interactive`` leaves them out, but a figure without an interactive version
  breaks the contract of the engine until it is written.

The generated files pass ``ruff``, ``mypy`` and ``pytest`` as they are, so a new figure starts
green.  What stays to do by hand (printed at the end): the question and the summary of the
figure, the catalogue line, the point of the plan, the drawing itself and its tests, the picture
(``python -m tools.galerie``).  The generator refuses a name that is taken, reserved or not in
``snake_case``, an unknown family, and never overwrites a file.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- the templates

DATA_TEMPLATE = '''"""``pyxtviz.data.@NAME@``: TODO what this figure computes, in one sentence.

TODO say how the numbers are defined (a formula, a reference, the function of ``pyxtpanel`` the
computation relies on).  This starting point computes the mean of a variable in each period: replace
it with the computation of the figure.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, FloatArray, IntArray, Lang

from pyxtviz.data._common import period_mean, resolve_time, resolve_variables
from pyxtviz.data._results import Result

if TYPE_CHECKING:
    import pandas as pd

__all__ = ["@CLASS@Data", "@NAME@"]


@dataclass(frozen=True)
class @CLASS@Data(Result):
    """What ``@NAME@`` draws.

    Attributes
    ----------
    variable
        Name of the variable (canonical, ``"D.x"`` for a term).
    automatic
        Whether the call named no variable and this one was chosen.
    positions
        Calendar position of each period.
    values
        The mean of the variable in each period.
    """

    variable: str
    automatic: bool
    positions: IntArray
    values: FloatArray

    def to_frame(self) -> pd.DataFrame:
        """Return the numbers behind the figure.

        Returns
        -------
        pandas.DataFrame
            One row per period: ``position`` and the variable.
        """
        import pandas as pd

        return pd.DataFrame({"position": self.positions, self.variable: self.values})


def @NAME@(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    lang: Lang | None = None,
) -> @CLASS@Data:
    """Compute what the figure ``@NAME@`` draws.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        A column or a Stata-style term; when ``None`` the first numeric variable that changes over
        time is used.
    time
        The part of the calendar to use (see :func:`pyxtviz.data._common.resolve_time`).
    lang
        ``"en"`` or ``"fr"``: language of the errors.

    Returns
    -------
    @CLASS@Data
        The numbers behind the figure.

    Raises
    ------
    VizError
        If an option is invalid (the message names it).
    DataError
        If the variable is not in the panel or is not numeric.
    """
    found = resolve_variables(panel, variable=variable, auto="variable", lang=lang)
    arrays = found.arrays
    window = resolve_time(panel, arrays, time, lang=lang)
    positions, means = period_mean(arrays.time_index, arrays.values[:, 0], window.mask)
    return @CLASS@Data(
        variable=found.names("variable")[0],
        automatic=found.automatic,
        positions=positions,
        values=means,
    )
'''

KIND_AXES_BODY = """        assert canvas.ax is not None
        ax = canvas.ax
"""
KIND_FIGURE_BODY = """        ax = canvas.fig.subplots()
"""

KIND_TEMPLATE = '''"""``@NAME@``: TODO the question this figure answers, in one sentence.

TODO say what the figure shows and how to read it.  This starting point draws the mean of a
variable by period: replace the drawing with the figure's own.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import @TYPING_IMPORT@

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.@FOLDER@.@NAME@ import @NAME@ as compute
from pyxtviz.draw.time_axis import format_time_axis, time_values
from pyxtviz.kinds._spec import GalleryExample, VizSpec, register_kind
from pyxtviz.style.canvas import open_canvas

if TYPE_CHECKING:
    from matplotlib.@RETURN_MODULE@ import @RETURN_TYPE@

SPEC = VizSpec(
    family="@FAMILY@",
    level="@LEVEL@",
    question={
        "en": "TODO: write the question this figure answers?",
        "fr": "TODO : écrire la question à laquelle cette figure répond ?",
    },
    summary="TODO: one line, in English, on what the figure shows.",
    wave=1,
    gallery=(
        GalleryExample(
            "@NAME@",
            "TODO: what this picture shows (the mean of growth by year, for now).",
            ("growth",),
        ),
    ),
    options=("variables", "time", "style"),
)


@register_kind("@NAME@", SPEC)
def @NAME@(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
@ARGUMENTS@    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> @RETURN_TYPE@:
    """TODO: one line on what the figure draws.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
@ARGUMENT_DOCS@    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        ``None`` to leave the legend as drawn, ``True`` to add one, ``False`` to remove it.

    Returns
    -------
    matplotlib.@RETURN_MODULE@.@RETURN_TYPE@
        @RETURN_DOC@
    """
    with open_canvas(
        "@NAME@",
        level="@LEVEL@",
@OPEN_ARGUMENTS@        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as canvas:
        data = compute(panel, variable, time=time, lang=canvas.lang)
@BODY@        ax.plot(time_values(panel.calendar, data.positions), data.values, color=canvas.colors[0])
        ax.set_xlabel(panel.time_name)
        ax.set_ylabel(data.variable)
        format_time_axis(ax, panel.calendar)
        return @RETURN_VALUE@


__all__ = ["@NAME@"]
'''

UNIT_TEST_TEMPLATE = '''"""The computation behind the figure ``@NAME@``, compared with what pandas says."""

from __future__ import annotations

import numpy as np
import pytest

from _panels import unbalanced_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = unbalanced_panel()


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.@NAME@(PANEL, "x").variable == "x"
    assert "@NAME@" in data.computation_names()


def test_the_numbers_are_those_that_pandas_computes() -> None:
    result = data.@NAME@(PANEL, "x")
    expected = PANEL.frame.groupby("t")["x"].mean()
    np.testing.assert_allclose(result.values, expected.to_numpy())
    assert result.positions.tolist() == list(range(len(expected)))


def test_the_time_window_keeps_only_those_periods() -> None:
    result = data.@NAME@(PANEL, "x", time=(2003, 2005))
    assert result.positions.tolist() == [3, 4, 5]


def test_without_a_variable_the_first_one_that_changes_over_time_is_chosen() -> None:
    with pytest.warns(Warning, match="chosen among"):
        result = data.@NAME@(PANEL)
    assert result.variable == "x" and result.automatic


def test_the_result_is_frozen_and_tabulated() -> None:
    result = data.@NAME@(PANEL, "x")
    with pytest.raises(AttributeError):
        result.variable = "y"  # type: ignore[misc]
    assert list(result.to_frame().columns) == ["position", "x"]


def test_a_bad_option_is_named_in_the_error() -> None:
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.@NAME@(PANEL, "x", time=(1990, 1991))
'''

STRUCTURE_TEST_TEMPLATE = '''"""The figure ``@NAME@``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from _panels import unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = unbalanced_panel()


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("@NAME@")
    assert (spec.family, spec.level) == ("@FAMILY@", "@LEVEL@")
    assert "@NAME@" in xv.list_kinds("@FAMILY@")
    assert spec.gallery and spec.gallery[0].slug == "@NAME@"


def test_what_is_drawn_is_what_is_computed() -> None:
    result = xv.@NAME@(PANEL, "x")
    ax = result@AXES_OF_RESULT@
    (line,) = ax.lines
    np.testing.assert_allclose(line.get_ydata(), xv.data.@NAME@(PANEL, "x").values)
    assert ax.get_xlabel() == "t" and ax.get_ylabel() == "x"


def test_the_theme_the_palette_and_the_title_are_applied() -> None:
    result = xv.@NAME@(PANEL, "x", theme="dark", palette="okabe_ito", title="A title")
    ax = result@AXES_OF_RESULT@
    assert matplotlib.colors.to_hex(ax.lines[0].get_color()) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_the_french_version_runs_and_a_bad_call_is_refused() -> None:
    assert xv.@NAME@(PANEL, "x", lang="fr") is not None
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.@NAME@(PANEL, "x", colour="red")  # type: ignore[call-arg]


def test_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    before = dict(matplotlib.rcParams)
    xv.@NAME@(PANEL, "x", theme="slides")
    assert dict(matplotlib.rcParams) == before
'''

INTERACTIVE_TEMPLATE = '''"""``@NAME@``, interactive: TODO the question this figure answers, in one sentence (plotly).

The plotly version of :func:`pyxtviz.@NAME@`: the same computation (``pyxtviz.data.@NAME@``), the
same arguments (``width`` and ``height`` in pixels instead of ``figsize``; there is no ``ax``).
TODO say what the screen adds.  This starting point draws the mean of a variable by period: replace
the drawing with the figure's own.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyxtpanel.extend import ExtendedPanelLike, Lang

from pyxtviz.data.@FOLDER@.@NAME@ import @NAME@ as compute
from pyxtviz.draw.time_axis import time_values
from pyxtviz.interactive._canvas import HOVER, open_scene
from pyxtviz.interactive._spec import register_interactive

if TYPE_CHECKING:
    import plotly.graph_objects as go


@register_interactive("@NAME@")
def @NAME@(
    panel: ExtendedPanelLike,
    variable: str | None = None,
    *,
    time: Any = None,
    width: int | None = None,
    height: int | None = None,
    lang: Lang | None = None,
    theme: Any = None,
    palette: Any = None,
    title: str | None = None,
    legend: bool | None = None,
) -> go.Figure:
    """TODO: one line on what the figure draws.

    Parameters
    ----------
    panel
        The declared panel.
    variable
        Column or Stata-style term (``"D.x"``); when omitted, the first numeric variable that
        changes over time.
    time
        Part of the calendar to use: ``(start, end)``, either end ``None``, or a list of periods.
    width, height
        Size in pixels (default: the size of the theme).
    lang
        ``"en"`` or ``"fr"`` (default: the global option).
    theme
        Name of a theme or a ``Theme`` (default: the current theme).
    palette
        Name of a palette, a list of colours or a ``Palette``.
    title
        ``None`` for no title, a text, or ``""``.
    legend
        ``None`` to leave the legend as drawn, ``True`` to add one, ``False`` to remove it.

    Returns
    -------
    plotly.graph_objects.Figure
        The figure; show it with ``fig.show()`` or save it with ``fig.write_html(path)``.
    """
    with open_scene(
        width=width,
        height=height,
        lang=lang,
        title=title,
        legend=legend,
        theme=theme,
        palette=palette,
    ) as scene:
        data = compute(panel, variable, time=time, lang=scene.lang)
        scene.fig.add_scatter(
            x=time_values(panel.calendar, data.positions),
            y=data.values,
            mode="lines",
            name=data.variable,
            line={"color": scene.colors[0]},
            hovertemplate=HOVER,
        )
        scene.fig.update_xaxes(title_text=panel.time_name)
        scene.fig.update_yaxes(title_text=data.variable)
        return scene.fig


__all__ = ["@NAME@"]
'''

INTERACTIVE_TEST_TEMPLATE = '''"""The interactive figure ``@NAME@``: what is drawn, compared with the computation."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
from _panels import unbalanced_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = unbalanced_panel()


def test_the_figure_has_an_interactive_version_in_its_family() -> None:
    assert "@NAME@" in xv.interactive.list_kinds("@FAMILY@")


def test_what_is_drawn_is_what_is_computed() -> None:
    fig = xv.interactive.@NAME@(PANEL, "x")
    (trace,) = fig.data
    np.testing.assert_allclose(
        np.asarray(trace.y, dtype=float), xv.data.@NAME@(PANEL, "x").values
    )
    assert fig.layout.xaxis.title.text == "t" and fig.layout.yaxis.title.text == "x"


def test_it_draws_the_same_numbers_as_the_matplotlib_figure() -> None:
    fig = xv.interactive.@NAME@(PANEL, "x")
    drawn = xv.@NAME@(PANEL, "x")@AXES_OF_RESULT@
    (line,) = drawn.lines
    np.testing.assert_allclose(np.asarray(fig.data[0].y, dtype=float), line.get_ydata())


def test_the_theme_the_palette_the_title_and_the_size_are_applied() -> None:
    fig = xv.interactive.@NAME@(
        PANEL, "x", theme="dark", palette="okabe_ito", title="A title", width=700, height=400
    )
    assert fig.data[0].line.color == "#e69f00"
    assert fig.layout.paper_bgcolor == get_theme("dark").background
    assert fig.layout.title.text == "A title"
    assert (fig.layout.width, fig.layout.height) == (700, 400)


def test_the_french_version_runs_and_a_bad_call_is_refused() -> None:
    assert xv.interactive.@NAME@(PANEL, "x", lang="fr").layout.separators == ", "
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.interactive.@NAME@(PANEL, "x", ax=None)
'''


# ---------------------------------------------------------------- the generator


@dataclass(frozen=True)
class Plan:
    """What the generator will write."""

    name: str
    family: str
    level: str
    files: dict[Path, str]
    created_folders: tuple[Path, ...]


def camel(name: str) -> str:
    """Return ``snake_case`` as ``CamelCase`` (``entry_exit`` becomes ``EntryExit``)."""
    return "".join(part.capitalize() for part in name.split("_"))


def problems(name: str, family: str, level: str, root: Path) -> list[str]:
    """Return what prevents the creation of the figure ``name`` (empty when it can be created)."""
    from pyxtviz import data
    from pyxtviz.kinds import _spec

    found = []
    if not _spec._NAME.fullmatch(name):
        found.append(f"le nom {name!r} doit être en snake_case (lettres minuscules et chiffres)")
    if name in _spec.RESERVED_NAMES or name in dir(data) and name not in data.computation_names():
        found.append(f"le nom {name!r} est réservé (pyxtviz.{name} n'est pas une figure)")
    if name in _spec.kind_names() or name in data.computation_names():
        found.append(f"la figure {name!r} existe déjà")
    if name in _spec.FAMILIES or name in data._FOLDERS.values():
        found.append(f"le nom {name!r} est celui d'une famille ou d'un dossier de calcul")
    if family not in _spec.FAMILIES:
        found.append(f"famille inconnue {family!r} ; familles : {', '.join(_spec.FAMILIES)}")
    if level not in ("axes", "figure"):
        found.append(f"niveau inconnu {level!r} ; niveaux : axes, figure")
    return found


def plan(
    name: str, family: str, level: str, root: Path = ROOT, *, interactive: bool = True
) -> Plan:
    """Return the files to write for a new figure (nothing is written).

    Parameters
    ----------
    name
        Name of the figure (``snake_case``).
    family
        Family of the figure (a folder of ``kinds/``).
    level
        ``"axes"`` or ``"figure"``.
    root
        Root of the project (default: this one).
    interactive
        Also write the interactive (plotly) version of the figure and its test (default).  A figure
        without one fails the contract of the interactive engine until it is written by hand.

    Returns
    -------
    Plan
        The files and the family folders that do not exist yet.

    Raises
    ------
    ValueError
        If the figure cannot be created, or a file to write already exists.
    """
    from pyxtviz import data

    found = problems(name, family, level, root)
    if found:
        raise ValueError("; ".join(found))
    folder = data._FOLDERS.get(family, family)
    values = {
        "@NAME@": name,
        "@CLASS@": camel(name),
        "@FAMILY@": family,
        "@FOLDER@": folder,
        "@LEVEL@": level,
    }
    if level == "axes":
        values.update(
            {
                "@RETURN_TYPE@": "Axes",
                "@RETURN_MODULE@": "axes",
                "@RETURN_DOC@": "The axes the figure is drawn on.",
                "@RETURN_VALUE@": "ax",
                "@TYPING_IMPORT@": "TYPE_CHECKING, Any",
                "@BODY@": KIND_AXES_BODY,
                "@AXES_OF_RESULT@": "",
                "@ARGUMENTS@": "    ax: Axes | None = None,\n    figsize: Sequence[float] | None = None,\n",
                "@ARGUMENT_DOCS@": "    ax\n        Axes to draw on instead of a new figure.\n"
                "    figsize\n        ``(width, height)`` in inches of the new figure (not with ``ax``).\n",
                "@OPEN_ARGUMENTS@": "        ax=ax,\n        figsize=figsize,\n",
            }
        )
    else:
        values.update(
            {
                "@RETURN_TYPE@": "Figure",
                "@RETURN_MODULE@": "figure",
                "@RETURN_DOC@": "The figure; save it with :func:`pyxtviz.save_figure`.",
                "@RETURN_VALUE@": 'cast("Figure", canvas.fig)',
                "@TYPING_IMPORT@": "TYPE_CHECKING, Any, cast",
                "@BODY@": KIND_FIGURE_BODY,
                "@AXES_OF_RESULT@": ".axes[0]",
                "@ARGUMENTS@": "    figsize: Sequence[float] | None = None,\n",
                "@ARGUMENT_DOCS@": "    figsize\n        ``(width, height)`` in inches (default: the size of the theme).\n",
                "@OPEN_ARGUMENTS@": "        figsize=figsize,\n",
            }
        )

    def fill(template: str) -> str:
        # the longest keys first, so that "@RETURN_TYPE@" never half-matches another key
        for key in sorted(values, key=len, reverse=True):
            template = template.replace(key, values[key])
        return template

    src = root / "src" / "pyxtviz"
    files = {
        src / "kinds" / family / f"{name}.py": fill(KIND_TEMPLATE),
        src / "data" / folder / f"{name}.py": fill(DATA_TEMPLATE),
        root / "tests" / "unit" / f"test_data_{name}.py": fill(UNIT_TEST_TEMPLATE),
        root / "tests" / "structure" / f"test_figure_{name}.py": fill(STRUCTURE_TEST_TEMPLATE),
    }
    if interactive:
        files[src / "interactive" / family / f"{name}.py"] = fill(INTERACTIVE_TEMPLATE)
        files[root / "tests" / "structure" / f"test_interactive_{name}.py"] = fill(
            INTERACTIVE_TEST_TEMPLATE
        )
    taken = [str(path) for path in files if path.exists()]
    if taken:
        raise ValueError("fichier déjà présent, rien n'est écrit : " + ", ".join(taken))
    folders = {
        src / "kinds" / family: "",
        src / "data" / folder: '"""Computation of the figures of this family (no matplotlib)."""\n',
    }
    if interactive:
        folders[src / "interactive" / family] = (
            f'"""Interactive figures of the family ``{family}``."""\n'
        )
    created = tuple(path for path in folders if not (path / "__init__.py").exists())
    files.update({path / "__init__.py": folders[path] for path in created})
    return Plan(name, family, level, files, created)


def write(made: Plan) -> list[Path]:
    """Write the files of a plan and return them.

    Parameters
    ----------
    made
        The result of :func:`plan`.

    Returns
    -------
    list of pathlib.Path
        The files written.
    """
    for path, text in made.files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    return list(made.files)


def reminders(name: str, family: str, interactive: bool = True) -> list[str]:
    """Return what stays to do by hand after the generation."""
    lines = [
        f"1. Écrire la question, le résumé et la docstring de `kinds/{family}/{name}.py` (cherchez TODO).",
        "2. Remplacer le calcul et le dessin de départ (moyenne par période) par ceux de la figure.",
        f"3. Ajouter la ligne `{name}` à interne/CATALOGUE.md et un point à interne/PLAN.md (documents internes, non publiés).",
        "4. Compléter les deux tests générés (calcul comparé à un résultat indépendant, structure).",
    ]
    if interactive:
        lines.append(
            f"5. Écrire le dessin plotly de `interactive/{family}/{name}.py` (cherchez TODO) et "
            f"compléter `tests/structure/test_interactive_{name}.py` : mêmes nombres que le calcul."
        )
    else:
        lines.append(
            "5. Écrire à la main la version interactive : sans elle `xv.interactive.list_kinds()` "
            "n'égale plus `xv.list_kinds()` et le contrat du moteur échoue."
        )
    lines += [
        "6. Redessiner la galerie : python -m tools.galerie",
        "7. python -m tools.avancement --write, puis la liste de contrôles de CLAUDE.md.",
    ]
    return lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.nouveau", description=__doc__.split("\n")[0]
    )
    sub = parser.add_subparsers(dest="commande", required=True)
    one = sub.add_parser("graphique", help="créer une figure")
    one.add_argument("nom", help="nom de la figure, en snake_case")
    one.add_argument("--famille", required=True, help="dossier de kinds/ (structure, dynamics...)")
    one.add_argument("--niveau", default="axes", choices=("axes", "figure"))
    one.add_argument(
        "--sans-interactive",
        action="store_true",
        help="ne pas écrire la version interactive (plotly) ni son test",
    )
    one.add_argument("--racine", type=Path, default=ROOT, help="racine du projet (tests)")
    args = parser.parse_args(argv)
    try:
        made = plan(
            args.nom, args.famille, args.niveau, args.racine, interactive=not args.sans_interactive
        )
    except ValueError as error:
        print(f"erreur : {error}", file=sys.stderr)
        return 1
    for path in write(made):
        print("écrit", path)
    print()
    print("Reste à faire à la main :")
    for line in reminders(args.nom, args.famille, not args.sans_interactive):
        print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

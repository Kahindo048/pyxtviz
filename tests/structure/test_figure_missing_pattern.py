"""The figure ``missing_pattern``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.08, seed=3)
VARIABLES = ["growth", "income", "wage", "trade"]


def axes_of(fig: Figure):  # type: ignore[no-untyped-def]
    drawn = [ax for ax in fig.axes if ax.axison]
    top, matrix, marginal = drawn[0], drawn[1], drawn[2]
    return top, matrix, marginal


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("missing_pattern")
    assert (spec.family, spec.level, spec.wave) == ("structure", "figure", 2)
    assert "missing_pattern" in xv.list_kinds("structure") and spec.gallery


def test_the_bars_are_the_counts_of_the_patterns_in_order() -> None:
    fig = xv.missing_pattern(PANEL, VARIABLES)
    result = data.missing_pattern(PANEL, VARIABLES)
    top, _, _ = axes_of(fig)
    (container,) = [c for c in top.containers if isinstance(c, BarContainer)]
    assert [int(bar.get_height()) for bar in container] == result.counts.tolist()


def test_the_dots_are_filled_where_the_variable_is_missing_in_the_pattern() -> None:
    fig = xv.missing_pattern(PANEL, VARIABLES)
    result = data.missing_pattern(PANEL, VARIABLES)
    _, matrix, _ = axes_of(fig)
    filled = matrix.collections[1:]  # the first collection is the grey grid of dots
    drawn = {(int(x), int(y)) for c in filled for x, y in np.asarray(c.get_offsets())}
    wanted = {(int(p), int(v)) for p, v in zip(*np.nonzero(result.patterns), strict=True)}
    assert drawn == wanted
    assert [t.get_text() for t in matrix.get_yticklabels()] == list(result.names)


def test_the_bars_on_the_right_count_the_missing_values_of_each_variable() -> None:
    fig = xv.missing_pattern(PANEL, VARIABLES)
    result = data.missing_pattern(PANEL, VARIABLES)
    _, _, marginal = axes_of(fig)
    (container,) = marginal.containers
    assert [int(bar.get_width()) for bar in container] == result.n_missing.tolist()


def test_the_note_gives_the_complete_rows_and_the_variables_never_missing() -> None:
    fig = xv.missing_pattern(PANEL, VARIABLES)
    result = data.missing_pattern(PANEL, VARIABLES)
    notes = [
        t.get_text() for ax in fig.axes for t in ax.texts if "rows are complete" in t.get_text()
    ]
    assert len(notes) == 1
    assert f"{result.n_complete} of {result.n_rows} rows are complete." in notes[0]
    assert "Never missing: growth, income." in notes[0]


def test_nothing_missing_says_so_instead_of_drawing_empty_axes() -> None:
    fig = xv.missing_pattern(PANEL, ["growth", "income"])
    assert len(fig.axes) == 1
    assert fig.axes[0].texts[0].get_text() == "No value of growth, income is missing"


def test_the_french_version_uses_french_words() -> None:
    fig = xv.missing_pattern(PANEL, VARIABLES, lang="fr")
    top, _, marginal = axes_of(fig)
    assert top.get_ylabel() == "Lignes" and marginal.get_xlabel() == "Valeurs manquantes"
    assert fig._suptitle.get_text() == "Combinaisons de valeurs manquantes"
    assert xv.missing_pattern(PANEL, VARIABLES, title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.missing_pattern(PANEL, VARIABLES, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.missing_pattern(PANEL, VARIABLES, theme="slides")
    assert dict(matplotlib.rcParams) == before

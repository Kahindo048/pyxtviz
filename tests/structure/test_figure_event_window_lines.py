"""The figure ``event_window_lines``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(25, 10, seed=3)
CALL = {"indicator": "reform"}


def mean_line(ax: Axes):  # type: ignore[no-untyped-def]
    """The thick line of the mean: the one drawn last by ``plot`` with the largest width."""
    return max(
        ax.lines, key=lambda line: line.get_linewidth() if line.get_linestyle() == "-" else 0
    )


def unit_lines(ax: Axes) -> list[np.ndarray]:
    return [
        segment
        for c in ax.collections
        if isinstance(c, LineCollection)
        for segment in c.get_segments()
    ]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("event_window_lines")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 1)
    assert "event_window_lines" in xv.list_kinds("events") and spec.gallery
    assert spec.default_sample == 200


def test_the_thick_line_is_the_mean_by_step_from_the_event() -> None:
    ax = xv.event_window_lines(PANEL, "growth", palette="okabe_ito", **CALL)
    result = data.event_window_lines(PANEL, "growth", **CALL)
    line = mean_line(ax)
    assert line.get_xdata().tolist() == result.steps.tolist()
    np.testing.assert_allclose(line.get_ydata(), result.mean, equal_nan=True)
    assert to_hex(line.get_color()).upper() == "#E69F00"


def test_every_treated_unit_is_a_grey_line_in_steps_from_its_event() -> None:
    ax = xv.event_window_lines(PANEL, "growth", **CALL)
    result = data.event_window_lines(PANEL, "growth", **CALL)
    drawn = unit_lines(ax)
    assert len(drawn) == len(result.lines) == result.n_treated == 25
    firsts = sorted(float(np.nanmin(seg[:, 0])) for seg in drawn)
    assert firsts[0] >= -5 and max(float(np.nanmax(seg[:, 0])) for seg in drawn) <= 5
    assert to_hex(ax.collections[0].get_colors()[0]) == get_theme("paper").grey


def test_the_event_is_a_dotted_line_at_zero_and_named() -> None:
    ax = xv.event_window_lines(PANEL, "growth", **CALL)
    dotted = [line for line in ax.lines if line.get_linestyle() == ":"]
    assert len(dotted) == 1 and list(dotted[0].get_xdata()) == [0.0, 0.0]
    assert "event" in [t.get_text() for t in ax.texts]
    fr = xv.event_window_lines(PANEL, "growth", lang="fr", **CALL)
    assert "événement" in [t.get_text() for t in fr.texts]


def test_the_mean_is_named_at_its_end_with_the_number_of_units() -> None:
    ax = xv.event_window_lines(PANEL, "growth", **CALL)
    assert "Mean of 25 units" in [t.get_text() for t in ax.texts]
    fr = xv.event_window_lines(PANEL, "growth", lang="fr", **CALL)
    assert "Moyenne de 25 unités" in [t.get_text() for t in fr.texts]


def test_the_axes_name_the_variable_and_the_event() -> None:
    ax = xv.event_window_lines(PANEL, "growth", **CALL)
    assert ax.get_xlabel() == "Periods from the event (reform)"
    assert ax.get_ylabel() == "growth"
    assert ax.get_title() == "growth around the event of 25 treated units"
    fr = xv.event_window_lines(PANEL, "growth", lang="fr", **CALL)
    assert fr.get_xlabel() == "Périodes depuis l'événement (reform)"
    assert fr.get_title() == "growth autour de l'événement de 25 unités traitées"


def test_the_event_can_be_given_as_a_column_of_periods() -> None:
    frame = PANEL.frame.copy()
    first = frame.loc[frame["reform"] != 0].groupby("country")["year"].min()
    frame["when"] = frame["country"].map(first)
    import pyxtpanel as xt

    panel = xt.xtset(frame, "country", "year")
    own = xv.event_window_lines(panel, "growth", event_period="when")
    np.testing.assert_allclose(
        mean_line(own).get_ydata(),
        mean_line(xv.event_window_lines(PANEL, "growth", **CALL)).get_ydata(),
    )
    assert own.get_xlabel() == "Periods from the event (when)"


def test_rebasing_draws_the_line_of_zero_and_says_so_on_the_axis() -> None:
    ax = xv.event_window_lines(PANEL, "growth", rebase=True, **CALL)
    assert ax.get_ylabel() == "growth, minus its mean before the event"
    zero = [line for line in ax.lines if list(line.get_ydata()) == [0.0, 0.0]]
    assert len(zero) == 1
    assert not [
        line
        for line in xv.event_window_lines(PANEL, "growth", **CALL).lines
        if list(line.get_ydata()) == [0.0, 0.0]
    ]
    fr = xv.event_window_lines(PANEL, "growth", rebase=True, lang="fr", **CALL)
    assert fr.get_ylabel() == "growth, moins sa moyenne avant l'événement"


def test_highlighted_units_are_in_colour_with_their_name_and_a_sample_is_noted() -> None:
    ax = xv.event_window_lines(PANEL, "growth", highlight=["C03"], sample=6, **CALL)
    names = [t.get_text() for t in ax.texts]
    assert "C03" in names
    assert "7 of 25 units (seed 0)" in names  # the 6 of the sample, and C03 which is always drawn
    assert len(unit_lines(ax)) == 6 and len(ax.lines) == 1 + 1 + 1 + 0  # grey; C03, mean, event


def test_a_unit_that_is_dropped_by_rebasing_is_said_in_the_note() -> None:
    import pandas as pd
    import pyxtpanel as xt

    rows = [("A", t, float(t), float(t >= 3)) for t in range(1, 6)]
    rows += [("B", t, float(2 * t), float(t >= 1)) for t in range(1, 6)]  # treated from the start
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "d"]), "id", "t")
    ax = xv.event_window_lines(panel, "x", indicator="d", rebase=True)
    assert "1 units left out: none observed before the event" in [t.get_text() for t in ax.texts]


def test_the_window_is_the_range_of_the_x_axis() -> None:
    ax = xv.event_window_lines(PANEL, "growth", window=(-2, 3), **CALL)
    assert mean_line(ax).get_xdata().tolist() == list(range(-2, 4))


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.event_window_lines(PANEL, "growth", ax=host, **CALL) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="exactly one of indicator= and event_period="):
        xv.event_window_lines(PANEL, "growth")
    with pytest.raises(VizError, match="window must be a pair"):
        xv.event_window_lines(PANEL, "growth", window=(2, 4), **CALL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.event_window_lines(PANEL, "growth", colour="red", **CALL)  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.event_window_lines(PANEL, "growth", theme="slides", **CALL)
    assert dict(matplotlib.rcParams) == before

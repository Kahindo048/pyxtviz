"""The figure ``pretrend_check``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _compat import box
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("pretrend_check")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 2)
    assert spec.gallery[0].kwargs == {"indicator": "reform"}


def test_the_lines_are_the_means_and_the_gap_of_the_computation() -> None:
    ax = xv.pretrend_check(PANEL, "growth", indicator="reform")
    result = data.pretrend_check(PANEL, "growth", indicator="reform")
    drawn = [np.asarray(line.get_ydata(), dtype=float) for line in ax.lines]
    # the zero line and the event line are two-point lines; the three others have a point per step
    series = [y for y in drawn if y.size == result.steps.size]
    assert len(series) == 3
    np.testing.assert_allclose(series[0], result.control_mean)
    np.testing.assert_allclose(series[1], result.treated_mean)
    np.testing.assert_allclose(series[2], result.gap)
    assert ax.lines[3].get_linestyle() == "--"
    assert ax.get_xlabel() == "Periods from the event (reform)"
    assert ax.get_ylabel() == "growth, minus its mean before the event"


def test_the_lines_are_named_with_their_number_of_units_and_the_note_gives_the_slope() -> None:
    ax = xv.pretrend_check(PANEL, "growth", indicator="reform")
    result = data.pretrend_check(PANEL, "growth", indicator="reform")
    texts = [t.get_text() for t in ax.texts]
    assert (
        f"treated ({result.n_treated})" in texts
        and f"not yet treated ({result.n_control})" in texts
    )
    assert "gap" in texts
    note = [t for t in texts if t.startswith("slope of the gap")][0]
    assert f"{result.slope:+.3g}" in note and f"{result.n_cohorts} cohorts" in note
    assert ax.get_title() == "growth: treated units and controls around the event"


def test_the_periods_after_the_event_are_shaded_and_the_event_is_marked() -> None:
    ax = xv.pretrend_check(PANEL, "growth", indicator="reform", window=(-3, 2))
    (span,) = ax.patches
    x, _, width, _ = box(span)
    assert x == -0.5 and x + width == pytest.approx(2.5)
    result = data.pretrend_check(PANEL, "growth", indicator="reform", window=(-3, 2))
    assert result.steps.tolist() == [-3, -2, -1, 0, 1, 2]


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.pretrend_check(PANEL, "growth", indicator="reform", lang="fr")
    assert ax.get_title() == "growth : unités traitées et témoins autour de l'événement"
    assert any(t.get_text().startswith("pente de l'écart") for t in ax.texts)
    assert "écart" in [t.get_text() for t in ax.texts]
    assert xv.pretrend_check(PANEL, "growth", indicator="reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.pretrend_check(PANEL, "growth", indicator="reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="exactly one"):
        xv.pretrend_check(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.pretrend_check(PANEL, "growth", indicator="reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.pretrend_check(PANEL, "growth", indicator="reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

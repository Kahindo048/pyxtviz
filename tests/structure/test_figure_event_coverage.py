"""The figure ``event_coverage``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("event_coverage")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 3)
    assert spec.gallery[0].kwargs == {"indicator": "reform"}


def test_the_step_line_is_the_share_of_treated_units_observed_at_each_step() -> None:
    ax = xv.event_coverage(PANEL, indicator="reform")
    result = data.event_coverage(PANEL, indicator="reform")
    steps = [line for line in ax.lines if len(line.get_xdata()) == result.steps.size]
    assert len(steps) == 1
    np.testing.assert_allclose(np.asarray(steps[0].get_xdata(), dtype=float), result.steps)
    np.testing.assert_allclose(np.asarray(steps[0].get_ydata(), dtype=float), result.share)
    assert ax.get_ylim() == (0, 1.18)
    assert [t.get_text() for t in ax.get_yticklabels()][:2] == ["0%", "25%"]


def test_the_common_window_is_shaded_and_named() -> None:
    ax = xv.event_coverage(PANEL, indicator="reform", required=0.8)
    result = data.event_coverage(PANEL, indicator="reform", required=0.8)
    assert result.window == (0, 1)
    (span,) = ax.patches
    x, _, width, _ = box(span)
    assert x == -0.5 and x + width == pytest.approx(1.5)
    texts = [t.get_text() for t in ax.texts]
    assert "80% or more of the 60 treated units observed from 0 to +1" in texts
    strict = [t.get_text() for t in xv.event_coverage(PANEL, indicator="reform").texts]
    assert "all 60 treated units observed from 0 to 0" in strict


def test_without_a_window_the_figure_says_so() -> None:
    import pandas as pd
    import pyxtpanel as xt

    rows = [
        (u, t, 3.0) for u, (a, b) in {"a": (1, 2), "b": (3, 4)}.items() for t in range(a, b + 1)
    ]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "when"]), "id", "t")
    ax = xv.event_coverage(panel, event_period="when")
    assert not ax.patches
    assert "no step is observed for 100% of the 2 treated units" in [t.get_text() for t in ax.texts]


def test_the_axes_are_named_and_the_event_is_marked() -> None:
    ax = xv.event_coverage(PANEL, indicator="reform")
    assert ax.get_xlabel() == "Periods from the event (reform)"
    assert ax.get_ylabel() == "Treated units observed"
    assert ax.get_title() == "Periods observed around the event"
    assert "event" in [t.get_text() for t in ax.texts]


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.event_coverage(PANEL, indicator="reform", lang="fr")
    assert ax.get_title() == "Périodes observées autour de l'événement"
    assert "les 60 unités traitées sont observées de 0 à 0" in [t.get_text() for t in ax.texts]
    assert xv.event_coverage(PANEL, indicator="reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.event_coverage(PANEL, indicator="reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="exactly one"):
        xv.event_coverage(PANEL)
    with pytest.raises(VizError, match="required must be"):
        xv.event_coverage(PANEL, indicator="reform", required=2)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.event_coverage(PANEL, indicator="reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.event_coverage(PANEL, indicator="reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

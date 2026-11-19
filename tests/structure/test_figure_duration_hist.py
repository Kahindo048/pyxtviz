"""The figure ``duration_hist``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("duration_hist")
    assert (spec.family, spec.level, spec.wave) == ("events", "figure", 3)
    assert spec.gallery[0].args == ("regime",)


def test_the_bars_are_the_complete_and_the_cut_spells_by_length() -> None:
    fig = xv.duration_hist(PANEL, "regime")
    result = data.duration_hist(PANEL, "regime")
    left, right = fig.axes
    complete, cut = left.containers[0], left.containers[1]
    np.testing.assert_allclose([b.get_height() for b in complete], result.complete)
    np.testing.assert_allclose([b.get_height() for b in cut], result.cut)
    np.testing.assert_allclose([b.get_y() for b in cut], result.complete)
    assert left.get_xlabel() == "Length of the spell (periods)" and left.get_ylabel() == "Spells"
    assert left.get_title(loc="left") == "137 spells, 31 cut at an end (lighter)"
    assert right is not left


def test_the_survival_curve_starts_at_one_and_follows_kaplan_meier() -> None:
    fig = xv.duration_hist(PANEL, "regime")
    result = data.duration_hist(PANEL, "regime")
    right = fig.axes[1]
    (curve,) = [line for line in right.lines if len(line.get_xdata()) == result.times.size + 1]
    y = np.asarray(curve.get_ydata(), dtype=float)
    assert y[0] == 1.0
    np.testing.assert_allclose(y[1:], result.survival)
    assert right.get_title(loc="left") == "survival of 115 spells"
    assert "median length: 1" in [t.get_text() for t in right.texts]
    assert right.get_xlabel() == "Periods since the start"
    assert right.get_ylabel() == "Spells still going"


def test_a_curve_that_never_reaches_a_half_says_so() -> None:
    fig = xv.duration_hist(PANEL, "reform")
    assert "median not reached" in [t.get_text() for t in fig.axes[1].texts]


def test_the_figure_has_its_title_and_the_french_version_is_in_french() -> None:
    assert (
        xv.duration_hist(PANEL, "regime").get_suptitle() == "How long the spells of regime = 2 last"
    )
    fig = xv.duration_hist(PANEL, "regime", lang="fr")
    assert fig.get_suptitle() == "Durée des épisodes où regime = 2"
    assert fig.axes[0].get_ylabel() == "Épisodes"
    assert "durée médiane : 1" in [t.get_text() for t in fig.axes[1].texts]
    assert xv.duration_hist(PANEL, "regime", title="").get_suptitle() == ""


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="discrete state"):
        xv.duration_hist(PANEL, "income")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.duration_hist(PANEL, "regime", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.duration_hist(PANEL, "regime", theme="slides")
    assert dict(matplotlib.rcParams) == before

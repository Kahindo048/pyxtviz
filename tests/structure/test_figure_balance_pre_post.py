"""The figure ``balance_pre_post``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _compat import box
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)
COVARIATES = ["growth", "income", "wage", "trade"]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("balance_pre_post")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 3)
    assert spec.gallery[0].args == (COVARIATES,)


def test_there_are_two_dots_per_covariate_at_its_differences_before_and_after() -> None:
    ax = xv.balance_pre_post(PANEL, COVARIATES, indicator="reform")
    result = data.balance_pre_post(PANEL, COVARIATES, indicator="reform")
    before, after = (c for c in ax.collections if isinstance(c, PathCollection))
    np.testing.assert_allclose(np.asarray(before.get_offsets())[:, 0], result.smd[0])
    np.testing.assert_allclose(np.asarray(after.get_offsets())[:, 0], result.smd[1])
    np.testing.assert_allclose(np.asarray(before.get_offsets())[:, 1], np.arange(4))
    assert [t.get_text() for t in ax.get_yticklabels()] == list(result.names)
    assert ax.get_ylim()[0] == 3.5  # the largest difference before the event at the top
    assert tuple(before.get_facecolor()[0]) != tuple(after.get_facecolor()[0])  # filled and hollow


def test_the_grey_band_is_the_threshold_and_the_axis_is_symmetric() -> None:
    ax = xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", threshold=0.15)
    (band,) = ax.patches
    x, _, width, _ = box(band)
    assert x == pytest.approx(-0.15) and width == pytest.approx(0.3)
    low, high = ax.get_xlim()
    assert low == -high and high > 0.15


def test_the_dots_are_named_above_the_first_row_and_the_note_counts_the_balanced() -> None:
    ax = xv.balance_pre_post(PANEL, COVARIATES, indicator="reform")
    result = data.balance_pre_post(PANEL, COVARIATES, indicator="reform")
    texts = [t.get_text() for t in ax.texts]
    assert "before" in texts and "after" in texts
    note = (
        f"band: below 0.1; {result.n_balanced_before} of 4 covariates inside it before the event; "
    )
    assert any(t.startswith(note) and t.endswith(f"{result.n_cohorts} cohorts") for t in texts)
    assert ax.get_title() == "Balance of 4 covariates around the event"
    assert ax.get_xlabel() == "Standardised difference, treated minus not yet treated"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", lang="fr")
    assert ax.get_title() == "Équilibre de 4 covariables autour de l'événement"
    assert {"avant", "après"} <= {t.get_text() for t in ax.texts}
    assert xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="exactly one"):
        xv.balance_pre_post(PANEL, COVARIATES)
    with pytest.raises(VizError, match="window must be"):
        xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", window=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.balance_pre_post(PANEL, COVARIATES, indicator="reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

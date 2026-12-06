"""The figure ``cohort_means``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("cohort_means")
    assert (spec.family, spec.level, spec.wave) == ("events", "axes", 2)
    assert spec.gallery[0].kwargs == {"indicator": "reform"}


def test_there_is_a_line_per_cohort_with_the_means_of_the_computation() -> None:
    ax = xv.cohort_means(PANEL, "growth", indicator="reform")
    result = data.cohort_means(PANEL, "growth", indicator="reform")
    assert len(ax.lines) == len(result.mean) == 8
    for line, mean in zip(ax.lines, result.mean, strict=True):
        got = np.asarray(line.get_ydata(), dtype=float)
        np.testing.assert_allclose(got, mean)
    assert ax.lines[-1].get_linestyle() == "--"  # the cohorts gathered
    assert ax.get_xlabel() == "year" and ax.get_ylabel() == "growth"


def test_each_cohort_is_named_at_the_end_of_its_line_with_its_size() -> None:
    ax = xv.cohort_means(PANEL, "growth", indicator="reform")
    names = [t.get_text() for t in ax.texts]
    assert "2004 (7)" in names and "other cohorts (5)" in names
    assert any(t.startswith("triangle: period of the event") for t in names)
    assert ax.get_title() == "growth by cohort of reform"


def test_a_triangle_marks_the_event_of_each_cohort_but_the_gathered_one() -> None:
    ax = xv.cohort_means(PANEL, "growth", indicator="reform")
    triangles = [c for c in ax.collections if len(c.get_offsets()) == 1]
    assert len(triangles) == 7
    first = np.asarray(triangles[0].get_offsets())[0]
    assert first[0] == 2004


def test_the_units_never_treated_are_a_grey_line_named_in_the_key() -> None:
    panel = PANEL.frame.copy()
    panel.loc[panel["country"].isin(["C01", "C02", "C03"]), "reform"] = 0
    import pyxtpanel as xt

    ax = xv.cohort_means(xt.xtset(panel, "country", "year"), "growth", indicator="reform")
    assert any(t.get_text().startswith("never treated (3)") for t in ax.texts)


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.cohort_means(PANEL, "growth", indicator="reform", lang="fr")
    assert ax.get_title() == "growth par cohorte de reform"
    assert any("autres cohortes" in t.get_text() for t in ax.texts)
    assert xv.cohort_means(PANEL, "growth", indicator="reform", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.cohort_means(PANEL, "growth", indicator="reform", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError):
        xv.cohort_means(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.cohort_means(PANEL, "growth", indicator="reform", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.cohort_means(PANEL, "growth", indicator="reform", theme="slides")
    assert dict(matplotlib.rcParams) == before

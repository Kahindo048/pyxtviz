"""The figure ``residual_by_unit``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("residual_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 2)
    assert spec.default_sample == 60 and spec.gallery[0].kwargs == {"highlight": ["C03"]}


def test_there_is_a_dot_per_unit_at_the_standard_deviation_of_its_residuals() -> None:
    ax = xv.residual_by_unit(PANEL, "growth")
    result = data.residual_by_unit(PANEL, "growth")
    dots = [line for line in ax.lines if line.get_marker() == "o"]
    assert len(dots) == 1
    np.testing.assert_allclose(np.asarray(dots[0].get_xdata(), dtype=float), result.sd)
    np.testing.assert_allclose(np.asarray(dots[0].get_ydata(), dtype=float), np.arange(60))
    assert [t.get_text() for t in ax.get_yticklabels()] == result.labels.tolist()
    assert ax.get_ylim() == (59.5, -0.5)  # the largest spread at the top
    assert ax.get_xlim()[0] == 0
    assert ax.get_ylabel() == "Units, the largest spread first"


def test_the_dashed_line_is_the_overall_standard_deviation_and_is_named() -> None:
    ax = xv.residual_by_unit(PANEL, "growth")
    result = data.residual_by_unit(PANEL, "growth")
    dashed = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(dashed) == 1 and dashed[0].get_xdata()[0] == pytest.approx(result.overall_sd)
    assert f"all units {result.overall_sd:.3g}" in [t.get_text() for t in ax.texts]


def test_the_title_gives_the_wald_test_and_the_note_warns_of_short_series() -> None:
    ax = xv.residual_by_unit(PANEL, "growth")
    result = data.residual_by_unit(PANEL, "growth")
    assert ax.get_title() == (
        f"growth: equal variance in all 60 units? chi2 = {result.statistic:.1f} (p < 0.001)"
    )
    notes = [t.get_text() for t in ax.texts]
    assert "median 11 periods per unit: the test rejects too often when T is small" in notes


def test_a_sample_a_left_out_unit_and_a_highlight_are_announced() -> None:
    big = synthetic_panel(200, 12, drop=0.0, seed=4)
    ax = xv.residual_by_unit(big, "growth", highlight=["C07"])
    assert any(t.get_text().startswith("61 of 200 units (seed 0)") for t in ax.texts)
    assert ax.get_yticklabels() == []  # 61 units: too many to name
    few = xv.residual_by_unit(PANEL, "growth", sample=10, highlight=["C03"])
    named = [t for t in few.get_yticklabels() if t.get_text() == "C03"]
    assert len(named) == 1 and named[0].get_fontweight() == "bold"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.residual_by_unit(PANEL, "growth", lang="fr")
    assert ax.get_title().startswith("growth : même variance dans les 60 unités ? chi2 = ")
    assert ax.get_xlabel() == "Écart type des résidus de l'unité"
    assert any(t.get_text().startswith("toutes les unités ") for t in ax.texts)
    assert xv.residual_by_unit(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.residual_by_unit(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="sort must be"):
        xv.residual_by_unit(PANEL, "growth", sort="size")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.residual_by_unit(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.residual_by_unit(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

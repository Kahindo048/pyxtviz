"""The figure ``residual_vs_fitted``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("residual_vs_fitted")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 3)
    assert spec.gallery[0].args == ("income", "growth")


def test_the_cloud_has_a_point_per_row_and_the_dots_are_the_group_means() -> None:
    ax = xv.residual_vs_fitted(PANEL, "income", "growth")
    result = data.residual_vs_fitted(PANEL, "income", "growth")
    (cloud,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    offsets = np.asarray(cloud.get_offsets())
    np.testing.assert_allclose(offsets[:, 0], result.x)
    np.testing.assert_allclose(offsets[:, 1], result.y)
    dots = [line for line in ax.lines if line.get_marker() == "o"]
    assert len(dots) == 1
    np.testing.assert_allclose(np.asarray(dots[0].get_xdata(), dtype=float), result.bin_x)
    np.testing.assert_allclose(np.asarray(dots[0].get_ydata(), dtype=float), result.bin_mean)
    assert ax.get_xlabel() == "Fitted values of income" and ax.get_ylabel() == "Residuals (growth)"


def test_the_bars_are_95_percent_and_a_line_marks_zero() -> None:
    ax = xv.residual_vs_fitted(PANEL, "income", "growth")
    result = data.residual_vs_fitted(PANEL, "income", "growth")
    segments = [
        seg for c in ax.collections if hasattr(c, "get_segments") for seg in c.get_segments()
    ]
    assert len(segments) == result.bin_n.size
    low = np.array([seg[0][1] for seg in segments])
    np.testing.assert_allclose(low, result.bin_mean - 1.96 * result.bin_se)
    assert any(line.get_ydata()[0] == 0.0 for line in ax.lines if len(line.get_ydata()) == 2)


def test_the_note_counts_the_groups_away_from_zero() -> None:
    ax = xv.residual_vs_fitted(PANEL, "income", "growth")
    result = data.residual_vs_fitted(PANEL, "income", "growth")
    note = (
        f"20 groups of {round(result.n_obs / 20)} rows; {result.n_off} of them have a mean away "
        "from 0 (95 % bar); band: one standard deviation"
    )
    assert note in [t.get_text() for t in ax.texts]
    assert ax.get_title() == "Residuals against fitted values"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.residual_vs_fitted(PANEL, "income", "growth", lang="fr")
    assert ax.get_title() == "Résidus contre valeurs ajustées"
    assert ax.get_xlabel() == "Valeurs ajustées de income"
    assert any("groupes de" in t.get_text() for t in ax.texts)
    assert xv.residual_vs_fitted(PANEL, "income", "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.residual_vs_fitted(PANEL, "income", "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="bins must be"):
        xv.residual_vs_fitted(PANEL, "income", "growth", bins=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.residual_vs_fitted(PANEL, "income", "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.residual_vs_fitted(PANEL, "income", "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

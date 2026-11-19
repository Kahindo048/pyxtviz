"""The figure ``rejection_rates``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(30, 12, drop=0.1, seed=2)
SMALL = {"replications": 20, "max_units": 20}


def curves(ax: matplotlib.axes.Axes) -> list[matplotlib.lines.Line2D]:
    return [line for line in ax.lines if line.get_marker() == "o"]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("rejection_rates")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "axes", 3)
    assert spec.gallery[0].args == ()


def test_the_curves_are_the_rates_of_the_computation_at_each_strength() -> None:
    ax = xv.rejection_rates(PANEL, tests=["pesaran_cd", "lm_cross_section"], **SMALL)
    result = data.rejection_rates(PANEL, tests=["pesaran_cd", "lm_cross_section"], **SMALL)
    lines = curves(ax)
    assert len(lines) == 2
    for line, rates in zip(lines, result.rates, strict=True):
        np.testing.assert_allclose(np.asarray(line.get_xdata(), dtype=float), result.strengths)
        np.testing.assert_allclose(np.asarray(line.get_ydata(), dtype=float), rates)
    assert ax.get_xlabel() == "Loading of the common factor (0 = independent units)"
    assert ax.get_ylabel() == "Rejection rate"


def test_the_level_is_a_dashed_line_inside_a_band_of_the_monte_carlo_error() -> None:
    ax = xv.rejection_rates(PANEL, level=0.1, **SMALL)
    result = data.rejection_rates(PANEL, level=0.1, **SMALL)
    dashed = [
        line for line in ax.lines if line.get_linestyle() == "--" and line.get_marker() != "o"
    ]
    assert len(dashed) == 1 and dashed[0].get_ydata()[0] == pytest.approx(0.1)
    band = next(p for p in ax.patches if isinstance(p, Rectangle))
    assert band.get_height() == pytest.approx(2 * result.band)
    assert band.get_y() == pytest.approx(0.1 - result.band)
    assert "level 10 %" in [t.get_text() for t in ax.texts]


def test_the_title_gives_the_panels_simulated_and_the_size_of_each_test() -> None:
    ax = xv.rejection_rates(PANEL, **SMALL)
    result = data.rejection_rates(PANEL, **SMALL)
    first, second = ax.get_title().split("\n")
    assert first == "Rejection rate at the 5 % level, 20 simulated panels of 20 units x 12 periods"
    assert second.startswith(f"no effect: pesaran_cd {100 * result.size[0]:.0f} %")
    note = [t.get_text() for t in ax.texts if "units simulated" in t.get_text()]
    assert note == ["20 of 30 units simulated"]


def test_a_test_that_cannot_run_is_named_and_not_drawn() -> None:
    ax = xv.rejection_rates(PANEL, tests=["fisher", "harris_tzavalis"], **SMALL)
    assert len(curves(ax)) == 1
    assert any("not run on this shape: harris_tzavalis" in t.get_text() for t in ax.texts)
    assert "harris_tzavalis" not in ax.get_title()


def test_a_size_far_from_the_level_is_flagged_in_the_title() -> None:
    ax = xv.rejection_rates(PANEL, tests=["fisher"], strengths=[0, 0.3], **SMALL)
    assert "fisher" in ax.get_title() and "(above the band)" in ax.get_title()
    assert ax.get_xlabel() == "Distance of the root from 1 (0 = random walk)"


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.rejection_rates(PANEL, lang="fr", **SMALL)
    assert ax.get_title().startswith("Taux de rejet au niveau 5 %, 20 panels simulés")
    assert ax.get_ylabel() == "Taux de rejet"
    assert "niveau 5 %" in [t.get_text() for t in ax.texts]
    assert xv.rejection_rates(PANEL, title="", **SMALL).get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.rejection_rates(PANEL, ax=mine, **SMALL) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="level must be"):
        xv.rejection_rates(PANEL, level=2)
    with pytest.raises(VizError, match="same kind"):
        xv.rejection_rates(PANEL, tests=["wooldridge"])
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.rejection_rates(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.rejection_rates(PANEL, theme="slides", **SMALL)
    assert dict(matplotlib.rcParams) == before

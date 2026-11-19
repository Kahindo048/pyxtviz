"""The figure ``dispersion_over_time``: what is drawn, compared with the computation."""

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
    spec = xv.kind_info("dispersion_over_time")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 2)
    assert spec.gallery[0].kwargs == {"measure": "log_sd"}


def test_the_line_is_the_dispersion_of_each_period_and_the_dashed_line_its_trend() -> None:
    ax = xv.dispersion_over_time(PANEL, "output", measure="log_sd")
    result = data.dispersion_over_time(PANEL, "output", measure="log_sd")
    (solid,) = [line for line in ax.lines if line.get_linestyle() == "-"]
    (dashed,) = [line for line in ax.lines if line.get_linestyle() == "--"]
    np.testing.assert_allclose(solid.get_ydata(), result.dispersion)
    np.testing.assert_allclose(solid.get_xdata(), result.positions + 2000)
    x0, x1 = dashed.get_xdata()
    y0, y1 = dashed.get_ydata()
    assert (y1 - y0) / (x1 - x0) == pytest.approx(result.slope)
    assert ax.get_ylim()[0] == 0


def test_the_axis_is_named_after_the_measure_and_the_note_gives_the_trend() -> None:
    ax = xv.dispersion_over_time(PANEL, "output", measure="log_sd")
    result = data.dispersion_over_time(PANEL, "output", measure="log_sd")
    assert ax.get_ylabel() == "Standard deviation of the log"
    assert xv.dispersion_over_time(PANEL, "output").get_ylabel() == "Standard deviation"
    assert xv.dispersion_over_time(PANEL, "output", measure="cv").get_ylabel() == (
        "Coefficient of variation"
    )
    assert [t.get_text() for t in ax.texts] == [
        f"dashed: trend {result.slope:+.3g} per period; {result.change:+.0%} from the first to "
        "the last period"
    ]
    assert ax.get_title() == "Dispersion of output between units"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.dispersion_over_time(PANEL, "output", measure="log_sd", lang="fr")
    assert ax.get_ylabel() == "Écart-type du logarithme"
    assert ax.get_title() == "Dispersion de output entre les unités"
    assert ax.texts[0].get_text().startswith("tirets : tendance")
    assert xv.dispersion_over_time(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.dispersion_over_time(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="measure must be"):
        xv.dispersion_over_time(PANEL, "output", measure="range")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.dispersion_over_time(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.dispersion_over_time(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

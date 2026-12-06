"""The figure ``equations_usable``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(30, 12, drop=0.15, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("equations_usable")
    assert (spec.family, spec.level, spec.wave) == ("structure", "axes", 2)
    assert spec.relies_on == ("usable_equations",) and spec.gallery[0].args == ("growth",)


def test_the_area_is_the_observations_and_the_two_lines_the_equations() -> None:
    ax = xv.equations_usable(PANEL, "growth")
    result = data.equations_usable(PANEL, "growth")
    solid = [line for line in ax.lines if line.get_linestyle() == "-"]
    dashed = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(solid) == len(dashed) == 1
    np.testing.assert_allclose(solid[0].get_ydata(), result.fd)
    np.testing.assert_allclose(dashed[0].get_ydata(), result.fod)
    np.testing.assert_allclose(solid[0].get_xdata(), result.positions + 2000)
    (area,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert area.get_paths()[0].vertices[:, 1].max() == result.observed.max()


def test_the_lines_are_named_and_the_note_gives_the_units_with_an_equation() -> None:
    ax = xv.equations_usable(PANEL, "growth")
    result = data.equations_usable(PANEL, "growth")
    texts = [t.get_text() for t in ax.texts]
    assert {"observed", "first differences", "orthogonal deviations"} <= set(texts)
    note = f"units with an equation: {result.n_units_fd} of 30 (differences), "
    assert any(t.startswith(note) for t in texts)
    assert ax.get_title() == "Equations usable for growth with 1 lag(s)"


def test_the_number_of_lags_reaches_the_computation() -> None:
    ax = xv.equations_usable(PANEL, "growth", lags=3)
    result = data.equations_usable(PANEL, "growth", lags=3)
    solid = [line for line in ax.lines if line.get_linestyle() == "-"]
    np.testing.assert_allclose(solid[0].get_ydata(), result.fd)
    assert "3 lag(s)" in ax.get_title()


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.equations_usable(PANEL, "growth", lang="fr")
    assert ax.get_ylabel() == "Observations ou équations"
    assert ax.get_title() == "Équations utilisables pour growth avec 1 retard(s)"
    assert "différences premières" in [t.get_text() for t in ax.texts]
    assert xv.equations_usable(PANEL, "growth", title="").get_title() == ""


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="whole number of lags"):
        xv.equations_usable(PANEL, "growth", lags=99)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.equations_usable(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.equations_usable(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

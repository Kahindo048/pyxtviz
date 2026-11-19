"""The figure ``acf_by_unit``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("acf_by_unit")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 2)
    assert spec.relies_on == ("autocorr",) and spec.default_sample == 30


def test_the_bars_are_the_overall_autocorrelation_at_each_lag() -> None:
    ax = xv.acf_by_unit(PANEL, "growth", max_lag=5)
    result = data.acf_by_unit(PANEL, "growth", max_lag=5)
    (bars,) = [c for c in ax.containers if isinstance(c, BarContainer)]
    np.testing.assert_allclose([b.get_height() for b in bars], result.overall)
    assert list(ax.get_xticks()) == [1, 2, 3, 4, 5]


def test_a_thin_line_per_unit_draws_its_own_autocorrelation() -> None:
    ax = xv.acf_by_unit(PANEL, "growth", max_lag=5)
    result = data.acf_by_unit(PANEL, "growth", max_lag=5)
    lines = [line for line in ax.lines if len(line.get_xdata()) == 5 and line.get_linewidth() < 1]
    assert len(lines) == 30
    got = sorted(tuple(np.round(line.get_ydata(), 9)) for line in lines)
    want = sorted(tuple(np.round(row, 9)) for row in result.by_unit)
    np.testing.assert_allclose(np.array(got, dtype=float), np.array(want, dtype=float))


def test_the_highlighted_units_are_in_colour_and_named() -> None:
    ax = xv.acf_by_unit(PANEL, "growth", max_lag=5, highlight=["C03"])
    assert [t.get_text() for t in ax.texts if t.get_text().startswith("C")] == ["C03"]
    thick = [line for line in ax.lines if line.get_marker() == "o"]
    assert len(thick) == 1


def test_the_grey_band_the_axes_and_the_note_are_drawn() -> None:
    ax = xv.acf_by_unit(PANEL, "growth")
    (band,) = ax.collections
    assert band.get_paths()[0].vertices[:, 1].max() > 0 and ax.get_ylim() == (-1.05, 1.05)
    assert ax.get_xlabel() == "Lag (periods)" and ax.get_ylabel() == "Autocorrelation"
    assert ax.get_title() == "Autocorrelation of growth within units"
    assert ax.get_title(loc="right") == "30 of 60 units (seed 0)"
    assert ax.texts[0].get_text().startswith("bars: all units together")


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.acf_by_unit(PANEL, "growth", lang="fr")
    assert ax.get_xlabel() == "Décalage (périodes)" and ax.get_ylabel() == "Autocorrélation"
    assert ax.get_title() == "Autocorrélation de growth au sein des unités"
    assert xv.acf_by_unit(PANEL, "growth", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.acf_by_unit(PANEL, "growth", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of periods from 1 to 40"):
        xv.acf_by_unit(PANEL, "growth", max_lag=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.acf_by_unit(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.acf_by_unit(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

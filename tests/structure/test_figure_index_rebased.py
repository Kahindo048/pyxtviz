"""The figure ``index_rebased``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("index_rebased")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 2)
    assert spec.default_sample == 30 and spec.gallery[0].args == ("output",)


def test_every_line_starts_at_100_and_the_thick_line_is_the_median() -> None:
    ax = xv.index_rebased(PANEL, "output")
    result = data.index_rebased(PANEL, "output")
    thin = [line for line in ax.lines if len(line.get_xdata()) == 12 and line.get_linewidth() < 1.2]
    assert len(thin) == result.index.shape[0] == 30
    np.testing.assert_allclose([line.get_ydata()[0] for line in thin], 100.0)
    (thick,) = [line for line in ax.lines if line.get_linewidth() > 1.5]
    np.testing.assert_allclose(thick.get_ydata(), result.median)
    np.testing.assert_allclose(thick.get_xdata(), result.positions + 2000)


def test_the_band_is_the_middle_half_and_two_lines_mark_100_and_the_base_period() -> None:
    ax = xv.index_rebased(PANEL, "output")
    result = data.index_rebased(PANEL, "output")
    (band,) = [c for c in ax.collections if isinstance(c, PolyCollection)]
    ys = band.get_paths()[0].vertices[:, 1]
    assert ys.min() == pytest.approx(np.nanmin(result.q1)) and ys.max() == pytest.approx(
        np.nanmax(result.q3)
    )
    horizontal = [ln for ln in ax.lines if list(ln.get_ydata()) == [100.0, 100.0]]
    assert len(horizontal) == 1 and horizontal[0].get_linestyle() == ":"
    vertical = [ln for ln in ax.lines if list(ln.get_xdata()) == [2000.0, 2000.0]]
    assert len(vertical) == 1


def test_a_later_base_period_is_marked_and_named_in_the_title() -> None:
    ax = xv.index_rebased(PANEL, "output", base=2005)
    assert ax.get_title() == "output as an index, 2005 = 100"
    assert any(list(ln.get_xdata()) == [2005.0, 2005.0] for ln in ax.lines)


def test_the_highlighted_units_are_in_colour_and_named_at_the_end() -> None:
    two = sorted(data.index_rebased(PANEL, "output").labels.tolist())[:2]  # units with an index
    ax = xv.index_rebased(PANEL, "output", highlight=two)
    names = [t.get_text() for t in ax.texts if t.get_text().startswith("C")]
    assert sorted(names) == two


def test_the_note_counts_the_units_and_says_how_many_were_left_out() -> None:
    ax = xv.index_rebased(PANEL, "output")
    texts = [t.get_text() for t in ax.texts]
    assert texts == [
        "thick: median of 56 units; band: middle half; "
        "4 units without a value in the base period are left out"
    ]
    assert ax.get_title(loc="right") == "30 of 60 units (seed 0)"
    assert ax.get_ylabel() == "Index (base period = 100)"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.index_rebased(PANEL, "output", lang="fr")
    assert ax.get_ylabel() == "Indice (période de base = 100)"
    assert ax.get_title() == "output en indice, 2000 = 100"
    assert xv.index_rebased(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.index_rebased(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="outside the time window"):
        xv.index_rebased(PANEL, "output", base=2010, time=(2000, 2005))
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.index_rebased(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.index_rebased(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

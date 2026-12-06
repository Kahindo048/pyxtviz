"""The figure ``violin_by_period``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.data.distributions.violin_by_period import MAX_KDE
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 6, seed=3)


def violins(ax: Axes) -> list[PolyCollection]:
    return [c for c in ax.collections if isinstance(c, PolyCollection)]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("violin_by_period")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "axes", 1)
    assert "violin_by_period" in xv.list_kinds("distribution")
    assert spec.gallery and spec.gallery[0].args == ("growth",)


def test_there_is_a_violin_for_each_period_with_a_density() -> None:
    ax = xv.violin_by_period(PANEL, "growth")
    result = xv.data.violin_by_period(PANEL, "growth")
    assert len(violins(ax)) == 6 == int(np.isfinite(result.density).any(axis=1).sum())


def test_the_bars_and_dots_are_the_quartiles_and_medians_computed() -> None:
    ax = xv.violin_by_period(PANEL, "growth")
    result = xv.data.violin_by_period(PANEL, "growth")
    (bars,) = [c for c in ax.collections if isinstance(c, LineCollection)]
    segments = np.array([s[:, 1] for s in bars.get_segments()])
    np.testing.assert_allclose(segments[:, 0], result.q1)
    np.testing.assert_allclose(segments[:, 1], result.q3)
    dots = np.asarray(ax.collections[-1].get_offsets())
    np.testing.assert_allclose(dots[:, 1], result.median)
    np.testing.assert_allclose(dots[:, 0], result.positions + 2000)  # years on the time axis


def test_the_widest_violin_stays_inside_its_slot_and_the_scale_is_common() -> None:
    ax = xv.violin_by_period(PANEL, "growth")
    widths = [np.ptp(v.get_paths()[0].vertices[:, 0]) for v in violins(ax)]
    assert max(widths) <= 0.93  # a year apart: half-width 0.46 on each side
    assert max(widths) == pytest.approx(0.92, abs=0.02)  # the densest period fills its slot


def test_the_axes_are_labelled_with_the_variable_and_the_time_variable() -> None:
    ax = xv.violin_by_period(PANEL, "growth")
    assert ax.get_xlabel() == "year" and ax.get_ylabel() == "growth"
    assert ax.get_title() == "growth: distribution in each period"
    assert xv.violin_by_period(PANEL, "growth", title="").get_title() == ""
    assert any("width: density" in t.get_text() for t in ax.texts)


def test_a_large_period_says_the_density_is_estimated_from_a_sample() -> None:
    ax = xv.violin_by_period(synthetic_panel(MAX_KDE + 500, 2, seed=4), "growth")
    assert any("density from 5000 values per period at most" in t.get_text() for t in ax.texts)
    assert not any(
        "per period at most" in t.get_text() for t in xv.violin_by_period(PANEL, "growth").texts
    )


def test_the_french_version_is_in_french() -> None:
    ax = xv.violin_by_period(PANEL, "growth", lang="fr")
    assert ax.get_title() == "growth : distribution à chaque période"
    assert any("largeur : densité" in t.get_text() for t in ax.texts)


def test_the_time_window_keeps_the_periods_asked_for() -> None:
    ax = xv.violin_by_period(PANEL, "growth", time=(2002, 2004))
    assert len(violins(ax)) == 3


def test_periods_without_a_density_still_show_their_median() -> None:
    import pandas as pd

    frame = pd.DataFrame({"id": ["A", "B"], "t": [1, 2], "x": [1.0, 2.0]})
    ax = xv.violin_by_period(xt.xtset(frame, "id", "t"), "x")
    assert not violins(ax)
    assert np.asarray(ax.collections[-1].get_offsets()).shape == (2, 2)


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.violin_by_period(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.violin_by_period(PANEL, "growth", theme="dark", palette="okabe_ito")
    first = violins(ax)[0]
    assert matplotlib.colors.to_hex(first.get_facecolor()[0][:3]) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.violin_by_period(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.violin_by_period(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

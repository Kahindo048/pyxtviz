"""The figure ``period_summary``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(40, 10, drop=0.1, seed=4)


def bands(ax) -> list[PolyCollection]:  # type: ignore[no-untyped-def]
    return [c for c in ax.collections if isinstance(c, PolyCollection)]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("period_summary")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "axes", 1)
    assert "period_summary" in xv.list_kinds("dynamics")
    assert spec.relies_on == ("group_mean",) and spec.gallery[0].args == ("growth",)


def test_the_median_is_solid_and_the_mean_dashed_with_the_computed_values() -> None:
    ax = xv.period_summary(PANEL, "growth")
    result = xv.data.period_summary(PANEL, "growth")
    solid = [line for line in ax.lines if line.get_linestyle() == "-"]
    dashed = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(solid) == len(dashed) == 1
    np.testing.assert_allclose(solid[0].get_ydata(), result.median)
    np.testing.assert_allclose(dashed[0].get_ydata(), result.mean)
    np.testing.assert_allclose(solid[0].get_xdata(), result.positions + 2000)


def test_two_nested_bands_span_the_percentiles_computed() -> None:
    ax = xv.period_summary(PANEL, "growth")
    result = xv.data.period_summary(PANEL, "growth")
    outer, inner = bands(ax)
    assert outer.get_paths()[0].vertices[:, 1].min() == pytest.approx(result.p05.min())
    assert outer.get_paths()[0].vertices[:, 1].max() == pytest.approx(result.p95.max())
    assert inner.get_paths()[0].vertices[:, 1].min() == pytest.approx(result.q1.min())
    assert inner.get_paths()[0].vertices[:, 1].max() == pytest.approx(result.q3.max())
    assert inner.get_alpha() > outer.get_alpha()  # the middle half is the darker one


def test_the_lines_are_named_at_their_end_and_the_note_names_the_bands() -> None:
    ax = xv.period_summary(PANEL, "growth")
    written = [t.get_text() for t in ax.texts]
    assert "median" in written and "mean" in written
    assert "bands: 25th to 75th and 5th to 95th percentile of all units" in written
    fr = [t.get_text() for t in xv.period_summary(PANEL, "growth", lang="fr").texts]
    assert "médiane" in fr and "moyenne" in fr


def test_the_axes_and_the_title_follow_the_variable() -> None:
    ax = xv.period_summary(PANEL, "growth")
    assert (ax.get_xlabel(), ax.get_ylabel()) == ("year", "growth")
    assert ax.get_title() == "growth: centre and spread by period"
    assert xv.period_summary(PANEL, "growth", title="").get_title() == ""


def test_the_time_window_restricts_the_periods() -> None:
    ax = xv.period_summary(PANEL, "growth", time=(2002, 2004))
    (median,) = [line for line in ax.lines if line.get_linestyle() == "-"]
    assert len(median.get_xdata()) == 3


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.period_summary(PANEL, "growth", ax=host) is host
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)


def test_the_theme_and_the_palette_are_applied() -> None:
    ax = xv.period_summary(PANEL, "growth", theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(ax.lines[0].get_color()) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.period_summary(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.period_summary(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

"""The figure ``residual_qq``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = synthetic_panel(25, 12, seed=3)


def points(ax) -> np.ndarray:  # type: ignore[no-untyped-def]
    (cloud,) = ax.collections
    return np.asarray(cloud.get_offsets())


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("residual_qq")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "figure", 1)
    assert "residual_qq" in xv.list_kinds("diagnostics") and spec.gallery


def test_there_are_two_plots_one_overall_and_one_within_on_the_same_scale() -> None:
    fig = xv.residual_qq(PANEL, "growth")
    assert isinstance(fig, Figure) and len(fig.axes) == 2
    titles = [ax.get_title() for ax in fig.axes]
    assert titles == ["Overall", "Within units"]
    first, second = fig.axes
    assert first.get_xlim() == second.get_xlim() and first.get_ylim() == second.get_ylim()
    assert first.get_xlim()[0] == -first.get_xlim()[1]  # centred on 0
    assert first.get_box_aspect() == 1.0  # a square: the reference line is at 45 degrees


def test_the_points_are_the_computed_quantiles() -> None:
    fig = xv.residual_qq(PANEL, "growth")
    result = data.residual_qq(PANEL, "growth")
    for ax, part in zip(fig.axes, result.panels, strict=True):
        cloud = points(ax)
        np.testing.assert_allclose(cloud[:, 0], part.theoretical)
        np.testing.assert_allclose(cloud[:, 1], part.sample)
        assert len(cloud) == part.n  # 250 residuals: all are drawn


def test_a_line_of_slope_one_through_the_origin_is_the_reference() -> None:
    fig = xv.residual_qq(PANEL, "growth")
    for ax in fig.axes:
        (line,) = ax.lines
        assert tuple(line._xy1) == (0.0, 0.0) and line._slope == 1.0  # type: ignore[attr-defined]
        assert to_hex(line.get_color()) == get_theme("paper").muted


def test_each_plot_gives_its_count_its_moments_and_the_test() -> None:
    fig = xv.residual_qq(PANEL, "growth")
    result = data.residual_qq(PANEL, "growth")
    for ax, part in zip(fig.axes, result.panels, strict=True):
        (text,) = [t.get_text() for t in ax.texts]
        assert text.startswith(f"n = {part.n}\nskewness {part.skewness:.2f}\n")
        assert f"excess kurtosis {part.excess_kurtosis:.2f}" in text
        assert text.endswith(
            "Jarque-Bera p " + ("< 0.001" if part.pvalue < 0.001 else f"= {part.pvalue:.3f}")
        )


def test_the_points_take_the_first_colour_and_the_axes_are_named() -> None:
    fig = xv.residual_qq(PANEL, "growth", palette="okabe_ito")
    first, second = fig.axes
    assert to_hex(first.collections[0].get_facecolor()[0][:3]).upper() == "#E69F00"
    assert first.get_xlabel() == second.get_xlabel() == "Normal quantiles"
    assert first.get_ylabel() == "Standardised residuals"
    assert fig._suptitle.get_text() == "Normality of the residuals growth"


def test_the_french_version_names_the_axes_and_writes_the_numbers_with_a_comma() -> None:
    fig = xv.residual_qq(PANEL, "growth", lang="fr")
    first = fig.axes[0]
    assert first.get_title() == "Globaux" and fig.axes[1].get_title() == "Au sein des unités"
    assert first.get_xlabel() == "Quantiles de la loi normale"
    assert first.get_ylabel() == "Résidus standardisés"
    (text,) = [t.get_text() for t in first.texts]
    assert "asymétrie" in text and "kurtosis excédentaire" in text and "." not in text
    assert fig._suptitle.get_text() == "Normalité des résidus growth"
    assert xv.residual_qq(PANEL, "growth", title="")._suptitle is None


def test_a_large_sample_is_thinned_to_1500_small_points() -> None:
    rng = np.random.default_rng(1)
    import pandas as pd
    import pyxtpanel as xt

    frame = pd.DataFrame(
        {"id": np.repeat(range(40), 100), "t": np.tile(range(100), 40), "e": rng.normal(size=4000)}
    )
    fig = xv.residual_qq(xt.xtset(frame, "id", "t"), "e")
    for ax in fig.axes:
        assert len(points(ax)) == 1_500 and list(ax.collections[0].get_sizes()) == [4.0]


def test_the_time_window_reaches_the_computation() -> None:
    fig = xv.residual_qq(PANEL, "growth", time=(2002, 2005))
    assert (
        len(points(fig.axes[0])) == data.residual_qq(PANEL, "growth", time=(2002, 2005)).overall.n
    )


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'variable' is required"):
        xv.residual_qq(PANEL)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.residual_qq(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.residual_qq(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

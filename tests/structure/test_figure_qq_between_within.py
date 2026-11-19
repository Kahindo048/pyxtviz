"""The figure ``qq_between_within``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(30, 10, drop=0.1, seed=3)


def points(ax) -> np.ndarray:  # type: ignore[no-untyped-def]
    (cloud,) = ax.collections
    return np.asarray(cloud.get_offsets())


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("qq_between_within")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "figure", 2)
    assert spec.relies_on == ("between", "within", "jarque_bera") and spec.gallery


def test_there_are_two_square_plots_on_the_same_scale() -> None:
    fig = xv.qq_between_within(PANEL, "growth")
    assert isinstance(fig, Figure) and len(fig.axes) == 2
    assert [ax.get_title() for ax in fig.axes] == ["Between units", "Within units"]
    first, second = fig.axes
    assert first.get_xlim() == second.get_xlim() == first.get_ylim()
    assert first.get_box_aspect() == 1.0


def test_the_points_are_the_computed_quantiles() -> None:
    fig = xv.qq_between_within(PANEL, "growth")
    result = data.qq_between_within(PANEL, "growth")
    for ax, part in zip(fig.axes, result.panels, strict=True):
        cloud = points(ax)
        np.testing.assert_allclose(cloud[:, 0], part.theoretical)
        np.testing.assert_allclose(cloud[:, 1], part.sample)
        (line,) = ax.lines
        assert tuple(line._xy1) == (0.0, 0.0) and line._slope == 1.0  # type: ignore[attr-defined]
    assert len(points(fig.axes[0])) == 30


def test_each_plot_gives_its_count_its_moments_and_the_test() -> None:
    fig = xv.qq_between_within(PANEL, "growth")
    result = data.qq_between_within(PANEL, "growth")
    for ax, part in zip(fig.axes, result.panels, strict=True):
        (text,) = [t.get_text() for t in ax.texts]
        assert text.startswith(f"n = {part.n}\nskewness {part.skewness:.2f}\n")
        assert text.endswith(
            "Jarque-Bera p " + ("< 0.001" if part.pvalue < 0.001 else f"= {part.pvalue:.3f}")
        )


def test_the_axes_and_the_title_are_named() -> None:
    fig = xv.qq_between_within(PANEL, "growth")
    first, _ = fig.axes
    assert first.get_xlabel() == "Normal quantiles" and first.get_ylabel() == "Standardised values"
    assert fig._suptitle.get_text() == "Normality of growth: unit means and deviations"


def test_the_french_version_names_the_axes_and_writes_the_numbers_with_a_comma() -> None:
    fig = xv.qq_between_within(PANEL, "growth", lang="fr")
    first, second = fig.axes
    assert first.get_title() == "Entre unités" and second.get_title() == "Au sein des unités"
    assert first.get_ylabel() == "Valeurs standardisées"
    (text,) = [t.get_text() for t in first.texts]
    assert "asymétrie" in text and "." not in text
    assert xv.qq_between_within(PANEL, "growth", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.qq_between_within(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.qq_between_within(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

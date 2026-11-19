"""The style of a cloud of points follows its size (C.2.5)."""

from __future__ import annotations

import io
import time

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PathCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz.draw.points import (
    MIN_ALPHA,
    RASTERISE_FROM,
    SMALL_CLOUD,
    STAMP_FROM,
    draw_cloud,
    point_style,
)


def test_a_small_cloud_keeps_the_large_opaque_markers() -> None:
    style = point_style(SMALL_CLOUD)
    assert (style.size, style.alpha, style.rasterized) == (14.0, 0.8, False)


def test_a_larger_cloud_has_small_markers_and_a_vector_drawing_until_the_threshold() -> None:
    style = point_style(SMALL_CLOUD + 1)
    assert style.size == 4.0 and style.alpha == 0.8
    assert point_style(RASTERISE_FROM - 1).rasterized is False
    assert point_style(RASTERISE_FROM).rasterized is True


def test_the_opacity_never_rises_with_the_number_of_points_and_has_a_floor() -> None:
    alphas = [point_style(n).alpha for n in (10, 400, 1_600, 5_000, 50_000, 1_000_000)]
    assert alphas == sorted(alphas, reverse=True)
    assert alphas[-1] == MIN_ALPHA and alphas[2] == pytest.approx(0.8)
    assert point_style(6_400).alpha == pytest.approx(0.4)  # four times denser, half as opaque


def test_the_between_panel_of_a_small_panel_is_not_rasterised() -> None:
    fig = xv.scatter(synthetic_panel(12, 6), "income", "growth")
    clouds = [c for ax in fig.axes for c in ax.collections if isinstance(c, PathCollection)]
    assert clouds and not any(c.get_rasterized() for c in clouds)


def test_a_large_within_cloud_is_rasterised_and_translucent_but_the_fit_stays_vector() -> None:
    fig = xv.scatter(synthetic_panel(1_500, 8), "income", "growth", part="within")
    (ax,) = fig.axes
    (cloud,) = [c for c in ax.collections if isinstance(c, PathCollection)]
    assert cloud.get_rasterized() is True
    assert cloud.get_alpha() < 0.8
    assert not any(line.get_rasterized() for line in ax.lines)  # the fitted line


def test_a_large_cloud_makes_a_small_vector_file(tmp_path: object) -> None:
    from pathlib import Path

    assert isinstance(tmp_path, Path)
    fig = xv.scatter(synthetic_panel(5_000, 10), "income", "growth", part="within")  # 50 000 points
    written = xv.save_figure(fig, tmp_path / "cloud", formats=(".pdf",))
    # measured with matplotlib on 50 000 points: 55 kB rasterised, 773 kB with one marker per point
    assert written[0].stat().st_size < 300_000
    assert matplotlib.rcParams["savefig.format"]  # nothing was left half-set


def test_a_cloud_is_a_collection_until_it_is_huge_and_then_one_line_of_markers() -> None:
    rng = np.random.default_rng(0)
    for n, kind in ((STAMP_FROM - 1, PathCollection), (STAMP_FROM, Line2D)):
        ax = Figure().subplots()
        style = point_style(n)
        artist = draw_cloud(ax, rng.normal(size=n), rng.normal(size=n), style, color="#0072b2")
        assert isinstance(artist, kind) and artist.get_alpha() == style.alpha
        assert artist.get_rasterized() is True
    assert artist.get_markersize() == pytest.approx(2.0)  # diameter of a marker of area 4
    assert artist.get_linestyle() == "None" and artist.get_markeredgewidth() == 0
    assert len(artist.get_xdata()) == STAMP_FROM


def test_a_huge_cloud_is_drawn_in_a_few_seconds() -> None:
    n = 1_000_000
    rng = np.random.default_rng(1)
    fig = Figure(figsize=(4, 3.4), dpi=100)
    ax = fig.subplots()
    draw_cloud(ax, rng.normal(size=n), rng.normal(size=n), point_style(n), color="#0072b2")
    start = time.perf_counter()
    fig.savefig(io.BytesIO(), format="png")
    assert time.perf_counter() - start < 10.0  # a path collection needs about half a minute

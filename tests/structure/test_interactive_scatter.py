"""The interactive figure ``scatter``: what is drawn, compared with the computation (plan M.2.1)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.interactive import _canvas  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def clouds(fig):  # type: ignore[no-untyped-def]
    return [t for t in fig.data if t.mode == "markers"]


def fits(fig):  # type: ignore[no-untyped-def]
    return [t for t in fig.data if t.mode == "lines"]


def test_it_draws_a_between_and_a_within_cloud_with_their_computed_points() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    data = xv.data.scatter(PANEL, "income", "growth")
    between, within = clouds(fig)
    np.testing.assert_allclose(np.asarray(between.x, dtype=float), data.between.x)
    np.testing.assert_allclose(np.asarray(between.y, dtype=float), data.between.y)
    np.testing.assert_allclose(np.asarray(within.x, dtype=float), data.within.x)
    assert len(fits(fig)) == 2


def test_the_line_of_each_panel_is_the_least_squares_line_of_the_computation() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    data = xv.data.scatter(PANEL, "income", "growth")
    for line, part in zip(fits(fig), (data.between, data.within), strict=True):
        x, y = np.asarray(line.x, dtype=float), np.asarray(line.y, dtype=float)
        assert (y[1] - y[0]) / (x[1] - x[0]) == pytest.approx(part.slope)
        assert y[0] == pytest.approx(part.intercept + part.slope * x[0])


def test_the_slope_and_the_number_of_points_are_written_on_each_panel() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    data = xv.data.scatter(PANEL, "income", "growth")
    notes = [a.text for a in fig.layout.annotations if "slope" in a.text]
    assert len(notes) == 2
    assert f"n = {data.between.x.size}" in notes[0] and f"n = {data.within.x.size}" in notes[1]


def test_each_panel_is_titled_and_its_axes_are_named() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    mpl = xv.scatter(PANEL, "income", "growth")
    titles = [a.text for a in fig.layout.annotations if "slope" not in a.text]
    assert titles == [ax.get_title() for ax in mpl.axes]
    assert fig.layout.xaxis.title.text == mpl.axes[0].get_xlabel()
    assert fig.layout.xaxis2.title.text == mpl.axes[1].get_xlabel()
    assert fig.layout.yaxis.title.text == mpl.axes[0].get_ylabel() == "growth"


@pytest.mark.parametrize(("part", "traces"), [("between", 2), ("within", 2), ("both", 4)])
def test_the_part_chooses_how_many_panels_are_drawn(part: str, traces: int) -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth", part=part)
    assert len(fig.data) == traces
    assert len(xv.scatter(PANEL, "income", "growth", part=part).axes) == traces // 2


def test_a_part_that_is_not_one_is_refused_as_in_the_matplotlib_figure() -> None:
    with pytest.raises(VizError) as interactive:
        xv.interactive.scatter(PANEL, "income", "growth", part="across")
    with pytest.raises(VizError) as plain:
        xv.scatter(PANEL, "income", "growth", part="across")
    assert str(interactive.value) == str(plain.value)


def test_a_large_cloud_is_drawn_with_webgl_and_a_small_one_is_not(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert {t.type for t in clouds(xv.interactive.scatter(PANEL, "income", "growth"))} == {
        "scatter"
    }
    monkeypatch.setattr(_canvas, "WEBGL_FROM", 10)
    fig = xv.interactive.scatter(PANEL, "income", "growth", part="within")
    assert {t.type for t in clouds(fig)} == {"scattergl"}


def test_the_points_take_the_first_two_colours_of_the_theme_or_the_palette() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth", palette=["#112233", "#445566"])
    assert [t.marker.color for t in clouds(fig)] == ["#112233", "#445566"]


def test_the_values_are_shown_when_the_pointer_is_over_a_point_in_the_language_asked_for() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    assert all("income" in t.hovertemplate and "growth" in t.hovertemplate for t in clouds(fig))
    french = xv.interactive.scatter(PANEL, "income", "growth", lang="fr")
    assert "Entre" in [a.text for a in french.layout.annotations][0]


def test_a_very_large_cloud_is_a_sample_that_says_so_and_keeps_the_extent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = xv.data.scatter(PANEL, "income", "growth")
    limit = 50  # the between cloud has 30 points, the within cloud more than 200
    monkeypatch.setattr(_canvas, "MAX_CLOUD_POINTS", limit)
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    between, within = clouds(fig)
    assert len(between.x) == data.between.x.size  # under the limit: every point
    assert limit - 4 <= len(within.x) <= limit
    pairs = set(zip(data.within.x.tolist(), data.within.y.tolist(), strict=True))
    drawn = zip(np.asarray(within.x).tolist(), np.asarray(within.y).tolist(), strict=True)
    assert set(drawn) <= pairs  # points of the data, x and y kept together
    for values, computed in ((within.x, data.within.x), (within.y, data.within.y)):
        assert np.min(values) == np.min(computed) and np.max(values) == np.max(computed)
    notes = [a.text for a in fig.layout.annotations if "points drawn" in a.text]
    assert notes == [f"{len(within.x)} of {data.within.x.size} points drawn (seed 0)"]
    line, part = fits(fig)[1], data.within  # the line is still that of every point
    x, y = np.asarray(line.x, dtype=float), np.asarray(line.y, dtype=float)
    assert (y[1] - y[0]) / (x[1] - x[0]) == pytest.approx(part.slope)
    again = clouds(xv.interactive.scatter(PANEL, "income", "growth"))[1]
    np.testing.assert_array_equal(np.asarray(again.x), np.asarray(within.x))
    french = xv.interactive.scatter(PANEL, "income", "growth", lang="fr")
    assert any("points sur" in a.text for a in french.layout.annotations)


def test_a_small_cloud_says_nothing_about_a_sample() -> None:
    fig = xv.interactive.scatter(PANEL, "income", "growth")
    assert not [a.text for a in fig.layout.annotations if "points drawn" in a.text]

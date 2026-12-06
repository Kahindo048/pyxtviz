"""Bands, maps of a grid and group colours (C.4.2): what is drawn, on a figure of the tests."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from _compat import labels_on_bottom
from pyxtviz.draw.annotate import corner_note, legend_below
from pyxtviz.draw.bands import draw_band, draw_line_with_band
from pyxtviz.draw.groups import MAX_COLOURED, group_colors
from pyxtviz.draw.heat import draw_heat

NAN = np.nan
PALETTE = ["#0072b2", "#d55e00", "#009e73", "#cc79a7"]


def test_a_band_is_left_open_where_a_bound_is_missing() -> None:
    ax = Figure().subplots()
    band = draw_band(
        ax,
        np.arange(5.0),
        np.array([0.0, 1.0, NAN, 1.0, 0.0]),
        np.array([2.0, 3.0, 3.0, 3.0, 2.0]),
        color="#0072b2",
    )
    assert len(band.get_paths()) == 2  # two pieces, one on each side of the gap
    assert band.get_alpha() == pytest.approx(0.18)


def test_a_line_and_its_band_share_a_colour_and_the_band_is_below_the_line() -> None:
    ax = Figure().subplots()
    x = np.arange(4.0)
    line, band = draw_line_with_band(
        ax, x, x + 1, x, x + 2, color="#d55e00", linewidth=1.5, zorder=4
    )
    assert line.get_color() == "#d55e00" and line.get_linewidth() == 1.5
    assert band.get_zorder() < line.get_zorder() == 4
    assert line.get_ydata().tolist() == [1.0, 2.0, 3.0, 4.0]


def test_the_last_panel_of_each_column_carries_the_tick_labels_even_in_a_partial_row() -> None:
    from pyxtviz.draw.facets import small_multiples

    fig = Figure()
    shown, every = small_multiples(fig, 6, max_columns=4)  # 4 panels, then 2, then 2 spare
    labelled = [labels_on_bottom(ax) for ax in shown]
    # panels 0 and 1 have one below (4 and 5); panels 2, 3, 4 and 5 are the last of their column
    assert labelled == [False, False, True, True, True, True]
    assert [ax.get_visible() for ax in every] == [True] * 6 + [False] * 2


def test_a_small_grid_is_drawn_cell_for_cell() -> None:
    ax = Figure().subplots()
    grid = np.arange(12.0).reshape(4, 3)
    image, reduced = draw_heat(ax, grid, cmap="viridis")
    assert not reduced.reduced and image.get_array().shape == (4, 3)
    assert tuple(image.get_extent()) == (-0.5, 2.5, 3.5, -0.5)


def test_a_tall_grid_is_summarised_but_the_axis_stays_in_units() -> None:
    ax = Figure().subplots()
    grid = np.random.default_rng(2).normal(size=(5_000, 6))
    image, reduced = draw_heat(ax, grid, cmap="viridis", max_rows=1_000)
    assert reduced.reduced and image.get_array().shape == (1_000, 6)
    assert tuple(image.get_extent()) == (
        -0.5,
        5.5,
        4_999.5,
        -0.5,
    )  # the rows are still the 5 000 units


def test_missing_cells_take_the_colour_given_and_the_colour_map_is_not_modified() -> None:
    import matplotlib

    ax = Figure().subplots()
    grid = np.array([[1.0, NAN], [2.0, 3.0]])
    image, _ = draw_heat(ax, grid, cmap="viridis", bad="#cccccc")
    assert image.cmap(np.ma.masked)[:3] == pytest.approx((0.8, 0.8, 0.8))
    assert matplotlib.colormaps["viridis"](np.ma.masked)[3] == 0.0  # the shared map is untouched


def test_groups_take_the_palette_in_order() -> None:
    colours = group_colors(3, PALETTE, pooled="#999999", missing="#dddddd")
    assert colours.colors == tuple(PALETTE[:3])
    assert colours.n_coloured == 3 and colours.n_pooled == 0 and colours.pooled is None


def test_the_groups_beyond_the_palette_share_a_grey() -> None:
    colours = group_colors(7, PALETTE, pooled="#999999", missing="#dddddd")
    assert colours.colors == (*PALETTE, "#999999", "#999999", "#999999")
    assert colours.n_coloured == 4 and colours.n_pooled == 3 and colours.pooled == "#999999"


def test_the_limit_caps_the_coloured_groups() -> None:
    palette = [f"#00000{i}" for i in range(9)] + ["#ffffff"] * 3
    assert group_colors(20, palette, pooled="#999999", missing="#ddd").n_coloured == MAX_COLOURED
    assert group_colors(20, palette, pooled="#999999", missing="#ddd", limit=2).n_coloured == 2


def test_the_colour_of_a_row_follows_its_group_and_a_missing_group_has_its_own() -> None:
    colours = group_colors(2, PALETTE, pooled="#999999", missing="#dddddd")
    assert colours.of(np.array([1, 0, -1, 1])) == [PALETTE[1], PALETTE[0], "#dddddd", PALETTE[1]]


@pytest.mark.parametrize(("n", "palette", "limit"), [(-1, PALETTE, 8), (2, [], 8), (2, PALETTE, 0)])
def test_nonsense_arguments_are_refused(n: int, palette: list[str], limit: int) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        group_colors(n, palette, pooled="#999", missing="#ddd", limit=limit)


def test_a_long_note_in_a_corner_is_wrapped_to_the_width_of_its_axes() -> None:
    fig = Figure(figsize=(8, 3), dpi=100)
    ax = fig.subplots()
    note = corner_note(ax, "a rather long note " * 8, color="#555555")
    fig.canvas.draw()
    assert note.get_wrap() and note.get_text() == "a rather long note " * 8
    assert note.get_window_extent().width <= ax.get_window_extent().width + 1.0
    assert "\n" in note._get_wrapped_text()


def test_a_key_under_the_axes_follows_the_font_and_stays_below_the_label() -> None:
    for size in (8, 20):
        fig = Figure(figsize=(6, 4), dpi=100)
        FigureCanvasAgg(fig)
        fig.subplots_adjust(bottom=0.35)
        with matplotlib.rc_context({"axes.labelsize": size}):
            ax = fig.subplots()
            ax.set_xlabel("year")
            patches = [Patch(color="#0072b2", label="treated"), Patch(label="never")]
            key = legend_below(ax, patches)
            fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        assert [t.get_text() for t in key.get_texts()] == ["treated", "never"]
        assert key.get_window_extent(renderer).y1 <= ax.xaxis.label.get_window_extent(renderer).y0

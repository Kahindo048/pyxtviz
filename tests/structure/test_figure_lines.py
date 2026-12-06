"""The figure ``lines``: what is drawn, compared with the computation and with pandas (D.1.3).

The tests of the figure in ``pyxtpanel`` are moved here with their data; the options that are new
(``sample`` and its old name, the theme, ``time``, the choice of the variable) are tested too.
"""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = unbalanced_panel()
BLUE, ORANGE, GREY = "#2a78d6", "#eb6834", "#8a8985"


def texts(fig: Figure) -> list[str]:
    return [t.get_text() for ax in fig.axes for t in ax.texts] + [
        ax.get_title(loc) for ax in fig.axes for loc in ("center", "left")
    ]


def test_the_figure_is_declared_in_its_family_with_the_old_arguments_and_stata() -> None:
    spec = xv.kind_info("lines")
    assert (spec.family, spec.level, spec.wave, spec.stata) == ("dynamics", "figure", 0, "xtline")
    assert spec.aliases == {"n_units": "sample"} and spec.default_sample == 12
    assert "lines" in xv.list_kinds("dynamics")


def test_it_returns_a_figure_and_is_reached_by_name_and_as_a_function() -> None:
    fig = xv.lines(PANEL, "x")
    assert isinstance(fig, Figure)
    by_name = xv.plot(PANEL, "lines", variable="x")
    assert len(by_name.axes) == 1 and len(by_name.axes[0].lines) == len(fig.axes[0].lines)


def test_the_lines_are_the_computed_trajectories_and_the_period_mean() -> None:
    fig = xv.lines(PANEL, "x", sample=5, seed=3, highlight=[1])
    data = xv.data.lines(PANEL, "x", sample=5, seed=3, highlight=[1])
    drawn = fig.axes[0].lines
    assert len(drawn) == len(data.lines) + 1  # the units and the mean
    for line, unit in zip(drawn[:-1], data.lines, strict=True):
        np.testing.assert_array_equal(line.get_ydata(), unit.broken()[1])
    expected = PANEL.frame.groupby("t")["x"].mean().to_numpy()
    np.testing.assert_allclose(drawn[-1].get_ydata(), expected)
    assert drawn[-1].get_linestyle() == "--"
    assert f"{data.selection.n_shown} of 14 units (seed 3)" in texts(fig)


def test_the_old_name_of_the_sample_size_still_works() -> None:
    old, new = xv.lines(PANEL, "x", n_units=4, seed=2), xv.lines(PANEL, "x", sample=4, seed=2)
    assert len(old.axes[0].lines) == len(new.axes[0].lines) == 5
    with pytest.raises(VizError, match="former name"):
        xv.lines(PANEL, "x", n_units=4, sample=4)


def test_highlighted_units_are_coloured_and_named_and_the_others_are_grey() -> None:
    fig = xv.lines(PANEL, "x", sample=14, highlight=[2, 4], mean=False)
    colours = {matplotlib.colors.to_hex(line.get_color()) for line in fig.axes[0].lines}
    assert colours == {GREY, BLUE, ORANGE}
    names = [t.get_text() for t in fig.axes[0].texts if t.get_text() in ("2", "4")]
    assert sorted(names) == ["2", "4"]
    assert "14 of 14" not in " ".join(texts(fig))  # all units drawn: no sample note


def test_the_mean_is_left_out_on_request() -> None:
    fig = xv.lines(PANEL, "x", sample=3, mean=False)
    assert len(fig.axes[0].lines) == 3 and not any("mean" in t for t in texts(fig))


def test_a_calendar_gap_breaks_the_drawn_line() -> None:
    frame = pd.DataFrame({"id": [1, 1, 1, 1], "t": [1, 2, 4, 5], "x": [1.0, 2, 3, 4]})
    fig = xv.lines(xt.xtset(frame, "id", "t"), "x", mean=False)
    (line,) = fig.axes[0].lines
    assert np.isnan(line.get_ydata()).tolist() == [False, False, True, False, False]
    assert np.asarray(line.get_xdata()).tolist() == [1, 2, 2, 4, 5]


def test_small_multiples_draw_one_panel_per_unit_and_hide_the_spare_ones() -> None:
    fig = xv.lines(PANEL, "x", sample=6, panels=True)
    visible = [ax for ax in fig.axes if ax.get_visible()]
    assert len(visible) == 6 and all(len(ax.lines) == 1 for ax in visible)
    assert len(fig.axes) == 8  # 2 rows of 4; two panels are hidden
    assert fig.axes[0].get_ylabel() == "x"
    assert fig._supxlabel is not None and "6 of 14 units" in fig._supxlabel.get_text()


def test_the_height_of_a_grid_follows_its_rows_unless_a_size_is_given() -> None:
    theme = get_theme("paper")
    two_rows = xv.lines(PANEL, "x", sample=6, panels=True)
    assert tuple(two_rows.get_size_inches()) == (theme.width, 1.5 * 2 + 0.6)
    fixed = xv.lines(PANEL, "x", sample=6, panels=True, figsize=(5, 4))
    assert tuple(fixed.get_size_inches()) == (5.0, 4.0)


def test_a_dated_panel_draws_timestamps() -> None:
    frame = pd.DataFrame(
        {
            "id": [1, 1, 1],
            "t": pd.to_datetime(["2020-01-01", "2020-04-01", "2020-07-01"]),
            "x": [1.0, 2, 3],
        }
    )
    fig = xv.lines(xt.xtset(frame, "id", "t"), "x")
    assert np.issubdtype(np.asarray(fig.axes[0].lines[0].get_xdata()).dtype, np.datetime64)


def test_the_time_window_limits_the_axis_to_the_periods_asked_for() -> None:
    fig = xv.lines(PANEL, "x", sample=14, time=(2003, 2005), mean=False)
    for line in fig.axes[0].lines:
        assert set(np.asarray(line.get_xdata()).tolist()) <= {2003, 2004, 2005}


def test_without_a_variable_a_numeric_one_that_changes_is_drawn_with_a_warning() -> None:
    with pytest.warns(Warning, match="chosen among"):
        fig = xv.lines(PANEL)
    assert fig.axes[0].get_ylabel() == "x"


def test_the_title_the_axis_labels_and_the_theme_are_applied() -> None:
    fig = xv.lines(PANEL, "x", title="Paths", theme="dark")
    assert fig._suptitle is not None and fig._suptitle.get_text() == "Paths"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background
    assert fig.axes[0].get_xlabel() == "t" and fig.axes[0].get_ylabel() == "x"
    dark_mean = fig.axes[0].lines[-1]
    assert matplotlib.colors.to_hex(dark_mean.get_color()) == get_theme("dark").ink


def test_a_palette_changes_the_colours_of_the_highlighted_units() -> None:
    fig = xv.lines(PANEL, "x", sample=14, highlight=[1], mean=False, palette="okabe_ito")
    colours = {matplotlib.colors.to_hex(line.get_color()) for line in fig.axes[0].lines}
    assert "#e69f00" in colours and BLUE not in colours


def test_the_french_version_has_french_texts() -> None:
    assert "moyenne de toutes les unités" in texts(xv.lines(PANEL, "x", lang="fr"))
    assert "6 unités sur 14 (graine 0)" in texts(xv.lines(PANEL, "x", sample=6, lang="fr"))


def test_a_bad_call_is_refused_with_the_arguments_of_the_figure() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.lines(PANEL, "x", colour="red")  # type: ignore[call-arg]
    with pytest.raises(VizError, match="lang"):
        xv.lines(PANEL, "x", lang="de")  # type: ignore[arg-type]


def test_no_style_leaks_into_matplotlib(tmp_path: object) -> None:
    before = dict(matplotlib.rcParams)
    fig = xv.lines(PANEL, "x", theme="slides", panels=True, sample=3)
    xv.save_figure(fig, tmp_path / "a.png")  # type: ignore[operator]
    assert dict(matplotlib.rcParams) == before


def test_the_figure_can_be_saved_in_the_three_formats(tmp_path: object) -> None:
    fig = xv.lines(PANEL, "x")
    written = xv.save_figure(fig, tmp_path / "lines", formats=(".png", ".pdf", ".svg"))  # type: ignore[operator]
    assert [p.suffix for p in written] == [".png", ".pdf", ".svg"]
    assert all(p.stat().st_size > 0 for p in written)

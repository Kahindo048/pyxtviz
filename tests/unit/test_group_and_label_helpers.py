"""Helpers shared by the figures of groups: ``pool_groups``, ``group_names``, ``end_labels``."""

from __future__ import annotations

import inspect

import numpy as np
import pandas as pd
import pyxtpanel as xt
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from pyxtviz.data._common import Grouping, resolve_by
from pyxtviz.data._groups import MAX_GROUPS, pool_groups
from pyxtviz.draw.labels import end_labels
from pyxtviz.kinds._options import check_options
from pyxtviz.style.labels import group_names


def grouping(n: int) -> Grouping:
    frame = pd.DataFrame({"id": range(n), "t": 1, "g": [f"g{i:02d}" for i in range(n)]})
    panel = xt.xtset(frame, "id", "t")
    found = resolve_by(panel, panel.arrays([]), "g")
    assert found is not None
    return found


def test_all_the_groups_are_kept_up_to_the_limit() -> None:
    pooled = pool_groups(grouping(MAX_GROUPS), np.arange(1, MAX_GROUPS + 1))
    assert pooled is not None and pooled.pooled == 0 and pooled.n_slots == MAX_GROUPS
    assert pooled.slot.tolist() == list(range(MAX_GROUPS))


def test_the_heaviest_groups_are_kept_in_label_order_and_the_others_gathered() -> None:
    weight = np.array([5, 1, 9, 1, 7, 1, 8, 6, 4, 3])  # ten groups
    pooled = pool_groups(grouping(10), weight)
    assert pooled is not None and pooled.pooled == 2 and pooled.n_slots == 9
    # g01, g03 and g05 weigh 1 each and only one place is left: it goes to the first label, g01
    assert pooled.labels == ("g00", "g01", "g02", "g04", "g06", "g07", "g08", "g09", None)
    assert pooled.slot[3] == pooled.slot[5] == 8
    assert pooled.of(np.array([-1, 2, 3])).tolist() == [-1, 2, 8]


def test_a_group_without_weight_is_dropped_and_nothing_to_draw_gives_none() -> None:
    pooled = pool_groups(grouping(3), np.array([2, 0, 1]))
    assert pooled is not None and pooled.labels == ("g00", "g02") and pooled.slot[1] == -1
    assert pool_groups(grouping(3), np.zeros(3, dtype=int)) is None


def test_the_names_of_the_groups_end_with_the_gathered_ones() -> None:
    assert group_names(("a", 2, None), 4, "en") == ["a", "2", "other groups (4)"]
    assert group_names(("a", None), 3, "fr") == ["a", "autres groupes (3)"]


def test_names_at_the_ends_of_lines_that_meet_are_pushed_apart() -> None:
    fig = Figure(figsize=(6, 4), dpi=100)
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    x = np.arange(5.0)
    lines = [np.full(5, 3.0), np.full(5, 3.0), np.full(5, 3.0), np.array([1.0, 1, 1, 1, np.nan])]
    for y in lines:
        ax.plot(x, y)
    end_labels(ax, x, lines, ["a", "b", "c", "d"], ["k"] * 4, min_gap=10.0)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = [t.get_window_extent(renderer) for t in ax.texts]
    for i, first in enumerate(boxes):
        for second in boxes[i + 1 :]:
            assert not first.overlaps(second)  # the three names at 3.0 are apart
    offsets = [t.xyann[1] for t in ax.texts]
    assert sorted(offsets[:3]) == [-10.0, 0.0, 10.0] and offsets[3] == 0.0


def test_a_line_without_any_value_gets_no_name() -> None:
    fig = Figure()
    ax = fig.subplots()
    end_labels(ax, np.arange(3.0), [np.full(3, np.nan)], ["a"], ["k"])
    assert not ax.texts


def test_a_figure_about_groups_needs_no_variable_but_a_variable_group_needs_something() -> None:
    def about_groups(  # type: ignore[no-untyped-def]
        panel, *, by=None, ax=None, lang=None, theme=None, palette=None, title=None, legend=None
    ):
        return None

    def nothing(  # type: ignore[no-untyped-def]
        panel, *, ax=None, lang=None, theme=None, palette=None, title=None, legend=None
    ):
        return None

    groups = ("variables", "style")
    assert check_options("k", "axes", groups, {}, inspect.signature(about_groups)) == []
    problems = check_options("k", "axes", groups, {}, inspect.signature(nothing))
    assert problems == ["figure 'k': group 'variables' needs one of variable, variables, x, y, by"]

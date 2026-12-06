"""The interactive figure ``small_multiples``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_each_panel_has_the_mean_of_all_the_units_dashed_and_the_unit_over_it() -> None:
    fig = xv.interactive.small_multiples(PANEL, "growth", sample=6, seed=1)
    data = xv.data.small_multiples(PANEL, "growth", sample=6, seed=1)
    assert len(fig.data) == 2 * len(data.lines)
    for mean, unit, line in zip(fig.data[0::2], fig.data[1::2], data.lines, strict=True):
        np.testing.assert_allclose(np.asarray(mean.y, dtype=float), data.mean_values)
        assert mean.line.dash == "dash"
        np.testing.assert_allclose(
            np.asarray(unit.y, dtype=float), line.broken()[1], equal_nan=True
        )
        assert unit.name == str(line.label)


def test_the_panels_are_titled_with_their_unit_and_share_their_axes() -> None:
    fig = xv.interactive.small_multiples(PANEL, "growth", sample=6, seed=1)
    titles = [a.text for a in fig.layout.annotations if a.text.startswith("C")]
    assert titles == [t.name for t in fig.data[1::2]]
    for letter in ("x", "y"):
        masters = {fig.layout[f"{letter}axis{i or ''}"].matches for i in range(1, 7)}
        masters.discard(None)
        assert len(masters) == 1


def test_sort_by_mean_puts_the_highest_mean_first() -> None:
    fig = xv.interactive.small_multiples(PANEL, "growth", sample=6, seed=1, sort="mean")
    data = xv.data.small_multiples(PANEL, "growth", sample=6, seed=1, sort="mean")
    assert [t.name for t in fig.data[1::2]] == [str(line.label) for line in data.lines]
    means = [float(np.nanmean(np.asarray(t.y, dtype=float))) for t in fig.data[1::2]]
    assert means == sorted(means, reverse=True)


def test_a_highlighted_unit_is_in_colour_in_its_line_and_in_its_title() -> None:
    fig = xv.interactive.small_multiples(PANEL, "growth", sample=6, highlight=["C03"])
    lines = fig.data[1::2]
    colours = {t.name: t.line.color for t in lines}
    assert colours["C03"] != get_theme("paper").colors[0]
    assert len({c for n, c in colours.items() if n != "C03"}) == 1
    title = next(a for a in fig.layout.annotations if a.text == "C03")
    assert title.font.color == colours["C03"]


def test_the_note_names_the_dashed_line_and_the_sample_and_the_figure_has_a_title() -> None:
    fig = xv.interactive.small_multiples(PANEL, "growth", sample=6, seed=1)
    notes = [a.text for a in fig.layout.annotations if "mean" in a.text]
    assert any(
        n.startswith("dashed: mean of all units") and "6 of 30 units (seed 1)" in n for n in notes
    )
    assert fig.layout.title.text
    assert fig.layout.height == 144 * 2 + 100  # 6 panels: 2 rows


def test_an_unknown_sort_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.small_multiples(PANEL, "growth", sort="alphabet")

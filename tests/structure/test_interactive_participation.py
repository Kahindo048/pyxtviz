"""The interactive figure ``participation``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 10, drop=0.1)


def test_a_cell_is_drawn_exactly_where_the_unit_is_observed() -> None:
    fig = xv.interactive.participation(PANEL)
    data = xv.data.participation(PANEL)
    (heat,) = fig.data
    assert np.array_equal(~np.isnan(np.asarray(heat.z, dtype=float)), data.present)
    assert list(heat.y) == [str(u) for u in data.labels]
    assert len(heat.x) == data.positions.size


def test_it_is_the_map_of_the_matplotlib_figure() -> None:
    fig = xv.interactive.participation(PANEL)
    axes = xv.participation(PANEL)
    assert fig.layout.xaxis.title.text == axes.get_xlabel() == "year"
    assert fig.layout.yaxis.title.text == axes.get_ylabel() == "Units"


def test_the_pointer_gives_the_unit_and_the_period_and_the_unobserved_cells_say_nothing() -> None:
    (heat,) = xv.interactive.participation(PANEL).data
    assert heat.hovertemplate.startswith("%{y}<br>%{x}") and heat.hoverongaps is False


def test_the_note_gives_the_patterns_and_the_share_of_observed_cells() -> None:
    fig = xv.interactive.participation(PANEL)
    assert any(
        "16 patterns" in a.text and "cells observed" in a.text for a in fig.layout.annotations
    )
    french = xv.interactive.participation(PANEL, lang="fr")
    assert any("motifs" in a.text for a in french.layout.annotations)


def test_the_cells_not_observed_show_the_grey_of_the_theme() -> None:
    fig = xv.interactive.participation(PANEL, theme="paper")
    assert fig.layout.plot_bgcolor == get_theme("paper").grid

"""The figure ``level_shifts``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.container import BarContainer
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("level_shifts")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "figure", 3)
    assert spec.relies_on == ("level_shifts",) and spec.gallery[0].kwargs == {"threshold": 1.2}


def test_the_bars_are_the_shares_of_the_units_that_weigh_most() -> None:
    fig = xv.level_shifts(PANEL, "growth", threshold=1.2)
    result = data.level_shifts(PANEL, "growth", threshold=1.2)
    left, _ = fig.axes
    (bars,) = [c for c in left.containers if isinstance(c, BarContainer)]
    np.testing.assert_allclose([b.get_width() for b in bars], 100 * result.share)
    assert [t.get_text() for t in left.get_yticklabels()] == list(result.share_labels)
    dotted = [line for line in left.lines if line.get_linestyle() == ":"]
    assert dotted[0].get_xdata()[0] == pytest.approx(100.0 / result.n_scored)


def test_the_dots_are_the_shifts_of_the_flagged_units_with_their_period() -> None:
    fig = xv.level_shifts(PANEL, "growth", threshold=1.2)
    result = data.level_shifts(PANEL, "growth", threshold=1.2)
    _, right = fig.axes
    (dots,) = right.collections[1:]  # the first collection holds the stems
    np.testing.assert_allclose(np.asarray(dots.get_offsets())[:, 0], result.shift)
    assert [t.get_text() for t in right.texts] == [str(2000 + p) for p in result.shift_period]
    assert [t.get_text() for t in right.get_yticklabels()] == list(result.shift_labels)


def test_the_panels_say_how_many_units_are_influential_and_shifted() -> None:
    fig = xv.level_shifts(PANEL, "growth", threshold=1.2)
    result = data.level_shifts(PANEL, "growth", threshold=1.2)
    left, right = fig.axes
    assert (
        left.get_title(loc="left") == f"Units that weigh most ({result.n_influential} influential)"
    )
    assert right.get_title(loc="left") == f"Level shifts ({result.n_flagged} units)"
    assert fig._suptitle.get_text() == "growth: level shifts and weight of the units"


def test_a_threshold_nobody_exceeds_says_so_on_the_right() -> None:
    fig = xv.level_shifts(PANEL, "growth", threshold=1e6)
    _, right = fig.axes
    assert not right.axison
    assert right.texts[0].get_text() == "No unit has a level shift beyond 1e+06"


def test_the_french_version_names_the_panels_in_french() -> None:
    fig = xv.level_shifts(PANEL, "growth", threshold=1.2, lang="fr")
    left, right = fig.axes
    assert left.get_xlabel() == "Part de la variation intra-unité (%)"
    assert right.get_xlabel() == "Changement de niveau"
    assert xv.level_shifts(PANEL, "growth", title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="give a whole number of periods"):
        xv.level_shifts(PANEL, "growth", window=1)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.level_shifts(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.level_shifts(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before
    assert isinstance(xv.level_shifts(PANEL, "growth"), Figure)

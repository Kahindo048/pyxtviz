"""The computation behind ``hexbin_big``: against ``matplotlib`` and by hand."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.figure import Figure

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.hexbin_big import GRIDSIZE, hexbin_counts

matplotlib.use("Agg")

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.hexbin_big(PANEL, "income", "growth").x_name == "income"
    assert "hexbin_big" in data.computation_names()


def test_the_counts_are_those_of_matplotlibs_hexbin() -> None:
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=5_000), rng.normal(size=5_000) * 2 + 0.5 * rng.normal(size=5_000)
    for gridsize in (10, 25, 40):
        cx, cy, count, _, _ = hexbin_counts(x, y, gridsize)
        collection = Figure().subplots().hexbin(x, y, gridsize=gridsize)
        theirs = {
            (round(float(px), 6), round(float(py), 6)): int(n)
            for (px, py), n in zip(collection.get_offsets(), collection.get_array(), strict=True)
            if n > 0
        }
        ours = {
            (round(float(px), 6), round(float(py), 6)): int(n)
            for px, py, n in zip(cx, cy, count, strict=True)
        }
        assert ours == theirs


def test_every_point_is_counted_once() -> None:
    result = data.hexbin_big(PANEL, "income", "growth")
    assert (
        int(result.count.sum())
        == result.n_obs
        == int(PANEL.frame[["income", "growth"]].notna().all(axis=1).sum())
    )
    assert (result.count > 0).all()


def test_the_points_of_a_cell_written_by_hand_fall_in_it() -> None:
    # the extremes (0, 0) and (10, 10) set the lattice (hexagons 1 wide, 2 high); the cell centred
    # on (5.5, 5) holds the three points that are close to it
    x = np.array([0.0, 10.0, 5.5, 5.51, 5.49])
    y = np.array([0.0, 10.0, 5.0, 5.01, 4.99])
    _, _, count, _, _ = hexbin_counts(x, y, 10)
    assert int(count.sum()) == 5 and sorted(count.tolist())[-1] == 3


def test_a_time_window_counts_the_rows_of_those_periods() -> None:
    narrow = data.hexbin_big(PANEL, "income", "growth", time=(2000, 2003))
    assert narrow.n_obs < data.hexbin_big(PANEL, "income", "growth").n_obs


def test_the_correlation_and_the_default_gridsize_are_those_of_the_points() -> None:
    result = data.hexbin_big(PANEL, "income", "growth")
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    assert result.correlation == pytest.approx(np.corrcoef(frame["income"], frame["growth"])[0, 1])
    assert result.width == pytest.approx(np.ptp(frame["income"]) / GRIDSIZE, rel=1e-6)


def test_the_frame_has_a_row_per_hexagon() -> None:
    frame = data.hexbin_big(PANEL, "income", "growth").to_frame()
    assert frame.columns.tolist() == ["x", "y", "count"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of hexagons from 5 to 500"):
        data.hexbin_big(PANEL, "income", "growth", gridsize=2)
    with pytest.raises(VizError, match="donnez un nombre entier d'hexagones"):
        data.hexbin_big(PANEL, "income", "growth", gridsize=1000, lang="fr")
    one = xt.xtset(pd.DataFrame({"id": [1], "t": [1], "x": [1.0], "y": [2.0]}), "id", "t")
    with pytest.raises(VizError, match=r"only 1 row\(s\) have both 'x' and 'y'"):
        data.hexbin_big(one, "x", "y")

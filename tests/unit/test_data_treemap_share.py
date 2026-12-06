"""The computation behind ``treemap_share``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.treemap_share import MAX_UNITS

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Four units in two groups, 2 periods; the shares of the last period are 40, 30, 20, 10 %."""
    rows = [("a", 1, "g1", 5.0), ("a", 2, "g1", 40.0), ("b", 1, "g1", 5.0), ("b", 2, "g1", 30.0)]
    rows += [("c", 1, "g2", 5.0), ("c", 2, "g2", 20.0), ("d", 1, "g2", 5.0), ("d", 2, "g2", 10.0)]
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "g", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.treemap_share(PANEL, "output").variable == "output"
    assert "treemap_share" in data.computation_names()


def test_the_shares_and_the_areas_are_written_by_hand() -> None:
    result = data.treemap_share(hand_panel(), "x")
    assert result.position == 1 and result.total == 100.0 and result.n_units == 4
    assert result.names == ("a", "b", "c", "d") and result.by is None
    np.testing.assert_allclose(result.share, [0.4, 0.3, 0.2, 0.1])
    areas = result.rectangles[:, 2] * result.rectangles[:, 3]
    np.testing.assert_allclose(areas, result.share)  # the square has an area of 1
    first = data.treemap_share(hand_panel(), "x", period=1)
    assert first.position == 0 and first.share.tolist() == [0.25] * 4


def test_with_groups_each_unit_is_inside_the_block_of_its_group() -> None:
    result = data.treemap_share(hand_panel(), "x", by="g")
    assert result.group_labels == ("g1", "g2") and result.by == "g"
    np.testing.assert_allclose(result.group_share, [0.7, 0.3])
    gx, gy, gw, gh = result.group_rectangles[0]
    for (x, y, w, h), g in zip(result.rectangles, result.group, strict=True):
        bx, by_, bw, bh = result.group_rectangles[g]
        assert (
            x >= bx - 1e-9
            and y >= by_ - 1e-9
            and x + w <= bx + bw + 1e-9
            and y + h <= by_ + bh + 1e-9
        )
    assert gw * gh == pytest.approx(0.7) or gw * gh == pytest.approx(0.3)
    assert result.to_frame()["group"].tolist() == ["g1", "g1", "g2", "g2"]


def test_the_shares_are_those_of_pandas_and_the_smallest_units_are_gathered() -> None:
    result = data.treemap_share(PANEL, "output")
    last = PANEL.frame[PANEL.frame["year"] == 2011].set_index("country")["output"]
    assert result.n_units == len(last) and len(result.rectangles) == MAX_UNITS
    assert result.names[-1] is None  # the rest of the units: "others"
    top = last.sort_values(ascending=False).head(MAX_UNITS - 1)
    assert list(result.names[:-1]) == top.index.tolist()
    np.testing.assert_allclose(result.share[:-1], (top / last.sum()).to_numpy())
    assert result.share.sum() == pytest.approx(1.0)


def test_with_groups_the_units_kept_are_shared_between_the_blocks() -> None:
    result = data.treemap_share(PANEL, "output", by="region")
    assert len(result.rectangles) <= MAX_UNITS and result.share.sum() == pytest.approx(1.0)
    assert result.group_share.sum() == pytest.approx(1.0) and len(result.group_labels) == 3
    areas = result.rectangles[:, 2] * result.rectangles[:, 3]
    np.testing.assert_allclose(areas, result.share)


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="negative value"):
        data.treemap_share(PANEL, "growth")
    with pytest.raises(VizError, match="valeur"):
        data.treemap_share(PANEL, "growth", lang="fr")
    zero = xt.xtset(pd.DataFrame({"id": [1, 2], "t": 1, "x": [0.0, 0.0]}), "id", "t")
    with pytest.raises(VizError, match="the total of 'x' is zero in the period"):
        data.treemap_share(zero, "x")
    moving = xt.xtset(
        pd.DataFrame({"id": [1, 1], "t": [1, 2], "g": ["a", "b"], "x": [1.0, 2.0]}), "id", "t"
    )
    with pytest.raises(VizError, match="must be constant within each unit"):
        data.treemap_share(moving, "x", by="g")

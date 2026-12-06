"""The computation behind ``group_comparison``: against pandas and ``boxplot_stats``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from matplotlib.cbook import boxplot_stats

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.group_comparison import MAX_GROUPS

PANEL = synthetic_panel(36, 10, drop=0.1, seed=4)


def many_groups_panel(n_groups: int) -> xt.PanelData:
    """One unit per group, five periods each; group ``g`` has ``g + 1`` extra units in the first."""
    rows = []
    for g in range(n_groups):
        for unit in range(1 + (g % 3)):
            for t in range(5):
                rows.append((f"u{g}_{unit}", t, f"g{g:02d}", float(g * 10 + t + unit)))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "kind", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.group_comparison(PANEL, "growth", by="region").by == "region"
    assert "group_comparison" in data.computation_names()


def test_the_groups_are_the_values_of_the_column_in_the_order_of_their_labels() -> None:
    result = data.group_comparison(PANEL, "growth", by="region")
    assert result.labels == ("Centre", "North", "South") and result.pooled == 0
    assert result.n_units.tolist() == [12, 12, 12]
    assert result.n_obs.sum() == PANEL.frame["growth"].notna().sum()


def test_the_median_and_quartiles_of_each_group_by_period_are_those_of_pandas() -> None:
    result = data.group_comparison(PANEL, "growth", by="region")
    frame = PANEL.frame
    for g, name in enumerate(result.labels):
        table = frame[frame["region"] == name].groupby("year")["growth"].quantile([0.25, 0.5, 0.75])
        table = table.unstack()
        np.testing.assert_allclose(result.q1[g], table[0.25])
        np.testing.assert_allclose(result.median[g], table[0.5])
        np.testing.assert_allclose(result.q3[g], table[0.75])
        assert result.positions[g].tolist() == (table.index - 2000).tolist()


def test_the_box_numbers_of_each_group_are_those_of_matplotlib() -> None:
    result = data.group_comparison(PANEL, "growth", by="region")
    frame = PANEL.frame
    for g, name in enumerate(result.labels):
        values = frame.loc[frame["region"] == name, "growth"].dropna().to_numpy()
        (stats,) = boxplot_stats(values, whis=1.5)
        assert result.box_q1[g] == pytest.approx(stats["q1"])
        assert result.box_median[g] == pytest.approx(stats["med"])
        assert result.box_q3[g] == pytest.approx(stats["q3"])
        assert result.whisker_low[g] == pytest.approx(stats["whislo"])
        assert result.whisker_high[g] == pytest.approx(stats["whishi"])
        mine = np.sort(result.outlier_value[result.outlier_group == g])
        np.testing.assert_allclose(mine, np.sort(stats["fliers"]))


def test_a_column_that_changes_within_units_groups_the_observations() -> None:
    result = data.group_comparison(PANEL, "growth", by="reform")  # 0 before the reform, 1 after
    frame = PANEL.frame
    assert result.labels == (0.0, 1.0)
    assert result.n_obs.tolist() == [
        int(frame.loc[frame["reform"] == v, "growth"].notna().sum()) for v in (0.0, 1.0)
    ]
    assert result.n_units.tolist() == [
        36,
        int((frame.groupby("country")["reform"].max() == 1).sum()),
    ]


def test_more_than_eight_groups_keep_the_most_frequent_and_gather_the_rest() -> None:
    panel = many_groups_panel(11)
    result = data.group_comparison(panel, "x", by="kind")
    assert MAX_GROUPS == 8 and result.n_groups == 9 and result.pooled == 3
    assert result.labels[-1] is None and None not in result.labels[:-1]
    # the units per group are 1, 2, 3 in turn: the three groups with one unit are the ones pooled
    kept = [name for name in result.labels[:-1]]
    assert kept == sorted(kept) and len(kept) == 8
    assert result.n_obs[-1] == 3 * 5 * 1  # three single-unit groups of five periods
    assert result.n_obs.sum() == len(panel.frame)


def test_without_by_the_option_is_required_and_a_bad_column_is_the_error_of_pyxtpanel() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        data.group_comparison(PANEL, "growth")
    with pytest.raises(xt.DataError):
        data.group_comparison(PANEL, "growth", by="nope")


def test_the_time_window_and_the_rows_without_a_group_are_left_out() -> None:
    result = data.group_comparison(PANEL, "growth", by="region", time=(2002, 2004))
    assert all(set(p.tolist()) <= {2, 3, 4} for p in result.positions)
    frame = pd.DataFrame(
        {"id": [1, 2, 3], "t": [1, 1, 1], "g": ["a", None, "b"], "x": [1.0, 2.0, 3.0]}
    )
    sparse = data.group_comparison(xt.xtset(frame, "id", "t"), "x", by="g")
    assert sparse.labels == ("a", "b") and sparse.n_obs.tolist() == [1, 1]
    with pytest.raises(VizError, match="no observation falls in the window"):
        data.group_comparison(PANEL, "growth", by="region", time=(2090, 2095))


def test_the_table_and_the_frozen_result() -> None:
    result = data.group_comparison(PANEL, "growth", by="region")
    frame = result.to_frame()
    assert frame.index.tolist() == ["Centre", "North", "South"] and frame.index.name == "group"
    assert list(frame.columns) == [
        "n_obs",
        "n_units",
        "q1",
        "median",
        "q3",
        "whisker_low",
        "whisker_high",
        "n_outliers",
    ]
    with pytest.raises(AttributeError):
        result.by = "x"  # type: ignore[misc]

"""The computation behind ``residual_vs_fitted``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def hand_panel() -> xt.PanelData:
    """Ten rows in two units; the residual is 1 for the five smallest fitted values, -1 above."""
    fitted = np.arange(1.0, 11.0)
    resid = np.where(fitted <= 5, 1.0, -1.0)
    frame = pd.DataFrame(
        {"id": np.repeat([1, 2], 5), "t": np.tile(np.arange(5), 2), "f": fitted, "r": resid}
    )
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.residual_vs_fitted(PANEL, "income", "growth").x_name == "income"
    assert "residual_vs_fitted" in data.computation_names()


def test_the_two_groups_are_written_by_hand() -> None:
    result = data.residual_vs_fitted(hand_panel(), "f", "r", bins=2)
    assert result.bin_n.tolist() == [5, 5]
    np.testing.assert_allclose(result.bin_x, [3.0, 8.0])  # the mean of 1-5 and of 6-10
    np.testing.assert_allclose(result.bin_mean, [1.0, -1.0])
    np.testing.assert_allclose(result.bin_sd, [0.0, 0.0])
    assert result.n_off == 0  # no spread, so no standard error: nothing to compare with
    assert result.n_obs == 10 and result.n_units == 2 and result.mean == 0.0
    assert result.sd == pytest.approx(1.0)
    assert result.correlation == pytest.approx(
        np.corrcoef(np.arange(1.0, 11.0), np.where(np.arange(1.0, 11.0) <= 5, 1.0, -1.0))[0, 1]
    )


def test_a_group_far_from_zero_is_counted() -> None:
    frame = hand_panel().frame.copy()
    frame["r"] = np.where(frame["f"] <= 5, 1.0, -1.0) + np.tile([0.1, -0.1, 0.2, -0.2, 0.0], 2)
    result = data.residual_vs_fitted(xt.xtset(frame, "id", "t"), "f", "r", bins=2)
    assert result.n_off == 2 and (result.bin_se > 0).all()


def test_the_groups_are_those_of_pandas() -> None:
    result = data.residual_vs_fitted(PANEL, "income", "growth", bins=10)
    frame = PANEL.frame[["income", "growth"]].dropna().sort_values("income", kind="stable")
    frame["bin"] = np.arange(len(frame)) * 10 // len(frame)
    table = frame.groupby("bin").agg(
        fitted=("income", "mean"),
        mean=("growth", "mean"),
        sd=("growth", "std"),
        n=("growth", "size"),
    )
    np.testing.assert_allclose(result.bin_x, table["fitted"])
    np.testing.assert_allclose(result.bin_mean, table["mean"])
    np.testing.assert_allclose(result.bin_sd, table["sd"])
    assert result.bin_n.tolist() == table["n"].tolist()
    np.testing.assert_allclose(result.bin_se, table["sd"] / np.sqrt(table["n"]))
    assert result.x.size == result.n_obs == len(frame) and result.n_units == 60
    assert result.to_frame().index.name == "bin"


def test_the_time_window_keeps_part_of_the_rows() -> None:
    whole = data.residual_vs_fitted(PANEL, "income", "growth")
    part = data.residual_vs_fitted(PANEL, "income", "growth", time=(2005, 2009))
    assert 0 < part.n_obs < whole.n_obs


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="bins must be"):
        data.residual_vs_fitted(PANEL, "income", "growth", bins=1)
    with pytest.raises(VizError, match="bins doit"):
        data.residual_vs_fitted(PANEL, "income", "growth", bins=500, lang="fr")
    tiny = hand_panel().frame.head(6)
    with pytest.raises(VizError, match="at least 10 are needed"):
        data.residual_vs_fitted(xt.xtset(tiny, "id", "t"), "f", "r")

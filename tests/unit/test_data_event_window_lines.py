"""The computation behind ``event_window_lines``: by hand, and against pandas."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from tools import galerie

from pyxtviz import data
from pyxtviz._errors import VizError

NAN = np.nan


def hand_panel(*, x_for_treated: bool = True) -> xt.PanelData:
    """A treated at 3, B at 2, C never, D at 4 (observed in 2 and 4 only).

    ``d`` is the indicator, ``when`` the period of the event (missing for C), ``x`` the variable.
    """
    rows = [
        ("A", 1, 10.0, 0.0, 3.0),
        ("A", 2, 12.0, 0.0, 3.0),
        ("A", 3, 20.0, 1.0, 3.0),
        ("A", 4, 30.0, 1.0, 3.0),
        ("B", 1, 1.0, 0.0, 2.0),
        ("B", 2, 3.0, 1.0, 2.0),
        ("B", 3, 5.0, 1.0, 2.0),
        ("C", 1, 7.0, 0.0, NAN),
        ("C", 2, 8.0, 0.0, NAN),
        ("D", 2, 4.0, 0.0, 4.0),
        ("D", 4, 8.0, 1.0, 4.0),
    ]
    frame = pd.DataFrame(rows, columns=["id", "t", "x", "d", "when"])
    if not x_for_treated:
        frame.loc[frame["id"] != "C", "x"] = NAN
    return xt.xtset(frame, "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.event_window_lines(hand_panel(), "x", indicator="d").variable == "x"
    assert "event_window_lines" in data.computation_names()


def test_the_mean_at_each_step_from_the_event_is_written_by_hand() -> None:
    result = data.event_window_lines(hand_panel(), "x", indicator="d")
    assert result.steps.tolist() == [-2, -1, 0, 1] and result.window == (-2, 1)
    np.testing.assert_allclose(result.mean, [7.0, 6.5, 31 / 3, 17.5])
    assert result.count.tolist() == [2, 2, 3, 2]
    assert (result.n_treated, result.n_never, result.n_dropped) == (3, 1, 0)


def test_each_treated_unit_has_a_line_in_steps_from_its_event_and_the_never_treated_has_none() -> (
    None
):
    result = data.event_window_lines(hand_panel(), "x", indicator="d")
    assert [line.label for line in result.lines] == ["A", "B", "D"]
    a, b, d = result.lines
    assert a.positions.tolist() == [-2, -1, 0, 1] and a.values.tolist() == [10, 12, 20, 30]
    assert b.positions.tolist() == [-1, 0, 1] and b.values.tolist() == [1, 3, 5]
    assert d.positions.tolist() == [-2, 0] and d.values.tolist() == [4, 8]
    assert d.broken()[0].tolist() == [-2, -2, 0] and np.isnan(d.broken()[1][1])  # the gap is cut


def test_the_event_period_column_gives_the_same_result_as_the_indicator() -> None:
    by_indicator = data.event_window_lines(hand_panel(), "x", indicator="d")
    by_period = data.event_window_lines(hand_panel(), "x", event_period="when")
    np.testing.assert_array_equal(by_period.mean, by_indicator.mean)
    assert by_period.event == "when" and by_indicator.event == "d"


def test_rebasing_subtracts_the_mean_before_the_event_of_each_unit() -> None:
    result = data.event_window_lines(hand_panel(), "x", indicator="d", rebase=True)
    # before the event: A 11, B 1, D 4 -> A -1, 1, 9, 19; B 0, 2, 4; D 0, 4
    np.testing.assert_allclose(result.mean, [-0.5, 0.5, 5.0, 11.5])
    a = result.lines[0]
    np.testing.assert_allclose(a.values, [-1.0, 1.0, 9.0, 19.0])
    assert result.rebase and result.n_dropped == 0


def test_a_unit_with_nothing_before_the_event_in_the_window_is_left_out_and_counted() -> None:
    result = data.event_window_lines(hand_panel(), "x", indicator="d", window=(-1, 0), rebase=True)
    # D is observed at -2 and 0: nothing at -1, and no way to shift it
    assert result.steps.tolist() == [-1, 0] and result.n_dropped == 1 and result.n_treated == 2
    np.testing.assert_allclose(result.mean, [0.0, 5.0])  # A: 0, 8; B: 0, 2
    assert [line.label for line in result.lines] == ["A", "B"]


def test_the_window_is_in_steps_with_either_end_open() -> None:
    plain = data.event_window_lines(hand_panel(), "x", indicator="d", window=(-1, 0))
    assert plain.steps.tolist() == [-1, 0]
    np.testing.assert_allclose(plain.mean, [6.5, 31 / 3])
    assert (
        data.event_window_lines(hand_panel(), "x", indicator="d", window=(None, 0)).steps[0] == -2
    )
    whole = data.event_window_lines(hand_panel(), "x", indicator="d", window=None)
    assert whole.window == (-2, 1)


def test_the_lines_can_be_chosen_and_the_mean_still_covers_every_treated_unit() -> None:
    every = data.event_window_lines(hand_panel(), "x", indicator="d")
    chosen = data.event_window_lines(hand_panel(), "x", indicator="d", units=["A", "C"])
    assert [line.label for line in chosen.lines] == ["A"]  # C has no event: nothing to draw
    np.testing.assert_array_equal(chosen.mean, every.mean)
    sample = data.event_window_lines(hand_panel(), "x", indicator="d", sample=2, seed=1)
    assert len(sample.lines) == 2 and all(line.label != "C" for line in sample.lines)
    assert sample.selection.strategy == "random" and sample.n_treated == 3


def test_the_numbers_are_those_of_pandas_on_the_gallery_panel() -> None:
    frame = galerie.gallery_panel()
    panel = xt.xtset(frame, "country", "year")
    result = data.event_window_lines(panel, "income", indicator="reform", window=(-3, 3))
    first = frame.loc[frame["reform"] != 0].groupby("country")["year"].min()
    shifted = frame.assign(step=frame["year"] - frame["country"].map(first)).dropna(
        subset=["step", "income"]
    )
    shifted = shifted[shifted["step"].between(-3, 3)]
    expected = shifted.groupby("step")["income"].agg(["mean", "count"])
    assert result.steps.tolist() == expected.index.astype(int).tolist()
    np.testing.assert_allclose(result.mean, expected["mean"].to_numpy())
    assert result.count.tolist() == expected["count"].tolist()
    assert (
        result.n_treated == first.size and result.n_never == frame["country"].nunique() - first.size
    )


def test_the_rebased_mean_is_the_mean_of_the_shifted_values_on_the_gallery_panel() -> None:
    frame = galerie.gallery_panel()
    panel = xt.xtset(frame, "country", "year")
    result = data.event_window_lines(
        panel, "income", indicator="reform", window=(-3, 3), rebase=True
    )
    first = frame.loc[frame["reform"] != 0].groupby("country")["year"].min()
    work = frame.assign(step=frame["year"] - frame["country"].map(first)).dropna(
        subset=["step", "income"]
    )
    work = work[work["step"].between(-3, 3)]
    pre = work[work["step"] < 0].groupby("country")["income"].mean()
    work = work[work["country"].isin(pre.index)]
    work = work.assign(shifted=work["income"] - work["country"].map(pre))
    expected = work.groupby("step")["shifted"].mean()
    np.testing.assert_allclose(result.mean, expected.to_numpy())
    assert result.n_treated == pre.size


def test_the_frame_has_the_mean_and_the_count_by_step() -> None:
    frame = data.event_window_lines(hand_panel(), "x", indicator="d").to_frame()
    assert frame.index.tolist() == [-2, -1, 0, 1] and frame.index.name == "step"
    assert frame["count"].tolist() == [2, 2, 3, 2]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    panel = hand_panel()
    with pytest.raises(VizError, match="exactly one of indicator= and event_period="):
        data.event_window_lines(panel, "x")
    with pytest.raises(VizError, match="exactement l'un de indicator= et event_period="):
        data.event_window_lines(panel, "x", lang="fr")
    for bad in ((1, 3), (-3, -1), (-2.5, 2), "abc", (1,), (True, 2)):
        with pytest.raises(VizError, match="window must be a pair"):
            data.event_window_lines(panel, "x", indicator="d", window=bad)  # type: ignore[arg-type]
    with pytest.raises(VizError, match="rebase=True needs periods before the event"):
        data.event_window_lines(panel, "x", indicator="d", window=(0, 3), rebase=True)
    with pytest.raises(VizError, match="no treated unit is observed"):
        data.event_window_lines(hand_panel(x_for_treated=False), "x", indicator="d")

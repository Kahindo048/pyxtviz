"""The computation behind ``level_shifts``: by hand, and against ``pyxtpanel``."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.distributions.level_shifts import MAX_UNITS

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def step_panel() -> xt.PanelData:
    """Unit A jumps from about 0 to about 10 in period 5; the nine others are calm noise."""
    rng = np.random.default_rng(0)
    rows = []
    for unit in range(10):
        for t in range(1, 9):
            level = 10.0 if unit == 0 and t >= 5 else 0.0
            rows.append((f"U{unit}", t, level + rng.normal(scale=0.3)))
    return xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x"]), "id", "t")


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.level_shifts(PANEL, "growth").variable == "growth"
    assert "level_shifts" in data.computation_names()


def test_a_unit_that_jumps_is_flagged_with_its_shift_and_its_period() -> None:
    result = data.level_shifts(step_panel(), "x")
    assert result.shift_labels.tolist() == ["U0"] and result.n_flagged == 1
    assert result.shift[0] == pytest.approx(10.0, abs=0.7)
    theirs = step_panel().level_shifts("x").by_unit.loc["U0", "period"]  # a value of the period
    assert result.shift_period.tolist() == [theirs - 1]  # its position (the first period is 1)
    assert result.shift_period[0] in (4, 5)  # at the jump (period 5, position 4) or just after
    assert result.shift_score[0] > 5.0 and result.n_scored == 10
    # the jumping unit carries most of the within variation: it is the first and is influential
    assert result.share_labels[0] == "U0" and bool(result.influential[0])
    assert result.n_influential == 1 and result.share[0] > 0.8


def test_the_numbers_are_those_of_pyxtpanel() -> None:
    result = data.level_shifts(PANEL, "growth", threshold=1.2)
    theirs = PANEL.level_shifts("growth", threshold=1.2)
    table = theirs.by_unit
    assert result.n_flagged == theirs.n_flagged and result.n_scored == len(table)
    top = table.sort_values("within_share", ascending=False, kind="stable").head(MAX_UNITS)
    assert result.share_labels.tolist() == top.index.tolist()
    np.testing.assert_allclose(result.share, top["within_share"])
    flagged = table[table["flagged"]]
    assert set(result.shift_labels) == set(
        flagged.reindex(flagged["shift"].abs().sort_values(ascending=False).index)
        .head(MAX_UNITS)
        .index
    )
    assert np.all(np.diff(np.abs(result.shift)) <= 0)


def test_only_the_largest_of_each_view_are_kept_but_the_totals_count_all() -> None:
    result = data.level_shifts(PANEL, "growth", threshold=0.1)
    assert result.shift.size == MAX_UNITS and result.n_flagged > MAX_UNITS
    assert result.share.size == MAX_UNITS and result.n_scored == 40


def test_a_stricter_threshold_flags_fewer_units() -> None:
    assert data.level_shifts(PANEL, "growth", threshold=1.0).n_flagged > (
        data.level_shifts(PANEL, "growth", threshold=2.0).n_flagged
    )
    assert data.level_shifts(PANEL, "growth", threshold=1e6).shift.size == 0


def test_the_frame_has_a_row_per_unit_kept() -> None:
    frame = data.level_shifts(PANEL, "growth").to_frame()
    assert frame.columns.tolist() == ["within_share", "influential"] and len(frame) == MAX_UNITS


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="give a whole number of periods, at least 2"):
        data.level_shifts(PANEL, "growth", window=1)
    with pytest.raises(VizError, match="donnez un nombre entier de périodes"):
        data.level_shifts(PANEL, "growth", window=0, lang="fr")
    with pytest.raises(VizError, match="threshold=-1: give a positive number"):
        data.level_shifts(PANEL, "growth", threshold=-1)
    with pytest.raises(VizError, match="influence=0: give a positive number"):
        data.level_shifts(PANEL, "growth", influence=0)

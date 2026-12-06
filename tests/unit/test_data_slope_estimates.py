"""The computation behind ``slope_estimates``: against numpy and scipy, and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt
from scipy.stats import linregress, t

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.heterogeneity.slope_estimates import DEFAULT_SAMPLE

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.slope_estimates(PANEL, "income", "growth").x_name == "income"
    assert "slope_estimates" in data.computation_names()


def test_the_slope_its_error_and_its_interval_are_those_of_scipy_for_each_unit() -> None:
    result = data.slope_estimates(PANEL, "income", "growth", sample=60)
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    for row, unit in list(enumerate(result.labels))[:8]:
        rows = frame[frame["country"] == unit]
        fit = linregress(rows["income"], rows["growth"])
        assert result.slope[row] == pytest.approx(fit.slope)
        assert result.std_error[row] == pytest.approx(fit.stderr)
        half = t.ppf(0.975, len(rows) - 2) * fit.stderr
        assert result.low[row] == pytest.approx(fit.slope - half)
        assert result.high[row] == pytest.approx(fit.slope + half)
        assert result.n[row] == len(rows)


def test_the_common_slope_is_the_within_slope_and_units_are_sorted_by_slope() -> None:
    result = data.slope_estimates(PANEL, "income", "growth", sample=60)
    frame = PANEL.frame.dropna(subset=["income", "growth"])
    dx = frame["income"] - frame.groupby("country")["income"].transform("mean")
    dy = frame["growth"] - frame.groupby("country")["growth"].transform("mean")
    assert result.common == pytest.approx(np.polyfit(dx, dy, 1)[0])
    assert np.all(np.diff(result.slope) <= 0) and result.n_estimated == 60


def test_a_unit_differs_when_its_interval_excludes_the_common_slope() -> None:
    rng = np.random.default_rng(0)
    rows = []
    for unit in range(10):
        slope = 5.0 if unit == 0 else 1.0
        x = rng.normal(size=20)
        rows += [(unit, t_, xi, slope * xi + rng.normal(scale=0.2)) for t_, xi in enumerate(x)]
    panel = xt.xtset(pd.DataFrame(rows, columns=["id", "t", "x", "y"]), "id", "t")
    result = data.slope_estimates(panel, "x", "y")
    assert result.labels[0] == 0 and bool(result.differs[0])  # the unit with slope 5
    assert result.n_differ >= 1 and int(result.differs.sum()) == result.n_differ  # all 10 drawn


def test_a_wider_level_gives_wider_intervals() -> None:
    narrow = data.slope_estimates(PANEL, "income", "growth", level=0.8, sample=60)
    wide = data.slope_estimates(PANEL, "income", "growth", level=0.99, sample=60)
    order = np.argsort(narrow.labels)
    other = np.argsort(wide.labels)
    assert np.all((wide.high - wide.low)[other] > (narrow.high - narrow.low)[order])


def test_a_sample_is_drawn_and_named_units_are_used() -> None:
    assert data.slope_estimates(PANEL, "income", "growth").labels.size == DEFAULT_SAMPLE
    named = data.slope_estimates(PANEL, "income", "growth", units=["C03", "C05"])
    assert sorted(named.labels.tolist()) == ["C03", "C05"]


def test_the_frame_has_a_row_per_unit() -> None:
    frame = data.slope_estimates(PANEL, "income", "growth").to_frame()
    assert frame.columns.tolist() == ["slope", "std_error", "low", "high", "n", "differs"]


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    with pytest.raises(VizError, match="level must be a number strictly between 0 and 1"):
        data.slope_estimates(PANEL, "income", "growth", level=1.5)
    with pytest.raises(VizError, match="level doit être un nombre strictement entre 0 et 1"):
        data.slope_estimates(PANEL, "income", "growth", level=0, lang="fr")
    few = xt.xtset(
        pd.DataFrame(
            {"id": [1] * 5 + [2] * 5, "t": [1, 2, 3, 4, 5] * 2, "x": range(10), "y": range(10)}
        ),
        "id",
        "t",
    )
    with pytest.raises(VizError, match=r"only 2 unit\(s\) have 4 rows"):
        data.slope_estimates(few, "x", "y")

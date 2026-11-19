"""The computation behind ``partial_regression``: against a full regression, and by hand."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError
from pyxtviz.data.relations.partial_regression import MAX_POINTS

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def full_regression(controls: list[str], unit_effects: bool) -> tuple[float, float, int, int]:
    """OLS of growth on income, the controls and the unit dummies (or a constant)."""
    f = PANEL.frame.dropna(subset=["income", "growth", *controls])
    codes = f["country"].astype("category").cat.codes.to_numpy()
    effects = np.eye(codes.max() + 1)[codes] if unit_effects else np.ones((len(f), 1))
    design = np.column_stack([f["income"], *[f[c] for c in controls], effects])
    y = f["growth"].to_numpy()
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    resid = y - design @ beta
    df = len(f) - design.shape[1]
    xtx_inv = np.linalg.inv(design.T @ design)
    return float(beta[0]), float(np.sqrt(resid @ resid / df * xtx_inv[0, 0])), len(f), df


def test_the_computation_is_reached_by_the_name_of_the_figure() -> None:
    assert data.partial_regression(PANEL, "income", "growth").x_name == "income"
    assert "partial_regression" in data.computation_names()


@pytest.mark.parametrize("controls", [[], ["wage"], ["wage", "trade"]])
def test_the_slope_and_its_error_are_those_of_the_full_regression(controls: list[str]) -> None:
    result = data.partial_regression(PANEL, "income", "growth", controls=controls)
    slope, se, n, df = full_regression(controls, True)
    assert result.slope == pytest.approx(slope, rel=1e-9) and result.std_error == pytest.approx(se)
    assert result.n == n and result.df == df and result.controls == tuple(controls)
    assert result.n_units == 40 and result.unit_effects


def test_without_unit_effects_the_regression_has_a_constant() -> None:
    result = data.partial_regression(
        PANEL, "income", "growth", controls=["wage"], unit_effects=False
    )
    slope, se, n, df = full_regression(["wage"], False)
    assert result.slope == pytest.approx(slope) and result.std_error == pytest.approx(se)
    assert result.df == df and not result.unit_effects


def test_the_residuals_are_orthogonal_to_the_controls_and_give_the_slope() -> None:
    result = data.partial_regression(PANEL, "income", "growth", controls=["wage"])
    assert np.sum(result.ex * result.ey) / np.sum(result.ex**2) == pytest.approx(result.slope)
    assert result.ex.mean() == pytest.approx(0.0, abs=1e-9)
    corr = np.corrcoef(result.ex, result.ey)[0, 1]
    assert result.partial_r == pytest.approx(corr)


def test_a_known_relation_is_recovered_by_hand() -> None:
    rng = np.random.default_rng(3)
    n_units, n_periods = 30, 10
    unit = np.repeat(np.arange(n_units), n_periods)
    z = rng.normal(size=unit.size)
    x = 0.8 * z + rng.normal(size=unit.size) + rng.normal(size=n_units)[unit]
    y = (
        2.0 * x
        - 3.0 * z
        + rng.normal(scale=0.1, size=unit.size)
        + 5 * rng.normal(size=n_units)[unit]
    )
    frame = pd.DataFrame(
        {"id": unit, "t": np.tile(range(n_periods), n_units), "x": x, "y": y, "z": z}
    )
    result = data.partial_regression(xt.xtset(frame, "id", "t"), "x", "y", controls=["z"])
    assert result.slope == pytest.approx(2.0, abs=0.05)  # the effect of x, net of z and the units
    assert abs(result.raw_slope - 2.0) > 0.2  # ignoring z gives another number


def test_a_large_sample_is_thinned_but_the_numbers_use_every_row() -> None:
    rng = np.random.default_rng(0)
    n = MAX_POINTS + 5_000
    frame = pd.DataFrame(
        {"id": np.arange(n) % 500, "t": np.arange(n) // 500, "x": rng.normal(size=n)}
    )
    frame["y"] = frame["x"] + rng.normal(size=n)
    result = data.partial_regression(xt.xtset(frame, "id", "t"), "x", "y")
    assert result.ex.size == MAX_POINTS and result.n == n
    other = data.partial_regression(xt.xtset(frame, "id", "t"), "x", "y", sample_seed=3)
    assert not np.array_equal(result.ex, other.ex) and result.slope == other.slope


def test_a_time_window_uses_the_rows_of_those_periods() -> None:
    narrow = data.partial_regression(PANEL, "income", "growth", time=(2000, 2005))
    assert narrow.n < data.partial_regression(PANEL, "income", "growth").n


def test_a_bad_call_is_refused_with_a_message_in_the_language_asked() -> None:
    tiny = xt.xtset(pd.DataFrame({"id": [1, 2], "t": 1, "x": [1.0, 2], "y": [1.0, 3]}), "id", "t")
    with pytest.raises(VizError, match="only 2 complete rows for x, y: at least 10"):
        data.partial_regression(tiny, "x", "y")
    with pytest.raises(VizError, match="seules 2 lignes complètes"):
        data.partial_regression(tiny, "x", "y", lang="fr")
    with pytest.raises(VizError, match="controls must be variable names"):
        data.partial_regression(PANEL, "income", "growth", controls=[1])  # type: ignore[list-item]
    twin = PANEL.with_frame(PANEL.frame.assign(copy=PANEL.frame["income"] * 2))
    with pytest.raises(VizError, match="explain 'income' entirely"):
        data.partial_regression(twin, "income", "growth", controls=["copy"])

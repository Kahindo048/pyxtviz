"""The figure ``residual_acf``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest

import pyxtviz as xv
from _compat import suptitle
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("residual_acf")
    assert (spec.family, spec.level, spec.wave) == ("diagnostics", "figure", 3)
    assert spec.gallery[0].args == ("growth",)


def test_the_two_graphs_hold_the_bars_of_the_two_autocorrelation_functions() -> None:
    fig = xv.residual_acf(PANEL, "growth")
    result = data.residual_acf(PANEL, "growth")
    left, right = fig.axes
    for axes, part in ((left, result.levels), (right, result.differences)):
        bars = list(axes.containers[0])
        assert len(bars) == 8
        np.testing.assert_allclose([b.get_height() for b in bars], np.nan_to_num(part.overall))
        np.testing.assert_allclose([b.get_x() + b.get_width() / 2 for b in bars], part.lags)
    assert left.get_ylim() == right.get_ylim() == (-1.05, 1.05)  # one scale for both
    assert left.get_title(loc="left") == "residuals"
    assert right.get_title(loc="left") == "first differences of the residuals"


def test_the_band_of_a_zero_autocorrelation_is_the_one_of_the_computation() -> None:
    fig = xv.residual_acf(PANEL, "growth")
    result = data.residual_acf(PANEL, "growth")
    band = [c for c in fig.axes[0].collections if len(c.get_paths()) == 1][0]
    top = np.asarray(band.get_paths()[0].vertices)[:, 1].max()
    assert top == pytest.approx(float(result.levels.band.max()), rel=1e-6)


def test_the_expected_value_of_the_differences_and_the_slope_are_written() -> None:
    fig = xv.residual_acf(PANEL, "growth")
    result = data.residual_acf(PANEL, "growth")
    texts = [t.get_text() for t in fig.axes[1].texts]
    assert "independent errors: -0.5" in texts
    assert f"slope {result.test.slope:.2f} (se {result.test.stderr:.2f}) against -0.5" in texts
    assert suptitle(fig) == (
        f"growth: autocorrelation of the residuals, slope test F(1, 59) = "
        f"{result.test.statistic:.2f} (p = {result.test.pvalue:.3f})"
    )


def test_the_number_of_lags_can_be_chosen() -> None:
    fig = xv.residual_acf(PANEL, "growth", max_lag=4)
    assert len(fig.axes[0].containers[0]) == 4 == len(fig.axes[1].containers[0])


def test_the_french_version_names_the_figure_in_french() -> None:
    fig = xv.residual_acf(PANEL, "growth", lang="fr")
    assert suptitle(fig).startswith("growth : autocorrélation des résidus, test de la pente")
    assert fig.axes[0].get_ylabel() == "Autocorrélation"
    assert fig.axes[0].get_title(loc="left") == "résidus"
    assert "erreurs indépendantes : -0,5" in [t.get_text() for t in fig.axes[1].texts]
    assert suptitle(xv.residual_acf(PANEL, "growth", title="")) == ""


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="max_lag"):
        xv.residual_acf(PANEL, "growth", max_lag=0)
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.residual_acf(PANEL, "growth", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.residual_acf(PANEL, "growth", theme="slides")
    assert dict(matplotlib.rcParams) == before

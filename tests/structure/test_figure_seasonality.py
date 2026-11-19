"""The figure ``seasonality``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pandas as pd
import pytest
import pyxtpanel as xt

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(40, 12, drop=0.1, seed=2)


def monthly() -> xt.PanelData:
    rng = np.random.default_rng(0)
    months = pd.date_range("2000-01-01", periods=36, freq="MS")
    frame = pd.DataFrame(
        {
            "id": np.repeat(range(5), 36),
            "d": np.tile(months, 5),
            "y": rng.normal(size=180) + np.tile(np.sin(np.arange(36) * np.pi / 6), 5),
        }
    )
    return xt.xtset(frame, "id", "d")


def phases(fig):  # type: ignore[no-untyped-def]
    return [ax for ax in fig.axes if ax.axison]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("seasonality")
    assert (spec.family, spec.level, spec.wave) == ("dynamics", "figure", 3)
    assert spec.relies_on == ("seasonal",) and spec.gallery[0].kwargs == {"season": 4}


def test_there_is_a_panel_per_phase_with_its_sub_series_and_its_mean() -> None:
    fig = xv.seasonality(PANEL, "growth", season=4)
    result = data.seasonality(PANEL, "growth", season=4)
    drawn = phases(fig)
    assert len(drawn) == 4
    for ax, row, centre, name in zip(
        drawn, result.mean, result.phase_mean, result.phase_names, strict=True
    ):
        (series,) = [ln for ln in ax.lines if ln.get_marker() == "o"]
        np.testing.assert_allclose(series.get_ydata(), row)
        dashed = [ln for ln in ax.lines if ln.get_linestyle() == "--"]
        assert dashed[0].get_ydata()[0] == pytest.approx(centre)
        assert ax.get_title() == name


def test_all_the_panels_share_their_scale() -> None:
    fig = xv.seasonality(PANEL, "growth", season=4)
    drawn = phases(fig)
    assert len({ax.get_ylim() for ax in drawn}) == 1 and len({ax.get_xlim() for ax in drawn}) == 1


def test_a_monthly_calendar_draws_twelve_panels_named_by_month_and_years_on_the_axis() -> None:
    fig = xv.seasonality(monthly(), "y")
    drawn = phases(fig)
    assert [ax.get_title() for ax in drawn][:3] == ["Jan", "Feb", "Mar"] and len(drawn) == 12
    assert fig._suptitle.get_text() == "y: sub-series by phase (deviations from the unit mean)"
    assert [t.get_text() for t in drawn[-1].get_xticklabels()][0] == "2000"


def test_the_note_gives_the_amplitude_and_the_raw_values_have_another_title() -> None:
    fig = xv.seasonality(PANEL, "growth", season=4)
    result = data.seasonality(PANEL, "growth", season=4)
    notes = [t.get_text() for t in fig.texts if "amplitude" in t.get_text()]
    assert notes == [f"dashed: mean of the phase; amplitude between phases {result.amplitude:.3g}"]
    assert xv.seasonality(PANEL, "growth", season=4, within=False)._suptitle.get_text() == (
        "growth: sub-series by phase"
    )


def test_the_french_version_names_the_phases_and_the_axes_in_french() -> None:
    fig = xv.seasonality(monthly(), "y", lang="fr")
    assert [ax.get_title() for ax in phases(fig)][:2] == ["janv.", "févr."]
    assert fig._suptitle.get_text().startswith("y : sous-séries par phase")
    assert xv.seasonality(PANEL, "growth", season=4, title="")._suptitle is None


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="is not monthly or quarterly: give season="):
        xv.seasonality(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.seasonality(PANEL, "growth", season=4, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.seasonality(PANEL, "growth", season=4, theme="slides")
    assert dict(matplotlib.rcParams) == before

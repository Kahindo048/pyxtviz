"""The interactive figure ``seasonality``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz._errors import VizError  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_panel_per_phase_with_the_mean_of_the_computation() -> None:
    fig = xv.interactive.seasonality(PANEL, "growth", season=4)
    data = xv.data.seasonality(PANEL, "growth", season=4)
    assert len(fig.data) == data.season == 4
    for trace, row in zip(fig.data, data.mean, strict=True):
        np.testing.assert_allclose(np.asarray(trace.y, dtype=float), row, equal_nan=True)
    assert [t.name for t in fig.data] == [str(n) for n in data.phase_names]


def test_the_panels_are_titled_by_phase_and_share_their_axes() -> None:
    fig = xv.interactive.seasonality(PANEL, "growth", season=4)
    data = xv.data.seasonality(PANEL, "growth", season=4)
    titles = [a.text for a in fig.layout.annotations if a.text in set(map(str, data.phase_names))]
    assert titles == [str(n) for n in data.phase_names]
    masters = {fig.layout[f"yaxis{i or ''}"].matches for i in range(1, 5)}
    masters.discard(None)
    assert len(masters) == 1


def test_each_panel_has_its_own_mean_dashed_and_a_reference_line() -> None:
    fig = xv.interactive.seasonality(PANEL, "growth", season=4)
    dashed = [s for s in fig.layout.shapes if s.line.dash == "dash"]
    assert len(dashed) == 4 and len(fig.layout.shapes) == 8


def test_the_amplitude_is_noted_and_within_changes_the_title() -> None:
    fig = xv.interactive.seasonality(PANEL, "growth", season=4)
    data = xv.data.seasonality(PANEL, "growth", season=4)
    assert any(
        f"{data.amplitude:.3g}" in a.text or f"{data.amplitude:.2f}" in a.text
        for a in fig.layout.annotations
    )
    raw = xv.interactive.seasonality(PANEL, "growth", season=4, within=False)
    assert raw.layout.title.text != fig.layout.title.text


def test_a_season_that_is_not_a_number_of_periods_is_refused() -> None:
    with pytest.raises(VizError):
        xv.interactive.seasonality(PANEL, "growth", season=1)

"""The interactive figure ``ecdf_by_group``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def test_there_is_one_step_curve_per_group_with_the_cdf_of_the_computation() -> None:
    fig = xv.interactive.ecdf_by_group(PANEL, "growth", by="region")
    data = xv.data.ecdf_by_group(PANEL, "growth", by="region")
    assert [t.name for t in fig.data] == list(data.labels)
    for trace, x, cdf in zip(fig.data, data.x, data.cdf, strict=True):
        np.testing.assert_allclose(trace.x, x)
        np.testing.assert_allclose(trace.y, cdf)
        assert trace.line.shape == "hv"


def test_the_curves_are_on_a_scale_from_0_to_1_with_a_legend() -> None:
    fig = xv.interactive.ecdf_by_group(PANEL, "growth", by="region")
    assert tuple(fig.layout.yaxis.range) == (0, 1.02) and fig.layout.showlegend is True
    assert all(t.showlegend for t in fig.data)


def test_the_note_gives_the_kolmogorov_smirnov_statistic_for_two_groups() -> None:
    data = xv.data.ecdf_by_group(PANEL, "growth", by="reform")
    assert data.ks_statistic is not None
    fig = xv.interactive.ecdf_by_group(PANEL, "growth", by="reform")
    assert any(
        f"{data.ks_statistic:.3f}" in a.text or f"{data.ks_statistic:.2f}" in a.text
        for a in fig.layout.annotations
    )
    many = xv.interactive.ecdf_by_group(PANEL, "growth", by="region")
    assert not [a for a in many.layout.annotations if "Kolmogorov" in a.text]

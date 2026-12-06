"""The interactive figure ``treatment_rollout``: what is drawn (plan M.2.2)."""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("plotly")

import pyxtpanel as xt  # noqa: E402

import pyxtviz as xv  # noqa: E402
import pyxtviz.data  # noqa: E402, F401
from _panels import synthetic_panel  # noqa: E402
from pyxtviz.style._theme import get_theme  # noqa: E402

PANEL = synthetic_panel(30, 12, drop=0.05)


def _with_never_treated() -> xt.PanelData:
    """The panel with a 0/1 column ``adopt`` that is 0 for ten of the units, always."""
    frame = PANEL.frame.copy()
    first = sorted(frame["country"].unique())[:20]
    frame["adopt"] = np.where(frame["country"].isin(first), frame["reform"], 0)
    return xt.xtset(frame, "country", "year")


MIXED = _with_never_treated()


def test_the_map_is_the_treatment_of_each_unit_in_each_period() -> None:
    fig = xv.interactive.treatment_rollout(PANEL, "reform")
    data = xv.data.treatment_rollout(PANEL, "reform")
    heat = fig.data[0]
    np.testing.assert_allclose(np.asarray(heat.z, dtype=float), data.grid, equal_nan=True)
    assert len(heat.x) == data.positions.size and heat.showscale is False
    assert (heat.zmin, heat.zmax) == (0.0, 1.0)


def test_the_two_colours_are_a_pale_and_a_strong_version_of_the_first_colour() -> None:
    fig = xv.interactive.treatment_rollout(PANEL, "reform")
    scale = fig.data[0].colorscale
    assert scale[0][1] == scale[1][1] != scale[2][1] == scale[3][1]
    assert scale[2][1] == get_theme("paper").colors[0]


def test_the_units_never_treated_are_set_apart_by_a_line_and_the_first_unit_is_on_top() -> None:
    fig = xv.interactive.treatment_rollout(MIXED, "adopt")
    data = xv.data.treatment_rollout(MIXED, "adopt")
    assert 0 < data.n_treated < data.n_units
    assert [s.y0 for s in fig.layout.shapes] == [data.n_treated - 0.5]
    assert fig.layout.yaxis.autorange == "reversed"
    assert not xv.interactive.treatment_rollout(PANEL, "reform").layout.shapes


def test_the_key_names_the_colours_and_can_be_removed() -> None:
    shown = xv.interactive.treatment_rollout(PANEL, "reform")
    hidden = xv.interactive.treatment_rollout(PANEL, "reform", legend=False)
    keys = [t for t in shown.data if getattr(t, "mode", None) == "markers"]
    assert len(keys) >= 2 and shown.layout.showlegend is True
    assert not [t for t in hidden.data if getattr(t, "mode", None) == "markers"]


def test_the_title_counts_the_treated_units() -> None:
    fig = xv.interactive.treatment_rollout(PANEL, "reform")
    data = xv.data.treatment_rollout(PANEL, "reform")
    assert (
        str(data.n_treated) in fig.layout.title.text and str(data.n_units) in fig.layout.title.text
    )

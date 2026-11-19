"""The figure ``composition_stacked``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("composition_stacked")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 2)
    assert spec.gallery[0].kwargs == {"by": "region", "share": True}


def test_there_is_an_area_per_group_and_they_stack_to_the_total() -> None:
    ax = xv.composition_stacked(PANEL, "output", by="region")
    result = data.composition_stacked(PANEL, "output", by="region")
    areas = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert len(areas) == 3
    top = areas[-1].get_paths()[0].vertices[:, 1].max()
    assert top == pytest.approx(result.total.sum(axis=0).max())
    assert ax.get_ylim()[0] == 0


def test_with_share_the_areas_fill_the_height_from_zero_to_one() -> None:
    ax = xv.composition_stacked(PANEL, "output", by="region", share=True)
    areas = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert areas[-1].get_paths()[0].vertices[:, 1].max() == pytest.approx(1.0)
    assert ax.get_ylim() == (0, 1) and ax.get_ylabel() == "Share of the total of output"
    assert xv.composition_stacked(PANEL, "output", by="region").get_ylabel() == "Total of output"


def test_the_key_names_the_groups_from_the_top_of_the_stack() -> None:
    ax = xv.composition_stacked(PANEL, "output", by="region")
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["South", "North", "Centre"]
    assert xv.composition_stacked(PANEL, "output", by="region", legend=False).get_legend() is None
    assert ax.get_title() == "output by region"


def test_the_french_version_names_the_axes_in_french() -> None:
    ax = xv.composition_stacked(PANEL, "output", by="region", share=True, lang="fr")
    assert ax.get_ylabel() == "Part du total de output" and ax.get_title() == "output selon region"
    assert xv.composition_stacked(PANEL, "output", by="region", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.composition_stacked(PANEL, "output", by="region", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="the option 'by' is required"):
        xv.composition_stacked(PANEL, "output")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.composition_stacked(PANEL, "output", by="region", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.composition_stacked(PANEL, "output", by="region", theme="slides")
    assert dict(matplotlib.rcParams) == before
    assert np.isfinite(data.composition_stacked(PANEL, "output", by="region").total).all()

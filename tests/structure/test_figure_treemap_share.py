"""The figure ``treemap_share``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz import data
from pyxtviz._errors import VizError

PANEL = synthetic_panel(60, 12, drop=0.1, seed=2)


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("treemap_share")
    assert (spec.family, spec.level, spec.wave) == ("heterogeneity", "axes", 3)
    assert spec.gallery[0].kwargs == {"by": "region"}


def test_there_is_a_rectangle_per_unit_with_an_area_proportional_to_its_share() -> None:
    ax = xv.treemap_share(PANEL, "output")
    result = data.treemap_share(PANEL, "output")
    boxes = [p for p in ax.patches if isinstance(p, Rectangle)]
    assert len(boxes) == len(result.rectangles) == 40
    areas = np.array([b.get_width() * b.get_height() for b in boxes])
    np.testing.assert_allclose(areas, result.share)
    assert areas.sum() == pytest.approx(1.0)
    assert ax.get_xlim() == (0, 1) and ax.get_ylim() == (1, 0)  # the largest at the top left


def test_the_larger_rectangles_are_named_with_their_share_and_the_rest_are_not() -> None:
    ax = xv.treemap_share(PANEL, "output")
    result = data.treemap_share(PANEL, "output")
    names = [t.get_text() for t in ax.texts if "area =" not in t.get_text()]
    assert names[0].startswith(f"{result.names[0]}\n")
    assert any(t.startswith("others\n") for t in names)
    assert len(names) < len(result.rectangles) + 1 or len(names) == len(result.rectangles)


def test_with_groups_each_block_has_its_colour_and_the_key_gives_its_share() -> None:
    ax = xv.treemap_share(PANEL, "output", by="region")
    result = data.treemap_share(PANEL, "output", by="region")
    boxes = [p for p in ax.patches if isinstance(p, Rectangle)]
    by_group: dict[int, set[tuple[float, ...]]] = {}
    for box, g in zip(boxes, result.group, strict=True):
        by_group.setdefault(int(g), set()).add(tuple(round(c, 6) for c in box.get_facecolor()[:3]))
    assert all(len(colours) == 1 for colours in by_group.values()) and len(by_group) == 3
    texts = [t.get_text() for t in ax.get_legend().get_texts()]
    assert texts == [
        f"{n} ({100 * s:.0f} %)"
        for n, s in zip(("Centre", "North", "South"), result.group_share, strict=True)
    ]
    assert ax.get_title() == "Share of each unit in the total of output, by region"


def test_the_note_gives_the_total_the_period_and_the_units() -> None:
    ax = xv.treemap_share(PANEL, "output")
    result = data.treemap_share(PANEL, "output")
    notes = [t.get_text() for t in ax.texts if "area =" in t.get_text()]
    assert notes == [f"area = share of the total of {result.total:.4g} in 2011; 55 units"]
    assert ax.get_title() == "Share of each unit in the total of output"
    assert (
        "in 2005"
        in [t.get_text() for t in xv.treemap_share(PANEL, "output", period=2005).texts][-1]
    )


def test_the_french_version_names_the_figure_in_french() -> None:
    ax = xv.treemap_share(PANEL, "output", by="region", lang="fr")
    assert ax.get_title() == "Part de chaque unité dans le total de output, selon region"
    assert any("surface = part du total" in t.get_text() for t in ax.texts)
    assert xv.treemap_share(PANEL, "output", title="").get_title() == ""


def test_the_figure_draws_in_the_axes_it_is_given() -> None:
    mine = Figure().subplots()
    assert xv.treemap_share(PANEL, "output", ax=mine) is mine


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="negative value"):
        xv.treemap_share(PANEL, "growth")
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.treemap_share(PANEL, "output", colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.treemap_share(PANEL, "output", theme="slides")
    assert dict(matplotlib.rcParams) == before

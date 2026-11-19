"""Meta-test of the rendering (L.3.1): every figure is drawn on three panels, in two languages.

The loops run over the figures found in the folders, so a figure added later is drawn on the same
panels without being named here.  Each figure is called as its first gallery example calls it (the
example names the variables of the simulated panel), with ``lang`` set, once on its own figure and,
when its level is ``"axes"``, once on an ``ax`` the test provides.  No warning is allowed: a figure
that complains on a balanced panel, a panel with holes or a large one has a bug.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

import matplotlib
import pytest
import pyxtpanel as xt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from tools import galerie

import pyxtviz as xv
from _panels import synthetic_panel
from pyxtviz.style._theme import get_theme

#: The three panels of the plan: balanced, unbalanced with holes, large.
PANELS: dict[str, Callable[[], xt.PanelData]] = {
    "balanced": lambda: synthetic_panel(24, 12),
    "holes": lambda: xt.xtset(galerie.gallery_panel(), "country", "year"),
    "large": lambda: synthetic_panel(2000, 10, drop=0.05, seed=3),
}
_CACHE: dict[str, xt.PanelData] = {}


def panel(name: str) -> xt.PanelData:
    """Build each panel once for the whole module."""
    if name not in _CACHE:
        _CACHE[name] = PANELS[name]()
    return _CACHE[name]


def recipe(figure: str) -> tuple[tuple[Any, ...], dict[str, Any]]:
    """Return the call of the first gallery example of a figure, without its language."""
    first = xv.kind_info(figure).gallery[0]
    return tuple(first.args), {k: v for k, v in first.kwargs.items() if k != "lang"}


@pytest.mark.parametrize("lang", ["en", "fr"])
@pytest.mark.parametrize("which", list(PANELS))
@pytest.mark.parametrize("figure", xv.list_kinds())
def test_every_figure_is_drawn_on_every_panel_in_both_languages(
    figure: str, which: str, lang: str
) -> None:
    before = dict(matplotlib.rcParams)
    args, options = recipe(figure)
    draw = getattr(xv, figure)
    level = xv.kind_info(figure).level
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        own = draw(panel(which), *args, lang=lang, **options)
    assert isinstance(own, Axes if level == "axes" else Figure), f"{figure} returns {type(own)}"
    if level == "axes":  # drawn on an Axes that the caller provides
        host = Figure(figsize=(6, 4)).subplots()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            given = draw(panel(which), *args, ax=host, lang=lang, **options)
        assert given is host
    assert dict(matplotlib.rcParams) == before  # nothing was left in the settings


@pytest.mark.parametrize("figure", xv.list_kinds())
def test_every_figure_takes_each_theme_and_saves_to_the_three_formats(
    figure: str, tmp_path: Path
) -> None:
    args, options = recipe(figure)
    for name in xv.list_themes():
        result = getattr(xv, figure)(panel("balanced"), *args, theme=name, **options)
        target = getattr(result, "figure", result)
        assert matplotlib.colors.to_hex(target.get_facecolor()) == get_theme(name).background
    written = xv.save_figure(target, tmp_path / figure, formats=(".png", ".pdf", ".svg"))
    assert all(p.stat().st_size > 500 for p in written)


@pytest.mark.parametrize("theme", ["paper", "minimal"])
@pytest.mark.parametrize("figure", xv.list_kinds())
def test_series_are_named_on_the_figure_and_a_legend_only_holds_swatches(
    figure: str, theme: str
) -> None:
    """No legend of lines or markers (the ``minimal`` rule, kept by every theme).

    A figure names its series where they are drawn (``draw.labels``); a legend is allowed for the
    categories of a map, whose handles are coloured patches.
    """
    from matplotlib.patches import Patch

    args, options = recipe(figure)
    result = getattr(xv, figure)(panel("balanced"), *args, theme=theme, **options)
    target = getattr(result, "figure", result)
    legends = [ax.get_legend() for ax in target.axes if ax.get_legend() is not None]
    for legend in legends:
        assert all(isinstance(h, Patch) for h in legend.legend_handles), f"{figure}: a line legend"


def test_the_three_panels_are_what_they_claim_to_be() -> None:
    balanced, holes, large = (panel(name) for name in PANELS)
    assert balanced.balanced == "strongly balanced" and balanced.n_obs == 24 * 12
    assert holes.balanced == "unbalanced" and holes.has_gaps
    assert large.n_units == 2000 and large.n_obs > 15_000 and large.balanced == "unbalanced"

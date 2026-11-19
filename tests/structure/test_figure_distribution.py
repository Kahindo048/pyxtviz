"""The figure ``distribution``: what is drawn, moved with its tests from pyxtpanel."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import unbalanced_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = unbalanced_panel()


def texts(fig: Figure) -> list[str]:
    return [t.get_text() for ax in fig.axes for t in ax.texts]


def test_the_figure_is_declared_in_its_family() -> None:
    spec = xv.kind_info("distribution")
    assert (spec.family, spec.level, spec.wave) == ("distribution", "figure", 0)
    assert "distribution" in xv.list_kinds("distribution")


def test_the_histograms_count_the_units_and_the_observations() -> None:
    fig = xv.distribution(PANEL, "x", bins=10)
    between, within = fig.axes
    assert sum(p.get_height() for p in between.patches) == PANEL.n_units
    assert sum(p.get_height() for p in within.patches) == PANEL.n_obs
    assert between.get_ylabel() == "Units" and within.get_ylabel() == "Observations"
    assert between.get_xlabel() == within.get_xlabel() == "x"


def test_each_panel_says_its_standard_deviation_from_xtsum() -> None:
    fig = xv.distribution(PANEL, "x")
    sd = PANEL.xtsum("x").scalars.loc["x"]
    assert f"s.d. {sd['sd_b']:.3g}" in texts(fig)
    assert f"s.d. {sd['sd_w']:.3g}" in texts(fig)


def test_the_box_style_draws_two_horizontal_boxes() -> None:
    fig = xv.distribution(PANEL, "x", style="box")
    assert len(fig.axes) == 2
    for ax in fig.axes:
        assert len(ax.patches) == 1 and not ax.get_yticks().size


def test_the_two_panels_share_the_scale_of_the_variable_for_histograms() -> None:
    fig = xv.distribution(PANEL, "x")
    assert fig.axes[0].get_shared_x_axes().joined(fig.axes[0], fig.axes[1])


def test_a_bad_style_or_bins_is_refused() -> None:
    with pytest.raises(VizError, match="hist"):
        xv.distribution(PANEL, "x", style="violin")  # type: ignore[arg-type]
    with pytest.raises(VizError, match="bins"):
        xv.distribution(PANEL, "x", bins=0)


def test_the_default_height_follows_the_theme_and_a_size_can_be_given() -> None:
    theme = get_theme("paper")
    fig = xv.distribution(PANEL, "x")
    assert tuple(np.round(fig.get_size_inches(), 3)) == (
        theme.width,
        round(0.94 * theme.panel_height, 3),
    )
    assert tuple(xv.distribution(PANEL, "x", figsize=(7, 3)).get_size_inches()) == (7.0, 3.0)


def test_the_colours_come_from_the_theme_and_the_palette() -> None:
    fig = xv.distribution(PANEL, "x")
    first = matplotlib.colors.to_hex(fig.axes[0].patches[0].get_facecolor(), keep_alpha=False)
    assert first == get_theme("paper").colors[0]
    fig = xv.distribution(PANEL, "x", palette="okabe_ito")
    second = matplotlib.colors.to_hex(fig.axes[1].patches[0].get_facecolor(), keep_alpha=False)
    assert second == "#56b4e9"


def test_the_french_version_has_french_texts_and_the_decimal_comma() -> None:
    fig = xv.distribution(PANEL, "x", lang="fr")
    assert fig.axes[0].get_ylabel() == "Unités"
    assert fig.axes[0].get_title().startswith("Entre")
    assert all("." not in t for t in texts(fig))


def test_the_title_the_theme_and_the_isolation_from_matplotlib() -> None:
    before = dict(matplotlib.rcParams)
    fig = xv.distribution(PANEL, "x", title="How x spreads", theme="dark")
    assert fig._suptitle is not None and fig._suptitle.get_text() == "How x spreads"
    assert matplotlib.colors.to_hex(fig.get_facecolor()) == get_theme("dark").background
    assert dict(matplotlib.rcParams) == before


def test_without_a_variable_one_is_chosen_and_named_on_the_axes() -> None:
    with pytest.warns(Warning, match="chosen among"):
        fig = xv.distribution(PANEL)
    assert fig.axes[0].get_xlabel() == "x"

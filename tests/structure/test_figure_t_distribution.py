"""The figure ``t_distribution``: what is drawn, compared with the computation."""

from __future__ import annotations

import matplotlib
import numpy as np
import pytest
from matplotlib.axes import Axes
from matplotlib.figure import Figure

import pyxtviz as xv
from _panels import gap_panel, synthetic_panel
from pyxtviz._errors import VizError
from pyxtviz.style._theme import get_theme

PANEL = gap_panel()


def shown(ax: Axes) -> list[str]:
    return [t.get_text() for t in ax.texts]


def test_the_figure_is_declared_in_its_family_with_an_example_for_the_gallery() -> None:
    spec = xv.kind_info("t_distribution")
    assert (spec.family, spec.level, spec.wave) == ("structure", "axes", 1)
    assert "t_distribution" in xv.list_kinds("structure")
    assert spec.gallery and spec.gallery[0].slug == "t_distribution"
    assert spec.relies_on == ("xtdescribe", "unbalancedness")


def test_the_bars_are_the_counts_computed() -> None:
    ax = xv.t_distribution(PANEL)
    result = xv.data.t_distribution(PANEL)
    assert [bar.get_x() + bar.get_width() / 2 for bar in ax.patches] == pytest.approx(
        result.observed.tolist()
    )
    assert [bar.get_height() for bar in ax.patches] == result.units.tolist()
    assert ax.get_xlabel() == "Periods in which the unit is observed"
    assert ax.get_ylabel() == "Number of units"


def test_the_balanced_case_and_the_mean_are_marked_and_named_where_they_are() -> None:
    ax = xv.t_distribution(PANEL)
    lines = {line.get_linestyle(): line.get_xdata()[0] for line in ax.lines}
    assert lines["--"] == 6 and lines[":"] == pytest.approx(26 / 6)
    assert "balanced: all 6 periods" in shown(ax) and "mean 4.3" in shown(ax)
    assert any(text.startswith("gamma 0.98, nu 0.97: 72 %") for text in shown(ax))


def test_a_balanced_panel_has_one_bar_and_no_mean_mark() -> None:
    ax = xv.t_distribution(synthetic_panel(8, 5))
    assert [bar.get_height() for bar in ax.patches] == [8]
    assert len(ax.lines) == 1 and not any(t.startswith("mean") for t in shown(ax))
    assert ax.get_title() == "Balanced panel: all 8 units are observed in all 5 periods"


def test_the_title_gives_the_range_of_periods_observed() -> None:
    assert xv.t_distribution(PANEL).get_title() == "6 units, observed in 4 to 6 of 6 periods"
    assert xv.t_distribution(PANEL, title="").get_title() == ""
    assert xv.t_distribution(PANEL, title="Mine").get_title() == "Mine"


def test_the_french_version_is_in_french() -> None:
    ax = xv.t_distribution(PANEL, lang="fr")
    assert "cylindré : les 6 périodes" in shown(ax) and "moyenne 4,3" in shown(ax)
    assert ax.get_ylabel() == "Nombre d'unités"
    assert ax.get_title() == "6 unités, observées sur 4 à 6 des 6 périodes"


def test_it_draws_on_the_axes_it_is_given_and_returns_them() -> None:
    host = Figure(figsize=(5, 3)).subplots()
    assert xv.t_distribution(PANEL, ax=host) is host
    assert len(host.patches) == 2
    assert tuple(host.figure.get_size_inches()) == (5.0, 3.0)  # the caller's figure is not resized


def test_many_periods_make_bars_without_gaps() -> None:
    wide = synthetic_panel(30, 60, drop=0.1, seed=4)
    bars = xv.t_distribution(wide).patches
    assert all(bar.get_width() == 1.0 for bar in bars)
    narrow = xv.t_distribution(PANEL).patches
    assert all(bar.get_width() == pytest.approx(0.7) for bar in narrow)


def test_the_theme_the_palette_and_the_size_are_applied() -> None:
    ax = xv.t_distribution(PANEL, theme="dark", palette="okabe_ito")
    assert matplotlib.colors.to_hex(ax.patches[0].get_facecolor()) == "#e69f00"
    assert matplotlib.colors.to_hex(ax.figure.get_facecolor()) == get_theme("dark").background
    theme = get_theme("paper")
    assert tuple(np.round(xv.t_distribution(PANEL).figure.get_size_inches(), 3)) == (
        theme.width,
        theme.panel_height,
    )


def test_a_bad_call_is_refused_and_nothing_leaks_into_the_settings_of_matplotlib() -> None:
    with pytest.raises(VizError, match="Arguments of the figure"):
        xv.t_distribution(PANEL, colour="red")  # type: ignore[call-arg]
    before = dict(matplotlib.rcParams)
    xv.t_distribution(PANEL, theme="slides")
    assert dict(matplotlib.rcParams) == before
